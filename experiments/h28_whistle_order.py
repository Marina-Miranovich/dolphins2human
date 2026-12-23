"""H28 (T02). Conditional next signature label, see h28-whistle-order-plan.md."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
import hashlib
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import log_softmax

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h6_whistle_replies as h6

SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
PAST = {"Dana", "Shy"}
CONFUSABLE = {"Nana", "Yosefa"}


def audit(sw, types):
    """Assign H6's original per-example gains to exclusive groups. No refit on subsets."""
    train = h6.opportunities(h6.sessions(sw, "train"), 2.0)
    lift, _, _ = h6.fit_lift(train)
    test = h6.sessions(sw, "test")
    rows = []
    for session, opp in zip(test, h6.opportunities(test, 2.0)):
        idx = h6.opp_index(session, 2.0)[opp["a"] != opp["b"]]
        for i, bits in zip(idx, h6.gains(opp, lift, True), strict=True):
            pair = {types[k] for k in session["k"][i:i + 2]}
            group = "past" if pair & PAST else "confused" if pair == CONFUSABLE else "rest"
            overlap = session["on"][i + 1] < session["off"][i]
            rows.append((group, overlap, bits, session["name"]))
    df = pd.DataFrame(rows, columns=["group", "overlap", "bits", "session"])
    assert len(df) == 117 and round(df.bits.mean(), 3) == 0.280
    print("H6 test: group, n, sessions, overlaps, total bits, bits/edge")
    for name, part in [("all", df), *df.groupby("group"),
                       ("rest_nonoverlap", df[(df.group == "rest") & ~df.overlap])]:
        print(name, len(part), part.session.nunique(), part.overlap.sum(),
              f"{part.bits.sum():+.5f}", f"{part.bits.mean():+.5f}")


def features(choices, labels, offsets, now):
    """One row per candidate. No next onset or target enters the predictors."""
    history = []
    for b in choices:
        age = now - offsets[(labels == b) & (offsets <= now)]
        counts = np.log1p([len(age), (age <= 60).sum(), (age <= 10).sum()])
        recent = np.exp(-age.min() / 2) if len(age) else 0.
        history.append([*counts, recent])
    return np.asarray(history)


def design(sw, types, pool=False, reverse=False):
    """Keep all seven labels until *after* forming adjacent pairs."""
    data = sw.copy()
    if pool:
        data["type"] = data["type"].replace(dict.fromkeys(CONFUSABLE, "Nana+Yosefa"))
        types = sorted(set(types) - CONFUSABLE | {"Nana+Yosefa"})
    if reverse:
        data["onset"], data["offset"] = -data.offset, -data.onset
    data = data.sort_values(["name", "onset", "offset", "row"])
    roster = sorted(set(types) - PAST)
    pairs = list(combinations(roster, 2))
    exclusions = Counter()
    rows = []
    for name, session in data.groupby("name"):
        labels, ids = session.type.to_numpy(), session.row.to_numpy()
        start, end = session.onset.to_numpy(), session.offset.to_numpy()
        split, day = session.split.iloc[0], session.day.iloc[0]
        exclusions[split, "last"] += 1
        for i, (a, b) in enumerate(zip(labels, labels[1:])):
            gap = start[i + 1] - end[i]
            if gap > 2:
                reason = "late"
            elif a == b:
                reason = "same"
            elif gap < 0:
                reason = "overlap"
            elif {a, b} & PAST:
                reason = "past"
            else:
                reason = "eligible"
            exclusions[split, reason] += 1
            if reason != "eligible":
                continue
            choices = [c for c in roster if c != a]
            intercept = np.equal.outer(choices, roster)
            history = features(choices, labels, end, end[i])
            sym = np.array([[tuple(sorted((a, c))) == p for p in pairs] for c in choices])
            sign = np.array([1 if a < c else -1 for c in choices])
            x = np.column_stack([intercept, history, sym, sym * sign[:, None]])
            edge = (ids[i + 1], ids[i]) if reverse else (ids[i], ids[i + 1])
            rows.append(dict(split=split, day=day, session=name, edge=edge, a=a, b=b,
                             x=x, choices=choices, y=choices.index(b)))
    if not reverse:
        print("Pooled" if pool else "Original", "sequential exclusions per split")
        print(pd.Series(exclusions).unstack().to_string())
    return pd.DataFrame(rows), [len(roster) + 4 + j * len(pairs) for j in range(3)]


def fit(x, y):
    rows = np.arange(len(y))

    def objective(w):
        logp = log_softmax(x @ w, axis=1)
        residual = np.exp(logp)
        residual[rows, y] -= 1
        return (-logp[rows, y].sum() + 2 * (w @ w),
                np.einsum("ij,ijk->k", residual, x) + 4 * w)

    result = minimize(objective, np.zeros(x.shape[-1]), jac=True, method="L-BFGS-B",
                      options={"ftol": 1e-13, "gtol": 1e-8})
    if not result.success or np.max(np.abs(result.jac)) > 1e-4:
        raise RuntimeError(result.message)
    return result.x


