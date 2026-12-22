"""H18 (T05 · Stage 1 HEAR): Lagoon-to-wild pitch-contour tracing and whistle-free false-alarm audit.

Plan: experiments/h18-wild-contour-tracing-plan.md
Track: theories/current/wild-transfer.md

All DSP parameters and thresholds for both the primary multi-ridge tonal contour
tracer (T1) and the single-peak energy-gated baseline rival (B0) were fixed
strictly on OpenWhistle (S01) train and validation splits before inspecting S01
test or any DCLDE 2011 (S02) audio or annotations.

Usage:
    python3 -I experiments/h18_wild_contour_tracing.py \\
        "$D/S01/classification-unbalanced" "$D/S01/detection" "$D/S02"
    # optional: --verify-val   also reprint the S01 validation calibration grid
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

# Expected SHA-256 digests of input tables and manifests
EXPECTED_SHA256 = {
    "s01_cls_labels": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "s01_cls_f0": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
    "s01_det_labels": "e86b0165c8ef9a415af18d2feb1ed6ee7af428f8c572a7545699fb308d178a11",
    "s02_manifest_2011": "0cc292fac087552171ba0166775f6d4746ea8dd504e25edd086737a79357996b",
    "s02_manifest_eval_wavs": "66128a25c82c9377a2c6a9d970b8194942525047c82d02c4017604809a2dc852",
    "s02_manifest_empty_dev": "8de755ba162f8d339f685eee9bcd842fffe43d2d0024fe60fecd144463fce92a",
}

# Frozen front-end parameters (fixed strictly on S01 train/validation)
TARGET_SR = 96000
NPERSEG = 1024
HOP = 256
F_LO = 3000.0
F_HI = 22000.0
MIN_DUR_S = 0.050

# Frozen T1 (Multi-Ridge Tonal Contour Tracer) parameters
T1_MED_BINS = 33
T1_T_MED = 3
T1_TH_DB = 17.0
T1_HYST_DB = 3.0
T1_DF_MAX_HZ = 350.0
T1_MAX_GAP = 4
T1_MIN_SEP_BINS = 4
T1_K_MAX = 8
T1_MIN_DENSITY = 0.70
T1_MAX_JITTER_HZ = 150.0

# Frozen B0 (Single-Peak Energy-Gated Baseline Rival) parameters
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
VERDICT_RECALL_GAIN_MIN = 0.15
VERDICT_RECALL_OVERALL_MIN = 0.35
VERDICT_RECALL_SITE_MIN = 0.25
VERDICT_MED_HZ_MAX = 150.0
VERDICT_FA_MIN_MAX = 5.0
VERDICT_REFUTE_RECALL_MAX = 0.20
VERDICT_REFUTE_MED_HZ_MIN = 250.0
VERDICT_REFUTE_FA_MIN_MIN = 20.0


@dataclass(frozen=True)
class TracedContour:
    times: np.ndarray
    freqs: np.ndarray
    med_snr: float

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


def whiten_and_suppress(p: np.ndarray) -> np.ndarray:
    bg = ndimage.median_filter(p, size=(T1_MED_BINS, 1), mode="reflect")
    w = p - bg
    return ndimage.median_filter(w, size=(1, T1_T_MED), mode="reflect")


def trace_t1(
    fb: np.ndarray,
    t: np.ndarray,
    s: np.ndarray,
    th_db: float = T1_TH_DB,
) -> list[TracedContour]:
    """Primary Multi-Ridge Tonal Contour Tracer (T1)."""
    th_cont = th_db - T1_HYST_DB
    th_seed = th_db
    th_track_med = th_db
    n_f, n_t = s.shape
    if n_t == 0 or n_f < 3:
        return []
    df_bin = float(fb[1] - fb[0])
    active: list[dict] = []
    finished: list[dict] = []

    for j in range(n_t):
        col = s[:, j]
        is_peak = np.zeros(n_f, dtype=bool)
        is_peak[1:-1] = (col[1:-1] > col[:-2]) & (col[1:-1] >= col[2:]) & (col[1:-1] >= th_cont)
        idxs = np.flatnonzero(is_peak)
        peaks: list[tuple[float, float]] = []
        if len(idxs) > 0:
            # Stable descending sort by peak height, tie-break by lower bin index
            order = idxs[np.argsort(-col[idxs], kind="mergesort")]
            chosen: list[int] = []
            for k in order:
                ki = int(k)
                if all(abs(ki - c) >= T1_MIN_SEP_BINS for c in chosen):
                    chosen.append(ki)
                    y0, y1, y2 = float(col[ki - 1]), float(col[ki]), float(col[ki + 1])
                    denom = y0 - 2.0 * y1 + y2
                    delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-12 else 0.0
                    delta = max(-0.5, min(0.5, delta))
                    peaks.append((float(fb[ki]) + delta * df_bin, y1))
                    if len(peaks) >= T1_K_MAX:
                        break

        still_active: list[dict] = []
        for tr in active:
            if j - tr["last_frame"] > T1_MAX_GAP + 1:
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
                max_df = T1_DF_MAX_HZ * gap
                f_last = tr["freqs"][-1]
                if len(tr["freqs"]) >= 2:
                    dt_prev = tr["frames"][-1] - tr["frames"][-2]
                    slope = (tr["freqs"][-1] - tr["freqs"][-2]) / max(1, dt_prev)
                    slope = max(-T1_DF_MAX_HZ, min(T1_DF_MAX_HZ, slope))
                    f_pred = f_last + 0.5 * slope * gap
                else:
                    f_pred = f_last
                for pi, (fp, _snr) in enumerate(peaks):
                    diff_pred = abs(fp - f_pred)
                    if diff_pred <= max_df and abs(fp - f_last) <= max_df * 1.5:
                        pairs.append((diff_pred, ti, pi))
            pairs.sort(key=lambda item: (item[0], item[1], item[2]))
            for _diff, ti, pi in pairs:
                if ti not in matched_tr and pi not in matched_pk:
                    matched_tr.add(ti)
                    matched_pk.add(pi)
                    fp, snr = peaks[pi]
                    tr = active[ti]
                    tr["frames"].append(j)
                    tr["times"].append(float(t[j]))
                    tr["freqs"].append(fp)
                    tr["snrs"].append(snr)
                    tr["last_frame"] = j

        for pi, (fp, snr) in enumerate(peaks):
            if pi not in matched_pk and snr >= th_seed:
                active.append(
                    {
                        "frames": [j],
                        "times": [float(t[j])],
                        "freqs": [fp],
                        "snrs": [snr],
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
        if n / expected_n < T1_MIN_DENSITY:
            continue
        med_snr = float(np.median(tr["snrs"]))
        if med_snr < th_track_med:
            continue
        freqs = np.asarray(tr["freqs"], dtype=np.float64)
        d2 = np.abs(freqs[1:-1] - 0.5 * (freqs[:-2] + freqs[2:]))
        if float(np.median(d2)) > T1_MAX_JITTER_HZ:
            continue
        freqs = signal.medfilt(freqs, 3).astype(np.float64)
        out.append(TracedContour(np.asarray(tr["times"], dtype=np.float64), freqs, med_snr))
    out.sort(key=lambda c: (c.t0, c.t1, float(c.freqs[0])))
    return out


def trace_b0(
    fb: np.ndarray,
    t: np.ndarray,
    p: np.ndarray,
    th_db: float = B0_TH_DB,
) -> list[TracedContour]:
    """Baseline Rival (B0): Single-peak spectral argmax gated by peak-to-band-mean excess."""
    _n_f, n_t = p.shape
    if n_t == 0:
        return []
    k_max = np.argmax(p, axis=0)
    peak_db = p[k_max, np.arange(n_t)]
    mean_db = p.mean(axis=0)
    excess = peak_db - mean_db
    active = excess >= th_db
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
    """Qualify DCLDE .ann contours: restrict to 3-22 kHz, >=2 nodes, in-band duration >= 50 ms."""
    kept: list[GTContour] = []
    abstained = 0
    for c in raw_contours:
        ts = np.asarray(c.times, dtype=np.float64)
        fs = np.asarray(c.freqs, dtype=np.float64)
        in_band = (fs >= F_LO) & (fs <= F_HI)
        ts = ts[in_band]
        fs = fs[in_band]
        if len(ts) < 2:
            abstained += 1
            continue
        order = np.argsort(ts, kind="mergesort")
        ts = ts[order]
        fs = fs[order]
        # Average duplicate timestamps if present
        uniq_t, inv = np.unique(ts, return_inverse=True)
        if len(uniq_t) < len(ts):
            sums = np.bincount(inv, weights=fs)
            cnts = np.bincount(inv)
            ts = uniq_t
            fs = sums / cnts
        if len(ts) < 2 or float(ts[-1] - ts[0]) < MIN_DUR_S:
            abstained += 1
            continue
        kept.append(GTContour(ts, fs))
    kept.sort(key=lambda g: (g.t0, g.t1, float(g.freqs[0])))
    return kept, abstained


def segment_s01_f0(times: np.ndarray, freqs: np.ndarray) -> list[GTContour]:
    """Split OpenWhistle f0 confident frames into continuous >=50 ms tonal segments."""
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
    """Return (ov_dur, med_err_hz, med_err_st) against harmonic_mult * gt.freqs."""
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


def evaluate_contours(
    gt_list: list[GTContour],
    tr_list: list[TracedContour],
) -> dict:
    """Evaluate traced contours against qualifying GT contours using pre-registered rules."""
    n_gt = len(gt_list)
    n_tr = len(tr_list)

    # Index traced contours by start time for fast overlap lookup
    tr_t0 = np.array([c.t0 for c in tr_list], dtype=np.float64)
    tr_t1 = np.array([c.t1 for c in tr_list], dtype=np.float64)

    # Recall and GT-level metrics across tolerances
    hits_by_tol = {tol: 0 for tol in MATCH_SENS_TOLS_HZ}
    best_err_hz_500: list[float] = []
    best_err_st_500: list[float] = []
    best_cov_500: list[float] = []
    union_cov_500: list[float] = []
    frags_500: list[int] = []
    gt_matched_flags_500: list[bool] = []
    gt_frag_counts_500: list[int] = []

    # Precision & harmonic flags per traced contour
    tr_is_tp_500 = np.zeros(n_tr, dtype=bool)
    tr_is_harm_scaled = np.zeros(n_tr, dtype=bool)  # <= 500 * m Hz for m in {2, 3}
    tr_is_harm_strict = np.zeros(n_tr, dtype=bool)  # <= 500 Hz for m in {2, 3}
    tr_is_harm_2x = np.zeros(n_tr, dtype=bool)
    tr_is_harm_3x = np.zeros(n_tr, dtype=bool)

    for gi, gt in enumerate(gt_list):
        if n_tr == 0:
            gt_matched_flags_500.append(False)
            gt_frag_counts_500.append(0)
            continue
        cand_idxs = np.flatnonzero((tr_t1 > gt.t0) & (tr_t0 < gt.t1))
        if len(cand_idxs) == 0:
            gt_matched_flags_500.append(False)
            gt_frag_counts_500.append(0)
            continue

        hit_tol = {tol: False for tol in MATCH_SENS_TOLS_HZ}
        best_e_hz = np.inf
        best_e_st = np.inf
        best_cov = 0.0
        n_frags = 0
        # For union coverage on GT 5 ms grid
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
                    ov0 = max(gt.t0, tr.t0)
                    ov1 = min(gt.t1, tr.t1)
                    union_mask |= (gt_grid >= ov0 - 1e-9) & (gt_grid <= ov1 + 1e-9)
                if cov_gt >= MATCH_MIN_OV and err_hz < best_e_hz:
                    best_e_hz = err_hz
                    best_e_st = err_st
                    best_cov = cov_gt
                if cov_tr >= MATCH_MIN_OV:
                    tr_is_tp_500[int(ti)] = True

            # Harmonic check (2x, 3x) for precision diagnostic
            if cov_tr >= MATCH_MIN_OV:
                for m in (2.0, 3.0):
                    _ov, h_err_hz, _hst = pair_errors(gt, tr, harmonic_mult=m)
                    if h_err_hz <= MATCH_PRIMARY_TOL_HZ * m:
                        tr_is_harm_scaled[int(ti)] = True
                        if m == 2.0:
                            tr_is_harm_2x[int(ti)] = True
                        else:
                            tr_is_harm_3x[int(ti)] = True
                    if h_err_hz <= MATCH_PRIMARY_TOL_HZ:
                        tr_is_harm_strict[int(ti)] = True

        for tol in MATCH_SENS_TOLS_HZ:
            if hit_tol[tol]:
                hits_by_tol[tol] += 1

        matched_500 = hit_tol[MATCH_PRIMARY_TOL_HZ]
        gt_matched_flags_500.append(matched_500)
        gt_frag_counts_500.append(n_frags)
        if matched_500:
            best_err_hz_500.append(best_e_hz)
            best_err_st_500.append(best_e_st)
            best_cov_500.append(best_cov)
            union_cov_500.append(float(union_mask.mean()))
            frags_500.append(n_frags)

    # Harmonics are counted ONLY among traced contours not already TP_f0
    harm_only_scaled = tr_is_harm_scaled & (~tr_is_tp_500)
    harm_only_strict = tr_is_harm_strict & (~tr_is_tp_500)
    harm_only_2x = tr_is_harm_2x & (~tr_is_tp_500)
    harm_only_3x = tr_is_harm_3x & (~tr_is_tp_500) & (~harm_only_2x)

    return {
        "n_gt": n_gt,
        "n_tr": n_tr,
        "hits_250": hits_by_tol[250.0],
        "hits_500": hits_by_tol[500.0],
        "hits_1000": hits_by_tol[1000.0],
        "tp_seg_500": int(tr_is_tp_500.sum()),
        "harm_scaled": int(harm_only_scaled.sum()),
        "harm_strict": int(harm_only_strict.sum()),
        "harm_2x": int(harm_only_2x.sum()),
        "harm_3x": int(harm_only_3x.sum()),
        "unmatched_tr": int(n_tr - int(tr_is_tp_500.sum()) - int(harm_only_scaled.sum())),
        "err_hz": best_err_hz_500,
        "err_st": best_err_st_500,
        "best_cov": best_cov_500,
        "union_cov": union_cov_500,
        "frags": frags_500,
        "gt_matched_flags": gt_matched_flags_500,
        "gt_frag_counts": gt_frag_counts_500,
    }


def summarize_eval(res_list: list[dict]) -> dict:
    n_gt = sum(r["n_gt"] for r in res_list)
    n_tr = sum(r["n_tr"] for r in res_list)
    hits_250 = sum(r["hits_250"] for r in res_list)
    hits_500 = sum(r["hits_500"] for r in res_list)
    hits_1000 = sum(r["hits_1000"] for r in res_list)
    tp_seg = sum(r["tp_seg_500"] for r in res_list)
    harm_sc = sum(r["harm_scaled"] for r in res_list)
    harm_st = sum(r["harm_strict"] for r in res_list)
    harm_2x = sum(r["harm_2x"] for r in res_list)
    harm_3x = sum(r["harm_3x"] for r in res_list)
    unm = sum(r["unmatched_tr"] for r in res_list)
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
        "harm_st": harm_st,
        "harm_2x": harm_2x,
        "harm_3x": harm_3x,
        "unmatched": unm,
        "prec_harm_sc": (tp_seg + harm_sc) / n_tr if n_tr else float("nan"),
        "prec_harm_st": (tp_seg + harm_st) / n_tr if n_tr else float("nan"),
        "med_hz": med_hz,
        "iqr_hz": iqr_hz,
        "med_st": med_st,
        "iqr_st": iqr_st,
        "med_bcov": float(np.median(bcov)) if bcov else float("nan"),
        "med_ucov": float(np.median(ucov)) if ucov else float("nan"),
        "mean_frag": float(np.mean(frags)) if frags else float("nan"),
    }


def plain_loop_verify_eval(
    per_file_gt: list[list[GTContour]],
    per_file_tr: list[list[TracedContour]],
) -> tuple[float, float, float]:
    """Independent straightforward plain-loop contour matcher to cross-check main evaluator."""
    tot_gt = 0
    tot_hits = 0
    tot_tr = 0
    tot_tp = 0
    all_best_errs: list[float] = []

    for gts, trs in zip(per_file_gt, per_file_tr):
        tot_gt += len(gts)
        tot_tr += len(trs)
        tp_flags = [False] * len(trs)
        for gt in gts:
            gt_dur = gt.times[-1] - gt.times[0]
            best_err = None
            for j, tr in enumerate(trs):
                ov0 = gt.times[0] if gt.times[0] > tr.times[0] else tr.times[0]
                ov1 = gt.times[-1] if gt.times[-1] < tr.times[-1] else tr.times[-1]
                ov = ov1 - ov0
                if ov <= 0.0:
                    continue
                if ov < MATCH_GRID_S:
                    grid = np.array([ov0, ov1], dtype=np.float64)
                else:
                    grid = np.arange(ov0, ov1 + 1e-9, MATCH_GRID_S, dtype=np.float64)
                fg = np.interp(grid, gt.times, gt.freqs)
                ft = np.interp(grid, tr.times, tr.freqs)
                err = float(np.median(np.abs(ft - fg)))
                if err <= MATCH_PRIMARY_TOL_HZ:
                    if ov / gt_dur >= MATCH_MIN_OV:
                        if best_err is None or err < best_err:
                            best_err = err
                    tr_dur = tr.times[-1] - tr.times[0]
                    if ov / tr_dur >= MATCH_MIN_OV:
                        tp_flags[j] = True
            if best_err is not None:
                tot_hits += 1
                all_best_errs.append(best_err)
        tot_tp += sum(1 for flag in tp_flags if flag)

    rec = tot_hits / tot_gt if tot_gt else float("nan")
    prec = tot_tp / tot_tr if tot_tr else float("nan")
    med_err = float(np.median(all_best_errs)) if all_best_errs else float("nan")
    return rec, prec, med_err


def eval_s01_split(
    cls_dir: Path,
    det_dir: Path,
    cls_lbl: pd.DataFrame,
    f0_df: pd.DataFrame,
    det_lbl: pd.DataFrame,
    split_name: str,
) -> tuple[dict, dict, dict, dict]:
    """Evaluate frozen T1 and B0 on an S01 split (detection + classification)."""
    det_sub = det_lbl[det_lbl["split"] == split_name].reset_index(drop=True)
    det_stats = {
        "T1": {"tp": 0, "fp": 0, "n_pos": 0, "n_neg": 0, "fa_cnt": 0, "neg_s": 0.0},
        "B0": {"tp": 0, "fp": 0, "n_pos": 0, "n_neg": 0, "fa_cnt": 0, "neg_s": 0.0},
    }
    for r in det_sub.itertuples():
        x, _sr, dur_s = load_resampled(det_dir / r.file)
        fb, t, p = compute_stft(x)
        s = whiten_and_suppress(p)
        tr_t1 = trace_t1(fb, t, s)
        tr_b0 = trace_b0(fb, t, p)
        y = int(r.binary_label)
        for name, tr in (("T1", tr_t1), ("B0", tr_b0)):
            st = det_stats[name]
            if y == 1:
                st["n_pos"] += 1
                if len(tr) > 0:
                    st["tp"] += 1
            else:
                st["n_neg"] += 1
                st["neg_s"] += dur_s
                if len(tr) > 0:
                    st["fp"] += 1
                    st["fa_cnt"] += len(tr)

    cls_all = cls_lbl[cls_lbl["split"] == split_name].reset_index(drop=True)
    cls_ok = cls_all[cls_all["f0_ok"] == True]  # noqa: E712
    f0_sub = f0_df[
        (f0_df["split"] == split_name)
        & (f0_df["f0_conf"] >= S01_F0_CONF)
        & (f0_df["f0_hz"] >= F_LO)
        & (f0_df["f0_hz"] <= F_HI)
    ]
    segs_by_idx: dict[int, list[GTContour]] = {}
    for idx, g in f0_sub.groupby("index", sort=True):
        segs = segment_s01_f0(g["f0_time"].to_numpy(dtype=np.float64), g["f0_hz"].to_numpy(dtype=np.float64))
        if segs:
            segs_by_idx[int(idx)] = segs

    cls_q = cls_ok[cls_ok["index"].isin(segs_by_idx)].reset_index(drop=True)
    res_t1: list[dict] = []
    res_b0: list[dict] = []
    for r in cls_q.itertuples():
        x, _sr, _dur = load_resampled(cls_dir / r.file)
        fb, t, p = compute_stft(x)
        s = whiten_and_suppress(p)
        gts = segs_by_idx[int(r.index)]
        res_t1.append(evaluate_contours(gts, trace_t1(fb, t, s)))
        res_b0.append(evaluate_contours(gts, trace_b0(fb, t, p)))

    meta = {
        "cls_total_clips": len(cls_all),
        "cls_f0_ok_clips": len(cls_ok),
        "cls_qual_clips": len(cls_q),
        "cls_abstained_clips": len(cls_all) - len(cls_q),
    }
    return det_stats["T1"], det_stats["B0"], {"summary": summarize_eval(res_t1), **meta}, {"summary": summarize_eval(res_b0), **meta}


def format_summary_row(label: str, s: dict) -> str:
    return (
        f"{label:28s} | {s['n_gt']:5d} {s['n_tr']:5d} | "
        f"{s['rec_500']:6.3f} ({s['rec_250']:5.3f}/{s['rec_1000']:5.3f}) | "
        f"{s['prec_raw']:6.3f} {s['prec_1to1']:6.3f} {s['prec_harm_sc']:6.3f} ({s['harm_2x']:4d}/{s['harm_3x']:3d}) | "
        f"{s['med_hz']:6.1f} ({s['iqr_hz']:5.1f}) | "
        f"{s['med_st']:5.2f} ({s['iqr_st']:4.2f}) | "
        f"{s['med_bcov']:5.2f}/{s['med_ucov']:5.2f} | {s['mean_frag']:4.2f}"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("s01_cls", type=Path, help="Path to S01 classification-unbalanced export")
    ap.add_argument("s01_det", type=Path, help="Path to S01 detection export")
    ap.add_argument("s02_dir", type=Path, help="Path to S02 DCLDE 2011 folder")
    ap.add_argument("--verify-val", action="store_true", help="Also run S01 validation sanity table")
    args = ap.parse_args(argv)

    t_start = time.perf_counter()
    dclde_ann = load_dclde_ann_module()

    # 1. Verify all table and manifest SHA-256 checksums
    verify_digest(args.s01_cls / "labels.csv", EXPECTED_SHA256["s01_cls_labels"], "S01 cls labels.csv")
    verify_digest(args.s01_cls / "f0.csv", EXPECTED_SHA256["s01_cls_f0"], "S01 cls f0.csv")
    verify_digest(args.s01_det / "labels.csv", EXPECTED_SHA256["s01_det_labels"], "S01 det labels.csv")
    verify_digest(args.s02_dir / "manifest-2011.csv", EXPECTED_SHA256["s02_manifest_2011"], "S02 manifest-2011.csv")
    verify_digest(args.s02_dir / "manifest-eval-wavs.csv", EXPECTED_SHA256["s02_manifest_eval_wavs"], "S02 manifest-eval-wavs.csv")
    verify_digest(args.s02_dir / "manifest-empty-dev-wavs.csv", EXPECTED_SHA256["s02_manifest_empty_dev"], "S02 manifest-empty-dev-wavs.csv")

    ann_manifest = read_manifest(args.s02_dir / "manifest-2011.csv")
    eval_wav_manifest = read_manifest(args.s02_dir / "manifest-eval-wavs.csv")
    empty_wav_manifest = read_manifest(args.s02_dir / "manifest-empty-dev-wavs.csv")

    print("H18 (T05) · Lagoon-to-Wild Pitch-Contour Tracing & Whistle-Free False-Alarm Audit")
    print("SHA-256 verification: ALL 6 manifest/table digests match pre-registered expectations.")
    print(
        f"Frozen parameters (fixed on S01 train/val): TARGET_SR={TARGET_SR} Hz, NPERSEG={NPERSEG}, "
        f"HOP={HOP}, band={F_LO/1000:.0f}-{F_HI/1000:.0f} kHz, MIN_DUR={MIN_DUR_S*1000:.0f} ms"
    )
    print(
        f"  T1: med_bins={T1_MED_BINS}, t_med={T1_T_MED}, TH={T1_TH_DB:.1f} dB "
        f"(cont={T1_TH_DB-T1_HYST_DB:.1f}, seed={T1_TH_DB:.1f}, track_med={T1_TH_DB:.1f}), "
        f"df_max={T1_DF_MAX_HZ:.0f} Hz/frame, max_gap={T1_MAX_GAP}, density>={T1_MIN_DENSITY:.2f}, "
        f"jitter<={T1_MAX_JITTER_HZ:.0f} Hz"
    )
    print(f"  B0: single-peak argmax, peak-to-band-mean excess>={B0_TH_DB:.1f} dB, df_max={B0_DF_MAX_HZ:.0f} Hz")

    # 2. Load S01 tables and evaluate held-out S01 test split (plus optional validation check)
    cls_lbl = pd.read_csv(args.s01_cls / "labels.csv")
    f0_df = pd.read_csv(args.s01_cls / "f0.csv")
    det_lbl = pd.read_csv(args.s01_det / "labels.csv")

    splits_to_run = ["validation", "test"] if args.verify_val else ["test"]
    for sp in splits_to_run:
        d_t1, d_b0, c_t1, c_b0 = eval_s01_split(args.s01_cls, args.s01_det, cls_lbl, f0_df, det_lbl, sp)
        print(f"\n=== S01 OpenWhistle in-domain held-out ({sp}) ===")
        print(
            f"CLS qualification: {c_t1['cls_qual_clips']}/{c_t1['cls_total_clips']} clips qualify "
            f"({c_t1['cls_f0_ok_clips']} f0_ok, {c_t1['cls_abstained_clips']} abstained), "
            f"{c_t1['summary']['n_gt']} continuous >=50 ms f0 segments"
        )
        print("Detection (0.5 s 96 kHz clips):")
        for name, st in (("T1", d_t1), ("B0", d_b0)):
            neg_min = st["neg_s"] / 60.0
            fa_min = st["fa_cnt"] / neg_min if neg_min else float("nan")
            print(
                f"  {name}: TPR={st['tp']/st['n_pos']:.3f} ({st['tp']}/{st['n_pos']}), "
                f"FPR={st['fp']/st['n_neg']:.4f} ({st['fp']}/{st['n_neg']}), "
                f"FA={st['fa_cnt']} in {neg_min:.2f} min ({fa_min:.2f} FA/min, {fa_min*60:.1f} FA/hr)"
            )
        hdr = (
            f"{'Tracer':28s} | {'N_GT':>5} {'N_TR':>5} | {'Rec500 (250/1000)':>19} | "
            f"{'P_raw':>6} {'P_1to1':>6} {'P_harm (2x/3x)':>18} | "
            f"{'MedHz (IQR)':>14} | {'MedSt (IQR)':>12} | {'BCov/UCov':>11} | {'Frag':>4}"
        )
        print("Classification f0 contour tracing:")
        print(hdr)
        print(format_summary_row(f"S01 {sp} T1", c_t1["summary"]))
        print(format_summary_row(f"S01 {sp} B0", c_b0["summary"]))

    # 3. Evaluate S02 DCLDE 2011 Evaluation (6 wild bottlenose files)
    eval_wav_paths = sorted(eval_wav_manifest.keys())
    if len(eval_wav_paths) != 6:
        sys.exit(f"Expected 6 evaluation wavs in manifest-eval-wavs.csv, found {len(eval_wav_paths)}")

    per_file_records: list[dict] = []
    per_file_gt: list[list[GTContour]] = []
    per_file_tr_t1: list[list[TracedContour]] = []
    per_file_tr_b0: list[list[TracedContour]] = []
    worst_misses: list[dict] = []
    most_fragmented: list[dict] = []

    for rel_wav in eval_wav_paths:
        wav_path = args.s02_dir / rel_wav
        rel_ann = rel_wav[:-4] + ".ann"
        ann_path = args.s02_dir / rel_ann
        verify_digest(wav_path, eval_wav_manifest[rel_wav], rel_wav)
        if rel_ann not in ann_manifest:
            sys.exit(f"Missing {rel_ann} in manifest-2011.csv")
        verify_digest(ann_path, ann_manifest[rel_ann], rel_ann)

        site = "palmyra" if "-palmyra/" in rel_wav else ("socal" if "-socal/" in rel_wav else "unknown")
        stem = Path(rel_wav).stem

        _hdr, raw_ann = dclde_ann.read_ann(ann_path)
        gts, abstained = qualify_dclde_contours(raw_ann)

        x, orig_sr, dur_s = load_resampled(wav_path)
        fb, t, p = compute_stft(x)
        s = whiten_and_suppress(p)
        tr_t1 = trace_t1(fb, t, s)
        tr_b0 = trace_b0(fb, t, p)

        ev_t1 = evaluate_contours(gts, tr_t1)
        ev_b0 = evaluate_contours(gts, tr_b0)

        per_file_gt.append(gts)
        per_file_tr_t1.append(tr_t1)
        per_file_tr_b0.append(tr_b0)
        per_file_records.append(
            {
                "site": site,
                "stem": stem,
                "rel_wav": rel_wav,
                "orig_sr": orig_sr,
                "dur_s": dur_s,
                "ann_total": len(raw_ann),
                "abstained": abstained,
                "n_gt": len(gts),
                "ev_t1": ev_t1,
                "ev_b0": ev_b0,
            }
        )

        # Collect counterexamples for T1 (misses and fragmented matches)
        for gt, matched, nfr in zip(gts, ev_t1["gt_matched_flags"], ev_t1["gt_frag_counts"]):
            if not matched:
                # Diagnostic: median peak whitened SNR along GT trajectory
                j_idx = np.clip(np.searchsorted(t, gt.times), 0, len(t) - 1)
                k_idx = np.clip(np.searchsorted(fb, gt.freqs), 1, len(fb) - 2)
                local_peaks = np.maximum.reduce([s[k_idx - 1, j_idx], s[k_idx, j_idx], s[k_idx + 1, j_idx]])
                worst_misses.append(
                    {
                        "file": stem,
                        "site": site,
                        "t0": gt.t0,
                        "t1": gt.t1,
                        "dur": gt.dur,
                        "f_min": float(gt.freqs.min()),
                        "f_max": float(gt.freqs.max()),
                        "gt_med_snr": float(np.median(local_peaks)),
                        "gt_p90_snr": float(np.percentile(local_peaks, 90)),
                    }
                )
            elif nfr >= 2:
                most_fragmented.append(
                    {
                        "file": stem,
                        "site": site,
                        "t0": gt.t0,
                        "t1": gt.t1,
                        "dur": gt.dur,
                        "n_frags": nfr,
                        "f_min": float(gt.freqs.min()),
                        "f_max": float(gt.freqs.max()),
                    }
                )

    # Independent plain-loop verification check
    pl_rec_t1, pl_prec_t1, pl_med_t1 = plain_loop_verify_eval(per_file_gt, per_file_tr_t1)
    pl_rec_b0, pl_prec_b0, pl_med_b0 = plain_loop_verify_eval(per_file_gt, per_file_tr_b0)

    overall_t1 = summarize_eval([r["ev_t1"] for r in per_file_records])
    overall_b0 = summarize_eval([r["ev_b0"] for r in per_file_records])

    for name, main_s, (pr, pp, pm) in (
        ("T1", overall_t1, (pl_rec_t1, pl_prec_t1, pl_med_t1)),
        ("B0", overall_b0, (pl_rec_b0, pl_prec_b0, pl_med_b0)),
    ):
        if (
            abs(main_s["rec_500"] - pr) > 1e-12
            or abs(main_s["prec_raw"] - pp) > 1e-12
            or (not np.isnan(main_s["med_hz"]) and abs(main_s["med_hz"] - pm) > 1e-12)
        ):
            sys.exit(
                f"Plain-loop verification FAILED for {name}: "
                f"main=({main_s['rec_500']}, {main_s['prec_raw']}, {main_s['med_hz']}) vs plain=({pr}, {pp}, {pm})"
            )

    print("\n=== S02 DCLDE 2011 Evaluation (6 wild bottlenose files, 192 kHz -> 96 kHz) ===")
    tot_ann = sum(r["ann_total"] for r in per_file_records)
    tot_abs = sum(r["abstained"] for r in per_file_records)
    tot_dur_s = sum(r["dur_s"] for r in per_file_records)
    print(
        f"Total audio: {tot_dur_s:.1f} s ({tot_dur_s/60:.2f} min). "
        f"Raw .ann contours: {tot_ann}; abstained (<50 ms or outside 3-22 kHz): {tot_abs}; "
        f"qualifying GT contours: {overall_t1['n_gt']}."
    )
    print("NOTE (DCLDE equipment caveat): Palmyra and SoCal used different recorders; do not interpret site gaps as biological differences.")

    hdr = (
        f"{'Group / Tracer':28s} | {'N_GT':>5} {'N_TR':>5} | {'Rec500 (250/1000)':>19} | "
        f"{'P_raw':>6} {'P_1to1':>6} {'P_harm (2x/3x)':>18} | "
        f"{'MedHz (IQR)':>14} | {'MedSt (IQR)':>12} | {'BCov/UCov':>11} | {'Frag':>4}"
    )
    print("\nOverall and by site:")
    print(hdr)
    print(format_summary_row("Overall T1", overall_t1))
    print(format_summary_row("Overall B0", overall_b0))

    site_summaries_t1: dict[str, dict] = {}
    site_summaries_b0: dict[str, dict] = {}
    for site in ("palmyra", "socal"):
        sub = [r for r in per_file_records if r["site"] == site]
        st1 = summarize_eval([r["ev_t1"] for r in sub])
        sb0 = summarize_eval([r["ev_b0"] for r in sub])
        site_summaries_t1[site] = st1
        site_summaries_b0[site] = sb0
        print(format_summary_row(f"Site {site} T1", st1))
        print(format_summary_row(f"Site {site} B0", sb0))

    print(
        f"\nHarmonic-aware precision detail (Overall T1): TP_f0={overall_t1['tp_seg']}, "
        f"Harm_scaled(2x/3x <=500*m Hz)={overall_t1['harm_sc']} ({overall_t1['harm_2x']} 2x + {overall_t1['harm_3x']} 3x), "
        f"Harm_strict(<=500 Hz)={overall_t1['harm_st']} (P_harm_strict={overall_t1['prec_harm_st']:.3f}), "
        f"Unmatched={overall_t1['unmatched']} of {overall_t1['n_tr']} traced contours."
    )

    print("\nPer-file breakdown (all 6 S02 evaluation files):")
    print(
        f"{'File':30s} {'Site':7s} {'Dur_s':>6} {'Ann':>5} {'Abs':>4} {'GT':>4} | "
        f"{'T1_Tr':>5} {'T1_Rec':>6} {'T1_Praw':>7} {'T1_Phrm':>7} {'T1_Hz':>6} {'T1_Frg':>6} | "
        f"{'B0_Tr':>5} {'B0_Rec':>6} {'B0_Praw':>7} {'B0_Hz':>6} | {'DeltaRec':>8}"
    )
    all_files_t1_beats_b0 = True
    for r in per_file_records:
        st1 = summarize_eval([r["ev_t1"]])
        sb0 = summarize_eval([r["ev_b0"]])
        delta = st1["rec_500"] - sb0["rec_500"]
        if delta <= 0.0:
            all_files_t1_beats_b0 = False
        print(
            f"{r['stem']:30s} {r['site']:7s} {r['dur_s']:6.1f} {r['ann_total']:5d} {r['abstained']:4d} {r['n_gt']:4d} | "
            f"{st1['n_tr']:5d} {st1['rec_500']:6.3f} {st1['prec_raw']:7.3f} {st1['prec_harm_sc']:7.3f} {st1['med_hz']:6.1f} {st1['mean_frag']:6.2f} | "
            f"{sb0['n_tr']:5d} {sb0['rec_500']:6.3f} {sb0['prec_raw']:7.3f} {sb0['med_hz']:6.1f} | {delta:+8.3f}"
        )

    print("\nLeave-one-file-out (LOFO) sensitivity across the 6 S02 evaluation files:")
    print(f"{'Left-out file':30s} | {'T1_Rec':>6} {'T1_Praw':>7} {'T1_Phrm':>7} {'T1_Hz':>6} | {'B0_Rec':>6} | {'DeltaRec':>8}")
    lofo_t1_recs, lofo_t1_precs, lofo_t1_hzs, lofo_deltas = [], [], [], []
    all_lofo_t1_beats_b0 = True
    for i, dropped in enumerate(per_file_records):
        kept = [r for j, r in enumerate(per_file_records) if j != i]
        lt1 = summarize_eval([r["ev_t1"] for r in kept])
        lb0 = summarize_eval([r["ev_b0"] for r in kept])
        dlt = lt1["rec_500"] - lb0["rec_500"]
        if dlt <= 0.0:
            all_lofo_t1_beats_b0 = False
        lofo_t1_recs.append(lt1["rec_500"])
        lofo_t1_precs.append(lt1["prec_raw"])
        lofo_t1_hzs.append(lt1["med_hz"])
        lofo_deltas.append(dlt)
        print(
            f"{dropped['stem']:30s} | {lt1['rec_500']:6.3f} {lt1['prec_raw']:7.3f} {lt1['prec_harm_sc']:7.3f} "
            f"{lt1['med_hz']:6.1f} | {lb0['rec_500']:6.3f} | {dlt:+8.3f}"
        )
    print(
        f"LOFO range: T1_Rec {min(lofo_t1_recs):.3f} to {max(lofo_t1_recs):.3f}, "
        f"T1_Praw {min(lofo_t1_precs):.3f} to {max(lofo_t1_precs):.3f}, "
        f"T1_MedHz {min(lofo_t1_hzs):.1f} to {max(lofo_t1_hzs):.1f}, "
        f"DeltaRec {min(lofo_deltas):+.3f} to {max(lofo_deltas):+.3f}"
    )

    print(
        f"\nIndependent plain-loop verification: PASS "
        f"(T1 rec={pl_rec_t1:.6f}, prec={pl_prec_t1:.6f}, med_hz={pl_med_t1:.3f}; "
        f"B0 rec={pl_rec_b0:.6f}, prec={pl_prec_b0:.6f}, med_hz={pl_med_b0:.3f})"
    )

    # 4. Whistle-free wild DCLDE development files false-alarm audit
    empty_wav_paths = sorted(empty_wav_manifest.keys())
    if len(empty_wav_paths) != 2:
        sys.exit(f"Expected 2 whistle-free wavs in manifest-empty-dev-wavs.csv, found {len(empty_wav_paths)}")

    print("\n=== S02 DCLDE 2011 Whistle-Free Wild Ocean False-Alarm Audit (2 dev files, 0 annotated whistles) ===")
    print(f"{'File':36s} {'Dur_s':>7} {'Ann':>4} | {'T1_FA':>6} {'T1_FA/m':>8} {'T1_FA/h':>8} | {'B0_FA':>6} {'B0_FA/m':>8} {'B0_FA/h':>8}")
    wf_dur_s = 0.0
    wf_fa_t1 = 0
    wf_fa_b0 = 0
    wf_fa_examples: list[dict] = []

    for rel_wav in empty_wav_paths:
        wav_path = args.s02_dir / rel_wav
        rel_ann = rel_wav[:-4] + ".ann"
        ann_path = args.s02_dir / rel_ann
        verify_digest(wav_path, empty_wav_manifest[rel_wav], rel_wav)
        if rel_ann not in ann_manifest:
            sys.exit(f"Missing {rel_ann} in manifest-2011.csv")
        verify_digest(ann_path, ann_manifest[rel_ann], rel_ann)
        _hdr, raw_ann = dclde_ann.read_ann(ann_path)
        if len(raw_ann) != 0:
            sys.exit(f"Expected 0 annotated contours in whistle-free file {rel_ann}, found {len(raw_ann)}")

        x, _sr, dur_s = load_resampled(wav_path)
        fb, t, p = compute_stft(x)
        s = whiten_and_suppress(p)
        tr_t1 = trace_t1(fb, t, s)
        tr_b0 = trace_b0(fb, t, p)

        dur_min = dur_s / 60.0
        n1 = len(tr_t1)
        n0 = len(tr_b0)
        wf_dur_s += dur_s
        wf_fa_t1 += n1
        wf_fa_b0 += n0
        stem = Path(rel_wav).stem
        print(
            f"{stem:36s} {dur_s:7.2f} {len(raw_ann):4d} | "
            f"{n1:6d} {n1/dur_min:8.2f} {n1/dur_min*60:8.1f} | "
            f"{n0:6d} {n0/dur_min:8.2f} {n0/dur_min*60:8.1f}"
        )
        for c in tr_t1:
            wf_fa_examples.append(
                {
                    "file": stem,
                    "t0": c.t0,
                    "t1": c.t1,
                    "dur": c.dur,
                    "f_med": float(np.median(c.freqs)),
                    "f_span": float(c.freqs.max() - c.freqs.min()),
                    "med_snr": c.med_snr,
                    "mean_jump": float(np.mean(np.abs(np.diff(c.freqs)))) if len(c.freqs) > 1 else 0.0,
                }
            )

    wf_min = wf_dur_s / 60.0
    wf_t1_per_min = wf_fa_t1 / wf_min
    wf_b0_per_min = wf_fa_b0 / wf_min
    print(
        f"{'POOLED (2 whistle-free files)':36s} {wf_dur_s:7.2f} {0:4d} | "
        f"{wf_fa_t1:6d} {wf_t1_per_min:8.2f} {wf_t1_per_min*60:8.1f} | "
        f"{wf_fa_b0:6d} {wf_b0_per_min:8.2f} {wf_b0_per_min*60:8.1f}"
    )

    # 5. Concrete Counterexamples
    print("\n=== Concrete Counterexamples (T1) ===")
    worst_misses.sort(key=lambda d: (-d["dur"], d["file"], d["t0"]))
    print("Top 8 longest missed qualifying GT contours (S02 evaluation):")
    for m in worst_misses[:8]:
        print(
            f"  {m['file']} ({m['site']}): {m['t0']:.3f}-{m['t1']:.3f}s (dur={m['dur']:.3f}s), "
            f"f={m['f_min']/1000:.2f}-{m['f_max']/1000:.2f} kHz, GT-track med/p90 whitened SNR={m['gt_med_snr']:.1f}/{m['gt_p90_snr']:.1f} dB"
        )

    most_fragmented.sort(key=lambda d: (-d["n_frags"], -d["dur"], d["file"], d["t0"]))
    print("Top 6 most fragmented matched GT contours (S02 evaluation):")
    for f_ex in most_fragmented[:6]:
        print(
            f"  {f_ex['file']} ({f_ex['site']}): {f_ex['t0']:.3f}-{f_ex['t1']:.3f}s (dur={f_ex['dur']:.3f}s), "
            f"frags={f_ex['n_frags']}, f={f_ex['f_min']/1000:.2f}-{f_ex['f_max']/1000:.2f} kHz"
        )

    wf_fa_examples.sort(key=lambda d: (-d["med_snr"], -d["dur"], d["file"], d["t0"]))
    print(f"Whistle-free false alarms emitted by T1 (total={len(wf_fa_examples)}; showing up to 10 strongest):")
    if not wf_fa_examples:
        print("  (none)")
    for fa in wf_fa_examples[:10]:
        print(
            f"  {fa['file']}: {fa['t0']:.3f}-{fa['t1']:.3f}s (dur={fa['dur']:.3f}s), "
            f"f_med={fa['f_med']/1000:.2f} kHz (span={fa['f_span']:.0f} Hz), "
            f"med_snr={fa['med_snr']:.1f} dB, mean_jump={fa['mean_jump']:.1f} Hz"
        )

    # 6. Pre-registered Verdict Logic
    rec_t1 = overall_t1["rec_500"]
    rec_b0 = overall_b0["rec_500"]
    rec_gain = rec_t1 - rec_b0
    rec_pal = site_summaries_t1["palmyra"]["rec_500"]
    rec_soc = site_summaries_t1["socal"]["rec_500"]
    med_hz_t1 = overall_t1["med_hz"]

    c1_beats_b0 = (rec_gain >= VERDICT_RECALL_GAIN_MIN) and all_files_t1_beats_b0 and all_lofo_t1_beats_b0
    c2_recall_floor = (rec_t1 >= VERDICT_RECALL_OVERALL_MIN) and (rec_pal >= VERDICT_RECALL_SITE_MIN) and (rec_soc >= VERDICT_RECALL_SITE_MIN)
    c3_pitch_acc = (not np.isnan(med_hz_t1)) and (med_hz_t1 <= VERDICT_MED_HZ_MAX)
    c4_wf_fa = wf_t1_per_min <= VERDICT_FA_MIN_MAX

    refuted = (
        (rec_t1 <= rec_b0)
        or (rec_t1 < VERDICT_REFUTE_RECALL_MAX)
        or np.isnan(med_hz_t1)
        or (med_hz_t1 > VERDICT_REFUTE_MED_HZ_MIN)
        or (wf_t1_per_min > VERDICT_REFUTE_FA_MIN_MIN)
    )
    if refuted:
        verdict = "refuted"
    elif c1_beats_b0 and c2_recall_floor and c3_pitch_acc and c4_wf_fa:
        verdict = "supported"
    else:
        verdict = "inconclusive"

    print("\n=== Pre-registered Verdict Checks ===")
    print(
        f"  [1] Beats B0 decisively (gain >= +{VERDICT_RECALL_GAIN_MIN:.2f}, all 6 files & LOFO): "
        f"{'PASS' if c1_beats_b0 else 'FAIL'} (gain={rec_gain:+.3f}, all_files={all_files_t1_beats_b0}, all_lofo={all_lofo_t1_beats_b0})"
    )
    print(
        f"  [2] Recall floor (overall >= {VERDICT_RECALL_OVERALL_MIN:.2f}, both sites >= {VERDICT_RECALL_SITE_MIN:.2f}): "
        f"{'PASS' if c2_recall_floor else 'FAIL'} (overall={rec_t1:.3f}, palmyra={rec_pal:.3f}, socal={rec_soc:.3f})"
    )
    print(
        f"  [3] Pitch accuracy (median Hz <= {VERDICT_MED_HZ_MAX:.0f}): "
        f"{'PASS' if c3_pitch_acc else 'FAIL'} (med_hz={med_hz_t1:.1f})"
    )
    print(
        f"  [4] Whistle-free FA rate (<= {VERDICT_FA_MIN_MAX:.1f} FA/min): "
        f"{'PASS' if c4_wf_fa else 'FAIL'} (pooled={wf_t1_per_min:.2f} FA/min = {wf_t1_per_min*60:.1f} FA/hr)"
    )
    print(f"plan verdict: {verdict}")
    print(f"runtime_s: {time.perf_counter() - t_start:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
