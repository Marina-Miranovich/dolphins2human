"""H19 (T05 · Stage 1 HEAR): Adaptive scale-free lagoon-to-wild pitch-contour tracing.

Plan: experiments/h19-adaptive-contour-tracing-plan.md
Track: theories/current/wild-transfer.md

Compares T2 (15 s rolling temporal stationary-line subtraction + 33-bin frequency
whitening + 3-frame click suppression + robust MAD z-score CFAR at Z_TH=4.5 +
multi-ridge linking + smooth fragment stitching) against T1_fixed (H18 unadapted
17 dB lagoon tracer) and B0 (single-peak energy-gated baseline, 22 dB).

All parameters were fixed strictly on OpenWhistle (S01) validation synthetic streams
before inspecting S01 test or any DCLDE 2011 (S02) audio or annotations.

Usage:
    python3 -I experiments/h19_adaptive_contour_tracing.py \\
        "$D/S01/classification-unbalanced" "$D/S01/detection" "$D/S02"
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import sys
import time
from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf
from scipy import ndimage, signal

EXPECTED_SHA256 = {
    "s01_cls_labels": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "s01_cls_f0": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
    "s01_det_labels": "e86b0165c8ef9a415af18d2feb1ed6ee7af428f8c572a7545699fb308d178a11",
    "s02_manifest_2011": "0cc292fac087552171ba0166775f6d4746ea8dd504e25edd086737a79357996b",
    "s02_manifest_eval_wavs": "66128a25c82c9377a2c6a9d970b8194942525047c82d02c4017604809a2dc852",
    "s02_manifest_empty_dev": "8de755ba162f8d339f685eee9bcd842fffe43d2d0024fe60fecd144463fce92a",
}

# Shared front-end parameters (matching H18)
TARGET_SR = 96000
NPERSEG = 1024
HOP = 256
F_LO = 3000.0
F_HI = 22000.0
MIN_DUR_S = 0.050

# Frozen T2 (Adaptive Scale-Free Multi-Ridge Tracer) parameters (fixed strictly on S01 val)
T2_BLOCK_WIN_S = 15.0
T2_BLOCK_STEP_S = 5.0
T2_MED_BINS = 33
T2_T_MED = 3
T2_SIGMA_SMOOTH = 187
T2_SIGMA_FLOOR = 1.5
T2_Z_TH = 4.5
T2_Z_HYST = 1.0
T2_DF_MAX_HZ = 350.0
T2_MAX_GAP = 4
T2_MIN_SEP_BINS = 4
T2_K_MAX = 8
T2_MIN_DENSITY = 0.70
T2_MAX_JITTER_HZ = 150.0
T2_STITCH_GAP_S = 0.060
T2_STITCH_DF_HZ = 450.0

# Comparator T1_fixed (H18) and B0 parameters
T1_TH_DB = 17.0
T1_HYST_DB = 3.0
B0_TH_DB = 22.0
B0_DF_MAX_HZ = 700.0

# Pre-registered matching & S01 reference parameters
S01_F0_CONF = 0.30
S01_F0_MAX_GAP_S = 0.030
S01_F0_MAX_JUMP_HZ = 1500.0
MATCH_GRID_S = 0.005
MATCH_MIN_OV = 0.50
MATCH_PRIMARY_TOL_HZ = 500.0
MATCH_SENS_TOLS_HZ = (250.0, 500.0, 1000.0)
FRAG_MIN_OV_S = 0.015

# Pre-registered verdict thresholds
SUP_REC_MIN = 0.40
SUP_GAIN_OVER_T1_MIN = 0.15
SUP_PREC_HARM_MIN = 0.65
SUP_PREC_RAW_MIN = 0.55
SUP_MED_HZ_MAX = 150.0
SUP_FA_MIN_MAX = 3.0
SUP_LOFO_REC_MIN = 0.35
REF_REC_MAX = 0.25
REF_MED_HZ_MIN = 250.0
REF_PREC_HARM_MAX = 0.40
REF_FA_MIN_MIN = 10.0

EVAL_FILES = [
    ("palmyra", "evaluation/tursiops_truncatus-palmyra/FS480Palmyra070924x03x0002"),
    ("palmyra", "evaluation/tursiops_truncatus-palmyra/palmyra072006-060808-001522"),
    ("palmyra", "evaluation/tursiops_truncatus-palmyra/palmyra072006-060808-234000"),
    ("socal", "evaluation/tursiops_truncatus-socal/B14h20m06s08jan2011y"),
    ("socal", "evaluation/tursiops_truncatus-socal/CC0704-TA15-070406-140350"),
    ("socal", "evaluation/tursiops_truncatus-socal/CC0808-TA12-080820-154920"),
]

EMPTY_DEV_FILES = [
    "development/bottlenose/Qx-Tt-SC03-TAT03-060513-212000",
    "development/bottlenose/Qx-Tt-SCI0608-Ziph-060819-072558",
]


@dataclass(frozen=True)
class TracedContour:
    times: np.ndarray
    freqs: np.ndarray
    med_score: float

    @property
    def t0(self) -> float:
        return float(self.times[0])

    @property
    def t1(self) -> float:
        return float(self.times[-1])

    @property
    def dur(self) -> float:
        return float(self.times[-1] - self.times[0])


@dataclass(frozen=True)
class GTContour:
    times: np.ndarray
    freqs: np.ndarray

    @property
    def t0(self) -> float:
        return float(self.times[0])

    @property
    def t1(self) -> float:
        return float(self.times[-1])

    @property
    def dur(self) -> float:
        return float(self.times[-1] - self.times[0])


def load_dclde_ann_module():
    ann_path = Path(__file__).resolve().parent / "dclde_ann.py"
    spec = importlib.util.spec_from_file_location("dclde_ann", ann_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load experiments/dclde_ann.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dclde_ann"] = mod
    spec.loader.exec_module(mod)
    return mod


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def verify_digest(path: Path, expected: str, label: str) -> None:
    if not path.exists():
        sys.exit(f"Missing required file for {label}: {path.name}")
    got = sha256_file(path)
    if got != expected:
        sys.exit(f"SHA-256 mismatch for {label} ({path.name}): got {got}, expected {expected}")


def read_manifest(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with path.open("r", newline="") as f:
        for row in csv.DictReader(f):
            out[row["path"]] = row["sha256"]
    return out


def load_resampled(path: Path) -> tuple[np.ndarray, int, float]:
    x, sr = sf.read(path, dtype="float64", always_2d=False)
    if x.ndim > 1:
        x = x.mean(axis=1)
    dur_s = len(x) / float(sr)
    if sr == TARGET_SR:
        y = x
    elif sr == 192000:
        y = signal.resample_poly(x, 1, 2)
    elif sr == 44100:
        y = signal.resample_poly(x, 320, 147)
    else:
        g = gcd(TARGET_SR, sr)
        y = signal.resample_poly(x, TARGET_SR // g, sr // g)
    return y, sr, dur_s


def compute_stft(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    f, t, z = signal.stft(
        x,
        fs=TARGET_SR,
        window="hann",
        nperseg=NPERSEG,
        noverlap=NPERSEG - HOP,
        boundary=None,
        padded=False,
    )
    band = (f >= F_LO) & (f <= F_HI)
    p = (10.0 * np.log10(np.abs(z[band]) ** 2 + 1e-18)).astype(np.float32)
    return f[band].astype(np.float64), t.astype(np.float64), p


def whiten_t1(p: np.ndarray) -> np.ndarray:
    bg = ndimage.median_filter(p, size=(T2_MED_BINS, 1), mode="reflect")
    w = p - bg
    return ndimage.median_filter(w, size=(1, T2_T_MED), mode="reflect")


def preprocess_t2(
    p: np.ndarray,
    t: np.ndarray,
    use_temp_detrend: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Long-window temporal stationary-line subtraction + freq whitening + 3-frame click median + MAD-CFAR."""
    n_f, n_t = p.shape
    dur_s = float(t[-1] - t[0]) if n_t > 1 else 0.0

    if use_temp_detrend and dur_s >= 5.0 and n_t >= 200:
        centers = np.arange(t[0] + T2_BLOCK_STEP_S * 0.5, t[-1] + 1e-9, T2_BLOCK_STEP_S)
        if len(centers) == 0:
            centers = np.array([0.5 * (t[0] + t[-1])])
        bg_blocks = np.empty((n_f, len(centers)), dtype=np.float32)
        half = 0.5 * T2_BLOCK_WIN_S
        for ci, tc in enumerate(centers):
            i0 = int(np.searchsorted(t, tc - half, side="left"))
            i1 = int(np.searchsorted(t, tc + half, side="right"))
            if i1 - i0 < 50:
                i0, i1 = 0, n_t
            bg_blocks[:, ci] = np.median(p[:, i0:i1], axis=1)
        if len(centers) == 1:
            p_dt = p - bg_blocks[:, [0]]
        else:
            idx_hi = np.clip(np.searchsorted(centers, t, side="right"), 1, len(centers) - 1)
            idx_lo = idx_hi - 1
            t_lo = centers[idx_lo]
            t_hi = centers[idx_hi]
            alpha = np.clip((t - t_lo) / np.maximum(t_hi - t_lo, 1e-9), 0.0, 1.0).astype(np.float32)
            bg_t = (1.0 - alpha[None, :]) * bg_blocks[:, idx_lo] + alpha[None, :] * bg_blocks[:, idx_hi]
            p_dt = p - bg_t
    else:
        p_dt = p

    bg_f = ndimage.median_filter(p_dt, size=(T2_MED_BINS, 1), mode="reflect")
    w = p_dt - bg_f
    s = ndimage.median_filter(w, size=(1, T2_T_MED), mode="reflect")

    frame_med = np.median(s, axis=0, keepdims=True)
    mad = np.median(np.abs(s - frame_med), axis=0) * 1.4826
    if n_t >= 25:
        sigma = ndimage.median_filter(mad, size=min(T2_SIGMA_SMOOTH, n_t | 1), mode="reflect")
    else:
        sigma = np.full(n_t, float(np.median(mad)), dtype=np.float32)
    sigma = np.maximum(sigma, T2_SIGMA_FLOOR).astype(np.float32)
    z = (s - frame_med) / sigma[None, :]
    return s, z


