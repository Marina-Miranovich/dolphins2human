"""H21 (NEW-tracker-and-power-audit): OpenWhistle f0.csv raw-audio tracker error audit
and 42-pair reply-opportunity power ceiling.

Pre-registered plan (committed before running on test or full census):
experiments/h21-tracker-and-power-audit-plan.md.

Adapts whales2human's audio-ipi.md (raw-audio vs dataset tracker audit) and
T-978 listener-ceiling.md (opportunity census & 80%-power MDRR ceiling) to
OpenWhistle (S01, classification-unbalanced, rev 1026daf811).

    python3 -I experiments/h21_tracker_and_power_audit.py "$D/S01/classification-unbalanced"

Needs numpy, pandas, scipy, soundfile. Deterministic (seed 20261222).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf
from scipy import signal, stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contour_summary import resample  # noqa: E402
from h1_contour_parts import (  # noqa: E402
    DEADBAND,
    MIN_DURATION,
    MIN_POINTS,
    REPLICATES,
    SEED as H1_SEED,
    STEP,
    cond_entropy,
    fmt_range,
    parts,
    smoothness,
    synthetic,
    tercile_edges,
    tokens,
    top_coverage,
    verdict_cell,
)

REPO = Path(__file__).resolve().parents[1]
SEED = 20261222
CONF = 0.1
EXPECTED_SHA = {
    "labels.csv": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "f0.csv": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
}

SIG_TYPES = ["SW_Luna", "SW_Neo", "SW_Nikita", "SW_Yosefa", "SW_Nana", "SW_Dana", "SW_Shy"]
NSW_TYPES = ["NSW_1", "NSW_2", "NSW_3"]
ALL_TYPES = SIG_TYPES + NSW_TYPES

# Part A constants (locked in plan)
F_LO, F_HI = 3000.0, 22000.0
NPERSEG = 1024
HOP = 220
MED_BINS = 47  # ~2.02 kHz at 44.1 kHz / 1024
SNR_TONAL_DB = 6.0
HARM_MARGIN_DB = 3.0
STRONG_TONAL_DB = 8.0
JUMP_ST = 5.0
RETURN_ST = 3.0
EDGE_SEC = 0.015
LOOSE_BOX_SHARE = 0.40

# Part B constants (locked in plan)
DEAD_TIME_S = 0.400
OVERLAP_FRAC = 0.50
WINDOWS_S = (2.0, 5.0)
N_NULL = 2000
N_BG = 1000
ALPHA = 0.05
TARGET_POWER = 0.80
MIN_SESS_POWERED = 10
MDRR_ADEQUATE = 2.0
MDRR_MODERATE = 3.5

MONTHS = {
    m: i
    for i, m in enumerate(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        1,
    )
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def session_date(name: str) -> date:
    m = re.match(r"Exp_(\d{2})_([A-Za-z]{3})_(\d{4})_", name)
    if m:
        return date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
    m = re.match(r"(\d{2})-(\d{2})-(\d{2})-", name)
    if m:
        return date(2000 + int(m.group(3)), int(m.group(2)), int(m.group(1)))
    raise ValueError(f"Unrecognized session date format: {name}")


# ======================================================================
# Part A: OpenWhistle f0.csv Raw-Audio Tracker Error Audit
# ======================================================================


def whitened_stft(wav_path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, np.ndarray, np.ndarray]:
    """Compute whitened 3-22 kHz spectrogram S_w(f, t) (dB above frame median)
    and raw-power spectrogram P_raw(f, t) for H9 contour cross-reference."""
    x, sr = sf.read(wav_path, dtype="float64")
    if x.ndim > 1:
        x = x.mean(axis=1)
    dur = len(x) / float(sr)
    if len(x) < NPERSEG:
        x = np.pad(x, (0, NPERSEG - len(x)))
    f, t, z = signal.stft(
        x,
        fs=sr,
        window="hann",
        nperseg=NPERSEG,
        noverlap=NPERSEG - HOP,
        boundary="zeros",
        padded=True,
    )
    band = (f >= F_LO) & (f <= F_HI)
    f_band = f[band]
    p_raw = 10.0 * np.log10(np.abs(z[band]) ** 2 + 1e-12)
    pad = MED_BINS // 2
    pp = np.pad(p_raw, ((pad, pad), (0, 0)), mode="edge")
    # Skiplist rolling median matches scipy.ndimage.median_filter(..., size=(47, 1), mode="nearest")
    med_f = pd.DataFrame(pp).rolling(MED_BINS, center=True).median().to_numpy()[pad:-pad]
    p_white = p_raw - med_f
    s_w = p_white - np.median(p_white, axis=0, keepdims=True)
    return f_band, t, s_w, dur, p_raw, x


def h9_peak_contour(f: np.ndarray, p_raw: np.ndarray) -> np.ndarray:
    """H9's independent temporal-median whitened spectral-peak contour (for H9 cross-reference)."""
    n = p_raw.shape[1]
    out = np.full(n, np.nan)
    if n == 0:
        return out
    p = p_raw - np.median(p_raw, axis=1, keepdims=True)
    med = np.median(p, axis=0)
    start = int(np.argmax(p.max(axis=0) - med))
    out[start] = f[np.argmax(p[:, start])]
    df = f[1] - f[0]
    for step in (1, -1):
        last, gap = out[start], 0
        j = start + step
        while 0 <= j < n:
            width = 700.0 * (1 + gap)
            win = np.abs(f - last) <= width + df / 2
            k = np.flatnonzero(win)[np.argmax(p[win, j])]
            if p[k, j] - med[j] >= 8.0:
                out[j], last, gap = f[k], f[k], 0
            else:
                gap += 1
            j += step
    keep = ~np.isnan(out)
    if keep.sum() >= 5:
        out[keep] = signal.medfilt(out[keep], 5)
    return out


def peak_at_freqs(f_band: np.ndarray, s_w: np.ndarray, f_targets: np.ndarray, t_idx: np.ndarray) -> np.ndarray:
    """Peak whitened prominence within max(150 Hz, 3% of f_target) at aligned STFT frames."""
    out = np.full(len(f_targets), np.nan, dtype=np.float64)
    n_f = len(f_band)
    for k, (ft, ti) in enumerate(zip(f_targets, t_idx)):
        if ft < F_LO or ft > F_HI or not np.isfinite(ft):
            continue
        tol = max(150.0, 0.03 * ft)
        lo = int(np.searchsorted(f_band, ft - tol, side="left"))
        hi = int(np.searchsorted(f_band, ft + tol, side="right"))
        if hi <= lo:
            idx = min(max(lo, 0), n_f - 1)
            out[k] = float(s_w[idx, ti])
        else:
            out[k] = float(s_w[lo:hi, ti].max())
    return out


