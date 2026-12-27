"""T-63. Forecast changes in body orientation on Casoli et al., S15."""
import argparse
import hashlib
import io
from itertools import product
from pathlib import Path

import numpy as np
from openpyxl import load_workbook

SHA256 = "c78be42da8eac518556420d7dab8025b3d593fad15015e7e167cf14b2f6ce4c8"
HEADER = ("change in p angle (rad)", "change in roll (rad)", "centroid freq (Hz)",
          "mod rate (Hz)", "spectral occ (perc)", "temporal occ (perc)",
          "time (sec)", "interaction id", "VeDBA (g)")
LABELS = ("rate", "motion", "motion+flag", "full")
TURN = np.pi / 6
TOL = 1e-12


def validate(rows):
    """Return one array per interaction, ordered as in the archive."""
    if len(rows) != 129:
        raise ValueError("Unexpected row count")
    blocks = []
    for key, size, measured in [(1, 25, 21), (2, 104, 79)]:
        subset = [r for r in rows if r[7] == key]
        if len(subset) != size or any(len(r) != 9 for r in subset):
            raise ValueError("Unexpected interaction layout")
        a = np.array([[np.nan if x == "NA" else x for x in r] for r in subset], float)
        if not np.all(np.diff(a[:, 6]) == 2):
            raise ValueError("Missing or unordered interval")
        if not np.isfinite(a[:, [0, 1, 6, 8]]).all() or np.any(a[:, 8] < 0):
            raise ValueError("Invalid movement or time")
        known = np.isfinite(a[:, 2:6]).all(axis=1)
        if (known.sum() != measured or np.any(a[known, 2] <= 0)
                or any(tuple(r[2:6]) != ("NA",) * 4 for r, ok in zip(subset, known) if not ok)):
            raise ValueError("Invalid sound measurements or missingness")
        blocks.append(a)
    return blocks


def read(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Expected the original S15 v3 workbook")
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True, keep_links=False)
    try:
        header, *rows = book["case study one"].values
        if header != HEADER:
            raise ValueError("Unexpected S15 columns")
        return validate(rows)
    finally:
        book.close()


def examples(block):
    """Pair adjacent intervals inside one encounter. S15 reports absolute angles."""
    if np.any(block[:, 0] < 0) or not np.all(np.diff(block[:, 6]) == 2):
        raise ValueError("Expected absolute angles at two-second intervals")
    now = block[:-1]
    x = np.column_stack((now[:, [0, 1, 8]], np.isfinite(now[:, 2]),
                         np.log(now[:, 2]), now[:, 3:6]))
    return x, (block[1:, 0] >= TURN).astype(float)


def logistic(train, y, test):
    if np.ptp(y) == 0:
        raise ValueError("One training class")
    mean = np.nanmean(train, axis=0)
    sd = np.where(np.isnan(train), mean, train).std(axis=0)
    varying = (np.nanmax(train, axis=0) > np.nanmin(train, axis=0)) & (sd > 0)

    def design(x):
        delta = np.where(np.isnan(x), mean, x) - mean
        return np.column_stack((np.ones(len(x)), delta[:, varying] / sd[varying]))

    def probability(z, b):
        return np.exp(-np.logaddexp(0, -np.einsum("ij,j->i", z, b)))

    # Newton updates for summed log loss + 2 * squared slope norm.
    z = design(train)
    b = np.zeros(z.shape[1])
    penalty = np.full_like(b, 4.)
    penalty[0] = 0
    for _ in range(50):
        p = probability(z, b)
        grad = np.einsum("ni,n->i", z, p - y) + penalty * b
        if np.max(np.abs(grad)) < 1e-9:
            return probability(design(test), b)
        h = np.einsum("ni,nj,n->ij", z, z, p * (1 - p))
        b -= np.linalg.solve(h + np.diag(penalty), grad)
    raise ArithmeticError("No convergence")


def predict(train, test):
    x, y = train
    return np.array([np.full(len(test), y.mean())] +
                    [logistic(x[:, :n], y, test[:, :n]) for n in (3, 4, 8)])


def rotate(x, shift):
    out = x.copy()
    measured = x[:, 3] == 1
    out[measured, 4:] = np.roll(x[measured, 4:], shift, axis=0)
    return out


def timing(pairs, observed):
    # Rotate in measured-slot order, keeping missing intervals fixed.
    shifts = [range(int(x[:, 3].sum())) for x, _ in pairs]
    better = total = 0
    for offsets in product(*shifts):
        (a, u), (b, v) = [(rotate(x, k), y) for (x, y), k in zip(pairs, offsets)]
        score = (np.mean((logistic(a, u, b) - v)**2)
                 + np.mean((logistic(b, v, a) - u)**2)) / 2
        if offsets == (0, 0) and abs(score - observed) > TOL:
            raise ArithmeticError("Unshifted score mismatch")
        better += int(score <= observed + TOL)
        total += 1
    return better, total


def verdict(labels, scores, fraction):
    if any(min(y.sum(), len(y) - y.sum()) < 3 for y in labels):
        return "inconclusive (sparse)"
    full = scores[:, -1]
    if np.all(full >= scores[:, 1]):
        return "failed"
    if (full.mean() <= .95 * scores[:, 1].mean()
            and np.all(full[:, None] < scores[:, :-1]) and fraction <= .05):
        return "candidate"
    return "inconclusive"


def run(blocks, details):
    pairs = [examples(block) for block in blocks]
    if any(np.ptp(y) == 0 for _, y in pairs):
        print("One training class, abstain. Inconclusive.")
        return
    scores, crossings = [], []
    print("Brier scores in order:", *LABELS)
    for i, (x, y) in enumerate(pairs):
        p = predict(pairs[1-i], x)
        loss = (p - y)**2
        scores.append(loss.mean(axis=1))
        new = x[:, 0] < TURN
        print(f"test {i+1}: {int(y.sum())}/{len(y)} turns, "
              f"{int(x[:, 3].sum())} measured inputs", scores[-1])
        if new.any():
            crossings.append(loss[:, new].mean(axis=1))
            print(f"new: {int(y[new].sum())}/{new.sum()}", crossings[-1])
        for name, prob in zip(LABELS, p):
            alarms = (prob >= .5) & (y == 0)
            misses = (prob < .5) & (y == 1)
            print(name, "false alarms", alarms.sum(), "misses", misses.sum())
            if details:
                for j in np.flatnonzero(alarms | misses):
                    print(f"  target row {j+2}, probability {prob[j]:.5f}, event {int(y[j])}")
    scores = np.array(scores)
    avg = scores.mean(axis=0)
    print("Equal encounter means:", avg)
    print(f"Full vs motion error change: {100*(avg[-1]/avg[1]-1):+.2f}%")
    if len(crossings) == 2:
        print("New crossings, equal encounter means:", np.mean(crossings, axis=0))
    better, total = timing(pairs, avg[-1])
    print(f"Rotations as good or better: {better}/{total}")
    print(verdict([y for _, y in pairs], scores, better / total))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--details", action="store_true", help="list every classification error")
    args = parser.parse_args()
    run(read(args.workbook), args.details)
