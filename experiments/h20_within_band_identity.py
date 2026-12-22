"""H20 (T01 + NEW-signature-drift): within-band masked-f0 conditions control & subtype-mix turnover.

Needs numpy, pandas, scipy, scikit-learn and soundfile (third-party).
Pre-registered plan: experiments/h20-within-band-identity-plan.md.
Data: OpenWhistle classification, unbalanced config (S01), revision 1026daf811
(labels.csv, f0.csv and wav clips written by openwhistle_export.py).

    python3 -I experiments/h20_within_band_identity.py "$D/S01/classification-unbalanced"

Single-threaded, seeded, deterministic. Verifies input SHA-256 checksums and runs an
independent plain-Python-loop verification of split counts, masked STFT features, and
subtype-distribution JSD before reporting results.

Part A (T01 · Whose whistle?):
  Replicates H5's temporal split (Fit = 2019-11-13 to 2020-01-31, Feb 2020 secondary,
  Mar 2020 primary), H5 whistle contour model, and H5 low-band (0.1-3 kHz) noise-only
  control; adds a strict within-band (3-22 kHz) masked-f0 residual control (masking
  +-W kHz around f0, 2*f0, 3*f0 per frame where f0_conf >= 0.1; primary W = 1.0 kHz,
  sensitivity W in {0.5, 1.5} kHz), plus a mask-leakage audit suite:
    - mask_only_w1.0   : 32-band masked TF-bin occupancy only (zero audio power)
    - wb_masked_filled : W = 1.0 kHz masking along linearly filled f0 span
    - wb_masked_p25    : W = 1.0 kHz 25th-percentile ambient floor of unmasked TF bins
    - wb_off_frames    : 3-22 kHz median over STFT frames with zero kept f0 points
    - wb_plus_mask     : concatenation of wb_masked_w1.0 + mask_only_w1.0 (64 features)
    - hi_edge_19_22    : 19-22 kHz (8 bands) masked-f0 control (Nyquist is 22.05 kHz)

Part B (NEW-signature-drift / H8):
  Tests across all 6 tested signature types whether whistle_type subtype composition
  shifts with session calendar date (pairwise JSD vs day gap, 2,000 date permutations,
  plus per-subtype date trends), and tests whether controlling for subtype mix
  (JSD <= 0.10 matched pairs, partial Spearman rho | JSD, and within-subtype
  stratified meta-drift) eliminates H8's pooled drift in SW_Luna and SW_Yosefa.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"

import argparse  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402
import zlib  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from datetime import date  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import soundfile as sf  # noqa: E402
from scipy.stats import chi2_contingency, rankdata  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import f1_score  # noqa: E402
from sklearn.model_selection import StratifiedGroupKFold  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

warnings.filterwarnings("ignore", message="'C' was deprecated", category=FutureWarning)

EXPECTED_SHA256 = {
    "labels.csv": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "f0.csv": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
}

# Part A constants (matching H5)
TYPES = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy", "SW_Yosefa"]
SCORED = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Yosefa"]
ABSTAIN = "abstain"
FIT_END = pd.Timestamp("2020-01-31")
THRESHOLDS = (0.1, 0.3)
MIN_FRAMES_A = 5
N_POINTS_A = 20
LOW_LO, LOW_HI, N_BANDS_LOW = 100.0, 3000.0, 32
WB_LO, WB_HI, N_BANDS_WB = 3000.0, 22000.0, 32
HI_LO, HI_HI, N_BANDS_HI = 19000.0, 22000.0, 8
N_FFT, HOP = 2048, 1024
MASK_CONF = 0.1
MASK_WIDTHS = (500.0, 1000.0, 1500.0)
SEED_A = 0
N_BOOT = 2000

CANDIDATES = {
    "logreg C=0.1": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=5000)),
    "logreg C=1": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000)),
    "logreg C=10": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=10.0, max_iter=5000)),
    "gboost depth=2": lambda: HistGradientBoostingClassifier(
        max_depth=2, max_iter=200, learning_rate=0.1, early_stopping=False, random_state=SEED_A
    ),
    "gboost depth=3": lambda: HistGradientBoostingClassifier(
        max_depth=3, max_iter=200, learning_rate=0.1, early_stopping=False, random_state=SEED_A
    ),
}

# Part B constants (matching H8)
TESTED_B = ["SW_Luna", "SW_Neo", "SW_Nikita", "SW_Nana", "SW_Yosefa", "SW_Dana"]
EXTRA_B = "SW_Shy"
N_POINTS_B = 32
MIN_FRAMES_B = 8
BAND_B = 3
MIN_PER_SESSION_B = 3
MIN_SESSIONS_SUBTYPE = 5
N_PERM_B = 2000
SEED_B = 20261221
ALPHA = 0.05
MONTHS_MAP = {
    m: i for i, m in enumerate(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1
    )
}


# ---------- Common utilities ----------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_checksums(root: Path) -> None:
    print("## Input checksum verification")
    for fname, expected in EXPECTED_SHA256.items():
        got = sha256_file(root / fname)
        if got != expected:
            raise ValueError(f"{fname} SHA-256 mismatch: got {got}, expected {expected}")
        print(f"- {fname}: {got} (OK)")


def session_date_obj(name: str) -> date:
    if name == "13-11-19-1221":
        return date(2019, 11, 13)
    m = re.match(r"^Exp_(\d{1,2})_([A-Za-z]{3})_(\d{4})_", name)
    if not m:
        raise ValueError(f"cannot date session {name!r}")
    return date(int(m.group(3)), MONTHS_MAP[m.group(2)], int(m.group(1)))


def session_timestamp(name: str) -> pd.Timestamp:
    return pd.Timestamp(session_date_obj(name))


def period_of(d: pd.Timestamp) -> str:
    if d <= FIT_END:
        return "fit"
    if d.year == 2020 and d.month == 2:
        return "february"
    if d.year == 2020 and d.month == 3:
        return "march"
    return "other"


def fmt(x: float | None, p: int = 3) -> str:
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{p}f}"


# ---------- Part A feature extraction ----------

def whistle_features(t: np.ndarray, hz: np.ndarray, conf: np.ndarray, thr: float, duration: float):
    keep = (conf >= thr) & (hz > 0)
    if keep.sum() < MIN_FRAMES_A:
        return None
    tk, lk = t[keep], np.log2(hz[keep])
    span = t[(t >= tk[0]) & (t <= tk[-1])]
    filled = np.interp(span, tk, lk)
    points = np.interp(np.linspace(tk[0], tk[-1], N_POINTS_A), span, filled)
    khz = 2.0 ** filled / 1e3
    return [*points, *np.diff(points), duration, khz.min(), khz.max(), khz.mean()], hz[keep]


def _frame_f0_ranges(
    t_start: np.ndarray,
    t_end: np.ndarray,
    tr: tuple[np.ndarray, np.ndarray, np.ndarray] | None,
    filled_span: bool,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (has_f0, fmin, fmax) arrays of shape (n_frames,)."""
    n_frames = len(t_start)
    has_f0 = np.zeros(n_frames, dtype=bool)
    fmin = np.zeros(n_frames, dtype=np.float64)
    fmax = np.zeros(n_frames, dtype=np.float64)
    if tr is None:
        return has_f0, fmin, fmax
    ft, fhz, fconf = tr
    keep = (fconf >= MASK_CONF) & np.isfinite(fhz) & (fhz > 0)
    if not np.any(keep):
        return has_f0, fmin, fmax
    if filled_span:
        tk, hk = ft[keep], fhz[keep]
        in_span = (ft >= tk[0]) & (ft <= tk[-1])
        ftk = ft[in_span]
        fhk = np.interp(ftk, tk, hk)
    else:
        ftk, fhk = ft[keep], fhz[keep]
    # ftk is sorted by frame time; use searchsorted for fast exact slicing
    lo_idx = np.searchsorted(ftk, t_start, side="left")
    hi_idx = np.searchsorted(ftk, t_end, side="right")
    for i in range(n_frames):
        a, b = lo_idx[i], hi_idx[i]
        if b > a:
            has_f0[i] = True
            vals = fhk[a:b]
            fmin[i] = vals.min()
            fmax[i] = vals.max()
    return has_f0, fmin, fmax


def _build_mask(
    freqs: np.ndarray, has_f0: np.ndarray, fmin: np.ndarray, fmax: np.ndarray, width_hz: float
) -> np.ndarray:
    """Boolean mask (n_frames, n_freqs): True where masked by 1x/2x/3x f0 +- width_hz."""
    n_frames = len(has_f0)
    mask = np.zeros((n_frames, len(freqs)), dtype=bool)
    if not np.any(has_f0):
        return mask
    idx = np.flatnonzero(has_f0)
    f0_lo = fmin[idx][:, None]
    f0_hi = fmax[idx][:, None]
    fr = freqs[None, :]
    m_sub = np.zeros((len(idx), len(freqs)), dtype=bool)
    for h in (1.0, 2.0, 3.0):
        m_sub |= (fr >= h * f0_lo - width_hz) & (fr <= h * f0_hi + width_hz)
    mask[idx] = m_sub
    return mask


