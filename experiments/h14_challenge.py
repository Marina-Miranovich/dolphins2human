"""H14 challenge: exploratory checks run after the early-period score was seen. Not part of any verdict.

    python3 -P experiments/h14_challenge.py WORK    # needs det-early.pkl from h14_neo_dana_later_years.py
"""
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h14_neo_dana_later_years as M  # noqa: E402

segs = pickle.load(open(Path(sys.argv[1]) / "det-early.pkl", "rb"))
blk, A, B = M.blocks(segs), M.NEO, M.DANA


def ratio(count, seed=0):
    """count: n x 2 forward/backward per segment; block bootstrap of the log ratio."""
    per = np.zeros((blk.max() + 1, 2))
    np.add.at(per, blk, count)
    per = per[per.sum(1) > 0]
    z = per[np.random.default_rng(seed).integers(len(per), size=(2000, len(per)))].sum(1)
    lo, hi = np.percentile(np.log((z[:, 0] + .5) / (z[:, 1] + .5)), [2.5, 97.5])
    f, b = per.sum(0)
    return f"{f:.0f} after, {b:.0f} before, log ratio {np.log((f + .5) / (b + .5)):+.2f} [{lo:+.2f}, {hi:+.2f}]"


def count(w, margin=0.0):
    out = []
    for s in segs:
        a, b, dur = M.of(s, A), M.of(s, B), s["frames"] * M.H.HOP
        f, g = M.pairs(a, b, w)
        ok = (b[:, 0] >= margin) & (b[:, 1] <= dur - margin)
        out.append([(f & ok).sum(), (g & ok).sum()])
    return np.array(out)


print("1. Window:", *(f"\n   {w} s: {ratio(count(w))}" for w in (1.5, 2.0, 3.0)))
print("2. Only Dana whistles with 3 s of audio on both sides (cut segments removed):", ratio(count(2.0, 3.0)))

lab = np.array([M.label_null([s for s, g in zip(segs, blk) if g != x], A, B, blk[blk != x], np.random.default_rng(1), 1000)["pct"]
                for x in np.unique(blk[count(2.0)[:, 0] > 0])])
print(f"3. P1 percentile leaving out one block at a time: lowest {lab.min():.1f} over {len(lab)} blocks")

n = both = before = after = neither = over = 0
gb, ga, across, plain = [], [], [], []
for s in segs:
    a, b = M.of(s, A), M.of(s, B)
    dur = s["frames"] * M.H.HOP
    for d0, d1 in b:
        over += bool(len(a) and ((a[:, 0] < d1) & (a[:, 1] > d0)).any())
        if d0 < 4 or d1 > dur - 4:
            continue
        p, q = a[(a[:, 1] <= d0) & (a[:, 1] >= d0 - 4)], a[(a[:, 0] >= d1) & (a[:, 0] <= d1 + 4)]
        n += 1
        both, before, after, neither = both + bool(len(p) and len(q)), before + bool(len(p) and not len(q)), after + bool(len(q) and not len(p)), neither + bool(not len(p) and not len(q))
    for x, y in zip(a[:-1], a[1:]):
        inside = ((b[:, 0] > x[0]) & (b[:, 0] < y[0])).any()
        if y[0] - x[0] <= 10:
            (across if inside else plain).append(y[0] - x[0])
        if inside and y[0] - x[0] <= 10:
            d = b[(b[:, 0] > x[0]) & (b[:, 0] < y[0])][0]
            gb.append(d[0] - x[1])
            ga.append(y[0] - d[1])
print(f"4. Dana whistles with 4 s of audio on both sides: {n}; Neo within 4 s on both sides {both}, only before {before}, only after {after}, neither {neither}")
q = lambda v: "/".join(f"{x:.2f}" for x in np.percentile(v, [25, 50, 75]))  # noqa: E731
print(f"5. Neo, Dana, Neo runs: {len(gb)}. Silence before Dana {q(gb)} s, after Dana {q(ga)} s (quartiles)")
print(f"   Neo onset to next Neo onset: {q(across)} s across a Dana, {q(plain)} s otherwise (n {len(plain)})")
print(f"6. Dana detections overlapping a Neo in time: {over} of {sum(len(M.of(s, B)) for s in segs)}")