def stitch_contours(
    contours: list[TracedContour],
    max_gap_s: float = T2_STITCH_GAP_S,
    max_df_hz: float = T2_STITCH_DF_HZ,
) -> list[TracedContour]:
    """Iteratively stitch fragments separated by brief fades with smooth frequency continuation."""
    if len(contours) <= 1:
        return contours
    items = sorted(contours, key=lambda c: (c.t0, c.t1, float(c.freqs[0])))
    merged = True
    while merged:
        merged = False
        best_pair: tuple[int, int] | None = None
        best_cost = np.inf
        for i in range(len(items)):
            a = items[i]
            k_a = min(4, len(a.times))
            dt_a = float(a.times[-1] - a.times[-k_a])
            slope_a = float(a.freqs[-1] - a.freqs[-k_a]) / dt_a if dt_a > 1e-6 else 0.0
            slope_a = max(-40000.0, min(40000.0, slope_a))
            for j in range(i + 1, len(items)):
                b = items[j]
                gap = b.t0 - a.t1
                if gap > max_gap_s:
                    break
                if gap <= 0.0:
                    continue
                k_b = min(4, len(b.times))
                dt_b = float(b.times[k_b - 1] - b.times[0])
                slope_b = float(b.freqs[k_b - 1] - b.freqs[0]) / dt_b if dt_b > 1e-6 else 0.0
                slope_b = max(-40000.0, min(40000.0, slope_b))

                f_pred_b0 = float(a.freqs[-1]) + 0.5 * slope_a * gap
                f_pred_a1 = float(b.freqs[0]) - 0.5 * slope_b * gap
                err1 = abs(f_pred_b0 - float(b.freqs[0]))
                err2 = abs(f_pred_a1 - float(a.freqs[-1]))
                err_raw = abs(float(b.freqs[0]) - float(a.freqs[-1]))
                if max(err1, err2) <= max_df_hz and err_raw <= max_df_hz * 1.5:
                    cost = 0.5 * (err1 + err2) + 2000.0 * gap
                    if cost < best_cost:
                        best_cost = cost
                        best_pair = (i, j)
        if best_pair is not None:
            i, j = best_pair
            a, b = items[i], items[j]
            new_t = np.concatenate([a.times, b.times])
            new_f = np.concatenate([a.freqs, b.freqs])
            new_sc = float(0.5 * (a.med_score + b.med_score))
            items[i] = TracedContour(new_t, new_f, new_sc)
            del items[j]
            merged = True
    items.sort(key=lambda c: (c.t0, c.t1, float(c.freqs[0])))
    return items


