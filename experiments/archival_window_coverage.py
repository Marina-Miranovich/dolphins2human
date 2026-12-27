"""T02 exploratory coverage audit of Terada et al. 2026 (S13), Q1 tables."""
import csv
import hashlib
import io
import random
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

FILES = {
    "Q1-1.csv": "132c0e0c107bc33c98f00b7886c4de18a239f5bae1665ff4673c61355fa78dff",
    "Q1-2_playbackdata.csv": "af299e3262e8da687a3580278a65eddad5e6b3b640cead949926a9a86aeb911f",
    "Q1-2_whistledata.csv": "ef38edf242a559f93d22f11ab201ae4081e25c64fe6abf65ec70bcc6ac72b702",
}


def read(folder, name):
    raw = (folder / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != FILES[name]:
        raise ValueError(f"Unexpected input: {name}")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))


def ms(value):
    return int(Decimal(value) * 1000)


def flags(t, block):
    # Test each delayed window even when a new stimulus has begun.
    recent = max((s, e) for s, e in block if s <= t)
    return (t < recent[1], any(500 < t - e <= 2000 for s, e in block),
            500 < t - recent[1] <= 2000, t - recent[0] < 400)


def main(folder):
    summary, stimuli, whistles = [read(folder, name) for name in FILES]
    if (len(summary), len(stimuli), len(whistles)) != (54, 270, 48):
        raise ValueError("Unexpected Q1 table sizes")
    for trial, name in enumerate(("t5", "t1", "t2"), 1):
        rows = [r for r in summary if r["session"] == name]
        for period in ("pb", "post"):
            count = sum(int(r["whistle_in_" + period]) for r in rows)
            minutes = sum(float(r["during_" + period]) for r in rows) / 60
            print(f"trial {trial} {period}: {count} in {minutes:.2f} min, {count/minutes:.3f}/min")

    sounds = [(ms(r["str"]), ms(r["end"])) for r in stimuli]
    for i, ((s, e), (a, b)) in enumerate(zip(sounds, sounds[1:]), 1):
        gap = a - e
        if not (s < e < a < b and (gap > 5000) == (i % 5 == 0)
                and (gap > 300000) == (i % 90 == 0)):
            raise ValueError(f"Check block or session boundary at {i}")
    blocks = [sounds[i:i+5] for i in range(0, 270, 5)]
    times = [ms(r["str"]) for r in whistles]
    groups = [[] for block in blocks]
    observations = []
    for i, t in enumerate(times):
        k, = [j for j, block in enumerate(blocks)
              if block[0][0] <= t <= block[-1][1] + 5000]
        groups[k].append(t)
        result = flags(t, blocks[k])
        # Recount without block membership, using the published lag as well.
        lag = ms(whistles[i]["end_diff"])
        direct = (any(s <= t < e for s, e in sounds),
                  any(e + 500 < t <= e + 2000 for s, e in sounds),
                  500 < lag <= 2000, any(s <= t < s + 400 for s, e in sounds))
        if result != direct or lag != t - max(e for s, e in sounds if s <= t):
            raise ValueError(f"Recount mismatch at whistle {i+1}")
        observations.append((k // 18 + 1, result))
    if sum(f[0] for _, f in observations) != 24:
        raise ValueError("Published overlap count did not reproduce")
    print("n, during, any delayed, latest delayed, within 400 ms")
    for cohort in [(1,), (2,), (3,), (2, 3), (1, 3), (1, 2), (1, 2, 3)]:
        subset = [f for session, f in observations if session in cohort]
        print(cohort, len(subset), *map(sum, zip(*subset)))
    print("during x any delayed:", Counter(f[:2] for _, f in observations))
    print("missed by all delayed windows (1-based rows):",
          [i for i, (_, f) in enumerate(observations, 1) if not f[1]])

    # All five delayed intervals are disjoint and inside the block + 5 s.
    expected = [0.0, 0.0]
    rotations = [[0, 0] for _ in range(10000)]
    rng = random.Random(20261226)
    for block, group in zip(blocks, groups):
        if not group:
            continue
        start = block[0][0]
        length = block[-1][1] + 5000 - start
        if any(b - a < 1500 for (_, a), (_, b) in zip(block, block[1:])):
            raise ValueError("Delayed windows intersect")
        expected[0] += len(group) * sum(e-s for s, e in block) / length
        expected[1] += len(group) * 5 * 1500 / length
        for totals in rotations:
            shift = rng.random() * length
            for t in group:
                f = flags(start + (t - start + shift) % length, block)
                totals[0] += f[0]
                totals[1] += f[1]
    print("occupied blocks:", sum(bool(g) for g in groups))
    for label, mean, draws in zip(("during", "any delayed"), expected, zip(*rotations)):
        ordered = sorted(draws)
        print(f"{label}: uniform expectation {mean:.2f}, "
              f"rotation central 95% range {ordered[249]} to {ordered[9749]}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