def _interp_missing_bands(vals: np.ndarray) -> tuple[np.ndarray, int, bool]:
    """Clean linear interpolation across frequency for 100%-masked bands (zero mask indicators).

    Returns (interpolated_vals, n_missing_bands, all_missing).
    """
    finite = np.isfinite(vals)
    n_miss = int(np.sum(~finite))
    if n_miss == 0:
        return vals, 0, False
    if not np.any(finite):
        return vals, n_miss, True
    idx = np.arange(len(vals), dtype=np.float64)
    out = vals.copy()
    out[~finite] = np.interp(idx[~finite], idx[finite], vals[finite])
    return out, n_miss, False


def _band_masked_stats(
    log_power: np.ndarray,
    mask: np.ndarray,
    band_bins: list[np.ndarray],
    percentile: float = 50.0,
) -> tuple[np.ndarray, np.ndarray, int, bool]:
    """Return (band_values, band_mask_frac, n_fully_masked_bands, all_masked)."""
    n_b = len(band_bins)
    vals = np.full(n_b, np.nan, dtype=np.float64)
    occ = np.zeros(n_b, dtype=np.float64)
    for b, sel in enumerate(band_bins):
        m_sub = mask[:, sel]
        occ[b] = float(m_sub.mean())
        unmasked = ~m_sub
        if np.any(unmasked):
            lp = log_power[:, sel][unmasked]
            if percentile == 50.0:
                vals[b] = float(np.median(lp))
            else:
                vals[b] = float(np.percentile(lp, percentile))
    vals_clean, n_miss, all_miss = _interp_missing_bands(vals)
    return vals_clean, occ, n_miss, all_miss


def extract_spectral_features(
    root: Path,
    labels: pd.DataFrame,
    tracks: dict[tuple[str, int], tuple[np.ndarray, np.ndarray, np.ndarray]],
) -> tuple[dict[str, np.ndarray], np.ndarray, dict[str, dict[str, float]]]:
    """Single pass over all wav clips to extract H5 low-band noise and all within-band controls."""
    n = len(labels)
    feats = {
        "low_noise": np.empty((n, N_BANDS_LOW + 1), dtype=np.float64),
        "wb_masked_w0.5": np.empty((n, N_BANDS_WB), dtype=np.float64),
        "wb_masked_w1.0": np.empty((n, N_BANDS_WB), dtype=np.float64),
        "wb_masked_w1.5": np.empty((n, N_BANDS_WB), dtype=np.float64),
        "wb_masked_filled": np.empty((n, N_BANDS_WB), dtype=np.float64),
        "wb_masked_p25": np.empty((n, N_BANDS_WB), dtype=np.float64),
        "mask_only_w1.0": np.empty((n, N_BANDS_WB), dtype=np.float64),
        "wb_off_frames": np.full((n, N_BANDS_WB), np.nan, dtype=np.float64),
        "hi_edge_19_22": np.empty((n, N_BANDS_HI), dtype=np.float64),
    }
    ok_off = np.zeros(n, dtype=bool)
    hann = np.hanning(N_FFT)
    cache: dict[int, tuple] = {}

    diag_mask_fracs = {k: np.empty(n, dtype=np.float64) for k in ("w0.5", "w1.0", "w1.5", "filled")}
    diag_any_full = Counter()
    diag_all_full = Counter()
    srs = set()

    for idx, row in enumerate(labels.itertuples(index=False)):
        x, sr = sf.read(root / row.file, dtype="float64", always_2d=True)
        srs.add(int(sr))
        x = x.mean(axis=1)
        rms_db = 20.0 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
        if len(x) < N_FFT:
            x = np.pad(x, (0, N_FFT - len(x)))
        n_frames = 1 + (len(x) - N_FFT) // HOP
        frames = np.stack([x[i * HOP:i * HOP + N_FFT] for i in range(n_frames)]) * hann
        power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
        log_power = np.log10(power + 1e-20)

        if sr not in cache:
            freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
            low_edges = np.linspace(LOW_LO, LOW_HI, N_BANDS_LOW + 1)
            low_bins = [np.flatnonzero((freqs >= lo) & (freqs < hi)) for lo, hi in zip(low_edges[:-1], low_edges[1:])]
            wb_edges = np.linspace(WB_LO, WB_HI, N_BANDS_WB + 1)
            wb_bins = [np.flatnonzero((freqs >= lo) & (freqs < hi)) for lo, hi in zip(wb_edges[:-1], wb_edges[1:])]
            hi_edges = np.linspace(HI_LO, HI_HI, N_BANDS_HI + 1)
            hi_bins = [np.flatnonzero((freqs >= lo) & (freqs < hi)) for lo, hi in zip(hi_edges[:-1], hi_edges[1:])]
            wb_sel = np.flatnonzero((freqs >= WB_LO) & (freqs < WB_HI))
            cache[sr] = (freqs, low_bins, wb_bins, hi_bins, wb_sel)
        freqs, low_bins, wb_bins, hi_bins, wb_sel = cache[sr]

        # 1. Exact H5 low-band noise (100-3000 Hz + rms_db)
        low_vals = [float(np.log10(power[:, sel].mean(axis=1) + 1e-20).mean()) for sel in low_bins]
        feats["low_noise"][idx, :N_BANDS_LOW] = low_vals
        feats["low_noise"][idx, N_BANDS_LOW] = rms_db

        # Frame time bounds
        t_start = (np.arange(n_frames) * HOP) / sr
        t_end = (np.arange(n_frames) * HOP + N_FFT) / sr
        tr = tracks.get((row.split, int(row.index)))

        has_raw, fmin_raw, fmax_raw = _frame_f0_ranges(t_start, t_end, tr, filled_span=False)
        has_fill, fmin_fill, fmax_fill = _frame_f0_ranges(t_start, t_end, tr, filled_span=True)

        # 2. Within-band masked-f0 for W in {0.5, 1.0, 1.5} kHz
        for w_hz, tag in ((500.0, "w0.5"), (1000.0, "w1.0"), (1500.0, "w1.5")):
            mask = _build_mask(freqs, has_raw, fmin_raw, fmax_raw, w_hz)
            diag_mask_fracs[tag][idx] = float(mask[:, wb_sel].mean())
            vals, occ, n_miss, all_miss = _band_masked_stats(log_power, mask, wb_bins, percentile=50.0)
            feats[f"wb_masked_{tag}"][idx] = vals
            if n_miss > 0:
                diag_any_full[f"wb_masked_{tag}"] += 1
            if all_miss:
                diag_all_full[f"wb_masked_{tag}"] += 1
            if tag == "w1.0":
                feats["mask_only_w1.0"][idx] = occ
                p25_vals, _, _, _ = _band_masked_stats(log_power, mask, wb_bins, percentile=25.0)
                feats["wb_masked_p25"][idx] = p25_vals
                hi_vals, _, hi_miss, hi_all = _band_masked_stats(log_power, mask, hi_bins, percentile=50.0)
                feats["hi_edge_19_22"][idx] = hi_vals
                if hi_miss > 0:
                    diag_any_full["hi_edge_19_22"] += 1
                if hi_all:
                    diag_all_full["hi_edge_19_22"] += 1

        # 3. Filled-span mask at W = 1.0 kHz
        mask_fill = _build_mask(freqs, has_fill, fmin_fill, fmax_fill, 1000.0)
        diag_mask_fracs["filled"][idx] = float(mask_fill[:, wb_sel].mean())
        fvals, _, fmiss, fall = _band_masked_stats(log_power, mask_fill, wb_bins, percentile=50.0)
        feats["wb_masked_filled"][idx] = fvals
        if fmiss > 0:
            diag_any_full["wb_masked_filled"] += 1
        if fall:
            diag_all_full["wb_masked_filled"] += 1

        # 4. Off-whistle frames only (zero kept f0 points in frame)
        off_idx = np.flatnonzero(~has_raw)
        if len(off_idx) > 0:
            ok_off[idx] = True
            lp_off = log_power[off_idx]
            feats["wb_off_frames"][idx] = [float(np.median(lp_off[:, sel])) for sel in wb_bins]

    feats["wb_plus_mask"] = np.hstack([feats["wb_masked_w1.0"], feats["mask_only_w1.0"]])
    diag = {
        "sample_rates": sorted(srs),
        "mask_fracs": diag_mask_fracs,
        "any_full": dict(diag_any_full),
        "all_full": dict(diag_all_full),
    }
    return feats, ok_off, diag


# ---------- Part A modeling & evaluation (matching H5) ----------

def class_weights(y: np.ndarray) -> np.ndarray:
    w = np.ones(len(y), dtype=np.float64)
    for k in np.unique(y):
        w[y == k] = len(y) / (len(TYPES) * np.sum(y == k))
    return w


