"""H55 (T02): does bout slowdown forecast bout ending?

Plan: experiments/h55-bout-slowdown-plan.md (committed before scoring).

    python3 -I experiments/h55_bout_slowdown.py "$D/S01/classification-unbalanced"

Reads only labels.csv from OpenWhistle classification (unbalanced),
revision 1026daf811 (S01, CC BY 4.0), outside the repository.
Needs numpy/pandas. Deterministic (seed 20261226).

Exposure: slowdown ratio = last same-type inter-onset interval /
median of earlier bout intervals (bout = same-type run, intervals
<=60 s, A at least 4th onset); exposed > train upper tercile,
comparison <= train lower tercile. Outcome: <=2 further same-type
onsets in (offset, offset+120 s], >=120 s recording after offset.
Within session x type strata, no-slowdown ridge baseline (train).
Controls: elapsed-length-only baseline, placebo other-type slowdown,
time-reversed ratio, any-type continuation.
"""

from __future__ import annotations

import argparse
import hashlib
import math
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261226
SIG_TYPES = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita",
             "SW_Shy", "SW_Yosefa"]
EXPECTED_SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
BOOT_REPS = 10000
PERM_REPS = 20000
CALIB_WORLDS = 200
MEANINGFUL_RD = 0.03
RIDGE = 1.0
DAY_RE = re.compile(r"Exp_(\d{2})_([A-Za-z]{3})_(\d{4})_")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def parse_day(session: str) -> str:
    m = DAY_RE.search(str(session))
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else str(session)


# ---------------------------------------------------------------------------
# Opportunity construction
# ---------------------------------------------------------------------------