def trace_multiridge(
    fb: np.ndarray,
    t: np.ndarray,
    score_map: np.ndarray,
    th: float,
    hyst: float,
    stitch: bool,
) -> list[TracedContour]:
    """Slope-assisted multi-ridge tonal contour linker (shared by T1_fixed and T2)."""
    th_cont = th - hyst
    th_seed = th
    th_track_med = th
    n_f, n_t = score_map.shape
    if n_t == 0 or n_f < 3:
        return []
    df_bin = float(fb[1] - fb[0])
    active: list[dict] = []
    finished: list[dict] = []

    for j in range(n_t):
        col = score_map[:, j]
        is_peak = np.zeros(n_f, dtype=bool)
        is_peak[1:-1] = (col[1:-1] > col[:-2]) & (col[1:-1] >= col[2:]) & (col[1:-1] >= th_cont)
        idxs = np.flatnonzero(is_peak)
        peaks: list[tuple[float, float]] = []
        if len(idxs) > 0:
            order = idxs[np.argsort(-col[idxs], kind="mergesort")]
            chosen: list[int] = []
            for k in order:
                ki = int(k)
                if all(abs(ki - c) >= T2_MIN_SEP_BINS for c in chosen):
                    chosen.append(ki)
                    y0, y1, y2 = float(col[ki - 1]), float(col[ki]), float(col[ki + 1])
                    denom = y0 - 2.0 * y1 + y2
                    delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-12 else 0.0
                    delta = max(-0.5, min(0.5, delta))
                    peaks.append((float(fb[ki]) + delta * df_bin, y1))
                    if len(peaks) >= T2_K_MAX:
                        break

        still_active: list[dict] = []
        for tr in active:
            if j - tr["last_frame"] > T2_MAX_GAP + 1:
                finished.append(tr)
            else:
                still_active.append(tr)
        active = still_active

        matched_tr: set[int] = set()
        matched_pk: set[int] = set()
        if active and peaks:
            pairs: list[tuple[float, int, int]] = []
            for ti, tr in enumerate(active):
                gap = j - tr["last_frame"]
                max_df = T2_DF_MAX_HZ * gap
                f_last = tr["freqs"][-1]
                if len(tr["freqs"]) >= 2:
                    dt_prev = tr["frames"][-1] - tr["frames"][-2]
                    slope = (tr["freqs"][-1] - tr["freqs"][-2]) / max(1, dt_prev)
                    slope = max(-T2_DF_MAX_HZ, min(T2_DF_MAX_HZ, slope))
                    f_pred = f_last + 0.5 * slope * gap
                else:
                    f_pred = f_last
                for pi, (fp, _sc) in enumerate(peaks):
                    diff_pred = abs(fp - f_pred)
                    if diff_pred <= max_df and abs(fp - f_last) <= max_df * 1.5:
                        pairs.append((diff_pred, ti, pi))
            pairs.sort(key=lambda item: (item[0], item[1], item[2]))
            for _diff, ti, pi in pairs:
                if ti not in matched_tr and pi not in matched_pk:
                    matched_tr.add(ti)
                    matched_pk.add(pi)
                    fp, sc = peaks[pi]
                    tr = active[ti]
                    tr["frames"].append(j)
                    tr["times"].append(float(t[j]))
                    tr["freqs"].append(fp)
                    tr["scores"].append(sc)
                    tr["last_frame"] = j

        for pi, (fp, sc) in enumerate(peaks):
            if pi not in matched_pk and sc >= th_seed:
                active.append(
                    {
                        "frames": [j],
                        "times": [float(t[j])],
                        "freqs": [fp],
                        "scores": [sc],
                        "last_frame": j,
                    }
                )

    finished.extend(active)
    out: list[TracedContour] = []
    for tr in finished:
        n = len(tr["times"])
        if n < 5:
            continue
        dur = tr["times"][-1] - tr["times"][0]
        if dur < MIN_DUR_S:
            continue
        expected_n = (tr["frames"][-1] - tr["frames"][0]) + 1
        if n / expected_n < T2_MIN_DENSITY:
            continue
        med_sc = float(np.median(tr["scores"]))
        if med_sc < th_track_med:
            continue
        freqs = np.asarray(tr["freqs"], dtype=np.float64)
        d2 = np.abs(freqs[1:-1] - 0.5 * (freqs[:-2] + freqs[2:]))
        if float(np.median(d2)) > T2_MAX_JITTER_HZ:
            continue
        freqs = signal.medfilt(freqs, 3).astype(np.float64)
        out.append(TracedContour(np.asarray(tr["times"], dtype=np.float64), freqs, med_sc))

    if stitch:
        out = stitch_contours(out)
    out.sort(key=lambda c: (c.t0, c.t1, float(c.freqs[0])))
    return out


def trace_b0(fb: np.ndarray, t: np.ndarray, p: np.ndarray) -> list[TracedContour]:
    """Single-peak energy-gated baseline rival (B0, identical to H18)."""
    _n_f, n_t = p.shape
    if n_t == 0:
        return []
    k_max = np.argmax(p, axis=0)
    peak_db = p[k_max, np.arange(n_t)]
    mean_db = p.mean(axis=0)
    excess = peak_db - mean_db
    active = excess >= B0_TH_DB
    freqs_all = fb[k_max]

    out: list[TracedContour] = []
    cur_t: list[float] = []
    cur_f: list[float] = []
    cur_e: list[float] = []

    def flush():
        if len(cur_t) >= 5 and (cur_t[-1] - cur_t[0]) >= MIN_DUR_S:
            out.append(
                TracedContour(
                    np.asarray(cur_t, dtype=np.float64),
                    np.asarray(cur_f, dtype=np.float64),
                    float(np.median(cur_e)),
                )
            )

    for j in range(n_t):
        if active[j]:
            fj = float(freqs_all[j])
            if cur_t and abs(fj - cur_f[-1]) > B0_DF_MAX_HZ:
                flush()
                cur_t, cur_f, cur_e = [float(t[j])], [fj], [float(excess[j])]
            else:
                cur_t.append(float(t[j]))
                cur_f.append(fj)
                cur_e.append(float(excess[j]))
        else:
            if cur_t:
                flush()
                cur_t, cur_f, cur_e = [], [], []
    if cur_t:
        flush()
    out.sort(key=lambda c: (c.t0, c.t1, float(c.freqs[0])))
    return out


def qualify_dclde_contours(raw_contours) -> tuple[list[GTContour], int]:
    kept: list[GTContour] = []
    abstained = 0
    for c in raw_contours:
        ts = np.asarray(c.times, dtype=np.float64)
        fs = np.asarray(c.freqs, dtype=np.float64)
        in_band = (fs >= F_LO) & (fs <= F_HI)
        ts, fs = ts[in_band], fs[in_band]
        if len(ts) < 2:
            abstained += 1
            continue
        order = np.argsort(ts, kind="mergesort")
        ts, fs = ts[order], fs[order]
        uniq_t, inv = np.unique(ts, return_inverse=True)
        if len(uniq_t) < len(ts):
            ts = uniq_t
            fs = np.bincount(inv, weights=fs) / np.bincount(inv)
        if len(ts) < 2 or float(ts[-1] - ts[0]) < MIN_DUR_S:
            abstained += 1
            continue
        kept.append(GTContour(ts, fs))
    kept.sort(key=lambda g: (g.t0, g.t1, float(g.freqs[0])))
    return kept, abstained


def segment_s01_f0(times: np.ndarray, freqs: np.ndarray) -> list[GTContour]:
    segs: list[GTContour] = []
    if len(times) < 5:
        return segs
    start = 0
    for i in range(1, len(times)):
        if (times[i] - times[i - 1] > S01_F0_MAX_GAP_S) or (abs(freqs[i] - freqs[i - 1]) > S01_F0_MAX_JUMP_HZ):
            if i - start >= 5 and float(times[i - 1] - times[start]) >= MIN_DUR_S:
                segs.append(GTContour(times[start:i].copy(), freqs[start:i].copy()))
            start = i
    if len(times) - start >= 5 and float(times[-1] - times[start]) >= MIN_DUR_S:
        segs.append(GTContour(times[start:].copy(), freqs[start:].copy()))
    return segs


