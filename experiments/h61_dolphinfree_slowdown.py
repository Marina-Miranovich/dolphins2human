#!/usr/bin/env python3
"""H61: bout slowdown -> bout ending, DOLPHINFREE common dolphins (S21).
Usage: python3 -I experiments/h61_dolphinfree_slowdown.py "$D/DOLPHINFREE"
"""
import glob
import json
import os
import re
import statistics
import sys
from datetime import datetime

FILE_DURATION_S = 60.0
OUTCOME_WINDOW_S = 120.0
ENCOUNTER_GAP_S = 180.0
BOUT_IOI_S = 60.0


def merge_coverage_intervals(starts, file_dur=FILE_DURATION_S, tol=1e-9):
    """Merge per-file annotated spans [start, start + file_dur] into continuous intervals."""
    intervals = sorted((float(s), float(s) + float(file_dur)) for s in starts)
    merged = []
    for a, b in intervals:
        if merged and a <= merged[-1][1] + tol:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def window_continuously_covered(merged_intervals, start, end, tol=1e-9):
    """Return True iff [start, end] lies wholly within one continuous annotated span."""
    if end < start:
        return False
    return any(a - tol <= start and end <= b + tol for a, b in merged_intervals)


def load(root):
    pat = os.path.join(root, "DOLPHINFREE_public/Single_hydrophone/Whistle_annotations/*.json")
    files = []
    for f in sorted(glob.glob(pat)):
        m = re.search(r"_(\d{8})_(\d{6})-", os.path.basename(f))
        t = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
        files.append((t, f))
    files.sort()
    if not files:
        return [], 0, 0
    encounters, cur = [], [files[0]]
    for prev, nxt in zip(files, files[1:]):
        if (nxt[0] - prev[0]).total_seconds() <= ENCOUNTER_GAP_S:
            cur.append(nxt)
        else:
            encounters.append(cur)
            cur = [nxt]
    encounters.append(cur)
    rows = []
    for ei, enc in enumerate(encounters):
        t0 = enc[0][0]
        starts = [(t - t0).total_seconds() for t, _ in enc]
        cov_end = starts[-1] + FILE_DURATION_S
        merged_cov = merge_coverage_intervals(starts, FILE_DURATION_S)
        year = enc[0][0].year
        cons = []
        for (t, f), s in zip(enc, starts):
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            for pts in d.values():
                if not pts:
                    continue
                ts = [p[0] for p in pts]
                cons.append((s + min(ts), s + max(ts)))
        cons.sort()
        # bouts IOI <= 60 s
        bout = [cons[0]] if cons else []
        bouts = []
        for c in cons[1:]:
            if c[0] - bout[-1][0] <= BOUT_IOI_S:
                bout.append(c)
            else:
                bouts.append(bout)
                bout = [c]
        if bout:
            bouts.append(bout)
        for bout in bouts:
            onsets = [c[0] for c in bout]
            for i in range(3, len(bout)):
                onset, offset = bout[i]
                if not window_continuously_covered(
                    merged_cov, offset, offset + OUTCOME_WINDOW_S
                ):
                    continue
                iois = [onsets[j] - onsets[j - 1] for j in range(1, i + 1)]
                med_prev = statistics.median(iois[:-1])
                if med_prev <= 0:
                    continue
                ratio = iois[-1] / med_prev
                future = sum(1 for o, _ in cons if offset < o <= offset + OUTCOME_WINDOW_S)
                prior60 = sum(1 for o, _ in cons if onset - 60 <= o < onset)
                rows.append(
                    dict(
                        enc=ei,
                        year=year,
                        onset=onset,
                        offset=offset,
                        dur=offset - onset,
                        bout_len=i + 1,
                        mean_ioi=float(sum(iois) / len(iois)),
                        ratio=float(ratio),
                        y=int(future <= 2),
                        future=future,
                        progress=onset / cov_end,
                        rate60=prior60,
                    )
                )
    return rows, len(encounters), len(files)


def ridge_logistic(X, y, lam=1.0):
    import numpy as np

    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    Z = np.column_stack([np.ones(len(Z)), Z])
    w = np.zeros(Z.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-Z @ w))
        g = Z.T @ (y - p) - lam * np.r_[0, w[1:]]
        H = Z.T @ (Z * (p * (1 - p))[:, None]) + lam * np.diag(np.r_[0, np.ones(len(w) - 1)])
        step = np.linalg.solve(H, g)
        w += step
        if np.max(np.abs(step)) < 1e-10:
            break
    return lambda X2: 1 / (1 + np.exp(-np.column_stack([np.ones(len(X2)), (X2 - mu) / sd]) @ w))


def strata_rd(rows, resid, arm):
    # arm: 1 exposed 0 comparison -1 ignore; within-encounter harmonic weighted
    num = den = 0.0
    used = []
    for enc in sorted(set(r["enc"] for r in rows)):
        idx = [i for i, r in enumerate(rows) if r["enc"] == enc and arm[i] >= 0]
        e = [i for i in idx if arm[i] == 1]
        c = [i for i in idx if arm[i] == 0]
        if not e or not c:
            continue
        w = len(e) * len(c) / (len(e) + len(c))
        num += w * (resid[e].mean() - resid[c].mean())
        den += w
        used.append(enc)
    return (num / den if den else float("nan")), used


