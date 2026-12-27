"""H36 (T02): does net sweep direction predict another type next?

Plan: experiments/h36-net-sweep-plan.md (committed before scoring).

    python3 -I experiments/h36_net_sweep.py "$D/S01/classification-unbalanced"

Reads labels.csv and f0.csv from the OpenWhistle classification
(unbalanced) export, revision 1026daf811 (S01, CC BY 4.0), kept outside
the repository. Needs numpy and pandas. Deterministic (seed 20261223).

Primary test: among eligible signature whistles A in held-out
validation+test sessions, compare strongly upsweeping A (net f0 change,
last-quarter minus first-quarter median pitch of the H15-cleaned 20 ms
contour, above its type's train upper tercile) against downsweeping A
(at/below lower tercile), within session x A-type strata, for a
different labeled signature type starting 0.5-2.0 s after A offset.
Residuals come from a no-net-sweep ridge logistic baseline fitted only
on train sessions.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261223
SIG_TYPES = [
    "SW_Dana",
    "SW_Luna",
    "SW_Nana",
    "SW_Neo",
    "SW_Nikita",
    "SW_Shy",
    "SW_Yosefa",
]
EXPECTED_SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
EXPECTED_F0_SHA = "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb"
STEP = 0.020
BOOT_REPS = 10000
PERM_REPS = 20000
CALIB_WORLDS = 200
MEANINGFUL_RD = 0.03
RIDGE = 1.0
DAY_RE = re.compile(r"Exp_(\d{2})_([A-Za-z]{3})_(\d{4})_")
NUM_FEATURES = [
    "duration",
    "snr_db",
    "progress",
    "other60",
    "prior_same_10",
    "same_60_10",
    "log_since_cross",
    "no_cross_yet",
    "cross10",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def parse_day(session: str) -> str:
    m = DAY_RE.search(str(session))
    if not m:
        return str(session)
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"



# ---------------------------------------------------------------------------
# H15/H24 causal contour cleaning and net-sweep feature
# ---------------------------------------------------------------------------

def causal_clean_20ms(times: np.ndarray, freqs: np.ndarray):
    """H15 causal despiking + 20 ms backward-window median grid."""
    if len(times) < 5 or (times[-1] - times[0]) < 0.200 - 1e-12:
        return None
    st_raw = 12.0 * np.log2(freqs / 1000.0)
    clean_t = [float(times[0])]
    clean_st = [float(st_raw[0])]
    pending = None
    for i in range(1, len(times)):
        val = float(st_raw[i])
        if abs(val - clean_st[-1]) <= 4.0:
            clean_t.append(float(times[i])); clean_st.append(val); pending = None
        elif pending is not None and abs(val - pending) <= 2.0:
            clean_t.append(float(times[i])); clean_st.append(val); pending = None
        else:
            pending = val
    if len(clean_t) < 5:
        return None
    t0 = clean_t[0]
    dur = clean_t[-1] - t0
    if dur < 0.200 - 1e-12:
        return None
    n_bins = int(math.floor((dur + 1e-12) / STEP)) + 1
    if n_bins < 11:
        return None
    out = np.empty(n_bins, dtype=float)
    idx = 0
    last = clean_st[0]
    for b in range(n_bins):
        hi = t0 + b * STEP + 1e-9
        lo = t0 + (b - 1) * STEP + 1e-9 if b > 0 else t0 - 1e-9
        vals = []
        while idx < len(clean_t) and clean_t[idx] <= hi:
            if clean_t[idx] > lo:
                vals.append(clean_st[idx])
            idx += 1
        if vals:
            last = float(np.median(vals))
        out[b] = last
    return out


def contour_features(f0: pd.DataFrame, conf_th: float) -> dict:
    """Map (split, index) -> net-sweep feature dict for non-abstaining clips."""
    feats = {}
    f0 = f0.sort_values(["split", "index", "frame"], kind="stable")
    for (split, index), g in f0.groupby(["split", "index"], sort=False):
        conf = g["f0_conf"].to_numpy(float)
        hz = g["f0_hz"].to_numpy(float)
        tt = g["f0_time"].to_numpy(float)
        keep = (conf >= conf_th) & (hz > 0) & np.isfinite(tt) & np.isfinite(hz)
        if int(keep.sum()) < 5:
            continue
        st = causal_clean_20ms(tt[keep], hz[keep])
        if st is None:
            continue
        q = max(1, len(st) // 4)
        f_start = float(np.median(st[:q]))
        f_end = float(np.median(st[-q:]))
        f_open = float(np.median(st[:6]))
        max_drop = float(np.max(f_open - st[6:])) if len(st) > 6 else math.nan
        feats[(str(split), int(index))] = {
            "net_sweep": f_end - f_start,
            "net_sweep_100ms": float(np.median(st[-6:])) - f_open,
            "f_start": f_start,
            "fm_extent": float(np.max(st) - np.min(st)),
            "max_drop": max_drop,
            "drop_ind": float(max_drop >= 3.0),
            "contour_bins": float(len(st)),
        }
    return feats

# ---------------------------------------------------------------------------
# Opportunity construction
# ---------------------------------------------------------------------------

def count_in(sorted_onsets: np.ndarray, lo: float, hi: float,
             lo_open: bool = False, hi_open: bool = False) -> int:
    left = np.searchsorted(sorted_onsets, lo, side="right" if lo_open else "left")
    right = np.searchsorted(sorted_onsets, hi, side="left" if hi_open else "right")
    return int(max(0, right - left))


def build_opportunities(labels: pd.DataFrame) -> pd.DataFrame:
    sig = labels[labels["label_name"].isin(SIG_TYPES)].copy()
    all_by_session = {s: np.sort(g["onset"].to_numpy(float))
                      for s, g in labels.groupby("name")}
    sig = sig.sort_values(["name", "onset", "offset", "label_name"]).reset_index(drop=True)
    rows = []
    for session, g in sig.groupby("name", sort=True):
        g = g.reset_index(drop=True)
        onsets = g["onset"].to_numpy(float)
        offsets = g["offset"].to_numpy(float)
        types = g["label_name"].to_numpy()
        type_onsets = {t: np.sort(onsets[types == t]) for t in SIG_TYPES}
        rec_dur = float(g["recording_duration"].iloc[0])
        all_onsets = all_by_session[session]
        snrs = g["snr_db"].to_numpy(float)
        session_median_snr = float(np.nanmedian(snrs)) if np.isfinite(snrs).any() else math.nan
        durs_all = offsets - onsets
        session_median_duration = float(np.nanmedian(durs_all))
        for i in range(len(g)):
            a_type = types[i]
            onset, offset = float(onsets[i]), float(offsets[i])
            dur = offset - onset
            same = type_onsets[a_type]

            def other_count(lo, hi, lo_open=False, hi_open=False):
                return (count_in(onsets, lo, hi, lo_open, hi_open)
                        - count_in(same, lo, hi, lo_open, hi_open))

            def other_any_excluding(lo, hi, excluded_types):
                # any onset in [lo, hi] whose type is not A and not excluded
                lo_i = np.searchsorted(onsets, lo, side="left")
                hi_i = np.searchsorted(onsets, hi, side="right")
                for j in range(lo_i, hi_i):
                    if types[j] != a_type and types[j] not in excluded_types:
                        return 1
                return 0

            # max overlap fraction with any other signature whistle
            max_overlap = 0.0
            # scan all earlier boxes: a long earlier box can overlap A even
            # when the immediately preceding box ends before A starts
            for j in range(i):
                if offsets[j] > onset:
                    ov = min(offset, offsets[j]) - max(onset, onsets[j])
                    if ov > 0:
                        max_overlap = max(max_overlap, ov / min(dur, offsets[j] - onsets[j]))
            j = i + 1
            while j < len(g) and onsets[j] < offset:
                ov = min(offset, offsets[j]) - max(onset, onsets[j])
                if ov > 0:
                    max_overlap = max(max_overlap, ov / min(dur, offsets[j] - onsets[j]))
                j += 1

            # first cross-type onset in primary window
            lo_i = np.searchsorted(onsets, offset + 0.5, side="left")
            hi_i = np.searchsorted(onsets, offset + 2.0, side="right")
            first_b, first_b_onset, first_b_snr, first_b_duration = None, math.inf, math.nan, math.nan
            for j in range(lo_i, hi_i):
                if types[j] != a_type and onsets[j] < first_b_onset:
                    first_b, first_b_onset = types[j], float(onsets[j])
                    first_b_snr = float(snrs[j])
                    first_b_duration = float(offsets[j] - onsets[j])
            # first cross-type label SNR in placebo window (annotation probe)
            placebo_b_snr = math.nan
            placebo_b_duration = math.nan
            plo = np.searchsorted(onsets, offset + 5.0, side="right")
            phi = np.searchsorted(onsets, offset + 10.0, side="right")
            for j in range(plo, phi):
                if types[j] != a_type:
                    placebo_b_snr = float(snrs[j])
                    placebo_b_duration = float(offsets[j] - onsets[j])
                    break

            # prior labeled signature gap (any type incl. A); none -> onset
            lo_i_gap = np.searchsorted(onsets, onset, side="left")
            hi_i_gap = np.searchsorted(onsets, onset, side="right")
            if hi_i_gap - lo_i_gap > 1:
                prior_gap = 0.0
            elif lo_i_gap > 0:
                prior_gap = onset - float(onsets[lo_i_gap - 1])
            else:
                prior_gap = onset
            lo_a = np.searchsorted(all_onsets, onset, side="left")
            hi_a = np.searchsorted(all_onsets, onset, side="right")
            if hi_a - lo_a > 1:
                prior_any_gap = 0.0
            elif lo_a > 0:
                prior_any_gap = onset - float(all_onsets[lo_a - 1])
            else:
                prior_any_gap = onset

            cross_before = onsets[(onsets < onset) & (types != a_type)]
            if len(cross_before):
                since_cross = onset - float(cross_before.max())
                no_cross = 0.0
            else:
                since_cross, no_cross = 300.0, 1.0

            pair_ny = {"SW_Yosefa"} if a_type == "SW_Nana" else (
                {"SW_Nana"} if a_type == "SW_Yosefa" else set())
            pair_nd = {"SW_Dana"} if a_type == "SW_Neo" else (
                {"SW_Neo"} if a_type == "SW_Dana" else set())

            rows.append({
                "split": g["split"].iloc[i],
                "index": int(g["index"].iloc[i]),
                "session": session,
                "day": parse_day(session),
                "a_type": a_type,
                "onset": onset,
                "offset": offset,
                "duration": dur,
                "snr_db": float(g["snr_db"].iloc[i]),
                "rec_dur": rec_dur,
                "progress": onset / rec_dur if rec_dur > 0 else math.nan,
                "prior_same_5": count_in(same, onset - 5.0, onset, lo_open=True, hi_open=True),
                "prior_same_10": count_in(same, onset - 10.0, onset, lo_open=True, hi_open=True),
                "prior_same_20": count_in(same, onset - 20.0, onset, lo_open=True, hi_open=True),
                "other60": other_count(onset - 60.0, onset, hi_open=True),
                "same_60_10": count_in(same, onset - 60.0, onset - 10.0, hi_open=True),
                "log_since_cross": math.log1p(min(since_cross, 300.0)),
                "no_cross_yet": no_cross,
                "cross10": other_count(onset - 10.0, onset, hi_open=True),
                "max_overlap": max_overlap,
                "y": int(first_b is not None),
                "first_b": first_b,
                "first_b_snr": first_b_snr,
                "first_b_duration": first_b_duration,
                "placebo_b_snr": placebo_b_snr,
                "placebo_b_duration": placebo_b_duration,
                "prior_gap": prior_gap,
                "prior_any_gap": prior_any_gap,
                "other_180_60": other_count(onset - 180.0, onset - 60.0, hi_open=True),
                "same_180_60": count_in(same, onset - 180.0, onset - 60.0, hi_open=True),
                "all_180_60": count_in(all_onsets, onset - 180.0, onset - 60.0, hi_open=True),
                "nsw_180_60": (count_in(all_onsets, onset - 180.0, onset - 60.0, hi_open=True)
                               - count_in(onsets, onset - 180.0, onset - 60.0, hi_open=True)),
                "any60": count_in(all_onsets, onset - 60.0, onset, hi_open=True),
                "progress2": (onset / rec_dur) ** 2 if rec_dur > 0 else math.nan,
                "duration2": dur ** 2,
                "snr2": float(g["snr_db"].iloc[i]) ** 2,
                "session_density": len(g) / rec_dur * 60.0 if rec_dur > 0 else math.nan,
                "all60": count_in(all_onsets, onset - 60.0, onset, hi_open=True),
                "all10": count_in(all_onsets, onset - 10.0, onset, hi_open=True),
                "session_median_snr": session_median_snr,
                "session_median_duration": session_median_duration,
                "whistle_type": str(g["whistle_type"].iloc[i]) if "whistle_type" in g else "",
                "y_any_placebo": int(count_in(onsets, offset + 5.0, offset + 10.0, lo_open=True) > 0),
                "y_any_pre": int(count_in(onsets, offset - 10.0, offset - 5.0, hi_open=True) > 0),
                "y_bin_05_10": int(other_count(offset + 0.5, offset + 1.0, hi_open=True) > 0),
                "y_bin_10_15": int(other_count(offset + 1.0, offset + 1.5, hi_open=True) > 0),
                "y_bin_15_20": int(other_count(offset + 1.5, offset + 2.0) > 0),
                "y_bin_2_4": int(other_count(offset + 2.0, offset + 4.0, lo_open=True) > 0),
                "y_bin_4_8": int(other_count(offset + 4.0, offset + 8.0, lo_open=True) > 0),
                "y_placebo": int(other_count(offset + 5.0, offset + 10.0, lo_open=True) > 0),
                "y_pre": int(other_count(offset - 10.0, offset - 5.0, hi_open=True) > 0),
                "y_same": int(count_in(same, offset + 0.5, offset + 2.0) > 0),
                "y_excl_ny": other_any_excluding(offset + 0.5, offset + 2.0, pair_ny),
                "y_excl_nd": other_any_excluding(offset + 0.5, offset + 2.0, pair_nd),
                "y_excl_both": other_any_excluding(offset + 0.5, offset + 2.0, pair_ny | pair_nd),
                "y_excl_ny_types": other_any_excluding(
                    offset + 0.5, offset + 2.0, {"SW_Nana", "SW_Yosefa"}),
                "other_during": int(other_count(onset, offset + 0.5, hi_open=True) > 0),
                "same_before_b": int(
                    first_b is not None
                    and count_in(same, offset, first_b_onset, hi_open=True) > 0),
            })
    return pd.DataFrame(rows)


def eligible(df: pd.DataFrame, window: float = 10.0) -> pd.DataFrame:
    ok = (
        np.isfinite(df["onset"]) & np.isfinite(df["offset"])
        & (df["offset"] > df["onset"])
        & (df["onset"] >= window)
        & (df["offset"] + 2.0 <= df["rec_dur"])
        & np.isfinite(df["duration"]) & np.isfinite(df["snr_db"]) & np.isfinite(df["net_sweep"])
        & (df["max_overlap"] < 0.5)
    )
    return df[ok].copy()


# ---------------------------------------------------------------------------
# Baseline: ridge logistic regression, train only
# ---------------------------------------------------------------------------

def design(df: pd.DataFrame, means=None, sds=None, features=None, subtypes=None):
    num = df[features or NUM_FEATURES].to_numpy(float)
    if means is None:
        means, sds = num.mean(axis=0), num.std(axis=0)
        sds = np.where(sds > 0, sds, 1.0)
    num = (num - means) / sds
    onehot = np.zeros((len(df), len(SIG_TYPES)))
    type_idx = {t: k for k, t in enumerate(SIG_TYPES)}
    for i, t in enumerate(df["a_type"]):
        onehot[i, type_idx[t]] = 1.0
    parts = [np.ones(len(df)), onehot, num]
    if subtypes:
        sub_onehot = np.zeros((len(df), len(subtypes)))
        sub_idx = {t: k for k, t in enumerate(subtypes)}
        for i, t in enumerate(df["whistle_type"]):
            if t in sub_idx:
                sub_onehot[i, sub_idx[t]] = 1.0
        parts.append(sub_onehot)
    X = np.column_stack(parts)
    return X, means, sds


def fit_ridge_logistic(X: np.ndarray, y: np.ndarray, lam: float = RIDGE) -> np.ndarray:
    beta = np.zeros(X.shape[1])
    pen = np.eye(X.shape[1]) * lam
    pen[0, 0] = 0.0
    for _ in range(100):
        eta = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-eta))
        grad = X.T @ (y - p) - pen @ beta
        w = np.maximum(p * (1 - p), 1e-9)
        hess = (X.T * w) @ X + pen
        step = np.linalg.solve(hess, grad)
        beta = beta + step
        if np.max(np.abs(step)) < 1e-10:
            break
    return beta


def baseline_predict(train: pd.DataFrame, target: pd.DataFrame, ycol: str,
                     features=None, subtypes=False) -> np.ndarray:
    cats = sorted(train["whistle_type"].unique()) if subtypes else None
    Xtr, means, sds = design(train, features=features, subtypes=cats)
    beta = fit_ridge_logistic(Xtr, train[ycol].to_numpy(float))
    Xte, _, _ = design(target, means, sds, features=features, subtypes=cats)
    eta = np.clip(Xte @ beta, -30, 30)
    return 1.0 / (1.0 + np.exp(-eta))


# ---------------------------------------------------------------------------
# Stratified contrast estimator
# ---------------------------------------------------------------------------

def strata_table(df: pd.DataFrame, ycol: str, pcol: str = "p",
                 group_cols=("session", "a_type")) -> pd.DataFrame:
    recs = []
    for key, g in df.groupby(list(group_cols), sort=True):
        session, a_type = g["session"].iloc[0], g["a_type"].iloc[0]
        e, c = g[g["exposed"]], g[~g["exposed"]]
        if len(e) == 0 or len(c) == 0:
            continue
        recs.append({
            "session": session, "day": g["day"].iloc[0], "a_type": a_type,
            "n1": len(e), "n0": len(c),
            "w": len(e) * len(c) / (len(e) + len(c)),
            "diff_adj": (e[ycol] - e[pcol]).mean() - (c[ycol] - c[pcol]).mean(),
            "diff_raw": e[ycol].mean() - c[ycol].mean(),
            "y1": int(e[ycol].sum()), "y0": int(c[ycol].sum()),
            "resid1": (e[ycol] - e[pcol]).to_numpy(),
            "resid0": (c[ycol] - c[pcol]).to_numpy(),
        })
    return pd.DataFrame(recs)


def weighted_rd(st: pd.DataFrame, col: str = "diff_adj") -> float:
    if len(st) == 0:
        return math.nan
    return float(np.sum(st["w"] * st[col]) / np.sum(st["w"]))


def bootstrap_ci(st: pd.DataFrame, group_col: str, rng: np.random.Generator,
                 reps: int = BOOT_REPS):
    groups = st[group_col].unique()
    gidx = {g: k for k, g in enumerate(groups)}
    stratum_group = np.array([gidx[g] for g in st[group_col]])
    w, diff = st["w"].to_numpy(float), st["diff_adj"].to_numpy(float)
    vals = np.empty(reps)
    for r in range(reps):
        mult = np.bincount(rng.integers(0, len(groups), len(groups)),
                           minlength=len(groups)).astype(float)
        sw = mult[stratum_group] * w
        vals[r] = np.sum(sw * diff) / np.sum(sw)
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)), vals


def permutation_p(st: pd.DataFrame, rng: np.random.Generator,
                  reps: int = PERM_REPS):
    observed = weighted_rd(st)
    numer = np.zeros(reps)
    denom = float(np.sum(st["w"]))
    for _, s in st.iterrows():
        resid = np.concatenate([s["resid1"], s["resid0"]])
        n1, n = int(s["n1"]), len(resid)
        keys = rng.random((reps, n))
        chosen = np.argpartition(keys, n1 - 1, axis=1)[:, :n1]
        sum1 = resid[chosen].sum(axis=1)
        diff = sum1 / n1 - (resid.sum() - sum1) / (n - n1)
        numer += float(s["w"]) * diff
    null = numer / denom
    p_two = (1 + np.sum(np.abs(null) >= abs(observed))) / (reps + 1)
    p_one = (1 + np.sum(null >= observed)) / (reps + 1)
    return float(p_two), float(p_one), null


def contrast(df: pd.DataFrame, ycol: str = "y", pcol: str = "p",
             group_cols=("session", "a_type")) -> dict:
    st = strata_table(df, ycol, pcol, group_cols)
    return {
        "n": int(len(df)), "n1": int(df["exposed"].sum()),
        "n0": int((~df["exposed"]).sum()), "outcomes": int(df[ycol].sum()),
        "strata": int(len(st)),
        "sn": int(st["n1"].sum() + st["n0"].sum()) if len(st) else 0,
        "sn1": int(st["n1"].sum()) if len(st) else 0,
        "sn0": int(st["n0"].sum()) if len(st) else 0,
        "soutcomes": int(st["y1"].sum() + st["y0"].sum()) if len(st) else 0,
        "sessions": int(st["session"].nunique()) if len(st) else 0,
        "days": int(st["day"].nunique()) if len(st) else 0,
        "raw": weighted_rd(st, "diff_raw"), "adj": weighted_rd(st),
        "st": st,
    }


def fmt(x, nd=4):
    return "nan" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:+.{nd}f}"


# ---------------------------------------------------------------------------
# Net-sweep tercile exposure
# ---------------------------------------------------------------------------

def assign_tercile_arms(elig: pd.DataFrame, value_col: str = "net_sweep",
                        overall: bool = False, quantile_pair=(1/3, 2/3)):
    """Set exposed (above upper cut), comparison (at/below lower cut),
    dose1 (middle). Cuts frozen from train, within A type unless overall;
    types with <90 eligible train rows or non-increasing cuts fall back
    to overall train cuts. Returns (cuts dict, fallback types)."""
    train = elig[elig["split"] == "train"]
    # round cuts to 9 decimals: float quantile interpolation can put a
    # training whistle exactly on a cut, making arm assignment version-
    # dependent (maintainer review PR #33, as in h52_initial_slope.py)
    overall_cuts = tuple(round(float(x), 9) for x in train[value_col].quantile(list(quantile_pair)).to_numpy(float))
    cuts, fallback = {}, []
    for a_type in SIG_TYPES:
        sub = train[train["a_type"] == a_type][value_col]
        if overall:
            cuts[a_type] = overall_cuts
            continue
        c = tuple(round(float(x), 9) for x in sub.quantile(list(quantile_pair)).to_numpy(float)) if len(sub) else (math.nan, math.nan)
        if len(sub) < 90 or not (c[0] < c[1]):
            cuts[a_type] = overall_cuts
            fallback.append(a_type)
        else:
            cuts[a_type] = c
    lo = elig["a_type"].map(lambda t: cuts[t][0]).to_numpy(float)
    hi = elig["a_type"].map(lambda t: cuts[t][1]).to_numpy(float)
    v = elig[value_col].to_numpy(float)
    elig["exposed"] = v > hi
    elig["comparison"] = v <= lo
    elig["dose1"] = ~(elig["exposed"] | elig["comparison"])
    return cuts, fallback


# ---------------------------------------------------------------------------
# Independent plain-loop recount (no shared code with the pipeline above)
# ---------------------------------------------------------------------------

def plain_recount(labels_path: Path, f0_path: Path) -> dict:
    """Independent recount: own CSV parsing, contour cleaning, terciles."""
    sig = set(SIG_TYPES)
    # contours per (split, index), plain loops
    frames = defaultdict(list)
    with f0_path.open(newline="") as f:
        for row in csv.DictReader(f):
            conf, hz, tt = float(row["f0_conf"]), float(row["f0_hz"]), float(row["f0_time"])
            if conf >= 0.2 and hz > 0 and math.isfinite(tt) and math.isfinite(hz):
                frames[(row["split"], int(row["index"]))].append(
                    (int(row["frame"]), tt, 12.0 * math.log2(hz / 1000.0)))
    net = {}
    for key, pts in frames.items():
        pts.sort()
        if len(pts) < 5 or pts[-1][1] - pts[0][1] < 0.200 - 1e-12:
            continue
        clean = [pts[0][1:]]
        pending = None
        for _, tt, val in pts[1:]:
            if abs(val - clean[-1][1]) <= 4.0:
                clean.append((tt, val)); pending = None
            elif pending is not None and abs(val - pending) <= 2.0:
                clean.append((tt, val)); pending = None
            else:
                pending = val
        if len(clean) < 5:
            continue
        t0 = clean[0][0]
        dur = clean[-1][0] - t0
        if dur < 0.200 - 1e-12:
            continue
        n_bins = int(math.floor((dur + 1e-12) / 0.020)) + 1
        if n_bins < 11:
            continue
        bins, idx, last = [], 0, clean[0][1]
        for b in range(n_bins):
            hi = t0 + b * 0.020 + 1e-9
            lo = t0 + (b - 1) * 0.020 + 1e-9 if b > 0 else t0 - 1e-9
            vals = []
            while idx < len(clean) and clean[idx][0] <= hi:
                if clean[idx][0] > lo:
                    vals.append(clean[idx][1])
                idx += 1
            if vals:
                vals.sort()
                m = len(vals)
                last = vals[m // 2] if m % 2 else 0.5 * (vals[m // 2 - 1] + vals[m // 2])
            bins.append(last)
        q = max(1, len(bins) // 4)
        def med(v):
            v = sorted(v); m = len(v)
            return v[m // 2] if m % 2 else 0.5 * (v[m // 2 - 1] + v[m // 2])
        net[key] = med(bins[-q:]) - med(bins[:q])

    by_session = defaultdict(list)
    with labels_path.open(newline="") as f:
        for row in csv.DictReader(f):
            if row["label_name"] in sig:
                by_session[row["name"]].append(row)

    def elig_row(split, index, onset, offset, rec_dur, snr, a_type, parsed):
        if not (offset > onset and onset >= 10.0 and offset + 2.0 <= rec_dur
                and math.isfinite(snr) and (split, index) in net):
            return False
        for _, _, t2, on2, off2, _, _ in parsed:
            if on2 == onset and off2 == offset and t2 == a_type:
                continue
            ov = min(offset, off2) - max(onset, on2)
            if ov > 0 and ov / min(offset - onset, off2 - on2) >= 0.5:
                return False
        return True

    # eligible rows all splits (train needed for terciles)
    elig_rows = []  # split, session, a_type, net, y
    for session, rows in by_session.items():
        parsed = [(r["split"], int(r["index"]), r["label_name"], float(r["onset"]),
                   float(r["offset"]), float(r["recording_duration"]),
                   float(r["snr_db"]) if r["snr_db"] else math.nan) for r in rows]
        for split, index, a_type, onset, offset, rec_dur, snr in parsed:
            if not elig_row(split, index, onset, offset, rec_dur, snr, a_type, parsed):
                continue
            y = int(any(t2 != a_type and offset + 0.5 <= on2 <= offset + 2.0
                        for _, _, t2, on2, _, _, _ in parsed))
            elig_rows.append((split, session, a_type, net[(split, index)], y))

    def quantile(vals, q):
        vals = sorted(vals)
        pos = q * (len(vals) - 1)
        lo_i, hi_i = int(math.floor(pos)), int(math.ceil(pos))
        if lo_i == hi_i:
            return vals[lo_i]
        return vals[lo_i] + (vals[hi_i] - vals[lo_i]) * (pos - lo_i)

    train_vals = [v for sp, _, _, v, _ in elig_rows if sp == "train"]
    overall = (round(quantile(train_vals, 1/3), 9), round(quantile(train_vals, 2/3), 9))
    cuts = {}
    for a_type in SIG_TYPES:
        vals = [v for sp, _, t, v, _ in elig_rows if sp == "train" and t == a_type]
        c = (round(quantile(vals, 1/3), 9), round(quantile(vals, 2/3), 9)) if vals else (math.nan, math.nan)
        cuts[a_type] = overall if len(vals) < 90 or not c[0] < c[1] else c

    n_elig = n_exp = n_comp = n_mid = n_out = 0
    strata = {}
    for split, session, a_type, v, y in elig_rows:
        if split == "train":
            continue
        n_elig += 1
        n_out += y
        lo_c, hi_c = cuts[a_type]
        if v > hi_c:
            n_exp += 1; arm = 1
        elif v <= lo_c:
            n_comp += 1; arm = 0
        else:
            n_mid += 1
            continue
        st = strata.setdefault((session, a_type), [0, 0, 0, 0])
        if arm == 1:
            st[0] += 1; st[1] += y
        else:
            st[2] += 1; st[3] += y
    num = den = 0.0
    n_strata = 0
    for n1, y1, n0, y0 in strata.values():
        if n1 and n0:
            w = n1 * n0 / (n1 + n0)
            num += w * (y1 / n1 - y0 / n0)
            den += w
            n_strata += 1
    return {"eligible": n_elig, "exposed": n_exp, "comparison": n_comp,
            "dose1": n_mid, "outcomes": n_out, "strata": n_strata,
            "raw_rd": num / den if den else math.nan}


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("export_dir", help="OpenWhistle classification-unbalanced export dir")
    args = ap.parse_args()
    t_start = time.time()
    rng = np.random.default_rng(SEED)

    labels_path = Path(args.export_dir) / "labels.csv"
    digest = sha256(labels_path)
    print(f"labels.csv sha256 {digest}")
    if digest != EXPECTED_SHA:
        print("CHECKSUM MISMATCH: refusing to score", file=sys.stderr)
        return 2
    f0_path = Path(args.export_dir) / "f0.csv"
    f0_digest = sha256(f0_path)
    print(f"f0.csv sha256 {f0_digest}")
    if f0_digest != EXPECTED_F0_SHA:
        print("F0 CHECKSUM MISMATCH: refusing to score", file=sys.stderr)
        return 2
    labels = pd.read_csv(labels_path)
    print(f"labels rows {len(labels)} splits "
          + ", ".join(f"{k}={v}" for k, v in labels['split'].value_counts().sort_index().items()))

    opp = build_opportunities(labels)
    f0 = pd.read_csv(f0_path, dtype={"split": str})
    feats = contour_features(f0, 0.2)
    feats50 = contour_features(f0, 0.5)
    for col in ["net_sweep", "net_sweep_100ms", "f_start", "fm_extent",
                "max_drop", "drop_ind", "contour_bins"]:
        opp[col] = [feats.get((sp, ix), {}).get(col, math.nan)
                    for sp, ix in zip(opp["split"], opp["index"])]
    opp["net_sweep_conf50"] = [feats50.get((sp, ix), {}).get("net_sweep", math.nan)
                               for sp, ix in zip(opp["split"], opp["index"])]
    elig = eligible(opp)
    cuts, fallback = assign_tercile_arms(elig)
    print("\n== Net-sweep exposure ==")
    print("  exposed: net sweep above type train upper tercile (upsweeping); "
          "comparison: at/below lower tercile (downsweeping); middle dose only")
    for a_type in SIG_TYPES:
        sub = elig[(elig["split"] == "train") & (elig["a_type"] == a_type)]
        print(f"  {a_type}: train eligible {len(sub)}, cuts "
              f"[{cuts[a_type][0]:+.3f}, {cuts[a_type][1]:+.3f}] st"
              f"{' (overall fallback)' if a_type in fallback else ''}")

    print("\n== Attrition ==")
    for split in ["train", "validation", "test"]:
        lab = labels[labels["split"] == split]
        sig_n = int(lab["label_name"].isin(SIG_TYPES).sum())
        e = elig[elig["split"] == split]
        print(f"{split}: labeled {len(lab)}, signature {sig_n}, eligible {len(e)} "
              f"(upsweeping {int(e['exposed'].sum())}, middle {int(e['dose1'].sum())}, "
              f"comparison {int(e['comparison'].sum())}), sessions {e['session'].nunique()}")

    train = elig[elig["split"] == "train"].copy()
    held = elig[elig["split"] != "train"].copy()
    held_primary = held[held["exposed"] | held["comparison"]].copy()
    held_primary["p"] = baseline_predict(train, held_primary, "y")
    held["p"] = baseline_predict(train, held, "y")

    # baseline quality
    y = held_primary["y"].to_numpy(float)
    p = np.clip(held_primary["p"].to_numpy(float), 1e-9, 1 - 1e-9)
    ll = -np.mean(y * np.log2(p) + (1 - y) * np.log2(1 - p))
    brier = np.mean((y - p) ** 2)
    p_int = np.full(len(y), train["y"].mean())
    ll_int = -np.mean(y * np.log2(p_int) + (1 - y) * np.log2(1 - p_int))
    type_rate = train.groupby("a_type")["y"].mean()
    p_type = np.clip(held_primary["a_type"].map(type_rate).to_numpy(float), 1e-9, 1 - 1e-9)
    ll_type = -np.mean(y * np.log2(p_type) + (1 - y) * np.log2(1 - p_type))
    print(f"\nbaseline held-out: log-loss {ll:.4f} bits (intercept {ll_int:.4f}, "
          f"A-type {ll_type:.4f}), Brier {brier:.4f}, mean predicted {p.mean():.4f} "
          f"vs observed {y.mean():.4f}")

    primary = contrast(held_primary)
    st = primary["st"]
    ci_s = bootstrap_ci(st, "session", rng)
    ci_d = bootstrap_ci(st, "day", rng)
    p_two, p_one, _ = permutation_p(st, rng)
    print("\n== Primary (held-out validation+test, within session x A-type) ==")
    print(f"eligible held-out {len(held)} (upsweeping {int(held['exposed'].sum())}, "
          f"middle {int(held['dose1'].sum())}, downsweeping {int(held['comparison'].sum())}, "
          f"outcomes {int(held['y'].sum())}) in {held['session'].nunique()} sessions / "
          f"{held['day'].nunique()} days")
    print(f"primary strata opportunities {primary['sn']} (exposed {primary['sn1']}, "
          f"comparison {primary['sn0']}, outcomes {primary['soutcomes']}) in "
          f"{primary['strata']} strata, {primary['sessions']} sessions, {primary['days']} days")
    e, c = held_primary[held_primary["exposed"]], held_primary[held_primary["comparison"]]
    print(f"pooled rates: exposed {int(e['y'].sum())}/{len(e)} = {e['y'].mean():.4f}, "
          f"comparison {int(c['y'].sum())}/{len(c)} = {c['y'].mean():.4f}")
    print(f"raw RD {fmt(primary['raw'])}")
    print(f"adjusted RD {fmt(primary['adj'])}  session 95% CI [{fmt(ci_s[0])}, {fmt(ci_s[1])}]  "
          f"day 95% CI [{fmt(ci_d[0])}, {fmt(ci_d[1])}]")
    print(f"permutation p two-sided {p_two:.4f}, one-sided {p_one:.4f}")

    # equal-session / equal-day weighting
    for col in ["session", "day"]:
        per = st.groupby(col).apply(
            lambda g: np.sum(g["w"] * g["diff_adj"]) / np.sum(g["w"]))
        print(f"equal-{col} RD {fmt(float(per.mean()))} over {len(per)} {col}s")

    abstain = (primary["sessions"] < 30 or primary["sn1"] < 100
               or primary["sn0"] < 100 or primary["soutcomes"] < 20)
    print(f"abstention rule triggered: {abstain}")

    # dose terciles
    print("\n== Dose (net-sweep terciles) ==")
    dose_means = {}
    for name, col in [("downsweeping", "comparison"), ("middle", "dose1"),
                      ("upsweeping", "exposed")]:
        sub = held[held[col]]
        dose_means[col] = float((sub["y"] - sub["p"]).mean()) if len(sub) else math.nan
        print(f"net-sweep {name}: n {len(sub)}, outcomes {int(sub['y'].sum())} "
              f"({sub['y'].mean() if len(sub) else math.nan:.4f}), "
              f"net sweep mean {sub['net_sweep'].mean():+.3f} st, "
              f"mean residual {fmt(dose_means[col])}")
    d_df = held[held["dose1"] | held["comparison"]].copy()
    d_df["exposed"] = d_df["dose1"]
    d_res = contrast(d_df)
    print(f"middle vs downsweeping adjusted RD {fmt(d_res['adj'])} "
          f"(raw {fmt(d_res['raw'])}, strata {d_res['strata']}, sessions {d_res['sessions']})")

    # control outcomes, each with its own train-fit baseline
    print("\n== Latency / placebo / pre-window / same-type ==")
    controls = {}
    for ycol, label, subset in [
        ("y_bin_05_10", "latency [0.5,1.0)s", None),
        ("y_bin_10_15", "latency [1.0,1.5)s", None),
        ("y_bin_15_20", "latency [1.5,2.0]s", None),
        ("y_bin_2_4", "latency (2,4]s", None),
        ("y_bin_4_8", "latency (4,8]s", None),
        ("y_placebo", "placebo (5,10]s", "placebo"),
        ("y_pre", "pre-window [-10,-5)s", None),
        ("y_same", "same-type [0.5,2.0]s", None),
    ]:
        tr, he = train, held_primary
        if subset == "placebo":
            tr = train[train["offset"] + 10.0 <= train["rec_dur"]]
            he = held_primary[held_primary["offset"] + 10.0 <= held_primary["rec_dur"]].copy()
        he = he.copy()
        he["p"] = baseline_predict(tr, he, ycol)
        res = contrast(he, ycol)
        controls[ycol] = res
        print(f"{label}: n {res['n']} (strata opps {res['sn']}), outcomes {res['outcomes']}, "
              f"raw RD {fmt(res['raw'])}, adjusted RD {fmt(res['adj'])}")
    cross_minus_same = primary["adj"] - controls["y_same"]["adj"]
    print(f"cross-minus-same adjusted RD {fmt(cross_minus_same)}")

    # B-pool circular shifts (raw RD)
    print("\n== Local B-pool circular shifts (raw RD) ==")
    sig = labels[labels["label_name"].isin(SIG_TYPES)]
    session_rows = {s: g for s, g in sig.groupby("name")}
    for shift in [30.0, 60.0]:
        ys = []
        for _, r in held_primary.iterrows():
            g = session_rows[r["session"]]
            other = g[g["label_name"] != r["a_type"]]
            shifted = (other["onset"].to_numpy(float) + shift) % r["rec_dur"]
            ys.append(int(np.any((shifted >= r["offset"] + 0.5)
                                 & (shifted <= r["offset"] + 2.0))))
        tmp = held_primary.copy()
        tmp["y_shift"] = ys
        res = contrast(tmp, "y_shift")
        print(f"shift +{shift:.0f}s: raw RD {fmt(res['raw'])} "
              f"(real raw RD {fmt(primary['raw'])})")

    # pair exclusions and overlap sensitivities
    print("\n== Pair exclusions / overlap sensitivities ==")
    pair_results = {}
    for ycol, label in [("y_excl_ny", "exclude Nana-Yosefa outcomes"),
                        ("y_excl_nd", "exclude Neo-Dana outcomes"),
                        ("y_excl_both", "exclude both pairs")]:
        tmp = held_primary.copy()
        tmp["p"] = baseline_predict(train, tmp, ycol)
        res = contrast(tmp, ycol)
        pair_results[ycol] = res
        print(f"{label}: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary[~held_primary["a_type"].isin(["SW_Nana", "SW_Yosefa"])].copy()
    tmp["p"] = baseline_predict(train, tmp, "y_excl_ny_types")
    res = contrast(tmp, "y_excl_ny_types")
    pair_results["y_excl_ny_types"] = res
    print(f"exclude Nana/Yosefa as A or B: n {res['n']}, adjusted RD {fmt(res['adj'])}")

    tmp = held_primary[held_primary["max_overlap"] == 0].copy()
    res = contrast(tmp)
    print(f"no-overlap A only: n {res['n']}, adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary[(held_primary["other_during"] == 0)
                       & (held_primary["same_before_b"] == 0)].copy()
    res_clean = contrast(tmp)
    print(f"clean-turn only: n {res_clean['n']}, adjusted RD {fmt(res_clean['adj'])} "
          f"(raw {fmt(res_clean['raw'])})")

    # influence and split consistency
    print("\n== Influence / split consistency ==")
    split_adj = {}
    for split in ["validation", "test"]:
        res = contrast(held_primary[held_primary["split"] == split])
        split_adj[split] = res["adj"]
        print(f"{split}-only: n {res['n']}, adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    loo = {}
    for col in ["session", "day", "a_type"]:
        vals = []
        for val in sorted(st[col].unique()):
            sub = st[st[col] != val]
            if len(sub):
                vals.append((weighted_rd(sub), val))
        loo[col] = vals
        lo, hi = min(vals), max(vals)
        print(f"leave-one-{col}-out adjusted RD range [{fmt(lo[0])} without {lo[1]}, "
              f"{fmt(hi[0])} without {hi[1]}]")

    print("\nper-type primary counts:")
    for a_type in SIG_TYPES:
        sub = held_primary[held_primary["a_type"] == a_type]
        st_t = st[st["a_type"] == a_type]
        print(f"  {a_type}: n {len(sub)} (exposed {int(sub['exposed'].sum())}, "
              f"comparison {int(sub['comparison'].sum())}, outcomes {int(sub['y'].sum())}), "
              f"strata {len(st_t)}, stratum-weighted adj RD "
              f"{fmt(weighted_rd(st_t)) if len(st_t) else 'nan'}")

    print("\ncounterexample strata (most negative / positive contributions):")
    st_sorted = st.assign(contrib=st["w"] * st["diff_adj"]).sort_values("contrib")
    for _, s in pd.concat([st_sorted.head(3), st_sorted.tail(3)]).iterrows():
        print(f"  {s['session']} {s['a_type']}: n1 {int(s['n1'])}, n0 {int(s['n0'])}, "
              f"diff_adj {fmt(s['diff_adj'])}, contribution {fmt(s['contrib'])}")

    # exploratory exposure definitions / windows
    print("\n== Exploratory sensitivities (cannot rescue a failure) ==")
    for label, kwargs in [
            ("overall terciles", {"overall": True}),
            ("median split within type", {"quantile_pair": (0.5, 0.5)}),
            ("quartile contrast within type", {"quantile_pair": (0.25, 0.75)}),
            ("first/last-100ms net sweep terciles", {"value_col": "net_sweep_100ms"})]:
        e_all = elig.copy()
        if kwargs.get("quantile_pair") == (0.5, 0.5):
            # median split: exposed above type train median, comparison at/below
            med = e_all[e_all["split"] == "train"].groupby("a_type")["net_sweep"].median()
            e_all["exposed"] = e_all["net_sweep"] > e_all["a_type"].map(med)
            e_all["comparison"] = ~e_all["exposed"]
            e_all["dose1"] = False
        else:
            assign_tercile_arms(e_all, **kwargs)
        tr = e_all[e_all["split"] == "train"]
        he = e_all[(e_all["split"] != "train")
                   & (e_all["exposed"] | e_all["comparison"])].copy()
        he["p"] = baseline_predict(tr, he, "y")
        res = contrast(he)
        print(f"{label}: n {res['n']} (exposed {res['n1']}, comparison {res['n0']}), "
              f"adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    e50 = opp[np.isfinite(opp["net_sweep_conf50"])].copy()
    e50["net_sweep"] = e50["net_sweep_conf50"]
    e50 = eligible(e50)
    assign_tercile_arms(e50)
    tr = e50[e50["split"] == "train"]
    he = e50[(e50["split"] != "train") & (e50["exposed"] | e50["comparison"])].copy()
    he["p"] = baseline_predict(tr, he, "y")
    res = contrast(he)
    print(f"f0_conf>=0.5 contour terciles: n {res['n']} (exposed {res['n1']}, "
          f"comparison {res['n0']}), adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y_bin_05_10")
    res = contrast(tmp, "y_bin_05_10")
    print(f"outcome window [0.5,1.0)s only: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary.copy()
    tmp["y_05_4"] = ((tmp["y"] == 1) | (tmp["y_bin_2_4"] == 1)).astype(int)
    tr = train.copy()
    tr["y_05_4"] = ((tr["y"] == 1) | (tr["y_bin_2_4"] == 1)).astype(int)
    tmp["p"] = baseline_predict(tr, tmp, "y_05_4")
    res = contrast(tmp, "y_05_4")
    print(f"outcome window [0.5,4.0]s: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")

    # continuous net-sweep secondary: stratum-demeaned residual slope per +3 st
    print("\n== Continuous net-sweep secondary ==")
    hp_all = held.copy()
    num = den = 0.0
    for _, g in hp_all.groupby(["session", "a_type"]):
        if len(g) < 2:
            continue
        x = g["net_sweep"].to_numpy(float) / 3.0
        r = (g["y"] - g["p"]).to_numpy(float)
        num += float(np.sum((x - x.mean()) * (r - r.mean())))
        den += float(np.sum((x - x.mean()) ** 2))
    print(f"within-stratum residual slope per +3 semitones net sweep: {fmt(num / den if den else math.nan)}")

    # annotation-bias probes
    print("\n== Measurement/annotation-bias probes ==")
    probe = {}
    for ycol, label, subset in [("y_any_placebo", "any-label placebo (5,10]s", "placebo"),
                                ("y_any_pre", "any-label pre-window [-10,-5)s", None)]:
        tr, he = train, held_primary
        if subset == "placebo":
            tr = train[train["offset"] + 10.0 <= train["rec_dur"]]
            he = held_primary[held_primary["offset"] + 10.0 <= held_primary["rec_dur"]]
        he = he.copy()
        he["p"] = baseline_predict(tr, he, ycol)
        res = contrast(he, ycol)
        probe[ycol] = res
        print(f"{label}: n {res['n']}, outcomes {res['outcomes']}, "
              f"raw RD {fmt(res['raw'])}, adjusted RD {fmt(res['adj'])}")
    for col, label, unit in [("first_b_duration", "first B duration in [0.5,2.0]s", "s"),
                             ("placebo_b_duration", "first cross-type duration in (5,10]s", "s"),
                             ("first_b_snr", "first B SNR in [0.5,2.0]s", "dB"),
                             ("placebo_b_snr", "first cross-type SNR in (5,10]s", "dB")]:
        e_b = held_primary[held_primary["exposed"]][col].dropna()
        c_b = held_primary[held_primary["comparison"]][col].dropna()
        print(f"{label}: after upsweeping A mean {e_b.mean():.2f} {unit} (n {len(e_b)}), "
              f"after downsweeping A mean {c_b.mean():.2f} {unit} (n {len(c_b)}), "
              f"diff {fmt(float(e_b.mean() - c_b.mean()), 2)} {unit}")
    print(f"net sweep mean: exposed {held[held['exposed']]['net_sweep'].mean():+.3f} st, "
          f"middle {held[held['dose1']]['net_sweep'].mean():+.3f} st, "
          f"comparison {held[held['comparison']]['net_sweep'].mean():+.3f} st; "
          f"ending-drop share exposed {held[held['exposed']]['drop_ind'].mean():.3f} vs "
          f"comparison {held[held['comparison']]['drop_ind'].mean():.3f}; "
          f"FM extent mean exposed {held[held['exposed']]['fm_extent'].mean():.2f} st vs "
          f"comparison {held[held['comparison']]['fm_extent'].mean():.2f} st")

    density_features = NUM_FEATURES + ["all60", "all10"]
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y", features=density_features)
    res_density = contrast(tmp)
    print(f"primary + labeled-density baseline: adjusted RD {fmt(res_density['adj'])} "
          f"(raw {fmt(res_density['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(
        train, tmp, "y",
        features=NUM_FEATURES + ["progress2", "session_median_duration", "session_median_snr"])
    res_phase = contrast(tmp)
    print(f"primary + session-phase/session-median baseline: adjusted RD {fmt(res_phase['adj'])} "
          f"(raw {fmt(res_phase['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y", subtypes=True)
    res_subtype = contrast(tmp)
    print(f"primary + subtype-adjusted baseline: adjusted RD {fmt(res_subtype['adj'])} "
          f"(raw {fmt(res_subtype['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y",
                                features=NUM_FEATURES + ["duration2", "snr2"])
    res_quad = contrast(tmp)
    print(f"primary + duration/SNR-quadratic baseline: adjusted RD {fmt(res_quad['adj'])} "
          f"(raw {fmt(res_quad['raw'])})")
    # duration/SNR matching: session x type x train tercile bins
    tmp = held_primary.copy()
    for col, bincol in [("duration", "dur_bin"), ("snr_db", "snr_bin")]:
        cuts_q = np.round(train[col].quantile([1/3, 2/3]).to_numpy(float), 9)
        tmp[bincol] = np.digitize(tmp[col].to_numpy(float), cuts_q)
    res_match = contrast(tmp, group_cols=("session", "a_type", "dur_bin", "snr_bin"))
    print(f"duration/SNR-matched strata: n {res_match['n']} "
          f"(strata opps {res_match['sn']}, strata {res_match['strata']}), "
          f"adjusted RD {fmt(res_match['adj'])} (raw {fmt(res_match['raw'])})")
    acoustic = {}
    for label, extra in [
            ("ending-drop-adjusted", ["drop_ind", "max_drop"]),
            ("FM-extent-adjusted", ["fm_extent"]),
            ("start-pitch/contour-length-adjusted", ["f_start", "contour_bins"])]:
        tmp = held_primary.copy()
        tmp["p"] = baseline_predict(train, tmp, "y", features=NUM_FEATURES + extra)
        acoustic[label] = contrast(tmp)
        print(f"primary + {label} baseline: adjusted RD {fmt(acoustic[label]['adj'])} "
              f"(raw {fmt(acoustic[label]['raw'])})")
    print(f"A duration mean: exposed {held[held['exposed']]['duration'].mean():.3f} s vs "
          f"comparison {held[held['comparison']]['duration'].mean():.3f} s; "
          f"A SNR mean: exposed {held[held['exposed']]['snr_db'].mean():.2f} dB vs "
          f"comparison {held[held['comparison']]['snr_db'].mean():.2f} dB")

    # B identity secondary
    print("\n== B identity secondary ==")
    train_b = train[train["y"] == 1]
    held_b = held_primary[held_primary["y"] == 1].copy()
    # restrict to primary-strata opportunities
    strata_keys = set(zip(st["session"], st["a_type"]))
    in_strata_mask = np.array(
        [k in strata_keys for k in zip(held_b["session"], held_b["a_type"])])
    held_b = held_b[in_strata_mask]
    alpha = 1.0
    gains, top_base, top_exp = [], 0, 0
    gain_by_session = defaultdict(list)
    for _, r in held_b.iterrows():
        others = [t for t in SIG_TYPES if t != r["a_type"]]
        base_counts = np.array([np.sum((train_b["a_type"] == r["a_type"])
                                       & (train_b["first_b"] == t)) for t in others], float)
        exp_mask = train_b["exposed"] if r["exposed"] else train_b["comparison"]
        exp_counts = np.array([np.sum((train_b["a_type"] == r["a_type"]) & exp_mask
                                      & (train_b["first_b"] == t)) for t in others], float)
        p_base = (base_counts + alpha) / (base_counts.sum() + alpha * len(others))
        p_exp = (exp_counts + alpha) / (exp_counts.sum() + alpha * len(others))
        k = others.index(r["first_b"])
        gain = math.log2(p_exp[k]) - math.log2(p_base[k])
        gains.append(gain)
        gain_by_session[r["session"]].append(gain)
        top_base += int(others[int(np.argmax(p_base))] == r["first_b"])
        top_exp += int(others[int(np.argmax(p_exp))] == r["first_b"])
    gains = np.array(gains)
    sessions_b = list(gain_by_session)
    boot = []
    for _ in range(BOOT_REPS):
        pick = rng.integers(0, len(sessions_b), len(sessions_b))
        vals = [g for i in pick for g in gain_by_session[sessions_b[i]]]
        boot.append(np.mean(vals))
    print(f"B opportunities {len(gains)} in {len(sessions_b)} sessions; identity gain "
          f"{fmt(float(gains.mean()))} bits/B opportunity, session 95% CI "
          f"[{fmt(float(np.percentile(boot, 2.5)))}, {fmt(float(np.percentile(boot, 97.5)))}]; "
          f"top-1 P(B|A) {top_base}/{len(gains)}, P(B|A,exposed) {top_exp}/{len(gains)}")

    # planted calibration
    print("\n== Planted calibration ==")
    strata_keys_arr = list(zip(held_primary["session"], held_primary["a_type"]))
    in_strata = np.array([k in strata_keys for k in strata_keys_arr])
    hp = held_primary[in_strata].copy()
    for delta in [0.0, 0.03, 0.05]:
        estimates = []
        for _ in range(CALIB_WORLDS):
            prob = np.clip(hp["p"].to_numpy(float)
                           + delta * hp["exposed"].to_numpy(float), 0.0, 1.0)
            hp["y_sim"] = (rng.random(len(hp)) < prob).astype(int)
            estimates.append(contrast(hp, "y_sim")["adj"])
        estimates = np.array(estimates)
        print(f"planted RD {delta:+.2f}: mean estimate {fmt(float(estimates.mean()))}, "
              f"SD {estimates.std():.4f}, share >= +0.03 {np.mean(estimates >= 0.03):.3f}, "
              f"share > 0 {np.mean(estimates > 0):.3f}")

    # independent recount
    print("\n== Independent plain-loop recount ==")
    rec = plain_recount(labels_path, f0_path)
    print(f"eligible {rec['eligible']}, upsweeping {rec['exposed']}, middle {rec['dose1']}, "
          f"downsweeping {rec['comparison']}, outcomes {rec['outcomes']}, "
          f"strata {rec['strata']}, raw RD {fmt(rec['raw_rd'], 6)}")
    ok = (rec["eligible"] == len(held) and rec["exposed"] == int(held["exposed"].sum())
          and rec["dose1"] == int(held["dose1"].sum())
          and rec["comparison"] == int(held["comparison"].sum())
          and rec["outcomes"] == int(held["y"].sum())
          and rec["strata"] == primary["strata"]
          and abs(rec["raw_rd"] - primary["raw"]) < 1e-9)
    print(f"recount {'PASS' if ok else 'FAIL'}")

    # verdict
    robust = (
        split_adj["validation"] > 0 and split_adj["test"] > 0
        and all(v > 0 for v, _ in loo["session"])
        and all(v > 0 for v, _ in loo["day"])
        and controls["y_placebo"]["adj"] < primary["adj"]
        and controls["y_pre"]["adj"] < primary["adj"]
        and dose_means["comparison"] <= dose_means["dose1"] <= dose_means["exposed"]
        and res_density["adj"] > 0
        and all(r["adj"] > 0 for r in acoustic.values())
        and cross_minus_same > 0
        and all(r["adj"] > 0 for r in pair_results.values())
    )
    if abstain:
        verdict = "inconclusive"
    elif (primary["adj"] >= MEANINGFUL_RD and ci_s[0] > 0 and p_one < 0.05 and robust):
        verdict = "supported"
    elif primary["adj"] <= 0 and ci_s[1] < MEANINGFUL_RD:
        verdict = "failed"
    else:
        verdict = "inconclusive"
    print(f"\nrobustness bundle pass: {robust}")
    print(f"runtime_s {time.time() - t_start:.1f}")
    print(f"plan verdict: {verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
