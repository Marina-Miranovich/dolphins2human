"""Export an OpenWhistle benchmark split from Hugging Face to wav files and a CSV.

Needs the `datasets` package (pip install "datasets>=3" in a virtual
environment). OpenWhistle is CC BY 4.0 (SOURCES.md, S01). The revisions below
are the ones the OpenWhistle authors pinned for their published benchmark.

    python3 -I experiments/openwhistle_export.py --out "$HOME/dolphin-inputs/S01/classification-unbalanced"
    python3 -I experiments/openwhistle_export.py --config balanced --out "$HOME/dolphin-inputs/S01/classification-balanced"

The output has one folder per split with the original audio bytes, and
labels.csv with split, row index, label id, label name, file name, SHA-256 and
every other scalar column that the dataset provides (in the classification
set: the session name, onset and offset in the session recording, duration,
whistle subtype and, for unbalanced, snr_db). Per-frame columns such as the
f0 track go to f0.csv (one row per frame, keyed by split and index); image
columns such as the rendered f0 spectrogram are skipped. The audio is written
exactly as stored on the Hub, without decoding or resampling.

Status: run end to end on 2026-12-21 (classification, unbalanced and
balanced). Counts are in experiments/README.md.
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
    # Keep scalar columns in labels.csv; put per-frame sequences in f0.csv; drop images.
    scalar_cols, seq_cols = [], []
    for c, feat in features.items():
        if c == "audio" or type(feat).__name__ == "Image":
            continue
        if type(feat).__name__ in ("Sequence", "List", "LargeList"):
            seq_cols.append(c)
        else:
            scalar_cols.append(c)
    skipped = [c for c in features if c != "audio" and c not in scalar_cols and c not in seq_cols]
    if skipped:
        ds = ds.remove_columns(skipped)
        print(f"skipping image columns: {skipped}")

    a.out.mkdir(parents=True, exist_ok=True)
    rows_written = 0
    seq_file = (a.out / "f0.csv").open("w", newline="") if seq_cols else None
    sw = csv.writer(seq_file) if seq_file else None
    if sw:
        sw.writerow(["split", "index", "frame", *seq_cols])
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
                if sw:
                    seqs = [row[c] or [] for c in seq_cols]
                    for k in range(max((len(q) for q in seqs), default=0)):
                        sw.writerow([split, i, k, *[q[k] if k < len(q) else "" for q in seqs]])
                rows_written += 1
    if seq_file:
        seq_file.close()
    print(f"{repo}@{REVISIONS[repo][:10]} config={config}: {rows_written} clips written to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