def overlap_grid(ov0: float, ov1: float) -> np.ndarray:
    if ov1 - ov0 < MATCH_GRID_S:
        return np.array([ov0, ov1], dtype=np.float64)
    return np.arange(ov0, ov1 + 1e-9, MATCH_GRID_S, dtype=np.float64)


def pair_errors(gt: GTContour, tr: TracedContour, harmonic_mult: float = 1.0) -> tuple[float, float, float]:
    ov0 = max(gt.t0, tr.t0)
    ov1 = min(gt.t1, tr.t1)
    ov_dur = ov1 - ov0
    if ov_dur <= 0.0:
        return 0.0, np.inf, np.inf
    grid = overlap_grid(ov0, ov1)
    fg = np.interp(grid, gt.times, gt.freqs) * harmonic_mult
    ft = np.interp(grid, tr.times, tr.freqs)
    err_hz = float(np.median(np.abs(ft - fg)))
    err_st = float(np.median(np.abs(12.0 * np.log2(np.maximum(ft, 1.0) / np.maximum(fg, 1.0)))))
    return ov_dur, err_hz, err_st


def evaluate_contours(gt_list: list[GTContour], tr_list: list[TracedContour]) -> dict:
    n_gt = len(gt_list)
    n_tr = len(tr_list)
    tr_t0 = np.array([c.t0 for c in tr_list], dtype=np.float64)
    tr_t1 = np.array([c.t1 for c in tr_list], dtype=np.float64)

    hits_by_tol = {tol: 0 for tol in MATCH_SENS_TOLS_HZ}
    best_err_hz_500: list[float] = []
    best_err_st_500: list[float] = []
    best_cov_500: list[float] = []
    union_cov_500: list[float] = []
    frags_500: list[int] = []
    gt_matched_flags: list[bool] = []
    gt_frag_counts: list[int] = []

    tr_is_tp_500 = np.zeros(n_tr, dtype=bool)
    tr_is_harm_sc = np.zeros(n_tr, dtype=bool)
    tr_is_harm_2x = np.zeros(n_tr, dtype=bool)
    tr_is_harm_3x = np.zeros(n_tr, dtype=bool)

    for gt in gt_list:
        if n_tr == 0:
            gt_matched_flags.append(False)
            gt_frag_counts.append(0)
            continue
        cand_idxs = np.flatnonzero((tr_t1 > gt.t0) & (tr_t0 < gt.t1))
        if len(cand_idxs) == 0:
            gt_matched_flags.append(False)
            gt_frag_counts.append(0)
            continue

        hit_tol = {tol: False for tol in MATCH_SENS_TOLS_HZ}
        best_e_hz = np.inf
        best_e_st = np.inf
        best_cov = 0.0
        n_frags = 0
        gt_grid = overlap_grid(gt.t0, gt.t1)
        union_mask = np.zeros(len(gt_grid), dtype=bool)

        for ti in cand_idxs:
            tr = tr_list[int(ti)]
            ov_dur, err_hz, err_st = pair_errors(gt, tr, harmonic_mult=1.0)
            if ov_dur <= 0.0:
                continue
            cov_gt = ov_dur / gt.dur
            cov_tr = ov_dur / tr.dur
            for tol in MATCH_SENS_TOLS_HZ:
                if cov_gt >= MATCH_MIN_OV and err_hz <= tol:
                    hit_tol[tol] = True
            if err_hz <= MATCH_PRIMARY_TOL_HZ:
                if ov_dur >= FRAG_MIN_OV_S:
                    n_frags += 1
                    ov0, ov1 = max(gt.t0, tr.t0), min(gt.t1, tr.t1)
                    union_mask |= (gt_grid >= ov0 - 1e-9) & (gt_grid <= ov1 + 1e-9)
                if cov_gt >= MATCH_MIN_OV and err_hz < best_e_hz:
                    best_e_hz, best_e_st, best_cov = err_hz, err_st, cov_gt
                if cov_tr >= MATCH_MIN_OV:
                    tr_is_tp_500[int(ti)] = True
            if cov_tr >= MATCH_MIN_OV:
                for m in (2.0, 3.0):
                    _ov, h_err_hz, _hst = pair_errors(gt, tr, harmonic_mult=m)
                    if h_err_hz <= MATCH_PRIMARY_TOL_HZ * m:
                        tr_is_harm_sc[int(ti)] = True
                        if m == 2.0:
                            tr_is_harm_2x[int(ti)] = True
                        else:
                            tr_is_harm_3x[int(ti)] = True

        for tol in MATCH_SENS_TOLS_HZ:
            if hit_tol[tol]:
                hits_by_tol[tol] += 1
        matched = hit_tol[MATCH_PRIMARY_TOL_HZ]
        gt_matched_flags.append(matched)
        gt_frag_counts.append(n_frags)
        if matched:
            best_err_hz_500.append(best_e_hz)
            best_err_st_500.append(best_e_st)
            best_cov_500.append(best_cov)
            union_cov_500.append(float(union_mask.mean()))
            frags_500.append(n_frags)

    harm_only = tr_is_harm_sc & (~tr_is_tp_500)
    harm_2x = tr_is_harm_2x & (~tr_is_tp_500)
    harm_3x = tr_is_harm_3x & (~tr_is_tp_500) & (~harm_2x)
    return {
        "n_gt": n_gt,
        "n_tr": n_tr,
        "hits_250": hits_by_tol[250.0],
        "hits_500": hits_by_tol[500.0],
        "hits_1000": hits_by_tol[1000.0],
        "tp_seg_500": int(tr_is_tp_500.sum()),
        "harm_sc": int(harm_only.sum()),
        "harm_2x": int(harm_2x.sum()),
        "harm_3x": int(harm_3x.sum()),
        "unmatched": int(n_tr - int(tr_is_tp_500.sum()) - int(harm_only.sum())),
        "err_hz": best_err_hz_500,
        "err_st": best_err_st_500,
        "best_cov": best_cov_500,
        "union_cov": union_cov_500,
        "frags": frags_500,
        "gt_matched_flags": gt_matched_flags,
        "gt_frag_counts": gt_frag_counts,
    }