def impute_with_train_median(X_tr: np.ndarray, X_te: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if not (np.isnan(X_tr).any() or np.isnan(X_te).any()):
        return X_tr, X_te
    med = np.nanmedian(X_tr, axis=0)
    med = np.where(np.isfinite(med), med, 0.0)
    tr_out = np.where(np.isnan(X_tr), med[None, :], X_tr)
    te_out = np.where(np.isnan(X_te), med[None, :], X_te)
    return tr_out, te_out


def fit_model(name: str, X_tr: np.ndarray, y_tr: np.ndarray):
    model = CANDIDATES[name]()
    w = class_weights(y_tr)
    med = np.nanmedian(X_tr, axis=0) if np.isnan(X_tr).any() else None
    if med is not None:
        med = np.where(np.isfinite(med), med, 0.0)
        X_tr = np.where(np.isnan(X_tr), med[None, :], X_tr)
    if hasattr(model, "steps"):
        model.fit(X_tr, y_tr, logisticregression__sample_weight=w)
    else:
        model.fit(X_tr, y_tr, sample_weight=w)
    return model, med


def predict_model(model_and_med, X: np.ndarray, ok: np.ndarray) -> np.ndarray:
    model, med = model_and_med
    pred = np.full(len(ok), ABSTAIN, dtype=object)
    if ok.any():
        X_ok = X[ok]
        if med is not None and np.isnan(X_ok).any():
            X_ok = np.where(np.isnan(X_ok), med[None, :], X_ok)
        pred[ok] = model.predict(X_ok)
    return pred


def macro6(y: np.ndarray, pred: np.ndarray) -> float:
    present = [t for t in SCORED if np.any(y == t)]
    return float(f1_score(y, pred, labels=present, average="macro", zero_division=0))


def matrix_from_list(feats: list) -> tuple[np.ndarray, np.ndarray]:
    ok = np.array([f is not None for f in feats], dtype=bool)
    width = len(next(f for f in feats if f is not None))
    X = np.array([f if f is not None else [np.nan] * width for f in feats], dtype=np.float64)
    return X, ok


def cv_score(name: str, X: np.ndarray, ok: np.ndarray, y: np.ndarray, folds) -> float:
    pred = np.full(len(y), ABSTAIN, dtype=object)
    for tr, te in folds:
        tr_ok = tr[ok[tr]]
        m = fit_model(name, X[tr_ok], y[tr_ok])
        pred[te] = predict_model(m, X[te], ok[te])
    return macro6(y, pred)


def bootstrap_all(y: np.ndarray, preds: dict[str, np.ndarray], sessions: np.ndarray, rng: np.random.Generator):
    names = np.unique(sessions)
    index = {s: np.flatnonzero(sessions == s) for s in names}
    out = {k: [] for k in preds}
    diffs = [
        ("whistle_minus_wb", "whistle", "wb_masked_w1.0"),
        ("whistle_minus_low", "whistle", "low_noise"),
        ("whistle_minus_mask", "whistle", "mask_only_w1.0"),
        ("whistle_minus_p25", "whistle", "wb_masked_p25"),
        ("whistle_minus_filled", "whistle", "wb_masked_filled"),
        ("wb_minus_low", "wb_masked_w1.0", "low_noise"),
        ("wb_minus_mask", "wb_masked_w1.0", "mask_only_w1.0"),
        ("plus_minus_wb", "wb_plus_mask", "wb_masked_w1.0"),
    ]
    for dname, _, _ in diffs:
        out[dname] = []
    for _ in range(N_BOOT):
        idx = np.concatenate([index[s] for s in rng.choice(names, len(names))])
        vals = {k: macro6(y[idx], p[idx]) for k, p in preds.items()}
        for k, v in vals.items():
            out[k].append(v)
        for dname, a, b in diffs:
            out[dname].append(vals[a] - vals[b])
    return {k: (float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))) for k, v in out.items()}


# ---------- Part B functions (matching H8 + subtype turnover) ----------

def contour_h8(track, thr: float) -> np.ndarray | None:
    t, hz, conf = track
    keep = (conf >= thr) & np.isfinite(hz) & (hz > 0)
    if keep.sum() < MIN_FRAMES_B:
        return None
    tk = t[keep]
    st = 12.0 * np.log2(hz[keep] / 1000.0)
    grid = np.linspace(tk[0], tk[-1], N_POINTS_B)
    return np.interp(grid, tk, st)


def contours_h8(labels: pd.DataFrame, tracks: dict, thr: float) -> tuple[np.ndarray, np.ndarray]:
    out = np.full((len(labels), N_POINTS_B), np.nan, dtype=np.float64)
    ok = np.zeros(len(labels), dtype=bool)
    for r, (split, idx) in enumerate(zip(labels["split"], labels["index"])):
        tr = tracks.get((split, int(idx)))
        c = None if tr is None else contour_h8(tr, thr)
        if c is not None:
            out[r] = c
            ok[r] = True
    return out, ok


def dtw_band(a: np.ndarray, b: np.ndarray, band: int = BAND_B) -> np.ndarray:
    p, n = a.shape
    inf = np.inf
    prev_d = np.full((n + 1, p), inf)
    prev_l = np.zeros((n + 1, p))
    prev_d[0] = 0.0
    for i in range(1, n + 1):
        cur_d = np.full((n + 1, p), inf)
        cur_l = np.zeros((n + 1, p))
        for j in range(max(1, i - band), min(n, i + band) + 1):
            c = np.abs(a[:, i - 1] - b[:, j - 1])
            best_d, best_l = prev_d[j - 1], prev_l[j - 1]
            up = prev_d[j] < best_d
            best_d = np.where(up, prev_d[j], best_d)
            best_l = np.where(up, prev_l[j], best_l)
            left = cur_d[j - 1] < best_d
            best_d = np.where(left, cur_d[j - 1], best_d)
            best_l = np.where(left, cur_l[j - 1], best_l)
            cur_d[j] = c + best_d
            cur_l[j] = best_l + 1
        prev_d, prev_l = cur_d, cur_l
    return prev_d[n] / prev_l[n]


def pair_matrix(x: np.ndarray, chunk: int = 100_000) -> np.ndarray:
    n = len(x)
    out = np.zeros((n, n), dtype=np.float64)
    iu, ju = np.triu_indices(n, k=1)
    for s in range(0, len(iu), chunk):
        i, j = iu[s:s + chunk], ju[s:s + chunk]
        d = dtw_band(x[i], x[j])
        out[i, j] = d
        out[j, i] = d
    return out


