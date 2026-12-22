"""H12 (T05): lagoon-to-wild whistle detector transfer (plan: h12-wild-transfer-plan.md).

Trains scale-, tilt-, and pitch-location-invariant tonal whistle detectors
strictly on OpenWhistle Detection-Finetuning (S01) train/validation splits,
alongside simple 3-22 kHz band-energy baselines thresholded on the same
OpenWhistle validation split, and scores the frozen models once on OpenWhistle
test and on all six DCLDE 2011 bottlenose evaluation recordings (S02).

Needs numpy, pandas, scipy, scikit-learn, and soundfile. Deterministic (single-
threaded, seed 20261222).

Usage:
    python3 -I experiments/h12_wild_transfer.py "$D/S01/detection" "$D/S02"
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
import time
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf
from scipy.ndimage import median_filter
from scipy.signal import resample_poly
from scipy.signal.windows import hann
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=FutureWarning, module=r"sklearn\.linear_model\._logistic")

# Import local dclde_ann reader safely regardless of -I flag
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dclde_ann import read_ann  # noqa: E402

SEED = 20261222
TARGET_SR = 96_000
WIN_SEC = 0.500
HOP_SEC = 0.250
WIN_SAMPLES = int(round(TARGET_SR * WIN_SEC))  # 48,000
HOP_SAMPLES = int(round(TARGET_SR * HOP_SEC))  # 24,000

N_FFT = 1024
STFT_HOP = 256
F_LOW = 3000.0
F_HIGH = 22000.0
FULL_LOW = 500.0
MIN_OVERLAP_SEC = 0.050
MIN_CONTOUR_DUR_SEC = 0.050
MAX_DF_BINS = 4
RIDGE_TAUS = (4.0, 6.0, 8.0, 10.0, 12.0)
PTF_TAUS = (6.0, 8.0)

EXPECTED_S01_LABELS_SHA = "e86b0165c8ef9a415af18d2feb1ed6ee7af428f8c572a7545699fb308d178a11"
EXPECTED_S02_ANN_MANIFEST_SHA = "0cc292fac087552171ba0166775f6d4746ea8dd504e25edd086737a79357996b"
EXPECTED_S02_WAV_MANIFEST_SHA = "66128a25c82c9377a2c6a9d970b8194942525047c82d02c4017604809a2dc852"

OPEN_CHOICES = [
    "STFT uses a periodic 1,024-sample Hann window (sym=False), 256-sample hop, no zero padding (184 frames per 0.5 s window); bins 32..234 (3,000.0 to 21,937.5 Hz) form the 3-22 kHz band and bins 6..512 (562.5 to 48,000.0 Hz) form the full band for B3.",
    "Per-window RMS normalization removes the DC mean first; windows with std <= 1e-12 abstain (scored negative with probability 0.0 and baseline score -1e9).",
    "Continuous ridge runs require consecutive frames >= tau with |df| <= 4 bins; active_frac counts frames participating in at least one linked pair; a single isolated frame >= tau has longest_run = 1 frame.",
    "Spectral flatness is computed on W = 10^(clip(R, -100, 100) / 10); excess kurtosis is Fisher kurtosis (fourth central moment / var^2 - 3) of R along frequency per frame.",
    "Recall at fixed FPR = 0.10 (and matched-FPR recall) uses the conservative step maximum TPR with fpr <= target from sklearn.metrics.roc_curve (no linear interpolation across ties).",
    "Merged predicted events merge consecutive positive windows whenever next_start <= current_end; ground-truth merged intervals union overlapping qualifying contours (in-band 3-22 kHz duration >= 50 ms) whenever next_start <= current_end.",
    "Non-overlapping 0.5 s window sensitivity uses even-indexed windows (0, 2, 4, ...) from the same 0.25 s-hop stream.",
]

# Precompute frequency bins and Hann window
_HANN = hann(N_FFT, sym=False).astype(np.float64)
_FREQS = np.fft.rfftfreq(N_FFT, d=1.0 / TARGET_SR)
_BAND_IDX = np.where((_FREQS >= F_LOW) & (_FREQS <= F_HIGH))[0]
_FULL_IDX = np.where(_FREQS >= FULL_LOW)[0]
_BAND_START, _BAND_END = int(_BAND_IDX[0]), int(_BAND_IDX[-1]) + 1
_FULL_START, _FULL_END = int(_FULL_IDX[0]), int(_FULL_IDX[-1]) + 1
_N_FRAMES = 1 + (WIN_SAMPLES - N_FFT) // STFT_HOP  # 184
_FRAME_OFFSETS = np.arange(_N_FRAMES, dtype=np.int64) * STFT_HOP

FEATURE_NAMES = [
    "r_max_p50", "r_max_p75", "r_max_p90", "r_max_p95", "r_max_p99", "r_max_max",
    "r_max_p95_minus_p25", "r_max_p99_minus_p50",
    "ptf_max_p90", "ptf_max_p95", "ptf_max_p99", "ptf_max_max",
    "r_run_4db", "r_act_4db", "r_run_6db", "r_act_6db",
    "r_run_8db", "r_act_8db", "r_run_10db", "r_act_10db",
    "r_run_12db", "r_act_12db",
    "ptf_run_6db", "ptf_act_6db", "ptf_run_8db", "ptf_act_8db",
    "r_pix_6db", "r_pix_10db",
    "top25_coherent_frac", "top25_median_abs_df",
    "run6_freq_span", "run6_mean_abs_df",
    "flatness_p05", "flatness_p15", "kurtosis_p90", "kurtosis_p95",
    "click_drop_db", "narrowband_ratio_db",
]
assert len(FEATURE_NAMES) == 38


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ridge_stats(vals: np.ndarray, idx: np.ndarray, tau: float, max_df: int = MAX_DF_BINS) -> tuple[float, float, int, int]:
    t_len = len(vals)
    mask = vals >= tau
    if not np.any(mask):
        return 0.0, 0.0, 0, -1
    links = mask[:-1] & mask[1:] & (np.abs(idx[1:] - idx[:-1]) <= max_df)
    active = np.zeros(t_len, dtype=bool)
    active[:-1] |= links
    active[1:] |= links
    active_frac = float(np.mean(active))
    if not np.any(links):
        first = int(np.argmax(mask))
        return 1.0 / t_len, active_frac, first, first
    best_len = 0
    best_s = 0
    best_e = 0
    cur_len = 0
    cur_s = 0
    for i, ok in enumerate(links):
        if ok:
            if cur_len == 0:
                cur_s = i
            cur_len += 1
            if cur_len > best_len:
                best_len = cur_len
                best_s = cur_s
                best_e = i + 1
        else:
            cur_len = 0
    return float(best_len + 1) / t_len, active_frac, best_s, best_e


def extract_window_features(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, bool, dict[str, float]]:
    """Return (38-feature vector, 3 baseline scores [B1, B2, B3], abstained, diag)."""
    if len(x) != WIN_SAMPLES:
        raise ValueError(f"Expected {WIN_SAMPLES} samples, got {len(x)}")
    x = np.asarray(x, dtype=np.float64)
    x = x - np.mean(x)
    rms = float(np.sqrt(np.mean(x * x)))
    if rms <= 1e-12:
        return (
            np.zeros(len(FEATURE_NAMES), dtype=np.float64),
            np.array([-1e9, -1e9, -1e9], dtype=np.float64),
            True,
            {"peak_khz": 0.0, "r_max_p95": 0.0, "run6_ms": 0.0, "click_drop_db": 0.0},
        )
    x = x / (rms + 1e-12)

    # Strided framing (184, 1024)
    stride = x.strides[0]
    frames = np.lib.stride_tricks.as_strided(
        x, shape=(_N_FRAMES, N_FFT), strides=(STFT_HOP * stride, stride)
    )
    spec = np.fft.rfft(frames * _HANN[None, :], axis=1)
    power_full = (spec.real * spec.real + spec.imag * spec.imag).T  # (513, 184)
    power_band = power_full[_BAND_START:_BAND_END, :]  # (203, 184)
    s_db = 10.0 * np.log10(power_band + 1e-20)

    # Baselines
    b1 = float(np.percentile(s_db, 99.5) - np.median(s_db))
    e_band_t = np.sum(power_band, axis=0)
    e_db_t = 10.0 * np.log10(e_band_t + 1e-20)
    b2 = float(np.percentile(e_db_t, 95.0) - np.median(e_db_t))
    e_full_total = float(np.sum(power_full[_FULL_START:_FULL_END, :]))
    e_band_total = float(np.sum(e_band_t))
    b3 = float(10.0 * np.log10((e_band_total + 1e-20) / (e_full_total + 1e-20)))

    # Scale- and tilt-invariant prominence maps
    p_freq = s_db - median_filter(s_db, size=(33, 1), mode="nearest")
    r_map = median_filter(p_freq, size=(1, 5), mode="nearest")
    p_tf = r_map - np.median(r_map, axis=1, keepdims=True)

    r_max = np.max(r_map, axis=0)
    f_idx = np.argmax(r_map, axis=0)
    ptf_max = np.max(p_tf, axis=0)
    ptf_idx = np.argmax(p_tf, axis=0)

    r_q = np.percentile(r_max, [25.0, 50.0, 75.0, 90.0, 95.0, 99.0])
    r_max_val = float(np.max(r_max))
    ptf_q = np.percentile(ptf_max, [90.0, 95.0, 99.0])
    ptf_max_val = float(np.max(ptf_max))

    feats: list[float] = [
        float(r_q[1]), float(r_q[2]), float(r_q[3]), float(r_q[4]), float(r_q[5]), r_max_val,
        float(r_q[4] - r_q[0]), float(r_q[5] - r_q[1]),
        float(ptf_q[0]), float(ptf_q[1]), float(ptf_q[2]), ptf_max_val,
    ]

    run6_s, run6_e = 0, -1
    run6_frac = 0.0
    for tau in RIDGE_TAUS:
        run_f, act_f, s_i, e_i = _ridge_stats(r_max, f_idx, tau)
        feats.extend([run_f, act_f])
        if tau == 6.0:
            run6_s, run6_e = s_i, e_i
            run6_frac = run_f

    for tau in PTF_TAUS:
        run_f, act_f, _, _ = _ridge_stats(ptf_max, ptf_idx, tau)
        feats.extend([run_f, act_f])

    feats.append(float(np.mean(r_map >= 6.0)))
    feats.append(float(np.mean(r_map >= 10.0)))

    # Ridge coherence & modulation
    top25 = r_max >= r_q[2]
    adj_top = top25[:-1] & top25[1:]
    if np.any(adj_top):
        dfs = np.abs(f_idx[1:][adj_top] - f_idx[:-1][adj_top])
        coherent_frac = float(np.mean(dfs <= MAX_DF_BINS))
        med_abs_df = float(np.median(dfs))
    else:
        coherent_frac = 0.0
        med_abs_df = float(r_map.shape[0])

    if run6_e > run6_s:
        seg = f_idx[run6_s : run6_e + 1]
        run6_span = float(np.max(seg) - np.min(seg))
        run6_mean_df = float(np.mean(np.abs(np.diff(seg))))
    else:
        run6_span = 0.0
        run6_mean_df = 0.0
    feats.extend([coherent_frac, med_abs_df, run6_span, run6_mean_df])

    # Whitened spectral flatness & kurtosis
    r_clip = np.clip(r_map, -100.0, 100.0)
    w_lin = np.power(10.0, r_clip * 0.1)
    geom = np.exp(np.mean(r_clip, axis=0) * (math.log(10.0) * 0.1))
    arith = np.mean(w_lin, axis=0)
    flatness = geom / (arith + 1e-20)
    flat_p05, flat_p15 = np.percentile(flatness, [5.0, 15.0])

    mu = np.mean(r_map, axis=0, keepdims=True)
    cen = r_map - mu
    var = np.mean(cen * cen, axis=0)
    kurt = np.mean(cen * cen * cen * cen, axis=0) / (var * var + 1e-12) - 3.0
    kurt_p90, kurt_p95 = np.percentile(kurt, [90.0, 95.0])
    feats.extend([float(flat_p05), float(flat_p15), float(kurt_p90), float(kurt_p95)])

    # Click drop and narrowband concentration
    pfreq_max = np.max(p_freq, axis=0)
    click_drop = float(np.percentile(pfreq_max, 95.0) - r_q[4])
    top10_idx = np.where(r_max >= r_q[3])[0]
    n_bins = w_lin.shape[0]
    nb_ratios = []
    for t_i in top10_idx:
        k = int(f_idx[t_i])
        e_n = float(np.sum(w_lin[max(0, k - 2) : min(n_bins, k + 3), t_i]))
        e_w = float(np.sum(w_lin[max(0, k - 16) : min(n_bins, k + 17), t_i]))
        nb_ratios.append(10.0 * math.log10((e_n + 1e-20) / (e_w + 1e-20)))
    nb_ratio_db = float(np.mean(nb_ratios)) if nb_ratios else -20.0
    feats.extend([click_drop, nb_ratio_db])

    peak_frame = int(np.argmax(r_max))
    peak_khz = float(_FREQS[_BAND_START + int(f_idx[peak_frame])] / 1000.0)
    diag = {
        "peak_khz": peak_khz,
        "r_max_p95": float(r_q[4]),
        "run6_ms": run6_frac * WIN_SEC * 1000.0,
        "click_drop_db": click_drop,
    }
    return np.asarray(feats, dtype=np.float64), np.array([b1, b2, b3], dtype=np.float64), False, diag


def select_threshold_f1(y_true: np.ndarray, scores: np.ndarray, grid: np.ndarray) -> tuple[float, float]:
    best_f1 = -1.0
    best_thrs: list[float] = []
    y_pos = y_true == 1
    n_pos = int(np.sum(y_pos))
    for thr in grid:
        pred = scores >= thr
        tp = int(np.sum(pred & y_pos))
        fp = int(np.sum(pred & (~y_pos)))
        fn = n_pos - tp
        denom = 2 * tp + fp + fn
        f1 = (2.0 * tp / denom) if denom > 0 else 0.0
        if f1 > best_f1 + 1e-12:
            best_f1 = f1
            best_thrs = [float(thr)]
        elif abs(f1 - best_f1) <= 1e-12:
            best_thrs.append(float(thr))
    chosen = 0.5 * (min(best_thrs) + max(best_thrs))
    return float(chosen), float(best_f1)


def recall_at_fpr(y_true: np.ndarray, scores: np.ndarray, target_fpr: float) -> float:
    if len(np.unique(y_true)) < 2:
        return float("nan")
    fpr, tpr, _ = roc_curve(y_true, scores)
    valid = np.where(fpr <= target_fpr + 1e-12)[0]
    if len(valid) == 0:
        return 0.0
    return float(np.max(tpr[valid]))


def compute_window_metrics(y_true: np.ndarray, scores: np.ndarray, thr: float) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=np.int64)
    pred = (scores >= thr).astype(np.int64)
    tp = int(np.sum((pred == 1) & (y_true == 1)))
    fp = int(np.sum((pred == 1) & (y_true == 0)))
    fn = int(np.sum((pred == 0) & (y_true == 1)))
    tn = int(np.sum((pred == 0) & (y_true == 0)))
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    if len(np.unique(y_true)) == 2:
        pr_auc = float(average_precision_score(y_true, scores))
        roc_auc = float(roc_auc_score(y_true, scores))
        rec_at_10 = recall_at_fpr(y_true, scores, 0.10)
    else:
        pr_auc = float("nan")
        roc_auc = float("nan")
        rec_at_10 = float("nan")
    return {
        "n": int(len(y_true)),
        "pos": int(tp + fn),
        "neg": int(tn + fp),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "recall": rec,
        "precision": prec,
        "f1": f1,
        "fpr": fpr,
        "pr_auc": pr_auc,
        "roc_auc": roc_auc,
        "rec_at_fpr10": rec_at_10,
    }


def merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda iv: (iv[0], iv[1]))
    merged: list[tuple[float, float]] = [ordered[0]]
    for s, e in ordered[1:]:
        ps, pe = merged[-1]
        if s <= pe + 1e-9:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def interval_overlaps_any(iv: tuple[float, float], others: list[tuple[float, float]], min_ov: float = MIN_OVERLAP_SEC) -> bool:
    s, e = iv
    for os_, oe in others:
        if oe < s:
            continue
        if os_ > e:
            break
        if min(e, oe) - max(s, os_) >= min_ov - 1e-9:
            return True
    return False


def compute_event_metrics(
    win_starts: np.ndarray,
    pred_mask: np.ndarray,
    contours: list[tuple[float, float]],
) -> dict[str, float]:
    pos_wins = [(float(s), float(s + WIN_SEC)) for s, p in zip(win_starts, pred_mask) if p]
    pred_events = merge_intervals(pos_wins)
    gt_contours = sorted(contours, key=lambda iv: (iv[0], iv[1]))
    gt_merged = merge_intervals(gt_contours)

    c_hits = sum(1 for c in gt_contours if interval_overlaps_any(c, pred_events))
    c_rec = c_hits / len(gt_contours) if gt_contours else 0.0

    m_hits = sum(1 for g in gt_merged if interval_overlaps_any(g, pred_events))
    m_rec = m_hits / len(gt_merged) if gt_merged else 0.0

    p_hits = sum(1 for pe in pred_events if interval_overlaps_any(pe, gt_contours))
    e_prec = p_hits / len(pred_events) if pred_events else 0.0
    e_f1 = (2.0 * m_rec * e_prec / (m_rec + e_prec)) if (m_rec + e_prec) > 0 else 0.0

    return {
        "n_contours": len(gt_contours),
        "contour_hits": c_hits,
        "contour_recall": c_rec,
        "n_gt_events": len(gt_merged),
        "gt_event_hits": m_hits,
        "event_recall": m_rec,
        "n_pred_events": len(pred_events),
        "pred_event_hits": p_hits,
        "event_precision": e_prec,
        "event_f1": e_f1,
    }


@dataclass
class DcldeFileResult:
    rel_wav: str
    site: str
    stem: str
    sr_orig: int
    subtype: str
    duration_s: float
    total_contours: int
    qualifying_contours: int
    excl_short: int
    excl_band: int
    first_ann_s: float
    last_ann_s: float
    win_starts: np.ndarray
    y_true: np.ndarray
    abstained: np.ndarray
    features: np.ndarray
    baselines: np.ndarray
    contours: list[tuple[float, float]]
    diags: list[dict[str, float]]


def verify_s02_manifests(s02_dir: Path) -> list[tuple[str, Path, Path]]:
    ann_manifest = s02_dir / "manifest-2011.csv"
    wav_manifest = s02_dir / "manifest-eval-wavs.csv"
    ann_m_sha = sha256_file(ann_manifest)
    wav_m_sha = sha256_file(wav_manifest)
    print(f"S02 manifest-2011.csv SHA-256:      {ann_m_sha} (expected match: {ann_m_sha == EXPECTED_S02_ANN_MANIFEST_SHA})")
    print(f"S02 manifest-eval-wavs.csv SHA-256: {wav_m_sha} (expected match: {wav_m_sha == EXPECTED_S02_WAV_MANIFEST_SHA})")
    if ann_m_sha != EXPECTED_S02_ANN_MANIFEST_SHA or wav_m_sha != EXPECTED_S02_WAV_MANIFEST_SHA:
        raise RuntimeError("S02 manifest SHA-256 mismatch")

    ann_hashes: dict[str, str] = {}
    with ann_manifest.open("r", newline="") as f:
        for row in csv.DictReader(f):
            ann_hashes[row["path"]] = row["sha256"]

    eval_pairs: list[tuple[str, Path, Path]] = []
    with wav_manifest.open("r", newline="") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: r["path"])
    for row in rows:
        rel_wav = row["path"]
        rel_ann = rel_wav[:-4] + ".ann"
        wav_path = s02_dir / rel_wav
        ann_path = s02_dir / rel_ann
        w_sha = sha256_file(wav_path)
        a_sha = sha256_file(ann_path)
        if w_sha != row["sha256"]:
            raise RuntimeError(f"WAV checksum mismatch for {rel_wav}: {w_sha} != {row['sha256']}")
        if a_sha != ann_hashes[rel_ann]:
            raise RuntimeError(f"ANN checksum mismatch for {rel_ann}: {a_sha} != {ann_hashes[rel_ann]}")
        site = "palmyra" if "palmyra" in rel_wav.lower() else "socal"
        eval_pairs.append((site, wav_path, ann_path))
    print(f"Verified SHA-256 for all {len(eval_pairs)} DCLDE 2011 evaluation WAV + ANN pairs.")
    return eval_pairs


def load_s01_features(s01_dir: Path) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, np.ndarray]:
    labels_path = s01_dir / "labels.csv"
    sha = sha256_file(labels_path)
    print(f"S01 labels.csv SHA-256:             {sha} (expected match: {sha == EXPECTED_S01_LABELS_SHA})")
    if sha != EXPECTED_S01_LABELS_SHA:
        raise RuntimeError(f"S01 labels.csv SHA-256 mismatch: {sha}")

    df = pd.read_csv(labels_path)
    n = len(df)
    feats = np.zeros((n, len(FEATURE_NAMES)), dtype=np.float64)
    bases = np.zeros((n, 3), dtype=np.float64)
    abstained = np.zeros(n, dtype=bool)

    for i, row in enumerate(df.itertuples(index=False)):
        wav_path = s01_dir / str(row.file)
        x, sr = sf.read(str(wav_path), dtype="float64", always_2d=False)
        if x.ndim > 1:
            x = x[:, 0]
        if sr != TARGET_SR:
            g = math.gcd(sr, TARGET_SR)
            x = resample_poly(x, TARGET_SR // g, sr // g)
        f_vec, b_vec, abst, _ = extract_window_features(x)
        feats[i] = f_vec
        bases[i] = b_vec
        abstained[i] = abst
    return df, feats, bases, abstained


def load_dclde_eval(eval_pairs: list[tuple[str, Path, Path]], s02_dir: Path) -> list[DcldeFileResult]:
    results: list[DcldeFileResult] = []
    for site, wav_path, ann_path in eval_pairs:
        info = sf.info(str(wav_path))
        x, sr = sf.read(str(wav_path), dtype="float64", always_2d=False)
        if x.ndim > 1:
            x = x[:, 0]
        if sr != TARGET_SR:
            g = math.gcd(sr, TARGET_SR)
            x = resample_poly(x, TARGET_SR // g, sr // g)

        _, raw_contours = read_ann(ann_path)
        qualifying: list[tuple[float, float]] = []
        excl_band = 0
        excl_short = 0
        all_times: list[float] = []
        for c in raw_contours:
            if c.times:
                all_times.extend([min(c.times), max(c.times)])
            in_t = [t for t, f in zip(c.times, c.freqs) if F_LOW <= f <= F_HIGH]
            if len(in_t) < 2:
                excl_band += 1
                continue
            t0, t1 = min(in_t), max(in_t)
            if (t1 - t0) < MIN_CONTOUR_DUR_SEC - 1e-9:
                excl_short += 1
                continue
            qualifying.append((t0, t1))
        qualifying.sort(key=lambda iv: (iv[0], iv[1]))

        n_wins = 0 if len(x) < WIN_SAMPLES else 1 + (len(x) - WIN_SAMPLES) // HOP_SAMPLES
        win_starts = np.arange(n_wins, dtype=np.float64) * HOP_SEC
        y_true = np.zeros(n_wins, dtype=np.int64)
        feats = np.zeros((n_wins, len(FEATURE_NAMES)), dtype=np.float64)
        bases = np.zeros((n_wins, 3), dtype=np.float64)
        abstained = np.zeros(n_wins, dtype=bool)
        diags: list[dict[str, float]] = []

        for w_i in range(n_wins):
            s_idx = w_i * HOP_SAMPLES
            seg = x[s_idx : s_idx + WIN_SAMPLES]
            f_vec, b_vec, abst, dg = extract_window_features(seg)
            feats[w_i] = f_vec
            bases[w_i] = b_vec
            abstained[w_i] = abst
            diags.append(dg)
            w0 = float(win_starts[w_i])
            w1 = w0 + WIN_SEC
            if interval_overlaps_any((w0, w1), qualifying, MIN_OVERLAP_SEC):
                y_true[w_i] = 1

        results.append(
            DcldeFileResult(
                rel_wav=wav_path.relative_to(s02_dir).as_posix(),
                site=site,
                stem=wav_path.stem,
                sr_orig=info.samplerate,
                subtype=info.subtype,
                duration_s=info.duration,
                total_contours=len(raw_contours),
                qualifying_contours=len(qualifying),
                excl_short=excl_short,
                excl_band=excl_band,
                first_ann_s=min(all_times) if all_times else float("nan"),
                last_ann_s=max(all_times) if all_times else float("nan"),
                win_starts=win_starts,
                y_true=y_true,
                abstained=abstained,
                features=feats,
                baselines=bases,
                contours=qualifying,
                diags=diags,
            )
        )
    return results


def build_candidates() -> list[tuple[str, int, Pipeline]]:
    """Ordered by simplicity tie-break priority (lower rank = simpler)."""
    cands: list[tuple[str, int, Pipeline]] = []
    rank = 0
    for c_val in (0.01, 0.1, 1.0, 10.0):
        cands.append((
            f"LR(C={c_val})",
            rank,
            Pipeline([
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=c_val, max_iter=1000, random_state=SEED)),
            ]),
        ))
        rank += 1
    for depth in (6, 10):
        cands.append((
            f"RF(depth={depth})",
            rank,
            Pipeline([
                ("scaler", StandardScaler()),
                ("clf", RandomForestClassifier(
                    n_estimators=300, max_depth=depth, min_samples_leaf=5,
                    n_jobs=1, random_state=SEED,
                )),
            ]),
        ))
        rank += 1
    for depth in (2, 3):
        cands.append((
            f"GBT(depth={depth})",
            rank,
            Pipeline([
                ("scaler", StandardScaler()),
                ("clf", GradientBoostingClassifier(
                    n_estimators=200, learning_rate=0.05, max_depth=depth,
                    subsample=0.8, random_state=SEED,
                )),
            ]),
        ))
        rank += 1
    return cands


def predict_probs(model: Pipeline, x: np.ndarray, abstained: np.ndarray) -> np.ndarray:
    probs = model.predict_proba(x)[:, 1].astype(np.float64)
    probs[abstained] = 0.0
    return probs


def fmt_m(m: dict[str, float]) -> str:
    return (
        f"F1={m['f1']:.3f}  Rec={m['recall']:.3f}  Prec={m['precision']:.3f}  "
        f"FPR={m['fpr']:.3f}  PR-AUC={m['pr_auc']:.3f}  ROC-AUC={m['roc_auc']:.3f}  "
        f"Rec@FPR10={m['rec_at_fpr10']:.3f}"
    )


def main(argv: list[str] | None = None) -> int:
    t_start = time.perf_counter()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("s01_dir", type=Path, help="Path to S01/detection directory")
    p.add_argument("s02_dir", type=Path, help="Path to S02 DCLDE 2011 directory")
    args = p.parse_args(argv)

    print("=== H12 (T05): Lagoon-to-wild whistle detector transfer ===")
    print("Open choices fixed before scoring:")
    for idx, ch in enumerate(OPEN_CHOICES, 1):
        print(f"  {idx}. {ch}")
    print()

    eval_pairs = verify_s02_manifests(args.s02_dir)
    s01_df, s01_x, s01_b, s01_abst = load_s01_features(args.s01_dir)
    print(f"Extracted features for {len(s01_df)} S01 clips (abstained: {int(np.sum(s01_abst))}).")

    tr_mask = (s01_df["split"] == "train").to_numpy()
    va_mask = (s01_df["split"] == "validation").to_numpy()
    te_mask = (s01_df["split"] == "test").to_numpy()
    y_all = s01_df["binary_label"].to_numpy(dtype=np.int64)

    x_tr, y_tr, abst_tr = s01_x[tr_mask], y_all[tr_mask], s01_abst[tr_mask]
    x_va, y_va, abst_va = s01_x[va_mask], y_all[va_mask], s01_abst[va_mask]
    x_te, y_te, abst_te = s01_x[te_mask], y_all[te_mask], s01_abst[te_mask]

    # 1. Model selection strictly on OpenWhistle validation
    print("\n=== OpenWhistle candidate selection (fit on train, select on validation) ===")
    prob_grid = np.linspace(0.005, 0.995, 199)
    best_name = ""
    best_model: Pipeline | None = None
    best_val_ap = -1.0
    best_rank = 10**9
    best_thr = 0.5

    print(f"{'Candidate':<16} {'Val PR-AUC':>10} {'Val ROC-AUC':>11} {'Val Thr':>8} {'Val F1':>8} {'Val Rec':>8} {'Val Prec':>8}")
    for name, rank, pipe in build_candidates():
        pipe.fit(x_tr, y_tr)
        va_probs = predict_probs(pipe, x_va, abst_va)
        ap = float(average_precision_score(y_va, va_probs))
        auc = float(roc_auc_score(y_va, va_probs))
        thr, _ = select_threshold_f1(y_va, va_probs, prob_grid)
        vm = compute_window_metrics(y_va, va_probs, thr)
        print(f"{name:<16} {ap:10.4f} {auc:11.4f} {thr:8.3f} {vm['f1']:8.4f} {vm['recall']:8.4f} {vm['precision']:8.4f}")
        if (ap > best_val_ap + 1e-12) or (abs(ap - best_val_ap) <= 1e-12 and rank < best_rank):
            best_val_ap = ap
            best_rank = rank
            best_name = name
            best_model = pipe
            best_thr = thr

    assert best_model is not None
    print(f"\nSelected OpenWhistle model: {best_name} | frozen threshold = {best_thr:.4f} (val PR-AUC = {best_val_ap:.4f})")

    # Calibrate B1, B2, B3 thresholds strictly on OpenWhistle validation
    b_names = ("B1_peak_med", "B2_temp_burst", "B3_rel_band")
    b_thrs: list[float] = []
    q_grid = np.linspace(0.5, 99.5, 199)
    print("\n=== Simple energy baselines (threshold chosen on OpenWhistle validation) ===")
    print(f"{'Baseline':<16} {'Val PR-AUC':>10} {'Val ROC-AUC':>11} {'Val Thr':>8} {'Val F1':>8} {'Val Rec':>8} {'Val Prec':>8}")
    for b_i, b_name in enumerate(b_names):
        va_sc = s01_b[va_mask, b_i]
        grid = np.percentile(va_sc[~abst_va], q_grid)
        thr, _ = select_threshold_f1(y_va, va_sc, grid)
        vm = compute_window_metrics(y_va, va_sc, thr)
        b_thrs.append(thr)
        print(f"{b_name:<16} {vm['pr_auc']:10.4f} {vm['roc_auc']:11.4f} {thr:8.3f} {vm['f1']:8.4f} {vm['recall']:8.4f} {vm['precision']:8.4f}")

    # 2. In-domain OpenWhistle train/val/test evaluation
    print("\n=== OpenWhistle in-domain performance (frozen thresholds) ===")
    for split_name, mask in (("train", tr_mask), ("validation", va_mask), ("test", te_mask)):
        ys = y_all[mask]
        ps = predict_probs(best_model, s01_x[mask], s01_abst[mask])
        m_ow = compute_window_metrics(ys, ps, best_thr)
        m_b1 = compute_window_metrics(ys, s01_b[mask, 0], b_thrs[0])
        m_b2 = compute_window_metrics(ys, s01_b[mask, 1], b_thrs[1])
        m_b3 = compute_window_metrics(ys, s01_b[mask, 2], b_thrs[2])
        print(f"[{split_name}] (n={len(ys)}, pos={int(np.sum(ys==1))}, neg={int(np.sum(ys==0))})")
        print(f"  OW ({best_name}): {fmt_m(m_ow)}")
        print(f"  B1 (peak-med):     {fmt_m(m_b1)}")
        print(f"  B2 (temp-burst):   {fmt_m(m_b2)}")
        print(f"  B3 (rel-band):     {fmt_m(m_b3)}")

    # Per-source_label breakdown on OpenWhistle test
    te_df = s01_df[te_mask].reset_index(drop=True)
    te_probs = predict_probs(best_model, x_te, abst_te)
    te_b1 = s01_b[te_mask, 0]
    print("\n=== OpenWhistle test breakdown by source_label ===")
    print(f"{'source_label':<12} {'n':>5} {'OW pos-rate':>12} {'B1 pos-rate':>12}")
    for src_lbl in sorted(te_df["source_label"].unique()):
        idx = (te_df["source_label"] == src_lbl).to_numpy()
        ow_r = float(np.mean(te_probs[idx] >= best_thr))
        b1_r = float(np.mean(te_b1[idx] >= b_thrs[0]))
        print(f"{src_lbl:<12} {int(np.sum(idx)):5d} {ow_r:12.3f} {b1_r:12.3f}")

    # Top feature importances / coefficients on OpenWhistle train
    clf = best_model.named_steps["clf"]
    if hasattr(clf, "feature_importances_"):
        imps = clf.feature_importances_
        order = np.argsort(imps)[::-1][:10]
        print("\nTop 10 OpenWhistle model feature importances:")
        for j in order:
            print(f"  {FEATURE_NAMES[j]:<24} {imps[j]:.4f}")
    elif hasattr(clf, "coef_"):
        coefs = clf.coef_[0]
        order = np.argsort(np.abs(coefs))[::-1][:10]
        print("\nTop 10 OpenWhistle model |coefficients|:")
        for j in order:
            print(f"  {FEATURE_NAMES[j]:<24} {coefs[j]:+.4f}")

    # 3. DCLDE 2011 wild transfer evaluation (scored once)
    print("\n=== Loading and scoring DCLDE 2011 evaluation recordings ===")
    dclde_files = load_dclde_eval(eval_pairs, args.s02_dir)

    print("\n=== DCLDE 2011 file & annotation coverage summary ===")
    print(
        f"{'Site':<8} {'File':<30} {'SR':>6} {'Fmt':<6} {'Dur(s)':>7} {'AnnSpan(s)':>13} "
        f"{'TotC':>5} {'QualC':>5} {'<50ms':>5} {'OutB':>5} {'Wins':>5} {'PosW':>5} {'Prev':>6} {'Abst':>4}"
    )
    for fr in dclde_files:
        span = f"{fr.first_ann_s:.1f}-{fr.last_ann_s:.1f}"
        prev = float(np.mean(fr.y_true))
        print(
            f"{fr.site:<8} {fr.stem:<30} {fr.sr_orig:6d} {fr.subtype:<6} {fr.duration_s:7.2f} {span:>13} "
            f"{fr.total_contours:5d} {fr.qualifying_contours:5d} {fr.excl_short:5d} {fr.excl_band:5d} "
            f"{len(fr.y_true):5d} {int(np.sum(fr.y_true)):5d} {prev:6.3f} {int(np.sum(fr.abstained)):4d}"
        )

    # Score every file
    file_ow_probs: list[np.ndarray] = []
    file_m_ow: list[dict[str, float]] = []
    file_m_b1: list[dict[str, float]] = []
    file_m_b2: list[dict[str, float]] = []
    file_m_b3: list[dict[str, float]] = []
    file_ev_ow: list[dict[str, float]] = []
    file_ev_b1: list[dict[str, float]] = []

    for fr in dclde_files:
        p_ow = predict_probs(best_model, fr.features, fr.abstained)
        file_ow_probs.append(p_ow)
        file_m_ow.append(compute_window_metrics(fr.y_true, p_ow, best_thr))
        file_m_b1.append(compute_window_metrics(fr.y_true, fr.baselines[:, 0], b_thrs[0]))
        file_m_b2.append(compute_window_metrics(fr.y_true, fr.baselines[:, 1], b_thrs[1]))
        file_m_b3.append(compute_window_metrics(fr.y_true, fr.baselines[:, 2], b_thrs[2]))
        file_ev_ow.append(compute_event_metrics(fr.win_starts, p_ow >= best_thr, fr.contours))
        file_ev_b1.append(compute_event_metrics(fr.win_starts, fr.baselines[:, 0] >= b_thrs[0], fr.contours))

    # Pooled arrays
    y_pool = np.concatenate([fr.y_true for fr in dclde_files])
    p_ow_pool = np.concatenate(file_ow_probs)
    b1_pool = np.concatenate([fr.baselines[:, 0] for fr in dclde_files])
    b2_pool = np.concatenate([fr.baselines[:, 1] for fr in dclde_files])
    b3_pool = np.concatenate([fr.baselines[:, 2] for fr in dclde_files])

    pool_ow = compute_window_metrics(y_pool, p_ow_pool, best_thr)
    pool_b1 = compute_window_metrics(y_pool, b1_pool, b_thrs[0])
    pool_b2 = compute_window_metrics(y_pool, b2_pool, b_thrs[1])
    pool_b3 = compute_window_metrics(y_pool, b3_pool, b_thrs[2])

    # Pooled event aggregates (summed hits/totals across files)
    def agg_events(ev_list: list[dict[str, float]]) -> dict[str, float]:
        nc = sum(e["n_contours"] for e in ev_list)
        ch = sum(e["contour_hits"] for e in ev_list)
        ng = sum(e["n_gt_events"] for e in ev_list)
        gh = sum(e["gt_event_hits"] for e in ev_list)
        np_e = sum(e["n_pred_events"] for e in ev_list)
        ph = sum(e["pred_event_hits"] for e in ev_list)
        c_rec = ch / nc if nc else 0.0
        m_rec = gh / ng if ng else 0.0
        e_prec = ph / np_e if np_e else 0.0
        e_f1 = (2.0 * m_rec * e_prec / (m_rec + e_prec)) if (m_rec + e_prec) > 0 else 0.0
        return {
            "n_contours": nc, "contour_hits": ch, "contour_recall": c_rec,
            "n_gt_events": ng, "gt_event_hits": gh, "event_recall": m_rec,
            "n_pred_events": np_e, "pred_event_hits": ph, "event_precision": e_prec, "event_f1": e_f1,
        }

    ev_pool_ow = agg_events(file_ev_ow)
    ev_pool_b1 = agg_events(file_ev_b1)

    print("\n=== DCLDE 2011 overall window-level results (pooled & 6-file macro mean) ===")
    print(f"Pooled (n={len(y_pool)}, pos={int(np.sum(y_pool==1))}, neg={int(np.sum(y_pool==0))}, prev={np.mean(y_pool):.3f}):")
    print(f"  OW ({best_name}): {fmt_m(pool_ow)}")
    print(f"  B1 (peak-med):     {fmt_m(pool_b1)}")
    print(f"  B2 (temp-burst):   {fmt_m(pool_b2)}")
    print(f"  B3 (rel-band):     {fmt_m(pool_b3)}")
    matched_fpr_ow = recall_at_fpr(y_pool, p_ow_pool, pool_b1["fpr"])
    matched_fpr_b1 = recall_at_fpr(y_pool, b1_pool, pool_ow["fpr"])
    print(f"  Matched-FPR check: OW recall at B1's FPR ({pool_b1['fpr']:.3f}) = {matched_fpr_ow:.3f} (B1 rec = {pool_b1['recall']:.3f}); "
          f"B1 recall at OW's FPR ({pool_ow['fpr']:.3f}) = {matched_fpr_b1:.3f} (OW rec = {pool_ow['recall']:.3f})")

    macro_ow = {k: float(np.mean([m[k] for m in file_m_ow])) for k in ("f1", "recall", "precision", "fpr", "pr_auc", "roc_auc", "rec_at_fpr10")}
    macro_b1 = {k: float(np.mean([m[k] for m in file_m_b1])) for k in ("f1", "recall", "precision", "fpr", "pr_auc", "roc_auc", "rec_at_fpr10")}
    print("6-file macro mean:")
    print(f"  OW ({best_name}): {fmt_m(macro_ow)}")
    print(f"  B1 (peak-med):     {fmt_m(macro_b1)}")

    # By site
    site_metrics: dict[str, dict[str, dict[str, float]]] = {}
    print("\n=== DCLDE 2011 results by site (Palmyra Atoll vs Southern California) ===")
    for site in ("palmyra", "socal"):
        idxs = [i for i, fr in enumerate(dclde_files) if fr.site == site]
        ys = np.concatenate([dclde_files[i].y_true for i in idxs])
        ps = np.concatenate([file_ow_probs[i] for i in idxs])
        s_b1 = np.concatenate([dclde_files[i].baselines[:, 0] for i in idxs])
        s_b2 = np.concatenate([dclde_files[i].baselines[:, 1] for i in idxs])
        s_b3 = np.concatenate([dclde_files[i].baselines[:, 2] for i in idxs])
        m_ow = compute_window_metrics(ys, ps, best_thr)
        m_b1 = compute_window_metrics(ys, s_b1, b_thrs[0])
        m_b2 = compute_window_metrics(ys, s_b2, b_thrs[1])
        m_b3 = compute_window_metrics(ys, s_b3, b_thrs[2])
        ev_ow = agg_events([file_ev_ow[i] for i in idxs])
        ev_b1 = agg_events([file_ev_b1[i] for i in idxs])
        site_metrics[site] = {"ow": m_ow, "b1": m_b1, "ev_ow": ev_ow, "ev_b1": ev_b1}
        print(f"[{site}] (files={len(idxs)}, wins={len(ys)}, pos={int(np.sum(ys==1))}, prev={np.mean(ys):.3f})")
        print(f"  OW ({best_name}): {fmt_m(m_ow)}")
        print(f"  B1 (peak-med):     {fmt_m(m_b1)}")
        print(f"  B2 (temp-burst):   {fmt_m(m_b2)}")
        print(f"  B3 (rel-band):     {fmt_m(m_b3)}")
        print(
            f"  Events OW: contour_rec={ev_ow['contour_recall']:.3f} ({ev_ow['contour_hits']}/{ev_ow['n_contours']}), "
            f"merged_rec={ev_ow['event_recall']:.3f} ({ev_ow['gt_event_hits']}/{ev_ow['n_gt_events']}), "
            f"pred_prec={ev_ow['event_precision']:.3f} ({ev_ow['pred_event_hits']}/{ev_ow['n_pred_events']}), "
            f"event_F1={ev_ow['event_f1']:.3f}"
        )
        print(
            f"  Events B1: contour_rec={ev_b1['contour_recall']:.3f} ({ev_b1['contour_hits']}/{ev_b1['n_contours']}), "
            f"merged_rec={ev_b1['event_recall']:.3f} ({ev_b1['gt_event_hits']}/{ev_b1['n_gt_events']}), "
            f"pred_prec={ev_b1['event_precision']:.3f} ({ev_b1['pred_event_hits']}/{ev_b1['n_pred_events']}), "
            f"event_F1={ev_b1['event_f1']:.3f}"
        )

    # Pooled event summary
    print("\n=== DCLDE 2011 overall event-level summary ===")
    for lbl, ev in ((f"OW ({best_name})", ev_pool_ow), ("B1 (peak-med)", ev_pool_b1)):
        print(
            f"  {lbl:<18} contour_rec={ev['contour_recall']:.3f} ({ev['contour_hits']}/{ev['n_contours']}), "
            f"merged_rec={ev['event_recall']:.3f} ({ev['gt_event_hits']}/{ev['n_gt_events']}), "
            f"pred_prec={ev['event_precision']:.3f} ({ev['pred_event_hits']}/{ev['n_pred_events']}), "
            f"event_F1={ev['event_f1']:.3f}"
        )

    # Per-file table
    print("\n=== DCLDE 2011 per-file breakdown (all 6 files) ===")
    print(
        f"{'Site':<8} {'File':<30} {'OW F1':>6} {'B1 F1':>6} {'OW Rec':>6} {'B1 Rec':>6} "
        f"{'OW Pr':>6} {'B1 Pr':>6} {'OW FPR':>6} {'B1 FPR':>6} {'OW AP':>6} {'B1 AP':>6} "
        f"{'OW cRec':>7} {'B1 cRec':>7}"
    )
    files_ow_beats_b1_f1 = 0
    for i, fr in enumerate(dclde_files):
        mo, mb = file_m_ow[i], file_m_b1[i]
        eo, eb = file_ev_ow[i], file_ev_b1[i]
        if mo["f1"] > mb["f1"]:
            files_ow_beats_b1_f1 += 1
        print(
            f"{fr.site:<8} {fr.stem:<30} {mo['f1']:6.3f} {mb['f1']:6.3f} {mo['recall']:6.3f} {mb['recall']:6.3f} "
            f"{mo['precision']:6.3f} {mb['precision']:6.3f} {mo['fpr']:6.3f} {mb['fpr']:6.3f} "
            f"{mo['pr_auc']:6.3f} {mb['pr_auc']:6.3f} {eo['contour_recall']:7.3f} {eb['contour_recall']:7.3f}"
        )

    # Leave-one-file-out
    print("\n=== Leave-one-file-out (LOO) robustness ===")
    print(f"{'Left-out file':<30} {'OW F1':>7} {'B1 F1':>7} {'dF1':>7} {'OW AP':>7} {'B1 AP':>7} {'dAP':>7} {'OW Rec':>7} {'OW Pr':>7}")
    loo_all_beat = True
    for drop_i, drop_fr in enumerate(dclde_files):
        keep = [j for j in range(len(dclde_files)) if j != drop_i]
        yk = np.concatenate([dclde_files[j].y_true for j in keep])
        pk = np.concatenate([file_ow_probs[j] for j in keep])
        bk = np.concatenate([dclde_files[j].baselines[:, 0] for j in keep])
        mo = compute_window_metrics(yk, pk, best_thr)
        mb = compute_window_metrics(yk, bk, b_thrs[0])
        df1 = mo["f1"] - mb["f1"]
        dap = mo["pr_auc"] - mb["pr_auc"]
        if not (df1 > 0.0 and dap > 0.0):
            loo_all_beat = False
        print(
            f"{drop_fr.stem:<30} {mo['f1']:7.3f} {mb['f1']:7.3f} {df1:+7.3f} "
            f"{mo['pr_auc']:7.3f} {mb['pr_auc']:7.3f} {dap:+7.3f} {mo['recall']:7.3f} {mo['precision']:7.3f}"
        )

    # Sensitivity: non-overlapping 0.5 s windows (even indices)
    y_no = np.concatenate([fr.y_true[::2] for fr in dclde_files])
    p_no = np.concatenate([p[::2] for p in file_ow_probs])
    b1_no = np.concatenate([fr.baselines[::2, 0] for fr in dclde_files])
    m_no_ow = compute_window_metrics(y_no, p_no, best_thr)
    m_no_b1 = compute_window_metrics(y_no, b1_no, b_thrs[0])
    print("\n=== Sensitivity: non-overlapping 0.5 s windows (hop = 0.5 s, n="
          f"{len(y_no)}, pos={int(np.sum(y_no==1))}) ===")
    print(f"  OW ({best_name}): {fmt_m(m_no_ow)}")
    print(f"  B1 (peak-med):     {fmt_m(m_no_b1)}")

    # Diagnostic: oracle threshold on DCLDE (exploratory separation of representation vs calibration)
    oracle_thr_ow, oracle_f1_ow = select_threshold_f1(y_pool, p_ow_pool, prob_grid)
    oracle_thr_b1, oracle_f1_b1 = select_threshold_f1(y_pool, b1_pool, np.percentile(b1_pool, q_grid))
    m_orc_ow = compute_window_metrics(y_pool, p_ow_pool, oracle_thr_ow)
    m_orc_b1 = compute_window_metrics(y_pool, b1_pool, oracle_thr_b1)
    print("\n=== Exploratory diagnostic: DCLDE oracle-threshold ceiling (NOT part of verdict) ===")
    print(f"  OW oracle thr={oracle_thr_ow:.3f}: F1={m_orc_ow['f1']:.3f} Rec={m_orc_ow['recall']:.3f} Prec={m_orc_ow['precision']:.3f} FPR={m_orc_ow['fpr']:.3f}")
    print(f"  B1 oracle thr={oracle_thr_b1:.3f}: F1={m_orc_b1['f1']:.3f} Rec={m_orc_b1['recall']:.3f} Prec={m_orc_b1['precision']:.3f} FPR={m_orc_b1['fpr']:.3f}")

    # Error & counterexample audit
    print("\n=== Error & counterexample audit (top false positives & false negatives per site) ===")
    for site in ("palmyra", "socal"):
        fps = []
        fns = []
        for i, fr in enumerate(dclde_files):
            if fr.site != site:
                continue
            p_ow = file_ow_probs[i]
            for w_i in range(len(fr.y_true)):
                w0 = float(fr.win_starts[w_i])
                dg = fr.diags[w_i]
                if fr.y_true[w_i] == 0 and p_ow[w_i] >= best_thr:
                    fps.append((float(p_ow[w_i]), fr.stem, w0, dg["peak_khz"], dg["r_max_p95"], dg["run6_ms"], dg["click_drop_db"], float(fr.baselines[w_i, 0])))
                elif fr.y_true[w_i] == 1 and p_ow[w_i] < best_thr:
                    fns.append((float(p_ow[w_i]), fr.stem, w0, dg["peak_khz"], dg["r_max_p95"], dg["run6_ms"], dg["click_drop_db"], float(fr.baselines[w_i, 0])))
        fps.sort(key=lambda r: -r[0])
        fns.sort(key=lambda r: r[0])
        print(f"  [{site}] Top 5 False Positives (total FPs={len(fps)}):")
        for r in fps[:5]:
            print(f"    {r[1]} @ {r[2]:6.2f}s | p={r[0]:.3f} | peak={r[3]:5.2f}kHz | r95={r[4]:5.1f}dB | run6={r[5]:5.1f}ms | cdrop={r[6]:4.1f}dB | B1={r[7]:5.1f}dB")
        print(f"  [{site}] Top 5 False Negatives (total FNs={len(fns)}):")
        for r in fns[:5]:
            print(f"    {r[1]} @ {r[2]:6.2f}s | p={r[0]:.3f} | peak={r[3]:5.2f}kHz | r95={r[4]:5.1f}dB | run6={r[5]:5.1f}ms | cdrop={r[6]:4.1f}dB | B1={r[7]:5.1f}dB")

    # 4. Pre-registered verdict check
    print("\n=== Pre-registered verdict check ===")
    c1 = (pool_ow["f1"] - pool_b1["f1"] >= 0.05) and (pool_ow["pr_auc"] - pool_b1["pr_auc"] >= 0.05)
    c2_pal = (
        site_metrics["palmyra"]["ow"]["f1"] > site_metrics["palmyra"]["b1"]["f1"]
        and site_metrics["palmyra"]["ow"]["pr_auc"] > site_metrics["palmyra"]["b1"]["pr_auc"]
        and site_metrics["palmyra"]["ow"]["recall"] >= 0.50
        and site_metrics["palmyra"]["ow"]["precision"] >= 0.50
    )
    c2_soc = (
        site_metrics["socal"]["ow"]["f1"] > site_metrics["socal"]["b1"]["f1"]
        and site_metrics["socal"]["ow"]["pr_auc"] > site_metrics["socal"]["b1"]["pr_auc"]
        and site_metrics["socal"]["ow"]["recall"] >= 0.50
        and site_metrics["socal"]["ow"]["precision"] >= 0.50
    )
    c2 = c2_pal and c2_soc

    b1_degen = pool_b1["fpr"] > 0.50
    if b1_degen:
        c3 = (pool_ow["rec_at_fpr10"] > pool_b1["rec_at_fpr10"]) and (matched_fpr_ow >= pool_b1["recall"])
    else:
        c3 = (
            pool_ow["rec_at_fpr10"] > pool_b1["rec_at_fpr10"]
            and pool_ow["recall"] >= pool_b1["recall"]
            and ev_pool_ow["contour_recall"] >= ev_pool_b1["contour_recall"]
        )
    c4 = loo_all_beat and (files_ow_beats_b1_f1 >= 4)

    r1 = (pool_ow["f1"] < pool_b1["f1"]) or (pool_ow["f1"] < 0.50)
    r2 = pool_ow["pr_auc"] < pool_b1["pr_auc"]
    r3 = (pool_ow["rec_at_fpr10"] < pool_b1["rec_at_fpr10"]) or (pool_ow["recall"] < 0.30)
    r4 = (
        site_metrics["palmyra"]["ow"]["pr_auc"] <= site_metrics["palmyra"]["b1"]["pr_auc"]
        or site_metrics["socal"]["ow"]["pr_auc"] <= site_metrics["socal"]["b1"]["pr_auc"]
    )

    print(f"  Supported checks: C1(pooled dF1>=0.05 & dAP>=0.05)={c1} | C2(both sites)={c2} (pal={c2_pal}, soc={c2_soc}) | "
          f"C3(recall, B1_degen={b1_degen})={c3} | C4(LOO & >=4/6 files, {files_ow_beats_b1_f1}/6)={c4}")
    print(f"  Refuted checks:   R1(F1<B1 or <0.50)={r1} | R2(AP<B1)={r2} | R3(rec@FPR10<B1 or rec<0.30)={r3} | R4(site AP<=B1)={r4}")

    if r1 or r2 or r3 or r4:
        verdict = "refuted"
    elif c1 and c2 and c3 and c4:
        verdict = "supported"
    else:
        verdict = "inconclusive"

    print(f"\nplan verdict: {verdict}")
    print(f"runtime: {time.perf_counter() - t_start:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