def summarize_eval(res_list: list[dict]) -> dict:
    n_gt = sum(r["n_gt"] for r in res_list)
    n_tr = sum(r["n_tr"] for r in res_list)
    hits_250 = sum(r["hits_250"] for r in res_list)
    hits_500 = sum(r["hits_500"] for r in res_list)
    hits_1000 = sum(r["hits_1000"] for r in res_list)
    tp_seg = sum(r["tp_seg_500"] for r in res_list)
    harm_sc = sum(r["harm_sc"] for r in res_list)
    harm_2x = sum(r["harm_2x"] for r in res_list)
    harm_3x = sum(r["harm_3x"] for r in res_list)
    unm = sum(r["unmatched"] for r in res_list)
    errs_hz = [x for r in res_list for x in r["err_hz"]]
    errs_st = [x for r in res_list for x in r["err_st"]]
    bcov = [x for r in res_list for x in r["best_cov"]]
    ucov = [x for r in res_list for x in r["union_cov"]]
    frags = [x for r in res_list for x in r["frags"]]

    def med_iqr(vals: list[float]) -> tuple[float, float]:
        if not vals:
            return float("nan"), float("nan")
        arr = np.asarray(vals, dtype=np.float64)
        return float(np.median(arr)), float(np.percentile(arr, 75) - np.percentile(arr, 25))

    med_hz, iqr_hz = med_iqr(errs_hz)
    med_st, iqr_st = med_iqr(errs_st)
    return {
        "n_gt": n_gt,
        "n_tr": n_tr,
        "hits_250": hits_250,
        "hits_500": hits_500,
        "hits_1000": hits_1000,
        "rec_250": hits_250 / n_gt if n_gt else float("nan"),
        "rec_500": hits_500 / n_gt if n_gt else float("nan"),
        "rec_1000": hits_1000 / n_gt if n_gt else float("nan"),
        "tp_seg": tp_seg,
        "prec_raw": tp_seg / n_tr if n_tr else float("nan"),
        "prec_1to1": hits_500 / n_tr if n_tr else float("nan"),
        "harm_sc": harm_sc,
        "harm_2x": harm_2x,
        "harm_3x": harm_3x,
        "unmatched": unm,
        "prec_harm_sc": (tp_seg + harm_sc) / n_tr if n_tr else float("nan"),
        "med_hz": med_hz,
        "iqr_hz": iqr_hz,
        "med_st": med_st,
        "iqr_st": iqr_st,
        "med_bcov": float(np.median(bcov)) if bcov else float("nan"),
        "med_ucov": float(np.median(ucov)) if ucov else float("nan"),
        "mean_frag": float(np.mean(frags)) if frags else float("nan"),
    }


def plain_loop_verify(
    per_file_gt: list[list[GTContour]],
    per_file_tr: list[list[TracedContour]],
) -> tuple[float, float, float]:
    """Independent plain-loop contour matcher (zero shared code with evaluate_contours)."""
    tot_gt = 0
    tot_hits = 0
    tot_tr = 0
    tot_tp = 0
    best_errs: list[float] = []
    for gts, trs in zip(per_file_gt, per_file_tr):
        tot_gt += len(gts)
        tot_tr += len(trs)
        tp_flags = [False] * len(trs)
        for gt in gts:
            gdur = float(gt.times[-1] - gt.times[0])
            best_e = None
            for j, tr in enumerate(trs):
                ov0 = max(float(gt.times[0]), float(tr.times[0]))
                ov1 = min(float(gt.times[-1]), float(tr.times[-1]))
                if ov1 <= ov0:
                    continue
                ov = ov1 - ov0
                grid = [ov0, ov1] if ov < MATCH_GRID_S else list(np.arange(ov0, ov1 + 1e-9, MATCH_GRID_S))
                diffs = [abs(float(np.interp(x, tr.times, tr.freqs)) - float(np.interp(x, gt.times, gt.freqs))) for x in grid]
                med_e = float(np.median(diffs))
                if med_e <= MATCH_PRIMARY_TOL_HZ:
                    if ov / gdur >= MATCH_MIN_OV:
                        if best_e is None or med_e < best_e:
                            best_e = med_e
                    if ov / float(tr.times[-1] - tr.times[0]) >= MATCH_MIN_OV:
                        tp_flags[j] = True
            if best_e is not None:
                tot_hits += 1
                best_errs.append(best_e)
        tot_tp += sum(1 for f in tp_flags if f)
    rec = tot_hits / tot_gt if tot_gt else float("nan")
    prec = tot_tp / tot_tr if tot_tr else float("nan")
    med_hz = float(np.median(best_errs)) if best_errs else float("nan")
    return rec, prec, med_hz


