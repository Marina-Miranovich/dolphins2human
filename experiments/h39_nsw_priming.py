"""H39 (T02): does a non-signature whistle prime a reply?

Plan: experiments/h39-nsw-priming-plan.md (committed before scoring).

    python3 -I experiments/h39_nsw_priming.py "$D/S01/classification-unbalanced"

Reads only labels.csv from the OpenWhistle classification (unbalanced)
export, revision 1026daf811 (S01, CC BY 4.0), kept outside the repository.
Needs numpy and pandas. Deterministic (seed 20261224).

Primary test: signature A preceded by >=1 NSW onset in prior 5 s vs A
with no NSW onset in prior 60 s, within session x A-type strata, for a
different labeled signature type starting 0.5-2.0 s after A offset.
Ridge logistic baseline on train adjusts for local signature activity,
duration, SNR and history; NSW recency excluded.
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

SEED = 20261224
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
    "same60",
    "other_300_60",
    "same_300_60",
    "nsw_300_60",
]
NO_ACTIVITY_FEATURES = [
    "duration",
    "snr_db",
    "progress",
    "other_300_60",
    "same_300_60",
    "nsw_300_60",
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
    nsw_labels = labels[labels["label_name"].isin(["NSW_1", "NSW_2", "NSW_3"])]
    nsw_by_session = {s: np.sort(g["onset"].to_numpy(float))
                      for s, g in nsw_labels.groupby("name")}
    nsw1_by_session = {s: np.sort(g["onset"].to_numpy(float))
                       for s, g in nsw_labels[nsw_labels["label_name"] == "NSW_1"].groupby("name")}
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
        nsw_onsets = nsw_by_session.get(session, np.array([]))
        nsw1_onsets = nsw1_by_session.get(session, np.array([]))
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

            # NSW priming exposure fields
            nsw5 = count_in(nsw_onsets, onset - 5.0, onset, hi_open=True)
            nsw60 = count_in(nsw_onsets, onset - 60.0, onset, hi_open=True)
            nsw1_5 = count_in(nsw1_onsets, onset - 5.0, onset, hi_open=True)
            nsw_before = nsw_onsets[nsw_onsets < onset]
            since_nsw = onset - float(nsw_before.max()) if len(nsw_before) else 300.0
            total60 = count_in(onsets, onset - 60.0, onset, hi_open=True)
            same60 = count_in(same, onset - 60.0, onset, hi_open=True)

            rows.append({
                "split": g["split"].iloc[i],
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
                "nsw5": nsw5,
                "nsw60": nsw60, "nsw1_5": nsw1_5, "since_nsw": since_nsw, "nsw2": count_in(nsw_onsets, onset - 2.0, onset, hi_open=True), "nsw10": count_in(nsw_onsets, onset - 10.0, onset, hi_open=True),
                "total60": total60,
                "same60": same60,
                "nsw_60_5": nsw60 - nsw5,
                "other_300_60": other_count(onset - 300.0, onset - 60.0, hi_open=True),
                "same_300_60": count_in(same, onset - 300.0, onset - 60.0, hi_open=True),
                "all_300_60": count_in(all_onsets, onset - 300.0, onset - 60.0, hi_open=True),
                "nsw_300_60": count_in(nsw_onsets, onset - 300.0, onset - 60.0, hi_open=True),
                "first_b_in_chorus": 0,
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


def eligible(df: pd.DataFrame, window: float = 120.0) -> pd.DataFrame:
    ok = (
        np.isfinite(df["onset"]) & np.isfinite(df["offset"])
        & (df["offset"] > df["onset"])
        & (df["onset"] >= window)
        & (df["offset"] + 2.0 <= df["rec_dur"])
        & np.isfinite(df["duration"]) & np.isfinite(df["snr_db"])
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
# Chorus-diversity exposure
# ---------------------------------------------------------------------------

def assign_chorus_arms(elig: pd.DataFrame, win: float = 5.0):
    """Exposed: >=1 NSW onset in prior `win` s (primary 5 s).
    Comparison: no NSW onset in prior 60 s. dose1: NSW in [60,win) only.
    Bands: band_d0 none in 60 s, band_d1 recency-only, band_d2 exactly
    one NSW in prior win, band_dge3 >=2 NSW in prior win."""
    if win == 5.0:
        n_recent = elig["nsw5"].to_numpy(float)
    elif win == 2.0:
        n_recent = elig["nsw2"].to_numpy(float)
    else:
        n_recent = elig["nsw10"].to_numpy(float)
    n60 = elig["nsw60"].to_numpy(float)
    elig["exposed"] = n_recent >= 1
    elig["comparison"] = n60 == 0
    elig["dose1"] = (n_recent == 0) & (n60 > 0)
    elig["band_d0"] = n60 == 0
    elig["band_d1"] = (n_recent == 0) & (n60 > 0)
    elig["band_d2"] = n_recent == 1
    elig["band_dge3"] = n_recent >= 2
    elig["band_dle1"] = n60 == 0


# ---------------------------------------------------------------------------
# Independent plain-loop recount (no shared code with the pipeline above)
# ---------------------------------------------------------------------------

def plain_recount(labels_path: Path) -> dict:
    sig = set(SIG_TYPES)
    by_session = defaultdict(list)
    with labels_path.open(newline="") as f:
        for row in csv.DictReader(f):
            by_session[row["name"]].append(row)

    def elig_row(onset, offset, rec_dur, snr, a_type, parsed):
        if not (offset > onset and onset >= 60.0 and offset + 2.0 <= rec_dur
                and math.isfinite(snr)):
            return False
        for _, t2, on2, off2, _, _ in parsed:
            if on2 == onset and off2 == offset and t2 == a_type:
                continue
            ov = min(offset, off2) - max(onset, on2)
            if ov > 0 and ov / min(offset - onset, off2 - on2) >= 0.5:
                return False
        return True

    n_elig = n_exp = n_comp = n_dose1 = n_out = 0
    bands = {"band_d0": 0, "band_d1": 0, "band_d2": 0, "band_dge3": 0}
    strata = {}
    for session, rows in by_session.items():
        parsed_all = [(r["split"], r["label_name"], float(r["onset"]), float(r["offset"]),
                   float(r["recording_duration"]),
                   float(r["snr_db"]) if r["snr_db"] else math.nan) for r in rows]
        parsed = [t for t in parsed_all if t[1] in sig]
        nsw_onsets = [on for _, t2, on, _, _, _ in parsed_all if t2 not in sig]
        for split, a_type, onset, offset, rec_dur, snr in parsed:
            if split == "train":
                continue
            if not elig_row(onset, offset, rec_dur, snr, a_type, parsed):
                continue
            y = int(any(t2 != a_type and offset + 0.5 <= on2 <= offset + 2.0
                        for _, t2, on2, _, _, _ in parsed))
            n5 = sum(1 for on2 in nsw_onsets if onset - 5.0 <= on2 < onset)
            n60 = sum(1 for on2 in nsw_onsets if onset - 60.0 <= on2 < onset)
            d = n5
            n_elig += 1
            n_out += y
            if n60 == 0:
                bands["band_d0"] += 1
            elif n5 == 0:
                bands["band_d1"] += 1
            elif n5 == 1:
                bands["band_d2"] += 1
            else:
                bands["band_dge3"] += 1
            if n5 >= 1:
                n_exp += 1
                arm = 1
            elif n60 == 0:
                n_comp += 1
                arm = 0
            else:
                n_dose1 += 1
                continue
            key = (session, a_type)
            st = strata.setdefault(key, [0, 0, 0, 0])  # n1, y1, n0, y0
            if arm == 1:
                st[0] += 1
                st[1] += y
            else:
                st[2] += 1
                st[3] += y
    num = den = 0.0
    n_strata = 0
    for n1, y1, n0, y0 in strata.values():
        if n1 and n0:
            w = n1 * n0 / (n1 + n0)
            num += w * (y1 / n1 - y0 / n0)
            den += w
            n_strata += 1
    return {"eligible": n_elig, "exposed": n_exp, "comparison": n_comp,
            "dose1": n_dose1, "outcomes": n_out, "strata": n_strata,
            "bands": bands,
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
    labels = pd.read_csv(labels_path)
    print(f"labels rows {len(labels)} splits "
          + ", ".join(f"{k}={v}" for k, v in labels['split'].value_counts().sort_index().items()))

    opp = build_opportunities(labels)
    elig = eligible(opp, window=60.0)
    assign_chorus_arms(elig)
    print("\n== NSW-priming exposure ==")
    print("  exposed: >=1 NSW onset in prior 5 s; comparison: no NSW in prior 60 s; "
          "bands none60 / recency-only / 1-in-5s / >=2-in-5s")

    print("\n== Attrition ==")
    for split in ["train", "validation", "test"]:
        lab = labels[labels["split"] == split]
        sig_n = int(lab["label_name"].isin(SIG_TYPES).sum())
        e = elig[elig["split"] == split]
        print(f"{split}: labeled {len(lab)}, signature {sig_n}, eligible {len(e)} "
              f"(primed {int(e['exposed'].sum())}, recency-only {int(e['dose1'].sum())}, "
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
    if len(st) == 0:
        print("primary strata empty: abstention rule triggered")
        print(f"runtime_s {time.time() - t_start:.1f}")
        print("plan verdict: inconclusive")
        return 0
    ci_s = bootstrap_ci(st, "session", rng)
    ci_d = bootstrap_ci(st, "day", rng)
    p_two, p_one, _ = permutation_p(st, rng)
    print("\n== Primary (held-out validation+test, within session x A-type) ==")
    print(f"eligible held-out {len(held)} (primed {int(held['exposed'].sum())}, "
          f"recency-only {int(held['dose1'].sum())}, no-NSW60 {int(held['comparison'].sum())}, "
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

    # dose bands
    print("\n== Dose / recency bands ==")
    dose_means = {}
    for name, col in [("none60", "band_d0"), ("recency-only", "band_d1"),
                      ("1-in-5s", "band_d2"), (">=2-in-5s", "band_dge3"),
                      ("primed", "exposed")]:
        sub = held[held[col]]
        dose_means[col] = float((sub["y"] - sub["p"]).mean()) if len(sub) else math.nan
        print(f"band {name}: n {len(sub)}, outcomes {int(sub['y'].sum())} "
              f"({sub['y'].mean() if len(sub) else math.nan:.4f}), "
              f"mean residual {fmt(dose_means[col])}, "
              f"mean total60 {sub['total60'].mean() if len(sub) else math.nan:.2f}")
    for col, label in [("band_d1", "recency-only vs none60")]:
        d_df = held[held[col] | held["comparison"]].copy()
        d_df["exposed"] = d_df[col]
        d_res = contrast(d_df)
        print(f"{label} adjusted RD {fmt(d_res['adj'])} (raw {fmt(d_res['raw'])}, "
              f"strata {d_res['strata']}, sessions {d_res['sessions']})")
    d_df = held[held["exposed"] | held["band_d1"]].copy()
    d_df["comparison"] = d_df["band_d1"]
    d_res = contrast(d_df)
    print(f"primed vs recency-only adjusted RD {fmt(d_res['adj'])} (raw {fmt(d_res['raw'])}, "
          f"strata {d_res['strata']}, sessions {d_res['sessions']})")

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

    # exploratory diversity thresholds / windows
    print("\n== Exploratory sensitivities (cannot rescue a failure) ==")
    for win, label in [(2.0, "NSW in prior 2s vs none60"), (10.0, "NSW in prior 10s vs none60")]:
        e_all = eligible(opp, window=60.0)
        assign_chorus_arms(e_all, win=win)
        tr = e_all[e_all["split"] == "train"]
        he = e_all[(e_all["split"] != "train")
                   & (e_all["exposed"] | e_all["comparison"])].copy()
        he["p"] = baseline_predict(tr, he, "y")
        res = contrast(he)
        print(f"{label}: n {res['n']} (exposed {res['n1']}, comparison {res['n0']}), "
              f"adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    for ycol, label in [("y_bin_05_10", "outcome window [0.5,1.0)s only")]:
        tmp = held_primary.copy()
        tmp["p"] = baseline_predict(train, tmp, ycol)
        res = contrast(tmp, ycol)
        print(f"{label}: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary.copy()
    tmp["y_05_4"] = ((tmp["y"] == 1) | (tmp["y_bin_2_4"] == 1)).astype(int)
    tr = train.copy()
    tr["y_05_4"] = ((tr["y"] == 1) | (tr["y_bin_2_4"] == 1)).astype(int)
    tmp["p"] = baseline_predict(tr, tmp, "y_05_4")
    res = contrast(tmp, "y_05_4")
    print(f"outcome window [0.5,4.0]s: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")

    tmp = held[(held["nsw1_5"] >= 1) | held["comparison"]].copy()
    tmp["exposed"] = tmp["nsw1_5"] >= 1
    tmp["p"] = baseline_predict(train, tmp, "y")
    res = contrast(tmp)
    print(f"NSW_1-only priming: n {res['n']} (exposed {res['n1']}), adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    # continuous recency secondary: stratum-demeaned residual slope per type
    print("\n== Continuous recency secondary ==")
    hp_all = held.copy()
    num = den = 0.0
    for _, g in hp_all.groupby(["session", "a_type"]):
        if len(g) < 2:
            continue
        x = np.log1p(np.clip(g["since_nsw"].to_numpy(float), 0.0, 300.0))
        r = (g["y"] - g["p"]).to_numpy(float)
        num += float(np.sum((x - x.mean()) * (r - r.mean())))
        den += float(np.sum((x - x.mean()) ** 2))
    print(f"within-stratum residual slope per log-second since last NSW: {fmt(num / den if den else math.nan)}")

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
        print(f"{label}: after primed A mean {e_b.mean():.2f} {unit} (n {len(e_b)}), "
              f"after no-NSW60 A mean {c_b.mean():.2f} {unit} (n {len(c_b)}), "
              f"diff {fmt(float(e_b.mean() - c_b.mean()), 2)} {unit}")
    # key rival probes: no-activity attenuation + activity matching
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y", features=NO_ACTIVITY_FEATURES)
    res_noact = contrast(tmp)
    print(f"no-activity baseline (prior-60s counts dropped): adjusted RD "
          f"{fmt(res_noact['adj'])} (raw {fmt(res_noact['raw'])}); "
          f"primary with activity adjustment {fmt(primary['adj'])}")
    tmp = held_primary.copy()
    act_cuts = train["total60"].quantile([1/3, 2/3]).to_numpy(float)
    tmp["act_bin"] = np.digitize(tmp["total60"].to_numpy(float), act_cuts)
    res_actmatch = contrast(tmp, group_cols=("session", "a_type", "act_bin"))
    print(f"activity-matched strata (session x type x total60 train-tercile bin): "
          f"n {res_actmatch['n']} (strata opps {res_actmatch['sn']}, "
          f"strata {res_actmatch['strata']}, sessions {res_actmatch['sessions']}), "
          f"adjusted RD {fmt(res_actmatch['adj'])} (raw {fmt(res_actmatch['raw'])})")
    print(f"total60 mean: exposed {held[held['exposed']]['total60'].mean():.2f} vs "
          f"comparison {held[held['comparison']]['total60'].mean():.2f}; "
          f"same60 mean: exposed {held[held['exposed']]['same60'].mean():.2f} vs "
          f"comparison {held[held['comparison']]['same60'].mean():.2f}; "
          f"nsw60 mean: exposed {held[held['exposed']]['nsw60'].mean():.2f} vs "
          f"comparison {held[held['comparison']]['nsw60'].mean():.2f}")

    density_features = NUM_FEATURES + ["all_300_60", "session_density"]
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
        cuts_q = train[col].quantile([1/3, 2/3]).to_numpy(float)
        tmp[bincol] = np.digitize(tmp[col].to_numpy(float), cuts_q)
    res_match = contrast(tmp, group_cols=("session", "a_type", "dur_bin", "snr_bin"))
    print(f"duration/SNR-matched strata: n {res_match['n']} "
          f"(strata opps {res_match['sn']}, strata {res_match['strata']}), "
          f"adjusted RD {fmt(res_match['adj'])} (raw {fmt(res_match['raw'])})")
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
    rec = plain_recount(labels_path)
    print(f"eligible {rec['eligible']}, primed {rec['exposed']}, recency-only {rec['dose1']}, "
          f"comparison {rec['comparison']}, outcomes {rec['outcomes']}, "
          f"strata {rec['strata']}, bands {rec['bands']}, raw RD {fmt(rec['raw_rd'], 6)}")
    ok = (rec["eligible"] == len(held) and rec["exposed"] == int(held["exposed"].sum())
          and rec["dose1"] == int(held["dose1"].sum())
          and rec["comparison"] == int(held["comparison"].sum())
          and rec["outcomes"] == int(held["y"].sum())
          and rec["strata"] == primary["strata"]
          and rec["bands"]["band_d0"] == int(held["band_d0"].sum())
          and rec["bands"]["band_d1"] == int(held["band_d1"].sum())
          and rec["bands"]["band_d2"] == int(held["band_d2"].sum())
          and rec["bands"]["band_dge3"] == int(held["band_dge3"].sum())
          and abs(rec["raw_rd"] - primary["raw"]) < 1e-9)
    print(f"recount {'PASS' if ok else 'FAIL'}")

    # verdict
    robust = (
        split_adj["validation"] > 0 and split_adj["test"] > 0
        and all(v > 0 for v, _ in loo["session"])
        and all(v > 0 for v, _ in loo["day"])
        and controls["y_placebo"]["adj"] < primary["adj"]
        and controls["y_pre"]["adj"] < primary["adj"]
        and dose_means["exposed"] > dose_means["band_d1"]
        and dose_means["exposed"] > dose_means["band_d0"]
        and res_density["adj"] > 0
        and res_phase["adj"] > 0
        and res_actmatch["adj"] > 0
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
