"""A simple, transparent whistle-type baseline for exported OpenWhistle clips.

Needs numpy, soundfile and scikit-learn. Input is a folder written by
openwhistle_export.py (labels.csv plus audio files).

    python3 -I experiments/openwhistle_baseline.py "$HOME/dolphin-inputs/S01/classification-unbalanced"

Features: the mean log power spectrum between 2 and 24 kHz in 64 bands, plus
the 10th, 50th and 90th percentiles of the loudest frequency in each frame
(a crude pitch contour). A logistic regression is fitted on train, its C is
chosen from {0.1, 1, 10} by validation macro-F1, then it is refitted on
train + validation and scored once on test. The uncertainty is the standard
deviation of macro-F1 over 1,000 bootstrap resamples of test clips (seed 42),
which follows the OpenWhistle protocol and measures test sampling only.

The OpenWhistle paper reports 32.1 macro-F1 for its mean-spectrogram probe and
10.0 for chance on the unbalanced task. This script's features differ, so its
number is a baseline of its own, not a reproduction of theirs.
"""

from __future__ import annotations

import argparse
import csv
import sys
import warnings
from collections import Counter
from pathlib import Path

LOW_HZ, HIGH_HZ, BANDS = 2000.0, 24000.0, 64
NFFT, HOP = 1024, 512


def features(path: Path):
    import numpy as np
    import soundfile as sf

    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if len(x) < NFFT:
        x = np.pad(x, (0, NFFT - len(x)))
    frames = np.lib.stride_tricks.sliding_window_view(x, NFFT)[::HOP] * np.hanning(NFFT)
    power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(NFFT, 1.0 / sr)
    keep = (freqs >= LOW_HZ) & (freqs <= min(HIGH_HZ, sr / 2))
    power, freqs = power[:, keep], freqs[keep]
    logp = np.log10(power + 1e-12)
    edges = np.linspace(LOW_HZ, min(HIGH_HZ, sr / 2), BANDS + 1)
    idx = np.clip(np.digitize(freqs, edges) - 1, 0, BANDS - 1)
    spectrum = np.array([logp[:, idx == b].mean() if np.any(idx == b) else -12.0 for b in range(BANDS)])
    peak = freqs[np.argmax(power, axis=1)] / 1000.0
    return np.concatenate([spectrum, np.percentile(peak, [10, 50, 90])])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path)
    p.add_argument("--bootstrap", type=int, default=1000)
    a = p.parse_args(argv)
    # scikit-learn 1.10 renamed C to alpha = 1/C; keep C so older versions work too.
    warnings.filterwarnings("ignore", message=".*'C' was deprecated.*", category=FutureWarning)
    try:
        import numpy as np
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import f1_score
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        print("Install numpy, soundfile and scikit-learn first.", file=sys.stderr)
        return 2

    with (a.root / "labels.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    data = {}
    for split in ("train", "validation", "test"):
        part = [r for r in rows if r["split"] == split]
        if not part:
            print(f"no rows for split {split}", file=sys.stderr)
            return 1
        X = np.stack([features(a.root / r["file"]) for r in part])
        y = np.array([r["label_name"] or r.get("label", "") for r in part])
        data[split] = (X, y)
        print(f"{split}: {len(y)} clips, {len(set(y))} types")

    Xtr, ytr = data["train"]
    Xva, yva = data["validation"]
    Xte, yte = data["test"]
    classes = sorted(set(ytr) | set(yva) | set(yte))
    best = None
    for C in (0.1, 1.0, 10.0):
        scaler = StandardScaler().fit(Xtr)
        clf = LogisticRegression(C=C, max_iter=20000).fit(scaler.transform(Xtr), ytr)
        score = f1_score(yva, clf.predict(scaler.transform(Xva)), labels=classes, average="macro", zero_division=0)
        print(f"C={C}: validation macro-F1 {100 * score:.1f}")
        if best is None or score > best[0]:
            best = (score, C)
    C = best[1]
    Xfit = np.vstack([Xtr, Xva])
    yfit = np.concatenate([ytr, yva])
    scaler = StandardScaler().fit(Xfit)
    clf = LogisticRegression(C=C, max_iter=20000).fit(scaler.transform(Xfit), yfit)
    pred = clf.predict(scaler.transform(Xte))
    test = f1_score(yte, pred, labels=classes, average="macro", zero_division=0)
    rng = np.random.default_rng(42)
    boots = []
    for _ in range(a.bootstrap):
        i = rng.integers(0, len(yte), len(yte))
        boots.append(f1_score(yte[i], pred[i], labels=classes, average="macro", zero_division=0))
    sd = float(np.std(boots, ddof=1)) if len(boots) > 1 else float("nan")
    print()
    print(f"test macro-F1 {100 * test:.1f} ± {100 * sd:.1f} (C={C}); chance {100 / len(classes):.1f}")
    print("test clips per type:", {str(k): v for k, v in sorted(Counter(yte.tolist()).items())})
    per = f1_score(yte, pred, labels=classes, average=None, zero_division=0)
    for c, s in zip(classes, per):
        print(f"  {c}: F1 {100 * s:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
