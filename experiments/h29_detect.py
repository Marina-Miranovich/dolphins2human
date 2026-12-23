"""Continuous S01 detection and synthetic checks. All times in 10 ms frames."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import io
import json
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h14_detector as H

NAMES = ("Dana", "Luna", "Nana", "Neo", "Nikita", "Shy", "Yosefa")
LAGS = (0, 10, 20, 30, 50, 100)


def clips(folder, split):
    paths = sorted(folder.glob(f"{split}-*.parquet"))
    assert len(paths) == (6 if split == "train" else 2)
    for path in paths:
        f = pq.ParquetFile(path)
        names = json.loads(f.schema_arrow.metadata[b"huggingface"])["info"]["features"]["label"]["names"]
        for batch in f.iter_batches(40, columns=["label", "audio"]):
            for row in batch.to_pylist():
                name = names[row["label"]]
                if name.startswith("SW_"):
                    yield name[3:], row["audio"]["bytes"]


def trace(item):
    name, raw = item
    path, score = H.trace(H.ridge_map(raw))
    return name, path, score


def templates(folder):
    with ProcessPoolExecutor(4) as pool:
        paths = list(pool.map(trace, clips(folder, "train"), chunksize=20))
    assert len(paths) == 5338
    rng = np.random.default_rng(29)
    out = []
    for name in NAMES:
        group = [(p, s) for k, p, s in paths if k == name and s > 0]
        threshold = np.median([s for p, s in group])
        lo, hi = np.percentile([len(p) for p, s in group], [25, 95])
        clear = [p for p, s in group if s >= threshold and lo <= len(p) <= hi]
        out.extend((name, clear[i]) for i in rng.permutation(len(clear))[:50])
    return out


def duplicate(a, b):
    """Only suppress shared ridges or harmonic copies. Time overlap alone is OK."""
    _, i, _, p = a
    _, j, _, q = b
    start, stop = max(i, j), min(i + len(p), j + len(q))
    if stop <= start:
        return False
    u = p[start-i:stop-i] + 40  # absolute frequency in 100 Hz bins
    v = q[start-j:stop-j] + 40
    n = min(len(p), len(q))
    shared = np.abs(u - v) <= 5
    harmonic = np.abs(2 * np.minimum(u, v) - np.maximum(u, v)) <= 6
    return shared.sum() >= .2 * n or harmonic.sum() >= .4 * n


def detect(grid, bank):
    d, contrast = H.prepare(grid)
    candidates = []
    for name, path in bank:
        scores = H.score(contrast, path)
        if not len(scores):
            continue
        # Local maxima in score, with no exclusion window around a match.
        for i in np.flatnonzero((scores >= .55) & (scores >= np.r_[-1, scores[:-1]])
                                & (scores > np.r_[scores[1:], -1])):
            if H.longest_gap(d, path, i) <= H.MAX_GAP:
                candidates.append((float(scores[i]) * len(path)**.5, int(i), name, path))
    keep = []
    for candidate in sorted(candidates, key=lambda v: -v[0]):
        if not any(duplicate(candidate, other) for other in keep):
            keep.append(candidate)
    return [(i, i + len(p), k) for _, i, k, p in keep]


def init(bank):
    global BANK
    BANK = bank


def solo(item):
    name, raw = item
    found = detect(np.pad(H.ridge_map(raw), ((0, 0), (40, 40))), BANK)
    return name, found


def mix(job):
    a, b, lag = job
    waves, onsets = [], []
    for name, raw, onset in (a, b):
        signal, rate = sf.read(io.BytesIO(raw), dtype="float32")
        assert rate == 44100 and signal.ndim == 1
        waves.append(signal / np.sqrt(np.mean(signal**2)))
        onsets.append(onset)
    delay = 441 * lag
    wave = np.zeros(max(len(waves[0]), delay + len(waves[1])))
    wave[:len(waves[0])] += waves[0]
    wave[delay:delay+len(waves[1])] += waves[1]
    out = io.BytesIO()
    sf.write(out, .03 * wave, 44100, format="WAV", subtype="FLOAT")
    _, found = solo(("", out.getvalue()))
    starts = []
    for item, expected in [(a, onsets[0]), (b, onsets[1] + lag)]:
        choices = [i for i, _, k in found if k == item[0] and abs(i - expected) <= 15]
        if not choices:
            return False, False
        starts.append(min(choices, key=lambda i: abs(i - expected)))
    return True, abs(starts[1] - starts[0]) < 40


def calibrate(folder, pool):
    validation = list(clips(folder, "validation"))
    assert len(validation) == 1143
    called = correct = multiple = 0
    usable = []
    results = list(pool.map(solo, validation, chunksize=10))
    for (name, raw), (_, found) in zip(validation, results):
        called += bool(found)
        multiple += len({r[2] for r in found}) > 1
        if found and found[0][2] == name:
            correct += 1
            usable.append((name, raw, found[0][0]))
    print("validation total, called, correct, multiple types", len(validation), called,
          correct, multiple, flush=True)
    for name in NAMES:
        hits = [r for k, r in results if k == name]
        print(name, len(hits), sum(bool(r) for r in hits), sum(r[0][2] == name for r in hits if r))
    rng = np.random.default_rng(29)
    pairs = []
    while len(pairs) < 50:
        a, b = (usable[i] for i in rng.choice(len(usable), 2, replace=False))
        if a[0] != b[0]:
            pairs.append((a, b))
    jobs = [(a, b, lag) for lag in LAGS for a, b in pairs]
    counts = np.array(list(pool.map(mix, jobs, chunksize=5))).reshape(6, 50, 2).sum(1)
    for lag, (joint, short) in zip(LAGS, counts):
        print("lag ms, joint /50, measured short", lag * 10, joint, short)
    good = (correct >= .70 * called and counts[:4, 0].sum() >= counts[4:, 0].sum()
            and counts[:4, 1].sum() >= 10)
    print("calibration guard", good, flush=True)


def continuous(grid):
    return sorted(detect(grid, BANK))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("classification", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--score", action="store_true")
    p.add_argument("--shards", type=int, nargs=2, default=(0, 17), metavar=("FIRST", "STOP"))
    args = p.parse_args()
    bank = templates(args.classification)
    print("templates", len(bank), flush=True)
    with ProcessPoolExecutor(4, initializer=init, initargs=(bank,)) as pool:
        calibrate(args.classification, pool)
        if args.score:
            for i in range(*args.shards):
                target = args.work / f"events-{i:02d}.json"
                with np.load(args.work / f"maps-{i:02d}.npz") as data:
                    years = data["years"].tolist()
                    grids = [data[str(j)] for j in range(len(years))]
                    rows = [(y, m.shape[1] - 1, events) for y, m, events in
                            zip(years, grids, pool.map(continuous, grids, chunksize=3))]
                    target.write_text(json.dumps(rows))
                    print(target.name, len(years), flush=True)


if __name__ == "__main__":
    main()