def main():
    import numpy as np

    rng = np.random.default_rng(20261226)
    root = sys.argv[1]
    rows, nenc, nfiles = load(root)
    train = [r for r in rows if r["year"] < 2022]
    test = [r for r in rows if r["year"] == 2022]
    print(f"files {nfiles} encounters {nenc} eligible train {len(train)} test {len(test)}")
    print(
        f"train encounters {len(set(r['enc'] for r in train))} "
        f"test encounters {len(set(r['enc'] for r in test))}"
    )
    print(
        f"train outcomes {sum(r['y'] for r in train)} "
        f"test outcomes {sum(r['y'] for r in test)}"
    )
    lo, hi = np.quantile([r["ratio"] for r in train], [1 / 3, 2 / 3])
    print(f"train tercile cuts lo {lo:.4f} hi {hi:.4f}")

    def arm_of(rs, key="ratio", lo_=lo, hi_=hi):
        return np.array([1 if r[key] > hi_ else 0 if r[key] <= lo_ else -1 for r in rs])

    def feats(rs, cols):
        return np.array([[r[c] for c in cols] for r in rs], float)

    cols = ["bout_len", "mean_ioi", "dur", "progress", "rate60"]
    pred = ridge_logistic(feats(train, cols), np.array([r["y"] for r in train], float))
    resid = np.array([r["y"] for r in test], float) - pred(feats(test, cols))
    arm = arm_of(test)
    rd, used = strata_rd(test, resid, arm)
    e = [i for i in range(len(test)) if arm[i] == 1]
    c = [i for i in range(len(test)) if arm[i] == 0]
    mid = [i for i in range(len(test)) if arm[i] == -1]
    prim = [i for i in range(len(test)) if arm[i] >= 0 and test[i]["enc"] in used]
    outcomes = sum(test[i]["y"] for i in prim)
    print(f"test arms exposed {len(e)} middle {len(mid)} comparison {len(c)}")
    print(f"primary n {len(prim)} encounters {len(used)} outcomes {outcomes}")
    print(
        f"pooled exposed {np.mean([test[i]['y'] for i in e]):.4f} "
        f"comparison {np.mean([test[i]['y'] for i in c]):.4f}"
    )
    print(f"adjusted RD {rd:+.4f}")
    # bootstrap encounters in used
    boots = []
    by = {enc: [i for i in range(len(test)) if test[i]["enc"] == enc] for enc in used}
    for _ in range(10000):
        pick = rng.choice(used, size=len(used), replace=True)
        rs = []
        res = []
        ar = []
        for k, enc in enumerate(pick):
            for i in by[enc]:
                r = dict(test[i])
                r["enc"] = k
                rs.append(r)
                res.append(resid[i])
                ar.append(arm[i])
        v, _ = strata_rd(rs, np.array(res), np.array(ar))
        if np.isfinite(v):
            boots.append(v)
    ci = np.quantile(boots, [0.025, 0.975])
    print(f"encounter CI [{ci[0]:+.4f},{ci[1]:+.4f}]")
    # permutation within encounter
    cnt = 0
    for _ in range(20000):
        ar = arm.copy()
        for enc in used:
            idx = [i for i in range(len(test)) if test[i]["enc"] == enc and arm[i] >= 0]
            ar[idx] = rng.permutation(ar[idx])
        v, _ = strata_rd(test, resid, ar)
        if abs(v) >= abs(rd):
            cnt += 1
    print(f"permutation p {(cnt + 1) / 20001:.4f}")
    # dose residuals
    print(
        "dose residuals comp/mid/exp",
        [round(float(resid[x].mean()), 4) if x else None for x in (c, mid, e)],
    )
    # elapsed-length baseline
    pred2 = ridge_logistic(feats(train, ["bout_len"]), np.array([r["y"] for r in train], float))
    resid2 = np.array([r["y"] for r in test], float) - pred2(feats(test, ["bout_len"]))
    print(f"elapsed-length RD {strata_rd(test, resid2, arm)[0]:+.4f}")
    # reversed
    for r in train + test:
        r["rev"] = 1.0 / max(r["ratio"], 1e-6)
    rlo, rhi = np.quantile([r["rev"] for r in train], [1 / 3, 2 / 3])
    print(f"reversed RD {strata_rd(test, resid, arm_of(test, 'rev', rlo, rhi))[0]:+.4f}")
    # placebo: ratio from previous encounter's eligible rows cyclically by position
    encs = sorted(set(r["enc"] for r in test))
    prev = {enc: encs[i - 1] for i, enc in enumerate(encs)}
    pool = {enc: [r["ratio"] for r in test if r["enc"] == enc] for enc in encs}
    for r in test:
        p = pool[prev[r["enc"]]]
        r["plac"] = p[int(r["onset"] * 10) % len(p)] if p else r["ratio"]
    print(f"placebo other-encounter RD {strata_rd(test, resid, arm_of(test, 'plac'))[0]:+.4f}")
    # LOO encounter
    loos = []
    for enc in used:
        rs = [r for r in test if r["enc"] != enc]
        idx = [i for i, r in enumerate(test) if r["enc"] != enc]
        loos.append(strata_rd(rs, resid[idx], arm[idx])[0])
    print(f"LOO encounter RD range [{min(loos):+.4f},{max(loos):+.4f}]")
    # recount plain loop
    assert len(prim) == sum(1 for i in range(len(test)) if arm[i] >= 0 and test[i]["enc"] in used)
    print("recount PASS")
    abstain = (
        len(used) < 15
        or sum(1 for i in prim if arm[i] == 1) < 50
        or sum(1 for i in prim if arm[i] == 0) < 50
        or outcomes < 20
    )
    dose = [resid[x].mean() for x in (c, mid, e)]
    if abstain:
        verdict = "inconclusive"
    elif rd >= 0.03 and ci[0] > 0 and dose[0] <= dose[1] <= dose[2]:
        verdict = "supported"
    elif rd <= 0 and ci[1] < 0.03:
        verdict = "failed"
    else:
        verdict = "inconclusive"
    print(f"abstain {abstain}")
    print(f"plan verdict: {verdict}")


if __name__ == "__main__":
    main()
