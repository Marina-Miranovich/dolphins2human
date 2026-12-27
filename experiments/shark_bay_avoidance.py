"""Exploratory playback forecast using Bouchard et al. 2026, Dataset S1 (S14)."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import io
from pathlib import Path

import numpy as np
from openpyxl import load_workbook

SHA256 = "f07dc49dfb7c04489a179dac1522dfd1a874d2a843ee25fa1a8baf45b9aab39c"
HISTORY = ("consort_male", "SRI")
GROUP = ("Grp_size",)
TARGET = "Dist_avoid"
FEMALE = "Pb_target"
MALE = "Pb_signal_ID"
STATE = "fem_repro"


def load(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unexpected Dataset S1 checksum")
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True, keep_links=False)
    try:
        header, *rows = book["Dataset S1A"].values
    finally:
        book.close()
    data = {}
    for key in (FEMALE, MALE, "Pb_ID", "Date", STATE, TARGET, *HISTORY, *GROUP,
                "Resp_dur", "Dist_approach", "Avoid_yn"):
        values = [row[header.index(key)] for row in rows]
        if any(v is None or v == "" for v in values):
            raise ValueError(f"Missing {key}")
        data[key] = np.array(values)
    if len(rows) != 34 or len(set(data["Pb_ID"])) != 34:
        raise ValueError("Unexpected trial IDs")
    if set(data[STATE]) != {0, 1} or any(
            not isinstance(v, datetime) or v.year != 2024 for v in data["Date"]):
        raise ValueError("Unexpected state or date")
    for key in (TARGET, *HISTORY, *GROUP, "Resp_dur", "Dist_approach"):
        if not np.isfinite(data[key]).all() or np.any(data[key] < 0):
            raise ValueError(f"Invalid {key}")
    if not np.array_equal(data[TARGET] > 0, data["Avoid_yn"] == "Yes"):
        raise ValueError("Avoidance flag disagrees with distance")
    return data


def folds(d, state=True, purge_males=False, omit=None):
    """Test one female. Her dates are excluded even for other females."""
    females = d[FEMALE]
    for f in sorted(set(females)):
        if f == omit:
            continue
        test = np.flatnonzero(females == f)
        if len(set(d[STATE][test])) != 1:
            raise ValueError("Unexpected change in state within female")
        keep = (females != f) & ~np.isin(d["Date"], d["Date"][test])
        if omit is not None:
            keep &= females != omit
        if state:
            keep &= d[STATE] == d[STATE][test[0]]
        if purge_males:
            keep &= ~np.isin(d[MALE], d[MALE][test])
        train = np.flatnonzero(keep)
        if len(train) == 0:
            raise ValueError(f"Abstain, no eligible training observations for {f}")
        counts = Counter(females[train])
        weights = np.array([1 / counts[i] for i in females[train]])
        yield train, test, weights


def predict(x, y, tr, te, w):
    avg = np.average(y[tr], weights=w)
    if not x.shape[1]:
        return np.full(len(te), avg)
    z = x - np.average(x[tr], axis=0, weights=w)
    sd = np.sqrt(np.average(z[tr] ** 2, axis=0, weights=w))
    z = np.divide(z, sd, out=np.zeros_like(z), where=np.ptp(x[tr], axis=0) > 0)
    lhs = (z[tr].T * w) @ z[tr] + 2 * np.eye(x.shape[1])
    beta = np.linalg.solve(lhs, (z[tr].T * w) @ (y[tr] - avg))
    return np.maximum(0, avg + z[te] @ beta)


def losses(x, y, splits):
    return np.array([np.abs(y[te] - predict(x, y, tr, te, w)).mean()
                     for tr, te, w in splits])


def compare(d, splits, baseline=(), extra=HISTORY):
    def score(keys):
        x = np.array([d[k] for k in keys], float).reshape(len(keys), len(d[TARGET])).T
        return losses(x, d[TARGET], splits)
    return score(baseline), score(baseline + extra)


def recount(d):
    """Independent fold construction and augmented least-squares fit."""
    rows = list(zip(d[FEMALE], d["Date"], d[STATE], d[TARGET], *map(d.get, HISTORY)))
    out = []
    for f in sorted(set(d[FEMALE])):
        test = [r for r in rows if r[0] == f]
        pool = [r for r in rows if r[1] not in {t[1] for t in test} and r[2] == test[0][2]]
        ids = [r[0] for r in pool]
        w = np.array([1 / ids.count(i) for i in ids])
        y = np.array([r[3] for r in pool])
        x = np.array([r[4:] for r in pool], float)
        new = np.array([t[4:] for t in test], float)
        mean = w @ x / sum(w)
        sd = np.sqrt(w @ (x - mean) ** 2 / sum(w))
        sd[np.ptp(x, axis=0) == 0] = np.inf
        design = np.column_stack((np.ones(len(y)), (x - mean) / sd))
        fit = np.vstack((design * np.sqrt(w[:, None]), np.sqrt(2) * np.eye(3)[1:]))
        beta = np.linalg.lstsq(fit, np.r_[y * np.sqrt(w), 0, 0], rcond=None)[0]
        obs = np.array([r[3] for r in test])
        pred = np.maximum(0, beta[0] + (new - mean) / sd @ beta[1:])
        out.append([np.mean(abs(obs - (w @ y / sum(w)))), np.mean(abs(obs - pred))])
    return np.array(out).T


def shuffle(d, splits, observed, n=999):
    rng = np.random.default_rng(1402)
    x = np.column_stack([d[k] for k in HISTORY])
    count = 0
    for _ in range(n):
        z = x.copy()
        for _, te, _ in splits:
            z[te] = x[rng.permutation(te)]
        count += losses(z, d[TARGET], splits).mean() <= observed + 1e-10
    return count, (count + 1) / (n + 1)


def median_losses(y, splits):
    """Post hoc MAE check using the female-weighted lower training median."""
    errors = []
    for train, test, w in splits:
        order = np.argsort(y[train])
        cut = np.searchsorted(np.cumsum(w[order]), w.sum() / 2 - 1e-10)
        median = y[train][order[cut]]
        errors.append(np.abs(y[test] - median).mean())
    return np.array(errors)


def main(path):
    d = load(path)
    zero = d[TARGET] == 0
    ids = sorted(set(d[FEMALE]))
    print("trials, females, males, dates, dyads:", len(zero), len(ids), len(set(d[MALE])),
          len(set(d["Date"])), len(set(zip(d[FEMALE], d[MALE]))))
    print("zero avoidance, zero response duration among zeros, approach only, mixed overall:",
          sum(zero), sum(zero & (d["Resp_dur"] == 0)),
          sum(zero & (d["Dist_approach"] > 0)), sum(~zero & (d["Dist_approach"] > 0)))
    splits = list(folds(d))
    for key in (FEMALE, MALE, "Date", "Pb_ID"):
        sizes = [len(set(d[key][tr])) for tr, _, _ in splits]
        print(f"{key} per primary training fold: {min(sizes)} to {max(sizes)}")
    print("folds training after earliest test date:",
          sum(np.any(d["Date"][tr] > d["Date"][te].min()) for tr, te, _ in splits))
    print("trial counts per female:", dict(sorted(Counter(Counter(d[FEMALE]).values()).items())))
    a, b = compare(d, splits)
    np.testing.assert_allclose([a, b], recount(d), atol=1e-8, rtol=0)
    print("independent recount passed")
    gain = a - b
    deleted = []
    print("fold  state  train(n/females)  test  baseline  history  gain  gain without fold female")
    for i, (tr, te, _) in enumerate(splits):
        left, right = compare(d, list(folds(d, omit=ids[i])))
        deleted.append((left - right).mean())
        print(f"{i+1:02d} {d[STATE][te[0]]:8} {len(tr):8}/{len(set(d[FEMALE][tr]))} "
              f"{len(te):10} {a[i]:9.3f} {b[i]:8.3f} {gain[i]:7.3f} {deleted[-1]:9.3f}")
    for state in (0, 1):
        subset = [i for i, (_, te, _) in enumerate(splits) if d[STATE][te[0]] == state]
        print(f"state {state}: {len(subset)} females, {sum(d[STATE]==state)} trials, "
              f"MAE {a[subset].mean():.3f} -> {b[subset].mean():.3f}")
    print(f"primary MAE {a.mean():.4f} -> {b.mean():.4f}, gain {gain.mean():.4f}, "
          f"improved {sum(gain>0)}/{len(gain)}, excluded 0")
    boot = np.random.default_rng(1401).choice(gain, size=(10000, len(ids))).mean(axis=1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    print(f"conditional 95% interval [{lo:.4f}, {hi:.4f}], "
          f"deletion range [{min(deleted):.4f}, {max(deleted):.4f}]")
    checks = {}
    for label, scheme, baseline, extra in (
            ("group-adjusted", splits, GROUP, HISTORY),
            ("male-rate-only", splits, (), HISTORY[:1]),
            ("no-state", list(folds(d, state=False)), (), HISTORY),
            ("male-excluded", list(folds(d, purge_males=True)), (), HISTORY)):
        left, right = compare(d, scheme, baseline, extra)
        checks[label] = (left - right).mean()
        print(f"{label}: {left.mean():.4f} -> {right.mean():.4f}, gain {checks[label]:.4f}")
    for label, scheme in (("primary", splits), ("male-excluded", list(folds(d, purge_males=True)))):
        median = median_losses(d[TARGET], scheme)
        _, history = compare(d, scheme)
        print(f"post hoc {label} median {median.mean():.4f} -> {history.mean():.4f}, "
              f"gain {(median - history).mean():.4f}, improved {sum(history < median)}/{len(ids)}")
    count, p = shuffle(d, splits, b.mean())
    print(f"within-female shuffles as good or better {count}/999, tail {p:.3f}")
    if (gain.mean() >= 1 and lo > 0 and p <= 0.05 and min(deleted) > 0
            and checks["male-excluded"] > 0 and checks["group-adjusted"] > 0):
        print("candidate only")
    elif hi < 1:
        print("misses 1 m target")
    else:
        print("inconclusive")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    main(parser.parse_args().dataset)
