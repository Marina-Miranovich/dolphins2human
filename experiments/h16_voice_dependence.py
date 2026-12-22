#!/usr/bin/env python3
"""H16 (T02): Omnibus multi-scale cross-type voice dependence and shadow-bout control on OpenWhistle.

Pre-registered plan: experiments/h16-voice-dependence-plan.md.
Adapts the omnibus multi-scale displaced-twin and shadow-rhythm methodology of
whales2human T-1027 (S10) to OpenWhistle's seven signature whistle types (S01).

Usage:
    python3 -I experiments/h16_voice_dependence.py /path/to/S01/classification-unbalanced
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import inspect
import math
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

EXPECTED_LABELS_SHA256 = (
    "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
)
EXPECTED_F0_SHA256 = (
    "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb"
)

FEAT_NAMES = [
    "co_0_0.5",
    "on_0.5_1",
    "on_1_2",
    "on_2_4",
    "on_4_8",
    "on_8_16",
    "e2s_lt0",
    "e2s_0_0.5",
    "e2s_0.5_1",
    "e2s_1_2",
    "e2s_2_4",
    "m_dur",
    "m_pitch",
    "m_range",
    "m_snr",
]
FLOORS = np.array([0.5] * 11 + [0.05, 0.05, 0.05, 0.5], dtype=float)
TIMING_IDX = list(range(1, 11))
MARKS_IDX = list(range(11, 15))
JOINT_IDX = list(range(1, 15))
CTRL_IDX = [0]

DAY_RE = re.compile(r"Exp_(\d+_[A-Za-z]+_\d+)_")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_logistic(alpha: float = 4.0) -> LogisticRegression:
    sig = inspect.signature(LogisticRegression.__init__).parameters
    if "alpha" in sig:
        return LogisticRegression(alpha=alpha, fit_intercept=False, max_iter=1000)
    return LogisticRegression(C=1.0 / alpha, fit_intercept=False, max_iter=1000)


def parse_day(session_name: str) -> str:
    m = DAY_RE.search(session_name)
    return m.group(1) if m else session_name


def load_data(data_dir: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    labels_path = data_dir / "labels.csv"
    f0_path = data_dir / "f0.csv"

    got_labels = sha256_file(labels_path)
    got_f0 = sha256_file(f0_path)
    print(f"labels.csv sha256: {got_labels}")
    print(f"f0.csv     sha256: {got_f0}")
    if got_labels != EXPECTED_LABELS_SHA256:
        raise ValueError(
            f"labels.csv checksum mismatch: expected {EXPECTED_LABELS_SHA256}, got {got_labels}"
        )
    if got_f0 != EXPECTED_F0_SHA256:
        raise ValueError(
            f"f0.csv checksum mismatch: expected {EXPECTED_F0_SHA256}, got {got_f0}"
        )

    df = pd.read_csv(labels_path)
    sw = df[df["label_name"].str.startswith("SW_")].copy()
    sw = sw.sort_values(["split", "name", "onset", "offset", "index"]).reset_index(
        drop=True
    )

    # Read f0.csv and aggregate strictly per (split, index)
    f0 = pd.read_csv(
        f0_path,
        usecols=["split", "index", "f0_hz", "f0_conf"],
    )
    f0 = f0[(f0["f0_conf"] >= 0.1) & (f0["f0_hz"] > 0.0)]
    grouped = f0.groupby(["split", "index"], sort=False)["f0_hz"]
    f0_n = grouped.size()
    f0_med = grouped.median()
    f0_q10 = grouped.quantile(0.10)
    f0_q90 = grouped.quantile(0.90)
    f0_agg = pd.DataFrame(
        {
            "n_f0": f0_n,
            "med_hz": f0_med,
            "q10_hz": f0_q10,
            "q90_hz": f0_q90,
        }
    )
    f0_agg = f0_agg[f0_agg["n_f0"] >= 3].copy()
    f0_agg["log_med_hz"] = np.log(f0_agg["med_hz"])
    f0_agg["pitch_range_oct"] = np.log2(f0_agg["q90_hz"] / f0_agg["q10_hz"])

    sw = sw.merge(
        f0_agg[["log_med_hz", "pitch_range_oct"]].reset_index(),
        on=["split", "index"],
        how="left",
    )
    sw["log_dur"] = np.log(np.maximum(sw["duration"].to_numpy(dtype=float), 1e-4))
    sw["day"] = sw["name"].map(parse_day)
    type_map = {t: i for i, t in enumerate(sorted(sw["label_name"].unique()))}
    sw["type_id"] = sw["label_name"].map(type_map)
    return sw, type_map


def check_min_dts(df_all: pd.DataFrame) -> None:
    print("\n=== MINIMUM INTER-ONSET INTERVALS (ALL SW_* WHISTLES) ===")
    for split_label, splits in [("train", ["train"]), ("held-out (val+test)", ["validation", "test"])]:
        sub = df_all[df_all["split"].isin(splits)]
        min_same = math.inf
        min_cross = math.inf
        n_same_lt04 = 0
        n_cross_lt04 = 0
        for _, g in sub.groupby("name", sort=False):
            on = g["onset"].to_numpy(dtype=float)
            tp = g["type_id"].to_numpy(dtype=int)
            order = np.argsort(on, kind="mergesort")
            on = on[order]
            tp = tp[order]
            for i in range(len(on)):
                j = i + 1
                while j < len(on) and (on[j] - on[i]) < 1.0:
                    dt = float(on[j] - on[i])
                    if tp[j] == tp[i]:
                        if dt < min_same:
                            min_same = dt
                        if dt < 0.4:
                            n_same_lt04 += 1
                    else:
                        if dt < min_cross:
                            min_cross = dt
                        if dt < 0.4:
                            n_cross_lt04 += 1
                    j += 1
        print(
            f"  {split_label:20s}: min_same_dt={min_same:.4f}s (<0.4s: {n_same_lt04}), "
            f"min_cross_dt={min_cross:.4f}s (<0.4s: {n_cross_lt04})"
        )


def pack_qualifying_sessions(
    sw: pd.DataFrame, splits: list[str]
) -> list[dict]:
    sub = sw[sw["split"].isin(splits)].copy()
    counts = sub.groupby(["name", "type_id"]).size().unstack(fill_value=0)
    qual_names = sorted(counts[(counts >= 3).sum(axis=1) >= 2].index)
    out = []
    for sess in qual_names:
        g = sub[sub["name"] == sess].sort_values(["onset", "offset", "index"])
        out.append(
            {
                "name": sess,
                "split": str(g["split"].iloc[0]),
                "day": str(g["day"].iloc[0]),
                "T": float(g["recording_duration"].iloc[0]),
                "on": g["onset"].to_numpy(dtype=float),
                "dur": (g["offset"] - g["onset"]).to_numpy(dtype=float),
                "tp": g["type_id"].to_numpy(dtype=int),
                "ld": g["log_dur"].to_numpy(dtype=float),
                "lp": g["log_med_hz"].to_numpy(dtype=float),
                "pr": g["pitch_range_oct"].to_numpy(dtype=float),
                "sn": g["snr_db"].to_numpy(dtype=float),
            }
        )
    return out


def extract_features(
    on: np.ndarray,
    dur: np.ndarray,
    tp: np.ndarray,
    ld: np.ndarray | None = None,
    lp: np.ndarray | None = None,
    pr: np.ndarray | None = None,
    sn: np.ndarray | None = None,
    excluded_pairs: set[tuple[int, int]] | None = None,
    drop_ov50_pairs: bool = False,
    compute_marks: bool = True,
) -> tuple[np.ndarray, float]:
    """Return (15-element feature vector, unrestricted e2s<0 count across all dt>=0)."""
    order = np.argsort(on, kind="mergesort")
    on = on[order]
    dur = dur[order]
    off = on + dur
    tp = tp[order]
    if compute_marks and ld is not None:
        ld = ld[order]
        lp = lp[order]
        pr = pr[order]
        sn = sn[order]
    n = len(on)
    out = np.zeros(15, dtype=float)
    out[11:] = np.nan
    e2s_lt0_all = 0.0

    s_dur = 0.0
    n_dur = 0
    s_pit = 0.0
    s_rng = 0.0
    n_pit = 0
    s_snr = 0.0
    n_snr = 0

    for i in range(n):
        oi = on[i]
        fi = off[i]
        di = dur[i]
        ti = int(tp[i])
        j = i + 1
        while j < n and (on[j] - oi) < 16.0:
            tj = int(tp[j])
            if tj != ti:
                if excluded_pairs is not None and (ti, tj) in excluded_pairs:
                    j += 1
                    continue
                if drop_ov50_pairs:
                    ov = min(fi, off[j]) - max(oi, on[j])
                    shorter = min(di, dur[j])
                    if shorter > 0.0 and (ov / shorter) >= 0.5:
                        j += 1
                        continue
                dt = on[j] - oi
                if dt < 0.5:
                    out[0] += 1.0
                elif dt < 1.0:
                    out[1] += 1.0
                elif dt < 2.0:
                    out[2] += 1.0
                elif dt < 4.0:
                    out[3] += 1.0
                elif dt < 8.0:
                    out[4] += 1.0
                else:
                    out[5] += 1.0

                gap = on[j] - fi
                if gap < 0.0:
                    e2s_lt0_all += 1.0
                if dt >= 0.5:
                    if gap < 0.0:
                        out[6] += 1.0
                    elif gap < 0.5:
                        out[7] += 1.0
                    elif gap < 1.0:
                        out[8] += 1.0
                    elif gap < 2.0:
                        out[9] += 1.0
                    elif gap < 4.0:
                        out[10] += 1.0

                if compute_marks and ld is not None and dt < 2.0:
                    s_dur += abs(ld[j] - ld[i])
                    n_dur += 1
                    if math.isfinite(lp[i]) and math.isfinite(lp[j]):
                        s_pit += abs(lp[j] - lp[i])
                        s_rng += abs(pr[j] - pr[i])
                        n_pit += 1
                    if math.isfinite(sn[i]) and math.isfinite(sn[j]):
                        s_snr += abs(sn[j] - sn[i])
                        n_snr += 1
            j += 1

    if compute_marks:
        if n_dur > 0:
            out[11] = s_dur / n_dur
        if n_pit > 0:
            out[12] = s_pit / n_pit
            out[13] = s_rng / n_pit
        if n_snr > 0:
            out[14] = s_snr / n_snr
    return out, e2s_lt0_all


def drop_real_ov50_whistles(sess: dict) -> dict:
    """Remove shorter (tie: later) whistle from each real cross-type >=50% box-overlap pair."""
    on = sess["on"]
    dur = sess["dur"]
    off = on + dur
    tp = sess["tp"]
    n = len(on)
    drop = np.zeros(n, dtype=bool)
    for i in range(n):
        if drop[i]:
            continue
        for j in range(i + 1, n):
            if on[j] >= off[i]:
                break
            if drop[j] or tp[j] == tp[i]:
                continue
            ov = min(off[i], off[j]) - max(on[i], on[j])
            shorter = min(dur[i], dur[j])
            if shorter > 0.0 and (ov / shorter) >= 0.5:
                if dur[j] <= dur[i]:
                    drop[j] = True
                else:
                    drop[i] = True
                    break
    keep = ~drop
    return {
        "name": sess["name"],
        "split": sess["split"],
        "day": sess["day"],
        "T": sess["T"],
        "on": sess["on"][keep],
        "dur": sess["dur"][keep],
        "tp": sess["tp"][keep],
        "ld": sess["ld"][keep],
        "lp": sess["lp"][keep],
        "pr": sess["pr"][keep],
        "sn": sess["sn"][keep],
    }


def count_real_ov50_pairs(sessions: list[dict]) -> int:
    total = 0
    for s in sessions:
        on = s["on"]
        dur = s["dur"]
        off = on + dur
        tp = s["tp"]
        n = len(on)
        for i in range(n):
            for j in range(i + 1, n):
                if on[j] >= off[i]:
                    break
                if tp[j] == tp[i]:
                    continue
                ov = min(off[i], off[j]) - max(on[i], on[j])
                shorter = min(dur[i], dur[j])
                if shorter > 0.0 and (ov / shorter) >= 0.5:
                    total += 1
    return total


def sample_separated_shifts(K: int, lo: float, hi: float, rng: np.random.Generator) -> np.ndarray:
    perm = rng.permutation(K)
    if K <= 1:
        return np.zeros(K, dtype=float)
    if K == 2:
        out = np.zeros(2, dtype=float)
        out[perm[1]] = rng.choice([-1.0, 1.0]) * rng.uniform(lo, hi)
        return out
    slack = hi - (K - 1) * lo
    min_slack = 0.5 * (hi - lo)
    if slack < min_slack:
        slack = min_slack
    u = np.sort(rng.uniform(0.0, slack, size=K))
    vals = u + np.arange(K, dtype=float) * lo
    vals -= vals[0]
    out = np.zeros(K, dtype=float)
    out[perm] = vals
    return out


def compute_session_twins(
    sessions: list[dict],
    lo: float,
    hi: float,
    n_twins: int,
    rng: np.random.Generator,
    excluded_pairs: set[tuple[int, int]] | None = None,
    drop_ov50_pairs: bool = False,
    compute_marks: bool = True,
) -> dict:
    n_s = len(sessions)
    f_real = np.zeros((n_s, 15), dtype=float)
    f_twin_mean = np.zeros((n_s, 15), dtype=float)
    e2s_all_real = np.zeros(n_s, dtype=float)
    e2s_all_twin = np.zeros(n_s, dtype=float)
    z_real = np.zeros((n_s, 15), dtype=float)
    z_twins = np.zeros((n_s, n_twins, 15), dtype=float)

    for idx, s in enumerate(sessions):
        on = s["on"]
        dur = s["dur"]
        tp = s["tp"]
        T = s["T"]
        uniq, inv = np.unique(tp, return_inverse=True)
        K = len(uniq)
        fr, er = extract_features(
            on, dur, tp, s["ld"], s["lp"], s["pr"], s["sn"],
            excluded_pairs=excluded_pairs,
            drop_ov50_pairs=drop_ov50_pairs,
            compute_marks=compute_marks,
        )
        f_real[idx] = fr
        e2s_all_real[idx] = er

        ft = np.empty((n_twins, 15), dtype=float)
        et = np.empty(n_twins, dtype=float)
        for m in range(n_twins):
            sh = sample_separated_shifts(K, lo, hi, rng)
            on_t = (on + sh[inv]) % T
            ft[m], et[m] = extract_features(
                on_t, dur, tp, s["ld"], s["lp"], s["pr"], s["sn"],
                excluded_pairs=excluded_pairs,
                drop_ov50_pairs=drop_ov50_pairs,
                compute_marks=compute_marks,
            )
        e2s_all_twin[idx] = float(np.mean(et))

        for k in range(15):
            if k < 11:
                mu = float(np.mean(ft[:, k]))
                sd = math.sqrt(float(np.var(ft[:, k])) + FLOORS[k] ** 2)
                f_twin_mean[idx, k] = mu
                z_real[idx, k] = float(np.clip((fr[k] - mu) / sd, -6.0, 6.0))
                z_twins[idx, :, k] = np.clip((ft[:, k] - mu) / sd, -6.0, 6.0)
            else:
                valid = np.isfinite(ft[:, k])
                f_twin_mean[idx, k] = float(np.mean(ft[valid, k])) if valid.any() else np.nan
                if compute_marks and math.isfinite(fr[k]) and int(valid.sum()) >= 5:
                    mu = float(np.mean(ft[valid, k]))
                    sd = math.sqrt(float(np.var(ft[valid, k])) + FLOORS[k] ** 2)
                    z_real[idx, k] = float(np.clip((fr[k] - mu) / sd, -6.0, 6.0))
                    z_twins[idx, valid, k] = np.clip(
                        (ft[valid, k] - mu) / sd, -6.0, 6.0
                    )
    return {
        "f_real": f_real,
        "f_twin_mean": f_twin_mean,
        "e2s_all_real": e2s_all_real,
        "e2s_all_twin": e2s_all_twin,
        "z_real": z_real,
        "z_twins": z_twins,
    }


def fit_weights(z_real: np.ndarray, z_twins: np.ndarray, cols: list[int], alpha: float = 4.0) -> np.ndarray:
    n_twins = z_twins.shape[1]
    X_pos = z_real[:, cols]
    X_neg = z_twins[:, :, cols].reshape(-1, len(cols))
    X = np.vstack([X_pos, X_neg])
    y = np.concatenate([np.ones(len(X_pos)), np.zeros(len(X_neg))])
    ws = np.concatenate([np.ones(len(X_pos)), np.full(len(X_neg), 1.0 / n_twins)])
    clf = make_logistic(alpha=alpha)
    clf.fit(X, y, sample_weight=ws)
    w = clf.coef_[0].astype(float)
    norm = float(np.linalg.norm(w))
    if norm > 0.0:
        w = w / norm
    return w


def evaluate_scores(
    scores: np.ndarray, days: list[str], rng: np.random.Generator
) -> dict:
    n = len(scores)
    mean_s = float(np.mean(scores))
    n_pos = int(np.sum(scores > 0.0))
    frac_pos = n_pos / n

    # Session bootstrap (5,000 draws)
    b_idx = rng.integers(0, n, size=(5000, n))
    b_means = scores[b_idx].mean(axis=1)
    sess_ci = (float(np.quantile(b_means, 0.025)), float(np.quantile(b_means, 0.975)))

    # Session one-sided sign-flip p-value (10,000 flips)
    flips = rng.choice([-1.0, 1.0], size=(10000, n))
    null_s = (flips * scores[None, :]).mean(axis=1)
    sess_p = float((np.sum(null_s >= mean_s) + 1) / 10001.0)

    # Day-level cluster bootstrap & day-mean sign-flip
    uniq_days = sorted(set(days))
    day_groups = [np.where(np.array(days) == d)[0] for d in uniq_days]
    day_means = np.array([float(np.mean(scores[g])) for g in day_groups])
    n_days = len(uniq_days)
    n_days_pos = int(np.sum(day_means > 0.0))
    day_mean_obs = float(np.mean(day_means))

    # Cluster bootstrap over days (resampling whole days, weighted by sessions inside sampled days)
    d_boot = np.empty(5000, dtype=float)
    for b in range(5000):
        drawn = rng.integers(0, n_days, size=n_days)
        vals = np.concatenate([scores[day_groups[k]] for k in drawn])
        d_boot[b] = float(np.mean(vals))
    day_ci = (float(np.quantile(d_boot, 0.025)), float(np.quantile(d_boot, 0.975)))

    # Day-level mean sign-flip (10,000 flips)
    d_flips = rng.choice([-1.0, 1.0], size=(10000, n_days))
    null_d = (d_flips * day_means[None, :]).mean(axis=1)
    day_p = float((np.sum(null_d >= day_mean_obs) + 1) / 10001.0)

    # Leave-one-session-out
    total = float(np.sum(scores))
    loso = np.array([(total - scores[i]) / (n - 1) for i in range(n)])
    loso_min = float(np.min(loso))
    loso_max = float(np.max(loso))

    return {
        "n": n,
        "n_pos": n_pos,
        "frac_pos": frac_pos,
        "n_days": n_days,
        "n_days_pos": n_days_pos,
        "mean": mean_s,
        "sess_ci": sess_ci,
        "day_ci": day_ci,
        "sess_p": sess_p,
        "day_p": day_p,
        "loso_min": loso_min,
        "loso_max": loso_max,
        "day_means": dict(zip(uniq_days, day_means)),
    }


def independent_plain_loop_recount(data_dir: Path) -> tuple[int, np.ndarray, float]:
    """Zero-shared-code recount of held-out real lag-bin counts using csv.DictReader only."""
    rows_by_sess: dict[str, list[tuple[float, float, int, str]]] = {}
    with (data_dir / "labels.csv").open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["split"] not in ("validation", "test"):
                continue
            lab = row["label_name"]
            if not lab.startswith("SW_"):
                continue
            sess = row["name"]
            on = float(row["onset"])
            off = float(row["offset"])
            idx = int(row["index"])
            rows_by_sess.setdefault(sess, []).append((on, off, idx, lab))

    qual_count = 0
    counts = np.zeros(11, dtype=float)
    e2s_lt0_all = 0.0
    for sess in sorted(rows_by_sess.keys()):
        items = rows_by_sess[sess]
        by_type: dict[str, int] = {}
        for _, _, _, lab in items:
            by_type[lab] = by_type.get(lab, 0) + 1
        n_ge3 = sum(1 for v in by_type.values() if v >= 3)
        if n_ge3 < 2:
            continue
        qual_count += 1
        items.sort(key=lambda x: (x[0], x[1], x[2]))
        m = len(items)
        for i in range(m):
            oi, fi, _, ti = items[i]
            for j in range(i + 1, m):
                oj, _, _, tj = items[j]
                dt = oj - oi
                if dt >= 16.0:
                    break
                if tj == ti:
                    continue
                if dt < 0.5:
                    counts[0] += 1.0
                elif dt < 1.0:
                    counts[1] += 1.0
                elif dt < 2.0:
                    counts[2] += 1.0
                elif dt < 4.0:
                    counts[3] += 1.0
                elif dt < 8.0:
                    counts[4] += 1.0
                else:
                    counts[5] += 1.0
                gap = oj - fi
                if gap < 0.0:
                    e2s_lt0_all += 1.0
                if dt >= 0.5:
                    if gap < 0.0:
                        counts[6] += 1.0
                    elif gap < 0.5:
                        counts[7] += 1.0
                    elif gap < 1.0:
                        counts[8] += 1.0
                    elif gap < 2.0:
                        counts[9] += 1.0
                    elif gap < 4.0:
                        counts[10] += 1.0
    return qual_count, counts, e2s_lt0_all


def apply_deadtime_censor(sess: dict, dead: float = 0.4) -> dict:
    order = np.argsort(sess["on"], kind="mergesort")
    on = sess["on"][order]
    dur = sess["dur"][order]
    tp = sess["tp"][order]
    keep = np.zeros(len(on), dtype=bool)
    last_kept = -1e9
    for i in range(len(on)):
        if on[i] - last_kept >= dead:
            keep[i] = True
            last_kept = float(on[i])
    return {
        "name": sess["name"],
        "split": sess["split"],
        "day": sess["day"],
        "T": sess["T"],
        "on": on[keep],
        "dur": dur[keep],
        "tp": tp[keep],
        "ld": sess["ld"][order][keep],
        "lp": sess["lp"][order][keep],
        "pr": sess["pr"][order][keep],
        "sn": sess["sn"][order][keep],
    }


def make_planted_world(base_sessions: list[dict], kind: str, rng: np.random.Generator) -> list[dict]:
    out = []
    for s in base_sessions:
        on = s["on"].copy()
        dur = s["dur"].copy()
        tp = s["tp"].copy()
        T = s["T"]
        uniq, inv = np.unique(tp, return_inverse=True)
        K = len(uniq)
        if kind == "nothing_planted":
            sh = rng.uniform(0.0, T, size=K)
            on = (on + sh[inv]) % T
        elif kind == "shared_30s_bouts":
            sh = rng.uniform(-15.0, 15.0, size=K)
            on = (on + sh[inv]) % T
        elif kind.startswith("reply_"):
            q = float(kind.split("_")[1].replace("pct", "")) / 100.0
            sh = rng.uniform(0.0, T, size=K)
            on = (on + sh[inv]) % T
            cnts = np.bincount(inv)
            order_t = np.argsort(-cnts)
            idx_a = np.where(inv == order_t[0])[0]
            idx_b = np.where(inv == order_t[1])[0]
            b_pool = list(idx_b)
            rng.shuffle(b_pool)
            ptr = 0
            for ia in idx_a:
                if ptr >= len(b_pool):
                    break
                if rng.random() < q:
                    ib = b_pool[ptr]
                    ptr += 1
                    on[ib] = (on[ia] + dur[ia] + rng.uniform(0.5, 1.5)) % T
        out.append(
            {
                "name": s["name"],
                "split": s["split"],
                "day": s["day"],
                "T": T,
                "on": on,
                "dur": dur,
                "tp": tp,
                "ld": s["ld"],
                "lp": s["lp"],
                "pr": s["pr"],
                "sn": s["sn"],
            }
        )
    return out


def run_calibration(train_sessions: list[dict], rng: np.random.Generator) -> None:
    print("\n=== MANDATORY PLANTED-WORLD CALIBRATION (S01 train rhythms, 50/50 fit/score) ===")
    print(f"{'World':<20s} {'Worlds':>6s} | {'Wide det (p<.05)':>16s} {'Wide pos%':>10s} | {'Tight det (p<.05)':>17s} {'Tight pos%':>10s}")
    print("-" * 88)
    n_s = len(train_sessions)
    mid = n_s // 2
    n_twins_cal = 29

    for kind, n_worlds in [
        ("nothing_planted", 20),
        ("shared_30s_bouts", 10),
        ("reply_10pct", 10),
        ("reply_20pct", 10),
        ("reply_40pct", 10),
    ]:
        det_w = 0
        det_t = 0
        pos_w_list = []
        pos_t_list = []
        for _ in range(n_worlds):
            ws = make_planted_world(train_sessions, kind, rng)
            for fam, (lo, hi) in [("wide", (5.0, 60.0)), ("tight", (0.5, 2.5))]:
                res = compute_session_twins(ws, lo, hi, n_twins_cal, rng, compute_marks=False)
                w = fit_weights(res["z_real"][:mid], res["z_twins"][:mid], TIMING_IDX)
                sc = res["z_real"][mid:, TIMING_IDX] @ w
                obs = float(np.mean(sc))
                flips = rng.choice([-1.0, 1.0], size=(2000, len(sc)))
                p = float((np.sum((flips * sc[None, :]).mean(axis=1) >= obs) + 1) / 2001.0)
                frac = float(np.mean(sc > 0.0))
                if fam == "wide":
                    if p < 0.05:
                        det_w += 1
                    pos_w_list.append(frac)
                else:
                    if p < 0.05:
                        det_t += 1
                    pos_t_list.append(frac)
        print(
            f"{kind:<20s} {n_worlds:>6d} | {det_w:>9d}/{n_worlds:<6d} {100*np.mean(pos_w_list):>9.1f}% | "
            f"{det_t:>10d}/{n_worlds:<6d} {100*np.mean(pos_t_list):>9.1f}%"
        )


def make_shadow_world(
    base_sessions: list[dict],
    deadtime: bool,
    reset_rate: float,
    rng: np.random.Generator,
) -> list[dict]:
    out = []
    for s in base_sessions:
        on = s["on"].copy()
        dur = s["dur"].copy()
        tp = s["tp"].copy()
        T = s["T"]
        uniq, inv = np.unique(tp, return_inverse=True)
        K = len(uniq)
        # Step 1: shared ~30s bouts preserving exact own-bout timing
        sh = rng.uniform(-15.0, 15.0, size=K)
        on = (on + sh[inv]) % T

        # Step 2: optional bout phase-resets (non-busiest types snap bout starts within +/-0.5s of another type)
        if reset_rate > 0.0 and K >= 2:
            cnts = np.bincount(inv)
            busiest = int(np.argmax(cnts))
            for k in range(K):
                if k == busiest:
                    continue
                idx_k = np.where(inv == k)[0]
                if len(idx_k) == 0:
                    continue
                # Sort this type's whistles by onset and segment into bouts (gap > 10s)
                ord_k = idx_k[np.argsort(on[idx_k], kind="mergesort")]
                bouts: list[list[int]] = [[int(ord_k[0])]]
                for m in range(1, len(ord_k)):
                    if on[ord_k[m]] - on[ord_k[m - 1]] > 10.0:
                        bouts.append([int(ord_k[m])])
                    else:
                        bouts[-1].append(int(ord_k[m]))
                other_on = on[inv != k]
                if len(other_on) == 0:
                    continue
                for bout in bouts:
                    if rng.random() < reset_rate:
                        b_start = on[bout[0]]
                        diffs = np.abs(other_on - b_start)
                        nearest_i = int(np.argmin(diffs))
                        if diffs[nearest_i] <= 15.0:
                            target = other_on[nearest_i] + rng.uniform(-0.5, 0.5)
                            delta = target - b_start
                            for bi in bout:
                                on[bi] = (on[bi] + delta) % T

        s_new = {
            "name": s["name"],
            "split": s["split"],
            "day": s["day"],
            "T": T,
            "on": on,
            "dur": dur,
            "tp": tp,
            "ld": s["ld"],
            "lp": s["lp"],
            "pr": s["pr"],
            "sn": s["sn"],
        }
        if deadtime:
            s_new = apply_deadtime_censor(s_new, dead=0.4)
        out.append(s_new)
    return out


def run_shadow_rivals(
    held_sessions: list[dict],
    real_wide_ratios: np.ndarray,
    real_tight_ratios: np.ndarray,
    w_wide: np.ndarray,
    w_tight: np.ndarray,
    rng: np.random.Generator,
) -> None:
    print("\n=== MANDATORY SYNTHETIC SHADOW-BOUT RIVALS (10 replicates each on held-out rhythms) ===")
    rivals = [
        ("shadow_shared_30s", False, 0.0),
        ("shadow_deadtime_0.4s", True, 0.0),
        ("shadow_reset20_0.4s", True, 0.20),
        ("shadow_reset40_0.4s", True, 0.40),
    ]
    n_reps = 10
    n_twins_sh = 49
    days = [s["day"] for s in held_sessions]

    rival_results = {}
    for rname, dead, rrate in rivals:
        rw_mat = np.zeros((n_reps, 11), dtype=float)
        rt_mat = np.zeros((n_reps, 11), dtype=float)
        w_pass = 0
        t_pass = 0
        w_pos_fracs = []
        t_pos_fracs = []
        w_means = []
        t_means = []
        for rep in range(n_reps):
            ws = make_shadow_world(held_sessions, deadtime=dead, reset_rate=rrate, rng=rng)
            res_w = compute_session_twins(ws, 5.0, 60.0, n_twins_sh, rng, compute_marks=False)
            res_t = compute_session_twins(ws, 0.5, 2.5, n_twins_sh, rng, compute_marks=False)
            rw_mat[rep] = res_w["f_real"][:, :11].sum(axis=0) / np.maximum(
                res_w["f_twin_mean"][:, :11].sum(axis=0), 1e-9
            )
            rt_mat[rep] = res_t["f_real"][:, :11].sum(axis=0) / np.maximum(
                res_t["f_twin_mean"][:, :11].sum(axis=0), 1e-9
            )
            sc_w = res_w["z_real"][:, TIMING_IDX] @ w_wide
            sc_t = res_t["z_real"][:, TIMING_IDX] @ w_tight
            ev_w = evaluate_scores(sc_w, days, rng)
            ev_t = evaluate_scores(sc_t, days, rng)
            if ev_w["sess_p"] < 0.01 and ev_w["day_p"] < 0.01 and ev_w["frac_pos"] >= 0.60:
                w_pass += 1
            if ev_t["sess_p"] < 0.01 and ev_t["day_p"] < 0.01 and ev_t["frac_pos"] >= 0.60:
                t_pass += 1
            w_pos_fracs.append(ev_w["frac_pos"])
            t_pos_fracs.append(ev_t["frac_pos"])
            w_means.append(ev_w["mean"])
            t_means.append(ev_t["mean"])

        # Count how many of the 10 primary timing bins (idx 1..10) of real held-out sit outside rival min..max
        out_w = sum(
            1
            for k in range(1, 11)
            if real_wide_ratios[k] < rw_mat[:, k].min()
            or real_wide_ratios[k] > rw_mat[:, k].max()
        )
        out_t = sum(
            1
            for k in range(1, 11)
            if real_tight_ratios[k] < rt_mat[:, k].min()
            or real_tight_ratios[k] > rt_mat[:, k].max()
        )
        rival_results[rname] = (rw_mat, rt_mat, out_w, out_t)
        print(
            f"  {rname:<21s}: frozen Wide pass={w_pass:2d}/10 (mean={np.mean(w_means):+.3f}, pos={100*np.mean(w_pos_fracs):4.1f}%) | "
            f"frozen Tight pass={t_pass:2d}/10 (mean={np.mean(t_means):+.3f}, pos={100*np.mean(t_pos_fracs):4.1f}%) | "
            f"real primary bins outside range: {out_w}/10 wide, {out_t}/10 tight"
        )

    print("\n--- Shadow vs Real Held-Out Lag-Ratio Profile (WIDE ±5-60s ratios) ---")
    header = f"{'Bin':<12s} {'Real':>7s} | " + " | ".join(f"{r[0]:>18s}" for r in rivals)
    print(header)
    print("-" * len(header))
    for k in range(11):
        cells = []
        for rname, _, _ in rivals:
            mat = rival_results[rname][0][:, k]
            cells.append(f"{mat.min():.2f}-{mat.max():.2f} ({mat.mean():.2f})")
        print(f"{FEAT_NAMES[k]:<12s} {real_wide_ratios[k]:>7.3f} | " + " | ".join(f"{c:>18s}" for c in cells))

    print("\n--- Shadow vs Real Held-Out Lag-Ratio Profile (TIGHT ±0.5-2.5s ratios) ---")
    print(header)
    print("-" * len(header))
    for k in range(11):
        cells = []
        for rname, _, _ in rivals:
            mat = rival_results[rname][1][:, k]
            cells.append(f"{mat.min():.2f}-{mat.max():.2f} ({mat.mean():.2f})")
        print(f"{FEAT_NAMES[k]:<12s} {real_tight_ratios[k]:>7.3f} | " + " | ".join(f"{c:>18s}" for c in cells))


def format_eval_line(label: str, ev: dict) -> str:
    return (
        f"{label:<28s} | {ev['n_pos']:3d}/{ev['n']:<3d} ({100*ev['frac_pos']:5.1f}%) | "
        f"{ev['n_days_pos']:2d}/{ev['n_days']:<2d} ({100*ev['n_days_pos']/ev['n_days']:5.1f}%) | "
        f"{ev['mean']:+7.3f} | [{ev['sess_ci'][0]:+6.3f}, {ev['sess_ci'][1]:+6.3f}] | "
        f"[{ev['day_ci'][0]:+6.3f}, {ev['day_ci'][1]:+6.3f}] | "
        f"ps={ev['sess_p']:.4f} pd={ev['day_p']:.4f} | LOSO [{ev['loso_min']:+.3f}, {ev['loso_max']:+.3f}]"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path, help="Path to S01 classification-unbalanced export")
    parser.add_argument("--seed", type=int, default=20261222)
    parser.add_argument("--n-twins", type=int, default=99)
    args = parser.parse_args()

    t0 = time.perf_counter()
    rng = np.random.default_rng(args.seed)

    sw, type_map = load_data(args.data_dir)
    check_min_dts(sw)

    train_sessions = pack_qualifying_sessions(sw, ["train"])
    val_sessions = pack_qualifying_sessions(sw, ["validation"])
    test_sessions = pack_qualifying_sessions(sw, ["test"])
    held_sessions = pack_qualifying_sessions(sw, ["validation", "test"])

    print("\n=== DATASET & QUALIFICATION COUNTS ===")
    for nm, splits, sess_list in [
        ("train", ["train"], train_sessions),
        ("validation", ["validation"], val_sessions),
        ("test", ["test"], test_sessions),
        ("held-out (val+test)", ["validation", "test"], held_sessions),
    ]:
        sub = sw[sw["split"].isin(splits)]
        q_names = {s["name"] for s in sess_list}
        q_sub = sub[sub["name"].isin(q_names)]
        n_days = len({s["day"] for s in sess_list})
        f0_ok = int(q_sub["log_med_hz"].notna().sum())
        snr_ok = int(q_sub["snr_db"].notna().sum())
        ov50 = count_real_ov50_pairs(sess_list)
        print(
            f"  {nm:<20s}: raw_sess={sub['name'].nunique():3d}, qual_sess={len(sess_list):3d}, "
            f"qual_days={n_days:2d}, SW_whistles={len(sub):4d} (qual={len(q_sub):4d}), "
            f"f0_valid={f0_ok}/{len(q_sub)}, snr_valid={snr_ok}/{len(q_sub)}, ov>=50%_pairs={ov50}"
        )

    held_days_set = {s["day"] for s in held_sessions}
    if len(held_sessions) < 30 or len(held_days_set) < 10:
        print("plan verdict: abstain (insufficient qualifying held-out sessions or days)")
        return

    # Compute twins for train and held-out
    n_twins = args.n_twins
    tr_wide = compute_session_twins(train_sessions, 5.0, 60.0, n_twins, rng)
    tr_tight = compute_session_twins(train_sessions, 0.5, 2.5, n_twins, rng)
    ho_wide = compute_session_twins(held_sessions, 5.0, 60.0, n_twins, rng)
    ho_tight = compute_session_twins(held_sessions, 0.5, 2.5, n_twins, rng)

    # Independent zero-shared-code recount verification on held-out real lag-bin counts
    rec_qual, rec_counts, rec_e2s_all = independent_plain_loop_recount(args.data_dir)
    main_counts = ho_wide["f_real"][:, :11].sum(axis=0)
    main_e2s_all = float(ho_wide["e2s_all_real"].sum())
    assert rec_qual == len(held_sessions), f"Recount qual mismatch: {rec_qual} vs {len(held_sessions)}"
    assert np.allclose(rec_counts, main_counts), f"Recount bins mismatch: {rec_counts} vs {main_counts}"
    assert math.isclose(rec_e2s_all, main_e2s_all), f"Recount e2s_all mismatch: {rec_e2s_all} vs {main_e2s_all}"
    print(
        f"\n=== INDEPENDENT ZERO-SHARED-CODE RECOUNT VERIFIED ===\n"
        f"  Qualifying held-out sessions: {rec_qual} (exact match)\n"
        f"  All 11 timing bins + unrestricted e2s<0 ({int(rec_e2s_all)}): EXACT MATCH"
    )

    # Fit frozen omnibus weights STRICTLY on S01 train
    families = [
        ("PosCtrl (<0.5s)", CTRL_IDX),
        ("PrimaryTiming (10)", TIMING_IDX),
        ("MarksOnly (4)", MARKS_IDX),
        ("Joint (14)", JOINT_IDX),
    ]
    weights = {"wide": {}, "tight": {}}
    for fname, cols in families:
        weights["wide"][fname] = fit_weights(tr_wide["z_real"], tr_wide["z_twins"], cols)
        weights["tight"][fname] = fit_weights(tr_tight["z_real"], tr_tight["z_twins"], cols)

    print("\n=== FROZEN TRAIN-FIT OMNIBUS WEIGHTS (unit L2 norm) ===")
    for twin_fam in ["wide", "tight"]:
        w_t = weights[twin_fam]["PrimaryTiming (10)"]
        w_m = weights[twin_fam]["MarksOnly (4)"]
        w_c = weights[twin_fam]["PosCtrl (<0.5s)"]
        print(f"  [{twin_fam.upper()}] PosCtrl: {FEAT_NAMES[0]}={w_c[0]:+.3f}")
        print(
            f"  [{twin_fam.upper()}] PrimaryTiming: "
            + ", ".join(f"{FEAT_NAMES[c]}={w_t[i]:+.3f}" for i, c in enumerate(TIMING_IDX))
        )
        print(
            f"  [{twin_fam.upper()}] MarksOnly: "
            + ", ".join(f"{FEAT_NAMES[c]}={w_m[i]:+.3f}" for i, c in enumerate(MARKS_IDX))
        )

    # Score held-out validation + test pooled ONCE
    held_days = [s["day"] for s in held_sessions]
    held_splits = np.array([s["split"] for s in held_sessions])
    evals = {"wide": {}, "tight": {}}
    raw_scores = {"wide": {}, "tight": {}}

    print("\n=== HELD-OUT OMNIBUS SCORES (S01 validation + test pooled, scored ONCE) ===")
    hdr = (
        f"{'Family / Twin':<28s} | {'Sess +/N (%)':<15s} | {'Days +/D (%)':<13s} | "
        f"{'Mean':>7s} | {'Sess 95% CI':<17s} | {'Day 95% CI':<17s} | {'p-values':<19s} | {'LOSO min..max'}"
    )
    print(hdr)
    print("-" * len(hdr))
    for twin_fam, ho_res in [("wide", ho_wide), ("tight", ho_tight)]:
        for fname, cols in families:
            sc = ho_res["z_real"][:, cols] @ weights[twin_fam][fname]
            ev = evaluate_scores(sc, held_days, rng)
            evals[twin_fam][fname] = ev
            raw_scores[twin_fam][fname] = sc
            print(format_eval_line(f"{fname} [{twin_fam}]", ev))

    # Validation vs Test split breakdown (descriptive)
    print("\n=== DESCRIPTIVE SPLIT BREAKDOWN (PrimaryTiming, frozen train weights) ===")
    for twin_fam in ["wide", "tight"]:
        sc = raw_scores[twin_fam]["PrimaryTiming (10)"]
        for sp in ["validation", "test"]:
            mask = held_splits == sp
            sub_sc = sc[mask]
            print(
                f"  [{twin_fam.upper():5s}] {sp:<10s}: {int((sub_sc>0).sum()):2d}/{len(sub_sc):<2d} "
                f"({100*np.mean(sub_sc>0):5.1f}%) positive, mean={np.mean(sub_sc):+.3f}"
            )

    # Counterexamples (worst held-out sessions and days under Tight PrimaryTiming)
    sc_pt_tight = raw_scores["tight"]["PrimaryTiming (10)"]
    sc_pt_wide = raw_scores["wide"]["PrimaryTiming (10)"]
    order_worst = np.argsort(sc_pt_tight)
    print("\n=== COUNTEREXAMPLES (5 lowest-scoring held-out sessions, PrimaryTiming Tight) ===")
    for idx in order_worst[:5]:
        s = held_sessions[idx]
        print(
            f"  {s['name']} ({s['split']}, n_sw={len(s['on'])}): "
            f"tight={sc_pt_tight[idx]:+.3f}, wide={sc_pt_wide[idx]:+.3f}, "
            f"real_on_1_2={int(ho_tight['f_real'][idx, 2])} vs tight_mean={ho_tight['f_twin_mean'][idx, 2]:.2f}"
        )
    day_means_t = evals["tight"]["PrimaryTiming (10)"]["day_means"]
    worst_days = sorted(day_means_t.items(), key=lambda x: x[1])[:5]
    print("  Lowest 5 held-out days (Tight PrimaryTiming mean): " + ", ".join(f"{d}={v:+.3f}" for d, v in worst_days))

    # Full pooled held-out lag-ratio profile
    print("\n=== FULL POOLED HELD-OUT LAG-RATIO PROFILE (validation + test pooled) ===")
    print(f"{'Feature':<14s} | {'Real':>8s} | {'Wide mean':>9s} | {'R/Wide':>7s} | {'z_wide':>7s} | {'Tight mean':>10s} | {'R/Tight':>7s} | {'z_tight':>7s}")
    print("-" * 88)
    real_sum = ho_wide["f_real"][:, :11].sum(axis=0)
    wide_sum = ho_wide["f_twin_mean"][:, :11].sum(axis=0)
    tight_sum = ho_tight["f_twin_mean"][:, :11].sum(axis=0)
    real_wide_ratios = real_sum / np.maximum(wide_sum, 1e-9)
    real_tight_ratios = real_sum / np.maximum(tight_sum, 1e-9)
    for k in range(11):
        print(
            f"{FEAT_NAMES[k]:<14s} | {real_sum[k]:8.0f} | {wide_sum[k]:9.2f} | "
            f"{real_wide_ratios[k]:7.3f} | {ho_wide['z_real'][:, k].mean():+7.3f} | "
            f"{tight_sum[k]:10.2f} | {real_tight_ratios[k]:7.3f} | {ho_tight['z_real'][:, k].mean():+7.3f}"
        )
    # Unrestricted e2s < 0 (all dt >= 0)
    er_all = float(ho_wide["e2s_all_real"].sum())
    ew_all = float(ho_wide["e2s_all_twin"].sum())
    et_all = float(ho_tight["e2s_all_twin"].sum())
    print(
        f"{'e2s_lt0_ALL':<14s} | {er_all:8.0f} | {ew_all:9.2f} | "
        f"{er_all/max(ew_all,1e-9):7.3f} | {'---':>7s} | "
        f"{et_all:10.2f} | {er_all/max(et_all,1e-9):7.3f} | {'---':>7s}"
    )
    print("\n--- Acoustic Marks Summary (<2s cross-type pairs, mean across valid held-out sessions) ---")
    for k in range(11, 15):
        vw = np.isfinite(ho_wide["f_real"][:, k]) & np.isfinite(ho_wide["f_twin_mean"][:, k])
        vt = np.isfinite(ho_tight["f_real"][:, k]) & np.isfinite(ho_tight["f_twin_mean"][:, k])
        rw = float(np.mean(ho_wide["f_real"][vw, k]))
        mw = float(np.mean(ho_wide["f_twin_mean"][vw, k]))
        rt = float(np.mean(ho_tight["f_real"][vt, k]))
        mt = float(np.mean(ho_tight["f_twin_mean"][vt, k]))
        print(
            f"  {FEAT_NAMES[k]:<10s} (n={int(vw.sum()):2d}): real={rw:.4f} vs wide={mw:.4f} (diff={rw-mw:+.4f}, z={ho_wide['z_real'][:,k].mean():+.3f}) | "
            f"tight={mt:.4f} (diff={rt-mt:+.4f}, z={ho_tight['z_real'][:,k].mean():+.3f})"
        )

    # Pair & Box-Overlap Ablations
    excl_top = {
        (type_map["SW_Neo"], type_map["SW_Dana"]),
        (type_map["SW_Dana"], type_map["SW_Neo"]),
        (type_map["SW_Nana"], type_map["SW_Yosefa"]),
        (type_map["SW_Yosefa"], type_map["SW_Nana"]),
    }
    print("\n=== PAIR & BOX-OVERLAP ABLATIONS (PrimaryTiming, held-out val+test) ===")
    print(hdr)
    print("-" * len(hdr))
    ablations = [
        ("Drop Neo<->Dana & Nana<->Yosefa", excl_top, False, False),
        ("Drop >=50% box-overlap pairs", None, True, False),
        ("Drop >=50% real whistles (pre-shift)", None, False, True),
        ("Drop BOTH (top pairs + >=50% ov)", excl_top, True, False),
    ]
    for aname, ex_p, d_ov_p, d_ov_w in ablations:
        tr_s = [drop_real_ov50_whistles(s) for s in train_sessions] if d_ov_w else train_sessions
        ho_s = [drop_real_ov50_whistles(s) for s in held_sessions] if d_ov_w else held_sessions
        for twin_fam, (lo, hi) in [("wide", (5.0, 60.0)), ("tight", (0.5, 2.5))]:
            ho_ab = compute_session_twins(
                ho_s, lo, hi, n_twins, rng,
                excluded_pairs=ex_p, drop_ov50_pairs=d_ov_p, compute_marks=False,
            )
            # Frozen original train weights
            sc_f = ho_ab["z_real"][:, TIMING_IDX] @ weights[twin_fam]["PrimaryTiming (10)"]
            ev_f = evaluate_scores(sc_f, held_days, rng)
            print(format_eval_line(f"{aname[:20]} [{twin_fam[0]}:frz]", ev_f))
            # Refit weights on ablated train
            tr_ab = compute_session_twins(
                tr_s, lo, hi, n_twins, rng,
                excluded_pairs=ex_p, drop_ov50_pairs=d_ov_p, compute_marks=False,
            )
            w_refit = fit_weights(tr_ab["z_real"], tr_ab["z_twins"], TIMING_IDX)
            sc_r = ho_ab["z_real"][:, TIMING_IDX] @ w_refit
            ev_r = evaluate_scores(sc_r, held_days, rng)
            print(format_eval_line(f"{aname[:20]} [{twin_fam[0]}:ref]", ev_r))

    # Mandatory Synthetic Calibration & Shadow-Bout Rivals
    run_calibration(train_sessions, rng)
    run_shadow_rivals(
        held_sessions,
        real_wide_ratios,
        real_tight_ratios,
        weights["wide"]["PrimaryTiming (10)"],
        weights["tight"]["PrimaryTiming (10)"],
        rng,
    )

    # Pre-registered verdict logic
    ew = evals["wide"]["PrimaryTiming (10)"]
    et = evals["tight"]["PrimaryTiming (10)"]
    wide_ok = (
        ew["frac_pos"] >= 0.60
        and ew["sess_p"] < 0.01
        and ew["day_ci"][0] > 0.0
        and ew["day_p"] < 0.01
        and ew["loso_min"] > 0.0
    )
    tight_ok = (
        et["frac_pos"] >= 0.60
        and et["sess_p"] < 0.01
        and et["day_ci"][0] > 0.0
        and et["day_p"] < 0.01
        and et["loso_min"] > 0.0
    )
    if wide_ok and tight_ok:
        verdict = "supported"
    elif et["mean"] <= 0.0 or (et["sess_p"] >= 0.05 and et["day_p"] >= 0.05):
        verdict = "refuted"
    else:
        verdict = "inconclusive"

    em_t = evals["tight"]["MarksOnly (4)"]
    marks_verdict = (
        "adds fine-scale mark signal"
        if (em_t["sess_p"] < 0.05 and em_t["day_ci"][0] > 0.0)
        else "no fine-scale mark signal beyond timing"
    )

    print(f"\nruntime_sec: {time.perf_counter() - t0:.2f}")
    print(f"marks-only reading: {marks_verdict}")
    print(f"plan verdict: {verdict}")


if __name__ == "__main__":
    main()
