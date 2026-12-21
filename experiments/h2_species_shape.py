"""H2: does pitch-free contour shape tell bottlenose from common dolphins?

Needs numpy and scikit-learn (third-party). Plan, written before scoring:
experiments/h2-species-shape-plan.md. Data: DCLDE 2011 contours (S02) as
written by fetch_dclde.py, 2011 annotations.

    python3 -I experiments/h2_species_shape.py "$HOME/dolphin-inputs/S02"

Labels: bottlenose = 1, common (short- and long-beaked pooled) = 0. Contours
shorter than 50 ms are excluded (abstain). Models are chosen by file-grouped
cross-validation on development only, fitted once on all of development and
scored once on evaluation. Everything is seeded, so reruns print the same
numbers.

Feature sets
  shape     duration, turns (200 Hz deadband on a 10 ms grid), the contour at
            20 evenly spaced times in semitones about its own mean
            log-frequency, the 19 steps between those points, share of rising
            10 ms steps. No absolute frequency.
  absolute  start, end, min, max and mean frequency (kHz).
  all       shape + absolute.
  shuffle   shape, with species labels shuffled across development files.
"""

from __future__ import annotations

import argparse
import sys
import time
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contour_summary import inflections, resample  # noqa: E402
from dclde_ann import read_ann  # noqa: E402

MIN_DURATION = 0.050  # s, abstain below this
STEP = 0.010  # s, grid for turns and rising share
DEADBAND = 200.0  # Hz
N_POINTS = 20
SEED = 0
# scikit-learn 1.10 renames LogisticRegression's C to alpha = 1 / C; keep C so older versions run.
warnings.filterwarnings("ignore", message="'C' was deprecated", category=FutureWarning)
N_BOOT = 2000
N_SHUFFLE = 20
SAME_CRUISE = ("CC0808-TA12", "CC0808-TA11", "CC0808-TA22")
OTHER_PAIR = ("CC0704-TA15", "CC0707-TA04", "CC0707-TA33")


@dataclass
class Data:
    shape: np.ndarray
    absolute: np.ndarray
    y: np.ndarray
    files: np.ndarray
    n_short: int

    def features(self, name: str) -> np.ndarray:
        if name == "absolute":
            return self.absolute
        if name == "all":
            return np.hstack([self.shape, self.absolute])
        return self.shape


def contour_features(times: list[float], freqs: list[float]) -> tuple[list[float], list[float]] | None:
    t = np.asarray(times, float)
    f = np.asarray(freqs, float)
    order = np.argsort(t, kind="stable")
    t, f = t[order], f[order]
    duration = t[-1] - t[0]
    if duration < MIN_DURATION or np.any(f <= 0):
        return None
    grid = resample(list(t), list(f), STEP)
    turns = inflections(grid, DEADBAND)
    steps = np.diff(grid)
    rising = float(np.mean(steps > 0)) if len(steps) else 0.0
    semis = 12 * np.log2(f)
    points = np.interp(np.linspace(t[0], t[-1], N_POINTS), t, semis)
    points -= points.mean()
    shape = [duration, turns, rising, *points, *np.diff(points)]
    absolute = [f[0] / 1e3, f[-1] / 1e3, f.min() / 1e3, f.max() / 1e3, f.mean() / 1e3]
    return shape, absolute


def label_of(rel: Path) -> int | None:
    folder = rel.parts[1]
    if folder in ("bottlenose",) or folder.startswith("tursiops"):
        return 1
    if folder in ("common", "delphinus_capensis", "delphinus_delphis"):
        return 0
    return None


def load(root: Path, split: str) -> Data:
    shape, absolute, y, files = [], [], [], []
    n_short = 0
    for path in sorted((root / split).rglob("*.ann")):
        lab = label_of(path.relative_to(root))
        if lab is None:
            continue
        for c in read_ann(path)[1]:
            if len(c.times) < 2:
                continue
            feats = contour_features(c.times, c.freqs)
            if feats is None:
                n_short += 1
                continue
            shape.append(feats[0])
            absolute.append(feats[1])
            y.append(lab)
            files.append(path.stem)
    return Data(np.array(shape), np.array(absolute), np.array(y), np.array(files), n_short)


def class_weights(y: np.ndarray) -> np.ndarray:
    w = np.ones(len(y))
    for k in (0, 1):
        w[y == k] = len(y) / (2 * max(1, np.sum(y == k)))
    return w


