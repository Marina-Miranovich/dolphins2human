"""H30. Forecast the next logged ordinary session from Oltremare whistle labels."""
from __future__ import annotations

import argparse
import hashlib
import itertools
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import openpyxl

INPUTS = {
    "122870.xlsx": "a04d4f7a4f21d45d488ff7d43e186486049188ad4248b2e0f41e439b42297bfc",
    "122902.zip": "f0bea2470f6974ac716487c1bfed0af38ba03ae94aad56d39e074fdeb876b215",
}
MINUTE = 60_000_000  # integer microseconds for exact bin edges
SINGLE = {"W"}
BOTH = {"W", "MW"}


@dataclass
class Block:
    time: datetime
    labels: list[tuple[int, int, str]]
    activity: str = "other"

    def count(self, tags):
        return sum(tag in tags for _, _, tag in self.labels)


def read(folder):
    for name, digest in INPUTS.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected S12 file: {name}")
    blocks = []
    with ZipFile(folder / "122902.zip") as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith(".txt"):
                continue
            t = datetime.strptime(Path(name).stem, "%Y%m%d_%H%M%S_192")
            events = []
            for line in archive.read(name).decode("utf-8-sig").splitlines():
                a, b, tag = line.split("\t")
                start, end = (round(float(x) * 1e6) for x in (a, b))
                assert 0 <= start < end and start < 5 * MINUTE
                events.append((start, end, tag))
            blocks.append(Block(t, sorted(events)))
    book = openpyxl.load_workbook(folder / "122870.xlsx", read_only=True, data_only=True)
    rows = list(book["Whistle_Filtered"].values)[1:]
    book.close()
    mapped = []
    for t, *_, n, activity, _kind in rows:
        i = min(range(len(blocks)), key=lambda j: abs(blocks[j].time - t))
        assert abs((blocks[i].time - t).total_seconds()) <= 150
        assert blocks[i].activity == "other"
        blocks[i].activity = activity
        mapped.append((i, n))
    assert len(blocks) == 287 and len(mapped) == 176
    return blocks, mapped


def coverage(blocks, mapped):
    print("files, assigned, empty", len(blocks), len(mapped), sum(not b.labels for b in blocks))
    print("all tags", Counter(k for b in blocks for _, _, k in b.labels))
    mismatches = [(i, n, blocks[i].count(SINGLE)) for i, n in mapped if blocks[i].count(SINGLE) != n]
    print("discordant file index, workbook, W", mismatches)
    last = mapped[-7:]
    for delta in [0, 1]:
        print("last ORD agreement, file shift", delta,
              sum(blocks[i+delta].count(SINGLE) == n for i, n in last), "/", len(last))


def daytime(b):
    return 7 <= b.time.hour < 19


def breaks(blocks):
    """An ORD following at least four unassigned daytime files."""
    for i, block in enumerate(blocks):
        if block.activity != "ORD":
            continue
        j = i
        while j and blocks[j-1].activity == "other" and daytime(blocks[j-1]):
            if not 295 <= (blocks[j].time - blocks[j-1].time).total_seconds() <= 450:
                break
            j -= 1
        if i-j >= 4:
            yield j, i


def ranks(scores):
    """AUC if each position in turn is the sole positive. Ties get half credit."""
    x = np.asarray(scores)
    diff = x[:, None] - x[None, :]
    return ((diff > 0).sum(1) + .5 * ((diff == 0).sum(1) - 1)) / (len(x) - 1)


def forecast(blocks, start, stop, tags, drop_empty=False):
    history = blocks[start:stop]
    scores = []
    for j in range(3, len(history)):
        window = history[j-3:j+1]
        if drop_empty and any(not b.labels for b in window):
            continue
        a, b, c, d = [item.count(tags) for item in window]
        scores.append((j, c + d - a - b, c + d))
    if len(scores) < 2 or scores[-1][0] != len(history) - 1:
        raise ValueError("No scorable restart")
    return np.array(scores)


def evaluate(blocks, spans, title, tags=SINGLE, drop_empty=False, details=False):
    # Each rotation moves exactly one candidate into the final position.
    nulls = []
    levels = []
    for start, stop in spans:
        scores = forecast(blocks, start, stop, tags, drop_empty)
        _, rise, recent = scores.T
        nulls.append(ranks(rise))
        levels.append(ranks(recent)[-1])
        if details:
            t = blocks[stop].time
            during = sum(b.count(tags) for b in blocks[stop:stop+2])
            print(t, "n, earlier 10 min, last 10 min, next 10 min, AUC, level AUC",
                  len(rise), recent[-1]-rise[-1], recent[-1], during,
                  round(nulls[-1][-1], 4), round(levels[-1], 4))
            print("best alerts (time of next file)",
                  [str(blocks[start+j+1].time) for j, r, _ in scores if r == rise.max()])
            print("earlier alerts scoring >= actual (next file, rise)",
                  [(str(blocks[start+j+1].time), int(r)) for j, r, _ in scores[:-1] if r >= rise[-1]])
    observed = np.array([r[-1] for r in nulls])
    rotations = np.array(list(itertools.product(*nulls))).mean(1)
    p = (rotations >= observed.mean() - 1e-12).mean()
    level = np.mean(levels)
    mean_auc = observed.mean()
    print(title, "rise, level, rotations, p", round(mean_auc, 5), round(level, 5),
          len(rotations), round(p, 5), "by restart", observed.round(4))
    if details:
        print("leave one out", [round(float(np.delete(observed, i).mean()), 5) for i in range(len(spans))])
    return mean_auc, level, p, observed


