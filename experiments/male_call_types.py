"""T-70. Does the category of a male sound predict a female's next turn?"""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import io
from pathlib import Path
import re
import sys

import numpy as np
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parent))
from two_second_turns import TURN, read

PDF_SHA = "8e09e6fe40c7c6232c9749d384e40c41ab08c95740bc2ef2604e2b55bd7cf5fb"
ROWS = {728: "B", 696: "QU", 664: "IND", 633: "W", 601: "CS"}


def figure(path, frequency):
    """Read the vector coordinates in the pinned S16 PDF, not raster pixels."""
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PDF_SHA:
        raise ValueError("Expected the published St Andrews copy of S16")
    stream = PdfReader(io.BytesIO(raw)).pages[10].get_contents().get_data().decode("latin1")

    # Second panel has its own origin, with ticks at -395.074 and 0 for
    # 0 and 200 seconds. Verify encounter identity against S15 without motion.
    panel = stream.split("499.1763 470.0429077 cm\n", 1)[1].split("\nS\n", 1)[0]
    vertices = re.findall(r"^(-?[.0-9]+) ([.0-9]+) [ml]$", panel, re.M)
    trace = [(round(100 * (1 + float(x)/395.074)), float(y))
             for x, y in vertices if float(y) > 0]
    indices, heights = zip(*trace)
    corr = np.corrcoef(frequency[list(indices)], heights)[0, 1]
    if len(set(indices)) != 77 or not corr > .9999:
        raise ValueError("Encounter frequency trace mismatch")
    print(f"Frequency trace: {len(indices)} vertices, r={corr:.8f}")

    # For each ellipse add the first cubic's top point to the local
    # translation. Fill and outline repeat each centre. Use the top axis.
    points = re.findall(r"1 0 0 1 ([.0-9]+) ([.0-9]+) cm\n0 0 m\n"
                        r"0 [^\n]+? ([.0-9]+) [.0-9]+ c", stream)
    marks = set()
    for x, y, dx in points:
        row = round(float(y))
        if row in ROWS:
            t = (float(x) + float(dx) - 103.509) * 2000 / (498.177 - 103.509)
            if abs(t - round(t)) >= .4:
                raise ValueError("Mark off the tenth-second grid")
            marks.add((round(t), ROWS[row]))
    counts = Counter(label for _, label in marks)
    if [counts[r] for r in ROWS.values()] != [340, 448, 351, 57, 115]:
        raise ValueError("Unexpected figure marks")
    print("Marks by type:", sorted(counts.items()))
    return marks


def labels(marks, n, offsets):
    grids = []
    for offset in offsets:
        grid = [set() for _ in range(n)]
        for tick, name in marks:
            i = (tick + offset) // 20
            if not 0 <= i < n:
                raise ValueError("Mark outside encounter")
            grid[i].add(name)
        grids.append(grid)
    return [frozenset(col[0]) if all(s == col[0] for s in col) else None
            for col in zip(*grids)]


def arm(names, burst_only=False):
    if not names or "IND" in names:
        return None
    if names == {"QU"}:
        return "quack"
    if "QU" not in names and (not burst_only or names == {"B"}):
        return "other"
    return None


def match(groups, current, future, verbose=False):
    """Compare all cross-arm pairs with the same current turn status."""
    if not len(groups) == len(current) == len(future):
        raise ValueError("Mismatched windows")
    wins = losses = total = 0
    used = [0, 0]
    for state in (False, True):
        q, o = [future[(current == state) & (groups == name)] for name in ("quack", "other")]
        a, b = int(q.sum()), int(o.sum())
        if verbose:
            print(f"  current={int(state)}: quack {a}/{len(q)}, other {b}/{len(o)}")
        if len(q) and len(o):
            used[0] += len(q)
            used[1] += len(o)
            wins += (len(q) - a) * b
            losses += a * (len(o) - b)
            total += len(q) * len(o)
    score = Fraction(wins - losses, total) if total else None
    if verbose:
        print(f"  matched intervals {used}, pairs {total}, wins {wins}, losses {losses}, "
              f"ties {total-wins-losses}, score", None if score is None else float(score))
    return score, min(used)


def evaluate(grid, block, lag=1, burst_only=False, primary=False):
    turns = block[:, 0] >= TURN
    current, future = turns[:-lag], turns[lag:]
    groups = np.array([arm(c, burst_only) for c in grid[:-lag]], dtype=object)
    if primary:
        counts = Counter()
        for c, event in zip(grid[:-lag], future):
            name = "unstable" if c is None else "+".join(sorted(c)) or "unmarked"
            counts[name, int(event)] += 1
        for name in sorted({k for k, _ in counts}):
            print(name, "turn / total", counts[name, 1], "/", counts[name, 1]+counts[name, 0])
        change = block[lag:, 8] - block[:-lag, 8]
        for name in ("quack", "other"):
            mask = groups == name
            print(name, "turn / total", future[mask].sum(), "/", mask.sum(),
                  "mean activity change (g)", change[mask].mean() if mask.any() else None)
    score, coverage = match(groups, current, future, verbose=True)
    if primary and score is not None:
        rotations = [match(np.roll(groups, i), current, future)[0] for i in range(len(groups))]
        valid = [r for r in rotations if r is not None]
        rank = Fraction(sum(r >= score for r in valid), len(valid))
        print("As good or better:", sum(r >= score for r in valid), "/", len(valid))
        return score, coverage, rank
    return score, coverage, None


def run(pdf, workbook, details=False):
    block = read(workbook)[1]
    marks = figure(pdf, block[:, 2])
    stable = labels(marks, len(block), range(-1, 11))
    print("Stable bins, next interval")
    score, coverage, rank = evaluate(stable, block, primary=True)
    if details:
        turns = block[:, 0] >= TURN
        # A loss is a next turn after a quack alone vs no turn after another type.
        for i, q in enumerate(stable[:-1]):
            if arm(q) == "quack" and turns[i+1]:
                for j, o in enumerate(stable[:-1]):
                    if arm(o) == "other" and turns[i] == turns[j] and not turns[j+1]:
                        print(f"Loss at predictor intervals {i+1} (quack) and {j+1} (other)")
    print("Burst only comparator")
    evaluate(stable, block, burst_only=True)
    print("One intervening interval")
    checks = [evaluate(stable, block, lag=2)[0]]
    for offset in (0, 10):
        grid = labels(marks, len(block), [offset])
        measured = np.isfinite(block[:, 2])
        print("Offset", offset, "marked vs measured disagreements:",
              sum(bool(g) != m for g, m in zip(grid, measured)))
        checks.append(evaluate(grid, block)[0])
    verdict = "inconclusive"
    if coverage >= 5:
        if score <= 0:
            verdict = "missed prediction"
        elif (score >= Fraction(1, 10) and rank <= Fraction(1, 20)
              and all(c is not None and c > 0 for c in checks)):
            verdict = "exploratory lead"
    print(verdict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("article", type=Path)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--details", action="store_true", help="list all primary losses")
    args = parser.parse_args()
    run(args.article, args.workbook, args.details)
