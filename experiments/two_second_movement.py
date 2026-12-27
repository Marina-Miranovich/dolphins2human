"""T-62. Retrospective two-second activity forecasts on Casoli et al., S15."""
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
LABELS = ("median", "persistence", "motion", "motion+flag", "full")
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


def examples(block, lag):
    # Current activity and two posture changes, flag, then four sound features.
    if lag < 1 or lag >= len(block):
        raise ValueError("Expected a positive lag shorter than the encounter")
    now = block[:-lag]
    x = np.column_stack((now[:, [8, 0, 1]], np.isfinite(now[:, 2]),
                         np.log(now[:, 2]), now[:, 3:6]))
    return x, block[lag:, 8]


def ridge(train, y, test):
    if not np.isfinite(train).any(axis=0).all():
        raise ValueError("No training measurement for a feature")
    center = np.nanmean(train, axis=0)
    filled = np.where(np.isnan(train), center, train)
    sd = filled.std(axis=0)
    varying = (np.ptp(filled, axis=0) > 0) & (sd > 0)

    def standardize(x):
        delta = np.where(np.isnan(x), center, x) - center
        return np.divide(delta, sd, out=np.zeros_like(delta), where=varying)

    z = standardize(train)
    # Avoid spurious matmul warnings on the local Accelerate build.
    gram = np.einsum("ni,nj->ij", z, z)
    rhs = np.einsum("ni,n->i", z, y - y.mean())
    beta = np.linalg.solve(gram + 4 * np.eye(z.shape[1]), rhs)
    pred = y.mean() + np.einsum("ni,i->n", standardize(test), beta)
    if not np.isfinite(pred).all():
        raise ValueError("Nonfinite fitted prediction")
    return np.maximum(0, pred), beta


def predict(train, test):
    x, y = train
    q, _ = test
    pred = [np.full(len(q), np.median(y)), q[:, 0]]
    for k in (3, 4, 8):
        pred.append(ridge(x[:, :k], y, q[:, :k])[0])
    return np.column_stack(pred)


def recount(train, test, lag):
    """Rebuild pairs by timestamp and solve ridge as augmented least squares."""
    def pairs(rows):
        activity = {r[6]: r[8] for r in rows}
        features, targets = [], []
        for angle, roll, freq, mod, spectral, temporal, t, _, acc in rows:
            if t + 2 * lag not in activity:
                continue
            features.append([acc, angle, roll, float(np.isfinite(freq)),
                             np.log(freq), mod, spectral, temporal])
            targets.append(activity[t + 2 * lag])
        return np.array(features), np.array(targets)

    x, y = pairs(train)
    q, target = pairs(test)
    columns = [np.full(len(q), np.median(y)), q[:, 0].copy()]
    for j in range(x.shape[1]):
        observed = x[np.isfinite(x[:, j]), j]
        average = sum(observed) / len(observed)
        scale = (sum((v - average)**2 for v in observed) / len(x))**.5
        for a in (x, q):
            if min(observed) == max(observed):
                a[:, j] = 0
            else:
                a[:, j] = np.nan_to_num((a[:, j] - average) / scale, nan=0.)
    for k in (3, 4, 8):
        design = np.column_stack([np.ones(len(y)), x[:, :k]])
        augmented = np.vstack([design, 2 * np.eye(k + 1)[1:]])
        b = np.linalg.lstsq(augmented, np.r_[y, np.zeros(k)], rcond=None)[0]
        columns.append(np.clip(b[0] + np.sum(q[:, :k] * b[1:], axis=1), 0, None))
    return np.column_stack(columns), target


def rotate(x, offset):
    out = x.copy()
    mask = x[:, 3] == 1
    out[mask, 4:] = np.roll(x[mask, 4:], offset, axis=0)
    return out