def gap_counts(events, rng=None):
    """All distinct earlier-to-later pairs. Compare displaced onsets to fixed ends."""
    if len(events) < 2:
        return np.zeros(4, int), np.zeros(999, int)
    start, end = np.array(events).T
    i, j = np.triu_indices(len(start), 1)
    bins = np.searchsorted([0, 500_000, 1_000_000, 2_000_000], start[j]-end[i], side="right")
    counts = np.bincount(bins, minlength=5)[:4]
    null = np.zeros(999, int)
    if rng is not None:
        # For the positive peak bin a shifted start must already be later.
        # Find endpoints in (new_start - 1s, new_start - 0.5s].
        shift = rng.choice([-1, 1], 999) * rng.integers(5_000_000, 30_000_001, 999)
        moved = (start + shift[:, None]) % (5 * MINUTE)
        ordered = np.sort(end)
        upper = np.searchsorted(ordered, moved - 500_000, side="right")
        lower = np.searchsorted(ordered, moved - 1_000_000, side="right")
        same = (moved-end >= 500_000) & (moved-end < 1_000_000)
        null = (upper - lower - same).sum(1)
    return counts, null


def timing(blocks, tags):
    rng = np.random.default_rng(30)
    print("timing", sorted(tags), "files, labels, [overlap, 0–0.5, 0.5–1, 1–2], shift mean, 95% range")
    bad_start = datetime(2021, 11, 21, 5)
    bad_end = bad_start + timedelta(hours=2)
    for context in ["ORD", "PLAY", "FFR", "NIGHT", "other"]:
        counts = np.zeros(4, int)
        null = np.zeros(999, int)
        files = labels = 0
        for b in blocks:
            if b.activity != context or (context == "other" and not daytime(b)):
                continue
            if b.time < bad_end and b.time + timedelta(minutes=5) > bad_start:
                continue
            events = [(s, e) for s, e, tag in b.labels if tag in tags]
            real, ref = gap_counts(events, rng)
            counts += real
            null += ref
            files += 1
            labels += len(events)
        print(context, files, labels, counts, round(null.mean(), 2), np.quantile(null, [.025, .975]))


def describe(blocks):
    """Group-level activity and timing in a contiguous set of files."""
    counts = np.zeros(4, int)
    for b in blocks:
        counts += gap_counts([(s, e) for s, e, tag in b.labels if tag == "W"])[0]
    n = sum(b.count(SINGLE) for b in blocks)
    near = counts[1] + counts[2]
    return (n, round(n / len(blocks), 2), int(counts[2]), int(near))


def compare_context(blocks, spans):
    print("Exploratory: W, W/file, pairs at 0.5–1 s, pairs at 0–1 s")
    for start, stop in spans:
        end = stop
        while end < len(blocks) and blocks[end].activity == "ORD":
            end += 1
        size = end - stop
        assert size <= stop - start
        for delta in ([0, 1] if (start, stop) == spans[-1] else [0]):
            first = stop + delta
            print(blocks[first].time, size, "before", describe(blocks[first-size:first]),
                  "during", describe(blocks[first:first+size]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    blocks, mapped = read(p.parse_args().folder)
    coverage(blocks, mapped)
    spans = list(breaks(blocks))
    print("breaks [start, stop)", spans)
    mean_auc, level, p_value, by_start = evaluate(blocks, spans, "primary", details=True)
    candidate = mean_auc >= .75 and mean_auc > level and np.all(by_start > .5) and p_value <= .05
    # Any candidate still needs an independent alignment check.
    print("numerical rule", "failed" if mean_auc <= .5 else
          "candidate pending alignment" if candidate and len(spans) >= 3 else "inconclusive")
    evaluate(blocks, spans, "W+MW", BOTH)
    evaluate(blocks, spans, "exclude empty", drop_empty=True)
    evaluate(blocks, spans[:-1], "omit irregular restart")
    for delta in [-1, 1]:
        evaluate(blocks, [(s, t+delta) for s, t in spans], f"all starts {delta:+d}")
    evaluate(blocks, spans[:-1] + [(spans[-1][0], spans[-1][1]+1)], "last start +1")
    trimmed = [Block(b.time, [e for e in b.labels if e[1] <= 5 * MINUTE], b.activity) for b in blocks]
    evaluate(trimmed, spans, "exclude overrun")
    compare_context(blocks, spans)
    for tags in [SINGLE, BOTH]:
        timing(blocks, tags)


if __name__ == "__main__":
    main()