CANDIDATES = {
    "logreg C=0.01": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=2000)),
    "logreg C=0.1": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000)),
    "logreg C=1": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)),
    "gboost depth=2": lambda: HistGradientBoostingClassifier(max_depth=2, max_iter=200, learning_rate=0.05, random_state=SEED),
    "gboost depth=4": lambda: HistGradientBoostingClassifier(max_depth=4, max_iter=200, learning_rate=0.05, random_state=SEED),
}


def fit(name: str, X: np.ndarray, y: np.ndarray):
    model = CANDIDATES[name]()
    w = class_weights(y)
    if hasattr(model, "steps"):
        model.fit(X, y, logisticregression__sample_weight=w)
    else:
        model.fit(X, y, sample_weight=w)
    return model


def balanced_accuracy(y: np.ndarray, pred: np.ndarray) -> float:
    return float(np.mean([np.mean(pred[y == k] == k) for k in (0, 1)]))


def file_weighted_ba(y: np.ndarray, pred: np.ndarray, files: np.ndarray) -> float:
    """Mean per-file accuracy within each species, then mean over species."""
    per_class = []
    for k in (0, 1):
        accs = [np.mean(pred[files == f] == k) for f in np.unique(files[y == k])]
        per_class.append(np.mean(accs))
    return float(np.mean(per_class))


def choose(data: Data, feature_set: str) -> tuple[str, dict[str, float]]:
    X, y = data.features(feature_set), data.y
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    scores = {}
    for name in CANDIDATES:
        pred = np.zeros(len(y), int)
        for tr, te in cv.split(X, y, data.files):
            pred[te] = fit(name, X[tr], y[tr]).predict(X[te])
        scores[name] = file_weighted_ba(y, pred, data.files)
    return max(scores, key=lambda n: (scores[n], -list(CANDIDATES).index(n))), scores


def bootstrap(y, pred, prob, files, rng) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """Stratified file bootstrap: resample files with replacement within each species."""
    by_class = [np.unique(files[y == k]) for k in (0, 1)]
    index = {f: np.flatnonzero(files == f) for f in np.unique(files)}
    ba, fw, auc = [], [], []
    for _ in range(N_BOOT):
        picked = [rng.choice(fs, len(fs)) for fs in by_class]
        idx = np.concatenate([index[f] for fs in picked for f in fs])
        tags = np.concatenate([np.full(len(index[f]), i) for i, f in enumerate(np.concatenate(picked))])
        ba.append(balanced_accuracy(y[idx], pred[idx]))
        fw.append(file_weighted_ba(y[idx], pred[idx], tags))
        auc.append(roc_auc_score(y[idx], prob[idx]))
    q = lambda v: (float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975)))  # noqa: E731
    return q(ba), q(fw), q(auc)


