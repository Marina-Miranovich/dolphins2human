"""T-71. Held-out relative-position forecasts from S18 and S19."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import io
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from two_second_turns import logistic

SHA = {
    "Data_behaviour.csv": "f0d53d09d06df8876065ac1230dfbacdd0d8e7fe29620692747694317d330a5b",
    "Data_echolocation.csv": "90f696a914590efa3a624f443f38cf7f220a28b0aeb5fe46bda78c88d8b688cd",
    "MOESM2_ESM.csv": "8392aa84e94b08a8583ae37721dabedb64becd2a355765b2d859db187a4c9d8e",
    "MOESM3_ESM.csv": "7a19b5831a1aa2adeed926dc948bd322e084f561b7314e09697577b1f434eafc",
}


def table(directory, name):
    raw = (directory / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA[name]:
        raise ValueError(f"Wrong version of {name}")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))


def unique(rows, key):
    result = {key(r): r for r in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate observation")
    return result


def indicators(value, categories):
    if value not in categories:
        raise ValueError(f"Unexpected category {value!r}")
    return tuple(int(value == c) for c in categories)


@dataclass(frozen=True)
class Record:
    unit: str  # day in S18 or follow in S19
    event: int
    baseline: tuple
    sound: tuple
    treatment: int = 0


def task(directory):
    def key(row):
        return int(row["session"]), int(row["trial_number"])

    video = unique(table(directory, "Data_behaviour.csv"), key)
    tags = unique(table(directory, "Data_echolocation.csv"), lambda r: (*key(r), r["animal"]))
    if len(video) != 200 or set(tags) != {(*k, a) for k in video for a in ("1", "2")}:
        raise ValueError("Missing or unmatched tag records")
    records = {}
    for k, v in video.items():
        pair = [tags[*k, a] for a in ("1", "2")]
        if any(r[f] != v[f] for f in ("day", "treatment") for r in pair):
            raise ValueError("Tag and video disagree")
        percentages = tuple(float(r["proportion_clicking"]) for r in pair)
        if not all(0 <= p <= 100 for p in percentages):
            raise ValueError("Invalid percentage")
        noise = int(v["treatment"])
        x = (k[1], *indicators(noise, range(1, 6)))
        records[k] = Record(v["day"], int(v["Swim_together_binary"]), x, percentages, noise)
    return records


def wild(directory, conservative=False):
    group = unique(table(directory, "MOESM2_ESM.csv"),
                   lambda r: (r["Follow ID"], int(r["Observation"])))
    guard = unique(table(directory, "MOESM3_ESM.csv"), lambda r: (r["FID"], int(r["id"])))
    if len(guard) != 194 or not guard.keys() <= group.keys():
        raise ValueError("Incomplete follow join")
    records = {}
    field = "delta male conservative" if conservative else "delta male"
    for k, g in guard.items():
        v = group[k]
        for a, b in zip(("IDs", "pop trains", "pop.rate", "whistle.rate"),
                        ("IDs", "pop trains", "pop rate", "whistle.rate")):
            if float(v[a]) != float(g[b]):
                raise ValueError("Group and guard records disagree")
        activity = indicators(v["Group activity"], ("forage", "rest", "travel", "socialize"))
        spread = indicators(v["Group Spread"], ("tight", "very tight", "moderate",
                                                "spread", "widespread", ""))
        x = (int(g["IDs"]), *activity, *spread, float(g["whistle.rate"]))
        records[k] = Record(k[0], int(g[field]), x, (float(g["pop rate"]),))
    return records


def examples(records, concurrent=False):
    keys, units, base, sound, target = [], [], [], [], []
    for (session, i), now in sorted(records.items()):
        later = now if concurrent else records.get((session, i + 1))
        if later is None or (now.unit, now.treatment) != (later.unit, later.treatment):
            continue
        keys.append((session, i))
        units.append(now.unit)
        base.append(now.baseline if concurrent else (*now.baseline, now.event))
        sound.append(now.sound)
        target.append(later.event)
    x, z, y = (np.asarray(a, float) for a in (base, sound, target))
    if not np.isfinite(x).all() or not np.isfinite(z).all() or not np.isin(y, [0, 1]).all():
        raise ValueError("Invalid measurements")
    return keys, np.array(units), x, z, y


def runs(keys):
    """Slices do not span a session boundary or a missing predictor slot."""
    start = 0
    for i in range(1, len(keys)):
        s, t = keys[i-1]
        if keys[i] != (s, t+1):
            yield slice(start, i)
            start = i
    yield slice(start, len(keys))


def rotate(z, segments, rng):
    out = z.copy()
    for span in segments:
        out[span] = np.roll(z[span], rng.integers(span.stop - span.start), axis=0)
    return out


def predict(x, y, folds):
    out = np.empty(len(y))
    for test in folds:
        train = ~test
        if np.ptp(y[train]) == 0:
            raise ValueError("One training class, abstain")
        out[test] = (y[train].mean() if x is None else
                     logistic(x[train], y[train], x[test]))
    return out


def scores(p, y, folds):
    loss = (p-y)**2
    return np.array([loss[test].mean() for test in folds])


def evaluate(name, records, concurrent=False, pooled=False, details=False):
    keys, units, x, z, y = examples(records, concurrent)
    if pooled:
        z = z.mean(axis=1, keepdims=True)
    labels = np.unique(units)
    folds = [units == u for u in labels]
    predictions = [predict(a, y, folds) for a in (None, x, np.column_stack((x, z)))]
    errors = np.array([scores(p, y, folds) for p in predictions])
    print(f"\n{name}: {int(y.sum())}/{len(y)}, {len(folds)} held-out units")
    print("unit events/total | rate, baseline, sound Brier | misses/false alarms in same order")
    for i, (unit, mask) in enumerate(zip(labels, folds)):
        print(unit, f"{int(y[mask].sum())}/{mask.sum()}", *errors[:, i].round(6),
              *(f"{sum((p[mask]<.5) & (y[mask]==1))}/{sum((p[mask]>=.5) & (y[mask]==0))}"
                for p in predictions))
    if details:
        for model, p in zip(("rate", "base", "sound"), predictions):
            for i in np.flatnonzero((p >= .5) != y):
                print(model, "predictor", *keys[i], "prob", round(p[i], 5), "event", int(y[i]))
    rate, base, full = errors.mean(axis=1)
    gain = errors[1] - errors[2]
    wins = int(sum(gain > 0))
    omit = (gain.sum() - gain) / (len(gain) - 1)
    segments = list(runs(keys))
    rng = np.random.default_rng(71)
    rank = 1
    for _ in range(199):
        shifted = np.column_stack((x, rotate(z, segments, rng)))
        score = scores(predict(shifted, y, folds), y, folds).mean()
        rank += int(score <= full + 1e-12)
    print(f"Means {rate:.8f} {base:.8f} {full:.8f}, gain {100*(1-full/base):+.3f}%")
    print(f"Wins {wins}/{len(folds)}, omit gain {omit.min():.6f} to {omit.max():.6f}, "
          f"runs {len(segments)}, rank {rank}/200")
    if min(y.sum(), len(y)-y.sum()) < 10 or len(folds) < 5:
        print("Insufficient coverage")
    elif full >= base:
        print("Missed prediction")
    elif full <= .95*base and full < rate and 2*wins > len(folds) and rank <= 10:
        print("Exploratory lead")
    else:
        print("Inconclusive")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--details", action="store_true", help="show individual classification errors")
    args = parser.parse_args()
    trials = task(args.directory)
    evaluate("Next trial", trials, details=args.details)
    evaluate("Next trial, mean click percentage", trials, pooled=True, details=args.details)
    evaluate("Same trial", trials, concurrent=True, details=args.details)
    evaluate("Next record, broad change", wild(args.directory), details=args.details)
    evaluate("Next record, full switch", wild(args.directory, True), details=args.details)
