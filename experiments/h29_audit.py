"""Render shuffled H29 ridge maps privately, then score frozen blind ratings."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h29_timing import load, pairs


def draw_sample(rows):
    rng = np.random.default_rng(29)
    groups = {"short": [], "peak": []}
    for key, (year, length, calls) in rows.items():
        if year < 2021:
            continue
        for a, b, gap in pairs(calls):
            if b[0] - a[0] < 40:
                groups["short"].append((key, a, b, "short"))
            if 50 <= gap < 100:
                groups["peak"].append((key, a, b, "peak"))
    sample = []
    for candidates in groups.values():
        rng.shuffle(candidates)
        sample.extend(candidates[:50])
    rng.shuffle(sample)
    return sample


def render(sample, work):
    for i, ((shard, row), a, b, group) in enumerate(sample):
        if i % 12 == 0:
            page = Image.new("RGB", (1560, 1000), "#0c131f")
        x, y = i % 3 * 520, (i % 12 // 3) * 250
        with np.load(work / f"maps-{shard:02d}.npz") as data:
            grid = data[str(row)]
        # Hide predicted class, exact offsets and selection group.
        center = (a[0] + max(a[1], b[1])) // 2
        left = max(0, center - 170)
        panel = grid[::-1, left:left + 340].astype(float)
        panel = np.clip(panel * 2.55, 0, 255).astype("uint8")
        img = Image.fromarray(panel).resize((int(panel.shape[1] * 1.5), 219))
        page.paste(img, (x, y + 25))
        ImageDraw.Draw(page).text((x + 8, y + 1), f"{i+1:03}", fill="white",
                                  font=ImageFont.load_default(size=18))
        if (i + 1) % 12 == 0 or i + 1 == len(sample):
            page.save(work / f"blind-{i//12:02}.png")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("--ratings", type=Path)
    args = p.parse_args()
    sample = draw_sample(load(args.work))
    if args.ratings is None:
        render(sample, args.work)
        print(len(sample), "blinded panels")
        return
    with args.ratings.open() as f:
        ratings = list(csv.DictReader(f))
    assert [int(r["panel"]) for r in ratings] == list(range(1, len(sample) + 1))
    for group in ["short", "peak"]:
        subset = [r["rating"] for r, (_, _, _, g) in zip(ratings, sample) if g == group]
        print(group, "questionable / reviewed", sum(s != "two" for s in subset), len(subset))


if __name__ == "__main__":
    main()
