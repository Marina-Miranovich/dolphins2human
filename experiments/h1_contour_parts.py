"""H1 (track T04): do bottlenose whistles reuse contour parts more than smooth random curves?

Needs numpy on top of the standard library. Plan, written before scoring:
experiments/h1-contour-parts-plan.md.

    python3 -I experiments/h1_contour_parts.py "$D/S02"                      # score evaluation
    python3 -I experiments/h1_contour_parts.py "$D/S02" --split development  # generator check

Method, all fixed in the plan or on the development split:

* Read every bottlenose `.ann` contour (DCLDE 2011, S02), resample it every
  10 ms with contour_summary.resample, and abstain from contours shorter than
  50 ms or with fewer than 5 resampled points.
* Cut at turning points with a 200 Hz deadband (the same hysteresis as
  contour_summary.inflections). Each part is a token: direction (rise, fall,
  or flat for a whistle that never moves 200 Hz), duration bin and
  frequency-span bin. Bin edges are terciles of the real development parts.
* Score 1: share of all parts covered by the 10 most common tokens.
  Score 2: plug-in conditional entropy (bits) of a part's token given the
  previous part's token, over whistles with 2 or more parts.
* Null: for every real whistle, a smooth random contour with the same number
  of 10 ms points (duration), the same start and end frequency, the same
  frequency range and nearly the same mean absolute slope. It is a straight
  line from start to end plus a scaled smooth random bridge (random Fourier
  features of a squared-exponential Gaussian process, zero at both ends).
  For each of LENGTH_SCALES one bridge is drawn and scaled to hit the range;
  the one whose mean absolute slope is closest to the real one is kept.
  REPLICATES copies of the whole set give the null range.
* Supported (plan): at both sites real beats every replicate on both scores,
  and still does with each file left out. Refuted: real inside the null range
  on either score at either site. Added before the evaluation run: a real
  value outside the range on the wrong side (less reuse, or less predictable
  order) also counts against H1.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contour_summary import inflections, resample  # noqa: E402
from dclde_ann import read_ann  # noqa: E402

STEP = 0.010          # s, resampling step
DEADBAND = 200.0      # Hz moved in the new direction before a turn counts
MIN_DURATION = 0.050  # s
MIN_POINTS = 5
TOP_K = 10
REPLICATES = 20
SEED = 20261221
LENGTH_SCALES = (0.04, 0.06, 0.09, 0.13, 0.19, 0.28, 0.4, 0.6, 1.0, 2.0)  # fraction of duration
FEATURES = 24         # random Fourier features per bridge
A_GRID = 48           # amplitude grid for matching the range

SITE_FOLDERS = {
    "development": {"bottlenose": None},
    "evaluation": {"tursiops_truncatus-palmyra": "palmyra", "tursiops_truncatus-socal": "socal"},
}


# ---------------------------------------------------------------- data
def load(root: Path, split: str):
    """Return [(site, file name, [resampled series])], abstentions per site and contours per site."""
    files = []
    for folder, site in SITE_FOLDERS[split].items():
        for path in sorted((root / split / folder).glob("*.ann")):
            files.append((site or ("palmyra" if path.name.lower().startswith("palmyra") else "socal"), path))
    out, abstained, total = [], Counter(), Counter()
    for site, path in files:
        _, contours = read_ann(path)
        series = []
        for c in contours:
            if len(c.times) < 2:
                continue
            total[site] += 1
            s = resample(c.times, c.freqs, STEP)
            if max(c.times) - min(c.times) < MIN_DURATION or len(s) < MIN_POINTS:
                abstained[site] += 1
                continue
            series.append(np.asarray(s, dtype=float))
        out.append((site, path.name, series))
    return out, abstained, total


# ---------------------------------------------------------------- parts
def turning_points(f: np.ndarray) -> tuple[list[int], int]:
    """Indices of confirmed turning points and the first direction (+1, -1, or 0 if never moved)."""
    turns, direction, first = [], 0, 0
    lo = hi = f[0]
    ext_i = 0
    for i in range(1, len(f)):
        x = f[i]
        if direction == 0:
            lo, hi = min(lo, x), max(hi, x)
            if x - lo >= DEADBAND:
                direction = first = 1
                ext_i = i
            elif hi - x >= DEADBAND:
                direction = first = -1
                ext_i = i
        elif direction == 1:
            if x > f[ext_i]:
                ext_i = i
            elif f[ext_i] - x >= DEADBAND:
                turns.append(ext_i)
                direction, ext_i = -1, i
        else:
            if x < f[ext_i]:
                ext_i = i
            elif x - f[ext_i] >= DEADBAND:
                turns.append(ext_i)
                direction, ext_i = 1, i
    return turns, first


def parts(f: np.ndarray) -> list[tuple[int, float, float]]:
    """[(direction, duration s, span Hz)] for the pieces between turning points."""
    turns, d = turning_points(f)
    cuts = [0] + turns + [len(f) - 1]
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        seg = f[a : b + 1]
        out.append((d, (b - a) * STEP, float(seg.max() - seg.min())))
        d = -d
    return out


def tercile_edges(xs) -> tuple[float, float]:
    q = np.quantile(np.asarray(xs, dtype=float), [1 / 3, 2 / 3])
    return float(q[0]), float(q[1])


def tokens(ps, dur_edges, span_edges) -> list[tuple[int, int, int]]:
    return [(d, int(np.digitize(t, dur_edges)), int(np.digitize(s, span_edges))) for d, t, s in ps]


# ---------------------------------------------------------------- scores
def top_coverage(seqs) -> float:
    counts = Counter(t for s in seqs for t in s)
    n = sum(counts.values())
    return sum(c for _, c in counts.most_common(TOP_K)) / n if n else float("nan")


def cond_entropy(seqs) -> tuple[float, int]:
    """Plug-in H(next | previous) in bits over within-whistle bigrams, and the bigram count."""
    pairs = Counter((a, b) for s in seqs if len(s) >= 2 for a, b in zip(s[:-1], s[1:]))
    prev = Counter()
    for (a, _), c in pairs.items():
        prev[a] += c
    n = sum(pairs.values())
    if not n:
        return float("nan"), 0
    h = -sum(c / n * math.log2(c / prev[a]) for (a, _), c in pairs.items())
    return h, n


def smoothness(series) -> tuple[float, float, float, float, float]:
    """Mean turns per whistle, shares with exactly 1 and with 2+ turns, and the median of the
    per-whistle median |second difference| (Hz per 10 ms step squared)."""
    turns = np.array([inflections(list(f), DEADBAND) for f in series])
    d2 = [float(np.median(np.abs(np.diff(f, 2)))) for f in series if len(f) >= 3]
    return (float(turns.mean()), float(np.mean(turns == 1)), float(np.mean(turns >= 2)),
            float(np.median(d2)), float(np.mean(turns >= 1)))


# ---------------------------------------------------------------- null
def synthetic(f: np.ndarray, rng: np.random.Generator, reps: int) -> tuple[np.ndarray, float]:
    """`reps` smooth random contours matched to f; also the median relative slope error."""
    n = len(f)
    t = np.linspace(0.0, 1.0, n)
    fs, fe = f[0], f[-1]
    target_range = f.max() - f.min()
    target_slope = np.mean(np.abs(np.diff(f)))
    line = fs + (fe - fs) * t
    ls = np.repeat(np.asarray(LENGTH_SCALES), reps)                   # (C,)
    c = len(ls)
    w = rng.standard_normal((c, FEATURES)) / ls[:, None]              # spectral draws
    ph = rng.uniform(0, 2 * np.pi, (c, FEATURES))
    g = np.cos(w[:, :, None] * t[None, None, :] + ph[:, :, None]).sum(1)
    g -= g[:, :1] + (g[:, -1:] - g[:, :1]) * t[None, :]               # bridge: zero at both ends
    g /= np.maximum(np.abs(g).max(1, keepdims=True), 1e-12)
    # range(line + a*g) is convex and nondecreasing in a >= 0; find a by grid + interpolation
    amax = target_range + abs(fe - fs) + 1.0
    a = np.linspace(0.0, amax, A_GRID)
    cand = line[None, None, :] + a[None, :, None] * g[:, None, :]     # (C, A, n)
    r = cand.max(2) - cand.min(2)                                     # (C, A)
    pick = np.empty(c)
    for i in range(c):
        pick[i] = np.interp(target_range, r[i], a) if r[i, -1] > r[i, 0] else 0.0
    curves = line[None, :] + pick[:, None] * g
    slope = np.abs(np.diff(curves, axis=1)).mean(1).reshape(len(LENGTH_SCALES), reps)
    best = np.abs(slope - target_slope).argmin(0)                     # per replicate
    chosen = curves.reshape(len(LENGTH_SCALES), reps, n)[best, np.arange(reps)]
    err = np.abs(slope[best, np.arange(reps)] - target_slope) / max(target_slope, 1e-9)
    return chosen, float(np.median(err))


# ---------------------------------------------------------------- report
def fmt_range(xs) -> str:
    return f"{min(xs):.3f} to {max(xs):.3f}"


def verdict_cell(real: float, null, higher_is_better: bool) -> str:
    if min(null) <= real <= max(null):
        return "inside"
    beats = real > max(null) if higher_is_better else real < min(null)
    return "beats all" if beats else "wrong side"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path, help="folder written by fetch_dclde.py (S02)")
    p.add_argument("--split", choices=("development", "evaluation"), default="evaluation")
    p.add_argument("--replicates", type=int, default=REPLICATES)
    p.add_argument("--seed", type=int, default=SEED)
    a = p.parse_args(argv)

    # bin edges from real development parts only
    dev_parts = [q for _, _, ser in load(a.root, "development")[0] for f in ser for q in parts(f)]
    dur_edges = tercile_edges([q[1] for q in dev_parts])
    span_edges = tercile_edges([q[2] for q in dev_parts])
    print(f"bin edges from {len(dev_parts)} real development parts: duration {dur_edges[0]:.3f}, {dur_edges[1]:.3f} s; "
          f"span {span_edges[0]:.0f}, {span_edges[1]:.0f} Hz")

    data, abstained, total = load(a.root, a.split)

    # per whistle: real tokens and `reps` synthetic token sequences
    rows = []  # (site, file, real_tokens, [syn_tokens per rep], real series, syn series)
    errs = []
    for fi, (site, name, ser) in enumerate(data):
        for wi, f in enumerate(ser):
            assert len(turning_points(f)[0]) == inflections(list(f), DEADBAND)
            rng = np.random.default_rng([a.seed, fi, wi])
            syn, err = synthetic(f, rng, a.replicates)
            errs.append(err)
            rows.append((site, name, tokens(parts(f), dur_edges, span_edges),
                         [tokens(parts(s), dur_edges, span_edges) for s in syn], f, syn))

    sites = sorted({r[0] for r in rows})
    n_files = len(data)
    n_empty = sum(1 for _, _, s in data if not s)
    print(f"\n{a.split}: {n_files} files ({n_empty} with no kept whistle), {sum(total.values())} contours, "
          f"{sum(abstained.values())} abstained (< {MIN_DURATION * 1000:.0f} ms or < {MIN_POINTS} points), {len(rows)} scored")
    for site in sorted(total):
        print(f"  {site}: {sum(1 for x in data if x[0] == site)} files, {total[site]} contours, {abstained[site]} abstained")
    print(f"null matching: median relative error in mean |slope| {np.median(errs):.3f} "
          f"(90th percentile {np.quantile(errs, 0.9):.3f}); start, end, duration exact; range to grid precision")

    print("\nSmoothness check (real vs synthetic replicates)")
    print("| Site | Set | Mean turns | Share 1 turn | Share 2+ turns | Median abs 2nd difference (Hz) |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for site in sites:
        sub = [r for r in rows if r[0] == site]
        m = smoothness([r[4] for r in sub])
        print(f"| {site} | real | {m[0]:.3f} | {m[1]:.3f} | {m[2]:.3f} | {m[3]:.1f} |")
        sm = [smoothness([r[5][k] for r in sub]) for k in range(a.replicates)]
        print(f"| {site} | synthetic | {fmt_range([x[0] for x in sm])} | {fmt_range([x[1] for x in sm])} "
              f"| {fmt_range([x[2] for x in sm])} | {fmt_range([x[3] for x in sm])} |")

    def score(sub):
        real = [r[2] for r in sub]
        cov = top_coverage(real)
        ent, nb = cond_entropy(real)
        ncov = [top_coverage([r[3][k] for r in sub]) for k in range(a.replicates)]
        nent = [cond_entropy([r[3][k] for r in sub]) for k in range(a.replicates)]
        return cov, ncov, ent, [x[0] for x in nent], nb, [x[1] for x in nent]

    def table(title, groups):
        print(f"\n{title}")
        print("| Group | Whistles | Parts | Top-10 coverage real | null range | | Cond. entropy real (bits) | null range | | Bigrams real / null median |")
        print("| --- | ---: | ---: | ---: | --- | --- | ---: | --- | --- | --- |")
        out = {}
        for label, sub in groups:
            cov, ncov, ent, nent, nb, nnb = score(sub)
            out[label] = (verdict_cell(cov, ncov, True), verdict_cell(ent, nent, False))
            print(f"| {label} | {len(sub)} | {sum(len(r[2]) for r in sub)} | {cov:.3f} | {fmt_range(ncov)} | {out[label][0]} "
                  f"| {ent:.3f} | {fmt_range(nent)} | {out[label][1]} | {nb} / {int(np.median(nnb))} |")
        return out

    site_res = table("Scores by site", [(s, [r for r in rows if r[0] == s]) for s in sites])
    table("Scores by file", [(f"{s}/{name}", [r for r in rows if r[1] == name])
                             for s, name, ser in data if ser])
    lofo = table("Leave one file out", [(f"{s} without {name}", [r for r in rows if r[0] == s and r[1] != name])
                                        for s, name, ser in data if ser])

    ok = all(v == ("beats all", "beats all") for v in site_res.values())
    lofo_ok = all(v == ("beats all", "beats all") for v in lofo.values())
    against = any("inside" in v or "wrong side" in v for v in site_res.values())
    verdict = "supported" if ok and lofo_ok else "refuted" if against else "inconclusive"
    print(f"\nplan verdict on {a.split}: {verdict} (both sites beat all replicates: {ok}; every leave-one-file-out: {lofo_ok})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