def score_block(title: str, y, pred, prob, files, rng) -> dict[str, float]:
    ba, fw, auc = balanced_accuracy(y, pred), file_weighted_ba(y, pred, files), roc_auc_score(y, prob)
    (ba_lo, ba_hi), (fw_lo, fw_hi), (auc_lo, auc_hi) = bootstrap(y, pred, prob, files, rng)
    print(f"| {title} | {np.sum(y == 1)} / {len(np.unique(files[y == 1]))} | {np.sum(y == 0)} / {len(np.unique(files[y == 0]))} "
          f"| {ba:.3f} ({ba_lo:.3f} to {ba_hi:.3f}) | {fw:.3f} ({fw_lo:.3f} to {fw_hi:.3f}) | {auc:.3f} ({auc_lo:.3f} to {auc_hi:.3f}) |")
    return {"ba": ba, "fw": fw, "auc": auc}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path, help="folder with development/ and evaluation/ from fetch_dclde.py")
    a = p.parse_args(argv)
    start = time.time()
    dev, ev = load(a.root, "development"), load(a.root, "evaluation")
    for name, d in (("development", dev), ("evaluation", ev)):
        print(f"{name}: {np.sum(d.y == 1)} bottlenose and {np.sum(d.y == 0)} common contours in "
              f"{len(np.unique(d.files[d.y == 1]))} and {len(np.unique(d.files[d.y == 0]))} files; {d.n_short} shorter than 50 ms excluded")

    print("\nModel choice on development (file-grouped 5-fold CV, file-weighted balanced accuracy)")
    print("| Features | " + " | ".join(CANDIDATES) + " | Chosen |")
    print("| --- |" + " ---: |" * len(CANDIDATES) + " --- |")
    chosen = {}
    for fs in ("shape", "absolute", "all"):
        chosen[fs], scores = choose(dev, fs)
        print(f"| {fs} | " + " | ".join(f"{scores[n]:.3f}" for n in CANDIDATES) + f" | {chosen[fs]} |")

    models = {fs: fit(chosen[fs], dev.features(fs), dev.y) for fs in chosen}
    preds = {fs: (m.predict(ev.features(fs)), m.predict_proba(ev.features(fs))[:, 1]) for fs, m in models.items()}

    # File-level label shuffle on development: each file keeps one label, drawn
    # by permuting the labels of the development files.
    rng = np.random.default_rng(SEED)
    dev_files = np.unique(dev.files)
    file_label = {f: dev.y[dev.files == f][0] for f in dev_files}
    shuffles = []
    for _ in range(N_SHUFFLE):
        perm = dict(zip(dev_files, rng.permutation([file_label[f] for f in dev_files])))
        ys = np.array([perm[f] for f in dev.files])
        m = fit(chosen["shape"], dev.shape, ys)
        shuffles.append((m.predict(ev.shape), m.predict_proba(ev.shape)[:, 1]))

    subsets = {
        "all evaluation": np.ones(len(ev.y), bool),
        "CC0808 same cruise": np.array([any(s in f for s in SAME_CRUISE) for f in ev.files]),
        "CC0704 vs CC0707": np.array([any(s in f for s in OTHER_PAIR) for f in ev.files]),
    }
    results = {}
    for sub, mask in subsets.items():
        print(f"\nEvaluation, {sub}: balanced accuracy, file-weighted balanced accuracy and AUC with 95% stratified file-bootstrap intervals ({N_BOOT} draws)")
        print("| Model | Bottlenose contours / files | Common contours / files | Balanced accuracy | File-weighted | AUC |")
        print("| --- | ---: | ---: | ---: | ---: | ---: |")
        for fs in ("shape", "absolute", "all"):
            pred, prob = preds[fs]
            results[(sub, fs)] = score_block(f"{fs} ({chosen[fs]})", ev.y[mask], pred[mask], prob[mask], ev.files[mask], np.random.default_rng(SEED))
        sb = [balanced_accuracy(ev.y[mask], sp[mask]) for sp, _ in shuffles]
        sa = [roc_auc_score(ev.y[mask], spr[mask]) for _, spr in shuffles]
        sf = [file_weighted_ba(ev.y[mask], sp[mask], ev.files[mask]) for sp, _ in shuffles]
        print(f"| shape, file-shuffled labels ({N_SHUFFLE} shuffles: median, min to max) | | | {np.median(sb):.3f} ({min(sb):.3f} to {max(sb):.3f}) "
              f"| {np.median(sf):.3f} ({min(sf):.3f} to {max(sf):.3f}) | {np.median(sa):.3f} ({min(sa):.3f} to {max(sa):.3f}) |")
        real = results[(sub, "shape")]
        print(f"Shuffles at or above the real shape model: balanced accuracy {sum(v >= real['ba'] for v in sb)} of {N_SHUFFLE}, "
              f"file-weighted {sum(v >= real['fw'] for v in sf)}, AUC {sum(v >= real['auc'] for v in sa)}")

    print("\nPer evaluation file: share of contours called bottlenose by each model")
    print("| File | Species | Contours | Shape | Absolute | All | Shape accuracy |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for f in sorted(np.unique(ev.files), key=lambda f: (-ev.y[ev.files == f][0], f)):
        m = ev.files == f
        k = ev.y[m][0]
        calls = [np.mean(preds[fs][0][m]) for fs in ("shape", "absolute", "all")]
        acc = calls[0] if k == 1 else 1 - calls[0]
        print(f"| {f} | {'bottlenose' if k else 'common'} | {m.sum()} | {calls[0]:.2f} | {calls[1]:.2f} | {calls[2]:.2f} | {acc:.2f} |")

    ba, sub_ba = results[("all evaluation", "shape")]["ba"], results[("CC0808 same cruise", "shape")]["ba"]
    abs_sub = results[("CC0808 same cruise", "absolute")]["ba"]
    print(f"\nPre-registered test: shape-only balanced accuracy {ba:.3f} overall (need >= 0.65, interval above 0.5) "
          f"and {sub_ba:.3f} on CC0808 (need >= 0.60); absolute-frequency model on CC0808 {abs_sub:.3f}.")
    print(f"Runtime {time.time() - start:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
