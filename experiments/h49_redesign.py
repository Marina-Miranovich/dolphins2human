"""H49 design audit. Synthetic matched windows only. No animal data."""
import argparse
import math
from typing import NamedTuple

import numpy as np
from scipy.stats import t


class Scenario(NamedTuple):
    name: str
    overlap: float = 0.
    delayed: float = 0.
    placebo: float = 0.
    one_way: bool = False
    ideal: bool = False


SCENARIOS = (
    Scenario("null"),
    Scenario("overlap05", .05),
    Scenario("delayed05", 0., .05),
    Scenario("overlap08", .08),
    Scenario("delayed08", 0., .08),
    Scenario("both08", .08, .08),
    Scenario("one_way10", .10, one_way=True),
    Scenario("persistent", .08, placebo=.08),
    # A short unobserved common cause changes only the overlap risk.
    # Use the same random draws to demonstrate exact nonidentifiability.
    Scenario("acute", .08),
    Scenario("ideal05", .05, ideal=True),
)


def generate(rng, days, worlds, scenario):
    """One anchor per direction per disjoint pair per day.

    Conditional on prior development-set detector validation. Each binary
    draw summarizes an entire window. Matched controls are displaced times
    with equal modeled baseline, not simulated acoustic waveforms.
    """
    shape = (worlds, days, 10, 2)
    day, pair = (worlds, days, 1, 1), (worlds, 1, 10, 1)

    def sign(size):
        return np.where(rng.random(size) < .5, -1., 1.)

    # Probability-scale random effects keep the mean increments exact.
    base = .08 + .012 * sign(day) + .015 * sign(pair) + .012 * sign(shape)
    slope = 1 + .15 * sign(day) + .20 * sign(pair)
    if scenario.one_way:
        slope = slope * np.array([1., 0.])
    duration = 1 + .20 * sign(shape)  # overlap baseline risk by duration

    localized = rng.random(shape) < (1. if scenario.ideal else .90)
    matched = localized & (rng.random(shape) < (1. if scenario.ideal else .85))
    # All windows share the anchor's eligibility. Never drop an event for
    # failing to observe a response.
    def draw(p, delta, recall):
        sensitivity = 1. if scenario.ideal else recall
        out = rng.random(shape) < ((p + delta * slope) * sensitivity)
        ctrl = rng.random(shape) < (p * sensitivity)
        return out, ctrl

    def diff(out, ctrl):
        return ((matched & out).astype(np.int8) - (matched & ctrl)).sum(-1)

    checks = [diff(*draw(base, scenario.placebo, .95)) for _ in range(2)]
    cells = []
    for p, delta, recall in [(base * duration, scenario.overlap, .90),
                             (base, scenario.delayed, .95)]:
        exposed, control = draw(p, delta, recall)
        rival = rng.random(shape) < (0. if scenario.ideal else .10)
        cells.append((diff(exposed, control), diff(exposed & ~rival, control)))
    return localized.sum((1, 2, 3)), matched.sum(-1), checks, cells


def critical(days, pairs):
    # Bonferroni family of two two-sided intervals.
    return t.ppf(1 - .05 / (2 * 2), np.maximum(1, np.minimum(days, pairs) - 1))


def decide(count, checks, cells, min_points=5):
    """Return per-world, per-window contrasts, positive tests and support."""
    total = count.sum((1, 2))
    denom = np.maximum(total, 1)
    active_days = (count.sum(2) > 0).sum(1)
    active_pairs = (count.sum(1) > 0).sum(1)
    enough = (active_days >= 30) & (active_pairs >= 10)
    ok = enough.copy()
    cutoff = critical(active_days, active_pairs)
    for check in checks:
        ok &= 50 * np.abs(check.sum((1, 2))) < denom
    estimates, tests, support = [], [], []
    for diff, discounted in cells:
        net = diff.sum((1, 2))
        rd = net / denom
        resid = diff - count * rd[:, None, None]
        variance = np.zeros_like(rd)
        stable = np.ones_like(ok)
        # Add both cluster score terms without subtracting the intersection.
        # This intentionally double counts independent cell noise.
        for axis, groups in [(2, active_days), (1, active_pairs)]:
            correction = groups / np.maximum(groups - 1, 1)
            variance += correction * (resid.sum(axis) ** 2).sum(1) / denom**2
            stable &= net > diff.sum(axis).max(1)
        significant = (variance > 0) & (rd > cutoff * np.sqrt(variance))
        passed = (significant & ok & stable & (net * 100 >= min_points * total)
                  & (discounted.sum((1, 2)) > 0))
        estimates.append(rd)
        tests.append(significant & enough)
        support.append(passed)
    return tuple(np.column_stack(x) for x in (estimates, tests, support))


