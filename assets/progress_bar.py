"""Draw the progress bar and README progress blocks from assets/progress.json.

Standard library only. Edit assets/progress.json, then run

    python3 -I assets/progress_bar.py           # rewrite assets/progress.svg and README blocks
    python3 -I assets/progress_bar.py --check   # fail if they are out of date

Never edit the SVG or the generated README blocks by hand.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "assets" / "progress.json"
SVG = ROOT / "assets" / "progress.svg"
README = ROOT / "README.md"
COVER = ("<!-- progress-cover:start -->", "<!-- progress-cover:end -->")
TABLE = ("<!-- progress-table:start -->", "<!-- progress-table:end -->")


def load() -> dict:
    d = json.loads(DATA.read_text(encoding="utf-8"))
    for s in d["stages"]:
        if not 0 <= int(s["level"]) <= len(d["checks"]):
            raise SystemExit(f"stage {s['name']}: level must be 0 to {len(d['checks'])}")
    return d


def totals(d: dict) -> tuple[int, int]:
    return sum(int(s["level"]) for s in d["stages"]), len(d["stages"]) * len(d["checks"])


def svg(d: dict) -> str:
    done, total = totals(d)
    n_checks = len(d["checks"])
    w, cell, gap, left, top = 880, 26, 4, 150, 92
    h = top + len(d["stages"]) * (cell + gap) + 40
    pct = round(100 * done / total)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="monospace">',
           f'<rect width="{w}" height="{h}" fill="#0b2a3c"/>',
           f'<text x="20" y="34" fill="#e8f4f8" font-size="22" font-weight="bold">{escape(d["title"])} · {escape(d["subtitle"])}</text>',
           f'<text x="20" y="60" fill="#9cc9d9" font-size="14">{done} of {total} checks passed, {pct}% · {escape(d["goal"])}</text>']
    bar_w = w - 40
    out.append(f'<rect x="20" y="70" width="{bar_w}" height="8" fill="#16465f"/>')
    out.append(f'<rect x="20" y="70" width="{bar_w * done / total:.1f}" height="8" fill="#4fd1c5"/>')
    for i, s in enumerate(d["stages"]):
        y = top + i * (cell + gap)
        out.append(f'<text x="20" y="{y + 18}" fill="#e8f4f8" font-size="14">{i + 1} · {escape(s["name"])}</text>')
        for c in range(n_checks):
            fill = "#4fd1c5" if c < int(s["level"]) else "#16465f"
            out.append(f'<rect x="{left + c * (cell + gap)}" y="{y}" width="{cell}" height="{cell}" fill="{fill}"/>')
        note_x = left + n_checks * (cell + gap) + 12
        colour = "#ffd166" if s["name"] == d.get("frontier") else "#9cc9d9"
        out.append(f'<text x="{note_x}" y="{y + 18}" fill="{colour}" font-size="12">{escape(s["note"])}</text>')
    out.append(f'<text x="20" y="{h - 14}" fill="#ffd166" font-size="12">{escape(d.get("frontier_note", ""))}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def blocks(d: dict) -> tuple[str, str]:
    done, total = totals(d)
    pct = round(100 * done / total)
    parts = ", ".join(f"{s['name'].lower()} {s['level']} of {len(d['checks'])}" for s in d["stages"])
    cover = (f'{COVER[0]}\n<p align="center">\n  <img src="assets/progress.svg" width="880" alt="Progress bar. Dolphin to human '
             f'translation stands at {pct} percent: {done} of {total} evidence checks passed. Stages: {escape(parts)}.">\n</p>\n{COVER[1]}')
    rows = [f"{TABLE[0]}", "<details>",
            f"<summary><strong>How far along is the translation?</strong> {done} of {total} checks passed, {pct}%.</summary>", "",
            "| Stage | What it takes | Checks | Where it stands |", "| --- | --- | :---: | --- |"]
    for i, s in enumerate(d["stages"]):
        rows.append(f"| {i + 1} · {s['name'].title()} | {s['goal']} | {s['level']} / {len(d['checks'])} | {s['status']} |")
    names = ", ".join(f"**{c['name']}** ({c['meaning']})" for c in d["checks"])
    rows += ["", f"Each stage needs four checks in order: {names}. The bar is drawn from [assets/progress.json](assets/progress.json). "
             "[AGENTS.md](AGENTS.md#the-progress-bar) says when it moves.", "", "</details>", TABLE[1]]
    return cover, "\n".join(rows)


def normalized_svg(text: str) -> str:
    """Ignore metadata that some file stores add to SVGs, such as a provenance manifest."""
    text = re.sub(r"<metadata>.*?</metadata>", "", text, flags=re.S)
    return re.sub(r' xmlns:[a-z0-9]+="[^"]*"', "", text)


def replace(text: str, markers: tuple[str, str], new: str) -> str:
    a, b = text.index(markers[0]), text.index(markers[1]) + len(markers[1])
    return text[:a] + new + text[b:]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    a = p.parse_args(argv)
    d = load()
    cover, table = blocks(d)
    readme = README.read_text(encoding="utf-8")
    new_readme = replace(replace(readme, COVER, cover), TABLE, table)
    new_svg = svg(d)
    stale = []
    if not SVG.exists() or normalized_svg(SVG.read_text(encoding="utf-8")) != normalized_svg(new_svg):
        stale.append(SVG.name)
    if README.read_text(encoding="utf-8") != new_readme:
        stale.append(README.name)
    if a.check:
        if stale:
            print(f"out of date: {', '.join(stale)}. Run python3 -I assets/progress_bar.py", file=sys.stderr)
            return 1
        print("progress bar is up to date")
        return 0
    SVG.write_text(new_svg, encoding="utf-8")
    README.write_text(new_readme, encoding="utf-8")
    print("wrote assets/progress.svg and README.md progress blocks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