def alignment(data, observed, verify=False):
    grids = [[rotate(x, k) for k in range(int(x[:, 3].sum()))] for x, _ in data]
    y1, y2 = [y for _, y in data]
    errors = []
    for a, b in product(*grids):
        forward = np.abs(y2 - ridge(a, y1, b)[0]).mean()
        reverse = np.abs(y1 - ridge(b, y2, a)[0]).mean()
        errors.append((forward + reverse) / 2)
    np.testing.assert_allclose(errors[0], observed, atol=TOL, rtol=0)
    if verify:
        # Alternative fit with an explicit intercept and added penalty rows.
        def error(x, y, q, target):
            center = np.nanmean(x, axis=0)
            scaled = np.nan_to_num(x - center)
            scale = np.sqrt(np.mean(scaled**2, axis=0))
            scale[scale == 0] = np.inf
            design = np.column_stack((np.ones(len(y)), scaled / scale))
            aug = np.vstack((design, 2 * np.eye(9)[1:]))
            coef = np.linalg.lstsq(aug, np.r_[y, np.zeros(8)], rcond=None)[0]
            pred = coef[0] + (np.nan_to_num(q - center) / scale * coef[1:]).sum(axis=1)
            return np.abs(np.maximum(0, pred) - target).mean()

        alt = [(error(a, y1, b, y2) + error(b, y2, a, y1)) / 2
               for a, b in product(*grids)]
        np.testing.assert_allclose(alt, errors, atol=TOL, rtol=0)
        print("All rotation errors agree with augmented least squares")
    return np.count_nonzero(np.array(errors) <= observed + TOL), len(errors)


def evaluate(blocks, lag, details, verify=False):
    print(f"\nForecast lag {lag} bins, MAE in g:", *LABELS)
    data = [examples(block, lag) for block in blocks]
    means = []
    for i, j in [(0, 1), (1, 0)]:
        q, truth = data[j]
        pred = predict(data[i], data[j])
        check, target = recount(blocks[i], blocks[j], lag)
        np.testing.assert_array_equal(target, truth)
        np.testing.assert_allclose(check, pred, atol=TOL, rtol=0)
        errors = abs(truth[:, None] - pred)
        means.append(errors.mean(axis=0))
        print(f"train {i+1} test {j+1} n={len(truth)}", *[f"{v:.7f}" for v in means[-1]])
        gain = errors[:, 2] - errors[:, 4]
        print("full vs motion wins/ties/losses:",
              sum(gain > TOL), sum(abs(gain) <= TOL), sum(gain < -TOL))
        for flag in (1, 0):
            subset = errors[q[:, 3] == flag]
            print(f"  measured={flag} n={len(subset)}", *[f"{v:.7f}" for v in subset.mean(0)])
        worst = errors[:, 4].argmax()
        print(f"worst full miss: target bin {worst+lag+1}, {errors[worst,4]:.7f} g")
        if details:
            for k, row in enumerate(errors, lag + 1):
                print(f"target bin {k}", *[f"{v:.7f}" for v in row])
    scores = np.array(means)
    avg = scores.mean(axis=0)
    print("equal-weight MAE", *[f"{v:.7f}" for v in avg])
    reduction = 1 - avg[4] / avg[2]
    print(f"reduction vs motion {reduction:.3%}, independent recount passed")
    if lag == 1:
        count, n = alignment(data, avg[4], verify)
        print(f"rotations at least as good including original: {count}/{n} = {count/n:.5f}")
        if reduction >= .05 and (scores[:, 4:] < scores[:, :4]).all() and count/n <= .05:
            verdict = "exploratory lead only"
        elif (scores[:, 4] >= scores[:, 2]).all():
            verdict = "failed on both interactions"
        else:
            verdict = "inconclusive"
        print("primary verdict:", verdict)
    return scores


def contemporaneous(blocks):
    print("\nSame interval, measured rows only, no forecast")
    known = [a[np.isfinite(a[:, 2])] for a in blocks]
    for train, test in (known, known[::-1]):
        y = train[:, 8]
        pred, beta = ridge(np.log(train[:, 2:3]), y, np.log(test[:, 2:3]))
        print(f"train n={len(train)}, test n={len(test)}, train slope {beta[0]:+.7f} g/SD, "
              f"MAE mean {abs(test[:,8]-y.mean()).mean():.7f} vs "
              f"centroid {abs(test[:,8]-pred).mean():.7f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--details", action="store_true", help="Print all errors by target bin")
    parser.add_argument("--verify", action="store_true", help="Refit every rotation a second way")
    args = parser.parse_args()
    encounters = read(args.workbook)
    for horizon in (1, 2):
        evaluate(encounters, horizon, args.details, args.verify)
    contemporaneous(encounters)