def run_s01_test(cls_dir: Path, det_dir: Path) -> None:
    print("## 1. In-Domain Held-Out Check (`S01` OpenWhistle `test`)")
    det_df = pd.read_csv(det_dir / "labels.csv")
    det_test = det_df[det_df["split"] == "test"].reset_index(drop=True)
    cls_df = pd.read_csv(cls_dir / "labels.csv")
    cls_test = cls_df[cls_df["split"] == "test"].reset_index(drop=True)
    f0_df = pd.read_csv(cls_dir / "f0.csv")
    f0_test = f0_df[f0_df["split"] == "test"]
    f0_by_idx: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    for idx_val, g in f0_test.groupby("index", sort=False):
        keep = (g["f0_conf"] >= S01_F0_CONF) & (g["f0_hz"] > 0)
        if int(keep.sum()) >= 5:
            f0_by_idx[int(idx_val)] = (g.loc[keep, "f0_time"].to_numpy(float), g.loc[keep, "f0_hz"].to_numpy(float))

    # Detection test clips (420 pos, 420 neg)
    det_hits = {name: [0, 0, 0] for name in ("T2", "T1_fixed", "B0")}  # [tp, fp, n_fa_contours]
    n_pos = int((det_test["binary_label"] == 1).sum())
    n_neg = int((det_test["binary_label"] == 0).sum())
    neg_dur_min = (n_neg * 0.5) / 60.0
    for row in det_test.itertuples(index=False):
        y, _, _ = load_resampled(det_dir / row.file)
        fb, t, p = compute_stft(y)
        _s2, z2 = preprocess_t2(p, t, use_temp_detrend=True)
        s1 = whiten_t1(p)
        outs = {
            "T2": trace_multiridge(fb, t, z2, T2_Z_TH, T2_Z_HYST, stitch=True),
            "T1_fixed": trace_multiridge(fb, t, s1, T1_TH_DB, T1_HYST_DB, stitch=False),
            "B0": trace_b0(fb, t, p),
        }
        for name, trs in outs.items():
            if int(row.binary_label) == 1:
                if trs:
                    det_hits[name][0] += 1
            else:
                if trs:
                    det_hits[name][1] += 1
                    det_hits[name][2] += len(trs)

    # Classification test clips
    cls_res = {name: [] for name in ("T2", "T1_fixed", "B0")}
    qual_clips = 0
    abstained_clips = 0
    for row in cls_test.itertuples(index=False):
        idx_val = int(row.index)
        if idx_val not in f0_by_idx:
            abstained_clips += 1
            continue
        ts, fs = f0_by_idx[idx_val]
        segs = segment_s01_f0(ts, fs)
        if not segs:
            abstained_clips += 1
            continue
        qual_clips += 1
        y, _, _ = load_resampled(cls_dir / row.file)
        fb, t, p = compute_stft(y)
        _s2, z2 = preprocess_t2(p, t, use_temp_detrend=True)
        s1 = whiten_t1(p)
        cls_res["T2"].append(evaluate_contours(segs, trace_multiridge(fb, t, z2, T2_Z_TH, T2_Z_HYST, stitch=True)))
        cls_res["T1_fixed"].append(evaluate_contours(segs, trace_multiridge(fb, t, s1, T1_TH_DB, T1_HYST_DB, stitch=False)))
        cls_res["B0"].append(evaluate_contours(segs, trace_b0(fb, t, p)))

    print(f"Classification test clips: {qual_clips} qualifying ({abstained_clips} abstained); Detection test clips: {n_pos} pos / {n_neg} neg.")
    print("| Tracer | DET TPR | DET FPR (FA/min) | CLS Recall <=500Hz (250/1000) | Raw / Harm-Aware Prec | Median Hz (IQR) | Cov (best/union) | Mean Frag |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in ("T2", "T1_fixed", "B0"):
        tp, fp, nfa = det_hits[name]
        sm = summarize_eval(cls_res[name])
        print(
            f"| {name} | {tp/n_pos:.3f} | {fp/n_neg:.4f} ({nfa/neg_dur_min:.2f}) | "
            f"{sm['rec_500']:.3f} ({sm['rec_250']:.3f}/{sm['rec_1000']:.3f}) | "
            f"{sm['prec_raw']:.3f} / {sm['prec_harm_sc']:.3f} | "
            f"{sm['med_hz']:.1f} ({sm['iqr_hz']:.1f}) | "
            f"{sm['med_bcov']:.2f} / {sm['med_ucov']:.2f} | {sm['mean_frag']:.2f} |"
        )
    print()


def main(argv: list[str] | None = None) -> int:
    t_start = time.monotonic()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("s01_cls", type=Path)
    p.add_argument("s01_det", type=Path)
    p.add_argument("s02", type=Path)
    a = p.parse_args(argv)

    # Verify all 6 input manifests / tables
    verify_digest(a.s01_cls / "labels.csv", EXPECTED_SHA256["s01_cls_labels"], "s01_cls_labels")
    verify_digest(a.s01_cls / "f0.csv", EXPECTED_SHA256["s01_cls_f0"], "s01_cls_f0")
    verify_digest(a.s01_det / "labels.csv", EXPECTED_SHA256["s01_det_labels"], "s01_det_labels")
    verify_digest(a.s02 / "manifest-2011.csv", EXPECTED_SHA256["s02_manifest_2011"], "s02_manifest_2011")
    verify_digest(a.s02 / "manifest-eval-wavs.csv", EXPECTED_SHA256["s02_manifest_eval_wavs"], "s02_manifest_eval_wavs")
    verify_digest(a.s02 / "manifest-empty-dev-wavs.csv", EXPECTED_SHA256["s02_manifest_empty_dev"], "s02_manifest_empty_dev")

    ann_manifest = read_manifest(a.s02 / "manifest-2011.csv")
    eval_wav_manifest = read_manifest(a.s02 / "manifest-eval-wavs.csv")
    empty_wav_manifest = read_manifest(a.s02 / "manifest-empty-dev-wavs.csv")
    dclde_ann = load_dclde_ann_module()

    print("# H19 (`T05` · Stage 1 HEAR): Adaptive Scale-Free Lagoon-to-Wild Pitch-Contour Tracing")
    print(f"- All 6 input manifest/table SHA-256 checksums verified.")
    print(f"- Frozen T2 parameters (calibrated strictly on S01 validation): 15 s rolling temporal median (5 s step), 33-bin freq median, 3-frame click median, 187-frame MAD sigma (floor 1.5 dB), Z_TH={T2_Z_TH}, Z_HYST={T2_Z_HYST}, stitch<={T2_STITCH_GAP_S*1000:.0f} ms / {T2_STITCH_DF_HZ:.0f} Hz.\n")

    run_s01_test(a.s01_cls, a.s01_det)

    # Evaluate on S02 DCLDE 2011 evaluation (6 wild files)
    eval_meta = []
    gt_per_file: list[list[GTContour]] = []
    tr_per_file: dict[str, list[list[TracedContour]]] = {
        "T2": [],
        "T2_nostitch": [],
        "T2_notemp": [],
        "T1_fixed": [],
        "B0": [],
    }
    res_per_file: dict[str, list[dict]] = {k: [] for k in tr_per_file}

    for site, rel_stem in EVAL_FILES:
        ann_rel = f"{rel_stem}.ann"
        wav_rel = f"{rel_stem}.wav"
        verify_digest(a.s02 / ann_rel, ann_manifest[ann_rel], ann_rel)
        verify_digest(a.s02 / wav_rel, eval_wav_manifest[wav_rel], wav_rel)

        _hdr, raw_contours = dclde_ann.read_ann(a.s02 / ann_rel)
        gts, abst = qualify_dclde_contours(raw_contours)
        y, sr, dur_s = load_resampled(a.s02 / wav_rel)
        fb, t, p_stft = compute_stft(y)

        _s2, z2 = preprocess_t2(p_stft, t, use_temp_detrend=True)
        _s2_nt, z2_nt = preprocess_t2(p_stft, t, use_temp_detrend=False)
        s1 = whiten_t1(p_stft)

        tr_t2 = trace_multiridge(fb, t, z2, T2_Z_TH, T2_Z_HYST, stitch=True)
        tr_t2_ns = trace_multiridge(fb, t, z2, T2_Z_TH, T2_Z_HYST, stitch=False)
        tr_t2_nt = trace_multiridge(fb, t, z2_nt, T2_Z_TH, T2_Z_HYST, stitch=True)
        tr_t1 = trace_multiridge(fb, t, s1, T1_TH_DB, T1_HYST_DB, stitch=False)
        tr_b0 = trace_b0(fb, t, p_stft)

        gt_per_file.append(gts)
        eval_meta.append((site, Path(rel_stem).name, dur_s, len(raw_contours), abst, len(gts)))
        for name, trs in (
            ("T2", tr_t2),
            ("T2_nostitch", tr_t2_ns),
            ("T2_notemp", tr_t2_nt),
            ("T1_fixed", tr_t1),
            ("B0", tr_b0),
        ):
            tr_per_file[name].append(trs)
            res_per_file[name].append(evaluate_contours(gts, trs))

    print("## 2. Wild Transfer Evaluation (`S02` DCLDE 2011, 6 Bottlenose Files)")
    tot_dur = sum(m[2] for m in eval_meta)
    tot_raw = sum(m[3] for m in eval_meta)
    tot_abs = sum(m[4] for m in eval_meta)
    tot_gt = sum(m[5] for m in eval_meta)
    print(f"Total audio: {tot_dur:.2f} s ({tot_dur/60:.2f} min); raw .ann contours: {tot_raw}, abstained: {tot_abs}, qualifying GT: {tot_gt}.\n")

    print("### Overall & By Site (`T2` vs `T1_fixed` vs `B0`; plus `T2` component ablations)")
    print("| Scope / Tracer | N_GT | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec (2x/3x) | Median Hz (IQR) | Median st (IQR) | Cov (best/union) | Mean Frag |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    pal_idxs = [i for i, m in enumerate(eval_meta) if m[0] == "palmyra"]
    soc_idxs = [i for i, m in enumerate(eval_meta) if m[0] == "socal"]

    summaries = {}
    for scope_name, idxs in (("Overall", list(range(len(eval_meta)))), ("Palmyra", pal_idxs), ("SoCal", soc_idxs)):
        for name in ("T2", "T1_fixed", "B0") + (("T2_nostitch", "T2_notemp") if scope_name == "Overall" else ()):
            sm = summarize_eval([res_per_file[name][i] for i in idxs])
            summaries[(scope_name, name)] = sm
            print(
                f"| {scope_name} `{name}` | {sm['n_gt']} | {sm['n_tr']} | "
                f"{sm['rec_500']:.3f} ({sm['rec_250']:.3f}/{sm['rec_1000']:.3f}) | "
                f"{sm['prec_raw']:.3f} / {sm['prec_1to1']:.3f} / {sm['prec_harm_sc']:.3f} ({sm['harm_2x']}/{sm['harm_3x']}) | "
                f"{sm['med_hz']:.1f} ({sm['iqr_hz']:.1f}) | {sm['med_st']:.2f} ({sm['iqr_st']:.2f}) | "
                f"{sm['med_bcov']:.2f} / {sm['med_ucov']:.2f} | {sm['mean_frag']:.2f} |"
            )

    print("\n### Per-File Breakdown (`S02` Evaluation)")
    print("| File | Site | Dur (s) | GT (Raw/Abs) | T2 Tr | T2 Rec | T2 P_raw | T2 P_harm | T2 Hz | T2 Frg | T1 Rec | B0 Rec | T2-T1 |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    t2_beats_both_files = 0
    for i, (site, fname, dur_s, nraw, nabs, ngt) in enumerate(eval_meta):
        s_t2 = summarize_eval([res_per_file["T2"][i]])
        s_t1 = summarize_eval([res_per_file["T1_fixed"][i]])
        s_b0 = summarize_eval([res_per_file["B0"][i]])
        if s_t2["rec_500"] > s_t1["rec_500"] and s_t2["rec_500"] > s_b0["rec_500"]:
            t2_beats_both_files += 1
        print(
            f"| {fname} | {site} | {dur_s:.1f} | {ngt} ({nraw}/{nabs}) | {s_t2['n_tr']} | "
            f"{s_t2['rec_500']:.3f} | {s_t2['prec_raw']:.3f} | {s_t2['prec_harm_sc']:.3f} | "
            f"{s_t2['med_hz']:.1f} | {s_t2['mean_frag']:.2f} | {s_t1['rec_500']:.3f} | {s_b0['rec_500']:.3f} | "
            f"{s_t2['rec_500'] - s_t1['rec_500']:+.3f} |"
        )

    # Leave-one-file-out
    lofo_t2_rec, lofo_t2_pr, lofo_t2_ph, lofo_t2_hz = [], [], [], []
    lofo_order_ok = True
    for drop_i in range(len(eval_meta)):
        keep = [i for i in range(len(eval_meta)) if i != drop_i]
        s2 = summarize_eval([res_per_file["T2"][i] for i in keep])
        s1 = summarize_eval([res_per_file["T1_fixed"][i] for i in keep])
        s0 = summarize_eval([res_per_file["B0"][i] for i in keep])
        lofo_t2_rec.append(s2["rec_500"])
        lofo_t2_pr.append(s2["prec_raw"])
        lofo_t2_ph.append(s2["prec_harm_sc"])
        lofo_t2_hz.append(s2["med_hz"])
        if not (s2["rec_500"] >= SUP_LOFO_REC_MIN and s2["rec_500"] > s1["rec_500"] > s0["rec_500"]):
            lofo_order_ok = False
    print(
        f"\nLOFO (6 folds) T2: recall {min(lofo_t2_rec):.3f}-{max(lofo_t2_rec):.3f}, "
        f"raw prec {min(lofo_t2_pr):.3f}-{max(lofo_t2_pr):.3f}, "
        f"harm prec {min(lofo_t2_ph):.3f}-{max(lofo_t2_ph):.3f}, "
        f"med Hz {min(lofo_t2_hz):.1f}-{max(lofo_t2_hz):.1f}; all 6 LOFO >= {SUP_LOFO_REC_MIN} & T2>T1>B0: {lofo_order_ok}.\n"
    )

    # Whistle-free wild ocean false-alarm audit
    print("## 3. Whistle-Free Wild Ocean False-Alarm Audit (`S02` Dev, 0 Annotated Whistles)")
    print("| File | Dur (s) | Ann | T2 FA | T2 FA/min | T2 FA/hr | T2_notemp FA/min | T1_fixed FA/min | B0 FA/min |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    wf_dur = 0.0
    wf_fa = {k: 0 for k in ("T2", "T2_notemp", "T1_fixed", "B0")}
    wf_details: list[tuple[str, TracedContour]] = []
    for rel_stem in EMPTY_DEV_FILES:
        ann_rel = f"{rel_stem}.ann"
        wav_rel = f"{rel_stem}.wav"
        verify_digest(a.s02 / ann_rel, ann_manifest[ann_rel], ann_rel)
        verify_digest(a.s02 / wav_rel, empty_wav_manifest[wav_rel], wav_rel)
        _hdr, empty_contours = dclde_ann.read_ann(a.s02 / ann_rel)
        n_ann = len(empty_contours)
        assert n_ann == 0, f"Expected 0 contours in {ann_rel}, got {n_ann}"
        y, sr, dur_s = load_resampled(a.s02 / wav_rel)
        fb, t, p_stft = compute_stft(y)
        _s2, z2 = preprocess_t2(p_stft, t, use_temp_detrend=True)
        _s2_nt, z2_nt = preprocess_t2(p_stft, t, use_temp_detrend=False)
        s1 = whiten_t1(p_stft)

        tr2 = trace_multiridge(fb, t, z2, T2_Z_TH, T2_Z_HYST, stitch=True)
        tr2_nt = trace_multiridge(fb, t, z2_nt, T2_Z_TH, T2_Z_HYST, stitch=True)
        tr1 = trace_multiridge(fb, t, s1, T1_TH_DB, T1_HYST_DB, stitch=False)
        tr0 = trace_b0(fb, t, p_stft)
        wf_dur += dur_s
        wf_fa["T2"] += len(tr2)
        wf_fa["T2_notemp"] += len(tr2_nt)
        wf_fa["T1_fixed"] += len(tr1)
        wf_fa["B0"] += len(tr0)
        for c in tr2:
            wf_details.append((Path(rel_stem).name, c))
        dmin = dur_s / 60.0
        print(
            f"| {Path(rel_stem).name} | {dur_s:.2f} | {n_ann} | {len(tr2)} | {len(tr2)/dmin:.2f} | {len(tr2)/dmin*60:.1f} | "
            f"{len(tr2_nt)/dmin:.2f} | {len(tr1)/dmin:.2f} | {len(tr0)/dmin:.2f} |"
        )
    wf_dmin = wf_dur / 60.0
    t2_fa_min = wf_fa["T2"] / wf_dmin
    print(
        f"| **Pooled (2 files)** | **{wf_dur:.2f}** | **0** | **{wf_fa['T2']}** | **{t2_fa_min:.2f}** | **{t2_fa_min*60:.1f}** | "
        f"**{wf_fa['T2_notemp']/wf_dmin:.2f}** | **{wf_fa['T1_fixed']/wf_dmin:.2f}** | **{wf_fa['B0']/wf_dmin:.2f}** |\n"
    )

    if wf_details:
        print("Whistle-free T2 false alarms (first 10):")
        for fname, c in wf_details[:10]:
            print(f"  - {fname}: t={c.t0:.3f}..{c.t1:.3f}s (dur={c.dur*1000:.0f}ms), f={c.freqs.min():.0f}..{c.freqs.max():.0f} Hz (span={c.freqs.max()-c.freqs.min():.0f} Hz), med_z={c.med_score:.2f}")
        print()

    # Counterexamples (longest missed GT contour & most fragmented matched GT contour under T2)
    longest_miss = None
    most_frag = None
    for i, (_site, fname, *_rest) in enumerate(eval_meta):
        gts = gt_per_file[i]
        flags = res_per_file["T2"][i]["gt_matched_flags"]
        frags = res_per_file["T2"][i]["gt_frag_counts"]
        for gt, fl, fr in zip(gts, flags, frags):
            if not fl:
                if longest_miss is None or gt.dur > longest_miss[0]:
                    longest_miss = (gt.dur, fname, gt.t0, gt.t1, float(gt.freqs.min()), float(gt.freqs.max()))
            else:
                if most_frag is None or fr > most_frag[0]:
                    most_frag = (fr, fname, gt.t0, gt.t1, gt.dur)
    print("## 4. Counterexamples (T2 on `S02` Evaluation)")
    if longest_miss:
        print(f"- Longest missed GT contour: {longest_miss[1]} t={longest_miss[2]:.3f}..{longest_miss[3]:.3f}s (dur={longest_miss[0]:.3f}s, {longest_miss[4]:.0f}..{longest_miss[5]:.0f} Hz)")
    if most_frag:
        print(f"- Most fragmented matched GT contour: {most_frag[1]} t={most_frag[2]:.3f}..{most_frag[3]:.3f}s (dur={most_frag[4]:.3f}s, {most_frag[0]} fragments)")
    print()

    # Independent plain-loop contour-matching verification
    print("## 5. Independent Plain-Loop Verification")
    for name in ("T2", "T1_fixed", "B0"):
        pl_rec, pl_prec, pl_hz = plain_loop_verify(gt_per_file, tr_per_file[name])
        sm = summaries[("Overall", name)]
        assert abs(pl_rec - sm["rec_500"]) < 1e-12, f"Plain-loop recall mismatch for {name}"
        assert abs(pl_prec - sm["prec_raw"]) < 1e-12, f"Plain-loop prec mismatch for {name}"
        assert abs(pl_hz - sm["med_hz"]) < 1e-12, f"Plain-loop Hz mismatch for {name}"
        print(f"- {name}: PASS (rec={pl_rec:.6f}, prec_raw={pl_prec:.6f}, med_hz={pl_hz:.3f})")
    print()

    # Pre-registered verdict
    ov_t2 = summaries[("Overall", "T2")]
    ov_t1 = summaries[("Overall", "T1_fixed")]
    pal_t2, pal_t1, pal_b0 = summaries[("Palmyra", "T2")], summaries[("Palmyra", "T1_fixed")], summaries[("Palmyra", "B0")]
    soc_t2, soc_t1, soc_b0 = summaries[("SoCal", "T2")], summaries[("SoCal", "T1_fixed")], summaries[("SoCal", "B0")]

    c1 = ov_t2["rec_500"] >= SUP_REC_MIN
    c2 = (
        pal_t2["rec_500"] > pal_t1["rec_500"]
        and pal_t2["rec_500"] > pal_b0["rec_500"]
        and soc_t2["rec_500"] > soc_t1["rec_500"]
        and soc_t2["rec_500"] > soc_b0["rec_500"]
        and t2_beats_both_files == len(eval_meta)
        and (ov_t2["rec_500"] - ov_t1["rec_500"]) >= SUP_GAIN_OVER_T1_MIN
    )
    c3 = ov_t2["prec_harm_sc"] >= SUP_PREC_HARM_MIN and ov_t2["prec_raw"] >= SUP_PREC_RAW_MIN
    c4 = ov_t2["med_hz"] <= SUP_MED_HZ_MAX
    c5 = t2_fa_min <= SUP_FA_MIN_MAX
    c6 = lofo_order_ok

    refuted = (
        ov_t2["rec_500"] < REF_REC_MAX
        or ov_t2["med_hz"] > REF_MED_HZ_MIN
        or ov_t2["prec_harm_sc"] < REF_PREC_HARM_MAX
        or t2_fa_min > REF_FA_MIN_MIN
    )
    if c1 and c2 and c3 and c4 and c5 and c6:
        verdict = "supported"
    elif refuted:
        verdict = "refuted"
    else:
        verdict = "inconclusive"

    print("## 6. Pre-Registered Verdict")
    print(f"- C1 (overall recall >= {SUP_REC_MIN}): {ov_t2['rec_500']:.3f} -> {'PASS' if c1 else 'FAIL'}")
    print(f"- C2 (beats T1 & B0 at both sites, 6/6 files, gain >= +{SUP_GAIN_OVER_T1_MIN}): files={t2_beats_both_files}/6, gain={ov_t2['rec_500']-ov_t1['rec_500']:+.3f} -> {'PASS' if c2 else 'FAIL'}")
    print(f"- C3 (harm prec >= {SUP_PREC_HARM_MIN}, raw >= {SUP_PREC_RAW_MIN}): {ov_t2['prec_harm_sc']:.3f} / {ov_t2['prec_raw']:.3f} -> {'PASS' if c3 else 'FAIL'}")
    print(f"- C4 (median Hz <= {SUP_MED_HZ_MAX}): {ov_t2['med_hz']:.1f} Hz -> {'PASS' if c4 else 'FAIL'}")
    print(f"- C5 (whistle-free FA/min <= {SUP_FA_MIN_MAX}): {t2_fa_min:.2f} FA/min -> {'PASS' if c5 else 'FAIL'}")
    print(f"- C6 (6/6 LOFO >= {SUP_LOFO_REC_MIN} & T2>T1>B0): {lofo_order_ok} -> {'PASS' if c6 else 'FAIL'}")
    print(f"plan verdict: {verdict}")
    print(f"runtime_s: {time.monotonic() - t_start:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
