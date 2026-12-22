"""H24 (T02): does a 3-semitone ending drop predict another type next?

Plan: experiments/h24-ending-drop-replies-plan.md (committed before scoring).

    python3 -I experiments/h24_ending_drop_replies.py "$D/S01/classification-unbalanced"

Reads only labels.csv and f0.csv from the OpenWhistle classification
(unbalanced) export, revision 1026daf811 (S01, CC BY 4.0), kept outside the
repository. Needs numpy and pandas. Deterministic (seed 20261222).

Primary test: among eligible signature whistles A in held-out validation+test
sessions, compare drop vs non-drop A whistles within session x A-type strata
for a different labeled signature type starting 0.5-2.0 s after A offset.
Residuals come from a no-drop ridge logistic baseline fitted only on train.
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

SEED = 20261222
SIG_TYPES = [
    "SW_Dana",
    "SW_Luna",
    "SW_Nana",
    "SW_Neo",
    "SW_Nikita",
    "SW_Shy",
    "SW_Yosefa",
]
EXPECTED_SHA = {
    "labels.csv": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "f0.csv": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
}
CONF_TH = 0.2
DROP_ST = 3.0
STEP = 0.020
BOOT_REPS = 10000
PERM_REPS = 20000
CALIB_WORLDS = 1000
MEANINGFUL_RD = 0.03
DAY_RE = re.compile(r"Exp_(\d{2})_([A-Za-z]{3})_(\d{4})_")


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


# --------------------------------------------------------------------------
# H15 contour feature
# --------------------------------------------------------------------------

def causal_clean_20ms(times: np.ndarray, freqs: np.ndarray):
    """H15 causal despiking + 20 ms backward-window median grid.

    Returns (t0, semitone contour) or None if the whistle abstains.
    """
    if len(times) < 5 or (times[-1] - times[0]) < 0.200 - 1e-12:
        return None
    st_raw = 12.0 * np.log2(freqs / 1000.0)
    clean_t = [float(times[0])]
    clean_st = [float(st_raw[0])]
    pending = None
    for i in range(1, len(times)):
        val = float(st_raw[i])
        if abs(val - clean_st[-1]) <= 4.0:
            clean_t.append(float(times[i]))
            clean_st.append(val)
            pending = None
        elif pending is not None and abs(val - pending) <= 2.0:
            clean_t.append(float(times[i]))
            clean_st.append(val)
            pending = None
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
    return t0, out


def contour_features(f0: pd.DataFrame, conf_th: float) -> dict:
    """Map (split, index) -> H15 feature dict for non-abstaining whistles."""
    feats = {}
    f0 = f0.sort_values(["split", "index", "frame"], kind="stable")
    for (split, index), g in f0.groupby(["split", "index"], sort=False):
        conf = g["f0_conf"].to_numpy(float)
        hz = g["f0_hz"].to_numpy(float)
        tt = g["f0_time"].to_numpy(float)
        keep = (conf >= conf_th) & (hz > 0) & np.isfinite(tt) & np.isfinite(hz)
        if int(keep.sum()) < 5:
            continue
        res = causal_clean_20ms(tt[keep], hz[keep])
        if res is None:
            continue
        t0, st = res
        f_open = float(np.median(st[:6]))
        s_open = float((st[5] - st[0]) / 0.100)
        drops = f_open - st[6:]
        rises = st[6:] - f_open
        max_drop = float(np.max(drops)) if len(drops) else -np.inf
        max_rise = float(np.max(rises)) if len(rises) else -np.inf
        trig = None
        for k in range(6, len(st)):
            if f_open - float(st[k]) >= DROP_ST:
                trig = k
                break
        feats[(str(split), int(index))] = {
            "f_open": f_open,
            "s_open": s_open,
            "max_drop": max_drop,
            "max_rise": max_rise,
            "trigger_time": (t0 + trig * STEP) if trig is not None else np.nan,
            "contour_bins": len(st),
        }
    return feats


# --------------------------------------------------------------------------
# Label pools, overlap guard, outcomes
# --------------------------------------------------------------------------

def overlap_unclean_keys(labels: pd.DataFrame) -> set:
    """Keys in any cross-type >=50%-of-shorter-box overlap pair."""
    bad = set()
    finite = labels[
        np.isfinite(labels["onset"]) & np.isfinite(labels["offset"])
        & (labels["offset"] > labels["onset"])
    ]
    for _, g in finite.groupby("name", sort=False):
        rows = list(g.sort_values(["onset", "offset", "index"], kind="stable").itertuples())
        active = []
        for row in rows:
            active = [r for r in active if r.offset > row.onset]
            for other in active:
                if other.label_name == row.label_name:
                    continue
                overlap = min(other.offset, row.offset) - max(other.onset, row.onset)
                shorter = min(other.offset - other.onset, row.offset - row.onset)
                if overlap >= 0.5 * shorter:
                    bad.add((str(other.split), int(other.index)))
                    bad.add((str(row.split), int(row.index)))
            active.append(row)
    return bad


class SessionPool:
    """Clean signature whistles in one session, sorted by onset."""

    def __init__(self, rows: list[dict]):
        rows = sorted(rows, key=lambda r: (r["onset"], r["offset"], r["index"]))
        self.rows = rows
        self.onsets = np.array([r["onset"] for r in rows], dtype=float)

    def candidates(self, lo: float, hi: float, lo_inc=True, hi_inc=True):
        left = np.searchsorted(self.onsets, lo, side="left" if lo_inc else "right")
        right = np.searchsorted(self.onsets, hi, side="right" if hi_inc else "left")
        return self.rows[left:right]


def build_pools(labels: pd.DataFrame, bad: set):
    clean = {}
    all_sig = {}
    sig = labels[labels["label_name"].isin(SIG_TYPES)]
    for session, g in sig.groupby("name", sort=False):
        all_rows, clean_rows = [], []
        for r in g.itertuples():
            if not (np.isfinite(r.onset) and np.isfinite(r.offset) and r.offset > r.onset):
                continue
            row = {
                "split": str(r.split), "index": int(r.index),
                "label": str(r.label_name), "session": str(r.name),
                "onset": float(r.onset), "offset": float(r.offset),
            }
            all_rows.append(row)
            if (row["split"], row["index"]) not in bad:
                clean_rows.append(row)
        all_sig[str(session)] = SessionPool(all_rows)
        clean[str(session)] = SessionPool(clean_rows)
    return clean, all_sig


def first_candidate(pool: SessionPool, a: dict, lo_rel, hi_rel,
                    kind="cross", exclude_pairs=(), shift=0.0,
                    lo_inc=True, hi_inc=True):
    """First qualifying B onset in a window relative to A offset."""
    lo = a["offset"] + lo_rel
    hi = a["offset"] + hi_rel
    if shift:
        # Circularly shifted B onsets: collect shifted rows in window.
        T = a["recording_duration"]
        cand = []
        for r in pool.rows:
            onset = (r["onset"] + shift) % T
            if (onset > lo or (lo_inc and onset == lo)) and \
               (onset < hi or (hi_inc and onset == hi)):
                cand.append((onset, r["offset"], r["index"], r))
        cand.sort(key=lambda x: (x[0], x[1], x[2]))
        rows = [c[3] for c in cand]
        onsets = [c[0] for c in cand]
    else:
        rows = pool.candidates(lo, hi, lo_inc, hi_inc)
        onsets = [r["onset"] for r in rows]
    for onset, r in zip(onsets, rows):
        if r["split"] == a["split"] and r["index"] == a["index"]:
            continue
        if kind == "cross" and r["label"] == a["label"]:
            continue
        if kind == "same" and r["label"] != a["label"]:
            continue
        if tuple(sorted((a["label"], r["label"]))) in exclude_pairs:
            continue
        return r, float(onset - a["offset"])
    return None, np.nan


def outcome_for(pool, a, lo_rel, hi_rel, kind="cross", exclude_pairs=(),
                shift=0.0, lo_inc=True, hi_inc=True):
    b, lag = first_candidate(pool, a, lo_rel, hi_rel, kind, exclude_pairs,
                             shift, lo_inc, hi_inc)
    return (1 if b is not None else 0), (b["label"] if b else None), lag


# --------------------------------------------------------------------------
# Opportunity table
# --------------------------------------------------------------------------

def build_opportunities(labels, feats, bad, clean_pools, all_sig_pools,
                        drop_th=DROP_ST):
    funnel = {}
    opps = []
    for split in ("train", "validation", "test"):
        lab = labels[labels["split"] == split]
        sig = lab[lab["label_name"].isin(SIG_TYPES)]
        finite = sig[
            np.isfinite(sig["onset"]) & np.isfinite(sig["offset"])
            & np.isfinite(sig["recording_duration"])
            & (sig["onset"] >= 0) & (sig["offset"] > sig["onset"])
            & (sig["offset"] <= sig["recording_duration"])
        ]
        contour = finite[[(split, int(i)) in feats for i in finite["index"]]]
        complete = contour[contour["offset"] + 2.0 <= contour["recording_duration"]]
        clean = complete[[(split, int(i)) not in bad for i in complete["index"]]]
        funnel[split] = {
            "labeled": len(lab), "signature": len(sig), "finite": len(finite),
            "contour": len(contour), "complete_window": len(complete),
            "overlap_clean": len(clean),
            "sessions_clean": int(clean["name"].nunique()) if len(clean) else 0,
        }
        for r in clean.itertuples():
            key = (split, int(r.index))
            f = feats[key]
            a = {
                "split": split, "index": int(r.index), "label": str(r.label_name),
                "session": str(r.name), "day": parse_day(str(r.name)),
                "onset": float(r.onset), "offset": float(r.offset),
                "duration": float(r.offset - r.onset),
                "recording_duration": float(r.recording_duration),
                "snr_db": float(r.snr_db) if hasattr(r, "snr_db") and pd.notna(r.snr_db) else np.nan,
                "f_open": f["f_open"], "s_open": f["s_open"],
                "max_drop": f["max_drop"], "max_rise": f["max_rise"],
                "drop": int(f["max_drop"] >= drop_th),
                "rise": int(f["max_rise"] >= 3.0),
                "trigger_time": f["trigger_time"],
            }
            a["trigger_to_offset"] = (
                a["duration"] - a["trigger_time"]
                if np.isfinite(a["trigger_time"]) else np.nan
            )
            # Prior labeled signature activity (before A onset only).
            pool = all_sig_pools[a["session"]]
            prior = [x for x in pool.rows if x["onset"] < a["onset"]]
            last60 = [x for x in prior if x["onset"] >= a["onset"] - 60.0]
            a["prior_same_60"] = sum(x["label"] == a["label"] for x in last60)
            a["prior_other_60"] = sum(x["label"] != a["label"] for x in last60)
            a["prior_all_60"] = len(last60)
            for kind, name in ((True, "same"), (False, "other")):
                prev = [x["onset"] for x in prior
                        if (x["label"] == a["label"]) == kind]
                if prev and a["onset"] - max(prev) <= 300.0:
                    a[f"since_{name}"] = a["onset"] - max(prev)
                    a[f"none_{name}_300"] = 0
                else:
                    a[f"since_{name}"] = 300.0
                    a[f"none_{name}_300"] = 1
            pool_clean = clean_pools[a["session"]]
            y, b_label, lag = outcome_for(pool_clean, a, 0.5, 2.0, "cross")
            a["y"] = y
            a["first_b"] = b_label
            a["first_b_lag"] = lag
            # Clean-turn flag: no different-type clean onset before window.
            early, _, _ = outcome_for(
                pool_clean, a, a["onset"] - a["offset"], 0.5,
                "cross", lo_inc=True, hi_inc=False)
            a["clean_turn"] = int(early == 0)
            opps.append(a)
    return pd.DataFrame(opps), funnel


# --------------------------------------------------------------------------
# Baseline model
# --------------------------------------------------------------------------

CONT_FEATURES = [
    "log_duration", "snr_db", "f_open", "s_open", "session_progress",
    "log_prior_same_60", "log_prior_other_60", "log_prior_all_60",
    "log_since_other", "log_since_same",
]
IND_FEATURES = ["snr_missing", "none_other_300", "none_same_300"]


def add_model_features(df: pd.DataFrame, snr_median: float) -> pd.DataFrame:
    out = df.copy()
    out["log_duration"] = np.log(out["duration"].clip(lower=1e-6))
    out["snr_missing"] = out["snr_db"].isna().astype(float)
    out["snr_db"] = out["snr_db"].fillna(snr_median)
    out["session_progress"] = out["onset"] / out["recording_duration"]
    out["log_prior_same_60"] = np.log1p(out["prior_same_60"])
    out["log_prior_other_60"] = np.log1p(out["prior_other_60"])
    out["log_prior_all_60"] = np.log1p(out["prior_all_60"])
    out["log_since_other"] = np.log1p(out["since_other"])
    out["log_since_same"] = np.log1p(out["since_same"])
    return out


def design(df, means=None, sds=None, type_only=False, intercept_only=False):
    cols = [np.ones(len(df))]
    names = ["intercept"]
    if not intercept_only:
        for t in SIG_TYPES[1:]:
            cols.append((df["label"] == t).to_numpy(float))
            names.append(t)
    if not (type_only or intercept_only):
        cont = df[CONT_FEATURES].to_numpy(float)
        if means is None:
            means = cont.mean(axis=0)
            sds = cont.std(axis=0, ddof=0)
            sds = np.where(sds > 0, sds, 1.0)
        cont = (cont - means) / sds
        for j, name in enumerate(CONT_FEATURES):
            cols.append(cont[:, j])
            names.append(name)
        for name in IND_FEATURES:
            # Drop an indicator that is constant in train (handled by caller
            # through means/sds sentinel is unnecessary; ridge keeps it finite,
            # but a constant column is collinear with intercept).
            cols.append(df[name].to_numpy(float))
            names.append(name)
    return np.column_stack(cols), names, means, sds


def fit_ridge_logistic(X, y, lam=1.0):
    y = np.asarray(y, dtype=float)
    beta = np.zeros(X.shape[1])
    p0 = np.clip(y.mean(), 1e-6, 1 - 1e-6)
    beta[0] = math.log(p0 / (1 - p0))
    penalty = np.eye(X.shape[1]) * lam
    penalty[0, 0] = 0.0
    for _ in range(100):
        eta = np.clip(X @ beta, -35, 35)
        p = 1.0 / (1.0 + np.exp(-eta))
        grad = X.T @ (p - y) + penalty @ beta
        w = np.clip(p * (1 - p), 1e-9, None)
        hess = (X * w[:, None]).T @ X + penalty
        step = np.linalg.solve(hess, grad)
        beta = beta - step
        if np.max(np.abs(step)) < 1e-10:
            break
    return beta


def predict(X, beta):
    eta = np.clip(X @ beta, -35, 35)
    return 1.0 / (1.0 + np.exp(-eta))


def fit_baseline(train, held, y_train, type_only=False, intercept_only=False):
    snr_median = float(np.nanmedian(train["snr_db"])) if train["snr_db"].notna().any() else 0.0
    tr = add_model_features(train, snr_median)
    he = add_model_features(held, snr_median)
    Xtr, names, means, sds = design(tr, type_only=type_only,
                                    intercept_only=intercept_only)
    Xhe, _, _, _ = design(he, means, sds, type_only=type_only,
                          intercept_only=intercept_only)
    beta = fit_ridge_logistic(Xtr, np.asarray(y_train, float))
    return predict(Xtr, beta), predict(Xhe, beta), names, beta


def logloss_bits(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log2(p) + (1 - y) * np.log2(1 - p)))


# --------------------------------------------------------------------------
# Within-stratum contrast and uncertainty
# --------------------------------------------------------------------------

def strata_table(df: pd.DataFrame, value: str, feature="drop") -> pd.DataFrame:
    rows = []
    for (session, label), g in df.groupby(["session", "label"], sort=True):
        g1 = g[g[feature] == 1]
        g0 = g[g[feature] == 0]
        if len(g1) == 0 or len(g0) == 0:
            continue
        n1, n0 = len(g1), len(g0)
        delta = float(g1[value].mean() - g0[value].mean())
        w = n1 * n0 / (n1 + n0)
        rows.append({
            "session": session, "day": g["day"].iloc[0], "label": label,
            "n1": n1, "n0": n0, "delta": delta, "w": w,
            "num": w * delta,
            "split": g["split"].iloc[0],
        })
    return pd.DataFrame(rows)


def contrast(df, value="resid", feature="drop"):
    st = strata_table(df, value, feature)
    if len(st) == 0:
        return {"rd": np.nan, "strata": st, "n": 0, "n1": 0, "n0": 0,
                "sessions": 0, "days": 0}
    return {
        "rd": float(st["num"].sum() / st["w"].sum()),
        "strata": st,
        "n": int(st["n1"].sum() + st["n0"].sum()),
        "n1": int(st["n1"].sum()), "n0": int(st["n0"].sum()),
        "sessions": int(st["session"].nunique()),
        "days": int(st["day"].nunique()),
    }


def cluster_bootstrap(st: pd.DataFrame, cluster="session", reps=BOOT_REPS,
                      seed=SEED):
    if len(st) == 0:
        return (np.nan, np.nan), np.nan
    agg = st.groupby(cluster)[["num", "w"]].sum()
    nums = agg["num"].to_numpy(float)
    ws = agg["w"].to_numpy(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(agg), size=(reps, len(agg)))
    # Count matrix multiplication in chunks to bound memory.
    vals = np.empty(reps)
    for start in range(0, reps, 1000):
        chunk = idx[start:start + 1000]
        counts = np.zeros((len(chunk), len(agg)))
        for i, row in enumerate(chunk):
            counts[i] = np.bincount(row, minlength=len(agg))
        vals[start:start + len(chunk)] = (counts @ nums) / (counts @ ws)
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return (float(lo), float(hi)), float(np.std(vals, ddof=1))


def permutation_p(df, value="resid", feature="drop", reps=PERM_REPS, seed=SEED):
    st = strata_table(df, value, feature)
    if len(st) == 0:
        return np.nan, np.nan
    observed = float(st["num"].sum() / st["w"].sum())
    groups = []
    for (session, label), g in df.groupby(["session", "label"], sort=True):
        n1 = int((g[feature] == 1).sum())
        n0 = int((g[feature] == 0).sum())
        if n1 and n0:
            groups.append((g[value].to_numpy(float), n1, n0,
                           n1 * n0 / (n1 + n0)))
    denom = sum(g[3] for g in groups)
    rng = np.random.default_rng(seed)
    extreme = 0
    done = 0
    while done < reps:
        chunk = min(1000, reps - done)
        nums = np.zeros(chunk)
        for vals, n1, n0, w in groups:
            # Random subset sums: argsort random keys per replicate.
            keys = rng.random((chunk, len(vals)))
            chosen = np.argpartition(keys, n1 - 1, axis=1)[:, :n1]
            sum1 = vals[chosen].sum(axis=1)
            delta = sum1 / n1 - (vals.sum() - sum1) / n0
            nums += w * delta
        sims = nums / denom
        extreme += int(np.sum(np.abs(sims) >= abs(observed)))
        done += chunk
    return observed, (extreme + 1) / (reps + 1)


def equal_cluster_rd(st: pd.DataFrame, cluster="session"):
    if len(st) == 0:
        return np.nan, 0
    agg = st.groupby(cluster)[["num", "w"]].sum()
    vals = agg["num"] / agg["w"]
    return float(vals.mean()), len(vals)


def leave_one_out(st: pd.DataFrame, cluster="session"):
    if len(st) == 0:
        return np.nan, np.nan, None, None
    total_num, total_w = st["num"].sum(), st["w"].sum()
    agg = st.groupby(cluster)[["num", "w"]].sum()
    vals = {}
    for name, row in agg.iterrows():
        if total_w - row["w"] > 0:
            vals[name] = float((total_num - row["num"]) / (total_w - row["w"]))
    if not vals:
        return np.nan, np.nan, None, None
    lo_name = min(vals, key=vals.get)
    hi_name = max(vals, key=vals.get)
    return vals[lo_name], vals[hi_name], lo_name, hi_name


def fmt(x, digits=4):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "nan"
    return f"{x:+.{digits}f}" if isinstance(x, (float, np.floating)) else str(x)


def print_contrast(name, res, ci=None, p=None):
    line = (f"{name}: RD={fmt(res['rd'])} n={res['n']} "
            f"(drop={res['n1']}, non-drop={res['n0']}) "
            f"sessions={res['sessions']} days={res['days']} "
            f"strata={len(res['strata'])}")
    if ci is not None:
        line += f" 95%CI=[{fmt(ci[0])},{fmt(ci[1])}]"
    if p is not None:
        line += f" perm_p={p:.4f}"
    print(line)
    return res


def evaluate(train, held, y_train, y_held, name, feature="drop",
             bootstrap=True, reps=BOOT_REPS, seed=SEED):
    """Fit no-drop baseline on train, contrast residuals on held."""
    _, p_held, _, _ = fit_baseline(train, held, y_train)
    h = held.copy()
    h["y_eval"] = np.asarray(y_held, float)
    h["p_hat"] = p_held
    h["resid"] = h["y_eval"] - h["p_hat"]
    raw = contrast(h, "y_eval", feature)
    adj = contrast(h, "resid", feature)
    ci = (np.nan, np.nan)
    se = np.nan
    if bootstrap and len(adj["strata"]):
        ci, se = cluster_bootstrap(adj["strata"], "session", reps, seed)
    print_contrast(f"{name} raw", raw)
    print_contrast(f"{name} adjusted", adj, ci if bootstrap else None)
    return {"held": h, "raw": raw, "adj": adj, "ci": ci, "se": se,
            "p_held": p_held}


def outcomes(df, clean_pools, lo, hi, kind="cross", exclude_pairs=(),
             shift=0.0, lo_inc=True, hi_inc=True):
    ys, bs, lags = [], [], []
    for a in df.to_dict("records"):
        y, b, lag = outcome_for(clean_pools[a["session"]], a, lo, hi, kind,
                                exclude_pairs, shift, lo_inc, hi_inc)
        ys.append(y); bs.append(b); lags.append(lag)
    return np.array(ys), bs, np.array(lags, dtype=float)


# --------------------------------------------------------------------------
# Independent plain-loop recount (no shared aggregation code)
# --------------------------------------------------------------------------

def plain_recount(folder: Path):
    labels = {}
    with (folder / "labels.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            labels[(row["split"], int(row["index"]))] = row
    tracks = defaultdict(list)
    with (folder / "f0.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            tracks[(row["split"], int(row["index"]))].append(row)

    def feature(key):
        pts = []
        for row in sorted(tracks.get(key, []), key=lambda r: int(r["frame"])):
            conf, hz, tt = float(row["f0_conf"]), float(row["f0_hz"]), float(row["f0_time"])
            if conf >= 0.2 and hz > 0:
                pts.append((tt, 12.0 * math.log2(hz / 1000.0)))
        if len(pts) < 5 or pts[-1][0] - pts[0][0] < 0.200 - 1e-12:
            return None
        clean = [pts[0]]
        pending = None
        for tt, val in pts[1:]:
            if abs(val - clean[-1][1]) <= 4.0:
                clean.append((tt, val)); pending = None
            elif pending is not None and abs(val - pending) <= 2.0:
                clean.append((tt, val)); pending = None
            else:
                pending = val
        if len(clean) < 5 or clean[-1][0] - clean[0][0] < 0.200 - 1e-12:
            return None
        t0 = clean[0][0]
        n_bins = int(math.floor((clean[-1][0] - t0 + 1e-12) / 0.020)) + 1
        if n_bins < 11:
            return None
        bins, idx, last = [], 0, clean[0][1]
        for b in range(n_bins):
            hi = t0 + b * 0.020 + 1e-9
            lo = t0 + (b - 1) * 0.020 + 1e-9 if b else t0 - 1e-9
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
        opening = sorted(bins[:6])
        f_open = 0.5 * (opening[2] + opening[3])
        return int(any(f_open - bins[k] >= 3.0 for k in range(6, len(bins))))

    # Overlap guard, plain loops.
    by_session = defaultdict(list)
    for key, row in labels.items():
        onset, offset = float(row["onset"]), float(row["offset"])
        if math.isfinite(onset) and math.isfinite(offset) and offset > onset:
            by_session[row["name"]].append((key, row, onset, offset))
    bad = set()
    for rows in by_session.values():
        rows.sort(key=lambda x: (x[2], x[3], x[0][1]))
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                if rows[j][2] >= rows[i][3]:
                    break
                if rows[i][1]["label_name"] == rows[j][1]["label_name"]:
                    continue
                overlap = min(rows[i][3], rows[j][3]) - max(rows[i][2], rows[j][2])
                shorter = min(rows[i][3] - rows[i][2], rows[j][3] - rows[j][2])
                if overlap >= 0.5 * shorter:
                    bad.add(rows[i][0]); bad.add(rows[j][0])

    clean_sig = defaultdict(list)
    for key, row in labels.items():
        if row["label_name"] in SIG_TYPES and key not in bad:
            onset, offset = float(row["onset"]), float(row["offset"])
            if math.isfinite(onset) and math.isfinite(offset) and offset > onset:
                clean_sig[row["name"]].append((onset, offset, key, row["label_name"]))

    strata = {}
    total = drop_n = outcome_n = 0
    for key, row in labels.items():
        split = row["split"]
        if split not in ("validation", "test"):
            continue
        if row["label_name"] not in SIG_TYPES or key in bad:
            continue
        onset, offset = float(row["onset"]), float(row["offset"])
        T = float(row["recording_duration"])
        if not (math.isfinite(onset) and math.isfinite(offset) and math.isfinite(T)
                and 0 <= onset < offset <= T and offset + 2.0 <= T):
            continue
        drop = feature(key)
        if drop is None:
            continue
        y = 0
        for b_on, b_off, b_key, b_lab in clean_sig[row["name"]]:
            if b_key != key and b_lab != row["label_name"] and \
                    offset + 0.5 <= b_on <= offset + 2.0:
                y = 1
                break
        total += 1
        drop_n += drop
        outcome_n += y
        s = strata.setdefault((row["name"], row["label_name"]),
                              [0, 0, 0, 0])  # n1,n0,y1,y0
        if drop:
            s[0] += 1; s[2] += y
        else:
            s[1] += 1; s[3] += y
    num = den = 0.0
    contributing = n1 = n0 = 0
    for a, b, y1, y0 in strata.values():
        if a and b:
            contributing += 1
            n1 += a; n0 += b
            w = a * b / (a + b)
            num += w * (y1 / a - y0 / b)
            den += w
    return {
        "eligible": total, "drop": drop_n, "outcomes": outcome_n,
        "strata": contributing, "n1": n1, "n0": n0,
        "raw_rd": num / den if den else float("nan"),
    }


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main(argv=None):
    started = time.time()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path, help="S01 classification-unbalanced export folder")
    args = ap.parse_args(argv)
    folder = args.folder
    for name, expected in EXPECTED_SHA.items():
        got = sha256(folder / name)
        print(f"{name} sha256={got}")
        if got != expected:
            print(f"ERROR: expected {expected}", file=sys.stderr)
            return 2

    labels = pd.read_csv(folder / "labels.csv")
    f0 = pd.read_csv(folder / "f0.csv", dtype={"split": str})
    labels["split"] = labels["split"].astype(str)
    bad = overlap_unclean_keys(labels)
    clean_pools, all_sig_pools = build_pools(labels, bad)
    feats = contour_features(f0, CONF_TH)
    opps, funnel = build_opportunities(labels, feats, bad, clean_pools, all_sig_pools)

    print("\n== Attrition funnel ==")
    for split in ("train", "validation", "test"):
        f = funnel[split]
        print(f"{split}: labeled={f['labeled']} signature={f['signature']} "
              f"finite={f['finite']} contour={f['contour']} "
              f"complete_window={f['complete_window']} "
              f"overlap_clean={f['overlap_clean']} sessions={f['sessions_clean']}")

    train = opps[opps["split"] == "train"].reset_index(drop=True)
    held = opps[opps["split"].isin(["validation", "test"])].reset_index(drop=True)
    print(f"eligible opportunities: train={len(train)} held={len(held)} "
          f"held_sessions={held['session'].nunique()} held_days={held['day'].nunique()} "
          f"held_drop={int(held['drop'].sum())} held_non_drop={int((1-held['drop']).sum())} "
          f"held_outcomes={int(held['y'].sum())}")

    print("\n== Primary: different type in [0.5,2.0] s after A offset ==")
    primary = evaluate(train, held, train["y"].to_numpy(), held["y"].to_numpy(),
                       "primary")
    h = primary["held"]
    adj, raw, ci, se = primary["adj"], primary["raw"], primary["ci"], primary["se"]
    day_ci, day_se = cluster_bootstrap(adj["strata"], "day", BOOT_REPS, SEED + 1)
    print(f"primary day-bootstrap 95%CI=[{fmt(day_ci[0])},{fmt(day_ci[1])}] se={day_se:.4f}")
    obs_perm, perm_p = permutation_p(h, "resid", "drop", PERM_REPS, SEED + 2)
    print(f"primary permutation observed={fmt(obs_perm)} two-sided p={perm_p:.4f} "
          f"reps={PERM_REPS}")
    eq_sess, n_eq_sess = equal_cluster_rd(adj["strata"], "session")
    eq_day, n_eq_day = equal_cluster_rd(adj["strata"], "day")
    print(f"equal-session RD={fmt(eq_sess)} sessions={n_eq_sess}; "
          f"equal-day RD={fmt(eq_day)} days={n_eq_day}")
    pooled1 = h[h["drop"] == 1]["y"].mean()
    pooled0 = h[h["drop"] == 0]["y"].mean()
    print(f"pooled held rates: drop={pooled1:.4f} ({int(h[h['drop']==1]['y'].sum())}/"
          f"{int((h['drop']==1).sum())}) non-drop={pooled0:.4f} "
          f"({int(h[h['drop']==0]['y'].sum())}/{int((h['drop']==0).sum())}) "
          f"diff={fmt(pooled1-pooled0)}")

    # Baseline quality beside simpler baselines.
    for name, kwargs in (("intercept-only", {"intercept_only": True}),
                         ("A-type-only", {"type_only": True}),
                         ("full no-drop", {})):
        _, p, _, _ = fit_baseline(train, held, train["y"].to_numpy(), **kwargs)
        print(f"baseline {name}: held logloss_bits={logloss_bits(held['y'], p):.4f} "
              f"brier={np.mean((held['y']-p)**2):.4f} mean_p={p.mean():.4f} "
              f"observed_rate={held['y'].mean():.4f}")

    print("\n== Consistency and influence ==")
    split_rd = {}
    for split in ("validation", "test"):
        sub = h[h["split"] == split]
        res = contrast(sub, "resid", "drop")
        split_rd[split] = res["rd"]
        print_contrast(f"{split}-only adjusted", res)
    for label in SIG_TYPES:
        sub = h[h["label"] == label]
        if len(sub):
            print_contrast(f"A={label} adjusted", contrast(sub, "resid", "drop"))
    for cluster in ("session", "day", "label"):
        lo, hi, lo_name, hi_name = leave_one_out(adj["strata"], cluster)
        print(f"leave-one-{cluster}-out RD range=[{fmt(lo)},{fmt(hi)}] "
              f"min_without={lo_name} max_without={hi_name}")
    sess_agg = adj["strata"].groupby("session")[["num", "w", "n1", "n0"]].sum()
    sess_agg["rd"] = sess_agg["num"] / sess_agg["w"]
    print("largest positive session contributions:")
    for name, row in sess_agg.sort_values("num", ascending=False).head(5).iterrows():
        print(f"  {name}: RD={fmt(row['rd'])} contribution={row['num']:+.3f} "
              f"n1={int(row['n1'])} n0={int(row['n0'])}")
    print("largest negative session contributions:")
    for name, row in sess_agg.sort_values("num").head(5).iterrows():
        print(f"  {name}: RD={fmt(row['rd'])} contribution={row['num']:+.3f} "
              f"n1={int(row['n1'])} n0={int(row['n0'])}")

    print("\n== Latency profile (different type) ==")
    for lo, hi, lo_inc, hi_inc in ((0.5, 1.0, True, False),
                                   (1.0, 1.5, True, False),
                                   (1.5, 2.0, True, True),
                                   (2.0, 4.0, False, True),
                                   (4.0, 8.0, False, True)):
        tr_mask = train["offset"] + hi <= train["recording_duration"]
        he_mask = held["offset"] + hi <= held["recording_duration"]
        y_tr, _, _ = outcomes(train[tr_mask], clean_pools, lo, hi,
                              lo_inc=lo_inc, hi_inc=hi_inc)
        y_he, _, _ = outcomes(held[he_mask], clean_pools, lo, hi,
                              lo_inc=lo_inc, hi_inc=hi_inc)
        evaluate(train[tr_mask].reset_index(drop=True),
                 held[he_mask].reset_index(drop=True), y_tr, y_he,
                 f"latency [{lo},{hi}]", reps=2000, seed=SEED + int(lo * 10))

    print("\n== Controls ==")
    # Placebo future, pre-window, same-type.
    tr_mask = train["offset"] + 10 <= train["recording_duration"]
    he_mask = held["offset"] + 10 <= held["recording_duration"]
    y_tr, _, _ = outcomes(train[tr_mask], clean_pools, 5.0, 10.0,
                          lo_inc=False, hi_inc=True)
    y_he, _, _ = outcomes(held[he_mask], clean_pools, 5.0, 10.0,
                          lo_inc=False, hi_inc=True)
    placebo = evaluate(train[tr_mask].reset_index(drop=True),
                       held[he_mask].reset_index(drop=True), y_tr, y_he,
                       "placebo future (5,10]", seed=SEED + 11)

    tr_mask = train["offset"] - 10 >= 0
    he_mask = held["offset"] - 10 >= 0
    y_tr, _, _ = outcomes(train[tr_mask], clean_pools, -10.0, -5.0,
                          lo_inc=True, hi_inc=False)
    y_he, _, _ = outcomes(held[he_mask], clean_pools, -10.0, -5.0,
                          lo_inc=True, hi_inc=False)
    evaluate(train[tr_mask].reset_index(drop=True),
             held[he_mask].reset_index(drop=True), y_tr, y_he,
             "pre-window [-10,-5)", reps=2000, seed=SEED + 12)

    y_tr, _, _ = outcomes(train, clean_pools, 0.5, 2.0, kind="same")
    y_he, _, _ = outcomes(held, clean_pools, 0.5, 2.0, kind="same")
    same = evaluate(train, held, y_tr, y_he, "same-type [0.5,2.0]",
                    reps=2000, seed=SEED + 13)
    cross_minus_same = adj["rd"] - same["adj"]["rd"]
    print(f"cross-type minus same-type adjusted RD={fmt(cross_minus_same)}")

    # Placebo rise feature with primary residuals.
    rise_raw = contrast(h, "y", "rise")
    rise_adj = contrast(h, "resid", "rise")
    rise_ci, _ = cluster_bootstrap(rise_adj["strata"], "session", 2000, SEED + 14)
    print_contrast("placebo rise raw", rise_raw)
    print_contrast("placebo rise adjusted", rise_adj, rise_ci)

    # Local circular time shifts of B pool (raw contrast).
    for shift in (30.0, 60.0):
        y_shift, _, _ = outcomes(held, clean_pools, 0.5, 2.0, shift=shift)
        hh = held.copy(); hh["y_shift"] = y_shift
        print_contrast(f"local B-pool shift +{shift:.0f}s raw",
                       contrast(hh, "y_shift", "drop"))

    # Pair / clean-turn sensitivities, each with its own train baseline.
    nana_yosefa = tuple(sorted(("SW_Nana", "SW_Yosefa")))
    neo_dana = tuple(sorted(("SW_Neo", "SW_Dana")))
    for name, excl in (("exclude Nana-Yosefa outcomes", (nana_yosefa,)),
                       ("exclude Neo-Dana outcomes", (neo_dana,)),
                       ("exclude both pair families", (nana_yosefa, neo_dana))):
        y_tr, _, _ = outcomes(train, clean_pools, 0.5, 2.0, exclude_pairs=excl)
        y_he, _, _ = outcomes(held, clean_pools, 0.5, 2.0, exclude_pairs=excl)
        evaluate(train, held, y_tr, y_he, name, reps=2000, seed=SEED + 15)

    tr_mask = ~train["label"].isin(["SW_Nana", "SW_Yosefa"])
    he_mask = ~held["label"].isin(["SW_Nana", "SW_Yosefa"])
    # Also remove Nana/Yosefa from B pool via pair exclusion is insufficient
    # when A is another type; use candidate filtering through exclude pairs
    # for every A label paired with Nana/Yosefa.
    excl_ny_b = tuple(tuple(sorted((a, b))) for a in SIG_TYPES
                      for b in ("SW_Nana", "SW_Yosefa") if a != b)
    y_tr, _, _ = outcomes(train[tr_mask], clean_pools, 0.5, 2.0,
                          exclude_pairs=excl_ny_b)
    y_he, _, _ = outcomes(held[he_mask], clean_pools, 0.5, 2.0,
                          exclude_pairs=excl_ny_b)
    evaluate(train[tr_mask].reset_index(drop=True),
             held[he_mask].reset_index(drop=True), y_tr, y_he,
             "exclude Nana/Yosefa as A or B", reps=2000, seed=SEED + 16)

    tr_mask = train["clean_turn"] == 1
    he_mask = held["clean_turn"] == 1
    evaluate(train[tr_mask].reset_index(drop=True),
             held[he_mask].reset_index(drop=True),
             train.loc[tr_mask, "y"].to_numpy(),
             held.loc[he_mask, "y"].to_numpy(),
             "clean-turn only", reps=2000, seed=SEED + 17)

    # Trigger timing subgroup.
    drop_held = h[h["drop"] == 1]
    if len(drop_held):
        tt = drop_held["trigger_to_offset"].dropna()
        print(f"trigger-to-offset held drop whistles: n={len(tt)} "
              f"median={tt.median():.3f}s q25={tt.quantile(0.25):.3f} "
              f"q75={tt.quantile(0.75):.3f} within240ms={int((tt<=0.240).sum())}")
    sub = h[(h["drop"] == 0) | (h["trigger_to_offset"] <= 0.240)].copy()
    print_contrast("trigger within 240ms vs non-drop adjusted",
                   contrast(sub, "resid", "drop"))

    print("\n== Exploratory threshold/confidence sensitivities ==")
    for drop_th in (2.0, 4.0):
        opps_v, _ = build_opportunities(labels, feats, bad, clean_pools,
                                        all_sig_pools, drop_th=drop_th)
        tr_v = opps_v[opps_v["split"] == "train"].reset_index(drop=True)
        he_v = opps_v[opps_v["split"].isin(["validation", "test"])].reset_index(drop=True)
        evaluate(tr_v, he_v, tr_v["y"].to_numpy(), he_v["y"].to_numpy(),
                 f"drop threshold {drop_th:.1f} st", reps=2000, seed=SEED + 21)
    for conf_th in (0.1, 0.3):
        feats_v = contour_features(f0, conf_th)
        opps_v, _ = build_opportunities(labels, feats_v, bad, clean_pools,
                                        all_sig_pools)
        tr_v = opps_v[opps_v["split"] == "train"].reset_index(drop=True)
        he_v = opps_v[opps_v["split"].isin(["validation", "test"])].reset_index(drop=True)
        evaluate(tr_v, he_v, tr_v["y"].to_numpy(), he_v["y"].to_numpy(),
                 f"f0_conf threshold {conf_th:.1f}", reps=2000, seed=SEED + 22)

    print("\n== Secondary: who is first B, conditional on B in window ==")
    train_b = train[train["y"] == 1]
    held_b = held[held["y"] == 1].copy()
    counts0 = defaultdict(lambda: defaultdict(int))
    counts1 = defaultdict(lambda: defaultdict(int))
    for r in train_b.itertuples():
        counts0[r.label][r.first_b] += 1
        counts1[(r.label, int(r.drop))][r.first_b] += 1

    def identity_probs(a_label, drop):
        others = [t for t in SIG_TYPES if t != a_label]
        total0 = sum(counts0[a_label][t] for t in others)
        p0 = {t: (counts0[a_label][t] + 1) / (total0 + len(others)) for t in others}
        total1 = sum(counts1[(a_label, drop)][t] for t in others)
        p1 = {t: (counts1[(a_label, drop)][t] + 10 * p0[t]) / (total1 + 10)
              for t in others}
        return p0, p1

    gains, correct0, correct1 = [], 0, 0
    held_b["gain_bits"] = np.nan
    for i, r in enumerate(held_b.itertuples()):
        p0, p1 = identity_probs(r.label, int(r.drop))
        gain = math.log2(p1[r.first_b]) - math.log2(p0[r.first_b])
        gains.append(gain)
        held_b.iloc[i, held_b.columns.get_loc("gain_bits")] = gain
        correct0 += int(max(p0, key=p0.get) == r.first_b)
        correct1 += int(max(p1, key=p1.get) == r.first_b)
    gains = np.array(gains)
    # Session bootstrap of mean gain.
    agg = held_b.groupby("session")["gain_bits"].agg(["sum", "count"])
    rng = np.random.default_rng(SEED + 31)
    idx = rng.integers(0, len(agg), size=(BOOT_REPS, len(agg)))
    vals = np.empty(BOOT_REPS)
    sums, cnts = agg["sum"].to_numpy(), agg["count"].to_numpy(float)
    for start in range(0, BOOT_REPS, 1000):
        chunk = idx[start:start + 1000]
        counts = np.zeros((len(chunk), len(agg)))
        for i, row in enumerate(chunk):
            counts[i] = np.bincount(row, minlength=len(agg))
        vals[start:start + len(chunk)] = (counts @ sums) / (counts @ cnts)
    id_lo, id_hi = np.percentile(vals, [2.5, 97.5])
    print(f"identity: held B opportunities={len(held_b)} train B={len(train_b)} "
          f"mean gain M1-M0={gains.mean():+.4f} bits "
          f"session-bootstrap 95%CI=[{id_lo:+.4f},{id_hi:+.4f}] "
          f"top1 M0={correct0}/{len(held_b)} M1={correct1}/{len(held_b)}")
    for name, excl in (("exclude Nana-Yosefa", (nana_yosefa,)),
                       ("exclude Neo-Dana", (neo_dana,))):
        mask = held_b.apply(
            lambda r: tuple(sorted((r["label"], r["first_b"]))) not in excl, axis=1)
        sub = held_b[mask]
        print(f"identity {name}: n={len(sub)} mean gain={sub['gain_bits'].mean():+.4f} bits")
    print("held first-B counts by A x drop x B (nonzero):")
    tab = held_b.groupby(["label", "drop", "first_b"]).size()
    for (a_label, drop, b_label), n in tab.items():
        print(f"  {a_label} drop={int(drop)} -> {b_label}: {n}")

    print("\n== Planted-effect calibration ==")
    # Opportunities in primary strata only.
    strata_keys = set(zip(adj["strata"]["session"], adj["strata"]["label"]))
    calib = h[[(s, l) in strata_keys for s, l in zip(h["session"], h["label"])]].copy()
    # Stratum weights and drop/nondrop membership matrices.
    keys = sorted(strata_keys)
    key_to_j = {k: j for j, k in enumerate(keys)}
    w_vec = np.zeros(len(keys)); n1_vec = np.zeros(len(keys)); n0_vec = np.zeros(len(keys))
    for row in adj["strata"].itertuples():
        j = key_to_j[(row.session, row.label)]
        w_vec[j], n1_vec[j], n0_vec[j] = row.w, row.n1, row.n0
    drop_mask = calib["drop"].to_numpy() == 1
    stratum_idx = np.array([key_to_j[(s, l)] for s, l in zip(calib["session"], calib["label"])])
    p_base = calib["p_hat"].to_numpy(float)
    rng = np.random.default_rng(SEED + 41)
    for planted in (0.0, 0.03, 0.05):
        probs = np.clip(p_base + planted * drop_mask, 0.001, 0.999)
        estimates = np.empty(CALIB_WORLDS)
        for start in range(0, CALIB_WORLDS, 100):
            m = min(100, CALIB_WORLDS - start)
            y_sim = (rng.random((m, len(calib))) < probs[None, :]).astype(float)
            resid = y_sim - p_base[None, :]
            sum1 = np.zeros((m, len(keys))); sum0 = np.zeros((m, len(keys)))
            # Aggregate by stratum with matrix multiplication.
            ind1 = np.zeros((len(calib), len(keys))); ind0 = np.zeros_like(ind1)
            ind1[np.arange(len(calib))[drop_mask], stratum_idx[drop_mask]] = 1
            ind0[np.arange(len(calib))[~drop_mask], stratum_idx[~drop_mask]] = 1
            sum1 = resid @ ind1
            sum0 = resid @ ind0
            deltas = sum1 / n1_vec[None, :] - sum0 / n0_vec[None, :]
            estimates[start:start + m] = (deltas @ w_vec) / w_vec.sum()
        detect = np.mean(estimates > 1.96 * se) if np.isfinite(se) else np.nan
        print(f"planted RD={planted:+.2f}: mean estimate={estimates.mean():+.4f} "
              f"sd={estimates.std(ddof=1):.4f} positive={np.mean(estimates>0):.3f} "
              f"detect(>1.96*obsSE)={detect:.3f}")

    print("\n== Independent plain-loop recount ==")
    recount = plain_recount(folder)
    print(f"recount: eligible={recount['eligible']} drop={recount['drop']} "
          f"outcomes={recount['outcomes']} strata={recount['strata']} "
          f"n1={recount['n1']} n0={recount['n0']} raw_rd={fmt(recount['raw_rd'], 6)}")
    checks = [
        recount["eligible"] == len(held),
        recount["drop"] == int(held["drop"].sum()),
        recount["outcomes"] == int(held["y"].sum()),
        recount["strata"] == len(raw["strata"]),
        recount["n1"] == raw["n1"],
        recount["n0"] == raw["n0"],
        abs(recount["raw_rd"] - raw["rd"]) < 1e-9,
    ]
    print(f"recount agreement: {'PASS' if all(checks) else 'FAIL'}")
    if not all(checks):
        print("ERROR: independent recount disagrees", file=sys.stderr)
        return 3

    print("\n== Verdict ==")
    sample_ok = (adj["sessions"] >= 30 and adj["days"] >= 10
                 and adj["n1"] >= 100 and adj["n0"] >= 100)
    loso_lo, _, _, _ = leave_one_out(adj["strata"], "session")
    placebo_ok = (placebo["adj"]["rd"] < MEANINGFUL_RD
                  or placebo["ci"][0] <= 0 <= placebo["ci"][1])
    supported = (
        sample_ok and adj["rd"] >= MEANINGFUL_RD and ci[0] > 0
        and perm_p < 0.05 and loso_lo > 0
        and split_rd["validation"] > 0 and split_rd["test"] > 0
        and placebo_ok and cross_minus_same > 0
    )
    failed = sample_ok and (
        (adj["rd"] <= 0 and ci[1] < MEANINGFUL_RD)
        or (adj["rd"] < 0 and ci[1] < 0)
    )
    verdict = "supported" if supported else ("failed" if failed else "inconclusive")
    print(f"sample_guard={sample_ok} RD_adj={fmt(adj['rd'])} CI=[{fmt(ci[0])},{fmt(ci[1])}] "
          f"perm_p={perm_p:.4f} LOSO_min={fmt(loso_lo)} "
          f"validation_RD={fmt(split_rd['validation'])} test_RD={fmt(split_rd['test'])} "
          f"placebo_RD={fmt(placebo['adj']['rd'])} placebo_ok={placebo_ok} "
          f"cross_minus_same={fmt(cross_minus_same)}")
    print(f"plan verdict: {verdict}")
    print(f"runtime_s={time.time()-started:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