def build_opportunities(labels: pd.DataFrame) -> pd.DataFrame:
    sig = labels[labels["label_name"].isin(SIG_TYPES)].copy()
    sig = sig.sort_values(["name", "onset", "offset", "label_name"]).reset_index(drop=True)
    rows = []
    for session, g in sig.groupby("name", sort=True):
        g = g.reset_index(drop=True)
        onsets = g["onset"].to_numpy(float)
        offsets = g["offset"].to_numpy(float)
        types = g["label_name"].to_numpy()
        splits = g["split"].to_numpy()
        snrs = g["snr_db"].to_numpy(float)
        rec_dur = float(g["recording_duration"].iloc[0])
        med_snr = float(np.nanmedian(snrs)) if np.isfinite(snrs).any() else 0.0
        type_idx = {t: np.where(types == t)[0] for t in SIG_TYPES}
        # bout position / intervals per row, per type run
        bout_len = np.zeros(len(g), dtype=int)      # onsets incl. self
        last_int = np.full(len(g), np.nan)
        med_prior = np.full(len(g), np.nan)
        mean_int = np.full(len(g), np.nan)
        for t, idx in type_idx.items():
            run_start = 0
            for k, i in enumerate(idx):
                if k > 0 and onsets[i] - onsets[idx[k - 1]] > 60.0:
                    run_start = k
                bout_len[i] = k - run_start + 1
                if bout_len[i] >= 2:
                    iv = np.diff(onsets[idx[run_start:k + 1]])
                    last_int[i] = iv[-1]
                    mean_int[i] = float(np.mean(iv))
                    if len(iv) >= 2:
                        med_prior[i] = float(np.median(iv[:-1]))
        for i in range(len(g)):
            if bout_len[i] < 4 or not np.isfinite(med_prior[i]) or med_prior[i] <= 0:
                continue
            onset, offset = float(onsets[i]), float(offsets[i])
            if offset + 120.0 > rec_dur:
                continue
            a_type = types[i]
            same_on = onsets[type_idx[a_type]]
            further_same = int(np.sum((same_on > offset) & (same_on <= offset + 120.0)))
            further_any = int(np.sum((onsets > offset) & (onsets <= offset + 120.0)))
            other_prior60 = int(np.sum((onsets >= onset - 60.0) & (onsets < onset)
                                       & (types != a_type)))
            # placebo: other type's eligible bout, latest onset before A
            placebo_ratio = np.nan
            best_onset = -np.inf
            for t in SIG_TYPES:
                if t == a_type:
                    continue
                cand = [j for j in type_idx[t]
                        if onsets[j] < onset and bout_len[j] >= 4
                        and np.isfinite(med_prior[j]) and med_prior[j] > 0]
                if cand:
                    j = max(cand, key=lambda j: onsets[j])
                    if onsets[j] > best_onset:
                        best_onset = onsets[j]
                        placebo_ratio = last_int[j] / med_prior[j]
            ratio = last_int[i] / med_prior[i]
            rows.append({
                "session": session, "day": parse_day(session),
                "split": splits[i], "a_type": a_type,
                "onset": onset, "offset": offset,
                "duration": offset - onset,
                "snr_db": snrs[i] if np.isfinite(snrs[i]) else med_snr,
                "progress": onset / rec_dur if rec_dur > 0 else 0.0,
                "bout_len": int(bout_len[i]), "mean_int": mean_int[i],
                "last_int": last_int[i], "med_prior": med_prior[i],
                "ratio": ratio, "rev_ratio": 1.0 / ratio if ratio > 0 else np.nan,
                "placebo_ratio": placebo_ratio,
                "other_rate60": other_prior60 / 60.0,
                "further_same": further_same, "further_any": further_any,
                "outcome": int(further_same <= 2),
                "outcome_any": int(further_any <= 2),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Baseline + stratified RD
# ---------------------------------------------------------------------------

def design(df: pd.DataFrame, numeric: list[str], stats=None):
    cols = [np.ones(len(df))]
    names = ["intercept"]
    for t in SIG_TYPES[1:]:
        cols.append((df["a_type"] == t).to_numpy(float))
        names.append(t)
    if stats is None:
        stats = {}
        for c in numeric:
            v = df[c].to_numpy(float)
            stats[c] = (float(np.mean(v)), float(np.std(v)) or 1.0)
    for c in numeric:
        mu, sd = stats[c]
        cols.append((df[c].to_numpy(float) - mu) / sd)
        names.append(c)
    return np.column_stack(cols), names, stats


def fit_ridge_logistic(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    beta = np.zeros(X.shape[1])
    pen = np.eye(X.shape[1]) * RIDGE
    pen[0, 0] = 0.0
    for _ in range(100):
        p = 1.0 / (1.0 + np.exp(-X @ beta))
        w = np.maximum(p * (1 - p), 1e-9)
        grad = X.T @ (y - p) - pen @ beta
        hess = (X.T * w) @ X + pen
        step = np.linalg.solve(hess, grad)
        beta = beta + step
        if np.max(np.abs(step)) < 1e-10:
            break
    return beta


def add_baseline(train, df, numeric, outcome="outcome"):
    Xtr, _, stats = design(train, numeric)
    beta = fit_ridge_logistic(Xtr, train[outcome].to_numpy(float))
    X, _, _ = design(df, numeric, stats)
    return 1.0 / (1.0 + np.exp(-X @ beta))


def strata_rd(df: pd.DataFrame, resid: np.ndarray, arm: np.ndarray,
              strata_cols=("session", "a_type")):
    """Harmonic-weighted within-stratum exposed-minus-comparison RD."""
    d = df.assign(_r=resid, _a=arm)
    num = den = 0.0
    used = []
    for key, g in d.groupby(list(strata_cols), sort=True):
        e = g[g["_a"] == 1]["_r"].to_numpy()
        c = g[g["_a"] == 0]["_r"].to_numpy()
        if len(e) and len(c):
            w = len(e) * len(c) / (len(e) + len(c))
            num += w * (e.mean() - c.mean())
            den += w
            used.append(key)
    return (num / den if den else math.nan), used


def primary_frame(df, arm):
    d = df.assign(_a=arm)
    keep = []
    for _, g in d.groupby(["session", "a_type"], sort=True):
        if (g["_a"] == 1).any() and (g["_a"] == 0).any():
            keep.append(g[g["_a"].isin([0, 1])])
    return pd.concat(keep) if keep else d.iloc[0:0]



def _codes(df):
    keys = list(zip(df["session"], df["a_type"]))
    uniq = {k: i for i, k in enumerate(sorted(set(keys)))}
    return np.array([uniq[k] for k in keys]), len(uniq)


def _rd_fast(codes, n_strata, resid, arm, row_w=None):
    w = np.ones(len(resid)) if row_w is None else row_w.astype(float)
    e = arm == 1
    c = arm == 0
    ne = np.bincount(codes[e], weights=w[e], minlength=n_strata)
    nc = np.bincount(codes[c], weights=w[c], minlength=n_strata)
    se = np.bincount(codes[e], weights=w[e] * resid[e], minlength=n_strata)
    sc = np.bincount(codes[c], weights=w[c] * resid[c], minlength=n_strata)
    ok = (ne > 0) & (nc > 0)
    if not ok.any():
        return math.nan
    wt = ne[ok] * nc[ok] / (ne[ok] + nc[ok])
    diff = se[ok] / ne[ok] - sc[ok] / nc[ok]
    return float(np.sum(wt * diff) / np.sum(wt))


def cluster_ci(df, resid, arm, cluster_col, rng):
    codes, ns = _codes(df)
    clusters = df[cluster_col].unique()
    cidx = {c: i for i, c in enumerate(clusters)}
    row_cluster = np.array([cidx[c] for c in df[cluster_col]])
    vals = []
    for _ in range(BOOT_REPS):
        pick = rng.integers(0, len(clusters), size=len(clusters))
        counts = np.bincount(pick, minlength=len(clusters)).astype(float)
        rd = _rd_fast(codes, ns, resid, arm, counts[row_cluster])
        if np.isfinite(rd):
            vals.append(rd)
    return np.percentile(vals, [2.5, 97.5]), len(vals)


def permutation_p(df, resid, arm, observed, rng):
    codes, ns = _codes(df)
    groups = [np.where(codes == k)[0] for k in range(ns)]
    count2 = count1 = 0
    for _ in range(PERM_REPS):
        a = arm.copy()
        for idx in groups:
            a[idx] = rng.permutation(a[idx])
        rd = _rd_fast(codes, ns, resid, a)
        count2 += int(abs(rd) >= abs(observed))
        count1 += int(rd >= observed)
    return (count2 + 1) / (PERM_REPS + 1), (count1 + 1) / (PERM_REPS + 1)


# -+
# Independent recount (plain loops, all boxes)
# ---------------------------------------------------------------------------

def recount(labels, held):
    sig = labels[labels["label_name"].isin(SIG_TYPES)]
    by_session = {s: g.sort_values("onset") for s, g in sig.groupby("name")}
    checked = mismatches = 0
    for _, row in held.iterrows():
        g = by_session[row["session"]]
        same = [float(o) for o, t in zip(g["onset"], g["label_name"])
                if t == row["a_type"]]
        prior = [o for o in same if o < row["onset"]]
        # bout intervals ending at A
        ivs = []
        prev = row["onset"]
        for o in reversed(prior):
            iv = prev - o
            if iv > 60.0:
                break
            ivs.append(iv)
            prev = o
        ivs = ivs[::-1]
        ratio = ivs[-1] / float(np.median(ivs[:-1])) if len(ivs) >= 3 else np.nan
        further = sum(1 for o in same if row["offset"] < o <= row["offset"] + 120.0)
        checked += 1
        if not (abs(ratio - row["ratio"]) < 1e-9
                and further == row["further_same"]
                and len(ivs) + 1 == row["bout_len"]):
            mismatches += 1
    return checked, mismatches


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    args = ap.parse_args()
    t0 = time.time()
    labels_path = Path(args.data_dir) / "labels.csv"
    digest = sha256(labels_path)
    print(f"labels.csv sha256 {digest}")
    assert digest == EXPECTED_SHA, "labels.csv checksum mismatch"
    labels = pd.read_csv(labels_path)
    opp = build_opportunities(labels)
    train = opp[opp["split"] == "train"].reset_index(drop=True)
    held = opp[opp["split"].isin(["validation", "test"])].reset_index(drop=True)
    lo, hi = np.quantile(train["ratio"], [1 / 3, 2 / 3])
    rev_lo, rev_hi = np.quantile(train["rev_ratio"], [1 / 3, 2 / 3])
    print(f"train eligible {len(train)} ({train['session'].nunique()} sessions); "
          f"ratio terciles lo={lo:.4f} hi={hi:.4f}; rev lo={rev_lo:.4f} hi={rev_hi:.4f}")
    print(f"held-out eligible {len(held)} ({held['session'].nunique()} sessions/"
          f"{held['day'].nunique()} days, {held['outcome'].sum()} outcomes)")

    def arm_of(ratio, lo_, hi_):
        return np.where(ratio > hi_, 1, np.where(ratio <= lo_, 0, 2))

    arm = arm_of(held["ratio"].to_numpy(), lo, hi)
    for name, a in [("exposed", 1), ("middle", 2), ("comparison", 0)]:
        m = arm == a
        print(f"  {name}: n={m.sum()} outcomes={held['outcome'].to_numpy()[m].sum()} "
              f"rate={held['outcome'].to_numpy()[m].mean():.4f}")

    full_num = ["bout_len", "mean_int", "duration", "snr_db", "progress",
                "other_rate60"]
    pred = add_baseline(train, held, full_num)
    resid = held["outcome"].to_numpy(float) - pred
    prim = primary_frame(held, arm)
    ppos = [held.index.get_loc(i) for i in prim.index]
    p_arm, p_resid = arm[ppos], resid[ppos]
    rd, strata = strata_rd(prim, p_resid, p_arm)
    raw_rd, _ = strata_rd(prim, prim["outcome"].to_numpy(float), p_arm)
    pooled_e = held["outcome"].to_numpy()[arm == 1]
    pooled_c = held["outcome"].to_numpy()[arm == 0]
    print(f"primary strata {len(prim)} ({(p_arm==1).sum()}/{(p_arm==0).sum()}, "
          f"{prim['outcome'].sum()} outcomes, {len(strata)} strata, "
          f"{prim['session'].nunique()} sessions/{prim['day'].nunique()} days)")
    print(f"pooled exposed {pooled_e.sum()}/{len(pooled_e)}={pooled_e.mean():.4f} "
          f"comparison {pooled_c.sum()}/{len(pooled_c)}={pooled_c.mean():.4f}")
    print(f"raw within-stratum RD {raw_rd:+.4f}; adjusted RD {rd:+.4f}")

    rng = np.random.default_rng(SEED)
    (slo, shi), nb = cluster_ci(prim, p_resid, p_arm, "session", rng)
    (dlo, dhi), _ = cluster_ci(prim, p_resid, p_arm, "day", rng)
    p2, p1 = permutation_p(prim, p_resid, p_arm, rd, rng)
    print(f"session CI [{slo:+.4f},{shi:+.4f}] ({nb} reps); day CI [{dlo:+.4f},{dhi:+.4f}]; "
          f"permutation p two-sided {p2:.4f} one-sided {p1:.4f}")

    abstain = (prim["session"].nunique() < 30 or (p_arm == 1).sum() < 100
               or (p_arm == 0).sum() < 100 or prim["outcome"].sum() < 20)
    print(f"abstention triggered: {abstain}")

    # dose residuals by tercile (all held-out)
    dose = [resid[arm == a].mean() for a in (0, 2, 1)]
    print(f"dose residuals comparison/middle/exposed "
          f"{dose[0]:+.4f}/{dose[1]:+.4f}/{dose[2]:+.4f}")
    dose_mono = dose[0] <= dose[1] <= dose[2]
    # continuous slope within strata: residual on log2 ratio, demeaned
    lr = np.log2(prim["ratio"].to_numpy())
    d = prim.assign(_r=p_resid, _x=lr)
    num = den = 0.0
    for _, g in d.groupby(["session", "a_type"]):
        x = g["_x"].to_numpy() - g["_x"].mean()
        num += float(x @ (g["_r"].to_numpy() - g["_r"].mean()))
        den += float(x @ x)
    print(f"continuous slope per doubling {num/den if den else math.nan:+.4f}")

    # control 1: elapsed-length-only baseline
    pred_len = add_baseline(train, held, ["bout_len"])
    rd_len, _ = strata_rd(prim, (held["outcome"].to_numpy(float) - pred_len)[ppos], p_arm)
    print(f"control elapsed-length-only baseline RD {rd_len:+.4f}")
    # control 2: placebo other-type slowdown
    parm = arm_of(held["placebo_ratio"].to_numpy(), lo, hi)
    parm = np.where(np.isfinite(held["placebo_ratio"]), parm, 2)
    pprim = primary_frame(held, parm)
    pp = [held.index.get_loc(i) for i in pprim.index]
    rd_placebo, _ = strata_rd(pprim, resid[pp], parm[pp])
    print(f"control placebo-type slowdown RD {rd_placebo:+.4f} "
          f"(primary n={len(pprim)}, exposed={(parm[pp]==1).sum()}; "
          f"placebo finite {np.isfinite(held['placebo_ratio']).sum()}/{len(held)} held-out, "
          f"arms exposed={(parm==1).sum()} middle={(parm==2).sum()} "
          f"comparison={(parm==0).sum()})")
    # control 3: time-reversed ratio
    rarm = arm_of(held["rev_ratio"].to_numpy(), rev_lo, rev_hi)
    rprim = primary_frame(held, rarm)
    rp = [held.index.get_loc(i) for i in rprim.index]
    rd_rev, _ = strata_rd(rprim, resid[rp], rarm[rp])
    print(f"control time-reversed ratio RD {rd_rev:+.4f} (n={len(rprim)}; "
          "reciprocal ratio, sign-flipped primary, no independent evidence)")
    # control 4: any-type continuation outcome
    pred_any = add_baseline(train, held, full_num, outcome="outcome_any")
    resid_any = held["outcome_any"].to_numpy(float) - pred_any
    rd_any, _ = strata_rd(prim, resid_any[ppos], p_arm)
    print(f"control any-type ending RD {rd_any:+.4f} "
          f"(held-out any-ending rate {held['outcome_any'].mean():.4f})")

    # splits, LOO, equal-weight
    for split in ("validation", "test"):
        m = (held["split"] == split).to_numpy()
        sub = held[m]
        rd_s, _ = strata_rd(primary_frame(sub, arm[m]),
                            resid[m][[list(sub.index).index(i)
                                      for i in primary_frame(sub, arm[m]).index]],
                            arm[m][[list(sub.index).index(i)
                                    for i in primary_frame(sub, arm[m]).index]])
        print(f"{split} RD {rd_s:+.4f} (eligible {m.sum()})")
    for col in ("session", "day", "a_type"):
        vals = []
        for v in prim[col].unique():
            m = (prim[col] != v).to_numpy()
            r, _ = strata_rd(prim[m], p_resid[m], p_arm[m])
            if np.isfinite(r):
                vals.append(r)
        print(f"leave-one-{col}-out RD range [{min(vals):+.4f},{max(vals):+.4f}]")
    for col in ("session", "day"):
        vals = []
        for _, g in prim.assign(_r=p_resid, _a=p_arm).groupby(col):
            e, c = g[g["_a"] == 1]["_r"], g[g["_a"] == 0]["_r"]
            if len(e) and len(c):
                vals.append(e.mean() - c.mean())
        print(f"equal-{col} RD {np.mean(vals):+.4f} ({len(vals)} {col}s with both arms)")
    # counterexample strata: largest weight strata with negative diff
    rows = []
    for key, g in prim.assign(_r=p_resid, _a=p_arm).groupby(["session", "a_type"]):
        e, c = g[g["_a"] == 1]["_r"], g[g["_a"] == 0]["_r"]
        if len(e) and len(c):
            rows.append((len(e) * len(c) / (len(e) + len(c)), key,
                         e.mean() - c.mean(), len(e), len(c)))
    rows.sort(reverse=True)
    print("largest strata (weight, session/type, diff, n_exp, n_comp):")
    for r in rows[:5]:
        print(f"  {r[0]:.1f} {r[1]} {r[2]:+.4f} {r[3]}/{r[4]}")
    neg = [r for r in rows if r[2] < 0]
    print(f"counterexample strata: {len(neg)}/{len(rows)} negative; "
          f"largest negative weight {neg[0][0]:.1f} diff {neg[0][2]:+.4f}" if neg
          else "counterexample strata: none")

    # planted calibration: add +0.03 to exposed outcome prob via residuals
    clears = 0
    for _ in range(CALIB_WORLDS):
        sim = (rng.random(len(prim)) < np.clip(
            pred[ppos] + MEANINGFUL_RD * p_arm, 0, 1)).astype(float)
        r, _ = strata_rd(prim, sim - pred[ppos], p_arm)
        clears += int(r >= MEANINGFUL_RD)
    print(f"planted +0.03 clears bar {clears/CALIB_WORLDS:.3f} of worlds")

    checked, mism = recount(labels, held)
    print(f"recount: {checked} held-out checked, {mism} mismatches "
          f"({'PASS' if mism == 0 else 'FAIL'})")
    assert mism == 0

    controls_pass = (rd_len >= MEANINGFUL_RD and rd_placebo < MEANINGFUL_RD
                     and rd_placebo < rd and rd_rev < MEANINGFUL_RD
                     and rd_any < rd)
    print(f"controls pass: {controls_pass} (elapsed>={MEANINGFUL_RD}: "
          f"{rd_len >= MEANINGFUL_RD}, placebo ok: {rd_placebo < MEANINGFUL_RD and rd_placebo < rd}, "
          f"reversed ok: {rd_rev < MEANINGFUL_RD}, any-type ok: {rd_any < rd})")
    if abstain:
        verdict = "inconclusive"
    elif rd >= MEANINGFUL_RD and slo > 0 and dose_mono and controls_pass:
        verdict = "supported"
    elif rd <= 0 and shi < MEANINGFUL_RD:
        verdict = "failed"
    else:
        verdict = "inconclusive"
    print(f"runtime {time.time()-t0:.1f}s")
    print(f"plan verdict: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
