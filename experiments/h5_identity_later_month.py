"""H5 (T01): do signature types still tell apart a month later, beyond recording conditions?

Needs numpy, pandas, scikit-learn and soundfile (third-party). Plan, written
before scoring: experiments/h5-identity-later-month-plan.md. Data: OpenWhistle
classification, unbalanced config (S01), as written by openwhistle_export.py
(labels.csv, f0.csv and the wav clips).

    python3 -I experiments/h5_identity_later_month.py "$D/S01/classification-unbalanced"

The seven signature types are kept, the published splits are ignored and the
whistles are split by session date: fit = 2019-11-13 to 2020-01-31, February
2020 = secondary test, March 2020 = primary test, scored once. Single thread,
seeded, deterministic.

Feature sets
  whistle   f0 frames with confidence >= threshold (0.1 or 0.3, chosen on the
            fit period), linearly filled over dropped frames between the first
            and last kept frame, 20 evenly spaced points in log2 Hz, the 19
            steps between them, clip duration, min, max and mean f0 (kHz) of
            the filled track. Fewer than 5 kept frames: abstain.
  noise     mean log power spectrum of the clip from 100 Hz to 3 kHz in 32
            equal-width bands, plus the clip's RMS level in dB.

Choices the plan left open, fixed before March was scored
  * Abstentions count as wrong in every whistle-model score (they lower the
    true type's recall and add no false positive); the noise model scores the
    same whistles. A sensitivity line scores both models without them.
  * Model and threshold are chosen on the planned score itself: macro-F1 over
    the six types, from pooled out-of-fold predictions. Ties go to the earlier
    candidate (lower threshold, logistic before boosting, smaller C or depth).
  * Folds: StratifiedGroupKFold(5, shuffle, seed 0) by session, built once on
    all fit whistles and shared by every candidate.
  * Gradient boosting is HistGradientBoostingClassifier, 200 iterations,
    learning rate 0.1, no early stopping. Classes weighted equally by sample
    weights n / (7 n_k) in every fit.
  * Noise spectrum: Hann frames of 2048 samples, hop 1024, clips shorter than
    one frame zero-padded; band power = mean bin power, log10, then averaged
    over frames.
  * Bootstrap: sessions of the test period resampled with replacement, the
    same draws for both models; a draw averages F1 over the six types that
    have at least one whistle in it.
  * Leave-one-session-out: the March session with the most correct whistle-
    model predictions (ties: first by name) is removed and the six-type
    macro-F1 recomputed.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"

import argparse  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import soundfile as sf  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import f1_score  # noqa: E402
from sklearn.model_selection import StratifiedGroupKFold  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

# scikit-learn 1.10 renames LogisticRegression's C to alpha = 1 / C; keep C so older versions run.
warnings.filterwarnings("ignore", message="'C' was deprecated", category=FutureWarning)

TYPES = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy", "SW_Yosefa"]
SCORED = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Yosefa"]  # >= 20 March whistles
ABSTAIN = "abstain"
FIT_END = pd.Timestamp("2020-01-31")
THRESHOLDS = (0.1, 0.3)
MIN_FRAMES = 5
N_POINTS = 20
BAND_LO, BAND_HI, N_BANDS = 100.0, 3000.0, 32
N_FFT, HOP = 2048, 1024
SEED = 0
N_BOOT = 2000

CANDIDATES = {
    "logreg C=0.1": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=5000)),
    "logreg C=1": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000)),
    "logreg C=10": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=10.0, max_iter=5000)),
    "gboost depth=2": lambda: HistGradientBoostingClassifier(max_depth=2, max_iter=200, learning_rate=0.1,
                                                             early_stopping=False, random_state=SEED),
    "gboost depth=3": lambda: HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.1,
                                                             early_stopping=False, random_state=SEED),
}


def session_date(name: str) -> pd.Timestamp:
    if name == "13-11-19-1221":
        return pd.Timestamp("2019-11-13")
    m = re.match(r"^Exp_(\d{1,2})_([A-Za-z]{3})_(\d{4})_", name)
    if not m:
        raise ValueError(f"cannot date session {name!r}")
    return pd.to_datetime(" ".join(m.groups()), format="%d %b %Y")


def period_of(d: pd.Timestamp) -> str:
    if d <= FIT_END:
        return "fit"
    if d.year == 2020 and d.month == 2:
        return "february"
    if d.year == 2020 and d.month == 3:
        return "march"
    return "other"


def whistle_features(t, hz, conf, thr, duration):
    """Return (features, kept f0 in Hz) or None to abstain."""
    keep = (conf >= thr) & (hz > 0)
    if keep.sum() < MIN_FRAMES:
        return None
    tk, lk = t[keep], np.log2(hz[keep])
    span = t[(t >= tk[0]) & (t <= tk[-1])]
    filled = np.interp(span, tk, lk)  # linear fill over dropped frames
    points = np.interp(np.linspace(tk[0], tk[-1], N_POINTS), span, filled)
    khz = 2.0 ** filled / 1e3
    return [*points, *np.diff(points), duration, khz.min(), khz.max(), khz.mean()], hz[keep]


def noise_features(path: Path) -> list[float]:
    x, sr = sf.read(path, dtype="float64", always_2d=True)
    x = x.mean(axis=1)
    rms_db = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
    if len(x) < N_FFT:
        x = np.pad(x, (0, N_FFT - len(x)))
    n = 1 + (len(x) - N_FFT) // HOP
    frames = np.stack([x[i * HOP:i * HOP + N_FFT] for i in range(n)]) * np.hanning(N_FFT)
    power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(N_FFT, 1 / sr)
    edges = np.linspace(BAND_LO, BAND_HI, N_BANDS + 1)
    bands = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (freqs >= lo) & (freqs < hi)
        bands.append(np.log10(power[:, sel].mean(axis=1) + 1e-20).mean())
    return [*bands, rms_db]


def load(root: Path) -> tuple[pd.DataFrame, dict, np.ndarray]:
    labels = pd.read_csv(root / "labels.csv")
    labels = labels[labels.label_name.isin(TYPES)].copy()
    labels["date"] = labels.name.map(session_date)
    labels["period"] = labels.date.map(period_of)
    labels = labels[labels.period != "other"].sort_values(["split", "index"]).reset_index(drop=True)
    f0 = pd.read_csv(root / "f0.csv").sort_values(["split", "index", "frame"])
    tracks = {k: (g.f0_time.to_numpy(), g.f0_hz.to_numpy(), g.f0_conf.to_numpy())
              for k, g in f0.groupby(["split", "index"], sort=False)}
    whistle = {}
    for thr in THRESHOLDS:
        feats, kept_hz = [], []
        for row in labels.itertuples():
            tr = tracks.get((row.split, row.index))
            out = None if tr is None else whistle_features(*tr, thr, row.duration)
            feats.append(None if out is None else out[0])
            kept_hz.append(np.array([]) if out is None else out[1])
        whistle[thr] = (feats, kept_hz)
    noise = np.array([noise_features(root / f) for f in labels.file])
    return labels, whistle, noise


def class_weights(y: np.ndarray) -> np.ndarray:
    w = np.ones(len(y))
    for k in np.unique(y):
        w[y == k] = len(y) / (len(TYPES) * np.sum(y == k))
    return w


def fit(name: str, X: np.ndarray, y: np.ndarray):
    model = CANDIDATES[name]()
    w = class_weights(y)
    if hasattr(model, "steps"):
        model.fit(X, y, logisticregression__sample_weight=w)
    else:
        model.fit(X, y, sample_weight=w)
    return model


def predict(model, X: np.ndarray, ok: np.ndarray) -> np.ndarray:
    pred = np.full(len(ok), ABSTAIN, dtype=object)
    if ok.any():
        pred[ok] = model.predict(X[ok])
    return pred


def macro6(y, pred) -> float:
    present = [t for t in SCORED if np.any(y == t)]
    return float(f1_score(y, pred, labels=present, average="macro", zero_division=0))


def matrix(feats: list) -> tuple[np.ndarray, np.ndarray]:
    ok = np.array([f is not None for f in feats])
    width = len(next(f for f in feats if f is not None))
    X = np.array([f if f is not None else [np.nan] * width for f in feats], float)
    return X, ok


def cv_score(name, X, ok, y, folds) -> float:
    pred = np.full(len(y), ABSTAIN, dtype=object)
    for tr, te in folds:
        tr = tr[ok[tr]]
        pred[te] = predict(fit(name, X[tr], y[tr]), X[te], ok[te])
    return macro6(y, pred)


def bootstrap(y, preds: dict, sessions, rng):
    names = np.unique(sessions)
    index = {s: np.flatnonzero(sessions == s) for s in names}
    out = {k: [] for k in preds}
    out["difference"] = []
    for _ in range(N_BOOT):
        idx = np.concatenate([index[s] for s in rng.choice(names, len(names))])
        vals = {k: macro6(y[idx], p[idx]) for k, p in preds.items()}
        for k, v in vals.items():
            out[k].append(v)
        out["difference"].append(vals["whistle"] - vals["noise"])
    return {k: (float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))) for k, v in out.items()}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path, help="folder with labels.csv, f0.csv and the clips from openwhistle_export.py")
    a = p.parse_args(argv)
    start = time.time()
    labels, whistle, noise = load(a.root)
    y = labels.label_name.to_numpy()
    sessions = labels.name.to_numpy()
    period = labels.period.to_numpy()
    periods = ("fit", "february", "march")

    print(f"Signature whistles kept: {len(labels)} in {labels.name.nunique()} sessions "
          f"({labels.date.min().date()} to {labels.date.max().date()})")
    print("\nWhistles / sessions per type and period")
    print("| Type | " + " | ".join(periods) + " |")
    print("| --- |" + " ---: |" * len(periods))
    for t in TYPES + ["all seven"]:
        cells = []
        for per in periods:
            m = (period == per) & ((y == t) if t != "all seven" else True)
            cells.append(f"{m.sum()} / {len(np.unique(sessions[m]))}")
        print(f"| {t} | " + " | ".join(cells) + " |")

    print("\nAbstentions (fewer than 5 kept f0 frames) and share of kept f0 frames below 3 kHz")
    print("| Threshold | Abstain fit | Abstain february | Abstain march | Kept frames below 3 kHz, fit |")
    print("| ---: | ---: | ---: | ---: | ---: |")
    for thr in THRESHOLDS:
        feats, kept = whistle[thr]
        ok = np.array([f is not None for f in feats])
        fit_hz = np.concatenate([kept[i] for i in np.flatnonzero(period == "fit")])
        ab = [int(np.sum(~ok & (period == per))) for per in periods]
        print(f"| {thr} | {ab[0]} | {ab[1]} | {ab[2]} | {np.mean(fit_hz < 3000):.4f} ({np.sum(fit_hz < 3000)} of {len(fit_hz)}) |")

    fit_idx = np.flatnonzero(period == "fit")
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    folds = list(cv.split(fit_idx, y[fit_idx], sessions[fit_idx]))
    print(f"\nFolds (sessions grouped): " + ", ".join(f"{len(np.unique(sessions[fit_idx][te]))} sessions / {len(te)} whistles"
                                                     for _, te in folds))

    print("\nModel choice on the fit period: session-grouped 5-fold CV, six-type macro-F1 (abstentions wrong)")
    print("| Features | " + " | ".join(CANDIDATES) + " |")
    print("| --- |" + " ---: |" * len(CANDIDATES))
    sets = {f"whistle thr={thr}": (*matrix(whistle[thr][0]), thr) for thr in THRESHOLDS}
    sets["noise"] = (noise, np.ones(len(y), bool), None)
    scores = {}
    for sname, (X, ok, _) in sets.items():
        row = []
        for cname in CANDIDATES:
            scores[(sname, cname)] = cv_score(cname, X[fit_idx], ok[fit_idx], y[fit_idx], folds)
            row.append(f"{scores[(sname, cname)]:.3f}")
        print(f"| {sname} | " + " | ".join(row) + " |")

    order = list(scores)
    best_w = max((k for k in order if k[0].startswith("whistle")), key=lambda k: (scores[k], -order.index(k)))
    best_n = max((k for k in order if k[0] == "noise"), key=lambda k: (scores[k], -order.index(k)))
    within = scores[best_w]
    thr = sets[best_w[0]][2]
    print(f"\nChosen whistle model: {best_w[1]}, f0 confidence threshold {thr}; within-period CV macro-F1 {within:.3f}")
    print(f"Chosen noise-only model: {best_n[1]}; within-period CV macro-F1 {scores[best_n]:.3f}")

    Xw, okw, _ = sets[best_w[0]]
    fit_ok = fit_idx[okw[fit_idx]]
    mw = fit(best_w[1], Xw[fit_ok], y[fit_ok])
    mn = fit(best_n[1], noise[fit_idx], y[fit_idx])
    pred = {"whistle": predict(mw, Xw, okw), "noise": predict(mn, noise, np.ones(len(y), bool))}

    results = {}
    for per in ("february", "march"):
        m = period == per
        yy, ss = y[m], sessions[m]
        pp = {k: v[m] for k, v in pred.items()}
        res = {k: macro6(yy, v) for k, v in pp.items()}
        ci = bootstrap(yy, pp, ss, np.random.default_rng(SEED))
        results[per] = (res, ci, yy, pp, ss)
        print(f"\n{per.capitalize()} ({m.sum()} whistles, {len(np.unique(ss))} sessions): six-type macro-F1, "
              f"95% session bootstrap ({N_BOOT} draws)")
        print("| Model | Macro-F1 | 95% interval |")
        print("| --- | ---: | --- |")
        for k in ("whistle", "noise"):
            print(f"| {k} | {res[k]:.3f} | {ci[k][0]:.3f} to {ci[k][1]:.3f} |")
        print(f"| whistle minus noise | {res['whistle'] - res['noise']:.3f} | {ci['difference'][0]:.3f} to {ci['difference'][1]:.3f} |")
        ok_m = pp["whistle"] != ABSTAIN
        print(f"Sensitivity, abstentions left out ({np.sum(~ok_m)} whistles): whistle {macro6(yy[ok_m], pp['whistle'][ok_m]):.3f}, "
              f"noise {macro6(yy[ok_m], pp['noise'][ok_m]):.3f}")

    print("\nPer-type F1 (SW_Shy reported, not in the primary average)")
    print("| Type | Feb whistles | Feb whistle | Feb noise | Mar whistles | Mar whistle | Mar noise |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for t in TYPES:
        cells = []
        for per in ("february", "march"):
            _, _, yy, pp, _ = results[per]
            cells.append(str(int(np.sum(yy == t))))
            for k in ("whistle", "noise"):
                cells.append(f"{f1_score(yy, pp[k], labels=[t], average='macro', zero_division=0):.3f}")
        print(f"| {t} | " + " | ".join(cells) + " |")

    res, ci, yy, pp, ss = results["march"]
    # Exploratory, added after the first run: where the March errors go.
    print("\nExploratory (added after the first run): March confusion, whistle model (rows true, columns predicted)")
    cols = TYPES + [ABSTAIN]
    print("| True | " + " | ".join(c.replace("SW_", "") for c in cols) + " |")
    print("| --- |" + " ---: |" * len(cols))
    for t in TYPES:
        print(f"| {t} | " + " | ".join(str(int(np.sum((yy == t) & (pp['whistle'] == c)))) for c in cols) + " |")

    print("\nMarch sessions: whistles, correct whistle-model predictions, six-type macro-F1 without that session")
    print("| Session | Whistles | Correct (whistle) | Correct (noise) | Macro-F1 without | Change |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    correct = {}
    for s in sorted(np.unique(ss)):
        m = ss == s
        correct[s] = int(np.sum(pp["whistle"][m] == yy[m]))
        without = macro6(yy[~m], pp["whistle"][~m])
        print(f"| {s} | {m.sum()} | {correct[s]} | {int(np.sum(pp['noise'][m] == yy[m]))} | {without:.3f} | {without - res['whistle']:+.3f} |")
    top = max(sorted(correct), key=lambda s: correct[s])
    loso = macro6(yy[ss != top], pp["whistle"][ss != top])
    move = abs(loso - res["whistle"])

    mar, diff, diff_lo = res["whistle"], res["whistle"] - res["noise"], ci["difference"][0]
    ratio = mar / within
    supported = ratio >= 0.75 and diff >= 0.15 and diff_lo > 0 and move < 0.05
    refuted = ratio < 0.5 or diff < 0.05
    verdict = "supported" if supported else "refuted" if refuted else "inconclusive"
    print(f"\nPre-registered test: March whistle macro-F1 {mar:.3f} is {ratio:.3f} of the within-period {within:.3f} "
          f"(supported needs >= 0.75, refuted below 0.5); whistle minus noise {diff:.3f}, interval "
          f"{diff_lo:.3f} to {ci['difference'][1]:.3f} (supported needs >= 0.15 and above 0, refuted below 0.05); "
          f"without {top} ({correct[top]} correct) March macro-F1 {loso:.3f}, moves {move:.3f} (supported needs < 0.05).")
    print(f"Runtime {time.time() - start:.0f} s")
    print(f"plan verdict: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
