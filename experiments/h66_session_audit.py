"""Check the combined supervised training sessions before interpreting H66 scores."""
import argparse
from datetime import datetime
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.metrics import recall_score


def day(session):
    if session == "13-11-19-1221":
        return "2019-11-13"
    return datetime.strptime(session.rsplit("_", 1)[0], "Exp_%d_%b_%Y").date().isoformat()


def masks(sessions, training):
    dates = {day(s) for s in training}
    yield "published", np.ones(len(sessions), dtype=bool)
    yield "new_session", np.array([s not in training for s in sessions])
    yield "new_day", np.array([day(s) not in dates for s in sessions])


def audit(labels_path, manifest_path, detection_dir, cls_probs, whistle_probs):
    for path, expected in (
        (manifest_path, "9ffd81b3db60419b2915e345ed6dda42c05d08f9672cbc740de53f26d5a5d1fb"),
        (labels_path, "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"),
    ):
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected S01 input {path.name}")
    labels = pd.read_csv(labels_path)
    manifest = pd.read_csv(manifest_path).set_index("name", verify_integrity=True)
    training = set(labels.loc[labels.split == "train", "name"])
    training.update(manifest.loc[manifest.split == "train", "session_id"])
    held = labels[labels.split != "train"]
    classes = sorted(labels.label_name.unique())
    truth = np.array([classes.index(s) for s in held.label_name])
    if cls_probs.shape != (len(held), 11) or not np.isfinite(cls_probs).all():
        raise ValueError("Expected H66 probabilities in held-out classification order")
    prediction = cls_probs[:, :10].argmax(1)
    for key, keep in masks(held.name, training):
        y, pred = truth[keep], prediction[keep]
        print("type", key, "n", len(y), "correct", int(sum(y == pred)),
              "classes", len(set(y)), "macro recall over present types",
              recall_score(y, pred, labels=sorted(set(y)), average="macro"))
    tables = []
    for split in ("train", "validation", "test"):
        rows = pq.read_table(detection_dir / f"detection-{split}.parquet",
                             columns=["name", "binary_label"]).to_pandas()
        aligned = manifest.loc[rows.name]
        if (set(rows.name) != set(manifest.index[manifest.split == split])
                or not rows.name.is_unique or not (aligned.split == split).all()
                or not np.array_equal(rows.binary_label, aligned.label_name == "whistle")):
            raise ValueError(f"Detection manifest mismatch for {split}")
        if split != "train":
            tables.append(aligned)
    windows = pd.concat(tables)
    if whistle_probs.shape != (len(windows),) or not np.isfinite(whistle_probs).all():
        raise ValueError("Expected H66 detection probabilities in validation then test order")
    for key, keep in masks(windows.session_id, training):
        y = (windows.label_name.values[keep] == "whistle")
        positive = whistle_probs[keep] >= .5
        print("detection", key, "n", len(y), "TP", int(sum(y & positive)),
              "FP", int(sum(~y & positive)), "FN", int(sum(y & ~positive)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("detection_dir", type=Path)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    with np.load(args.predictions, allow_pickle=False) as scores:
        audit(args.labels, args.manifest, args.detection_dir, scores["P"], scores["pw"])
