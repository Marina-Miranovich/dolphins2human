"""Analyze H29 in 10 ms frames. Do not join consecutive segments."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import numpy as np

BINS = (0, 50, 100, 200, 500)


def load(folder):
    rows = {}
    for i in range(17):
        for j, (year, length, calls) in enumerate(json.loads(
                (folder / f"events-{i:02d}.json").read_text())):
            rows[i, j] = year, length, calls
    assert len(rows) == 3370
    return rows


def pairs(calls):
    for a, b in combinations(sorted(calls), 2):
        if a[2] != b[2]:
            yield a, b, b[0] - a[1]


def histogram(calls, omit=None):
    return np.bincount([np.searchsorted(BINS, gap, side="right")
                        for a, b, gap in pairs(calls)
                        if omit != tuple(sorted((a[2], b[2])))],
                       minlength=6)[:5]


def censor(calls):
    kept = []
    for event in sorted(calls):
        if not kept or event[0] >= kept[-1][0] + 40:
            kept.append(event)
    return kept


def phases(calls, length, rng, mode, n):
    """Rigidly shift each type. Return simulated starts and original durations."""
    starts, ends, labels = zip(*calls)
    kinds, idx = np.unique(labels, return_inverse=True)
    shape = n, len(kinds)
    if mode == "tight":
        shift = rng.choice([-1, 1], shape) * rng.integers(50, 251, shape)
        shift[np.arange(n), rng.integers(len(kinds), size=n)] = 0
    elif mode == "aligned":
        first = np.array([min(s for s, e, k in calls if k == name) for name in kinds])
        shift = rng.integers(length, size=(n, 1)) - first + rng.integers(-20, 21, shape)
    else:
        shift = rng.integers(length, size=shape)
    return (shift[:, idx] + starts) % length, np.subtract(ends, starts)


def shifted(calls, length, rng, mode):
    starts, dur = phases(calls, length, rng, mode, 999)
    result = np.zeros((999, 5), dtype=int)
    for i, j in combinations(range(len(calls)), 2):
        if calls[i][2] == calls[j][2]:
            continue
        dt = starts[:, j] - starts[:, i]
        gap = np.where(dt > 0, dt - dur[i], -dt - dur[j])
        gap[dt == 0] = -min(dur[i], dur[j])
        bins = np.searchsorted(BINS, gap, side="right")
        keep = bins < 5
        result[np.flatnonzero(keep), bins[keep]] += 1
    return result


def rivals(calls, length, rng):
    result = []
    for mode in ["broad", "aligned"]:
        starts, dur = phases(calls, length, rng, mode, 10)
        for start in starts:
            world = [(int(s), int(s + d), c[2]) for s, d, c in zip(start, dur, calls)]
            result.append([histogram(world)[2], histogram(censor(world))[2]])
    return np.array(result).reshape(2, 10, 2)


def recount(rows):
    # Reconstruct counts without combinations, searchsorted or histogram.
    counts = [0] * 5
    for year, length, calls in rows.values():
        for j, (start, end, k) in enumerate(calls):
            for prev, off, other in calls[:j]:
                assert prev <= start
                if other == k:
                    continue
                delta = start - off
                if delta < 500:
                    column = 0 if delta < 0 else 1 if delta < 50 else 2 if delta < 100 else 3 if delta < 200 else 4
                    counts[column] += 1
    return counts


def summarize(rows, label):
    counts = np.array([histogram(c) for _, _, c in rows.values()])
    actual = counts.sum(axis=0)
    assert list(actual) == recount(rows)
    types = Counter(k for _, _, calls in rows.values() for _, _, k in calls)
    n = sum(bool(c) for _, _, c in rows.values())
    short = sum(b[0] - a[0] < 40 for _, _, c in rows.values() for a, b, _ in pairs(c))
    print(label, "segments, hours, with calls, contributing, short onsets, calls, bins",
          len(rows), round(sum(t for _, t, _ in rows.values()) / 360000, 3), n,
          np.count_nonzero(counts.sum(1)), short, sum(types.values()), actual)
    print(dict(types))
    return counts


def analyze(rows):
    rng = np.random.default_rng(29)
    counts = summarize(rows, "primary")
    actual = counts.sum(axis=0)
    segment_diff = counts[:, 2] - counts[:, 1]
    boot = [rng.choice(segment_diff, (100, len(rows))).sum(axis=1) for _ in range(50)]
    print("peak - previous, 95% segment bootstrap", segment_diff.sum(),
          np.quantile(np.concatenate(boot), [.025, .975]))
    active = [(t, c) for year, t, c in rows.values() if len({k for _, _, k in c}) > 1]
    for mode in ["tight", "broad"]:
        null = sum((shifted(c, t, rng, mode) for t, c in active), np.zeros((999, 5), int))
        print(mode, "mean", null.mean(0).round(2), "peak interval",
              np.quantile(null[:, 2], [.025, .975]), "upper-tail p",
              (1 + np.sum(null[:, 2] >= actual[2])) / 1000)
    shadows = sum((rivals(c, t, rng) for t, c in active), np.zeros((2, 10, 2), int))
    print("shadow peak counts, broad/aligned, before and after censor", shadows.tolist())
    print("imposed 400 ms", sum(histogram(censor(c)) for t, c in active))
    for name, drop, merge in [("pooled", set(), True), ("no past types", {"Dana", "Shy"}, False)]:
        print(name, sum(histogram([(s, e, "NY" if merge and k in {"Nana", "Yosefa"} else k)
                                   for s, e, k in c if k not in drop]) for _, c in active))
    for i in range(17):
        print("omit shard", i, counts[[k[0] != i for k in rows]].sum(0))
    for pair in sorted({tuple(sorted((a[2], b[2]))) for _, c in active for a, b, _ in pairs(c)}):
        print("omit pair", *pair, sum(histogram(c, pair) for _, c in active))
    # H17 requires 60 s on either side of a focal event.
    print("H17 edge-eligible", sum(s >= 6000 and t - e >= 6000
                                  for _, t, c in rows.values() for s, e, _ in c))


def mirror(length, calls):
    return sorted((length - e, length - s, k) for s, e, k in calls)


def cues(length, calls):
    """Eligibility only for H17. A segment must have both cue states."""
    states = []
    for s, e, k in calls:
        if s < 6000 or length - e < 6000:
            continue
        lags = [e - start for start, _, other in calls if k != other]
        if any(1000 <= t < 6000 for t in lags):
            states.append(any(0 <= t < 1000 for t in lags))
    return states


def order(calls):
    return Counter((a[2], b[2]) for a, b, gap in pairs(calls) if 50 <= gap < 100)


def direction(rows, pooled):
    contrasts = []
    totals = Counter()
    for _, t, c in rows.values():
        if pooled:
            c = [(s, e, "NY" if k in {"Nana", "Yosefa"} else k)
                 for s, e, k in c if k not in {"Dana", "Shy"}]
        fwd, rev = order(c), order(mirror(t, c))
        assert fwd == Counter({(b, a): n for (a, b), n in rev.items()})
        totals.update(fwd)
        if fwd:
            contrasts.append({(a, b): fwd[a, b] - rev[a, b]
                              for a, b in set(fwd) | set(rev) if a < b})
    keys = sorted(set().union(*contrasts))
    if not keys:
        print("No directed contrasts")
        return
    x = np.array([[d.get(k, 0) for k in keys] for d in contrasts])
    denom = np.maximum(1, np.linalg.norm(x, axis=0))
    obs = np.abs(x.sum(0)) / denom
    rng = np.random.default_rng(29)
    flips = rng.choice([-1, 1], (9999, len(x)))
    maximum = (np.abs(flips @ x) / denom).max(axis=1)
    print("pooled and roster-filtered", pooled, "pair, forward, reverse, adjusted p")
    for (a, b), z in zip(keys, obs):
        print(a, b, totals[a, b], totals[b, a], (1 + np.sum(maximum >= z)) / 10000)


def shuffle_rising(rows):
    """Hold all event times fixed and permute only the two rising labels."""
    rng = np.random.default_rng(29)
    counts = np.zeros((1000, 2), int)
    for _, _, events in rows.values():
        selected = [(s, e, k) for s, e, k in events if k in {"Nana", "Yosefa"}]
        if len({k for _, _, k in selected}) < 2:
            continue
        labels = np.array([k == "Nana" for s, e, k in selected])
        worlds = np.tile(labels, (1000, 1))
        worlds[1:] = rng.permuted(worlds[1:], axis=1)
        for j, (s, _, _) in enumerate(selected):
            for i, (_, e, _) in enumerate(selected[:j]):
                if 0 <= s - e < 100:
                    counts[:, (s-e)//50] += worlds[:, i] != worlds[:, j]
    for label, values in [("peak", counts[:, 1]), ("difference", counts[:, 1] - counts[:, 0])]:
        print("rising shuffle", label, "real, mean, interval, upper-tail p",
              values[0], values[1:].mean(), np.quantile(values[1:], [.025, .975]),
              (1 + np.sum(values[1:] >= values[0])) / 1000)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    rows = load(p.parse_args().work)
    for year in sorted({r[0] for r in rows.values()}):
        summarize({k: r for k, r in rows.items() if r[0] == year}, year)
    summarize({k: r for k, r in rows.items() if r[0] < 2021}, "training era")
    later = {k: r for k, r in rows.items() if r[0] >= 2021}
    analyze(later)
    for backward in [False, True]:
        states = [cues(t, mirror(t, c) if backward else c) for _, t, c in later.values()]
        print("H17 reverse, active, both states in segment", backward,
              sum(map(len, states)), sum(len(set(v)) == 2 for v in states))
    direction(later, False)
    direction(later, True)
    shuffle_rising(later)


if __name__ == "__main__":
    main()