def forecast(forward, widths, reverse=None):
    train = forward[forward.split == "train"]
    parts = []
    for day, test in forward[forward.split != "train"].groupby("day"):
        subset = train[train.day != day]
        x, y = np.stack(subset.x), subset.y.to_numpy()
        fits = [fit(x[:, :, :k], y) for k in widths]
        for mirrored, sample in [(False, test), (True, reverse)]:
            if sample is None:
                continue
            if mirrored:
                sample = sample[sample.edge.isin(test.edge)]
            if sample.empty:
                continue
            scored = sample.copy()
            scored["reverse"] = mirrored
            scored["fit_n"] = len(y)
            for key, w in zip("HSD", fits):
                logp = log_softmax(np.stack(sample.x)[:, :, :len(w)] @ w, axis=1)
                scored[key] = logp[np.arange(len(sample)), sample.y.to_numpy()] / np.log(2)
                scored[key + "_pick"] = [cs[j] for cs, j in zip(sample.choices, logp.argmax(1))]
            scored["order"] = scored.D - scored.S
            scored["pair"] = scored.S - scored.H
            parts.append(scored)
    return pd.concat(parts, ignore_index=True)


def summarize(label, df, field="order"):
    totals = df.groupby("day")[field].agg(["size", "sum"])
    n, bits = totals.to_numpy().T
    idx = np.random.default_rng(28).integers(len(n), size=(10000, len(n)))
    lo, hi = np.quantile(bits[idx].sum(1) / n[idx].sum(1), [.025, .975])
    gain = bits.sum() / n.sum()
    print(f"{label:23} {len(df):3} edges {df.session.nunique():2} sessions {len(n):2} days"
          f" {gain:+.6f} [{lo:+.6f}, {hi:+.6f}]")
    return gain, lo, hi


def report(df, details):
    print("H S D correct and mean log2 probability")
    for key in "HSD":
        print(key, (df[key + "_pick"] == df.b).sum(), "/", len(df), round(df[key].mean(), 6))
    print("train edges after date exclusion", df.fit_n.min(), "to", df.fit_n.max())
    summarize("S over H", df, "pair")
    score = summarize("D over S", df)
    for column in ["split", df.day.str[:4]]:
        for group, sample in df.groupby(column):
            summarize(group, sample)
    for key in ["day", "session"]:
        groups = df.groupby(key).order.agg(["size", "sum"])
        leave = (df.order.sum() - groups["sum"]) / (len(df) - groups["size"])
        print(key, "positive", (groups["sum"] > 0).sum(), "/", len(groups),
              f"deletion range [{leave.min():+.6f}, {leave.max():+.6f}]")
        if key == "day":
            worst = leave.min()
        else:
            for name in groups.index[groups["size"] == groups["size"].max()]:
                print("largest", name, groups.loc[name, "size"], "without", round(leave[name], 6))
            print("outlying sessions by total bits")
            print(groups.sort_values("sum").iloc[[0, -1]].to_string())
    if details:
        print(df.groupby("session")[["order", "pair"]].agg(["size", "mean"]).to_string())
        print(df[["session", "edge", "a", "b", "H_pick", "S_pick", "D_pick",
                  "H", "S", "D"]].to_string(index=False))
    return (*score, worst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--details", action="store_true", help="include every prediction and miss")
    args = parser.parse_args()
    if hashlib.sha256((args.folder / "labels.csv").read_bytes()).hexdigest() != SHA:
        raise ValueError("Expected S01 unbalanced labels.csv at revision 1026daf811")
    raw, sw, names = h6.load(args.folder)
    types = [name.removeprefix("SW_") for name in names]
    sw["type"] = sw.label_name.str.removeprefix("SW_")
    # Follow H5 for the single session with a different naming convention.
    dates = sw.name.str.slice(4, 15).mask(sw.name == "13-11-19-1221", "13_Nov_2019")
    sw["day"] = pd.to_datetime(dates, format="%d_%b_%Y").dt.strftime("%Y-%m-%d")
    assert sw.groupby("name").split.nunique().max() == 1
    assert (sw.offset > sw.onset).all()
    print(len(raw) - len(sw), "non-signatures excluded")
    print(sw.groupby("split").agg(whistles=("row", "size"), sessions=("name", "nunique"),
                                 days=("day", "nunique")).to_string())
    audit(sw, types)
    frame, widths = design(sw, types)
    print(frame.groupby("split").agg(edges=("y", "size"), sessions=("session", "nunique"),
                                    days=("day", "nunique")).to_string())
    backward, _ = design(sw, types, reverse=True)
    result = forecast(frame, widths, backward)
    forward = result[~result.reverse]
    gain, lo, hi, worst = report(forward, args.details)
    both = forward.merge(result[result.reverse][["edge", "order"]], on="edge",
                         suffixes=("", "_back"), validate="one_to_one")
    both["difference"] = both.order - both.order_back
    summarize("matched forward", both)
    summarize("matched reverse", both, "order_back")
    _, diff_lo, _ = summarize("forward minus reverse", both, "difference")
    pooled = forecast(*design(sw, types, pool=True))
    merged, *_ = report(pooled, args.details)
    supported = gain >= .05 and min(lo, worst, merged, diff_lo) > 0
    print("H28:", "supported" if supported else "failed" if hi < .05 else "inconclusive")


if __name__ == "__main__":
    main()