def recount(count, checks, cells, min_points=5):
    """Scalar check on a single world, explicitly dropping each cluster."""
    rows = [(i, j) for i, j in np.ndindex(count.shape) if count[i, j]]
    n = sum(int(count[k]) for k in rows)
    groups = [set(k[axis] for k in rows) for axis in (0, 1)]
    if len(groups[0]) < 30 or len(groups[1]) < 10:
        return [False, False]
    if any(50 * abs(sum(int(x[k]) for k in rows)) >= n for x in checks):
        return [False, False]
    result = []
    for diff, discounted in cells:
        total = sum(int(diff[k]) for k in rows)
        variance, stable = 0., True
        for axis, labels in enumerate(groups):
            for label in labels:
                block = [k for k in rows if k[axis] == label]
                stable &= sum(int(diff[k]) for k in rows if k[axis] != label) > 0
                u = sum(int(diff[k]) for k in block)
                m = sum(int(count[k]) for k in block)
                variance += len(labels)/(len(labels)-1) * (u - m * total/n)**2
        bound = critical(*map(len, groups)) * math.sqrt(variance)
        result.append(0 < bound < total and total * 100 >= min_points * n and stable
                      and sum(int(discounted[k]) for k in rows) > 0)
    return result


def wilson(k, n):
    z = 1.959964
    center = (k + z*z/2) / (n + z*z)
    half = z * math.sqrt(k*(1-k/n) + z*z/4) / (n + z*z)
    return max(0., center - half), min(1., center + half)


def simulate(days, reps, scenario, min_points=5):
    # Common random numbers across scenarios, fixed batch size.
    rng = np.random.default_rng([4902, days])
    totals = np.zeros(9)
    for start in range(0, reps, 50):
        size = min(50, reps-start)
        local, count, checks, cells = generate(rng, days, size, scenario)
        rd, tests, supported = decide(count, checks, cells, min_points)
        if min_points == 3:
            # Re-score the very same worlds, including both endpoints.
            original = decide(count, checks, cells, 5)[2]
            if np.any(original & ~supported):
                raise ValueError("Lower estimate threshold removed a pass")
        if start == 0:
            for i in range(min(5, size)):
                manual = recount(count[i], [a[i] for a in checks],
                                 [(a[i], b[i]) for a, b in cells], min_points)
                if manual != supported[i].tolist():
                    raise ValueError("Independent recount disagreed")
        totals += [local.sum(), count.sum(), *rd.sum(0), tests.any(1).sum(),
                   (rd >= min_points / 100).any(1).sum(),
                   *supported.sum(0), supported.any(1).sum()]
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=int, default=2000)
    parser.add_argument("--min-points", type=int, choices=(3, 5), default=5,
                        help="Minimum estimate in percentage points (5 original, 3 sensitivity)")
    args = parser.parse_args()
    if args.reps < 1:
        parser.error("reps must be positive")
    n = args.reps
    print("Synthetic only. Matched sets conditional on detector validation.")
    print(f"Minimum estimate: {args.min_points} percentage points.")
    print(f"Counts per {n} worlds. Mean localized and matched counts. Risk differences in pp.")
    print("days scenario     loc    match   RD-O  RD-D sig-any bar-any pass-O pass-D pass-any   95% MC interval")
    for days in (35, 140, 280):
        for s in SCENARIOS:
            row = simulate(days, n, s, args.min_points)
            loc, matches, o, d = row[:4] / n
            sig, bar, po, pd, either = map(int, row[4:])
            lo, hi = wilson(either, n)
            print(f"{days:4d} {s.name:11s} {loc:6.1f} {matches:6.1f} "
                  f"{o*100:5.2f} {d*100:5.2f} {sig:7d} {bar:7d} {po:6d} {pd:6d} {either:8d} "
                  f"{either/n:6.2%} [{lo:.2%}, {hi:.2%}]", flush=True)


if __name__ == "__main__":
    main()
