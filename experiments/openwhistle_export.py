"""Export an OpenWhistle benchmark split from Hugging Face to wav files and a CSV.

Needs the `datasets` package (pip install "datasets>=3" in a virtual
environment). OpenWhistle is CC BY 4.0 (SOURCES.md, S01). The revisions below
are the ones the OpenWhistle authors pinned for their published benchmark.

    python3 -I experiments/openwhistle_export.py --out "$HOME/dolphin-inputs/S01/classification-unbalanced"
    python3 -I experiments/openwhistle_export.py --config balanced --out "$HOME/dolphin-inputs/S01/classification-balanced"

The output has one folder per split with the original audio bytes, and
labels.csv with split, row index, label id, label name, file name, SHA-256 and
every other scalar column that the dataset provides (for example a session or
date field, if present). The audio is written exactly as stored on the Hub,
without decoding or resampling.

Status: written against the OpenWhistle code (sumbre-lab/OpenWhistle,
experiments/benchmark/src/hf_datasets.py) but not yet run end to end, because
the session that wrote it could not reach huggingface.co. The first person to
run it should check the counts against the OpenWhistle paper and record them
in experiments/README.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

REPOS = {
    "classification": "dolphinteam/OpenWhistle-Classification-Finetuning",
    "detection": "dolphinteam/OpenWhistle-Detection-Finetuning",
}
REVISIONS = {
    "dolphinteam/OpenWhistle-Classification-Finetuning": "1026daf811f1f134d98a977e0cdd1e1129692497",
    "dolphinteam/OpenWhistle-Detection-Finetuning": "c2e89807b51142e106b76d486f4cf620ec63c1fb",
}
SPLITS = ("train", "validation", "test")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--task", choices=sorted(REPOS), default="classification")
    p.add_argument("--config", default=None, help="classification: unbalanced (10 types) or balanced (6); detection: default")
    p.add_argument("--out", type=Path, required=True, help="directory outside the repository")
    p.add_argument("--limit", type=int, default=0, help="rows per split, 0 for all")
    a = p.parse_args(argv)

    try:
        from datasets import Audio, ClassLabel, load_dataset
    except ImportError:
        print("Install the Hugging Face datasets package first: pip install 'datasets>=3'", file=sys.stderr)
        return 2

    repo = REPOS[a.task]
    config = a.config or ("unbalanced" if a.task == "classification" else "default")
    ds = load_dataset(repo, config, revision=REVISIONS[repo])
    missing = [s for s in SPLITS if s not in ds]
    if missing:
        print(f"{repo} lacks splits {missing}; found {list(ds)}", file=sys.stderr)
        return 1
    ds = ds.cast_column("audio", Audio(decode=False))
    features = ds["train"].features
    label_names = features["label"].names if isinstance(features.get("label"), ClassLabel) else None
    scalar_cols = [c for c in ds["train"].column_names if c != "audio"]

    a.out.mkdir(parents=True, exist_ok=True)
    rows_written = 0
    with (a.out / "labels.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["split", "index", "label_name", "file", "sha256", *scalar_cols])
        for split in SPLITS:
            folder = a.out / split
            folder.mkdir(exist_ok=True)
            for i, row in enumerate(ds[split]):
                if a.limit and i >= a.limit:
                    break
                audio = row["audio"]
                data = audio.get("bytes")
                if data is None:
                    data = Path(audio["path"]).read_bytes()
                suffix = Path(audio.get("path") or "x.wav").suffix or ".wav"
                name = f"{split}/{i:06d}{suffix}"
                (a.out / name).write_bytes(data)
                label = row.get("label")
                label_name = label_names[label] if label_names is not None and isinstance(label, int) else ""
                w.writerow([split, i, label_name, name, hashlib.sha256(data).hexdigest(), *[row[c] for c in scalar_cols]])
                rows_written += 1
    print(f"{repo}@{REVISIONS[repo][:10]} config={config}: {rows_written} clips written to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