def spearman_fast(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 3:
        return np.nan
    rx, ry = rankdata(x), rankdata(y)
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    den = np.sqrt(float(np.dot(rx, rx)) * float(np.dot(ry, ry)))
    return float(np.dot(rx, ry) / den) if den > 0 else np.nan


def partial_spearman(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> float:
    if len(x) < 4:
        return np.nan
    rx, ry, rz = rankdata(x), rankdata(y), rankdata(z)
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    rz = rz - rz.mean()
    zz = float(np.dot(rz, rz))
    if zz > 0:
        rx = rx - (float(np.dot(rx, rz)) / zz) * rz
        ry = ry - (float(np.dot(ry, rz)) / zz) * rz
    den = np.sqrt(float(np.dot(rx, rx)) * float(np.dot(ry, ry)))
    return float(np.dot(rx, ry) / den) if den > 0 else np.nan


def gen_b(tag: str, name: str) -> np.random.Generator:
    return np.random.default_rng([SEED_B, zlib.crc32(f"{tag}:{name}".encode())])


def jsd_matrix(probs: np.ndarray) -> np.ndarray:
    n = len(probs)
    out = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        pi = probs[i]
        mi = pi > 0
        for j in range(i + 1, n):
            pj = probs[j]
            mj = pj > 0
            m = 0.5 * (pi + pj)
            d = 0.5 * (
                float(np.sum(pi[mi] * np.log2(pi[mi] / m[mi])))
                + float(np.sum(pj[mj] * np.log2(pj[mj] / m[mj])))
            )
            out[i, j] = out[j, i] = max(0.0, d)
    return out


def mantel_test(days: np.ndarray, dist: np.ndarray, rng: np.random.Generator, mask_pairs: np.ndarray | None = None):
    n = len(days)
    iu, ju = np.triu_indices(n, k=1)
    if mask_pairs is not None:
        iu, ju = iu[mask_pairs], ju[mask_pairs]
    dvals = dist[iu, ju]
    gap = np.abs(days[iu] - days[ju])
    keep = gap > 0
    if keep.sum() < 10:
        return dict(rho=np.nan, p=np.nan, p_day=np.nan, pairs=int(keep.sum()), same_day=int((~keep).sum()))
    rho = spearman_fast(gap[keep], dvals[keep])
    null = np.empty(N_PERM_B)
    for k in range(N_PERM_B):
        pd_ = rng.permutation(days)
        g = np.abs(pd_[iu] - pd_[ju])
        m = g > 0
        null[k] = spearman_fast(g[m], dvals[m]) if m.sum() >= 3 else np.nan
    p = float(np.mean(null >= rho))
    ud = np.unique(days)
    null_day = np.empty(N_PERM_B)
    for k in range(N_PERM_B):
        mp = dict(zip(ud, rng.permutation(ud)))
        pd_ = np.array([mp[d] for d in days])
        g = np.abs(pd_[iu] - pd_[ju])[keep]
        null_day[k] = spearman_fast(g, dvals[keep])
    p_day = float(np.mean(null_day >= rho))
    return dict(rho=rho, p=p, p_day=p_day, pairs=int(keep.sum()), same_day=int((~keep).sum()))


def partial_mantel_test(days: np.ndarray, dtw: np.ndarray, jsd: np.ndarray, rng: np.random.Generator):
    n = len(days)
    iu, ju = np.triu_indices(n, k=1)
    dvals = dtw[iu, ju]
    jvals = jsd[iu, ju]
    gap = np.abs(days[iu] - days[ju])
    keep = gap > 0
    rho_jsd_dtw = spearman_fast(jvals[keep], dvals[keep])
    rho = partial_spearman(gap[keep], dvals[keep], jvals[keep])
    null = np.empty(N_PERM_B)
    for k in range(N_PERM_B):
        pd_ = rng.permutation(days)
        g = np.abs(pd_[iu] - pd_[ju])
        m = g > 0
        null[k] = partial_spearman(g[m], dvals[m], jvals[m])
    p = float(np.mean(null >= rho))
    ud = np.unique(days)
    null_day = np.empty(N_PERM_B)
    for k in range(N_PERM_B):
        mp = dict(zip(ud, rng.permutation(ud)))
        pd_ = np.array([mp[d] for d in days])
        g = np.abs(pd_[iu] - pd_[ju])[keep]
        null_day[k] = partial_spearman(g, dvals[keep], jvals[keep])
    p_day = float(np.mean(null_day >= rho))
    return dict(rho=rho, p=p, p_day=p_day, rho_jsd_dtw=rho_jsd_dtw, pairs=int(keep.sum()))


def stratified_within_subtype_drift(kept_type: pd.DataFrame, contours: np.ndarray, name: str):
    """B2c: pair-weighted within-subtype drift across all subtypes with >= 5 qualifying sessions."""
    subtypes_info = []
    all_sessions = sorted(kept_type["name"].unique())
    sess_to_idx = {s: i for i, s in enumerate(all_sessions)}
    days_all = np.array([session_date_obj(s).toordinal() for s in all_sessions], dtype=np.int64)

    for st_val, g_st in kept_type.groupby("whistle_type", sort=True):
        units = []
        for sname, gs in g_st.groupby("name", sort=True):
            if len(gs) < MIN_PER_SESSION_B:
                continue
            rows = gs.index.to_numpy()
            units.append((sess_to_idx[sname], np.median(contours[rows], axis=0)))
        if len(units) < MIN_SESSIONS_SUBTYPE:
            continue
        sidx = np.array([u[0] for u in units], dtype=np.int64)
        if len(np.unique(days_all[sidx])) < 2:
            continue
        med = np.array([u[1] for u in units])
        dmat = pair_matrix(med)
        iu, ju = np.triu_indices(len(units), k=1)
        subtypes_info.append((int(st_val), len(g_st), sidx, iu, ju, dmat[iu, ju]))

    if not subtypes_info:
        return None

    def eval_strat(d_vec: np.ndarray):
        num = 0.0
        den = 0
        per_st = []
        for st_val, nw, sidx, iu, ju, dvals in subtypes_info:
            g = np.abs(d_vec[sidx[iu]] - d_vec[sidx[ju]])
            m = g > 0
            w = int(m.sum())
            if w >= 3:
                r = spearman_fast(g[m], dvals[m])
                if np.isfinite(r):
                    num += w * r
                    den += w
                    per_st.append((st_val, nw, len(sidx), w, r))
                else:
                    per_st.append((st_val, nw, len(sidx), w, np.nan))
            else:
                per_st.append((st_val, nw, len(sidx), w, np.nan))
        return (num / den if den > 0 else np.nan), den, per_st

    obs_rho, total_pairs, per_st_obs = eval_strat(days_all)
    rng = gen_b("strat", name)
    null_strat = np.empty(N_PERM_B)
    null_each = np.empty((len(subtypes_info), N_PERM_B))
    for k in range(N_PERM_B):
        pd_ = rng.permutation(days_all)
        r_s, _, pst = eval_strat(pd_)
        null_strat[k] = r_s
        for j, item in enumerate(pst):
            null_each[j, k] = item[4]
    p_strat = float(np.mean(null_strat >= obs_rho))

    # Day-block sensitivity
    ud = np.unique(days_all)
    null_day = np.empty(N_PERM_B)
    for k in range(N_PERM_B):
        mp = dict(zip(ud, rng.permutation(ud)))
        pd_ = np.array([mp[d] for d in days_all])
        null_day[k] = eval_strat(pd_)[0]
    p_day = float(np.mean(null_day >= obs_rho))

    per_st_out = []
    for j, (st_val, nw, ns, w, r) in enumerate(per_st_obs):
        pk = float(np.mean(null_each[j] >= r)) if np.isfinite(r) else np.nan
        per_st_out.append(dict(subtype=st_val, whistles=nw, sessions=ns, pairs=w, rho=r, p=pk))

    return dict(
        rho=obs_rho,
        p=p_strat,
        p_day=p_day,
        n_subtypes=len(subtypes_info),
        total_pairs=total_pairs,
        per_subtype=per_st_out,
    )


# ---------- Independent plain-Python-loop verification ----------

def independent_verification(
    root: Path,
    labels_a: pd.DataFrame,
    spec_feats: dict[str, np.ndarray],
    tracks: dict,
    yosefa_verify_ref: dict,
) -> None:
    """Independent plain-loop checks of split counts, masked STFT features, and JSD."""
    print("\n## Independent plain-Python-loop verification")

    # 1. Plain CSV split/session counts (no pandas)
    type_set = set(TYPES)
    counts = Counter()
    sess_by_per: dict[str, set[str]] = defaultdict(set)
    with (root / "labels.csv").open("r", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["label_name"] not in type_set:
                continue
            d = session_date_obj(row["name"])
            if d <= date(2020, 1, 31):
                per = "fit"
            elif d.year == 2020 and d.month == 2:
                per = "february"
            elif d.year == 2020 and d.month == 3:
                per = "march"
            else:
                continue
            counts[per] += 1
            sess_by_per[per].add(row["name"])
    for per in ("fit", "february", "march"):
        m = labels_a["period"].to_numpy() == per
        assert counts[per] == int(m.sum()), f"clip count mismatch for {per}"
        assert len(sess_by_per[per]) == int(labels_a.loc[m, "name"].nunique()), f"session mismatch for {per}"
    print(
        f"- Split counts (plain csv.DictReader): fit={counts['fit']}/{len(sess_by_per['fit'])}, "
        f"feb={counts['february']}/{len(sess_by_per['february'])}, "
        f"mar={counts['march']}/{len(sess_by_per['march'])} (EXACT MATCH)"
    )

    # 2. Plain nested-loop masked STFT check on 10 deterministic Fit clips
    fit_rows = np.flatnonzero(labels_a["period"].to_numpy() == "fit")
    spot_idx = fit_rows[::500][:10]
    max_diff_wb = 0.0
    max_diff_occ = 0.0
    hann = np.hanning(N_FFT)
    edges = [WB_LO + i * (WB_HI - WB_LO) / N_BANDS_WB for i in range(N_BANDS_WB + 1)]
    for ridx in spot_idx:
        row = labels_a.iloc[int(ridx)]
        x, sr = sf.read(root / row["file"], dtype="float64", always_2d=True)
        x = x.mean(axis=1)
        if len(x) < N_FFT:
            x = np.pad(x, (0, N_FFT - len(x)))
        n_frames = 1 + (len(x) - N_FFT) // HOP
        freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
        tr = tracks.get((row["split"], int(row["index"])))
        kept_pts = []
        if tr is not None:
            for ft, fhz, fconf in zip(*tr):
                if fconf >= MASK_CONF and math.isfinite(fhz) and fhz > 0:
                    kept_pts.append((float(ft), float(fhz)))
        lp_frames = []
        masked_frames = []
        for i in range(n_frames):
            t0 = (i * HOP) / sr
            t1 = (i * HOP + N_FFT) / sr
            seg = x[i * HOP:i * HOP + N_FFT] * hann
            pw = np.abs(np.fft.rfft(seg)) ** 2
            lp_frames.append([math.log10(float(p) + 1e-20) for p in pw])
            fvals = [fhz for ft, fhz in kept_pts if t0 <= ft <= t1]
            m_row = [False] * len(freqs)
            if fvals:
                fmin_v, fmax_v = min(fvals), max(fvals)
                for b_idx, fr in enumerate(freqs):
                    for h in (1.0, 2.0, 3.0):
                        if h * fmin_v - 1000.0 <= fr <= h * fmax_v + 1000.0:
                            m_row[b_idx] = True
                            break
            masked_frames.append(m_row)
        raw_vals = []
        occ_vals = []
        for b in range(N_BANDS_WB):
            lo, hi = edges[b], edges[b + 1]
            bin_ids = [bi for bi, fr in enumerate(freqs) if lo <= fr < hi]
            unmasked_lp = []
            n_tot = 0
            n_msk = 0
            for i in range(n_frames):
                for bi in bin_ids:
                    n_tot += 1
                    if masked_frames[i][bi]:
                        n_msk += 1
                    else:
                        unmasked_lp.append(lp_frames[i][bi])
            occ_vals.append(n_msk / n_tot)
            if unmasked_lp:
                unmasked_lp.sort()
                mid = len(unmasked_lp) // 2
                med = unmasked_lp[mid] if len(unmasked_lp) % 2 == 1 else 0.5 * (unmasked_lp[mid - 1] + unmasked_lp[mid])
                raw_vals.append(med)
            else:
                raw_vals.append(float("nan"))
        # Clean linear interpolation for any NaN band
        clean_vals, _, _ = _interp_missing_bands(np.array(raw_vals, dtype=np.float64))
        max_diff_wb = max(max_diff_wb, float(np.max(np.abs(clean_vals - spec_feats["wb_masked_w1.0"][ridx]))))
        max_diff_occ = max(max_diff_occ, float(np.max(np.abs(np.array(occ_vals) - spec_feats["mask_only_w1.0"][ridx]))))
    assert max_diff_wb < 1e-10, f"wb_masked_w1.0 plain-loop diff {max_diff_wb}"
    assert max_diff_occ < 1e-10, f"mask_only_w1.0 plain-loop diff {max_diff_occ}"
    print(
        f"- Masked STFT W=1.0 kHz spot-check (10 Fit clips, pure Python nested loops): "
        f"max |diff| wb={max_diff_wb:.2e}, mask_occ={max_diff_occ:.2e} (PASS)"
    )

    # 3. Plain-loop JSD verification on SW_Yosefa qualifying sessions
    by_sess = defaultdict(list)
    for row in yosefa_verify_ref["rows"]:
        by_sess[row[0]].append(row[1])
    q_sess = sorted(s for s, vals in by_sess.items() if len(vals) >= MIN_PER_SESSION_B)
    assert q_sess == yosefa_verify_ref["sessions"], "SW_Yosefa session list mismatch"
    subtypes = sorted({v for s in q_sess for v in by_sess[s]})
    probs = []
    days = []
    for s in q_sess:
        c = Counter(by_sess[s])
        tot = len(by_sess[s])
        probs.append([c[st] / tot for st in subtypes])
        days.append(session_date_obj(s).toordinal())
    max_jsd_diff = 0.0
    cross_pairs = 0
    ref_jsd = yosefa_verify_ref["jsd"]
    for i in range(len(q_sess)):
        for j in range(i + 1, len(q_sess)):
            d_val = 0.0
            for pi, pj in zip(probs[i], probs[j]):
                m = 0.5 * (pi + pj)
                if pi > 0:
                    d_val += 0.5 * pi * math.log2(pi / m)
                if pj > 0:
                    d_val += 0.5 * pj * math.log2(pj / m)
            d_val = max(0.0, d_val)
            max_jsd_diff = max(max_jsd_diff, abs(d_val - float(ref_jsd[i, j])))
            if days[i] != days[j]:
                cross_pairs += 1
    assert cross_pairs == yosefa_verify_ref["cross_pairs"], "SW_Yosefa cross-day pair count mismatch"
    assert max_jsd_diff < 1e-10, f"SW_Yosefa JSD diff {max_jsd_diff}"
    print(
        f"- SW_Yosefa subtype JSD (pure Python math.log2 loops): sessions={len(q_sess)}, "
        f"cross-day pairs={cross_pairs}, max |diff|={max_jsd_diff:.2e} (PASS)"
    )


# ---------- Main runner ----------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path, help="OpenWhistle S01 classification-unbalanced folder")
    args = ap.parse_args(argv)
    t0 = time.time()

    verify_checksums(args.root)

    # Load full labels and f0 tracks once
    labels_all = pd.read_csv(args.root / "labels.csv")
    labels_all = labels_all.sort_values(["split", "index"], kind="stable").reset_index(drop=True)
    f0 = pd.read_csv(
        args.root / "f0.csv",
        dtype={
            "split": str,
            "index": np.int64,
            "frame": np.int64,
            "f0_time": np.float64,
            "f0_hz": np.float64,
            "f0_conf": np.float64,
        },
    ).sort_values(["split", "index", "frame"], kind="stable")
    tracks = {
        (split, int(idx)): (g["f0_time"].to_numpy(), g["f0_hz"].to_numpy(), g["f0_conf"].to_numpy())
        for (split, idx), g in f0.groupby(["split", "index"], sort=False)
    }

    # =========================================================================
    # PART A: Within-Band Masked-f0 Conditions Control (T01)
    # =========================================================================
    print("\n" + "=" * 78)
    print("PART A · WITHIN-BAND MASKED-f0 CONDITIONS CONTROL (T01)")
    print("=" * 78)

    labels_a = labels_all[labels_all["label_name"].isin(TYPES)].copy()
    labels_a["date"] = labels_a["name"].map(session_timestamp)
    labels_a["period"] = labels_a["date"].map(period_of)
    labels_a = labels_a[labels_a["period"] != "other"].sort_values(["split", "index"], kind="stable").reset_index(drop=True)

    y = labels_a["label_name"].to_numpy()
    sessions = labels_a["name"].to_numpy()
    period = labels_a["period"].to_numpy()
    periods = ("fit", "february", "march")

    print(
        f"\nSignature whistles kept: {len(labels_a)} in {labels_a['name'].nunique()} sessions "
        f"({labels_a['date'].min().date()} to {labels_a['date'].max().date()})"
    )

    whistle_raw = {}
    for thr in THRESHOLDS:
        feats_w, kept_hz = [], []
        for row in labels_a.itertuples(index=False):
            tr = tracks.get((row.split, int(row.index)))
            out = None if tr is None else whistle_features(*tr, thr, row.duration)
            feats_w.append(None if out is None else out[0])
            kept_hz.append(np.array([]) if out is None else out[1])
        whistle_raw[thr] = (feats_w, kept_hz)

    spec_feats, ok_off, spec_diag = extract_spectral_features(args.root, labels_a, tracks)
    print(f"Audio sample rates observed across all 7,624 clips: {spec_diag['sample_rates']} Hz (Nyquist = {max(spec_diag['sample_rates'])/2000:.2f} kHz)")
    print("Note: Nyquist is 22.05 kHz, so no >22 kHz ultrasonic band exists in S01; hi_edge_19_22 (19-22 kHz) is used as upper-edge check.")

    print("\nMasking coverage in 3-22 kHz (mean masked TF-bin fraction) and fully-masked-band imputation counts:")
    print("| Mask config | Fit mean frac | Feb mean frac | Mar mean frac | Clips w/ >=1 full band (of 7,624) | Clips w/ ALL bands full |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for tag, fkey in (
        ("w0.5", "wb_masked_w0.5"),
        ("w1.0", "wb_masked_w1.0"),
        ("w1.5", "wb_masked_w1.5"),
        ("filled", "wb_masked_filled"),
    ):
        mf = spec_diag["mask_fracs"][tag]
        print(
            f"| {fkey} | {mf[period == 'fit'].mean():.3f} | {mf[period == 'february'].mean():.3f} "
            f"| {mf[period == 'march'].mean():.3f} | {spec_diag['any_full'].get(fkey, 0)} "
            f"| {spec_diag['all_full'].get(fkey, 0)} |"
        )
    print(
        f"hi_edge_19_22 (8 bands): clips w/ >=1 full band = {spec_diag['any_full'].get('hi_edge_19_22', 0)}, "
        f"clips w/ ALL 8 bands full = {spec_diag['all_full'].get('hi_edge_19_22', 0)}"
    )
    print(
        f"wb_off_frames abstentions (0 unmasked frames): "
        f"fit={int(np.sum(~ok_off & (period == 'fit')))}, "
        f"feb={int(np.sum(~ok_off & (period == 'february')))}, "
        f"mar={int(np.sum(~ok_off & (period == 'march')))}"
    )

    fit_idx = np.flatnonzero(period == "fit")
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED_A)
    folds = list(cv.split(fit_idx, y[fit_idx], sessions[fit_idx]))

    all_ones = np.ones(len(y), dtype=bool)
    feature_registry = [
        ("whistle thr=0.1", *matrix_from_list(whistle_raw[0.1][0]), 0.1),
        ("whistle thr=0.3", *matrix_from_list(whistle_raw[0.3][0]), 0.3),
        ("low_noise", spec_feats["low_noise"], all_ones, None),
        ("wb_masked_w1.0", spec_feats["wb_masked_w1.0"], all_ones, None),
        ("wb_masked_w0.5", spec_feats["wb_masked_w0.5"], all_ones, None),
        ("wb_masked_w1.5", spec_feats["wb_masked_w1.5"], all_ones, None),
        ("wb_masked_filled", spec_feats["wb_masked_filled"], all_ones, None),
        ("wb_masked_p25", spec_feats["wb_masked_p25"], all_ones, None),
        ("mask_only_w1.0", spec_feats["mask_only_w1.0"], all_ones, None),
        ("wb_plus_mask", spec_feats["wb_plus_mask"], all_ones, None),
        ("wb_off_frames", spec_feats["wb_off_frames"], ok_off, None),
        ("hi_edge_19_22", spec_feats["hi_edge_19_22"], all_ones, None),
    ]

    print("\nFit-period model selection (session-grouped 5-fold CV, 6-type macro-F1, abstentions wrong):")
    print("| Feature set | " + " | ".join(CANDIDATES) + " | Chosen |")
    print("| --- |" + " ---: |" * len(CANDIDATES) + " --- |")
    cv_scores = {}
    chosen_cfg = {}
    cand_names = list(CANDIDATES.keys())
    for fname, X, ok, _ in feature_registry:
        row_cells = []
        best_c = None
        best_s = -1.0
        for cname in cand_names:
            sc = cv_score(cname, X[fit_idx], ok[fit_idx], y[fit_idx], folds)
            cv_scores[(fname, cname)] = sc
            row_cells.append(f"{sc:.3f}")
            if sc > best_s:
                best_s = sc
                best_c = cname
        chosen_cfg[fname] = (best_c, best_s)
        print(f"| {fname} | " + " | ".join(row_cells) + f" | {best_c} ({best_s:.3f}) |")

    # Pick best whistle threshold (same tie-break as H5: earlier candidate)
    w_opts = [
        ("whistle thr=0.1", c, cv_scores[("whistle thr=0.1", c)]) for c in cand_names
    ] + [
        ("whistle thr=0.3", c, cv_scores[("whistle thr=0.3", c)]) for c in cand_names
    ]
    best_w_feat, best_w_cand, best_w_cv = max(
        w_opts, key=lambda item: (item[2], -w_opts.index(item))
    )
    print(f"\nChosen whistle model: {best_w_feat} / {best_w_cand} (Fit CV {best_w_cv:.3f})")

    # Refit each chosen model on full Fit period and predict once on all clips
    feat_map = {fname: (X, ok) for fname, X, ok, _ in feature_registry}
    model_order = [
        ("whistle", best_w_feat, best_w_cand),
        ("low_noise", "low_noise", chosen_cfg["low_noise"][0]),
        ("wb_masked_w1.0", "wb_masked_w1.0", chosen_cfg["wb_masked_w1.0"][0]),
        ("mask_only_w1.0", "mask_only_w1.0", chosen_cfg["mask_only_w1.0"][0]),
        ("wb_masked_w0.5", "wb_masked_w0.5", chosen_cfg["wb_masked_w0.5"][0]),
        ("wb_masked_w1.5", "wb_masked_w1.5", chosen_cfg["wb_masked_w1.5"][0]),
        ("wb_masked_filled", "wb_masked_filled", chosen_cfg["wb_masked_filled"][0]),
        ("wb_masked_p25", "wb_masked_p25", chosen_cfg["wb_masked_p25"][0]),
        ("wb_plus_mask", "wb_plus_mask", chosen_cfg["wb_plus_mask"][0]),
        ("wb_off_frames", "wb_off_frames", chosen_cfg["wb_off_frames"][0]),
        ("hi_edge_19_22", "hi_edge_19_22", chosen_cfg["hi_edge_19_22"][0]),
    ]
    preds = {}
    fit_cv_map = {"whistle": best_w_cv}
    for mkey, fkey, cname in model_order:
        X, ok = feat_map[fkey]
        tr_ok = fit_idx[ok[fit_idx]]
        fitted = fit_model(cname, X[tr_ok], y[tr_ok])
        preds[mkey] = predict_model(fitted, X, ok)
        if mkey != "whistle":
            fit_cv_map[mkey] = chosen_cfg[fkey][1]

    # Score February (secondary) and March (primary) with shared 2,000 session-bootstrap draws
    part_a_res = {}
    for per in ("february", "march"):
        m = period == per
        yy, ss = y[m], sessions[m]
        pp = {k: v[m] for k, v in preds.items()}
        sc = {k: macro6(yy, v) for k, v in pp.items()}
        ci = bootstrap_all(yy, pp, ss, np.random.default_rng(SEED_A))
        part_a_res[per] = (sc, ci, yy, pp, ss)

    print("\nPart A · Six-type macro-F1 across Fit CV, February 2020 (secondary), and March 2020 (primary, 95% session bootstrap):")
    print("| Model | Fit CV | Feb 2020 (95% CI) | Mar 2020 (95% CI) |")
    print("| --- | ---: | --- | --- |")
    for mkey, _, _ in model_order:
        f_sc, f_ci = part_a_res["february"][0][mkey], part_a_res["february"][1][mkey]
        m_sc, m_ci = part_a_res["march"][0][mkey], part_a_res["march"][1][mkey]
        print(
            f"| {mkey} | {fit_cv_map[mkey]:.3f} "
            f"| {f_sc:.3f} ({f_ci[0]:.3f} to {f_ci[1]:.3f}) "
            f"| {m_sc:.3f} ({m_ci[0]:.3f} to {m_ci[1]:.3f}) |"
        )

    print("\nPart A · Key pairwise differences (6-type macro-F1, 95% session bootstrap):")
    print("| Comparison | Feb 2020 diff (95% CI) | Mar 2020 diff (95% CI) |")
    print("| --- | --- | --- |")
    diff_specs = [
        ("whistle - wb_masked_w1.0", "whistle", "wb_masked_w1.0", "whistle_minus_wb"),
        ("whistle - low_noise", "whistle", "low_noise", "whistle_minus_low"),
        ("whistle - mask_only_w1.0", "whistle", "mask_only_w1.0", "whistle_minus_mask"),
        ("whistle - wb_masked_p25", "whistle", "wb_masked_p25", "whistle_minus_p25"),
        ("whistle - wb_masked_filled", "whistle", "wb_masked_filled", "whistle_minus_filled"),
        ("wb_masked_w1.0 - low_noise", "wb_masked_w1.0", "low_noise", "wb_minus_low"),
        ("wb_masked_w1.0 - mask_only_w1.0", "wb_masked_w1.0", "mask_only_w1.0", "wb_minus_mask"),
        ("wb_plus_mask - wb_masked_w1.0", "wb_plus_mask", "wb_masked_w1.0", "plus_minus_wb"),
    ]
    for label, a, b, dkey in diff_specs:
        fd = part_a_res["february"][0][a] - part_a_res["february"][0][b]
        fci = part_a_res["february"][1][dkey]
        md = part_a_res["march"][0][a] - part_a_res["march"][0][b]
        mci = part_a_res["march"][1][dkey]
        print(
            f"| {label} | {fd:+.3f} ({fci[0]:+.3f} to {fci[1]:+.3f}) "
            f"| {md:+.3f} ({mci[0]:+.3f} to {mci[1]:+.3f}) |"
        )

    # Non-abstaining sensitivity for whistle and wb_off_frames
    for per in ("february", "march"):
        _, _, yy, pp, _ = part_a_res[per]
        ok_w = pp["whistle"] != ABSTAIN
        ok_o = pp["wb_off_frames"] != ABSTAIN
        print(
            f"{per.capitalize()} abstentions dropped: "
            f"whistle ({int(np.sum(~ok_w))} dropped) = {macro6(yy[ok_w], pp['whistle'][ok_w]):.3f} "
            f"(wb_masked_w1.0 on same clips = {macro6(yy[ok_w], pp['wb_masked_w1.0'][ok_w]):.3f}); "
            f"wb_off_frames ({int(np.sum(~ok_o))} dropped) = {macro6(yy[ok_o], pp['wb_off_frames'][ok_o]):.3f}"
        )

    # Per-type March F1 for the 4 core models + p25 + filled
    print("\nPart A · Per-type March 2020 F1 (SW_Shy reported, excluded from 6-type macro-F1):")
    print("| Type | Mar n | whistle | low_noise | wb_masked_w1.0 | mask_only_w1.0 | wb_masked_filled | wb_masked_p25 |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    m_sc, m_ci, yy_m, pp_m, ss_m = part_a_res["march"]
    for t in TYPES:
        vals = [
            f"{f1_score(yy_m, pp_m[k], labels=[t], average='macro', zero_division=0):.3f}"
            for k in ("whistle", "low_noise", "wb_masked_w1.0", "mask_only_w1.0", "wb_masked_filled", "wb_masked_p25")
        ]
        print(f"| {t} | {int(np.sum(yy_m == t))} | " + " | ".join(vals) + " |")

    # March LOSO for whistle, wb_masked_w1.0, and their difference
    loso_rows = []
    for s in sorted(np.unique(ss_m)):
        ms = ss_m == s
        cw = int(np.sum(pp_m["whistle"][ms] == yy_m[ms]))
        cwb = int(np.sum(pp_m["wb_masked_w1.0"][ms] == yy_m[ms]))
        fw = macro6(yy_m[~ms], pp_m["whistle"][~ms])
        fwb = macro6(yy_m[~ms], pp_m["wb_masked_w1.0"][~ms])
        loso_rows.append((s, int(ms.sum()), cw, cwb, fw, fwb, fw - fwb))
    top_corr_sess = max(loso_rows, key=lambda r: (r[2], -loso_rows.index(r)))
    worst_diff_sess = min(loso_rows, key=lambda r: r[6])
    max_wb_sess = max(loso_rows, key=lambda r: r[5])
    move_top_w = abs(top_corr_sess[4] - m_sc["whistle"])
    min_loso_diff = worst_diff_sess[6]
    print(
        f"\nMarch LOSO summary (32 sessions): "
        f"whistle range {min(r[4] for r in loso_rows):.3f} to {max(r[4] for r in loso_rows):.3f}; "
        f"wb_masked_w1.0 range {min(r[5] for r in loso_rows):.3f} to {max(r[5] for r in loso_rows):.3f}; "
        f"(whistle - wb_masked_w1.0) range {min_loso_diff:.3f} to {max(r[6] for r in loso_rows):.3f}."
    )
    print(
        f"Top-correct session removed ({top_corr_sess[0]}, {top_corr_sess[2]}/{top_corr_sess[1]} whistle right): "
        f"whistle={top_corr_sess[4]:.3f} (moves {move_top_w:.3f}); "
        f"worst-diff session ({worst_diff_sess[0]}): diff={min_loso_diff:.3f}."
    )
    # Counterexample sessions where wb_masked_w1.0 beats or matches whistle
    wb_beats = [r for r in loso_rows if r[3] >= r[2] and r[1] >= 5]
    print(f"March counterexample sessions (>=5 whistles where wb_masked_w1.0 >= whistle correct): {len(wb_beats)}")
    for r in wb_beats[:10]:
        print(f"  - {r[0]}: n={r[1]}, whistle={r[2]}, wb_masked_w1.0={r[3]}")

    # Part A Pre-registered verdict & mechanistic leakage diagnosis
    diff_wb = m_sc["whistle"] - m_sc["wb_masked_w1.0"]
    diff_wb_lo = m_ci["whistle_minus_wb"][0]
    diff_mask = m_sc["whistle"] - m_sc["mask_only_w1.0"]
    diff_mask_lo = m_ci["whistle_minus_mask"][0]
    diff_p25 = m_sc["whistle"] - m_sc["wb_masked_p25"]
    diff_fill = m_sc["whistle"] - m_sc["wb_masked_filled"]

    w_drop = m_sc["wb_masked_w0.5"] - m_sc["wb_masked_w1.5"]
    p25_drop = m_sc["wb_masked_w1.0"] - m_sc["wb_masked_p25"]
    fill_drop = m_sc["wb_masked_w1.0"] - m_sc["wb_masked_filled"]
    wb_over_low = m_sc["wb_masked_w1.0"] - m_sc["low_noise"]

    part_a_supported = (
        diff_wb >= 0.25
        and diff_wb_lo >= 0.15
        and diff_mask > 0.0
        and diff_mask_lo > 0.0
        and diff_p25 >= 0.25
        and diff_fill >= 0.25
        and min_loso_diff >= 0.20
        and move_top_w < 0.05
    )
    part_a_refuted = (
        (diff_wb < 0.10 or diff_wb_lo <= 0.0)
        and w_drop < 0.05
        and p25_drop < 0.05
    )
    verdict_a = "supported" if part_a_supported else "refuted" if part_a_refuted else "inconclusive"

    if wb_over_low <= 0.05:
        mech_a = "within-band masked score sits within 0.05 of low-band noise (minimal within-band background or residual signal)"
    elif (
        (m_sc["wb_masked_w0.5"] > m_sc["wb_masked_w1.0"] > m_sc["wb_masked_w1.5"] and w_drop >= 0.03)
        or p25_drop >= 0.05
        or fill_drop >= 0.05
    ):
        mech_a = (
            f"residual whistle/harmonic leakage signature (wb exceeds low_noise by {wb_over_low:+.3f}, "
            f"but width 0.5->1.5 drops {w_drop:+.3f}, filled drops {fill_drop:+.3f}, p25 drops {p25_drop:+.3f}, "
            f"hi_edge_19_22={m_sc['hi_edge_19_22']:.3f})"
        )
    elif (
        abs(w_drop) < 0.03
        and (m_sc["wb_masked_p25"] - m_sc["low_noise"]) > 0.05
        and (m_sc["wb_masked_filled"] - m_sc["low_noise"]) > 0.05
        and (m_sc["hi_edge_19_22"] - m_sc["low_noise"]) > 0.05
    ):
        mech_a = (
            f"genuine within-band conditions signature (wb exceeds low_noise by {wb_over_low:+.3f}, "
            f"flat across width 0.5->1.5 delta={w_drop:+.3f}, persists at p25={m_sc['wb_masked_p25']:.3f}, "
            f"filled={m_sc['wb_masked_filled']:.3f}, hi_edge_19_22={m_sc['hi_edge_19_22']:.3f})"
        )
    else:
        mech_a = (
            f"mixed/partial residual + background signature (wb-low={wb_over_low:+.3f}, "
            f"w0.5->1.5={w_drop:+.3f}, filled drop={fill_drop:+.3f}, p25 drop={p25_drop:+.3f}, "
            f"hi_edge_19_22={m_sc['hi_edge_19_22']:.3f})"
        )

    print(
        f"\nPart A summary: March whistle={m_sc['whistle']:.3f}, wb_masked_w1.0={m_sc['wb_masked_w1.0']:.3f}, "
        f"diff={diff_wb:+.3f} (95% CI {diff_wb_lo:+.3f} to {m_ci['whistle_minus_wb'][1]:+.3f}); "
        f"mask_only_w1.0={m_sc['mask_only_w1.0']:.3f} (whistle-mask={diff_mask:+.3f}, CI lo={diff_mask_lo:+.3f}); "
        f"wb_masked_p25={m_sc['wb_masked_p25']:.3f}; wb_masked_filled={m_sc['wb_masked_filled']:.3f}."
    )
    print(f"Part A mechanism diagnostic: {mech_a}")
    print(f"plan verdict (Part A): {verdict_a}")

    # =========================================================================
    # PART B: Subtype-Mix Turnover Test (NEW-signature-drift / H8)
    # =========================================================================
    print("\n" + "=" * 78)
    print("PART B · SUBTYPE-MIX TURNOVER TEST (NEW-signature-drift / H8)")
    print("=" * 78)

    c_b, ok_b = contours_h8(labels_all, tracks, thr=0.1)
    labels_all["ok_b"] = ok_b

    b_results = {}
    yosefa_verify_ref = None

    print("\nPart B1 · Subtype-mix turnover vs session calendar date (Mantel JSD, 2,000 date permutations):")
    print("| Type | Kept whistles | Subtypes | Qual sessions | Cross-day pairs | JSD rho | JSD p | JSD p (day) | All-whistles JSD rho (p) | Max |subtype-date rho| (perm p) |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |")

    per_subtype_lines = []
    monthly_lines = []

    for name in TESTED_B + [EXTRA_B]:
        typ = labels_all[labels_all["label_name"] == name]
        kept = typ[typ["ok_b"]]
        # Qualifying sessions matching H8 pooled secondary (>= 3 kept whistles)
        sess_names, days_list, med_list, prob_list, raw_counts = [], [], [], [], []
        subtypes_obs = sorted(kept["whistle_type"].unique())
        st_to_col = {st: i for i, st in enumerate(subtypes_obs)}
        for sname, gs in kept.groupby("name", sort=True):
            if len(gs) < MIN_PER_SESSION_B:
                continue
            rows = gs.index.to_numpy()
            sess_names.append(sname)
            days_list.append(session_date_obj(sname).toordinal())
            med_list.append(np.median(c_b[rows], axis=0))
            cnt = np.zeros(len(subtypes_obs), dtype=np.float64)
            for st_val, n_st in gs["whistle_type"].value_counts().items():
                cnt[st_to_col[st_val]] = float(n_st)
            prob_list.append(cnt / cnt.sum())
            raw_counts.append(cnt)

        if name == EXTRA_B and len(sess_names) < MIN_SESSIONS_SUBTYPE:
            print(f"| {name} | {len(kept)} | {len(subtypes_obs)} | {len(sess_names)} | - | not scored (<{MIN_SESSIONS_SUBTYPE} sessions) | | | | |")
            continue

        days = np.array(days_list, dtype=np.int64)
        meds = np.array(med_list, dtype=np.float64)
        probs = np.array(prob_list, dtype=np.float64)
        jsd = jsd_matrix(probs)
        dtw = pair_matrix(meds)

        if name == "SW_Yosefa":
            iu_y, ju_y = np.triu_indices(len(days), k=1)
            yosefa_verify_ref = dict(
                rows=list(zip(kept["name"].tolist(), kept["whistle_type"].tolist())),
                sessions=sess_names,
                jsd=jsd,
                cross_pairs=int(np.sum(days[iu_y] != days[ju_y])),
            )

        # Mantel JSD vs day gap
        res_jsd = mantel_test(days, jsd, gen_b("jsd", name))

        # Sensitivity: ALL whistles before f0 abstention (>= 3 whistles/session)
        s_all, d_all, p_all = [], [], []
        st_all = sorted(typ["whistle_type"].unique())
        st_all_col = {st: i for i, st in enumerate(st_all)}
        for sname, gs in typ.groupby("name", sort=True):
            if len(gs) < MIN_PER_SESSION_B:
                continue
            s_all.append(sname)
            d_all.append(session_date_obj(sname).toordinal())
            cnt = np.zeros(len(st_all), dtype=np.float64)
            for st_val, n_st in gs["whistle_type"].value_counts().items():
                cnt[st_all_col[st_val]] = float(n_st)
            p_all.append(cnt / cnt.sum())
        res_jsd_all = mantel_test(np.array(d_all, dtype=np.int64), jsd_matrix(np.array(p_all)), gen_b("jsd_all", name))

        # Per-subtype date Spearman (subtypes with >= 10 kept whistles across qualifying sessions)
        tot_by_st = np.sum(np.array(raw_counts), axis=0)
        elig_cols = [i for i, tot in enumerate(tot_by_st) if tot >= 10]
        rng_st = gen_b("st_date", name)
        obs_st_rhos = [spearman_fast(days, probs[:, col]) for col in elig_cols]
        max_abs_obs = max((abs(r) for r in obs_st_rhos if np.isfinite(r)), default=np.nan)
        null_st = np.empty((len(elig_cols), N_PERM_B))
        null_max = np.empty(N_PERM_B)
        for k in range(N_PERM_B):
            pd_ = rng_st.permutation(days)
            rk = [spearman_fast(pd_, probs[:, col]) for col in elig_cols]
            null_st[:, k] = rk
            null_max[k] = max((abs(r) for r in rk if np.isfinite(r)), default=0.0)
        p_max_st = float(np.mean(null_max >= max_abs_obs)) if np.isfinite(max_abs_obs) else np.nan
        for idx_c, col in enumerate(elig_cols):
            r = obs_st_rhos[idx_c]
            p2 = float(np.mean(np.abs(null_st[idx_c]) >= abs(r)))
            per_subtype_lines.append((name, int(subtypes_obs[col]), int(tot_by_st[col]), float(probs[:, col].mean()), r, p2))

        # Descriptive month-by-month contingency table (Nov/Dec, Jan, Feb, Mar)
        kept_dates = kept["name"].map(session_date_obj)
        ym = kept_dates.map(lambda d: "Nov-Dec" if d.year == 2019 else f"{d.year}-{d.month:02d}")
        ct = pd.crosstab(ym, kept["whistle_type"])
        chi2_p = float(chi2_contingency(ct)[1]) if ct.shape[0] >= 2 and ct.shape[1] >= 2 else np.nan
        dom_st = int(subtypes_obs[int(np.argmax(tot_by_st))])
        dom_shares = {}
        for mlabel in ("Nov-Dec", "2020-01", "2020-02", "2020-03"):
            if mlabel in ct.index and ct.loc[mlabel].sum() > 0:
                dom_shares[mlabel] = f"{ct.loc[mlabel, dom_st] / ct.loc[mlabel].sum():.2f} ({int(ct.loc[mlabel].sum())})"
            else:
                dom_shares[mlabel] = "-"
        monthly_lines.append((name, dom_st, dom_shares, chi2_p))

        # Part B2: H8 pooled replication + 3 subtype controls
        res_pooled = mantel_test(days, dtw, gen_b("pooled", name))
        iu, ju = np.triu_indices(len(days), k=1)
        j_upper = jsd[iu, ju]
        res_m10 = mantel_test(days, dtw, gen_b("match10", name), mask_pairs=(j_upper <= 0.10))
        res_m00 = mantel_test(days, dtw, gen_b("match00", name), mask_pairs=(j_upper <= 1e-12))
        res_m25 = mantel_test(days, dtw, gen_b("match25", name), mask_pairs=(j_upper <= 0.25))
        res_part = partial_mantel_test(days, dtw, jsd, gen_b("partial", name))
        res_strat = stratified_within_subtype_drift(kept, c_b, name)

        b_results[name] = dict(
            jsd=res_jsd,
            jsd_all=res_jsd_all,
            pooled=res_pooled,
            match10=res_m10,
            match00=res_m00,
            match25=res_m25,
            partial=res_part,
            strat=res_strat,
            n_sess=len(sess_names),
            n_kept=len(kept),
            n_subtypes=len(subtypes_obs),
        )

        print(
            f"| {name} | {len(kept)} | {len(subtypes_obs)} | {len(sess_names)} | {res_jsd['pairs']} "
            f"| {res_jsd['rho']:.3f} | {res_jsd['p']:.4f} | {res_jsd['p_day']:.4f} "
            f"| {res_jsd_all['rho']:.3f} ({res_jsd_all['p']:.4f}) "
            f"| {fmt(max_abs_obs)} ({fmt(p_max_st, 4)}) |"
        )

    print("\nPart B2 · Subtype-controlled re-analysis of H8 pooled contour drift (2,000 date permutations):")
    print("| Type | H8 pooled rho (p) | rho(JSD, DTW) | B2b Partial rho\\|JSD (p, p_day) | B2a JSD<=0.10 rho (p, pairs) | B2c Stratified rho (p, p_day, k/pairs) |")
    print("| --- | --- | ---: | --- | --- | --- |")
    for name in TESTED_B:
        r = b_results[name]
        st = r["strat"]
        st_str = (
            f"{st['rho']:.3f} ({st['p']:.4f}, {st['p_day']:.4f}, {st['n_subtypes']} st/{st['total_pairs']}p)"
            if st is not None
            else "-"
        )
        m10 = r["match10"]
        m10_str = f"{fmt(m10['rho'])} ({fmt(m10['p'], 4)}, {m10['pairs']}p)"
        print(
            f"| {name} | {r['pooled']['rho']:.3f} ({r['pooled']['p']:.4f}) "
            f"| {r['partial']['rho_jsd_dtw']:.3f} "
            f"| {r['partial']['rho']:.3f} ({r['partial']['p']:.4f}, {r['partial']['p_day']:.4f}) "
            f"| {m10_str} | {st_str} |"
        )

    print("\nPart B2a sensitivity · Exact match (JSD=0) and JSD<=0.25 matched session pairs:")
    print("| Type | JSD=0 rho (p, pairs) | JSD<=0.25 rho (p, pairs) |")
    print("| --- | --- | --- |")
    for name in TESTED_B:
        m0 = b_results[name]["match00"]
        m25 = b_results[name]["match25"]
        print(
            f"| {name} | {fmt(m0['rho'])} ({fmt(m0['p'], 4)}, {m0['pairs']}p) "
            f"| {fmt(m25['rho'])} ({fmt(m25['p'], 4)}, {m25['pairs']}p) |"
        )

    print("\nPart B2c detail · Per-subtype within-subtype contour drift (subtypes with >= 5 qualifying sessions):")
    print("| Type | Subtype | Kept whistles | Sessions | Pairs | Spearman rho | p (joint date perm) |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in TESTED_B:
        st = b_results[name]["strat"]
        if st is None:
            continue
        for item in st["per_subtype"]:
            print(
                f"| {name} | {item['subtype']} | {item['whistles']} | {item['sessions']} | {item['pairs']} "
                f"| {fmt(item['rho'])} | {fmt(item['p'], 4)} |"
            )

    print("\nPart B1 detail · Per-subtype session-share vs calendar-date Spearman (subtypes with >= 10 kept whistles; showing |rho| >= 0.15 or p < 0.10):")
    print("| Type | Subtype | Whistles | Mean share | Date rho | Two-sided perm p |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for name, st_val, nw, msh, rho, p2 in per_subtype_lines:
        if abs(rho) >= 0.15 or p2 < 0.10:
            print(f"| {name} | {st_val} | {nw} | {msh:.3f} | {rho:+.3f} | {p2:.4f} |")

    print("\nPart B1 descriptive · Dominant-subtype share by month (and descriptive whistle-level chi-square p across months):")
    print("| Type | Dom subtype | Nov-Dec | 2020-01 | 2020-02 | 2020-03 | Descriptive chi2 p |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, dom_st, dsh, cp in monthly_lines:
        print(
            f"| {name} | {dom_st} | {dsh['Nov-Dec']} | {dsh['2020-01']} | {dsh['2020-02']} | {dsh['2020-03']} | {fmt(cp, 4)} |"
        )

    # Part B Pre-registered verdict (SW_Luna and SW_Yosefa)
    targets = ("SW_Luna", "SW_Yosefa")
    jsd_sig = {t: (b_results[t]["jsd"]["rho"] > 0 and b_results[t]["jsd"]["p"] < ALPHA) for t in targets}
    part_elim = {}
    strat_elim = {}
    part_retains = {}
    strat_sig = {}
    for t in targets:
        r_pool = b_results[t]["pooled"]["rho"]
        r_part, p_part = b_results[t]["partial"]["rho"], b_results[t]["partial"]["p"]
        st = b_results[t]["strat"]
        r_strat = st["rho"] if st is not None else np.nan
        p_strat = st["p"] if st is not None else np.nan
        part_elim[t] = (p_part >= ALPHA) or (r_part <= 0.5 * r_pool)
        strat_elim[t] = (p_strat >= ALPHA) or (r_strat <= 0.5 * r_pool)
        part_retains[t] = (r_part > 0.5 * r_pool) and (p_part < ALPHA)
        strat_sig[t] = (r_strat > 0) and (p_strat < ALPHA)

    part_b_supported = all(jsd_sig[t] and part_elim[t] and strat_elim[t] for t in targets)
    part_b_refuted = (
        any((not jsd_sig[t]) and part_retains[t] for t in targets)
        or all(strat_sig[t] for t in targets)
    )
    verdict_b = "supported" if part_b_supported else "refuted" if part_b_refuted else "inconclusive"

    print("\nPart B summary for H8 pooled-drift types (SW_Luna, SW_Yosefa):")
    for t in targets:
        r = b_results[t]
        print(
            f"- {t}: pooled rho={r['pooled']['rho']:.3f} (p={r['pooled']['p']:.4f}); "
            f"JSD rho={r['jsd']['rho']:.3f} (p={r['jsd']['p']:.4f}); "
            f"rho(JSD,DTW)={r['partial']['rho_jsd_dtw']:.3f}; "
            f"partial rho|JSD={r['partial']['rho']:.3f} (p={r['partial']['p']:.4f}); "
            f"stratified rho={r['strat']['rho']:.3f} (p={r['strat']['p']:.4f})"
        )
    print(f"plan verdict (Part B): {verdict_b}")

    # Independent plain-Python-loop verification
    independent_verification(args.root, labels_a, spec_feats, tracks, yosefa_verify_ref)

    print(f"\nRuntime {time.time() - t0:.1f} s")
    print(f"plan verdict: Part A {verdict_a}; Part B {verdict_b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
