"""Summarize DCLDE 2011 whistle contours per file and per group.

Standard library only. For every `.ann` file under a directory written by
fetch_dclde.py it reports the number of contours and medians of duration,
lowest and highest frequency, and the number of inflection points.

    python3 -I experiments/contour_summary.py "$HOME/dolphin-inputs/S02"

Inflection points are counted on the contour resampled every 10 ms: a change
in the sign of the frequency slope counts once the frequency has moved at
least 200 Hz in the new direction. Those two numbers are this script's own
choice, not a published definition. Change them with --step and --deadband
and report the values you used.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dclde_ann import read_ann  # noqa: E402


def resample(times: list[float], freqs: list[float], step: float) -> list[float]:
    pairs = sorted(zip(times, freqs))
    if len(pairs) < 2:
        return [f for _, f in pairs]
    out = []
    t = pairs[0][0]
    j = 0
    while t <= pairs[-1][0]:
        while j + 1 < len(pairs) - 1 and pairs[j + 1][0] < t:
            j += 1
        (t0, f0), (t1, f1) = pairs[j], pairs[j + 1]
        out.append(f0 if t1 == t0 else f0 + (f1 - f0) * (t - t0) / (t1 - t0))
        t += step
    return out


def inflections(series: list[float], deadband: float) -> int:
    """Count turns between rising and falling, with hysteresis of `deadband` Hz."""
    if not series:
        return 0
    count = 0
    direction = 0
    lo = hi = extreme = series[0]
    for f in series[1:]:
        if direction == 0:
            lo, hi = min(lo, f), max(hi, f)
            if f - lo >= deadband:
                direction, extreme = 1, f
            elif hi - f >= deadband:
                direction, extreme = -1, f
        elif direction == 1:
            if f > extreme:
                extreme = f
            elif extreme - f >= deadband:
                count, direction, extreme = count + 1, -1, f
        else:
            if f < extreme:
                extreme = f
            elif f - extreme >= deadband:
                count, direction, extreme = count + 1, 1, f
    return count


GROUP_NAMES = {
    "tursiops_truncatus-palmyra": "bottlenose-palmyra",
    "tursiops_truncatus-socal": "bottlenose-socal",
    "delphinus_capensis": "common-long-beaked",
    "delphinus_delphis": "common-short-beaked",
    "stenellalongirostrislongirostris": "spinner",
    "peponocephala_electra": "melon-headed",
    "sfrontalis": "spotted",
}


def group_of(rel: Path) -> str:
    """Name a file's group as split/species, splitting bottlenose by site."""
    parts = rel.parts
    if parts[0] == "annotations2025":
        parts = parts[1:]
    folder = GROUP_NAMES.get(parts[1], parts[1])
    if folder == "bottlenose":
        folder += "-palmyra" if parts[-1].lower().startswith("palmyra") else "-socal"
    return f"{parts[0]}/{folder}"


def describe(path: Path, step: float, deadband: float) -> list[tuple[float, float, float, int]]:
    _, contours = read_ann(path)
    rows = []
    for c in contours:
        if len(c.times) < 2:
            continue
        rows.append((
            max(c.times) - min(c.times),
            min(c.freqs),
            max(c.freqs),
            inflections(resample(c.times, c.freqs, step), deadband),
        ))
    return rows


def median(xs: list[float]) -> float:
    return statistics.median(xs) if xs else float("nan")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path)
    p.add_argument("--step", type=float, default=0.010, help="resampling step in seconds")
    p.add_argument("--deadband", type=float, default=200.0, help="Hz moved before a turn counts")
    p.add_argument("--per-file", action="store_true")
    a = p.parse_args(argv)
    files = sorted(a.root.rglob("*.ann"))
    if not files:
        print(f"no .ann files under {a.root}", file=sys.stderr)
        return 1
    groups: dict[str, list] = defaultdict(list)
    print("group | file | contours")
    for f in files:
        rows = describe(f, a.step, a.deadband)
        g = group_of(f.relative_to(a.root))
        groups[g].extend(rows)
        if a.per_file:
            print(f"{g} | {f.name} | {len(rows)}")
    print()
    print("| Group | Contours | Median duration (s) | Median low (kHz) | Median high (kHz) | Median inflections |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for g in sorted(groups):
        rows = groups[g]
        print(
            f"| {g} | {len(rows)} | {median([r[0] for r in rows]):.2f} | {median([r[1] for r in rows]) / 1000:.1f} "
            f"| {median([r[2] for r in rows]) / 1000:.1f} | {median([r[3] for r in rows]):.0f} |"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