def detect_isolated_spikes(hz: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (iso1_mask, iso2_mask, large_jump_mask) for kept frame Hz array."""
    k_len = len(hz)
    iso1 = np.zeros(k_len, dtype=bool)
    iso2 = np.zeros(k_len, dtype=bool)
    if k_len < 2:
        return iso1, iso2, np.zeros(0, dtype=bool)
    steps_st = 12.0 * np.log2(hz[1:] / hz[:-1])
    large_jump = np.abs(steps_st) > JUMP_ST
    for k in range(1, k_len - 1):
        d_in = abs(12.0 * math.log2(hz[k] / hz[k - 1]))
        d_ret = abs(12.0 * math.log2(hz[k + 1] / hz[k - 1]))
        if d_in > JUMP_ST and d_ret <= RETURN_ST:
            iso1[k] = True
    for k in range(1, k_len - 2):
        if iso1[k] or iso1[k + 1]:
            continue
        d1 = abs(12.0 * math.log2(hz[k] / hz[k - 1]))
        d2 = abs(12.0 * math.log2(hz[k + 1] / hz[k - 1]))
        d_ret = abs(12.0 * math.log2(hz[k + 2] / hz[k - 1]))
        if d1 > JUMP_ST and d2 > JUMP_ST and d_ret <= RETURN_ST:
            iso2[k] = True
            iso2[k + 1] = True
    return iso1, iso2, large_jump


def audit_single_clip(
    wav_path: Path,
    f0_t: np.ndarray,
    f0_hz: np.ndarray,
    compute_h9_dev: bool = False,
) -> tuple[dict, np.ndarray, np.ndarray]:
    """Audit one clip against its whitened raw-audio STFT.
    Returns (summary_dict, iso_spike_mask, low_snr_mask) for kept frames."""
    f_band, t_stft, s_w, dur, p_raw, _ = whitened_stft(wav_path)
    s_best_clip = s_w.max(axis=0)
    empty_share = float(np.mean(s_best_clip < STRONG_TONAL_DB))
    loose_box = empty_share >= LOOSE_BOX_SHARE
    start_mask = t_stft <= EDGE_SEC
    end_mask = t_stft >= max(0.0, dur - EDGE_SEC)
    start_cutoff = bool(np.any(s_best_clip[start_mask] >= STRONG_TONAL_DB)) if start_mask.any() else False
    end_cutoff = bool(np.any(s_best_clip[end_mask] >= STRONG_TONAL_DB)) if end_mask.any() else False

    k_len = len(f0_hz)
    if k_len == 0:
        return (
            {
                "n_kept": 0,
                "n_harm2x": 0,
                "n_sub05x": 0,
                "n_octave": 0,
                "n_low_snr": 0,
                "n_low_band": 0,
                "n_noise_floor": 0,
                "n_iso1": 0,
                "n_iso2": 0,
                "n_iso_spike": 0,
                "n_large_jumps": 0,
                "n_transitions": 0,
                "max_jump_st": 0.0,
                "jump_f_before": np.nan,
                "jump_f_to": np.nan,
                "jump_f_after": np.nan,
                "jump_t": np.nan,
                "empty_share": empty_share,
                "loose_box": loose_box,
                "start_cutoff": start_cutoff,
                "end_cutoff": end_cutoff,
                "any_tracker_error": False,
                "severe_tracker_error": False,
                "h9_med_abs_hz": np.nan,
                "h9_overlap_frames": 0,
            },
            np.zeros(0, dtype=bool),
            np.zeros(0, dtype=bool),
        )

    t_idx = np.abs(t_stft[None, :] - f0_t[:, None]).argmin(axis=1)
    s_f0 = peak_at_freqs(f_band, s_w, f0_hz, t_idx)
    s_half = peak_at_freqs(f_band, s_w, f0_hz / 2.0, t_idx)
    s_dbl = peak_at_freqs(f_band, s_w, f0_hz * 2.0, t_idx)

    hi_mask = f_band > 5500.0
    s_best_hi = s_w[hi_mask][:, t_idx].max(axis=0)

    harm2x = (
        (f0_hz / 2.0 >= F_LO)
        & np.isfinite(s_half)
        & (s_half >= SNR_TONAL_DB)
        & np.where(np.isfinite(s_f0), s_half >= s_f0 + HARM_MARGIN_DB, True)
    )
    sub05x = (
        (2.0 * f0_hz <= F_HI)
        & (f0_hz >= F_LO)
        & np.isfinite(s_dbl)
        & (s_dbl >= SNR_TONAL_DB)
        & np.isfinite(s_f0)
        & (s_dbl >= s_f0 + HARM_MARGIN_DB)
    )
    octave = harm2x | sub05x

    low_snr = (~np.isfinite(s_f0)) | (s_f0 < SNR_TONAL_DB)
    low_band = (
        (f0_hz <= 5000.0)
        & (s_best_hi >= STRONG_TONAL_DB)
        & np.where(np.isfinite(s_f0), s_best_hi >= s_f0 + HARM_MARGIN_DB, True)
    )
    noise_floor = low_snr | low_band

    iso1, iso2, large_jump = detect_isolated_spikes(f0_hz)
    iso_spike = iso1 | iso2

    n_trans = max(0, k_len - 1)
    n_large_jumps = int(large_jump.sum())
    if n_trans > 0:
        steps_st = np.abs(12.0 * np.log2(f0_hz[1:] / f0_hz[:-1]))
        j_max = int(np.argmax(steps_st))
        max_jump_st = float(steps_st[j_max])
        jump_f_before = float(f0_hz[j_max])
        jump_f_to = float(f0_hz[j_max + 1])
        jump_f_after = float(f0_hz[j_max + 2]) if j_max + 2 < k_len else np.nan
        jump_t = float(f0_t[j_max])
    else:
        max_jump_st = 0.0
        jump_f_before = jump_f_to = jump_f_after = jump_t = np.nan

    n_oct = int(octave.sum())
    n_nf = int(noise_floor.sum())
    n_iso = int(iso_spike.sum())
    oct_share = n_oct / k_len
    nf_share = n_nf / k_len

    any_err = bool(
        k_len >= 2
        and (
            (oct_share >= 0.10 and n_oct >= 2)
            or (nf_share >= 0.25 and n_nf >= 3)
            or (n_iso >= 1)
            or (n_large_jumps >= 2)
        )
    )
    sev_err = bool(
        k_len >= 2
        and (
            (oct_share >= 0.20 and n_oct >= 3)
            or (nf_share >= 0.50 and n_nf >= 5)
            or (n_large_jumps >= 3)
        )
    )

    h9_med_dev = np.nan
    h9_ov = 0
    if compute_h9_dev:
        c_h9 = h9_peak_contour(f_band, p_raw)
        aligned_h9 = c_h9[t_idx]
        valid = np.isfinite(aligned_h9)
        h9_ov = int(valid.sum())
        if h9_ov > 0:
            h9_med_dev = float(np.median(np.abs(f0_hz[valid] - aligned_h9[valid])))

    return (
        {
            "n_kept": k_len,
            "n_harm2x": int(harm2x.sum()),
            "n_sub05x": int(sub05x.sum()),
            "n_octave": n_oct,
            "n_low_snr": int(low_snr.sum()),
            "n_low_band": int(low_band.sum()),
            "n_noise_floor": n_nf,
            "n_iso1": int(iso1.sum()),
            "n_iso2": int(iso2.sum()),
            "n_iso_spike": n_iso,
            "n_large_jumps": n_large_jumps,
            "n_transitions": n_trans,
            "max_jump_st": max_jump_st,
            "jump_f_before": jump_f_before,
            "jump_f_to": jump_f_to,
            "jump_f_after": jump_f_after,
            "jump_t": jump_t,
            "empty_share": empty_share,
            "loose_box": loose_box,
            "start_cutoff": start_cutoff,
            "end_cutoff": end_cutoff,
            "any_tracker_error": any_err,
            "severe_tracker_error": sev_err,
            "h9_med_abs_hz": h9_med_dev,
            "h9_overlap_frames": h9_ov,
        },
        iso_spike,
        low_snr,
    )


def build_h1o_series(t: np.ndarray, hz: np.ndarray) -> np.ndarray | None:
    if len(t) < 2:
        return None
    s = resample(list(t), list(hz), STEP)
    if t[-1] - t[0] >= MIN_DURATION and len(s) >= MIN_POINTS:
        return np.asarray(s, dtype=float)
    return None


def mean_abs_df_dt(series_list: list[np.ndarray]) -> float:
    """Mean across whistles of mean |df/dt| in Hz/s."""
    vals = [float(np.mean(np.abs(np.diff(f))) / STEP) for f in series_list if len(f) >= 2]
    return float(np.mean(vals)) if vals else float("nan")


def run_h1o_pipeline(
    name: str,
    test_items: list[tuple[int, str, str, np.ndarray | None]],
    dur_edges: tuple[float, float],
    span_edges: tuple[float, float],
) -> dict:
    """Run frozen H1o scoring + smoothness check on test items."""
    rows = []
    for idx, sess, lab, f in test_items:
        if f is None:
            continue
        rng = np.random.default_rng([H1_SEED, 2, idx])
        syn, _ = synthetic(f, rng, REPLICATES)
        rows.append(
            {
                "index": idx,
                "session": sess,
                "label": lab,
                "f": f,
                "synf": syn,
                "real": tokens(parts(f), dur_edges, span_edges),
                "syn": [tokens(parts(s), dur_edges, span_edges) for s in syn],
            }
        )
    real_series = [r["f"] for r in rows]
    sm_real = smoothness(real_series)
    sm_null = [smoothness([r["synf"][k] for r in rows]) for k in range(REPLICATES)]
    dfdt_real = mean_abs_df_dt(real_series)
    dfdt_null = [mean_abs_df_dt([r["synf"][k] for r in rows]) for k in range(REPLICATES)]

    real_toks = [r["real"] for r in rows]
    cov_real = top_coverage(real_toks)
    cov_null = [top_coverage([r["syn"][k] for r in rows]) for k in range(REPLICATES)]
    ent_real, n_big = cond_entropy(real_toks)
    ent_null = [cond_entropy([r["syn"][k] for r in rows])[0] for k in range(REPLICATES)]

    c_cell = verdict_cell(cov_real, cov_null, True)
    e_cell = verdict_cell(ent_real, ent_null, False)
    beats = (c_cell == "beats all") and (e_cell == "beats all")
    against = ("inside" in (c_cell, e_cell)) or ("wrong side" in (c_cell, e_cell))
    verdict = "supported" if beats else "refuted" if against else "inconclusive"
    return {
        "name": name,
        "whistles": len(rows),
        "parts": sum(len(r["real"]) for r in rows),
        "dfdt_real": dfdt_real,
        "dfdt_null_lo": min(dfdt_null),
        "dfdt_null_hi": max(dfdt_null),
        "d2_real": sm_real[3],
        "d2_null_lo": min(x[3] for x in sm_null),
        "d2_null_hi": max(x[3] for x in sm_null),
        "turns_real": sm_real[0],
        "turns_null_lo": min(x[0] for x in sm_null),
        "turns_null_hi": max(x[0] for x in sm_null),
        "cov_real": cov_real,
        "cov_null": cov_null,
        "cov_cell": c_cell,
        "ent_real": ent_real,
        "ent_null": ent_null,
        "ent_cell": e_cell,
        "verdict": verdict,
    }


def run_part_a(folder: Path, labels: pd.DataFrame, f0: pd.DataFrame) -> dict:
    print("# Part A: OpenWhistle `f0.csv` Raw-Audio Tracker Error Audit\n")
    test_lab = labels[labels["split"] == "test"].sort_values("index", kind="stable").reset_index(drop=True)
    h9_codes = pd.read_csv(REPO / "experiments" / "h9-reading.csv")
    h9_merged = h9_codes.merge(
        labels[["split", "index", "file", "f0_ok", "f0_bad_reason", "snr_db", "duration", "name"]],
        on=["split", "index"],
        how="left",
        validate="one_to_one",
    )
    assert len(h9_merged) == 210, f"Expected 210 H9 clips, got {len(h9_merged)}"
    assert h9_merged["file"].notna().all(), "Missing H9 clip file paths"

    # Pre-group f0 frames by (split, index) for test + H9 + train (for H1o)
    f0_sorted = f0.sort_values(["split", "index", "frame"], kind="stable")
    tracks: dict[tuple[str, int], tuple[np.ndarray, np.ndarray]] = {}
    for (sp, idx), g in f0_sorted.groupby(["split", "index"], sort=False):
        keep = (g["f0_conf"].to_numpy() >= CONF) & (g["f0_hz"].to_numpy() > 0)
        if keep.any():
            tracks[(str(sp), int(idx))] = (
                g["f0_time"].to_numpy(dtype=np.float64)[keep],
                g["f0_hz"].to_numpy(dtype=np.float64)[keep],
            )
        else:
            tracks[(str(sp), int(idx))] = (np.zeros(0, dtype=np.float64), np.zeros(0, dtype=np.float64))

    h9_keys = set(zip(h9_merged["split"], h9_merged["index"]))

    # Audit ALL 1,253 test clips
    test_rows = []
    test_masks: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    h9_cache: dict[tuple[str, int], dict] = {}
    for r in test_lab.itertuples(index=False):
        key = ("test", int(r.index))
        ft, fhz = tracks.get(key, (np.zeros(0), np.zeros(0)))
        in_h9 = key in h9_keys
        res, iso_mask, low_snr_mask = audit_single_clip(folder / r.file, ft, fhz, compute_h9_dev=in_h9)
        test_masks[int(r.index)] = (iso_mask, low_snr_mask)
        row = {
            "split": "test",
            "index": int(r.index),
            "label_name": r.label_name,
            "name": r.name,
            "snr_db": float(r.snr_db) if pd.notna(r.snr_db) else np.nan,
            "duration": float(r.duration),
            "f0_ok": bool(r.f0_ok),
            "f0_bad_reason": "" if pd.isna(r.f0_bad_reason) else str(r.f0_bad_reason),
            **res,
        }
        test_rows.append(row)
        if in_h9:
            h9_cache[key] = row

    test_df = pd.DataFrame(test_rows)

    # Audit remaining H9 clips (train/validation)
    h9_rows = []
    for r in h9_merged.itertuples(index=False):
        key = (str(r.split), int(r.index))
        if key in h9_cache:
            base = dict(h9_cache[key])
        else:
            ft, fhz = tracks.get(key, (np.zeros(0), np.zeros(0)))
            res, _, _ = audit_single_clip(folder / r.file, ft, fhz, compute_h9_dev=True)
            base = {
                "split": str(r.split),
                "index": int(r.index),
                "label_name": r.label_name,
                "name": r.name,
                "snr_db": float(r.snr_db) if pd.notna(r.snr_db) else np.nan,
                "duration": float(r.duration),
                "f0_ok": bool(r.f0_ok),
                "f0_bad_reason": "" if pd.isna(r.f0_bad_reason) else str(r.f0_bad_reason),
                **res,
            }
        base["core_match"] = str(r.core_match)
        base["notes"] = "" if pd.isna(r.notes) else str(r.notes)
        h9_rows.append(base)
    h9_df = pd.DataFrame(h9_rows)

    # Overall test summary
    n_clips = len(test_df)
    n_ge2 = int((test_df["n_kept"] >= 2).sum())
    n_abstain = n_clips - n_ge2
    tot_frames = int(test_df["n_kept"].sum())
    tot_trans = int(test_df["n_transitions"].sum())
    print(f"Audited **all {n_clips} held-out `test` clips** ({n_ge2} with >= 2 kept frames, {n_abstain} with < 2 kept frames; "
          f"{tot_frames:,} kept `f0.csv` frames, {tot_trans:,} frame-to-frame transitions) plus **all {len(h9_df)} H9 clips**.\n")

    print("## A1. Overall `test` frame-level and clip-level error rates\n")
    print("| Metric | Frame count / share | Clip count / share (of >=2-frame clips) |")
    print("| --- | ---: | ---: |")

    ge2 = test_df[test_df["n_kept"] >= 2]
    summary_items = [
        ("2x harmonic lock", "n_harm2x", ge2["n_harm2x"] >= 2),
        ("0.5x subharmonic lock", "n_sub05x", ge2["n_sub05x"] >= 2),
        ("Any octave/harmonic lock", "n_octave", (ge2["n_octave"] / ge2["n_kept"] >= 0.10) & (ge2["n_octave"] >= 2)),
        ("Low-SNR bin (< 6 dB)", "n_low_snr", (ge2["n_low_snr"] / ge2["n_kept"] >= 0.25) & (ge2["n_low_snr"] >= 3)),
        ("3-5 kHz band lock", "n_low_band", ge2["n_low_band"] >= 2),
        ("Any noise-floor/low-band lock", "n_noise_floor", (ge2["n_noise_floor"] / ge2["n_kept"] >= 0.25) & (ge2["n_noise_floor"] >= 3)),
        ("Isolated 1-frame spike (>5 st)", "n_iso1", ge2["n_iso1"] >= 1),
        ("Isolated 1-2 frame spike (>5 st)", "n_iso_spike", ge2["n_iso_spike"] >= 1),
    ]
    for label, col, clip_cond in summary_items:
        fc = int(test_df[col].sum())
        cc = int(clip_cond.sum())
        print(f"| {label} | {fc:,} ({100.0 * fc / tot_frames:.2f}%) | {cc} / {n_ge2} ({100.0 * cc / n_ge2:.1f}%) |")
    lj_cnt = int(test_df["n_large_jumps"].sum())
    lj_clips = int((ge2["n_large_jumps"] >= 2).sum())
    lj_any1 = int((ge2["n_large_jumps"] >= 1).sum())
    print(f"| Large discontinuities (>5 st/frame) | {lj_cnt:,} / {tot_trans:,} ({100.0 * lj_cnt / tot_trans:.2f}%) | "
          f"{lj_clips} >=2 jumps ({100.0 * lj_clips / n_ge2:.1f}%); {lj_any1} >=1 ({100.0 * lj_any1 / n_ge2:.1f}%) |")
    any_err_n = int(ge2["any_tracker_error"].sum())
    sev_err_n = int(ge2["severe_tracker_error"].sum())
    any_err_rate = any_err_n / n_ge2
    sev_err_rate = sev_err_n / n_ge2
    print(f"| **Any substantial tracker error (primary)** | — | **{any_err_n} / {n_ge2} ({100.0 * any_err_rate:.1f}%)** |")
    print(f"| **Severe tracker error** | — | **{sev_err_n} / {n_ge2} ({100.0 * sev_err_rate:.1f}%)** |")
    print(f"| Clip-boundary: loose box (>=40% empty) | median empty {100.0 * test_df['empty_share'].median():.1f}% | "
          f"{int(test_df['loose_box'].sum())} / {n_clips} ({100.0 * test_df['loose_box'].mean():.1f}%) |")
    edge_either = test_df["start_cutoff"] | test_df["end_cutoff"]
    print(f"| Clip-boundary: energy at edge (<=15 ms) | start {100.0 * test_df['start_cutoff'].mean():.1f}%, "
          f"end {100.0 * test_df['end_cutoff'].mean():.1f}% | {int(edge_either.sum())} / {n_clips} ({100.0 * edge_either.mean():.1f}%) |")

    # Breakdown by all 10 whistle types
    print("\n## A2. Breakdown by whistle type (all 10 types, `test` split)\n")
    print("| Type | Clips (>=2f) | Kept frames | 2x harm % | 0.5x sub % | Noise-floor % | Iso-spike clips % | >5st jump/trans % | Any err clips % | Severe % | Loose box % | Edge cut % | `f0_ok=F` % |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for tname in ALL_TYPES:
        sub = test_df[test_df["label_name"] == tname]
        s2 = sub[sub["n_kept"] >= 2]
        kf = int(sub["n_kept"].sum())
        tr = int(sub["n_transitions"].sum())
        n2 = len(s2)
        print(
            f"| {tname} | {len(sub)} ({n2}) | {kf:,} | "
            f"{100.0 * sub['n_harm2x'].sum() / max(kf, 1):.2f} | "
            f"{100.0 * sub['n_sub05x'].sum() / max(kf, 1):.2f} | "
            f"{100.0 * sub['n_noise_floor'].sum() / max(kf, 1):.2f} | "
            f"{100.0 * (s2['n_iso_spike'] >= 1).sum() / max(n2, 1):.1f} | "
            f"{100.0 * sub['n_large_jumps'].sum() / max(tr, 1):.2f} | "
            f"{100.0 * s2['any_tracker_error'].sum() / max(n2, 1):.1f} | "
            f"{100.0 * s2['severe_tracker_error'].sum() / max(n2, 1):.1f} | "
            f"{100.0 * sub['loose_box'].mean():.1f} | "
            f"{100.0 * (sub['start_cutoff'] | sub['end_cutoff']).mean():.1f} | "
            f"{100.0 * (~sub['f0_ok']).mean():.1f} |"
        )

    # Breakdown by snr_db quartile
    print("\n## A3. Breakdown by `snr_db` quartile (`test` split)\n")
    valid_snr = test_df["snr_db"].notna()
    q_edges = np.quantile(test_df.loc[valid_snr, "snr_db"], [0.0, 0.25, 0.5, 0.75, 1.0])
    test_df["snr_q"] = pd.qcut(test_df["snr_db"], 4, labels=["Q1 (lowest)", "Q2", "Q3", "Q4 (highest)"])
    print(f"SNR quartile edges (dB): {q_edges[0]:.2f}, {q_edges[1]:.2f}, {q_edges[2]:.2f}, {q_edges[3]:.2f}, {q_edges[4]:.2f} "
          f"(missing SNR: {int((~valid_snr).sum())})\n")
    print("| SNR quartile | Clips (>=2f) | Kept frames | Octave % | Noise-floor % | Iso-spike clips % | Any err clips % | Severe % | Loose box % | `f0_ok=F` % |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for qlab in ["Q1 (lowest)", "Q2", "Q3", "Q4 (highest)"]:
        sub = test_df[test_df["snr_q"] == qlab]
        s2 = sub[sub["n_kept"] >= 2]
        kf = int(sub["n_kept"].sum())
        n2 = len(s2)
        print(
            f"| {qlab} | {len(sub)} ({n2}) | {kf:,} | "
            f"{100.0 * sub['n_octave'].sum() / max(kf, 1):.2f} | "
            f"{100.0 * sub['n_noise_floor'].sum() / max(kf, 1):.2f} | "
            f"{100.0 * (s2['n_iso_spike'] >= 1).sum() / max(n2, 1):.1f} | "
            f"{100.0 * s2['any_tracker_error'].sum() / max(n2, 1):.1f} | "
            f"{100.0 * s2['severe_tracker_error'].sum() / max(n2, 1):.1f} | "
            f"{100.0 * sub['loose_box'].mean():.1f} | "
            f"{100.0 * (~sub['f0_ok']).mean():.1f} |"
        )

    # f0_ok flag audit
    print("\n## A4. OpenWhistle `f0_ok` flag audit (`test` split)\n")
    flag_bad = ~ge2["f0_ok"]
    f0_ok_metrics = {}
    print("| Ground-truth error target | TP (flagged & err) | FN (missed err) | FP (flagged clean) | TN (ok & clean) | Sensitivity | Specificity | Precision | FNR |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, target in [
        ("any_tracker_error (>=2f clips)", ge2["any_tracker_error"]),
        ("severe_tracker_error (>=2f clips)", ge2["severe_tracker_error"]),
        ("any_error OR <2 kept frames (all 1253)", test_df["any_tracker_error"] | (test_df["n_kept"] < 2)),
    ]:
        fb = (~test_df["f0_ok"]) if len(target) == len(test_df) else flag_bad
        tp = int((fb & target).sum())
        fn = int((~fb & target).sum())
        fp = int((fb & ~target).sum())
        tn = int((~fb & ~target).sum())
        sens = tp / max(tp + fn, 1)
        spec = tn / max(tn + fp, 1)
        prec = tp / max(tp + fp, 1)
        fnr = fn / max(tp + fn, 1)
        f0_ok_metrics[label] = {"tp": tp, "fn": fn, "fp": fp, "tn": tn, "sens": sens, "spec": spec, "prec": prec, "fnr": fnr}
        print(f"| {label} | {tp} | {fn} | {fp} | {tn} | {sens:.3f} | {spec:.3f} | {prec:.3f} | {fnr:.3f} |")

    bad_reasons = Counter(r if r else "(empty)" for r in test_df.loc[~test_df["f0_ok"], "f0_bad_reason"])
    print("\n`f0_ok == False` breakdown on `test`: "
          + (
              ", ".join(f"{k}: {v}" for k, v in sorted(bad_reasons.items(), key=lambda kv: (-kv[1], kv[0])))
              if bad_reasons
              else "none"
          ))

    # H9 210-clip cross-reference
    print("\n## A5. Cross-reference on the 210 H9 clips (against Reader 1 hand codes & H9 peak contour)\n")
    print("| H9 Reader 1 `core_match` | Clips (>=2f) | Any err % | Severe % | Octave frame % | Noise-floor frame % | Iso-spike clips % | Median |f0 - H9 contour| (Hz) | `f0_ok=F` % |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for cm in ["yes", "partly", "no", "unreadable"]:
        sub = h9_df[h9_df["core_match"] == cm]
        s2 = sub[sub["n_kept"] >= 2]
        kf = int(sub["n_kept"].sum())
        n2 = len(s2)
        med_dev = float(sub["h9_med_abs_hz"].median()) if sub["h9_med_abs_hz"].notna().any() else np.nan
        print(
            f"| {cm} | {len(sub)} ({n2}) | "
            f"{100.0 * s2['any_tracker_error'].sum() / max(n2, 1):.1f} | "
            f"{100.0 * s2['severe_tracker_error'].sum() / max(n2, 1):.1f} | "
            f"{100.0 * sub['n_octave'].sum() / max(kf, 1):.2f} | "
            f"{100.0 * sub['n_noise_floor'].sum() / max(kf, 1):.2f} | "
            f"{100.0 * (s2['n_iso_spike'] >= 1).sum() / max(n2, 1):.1f} | "
            f"{med_dev:.0f} | "
            f"{100.0 * (~sub['f0_ok']).mean():.1f} |"
        )
    # Check competing explanation: H9 clips whose notes mention overlapping/crossing whistle
    ov_note = h9_df["notes"].str.contains(r"cross|another|second|overlap|two whistle", case=False, regex=True)
    h9_ov_sub = h9_df[ov_note & (h9_df["n_kept"] >= 2)]
    h9_clean_sub = h9_df[(~ov_note) & (h9_df["n_kept"] >= 2)]
    print(
        f"\nCompeting explanation check (overlapping whistles in H9 notes): "
        f"overlap-noted clips ({len(h9_ov_sub)}) have {100.0 * h9_ov_sub['any_tracker_error'].mean():.1f}% any-error "
        f"({100.0 * h9_ov_sub['n_octave'].sum() / max(h9_ov_sub['n_kept'].sum(), 1):.2f}% octave frames) vs "
        f"non-overlap-noted clips ({len(h9_clean_sub)}) with {100.0 * h9_clean_sub['any_tracker_error'].mean():.1f}% any-error "
        f"({100.0 * h9_clean_sub['n_octave'].sum() / max(h9_clean_sub['n_kept'].sum(), 1):.2f}% octave frames)."
    )

    # 10 worst concrete failure clips in test
    print("\n## A6. Ten worst concrete `f0.csv` failure clips (`test` split, >= 5 kept frames)\n")
    ge5 = test_df[test_df["n_kept"] >= 5].copy()
    ge5["oct_share"] = ge5["n_octave"] / ge5["n_kept"]
    ge5["nf_share"] = ge5["n_noise_floor"] / ge5["n_kept"]
    ge5["severity"] = ge5["max_jump_st"] + 50.0 * (ge5["oct_share"] + ge5["nf_share"])
    worst10 = ge5.sort_values(["severity", "index"], ascending=[False, True]).head(10)
    print("| Rank | Test idx | Type | Session | SNR (dB) | `f0_ok` | Kept f | Oct % | Noise % | Iso / >5st | Exact largest Hz jump (semitones) |")
    print("| ---: | ---: | --- | --- | ---: | --- | ---: | ---: | ---: | --- | --- |")
    for rank, r in enumerate(worst10.itertuples(index=False), 1):
        fa = f" -> {r.jump_f_after:.0f}" if np.isfinite(r.jump_f_after) else ""
        jump_str = f"{r.jump_f_before:.0f} -> {r.jump_f_to:.0f}{fa} Hz ({r.max_jump_st:.1f} st at t={r.jump_t:.3f}s)"
        print(
            f"| {rank} | {r.index} | {r.label_name} | {r.name} | {r.snr_db:.1f} | {r.f0_ok} | {r.n_kept} | "
            f"{100.0 * r.oct_share:.1f} | {100.0 * r.nf_share:.1f} | {r.n_iso_spike} / {r.n_large_jumps} | {jump_str} |"
        )

    # Downstream H1o contour roughness & despiking check
    print("\n## A7. Downstream impact on H1o (T04) contour roughness and verdict\n")
    train_lab = labels[labels["split"] == "train"].sort_values("index", kind="stable")
    raw_train_parts = []
    desp_train_parts = []
    for r in train_lab.itertuples(index=False):
        ft, fhz = tracks.get(("train", int(r.index)), (np.zeros(0), np.zeros(0)))
        s_raw = build_h1o_series(ft, fhz)
        if s_raw is not None:
            raw_train_parts.extend(parts(s_raw))
        if len(fhz) >= 2:
            iso1, iso2, _ = detect_isolated_spikes(fhz)
            keep_d = ~(iso1 | iso2)
            s_d = build_h1o_series(ft[keep_d], fhz[keep_d])
            if s_d is not None:
                desp_train_parts.extend(parts(s_d))

    raw_dur_e = tercile_edges([q[1] for q in raw_train_parts])
    raw_span_e = tercile_edges([q[2] for q in raw_train_parts])
    desp_dur_e = tercile_edges([q[1] for q in desp_train_parts])
    desp_span_e = tercile_edges([q[2] for q in desp_train_parts])
    print(f"Train bin edges (raw, {len(raw_train_parts)} parts): dur {raw_dur_e[0]:.3f}, {raw_dur_e[1]:.3f} s; span {raw_span_e[0]:.0f}, {raw_span_e[1]:.0f} Hz")
    print(f"Train bin edges (despiked, {len(desp_train_parts)} parts): dur {desp_dur_e[0]:.3f}, {desp_dur_e[1]:.3f} s; span {desp_span_e[0]:.0f}, {desp_span_e[1]:.0f} Hz\n")

    test_raw_items, test_desp_items, test_clean_items = [], [], []
    for r in test_lab.itertuples(index=False):
        idx = int(r.index)
        ft, fhz = tracks.get(("test", idx), (np.zeros(0), np.zeros(0)))
        iso_mask, low_snr_mask = test_masks[idx]
        test_raw_items.append((idx, r.name, r.label_name, build_h1o_series(ft, fhz)))
        if len(fhz) >= 2:
            keep_d = ~iso_mask
            keep_c = (~iso_mask) & (~low_snr_mask)
            test_desp_items.append((idx, r.name, r.label_name, build_h1o_series(ft[keep_d], fhz[keep_d])))
            test_clean_items.append((idx, r.name, r.label_name, build_h1o_series(ft[keep_c], fhz[keep_c])))
        else:
            test_desp_items.append((idx, r.name, r.label_name, None))
            test_clean_items.append((idx, r.name, r.label_name, None))

    res_raw = run_h1o_pipeline("Raw H1o (baseline)", test_raw_items, raw_dur_e, raw_span_e)
    res_desp = run_h1o_pipeline("Despiked H1o (drop >5st spikes)", test_desp_items, desp_dur_e, desp_span_e)
    res_clean = run_h1o_pipeline("Despiked + SNR>=6dB (diagnostic*)", test_clean_items, desp_dur_e, desp_span_e)

    print("| Pipeline | Whistles | Parts | Mean |df/dt| real (null range) Hz/s | Med |2nd diff| real (null range) Hz | Mean turns real (null range) | Top-10 cov real (null) | Entropy real (null) | H1o verdict |")
    print("| --- | ---: | ---: | --- | --- | --- | --- | --- | --- |")
    for res in (res_raw, res_desp, res_clean):
        print(
            f"| {res['name']} | {res['whistles']} | {res['parts']} | "
            f"{res['dfdt_real']:.0f} ({res['dfdt_null_lo']:.0f}-{res['dfdt_null_hi']:.0f}) | "
            f"{res['d2_real']:.1f} ({res['d2_null_lo']:.1f}-{res['d2_null_hi']:.1f}) | "
            f"{res['turns_real']:.2f} ({res['turns_null_lo']:.2f}-{res['turns_null_hi']:.2f}) | "
            f"{res['cov_real']:.3f} ({fmt_range(res['cov_null'])}) [{res['cov_cell']}] | "
            f"{res['ent_real']:.3f} ({fmt_range(res['ent_null'])}) [{res['ent_cell']}] | "
            f"{res['verdict']} |"
        )
    print("\n*Diagnostic row applies the frozen despiked train bin edges to SNR-cleaned test contours; smoothness metrics do not depend on bin edges.")

    dfdt_drop = 100.0 * (res_raw["dfdt_real"] - res_desp["dfdt_real"]) / max(res_raw["dfdt_real"], 1e-9)
    d2_drop = 100.0 * (res_raw["d2_real"] - res_desp["d2_real"]) / max(res_raw["d2_real"], 1e-9)
    print(f"\nDespiking effect on H1o test contours: mean |df/dt| changes by {-dfdt_drop:+.1f}% "
          f"({res_raw['dfdt_real']:.0f} -> {res_desp['dfdt_real']:.0f} Hz/s); "
          f"median |2nd diff| changes by {-d2_drop:+.1f}% ({res_raw['d2_real']:.1f} -> {res_desp['d2_real']:.1f} Hz).")

    return {
        "test_df": test_df,
        "h9_df": h9_df,
        "any_err_rate": any_err_rate,
        "sev_err_rate": sev_err_rate,
        "f0_ok_sens": f0_ok_metrics["any_tracker_error (>=2f clips)"]["sens"],
        "f0_ok_spec": f0_ok_metrics["any_tracker_error (>=2f clips)"]["spec"],
        "h1o_raw": res_raw,
        "h1o_desp": res_desp,
        "h1o_clean": res_clean,
    }


# ======================================================================
# Part B: 42-Pair Reply-Opportunity Census & 80%-Power MDRR Ceiling
# ======================================================================


def prepare_part_b_sessions(df: pd.DataFrame) -> tuple[list[dict], dict[str, int]]:
    """Prepare per-session clean whistle arrays and exact Step 0-3 flags."""
    d = df.sort_values(["name", "onset", "offset", "index"], kind="stable").reset_index(drop=True)
    sessions = []
    overlap_pair_count = 0
    for name, g in d.groupby("name", sort=True):
        on = g["onset"].to_numpy(dtype=np.float64)
        off = g["offset"].to_numpy(dtype=np.float64)
        labs = g["label_name"].to_numpy(dtype=object)
        n = len(g)
        r_dur = max(float(g["recording_duration"].iloc[0]), float(off.max()) if n else 0.0)
        distinct_types = len(set(labs))
        multi_type = distinct_types >= 2

        # Step 2: cross-type >= 50% box-overlap double-labeled pairs (H10 exact definition)
        in_overlap = np.zeros(n, dtype=bool)
        for i in range(n):
            for j in range(i + 1, n):
                if on[j] >= off[i]:
                    break
                if labs[i] != labs[j]:
                    ov = min(off[i], off[j]) - on[j]
                    short = min(off[i] - on[i], off[j] - on[j])
                    if short > 0 and ov >= OVERLAP_FRAC * short:
                        in_overlap[i] = True
                        in_overlap[j] = True
                        overlap_pair_count += 1

        # Step 3: causal 0.400 s inter-onset dead-time among Step-2 surviving whistles
        cue_ok = np.zeros(n, dtype=bool)
        if multi_type:
            prev_on = -1e18
            for i in range(n):
                if in_overlap[i]:
                    continue
                if on[i] - prev_on >= DEAD_TIME_S - 1e-12:
                    cue_ok[i] = True
                    prev_on = on[i]

        sessions.append(
            {
                "name": str(name),
                "split": str(g["split"].iloc[0]),
                "date": session_date(str(name)),
                "R": r_dur,
                "multi_type": multi_type,
                "on": on,
                "off": off,
                "lab": labs,
                "clean": ~in_overlap,
                "cue_ok": cue_ok,
            }
        )
    return sessions, {"overlap_pairs": overlap_pair_count}


def type_mask(labs: np.ndarray, tname: str) -> np.ndarray:
    if tname == "SW_ANY":
        return np.array([str(x).startswith("SW_") for x in labs], dtype=bool)
    return labs == tname


def n_prime(on_b: np.ndarray, t: np.ndarray, s: np.ndarray, r_dur: float) -> np.ndarray:
    """Count shifted B onsets ((on_b + s) mod R) <= t, vectorized over shifts s and times t."""
    nb = len(on_b)
    t = np.clip(t, 0.0, r_dur)
    after = np.searchsorted(on_b, t - s, side="right") + nb - np.searchsorted(on_b, r_dur - s, side="right")
    before = np.searchsorted(on_b, t - s + r_dur, side="right") - np.searchsorted(on_b, r_dur - s, side="right")
    return np.where(t >= s, after, before)


def count_clean_replies(
    on_a: np.ndarray,
    off_a: np.ndarray,
    on_b: np.ndarray,
    r_dur: float,
    shifts: np.ndarray,
    w_sec: float,
) -> np.ndarray:
    """Count clean A cues with >= 1 shifted clean B onset in (on_a + DEAD_TIME_S, min(off_a + w_sec, R)]."""
    if len(on_a) == 0 or len(on_b) == 0:
        return np.zeros(len(shifts), dtype=np.int64)
    lo = np.minimum(on_a + DEAD_TIME_S, r_dur)
    hi = np.maximum(lo, np.minimum(off_a + w_sec, r_dur))
    valid = hi > lo
    if not np.any(valid):
        return np.zeros(len(shifts), dtype=np.int64)
    lo_v = lo[valid][None, :]
    hi_v = hi[valid][None, :]
    s_col = shifts[:, None]
    k = n_prime(on_b, hi_v, s_col, r_dur) - n_prime(on_b, lo_v, s_col, r_dur)
    return (k > 0).sum(axis=1)


def compute_funnel_for_pair(sessions: list[dict], a: str, b: str) -> dict:
    s0 = s1 = s2 = s3 = s4 = s5 = 0
    sess_counts: dict[str, int] = {}
    day_counts: dict[date, int] = defaultdict(int)
    qual_sessions = []
    for s in sessions:
        ma = type_mask(s["lab"], a)
        mb = type_mask(s["lab"], b)
        c0 = int(ma.sum())
        s0 += c0
        if not s["multi_type"]:
            continue
        s1 += c0
        c2_mask = ma & s["clean"]
        s2 += int(c2_mask.sum())
        c3_mask = ma & s["cue_ok"]
        c3 = int(c3_mask.sum())
        s3 += c3
        b_clean_mask = mb & s["clean"]
        if c3 > 0 and b_clean_mask.any():
            s4 += c3
            sess_counts[s["name"]] = c3
            day_counts[s["date"]] += c3
            on_a = s["on"][c3_mask]
            off_a = s["off"][c3_mask]
            on_b = np.sort(s["on"][b_clean_mask])
            # Step 5: B active within +/-60 s of onset_A
            idx_lo = np.searchsorted(on_b, on_a - 60.0, side="left")
            idx_hi = np.searchsorted(on_b, on_a + 60.0, side="right")
            s5 += int(np.sum(idx_hi > idx_lo))
            qual_sessions.append((s["R"], on_a, off_a, on_b))

    n_sess = len(sess_counts)
    n_days = len(day_counts)
    if s4 > 0:
        top_sess_name, top_sess_n = sorted(sess_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        top_sess_share = top_sess_n / s4
        top_day_n = max(day_counts.values())
        top_day_share = top_day_n / s4
        shares = np.array(list(sess_counts.values()), dtype=np.float64) / s4
        eff_sess = float(1.0 / np.sum(shares ** 2))
    else:
        top_sess_name, top_sess_share, top_day_share, eff_sess = "—", 0.0, 0.0, 0.0

    return {
        "s0": s0,
        "s1": s1,
        "s2": s2,
        "s3": s3,
        "s4": s4,
        "s5": s5,
        "n_sess": n_sess,
        "n_days": n_days,
        "top_sess_name": top_sess_name,
        "top_sess_share": top_sess_share,
        "top_day_share": top_day_share,
        "eff_sess": eff_sess,
        "qual_sessions": qual_sessions,
    }


def compute_mdrr(
    qual_sessions: list[tuple[float, np.ndarray, np.ndarray, np.ndarray]],
    n_opp: int,
    w_sec: float,
    seed_key: int,
) -> dict:
    """Compute observed count, circular-shift null, critical threshold k_crit, and
    Rao-Blackwellized 80%-power MDRR for one pair and window."""
    if n_opp == 0 or not qual_sessions:
        return {
            "obs": 0,
            "mu0": 0.0,
            "p0": 0.0,
            "k_crit": 1,
            "alpha_actual": 0.0,
            "mdrr": float("inf"),
            "y_bg": np.zeros(N_BG, dtype=np.int64),
        }

    rng_null = np.random.default_rng([SEED, 1, int(round(w_sec * 10)), seed_key])
    rng_bg = np.random.default_rng([SEED, 2, int(round(w_sec * 10)), seed_key])

    obs = 0
    y_null = np.zeros(N_NULL, dtype=np.int64)
    y_bg = np.zeros(N_BG, dtype=np.int64)
    zero_shift = np.zeros(1, dtype=np.float64)

    for r_dur, on_a, off_a, on_b in qual_sessions:
        obs += int(count_clean_replies(on_a, off_a, on_b, r_dur, zero_shift, w_sec)[0])
        s_null = rng_null.uniform(0.0, r_dur, N_NULL)
        y_null += count_clean_replies(on_a, off_a, on_b, r_dur, s_null, w_sec)
        s_bg = rng_bg.uniform(0.0, r_dur, N_BG)
        y_bg += count_clean_replies(on_a, off_a, on_b, r_dur, s_bg, w_sec)

    mu0 = float(np.mean(y_null))
    p0 = mu0 / n_opp

    # Smallest integer k >= 1 with P_null(Y_null >= k) <= ALPHA
    max_null = int(y_null.max())
    k_crit = max_null + 1
    for k in range(1, max_null + 2):
        if float(np.mean(y_null >= k)) <= ALPHA:
            k_crit = k
            break
    alpha_actual = float(np.mean(y_null >= k_crit))

    if mu0 <= 0.0 or p0 <= 0.0:
        mdrr = float("inf")
    else:
        def power_at_rr(rr: float) -> float:
            p1 = min(1.0, rr * p0)
            q = (p1 - p0) / (1.0 - p0) if p0 < 1.0 else 1.0
            q = max(0.0, min(1.0, q))
            need = k_crit - y_bg
            rem = n_opp - y_bg
            probs = np.where(
                need <= 0,
                1.0,
                np.where(need > rem, 0.0, stats.binom.sf(need - 1, rem, q)),
            )
            return float(np.mean(probs))

        rr_max = 1.0 / p0
        if power_at_rr(1.0) >= TARGET_POWER:
            mdrr = 1.0
        elif power_at_rr(rr_max) < TARGET_POWER:
            mdrr = float("inf")
        else:
            lo, hi = 1.0, rr_max
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if power_at_rr(mid) >= TARGET_POWER:
                    hi = mid
                else:
                    lo = mid
            mdrr = hi

    return {
        "obs": obs,
        "mu0": mu0,
        "p0": p0,
        "k_crit": k_crit,
        "alpha_actual": alpha_actual,
        "mdrr": mdrr,
        "y_bg": y_bg,
    }


def classify_power(n_sess: int, mdrr: float) -> str:
    if n_sess < MIN_SESS_POWERED or not math.isfinite(mdrr) or mdrr > MDRR_MODERATE:
        return "underpowered"
    if mdrr <= MDRR_ADEQUATE:
        return "adequate"
    return "moderate"


def run_part_b(labels: pd.DataFrame) -> dict:
    print("\n# Part B: 42-Pair Reply-Opportunity Census & 80%-Power MDRR Ceiling\n")
    all_sessions, meta = prepare_part_b_sessions(labels)
    split_sets = {
        "train": [s for s in all_sessions if s["split"] == "train"],
        "validation": [s for s in all_sessions if s["split"] == "validation"],
        "test": [s for s in all_sessions if s["split"] == "test"],
        "val+test": [s for s in all_sessions if s["split"] in ("validation", "test")],
    }
    print(
        f"Sessions by split: train {len(split_sets['train'])}, validation {len(split_sets['validation'])}, "
        f"test {len(split_sets['test'])}, validation+test pooled {len(split_sets['val+test'])} (total {len(all_sessions)})."
    )
    print(f"Dataset-wide cross-type >=50% box-overlap pairs: {meta['overlap_pairs']} (matching H10's definition).\n")

    # Split-level aggregate funnel for all signature whistles and NSW_1
    print("## B1. Split-level aggregate attrition funnel\n")
    print("| Split | Sessions (multi-type) | Total whistles | Total SW | Multi-type SW | Clean SW (no >=50% ov) | Dead-time SW (>=0.400s) | Clean NSW_1 | Dead-time NSW_1 |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for sp_name in ("train", "validation", "test", "val+test"):
        ss = split_sets[sp_name]
        n_mt = sum(s["multi_type"] for s in ss)
        tot_w = sum(len(s["lab"]) for s in ss)
        tot_sw = sum(int(type_mask(s["lab"], "SW_ANY").sum()) for s in ss)
        mt_sw = sum(int(type_mask(s["lab"], "SW_ANY").sum()) for s in ss if s["multi_type"])
        cl_sw = sum(int((type_mask(s["lab"], "SW_ANY") & s["clean"]).sum()) for s in ss if s["multi_type"])
        dt_sw = sum(int((type_mask(s["lab"], "SW_ANY") & s["cue_ok"]).sum()) for s in ss if s["multi_type"])
        cl_n1 = sum(int((type_mask(s["lab"], "NSW_1") & s["clean"]).sum()) for s in ss if s["multi_type"])
        dt_n1 = sum(int((type_mask(s["lab"], "NSW_1") & s["cue_ok"]).sum()) for s in ss if s["multi_type"])
        print(f"| {sp_name} | {len(ss)} ({n_mt}) | {tot_w} | {tot_sw} | {mt_sw} | {cl_sw} | {dt_sw} | {cl_n1} | {dt_n1} |")

    ordered_sig_pairs = [(a, b) for a in SIG_TYPES for b in SIG_TYPES if a != b]
    extra_pairs = [("SW_ANY", "NSW_1"), ("NSW_1", "SW_ANY")]
    all_pairs = ordered_sig_pairs + extra_pairs

    pair_results = []
    for p_idx, (a, b) in enumerate(all_pairs):
        fun_tr = compute_funnel_for_pair(split_sets["train"], a, b)
        fun_va = compute_funnel_for_pair(split_sets["validation"], a, b)
        fun_te = compute_funnel_for_pair(split_sets["test"], a, b)
        fun_vt = compute_funnel_for_pair(split_sets["val+test"], a, b)

        md2 = compute_mdrr(fun_vt["qual_sessions"], fun_vt["s4"], 2.0, p_idx)
        md5 = compute_mdrr(fun_vt["qual_sessions"], fun_vt["s4"], 5.0, p_idx)
        cls2 = classify_power(fun_vt["n_sess"], md2["mdrr"])
        cls5 = classify_power(fun_vt["n_sess"], md5["mdrr"])

        pair_results.append(
            {
                "pair_idx": p_idx,
                "a": a,
                "b": b,
                "is_sig_pair": (a != "SW_ANY" and b != "SW_ANY"),
                "tr_s4": fun_tr["s4"],
                "va_s4": fun_va["s4"],
                "te_s4": fun_te["s4"],
                "vt_s0": fun_vt["s0"],
                "vt_s1": fun_vt["s1"],
                "vt_s2": fun_vt["s2"],
                "vt_s3": fun_vt["s3"],
                "vt_s4": fun_vt["s4"],
                "vt_s5": fun_vt["s5"],
                "n_sess": fun_vt["n_sess"],
                "n_days": fun_vt["n_days"],
                "top_sess_name": fun_vt["top_sess_name"],
                "top_sess_share": fun_vt["top_sess_share"],
                "top_day_share": fun_vt["top_day_share"],
                "eff_sess": fun_vt["eff_sess"],
                "obs2": md2["obs"],
                "mu0_2": md2["mu0"],
                "kcrit2": md2["k_crit"],
                "mdrr2": md2["mdrr"],
                "cls2": cls2,
                "obs5": md5["obs"],
                "mu0_5": md5["mu0"],
                "kcrit5": md5["k_crit"],
                "mdrr5": md5["mdrr"],
                "cls5": cls5,
                "y_bg2": md2["y_bg"],
                "p0_2": md2["p0"],
            }
        )

    # Sort signature pairs by W=2s MDRR ascending (then vt_s4 descending), keep extra pairs at bottom
    sig_res = sorted(
        [r for r in pair_results if r["is_sig_pair"]],
        key=lambda r: (r["mdrr2"] if math.isfinite(r["mdrr2"]) else 1e9, -r["vt_s4"], r["a"], r["b"]),
    )
    ext_res = [r for r in pair_results if not r["is_sig_pair"]]

    def short(t: str) -> str:
        return t.replace("SW_", "") if t != "SW_ANY" else "SW"

    def fmt_mdrr(v: float) -> str:
        return f"{v:.2f}x" if math.isfinite(v) else "inf"

    print("\n## B2. Complete 42-pair + NSW_1 census, concentration, and 80%-power MDRR (`validation + test`, 116 sessions)\n")
    print(
        "| Pair (A -> B) | Train clean | Val clean | Test clean | V+T funnel (S0/S1/S2/S3/S4/±60s) | "
        "Sess / Days | Top-1 sess % | Top-1 day % | Eff sess | W=2s obs / mu0 (k_c) | W=2s MDRR | W=2s Class | "
        "W=5s obs / mu0 (k_c) | W=5s MDRR | W=5s Class |"
    )
    print("| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | --- | ---: | --- | --- | ---: | --- |")
    for r in sig_res + ext_res:
        fun_str = f"{r['vt_s0']}/{r['vt_s1']}/{r['vt_s2']}/{r['vt_s3']}/{r['vt_s4']}/{r['vt_s5']}"
        print(
            f"| {short(r['a'])} -> {short(r['b'])} | {r['tr_s4']} | {r['va_s4']} | {r['te_s4']} | {fun_str} | "
            f"{r['n_sess']} / {r['n_days']} | {100.0 * r['top_sess_share']:.1f} | {100.0 * r['top_day_share']:.1f} | "
            f"{r['eff_sess']:.1f} | {r['obs2']} / {r['mu0_2']:.2f} ({r['kcrit2']}) | {fmt_mdrr(r['mdrr2'])} | {r['cls2']} | "
            f"{r['obs5']} / {r['mu0_5']:.2f} ({r['kcrit5']}) | {fmt_mdrr(r['mdrr5'])} | {r['cls5']} |"
        )

    # Summary counts of power classes
    cls2_cnt = Counter(r["cls2"] for r in sig_res)
    cls5_cnt = Counter(r["cls5"] for r in sig_res)
    nonzero_sig = [r for r in sig_res if r["vt_s4"] > 0]
    med_top_sess = float(np.median([r["top_sess_share"] for r in nonzero_sig])) if nonzero_sig else 0.0
    med_top_day = float(np.median([r["top_day_share"] for r in nonzero_sig])) if nonzero_sig else 0.0

    print("\n## B3. Power classification summary (42 ordered signature pairs on `validation + test`)\n")
    print(f"- **W = 2.0 s (primary):** adequate (`MDRR <= 2.0`, `n_sess >= 10`): **{cls2_cnt['adequate']} / 42**; "
          f"moderate (`2.0 < MDRR <= 3.5`, `n_sess >= 10`): **{cls2_cnt['moderate']} / 42**; "
          f"underpowered (`MDRR > 3.5` or `n_sess < 10`): **{cls2_cnt['underpowered']} / 42**.")
    print(f"- **W = 5.0 s (secondary):** adequate: **{cls5_cnt['adequate']} / 42**; "
          f"moderate: **{cls5_cnt['moderate']} / 42**; underpowered: **{cls5_cnt['underpowered']} / 42**.")
    print(f"- **Concentration across {len(nonzero_sig)} active signature pairs:** "
          f"median top-1 session share **{100.0 * med_top_sess:.1f}%**, median top-1 day share **{100.0 * med_top_day:.1f}%**.")
    print(f"- **Adequately powered pairs at W = 2 s:** "
          + (", ".join(f"{short(r['a'])}->{short(r['b'])} ({fmt_mdrr(r['mdrr2'])})" for r in sig_res if r["cls2"] == "adequate") or "none"))
    print(f"- **Moderately powered pairs at W = 2 s:** "
          + (", ".join(f"{short(r['a'])}->{short(r['b'])} ({fmt_mdrr(r['mdrr2'])})" for r in sig_res if r["cls2"] == "moderate") or "none"))
    print(f"- **Adequately powered pairs at W = 5 s:** "
          + (", ".join(f"{short(r['a'])}->{short(r['b'])} ({fmt_mdrr(r['mdrr5'])})" for r in sig_res if r["cls5"] == "adequate") or "none"))

    # Direct Monte Carlo cross-check of Rao-Blackwellized MDRR formula on highest-opportunity pair
    top_p = max(sig_res, key=lambda r: r["vt_s4"])
    if math.isfinite(top_p["mdrr2"]) and top_p["p0_2"] > 0:
        rng_mc = np.random.default_rng([SEED, 999])
        p0 = top_p["p0_2"]
        p1 = min(1.0, top_p["mdrr2"] * p0)
        q = (p1 - p0) / (1.0 - p0)
        idx_draw = rng_mc.integers(0, N_BG, size=10000)
        bg_draw = top_p["y_bg2"][idx_draw]
        planted = rng_mc.binomial(top_p["vt_s4"] - bg_draw, q)
        mc_pow = float(np.mean((bg_draw + planted) >= top_p["kcrit2"]))
        assert abs(mc_pow - TARGET_POWER) <= 0.03, f"MC power check failed: {mc_pow:.4f}"
        print(
            f"\nDirect Monte Carlo cross-check of Rao-Blackwellized MDRR on "
            f"{short(top_p['a'])} -> {short(top_p['b'])} (W=2 s, MDRR={top_p['mdrr2']:.3f}x, 10,000 draws): "
            f"simulated power = {mc_pow:.3f} (target {TARGET_POWER:.2f}; OK)."
        )

    return {
        "pair_results": pair_results,
        "sig_res": sig_res,
        "n_adequate_2s": cls2_cnt["adequate"],
        "n_moderate_2s": cls2_cnt["moderate"],
        "n_underpowered_2s": cls2_cnt["underpowered"],
        "n_adequate_5s": cls5_cnt["adequate"],
        "n_moderate_5s": cls5_cnt["moderate"],
        "n_underpowered_5s": cls5_cnt["underpowered"],
        "med_top_sess": med_top_sess,
        "med_top_day": med_top_day,
    }


# ======================================================================
# Independent Plain-Loop Verification (zero pandas)
# ======================================================================


def independent_plain_loop_verification(folder: Path, part_a: dict, part_b: dict) -> None:
    """Independently recount Part A clip totals & f0_ok counts and Part B's entire
    val+test attrition funnel + W=2s observed hits using raw csv.DictReader and plain loops."""
    print("\n# Independent Plain-Loop Verification (raw CSV, zero pandas)\n")
    test_total = 0
    test_by_type: dict[str, int] = defaultdict(int)
    test_f0_false = 0
    vt_by_session: dict[str, list[dict]] = defaultdict(list)

    with open(folder / "labels.csv", "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            sp = row["split"]
            lab = row["label_name"]
            if sp == "test":
                test_total += 1
                test_by_type[lab] += 1
                if row["f0_ok"].strip().lower() == "false":
                    test_f0_false += 1
            if sp in ("validation", "test"):
                vt_by_session[row["name"]].append(
                    {
                        "index": int(row["index"]),
                        "label": lab,
                        "onset": float(row["onset"]),
                        "offset": float(row["offset"]),
                        "R": float(row["recording_duration"]),
                    }
                )

    # Check Part A counts
    tdf = part_a["test_df"]
    assert test_total == len(tdf), f"Part A total mismatch: {test_total} vs {len(tdf)}"
    assert test_f0_false == int((~tdf["f0_ok"]).sum()), "Part A f0_ok=False mismatch"
    for tname in ALL_TYPES:
        got = int((tdf["label_name"] == tname).sum())
        assert test_by_type[tname] == got, f"Part A type {tname} mismatch: {test_by_type[tname]} vs {got}"

    # Check Part B funnel & W=2s observed counts for ALL 44 pairs on validation+test
    sess_clean: list[dict] = []
    for sname in sorted(vt_by_session):
        items = sorted(vt_by_session[sname], key=lambda x: (x["onset"], x["offset"], x["index"]))
        n = len(items)
        r_dur = max(items[0]["R"], max(x["offset"] for x in items))
        multi = len({x["label"] for x in items}) >= 2
        ov_flag = [False] * n
        for i in range(n):
            for j in range(i + 1, n):
                if items[j]["onset"] >= items[i]["offset"]:
                    break
                if items[i]["label"] != items[j]["label"]:
                    ov = min(items[i]["offset"], items[j]["offset"]) - items[j]["onset"]
                    sh = min(items[i]["offset"] - items[i]["onset"], items[j]["offset"] - items[j]["onset"])
                    if sh > 0 and ov >= OVERLAP_FRAC * sh:
                        ov_flag[i] = True
                        ov_flag[j] = True
        cue_flag = [False] * n
        if multi:
            prev_on = -1e18
            for i in range(n):
                if ov_flag[i]:
                    continue
                if items[i]["onset"] - prev_on >= DEAD_TIME_S - 1e-12:
                    cue_flag[i] = True
                    prev_on = items[i]["onset"]
        sess_clean.append({"R": r_dur, "multi": multi, "items": items, "ov": ov_flag, "cue": cue_flag})

    def match_lab(lab: str, target: str) -> bool:
        return lab.startswith("SW_") if target == "SW_ANY" else lab == target

    checked_cells = 0
    for r in part_b["pair_results"]:
        a, b = r["a"], r["b"]
        s0 = s1 = s2 = s3 = s4 = obs2 = 0
        for sc in sess_clean:
            items, ov, cue, r_dur = sc["items"], sc["ov"], sc["cue"], sc["R"]
            b_clean_onsets = [items[i]["onset"] for i in range(len(items)) if (not ov[i]) and match_lab(items[i]["label"], b)]
            a_in_s = [i for i in range(len(items)) if match_lab(items[i]["label"], a)]
            s0 += len(a_in_s)
            if not sc["multi"]:
                continue
            s1 += len(a_in_s)
            s2 += sum(1 for i in a_in_s if not ov[i])
            c3_idx = [i for i in a_in_s if cue[i]]
            s3 += len(c3_idx)
            if c3_idx and b_clean_onsets:
                s4 += len(c3_idx)
                for i in c3_idx:
                    lo = items[i]["onset"] + DEAD_TIME_S
                    hi = min(items[i]["offset"] + 2.0, r_dur)
                    if hi > lo and any(lo < ob <= hi for ob in b_clean_onsets):
                        obs2 += 1
        assert (s0, s1, s2, s3, s4, obs2) == (r["vt_s0"], r["vt_s1"], r["vt_s2"], r["vt_s3"], r["vt_s4"], r["obs2"]), (
            f"Plain-loop mismatch on {a}->{b}: {(s0, s1, s2, s3, s4, obs2)} vs "
            f"{(r['vt_s0'], r['vt_s1'], r['vt_s2'], r['vt_s3'], r['vt_s4'], r['obs2'])}"
        )
        checked_cells += 6

    print(
        f"- Part A plain-loop recount: {test_total} `test` clips, all 10 per-type counts, and {test_f0_false} `f0_ok=False` flags match exactly."
    )
    print(
        f"- Part B plain-loop recount: all {checked_cells} cells (44 pairs x 5 funnel steps + W=2s observed hits on `validation+test`) match exactly."
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path, help="OpenWhistle classification-unbalanced export folder")
    args = p.parse_args(argv)
    t0 = time.time()

    print("# H21 (`NEW-tracker-and-power-audit`): OpenWhistle Tracker & Reply Power Audit\n")
    for name, want in EXPECTED_SHA.items():
        got = sha256(args.folder / name)
        assert got == want, f"{name} sha256 {got} != expected {want}"
        print(f"- `{name}` SHA-256 `{got[:16]}...` verified.")
    print(f"- Master seed: `{SEED}`.\n")

    labels = pd.read_csv(args.folder / "labels.csv")
    f0 = pd.read_csv(args.folder / "f0.csv", dtype={"split": str})

    part_a = run_part_a(args.folder, labels, f0)
    part_b = run_part_b(labels)
    independent_plain_loop_verification(args.folder, part_a, part_b)

    # Pre-registered verdict logic
    cond_a1 = part_a["any_err_rate"] >= 0.10
    cond_a2 = part_a["f0_ok_sens"] < 0.50
    cond_b1 = part_b["n_adequate_2s"] < 21
    h1o_flipped = (part_a["h1o_raw"]["verdict"] == "refuted") and (part_a["h1o_desp"]["verdict"] == "supported")

    if h1o_flipped:
        verdict = "correction"
    elif cond_a1 and cond_a2 and cond_b1:
        verdict = "supported"
    elif (not cond_a1) and (not cond_b1):
        verdict = "failed"
    else:
        verdict = "inconclusive"

    print("\n# Pre-registered Verdict\n")
    print(f"- Condition A1 (`any_tracker_error` >= 10% on `test`): {100.0 * part_a['any_err_rate']:.1f}% -> {'PASS' if cond_a1 else 'FAIL'}")
    print(f"- Condition A2 (`f0_ok` sensitivity < 50% on `test`): {100.0 * part_a['f0_ok_sens']:.1f}% -> {'PASS' if cond_a2 else 'FAIL'}")
    print(f"- Condition B1 (adequately powered signature pairs at W=2s < 21/42): {part_b['n_adequate_2s']}/42 -> {'PASS' if cond_b1 else 'FAIL'}")
    print(f"- H1o despiking flip (refuted -> supported): {h1o_flipped}")
    print(f"plan verdict: {verdict}")
    print(f"runtime: {time.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
