"""H23 (T05 · Stage 1 HEAR): Curved bidirectional DP ridge integration & duration-fair wild tracing.

Plan: experiments/h23-curved-dp-contour-tracing-plan.md
Track: theories/current/wild-transfer.md

Compares T4 (15 s rolling temporal median + 33-bin freq whitening + 3-frame click median +
15-frame 40 ms bidirectional curved dynamic-programming center-minus-flank ridge map +
duration-fair multi-ridge linking + H19 fragment stitching + frozen H12 LR(C=10.0) gate
at p_th=0.50) against T3_straight (exact H22 straight 13-frame 9-slope ridge + p_th=0.72),
T2 (H19), T1_fixed (H18), B0 (energy baseline), and T4 ablations (T4_nogate, T4_notemp,
T4_nostitch).

All parameters were fixed strictly on OpenWhistle (S01) train/validation before inspecting
S01 test or any DCLDE 2011 (S02) audio or annotations.

Usage:
    python3 -I experiments/h23_curved_dp_contour_tracing.py \\
        "$D/S01/classification-unbalanced" "$D/S01/detection" "$D/S02"
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import ndimage
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def _load_sibling(name: str):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load sibling module {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


dclde_ann = _load_sibling("dclde_ann")
h12 = _load_sibling("h12_wild_transfer")
h19 = _load_sibling("h19_adaptive_contour_tracing")

# Frozen T4 parameters (calibrated strictly on S01 train/validation)
T4_FLANK_OFFSETS = (-4, -3, 3, 4)
T4_CLIP_LO_DB = -10.0
T4_CLIP_HI_DB = 25.0
T4_DP_STEPS = 7  # 2*7 + 1 = 15 frames = 40.0 ms (~3.8 independent STFT windows)
T4_DP_MAX_JUMP = 3  # +-3 bins/frame = +-105 kHz/s
T4_DP_JUMP_PEN = 0.6  # dB/bin smoothness penalty
T4_SIGMA_SMOOTH = 187
T4_SIGMA_FLOOR = 0.5
T4_Z_SEED = 4.2
T4_Z_CONT = 3.0
T4_MEAN_Z_MIN = 3.6
T4_PATH_SCORE_TH = 6.0
T4_REF_DUR_S = 0.050  # duration-fair reference = exact MIN_DUR_S
T4_H12_P_TH = 0.50
T4_GATE_DILATE_S = 0.10
T4_GATE_MIN_OVERLAP = 0.30

# Exact H22 T3_straight comparator parameters (for direct head-to-head comparison)
T3_SLOPES = (-3.0, -2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0, 3.0)
T3_WIN_L = 13
T3_Z_SEED = 5.5
T3_Z_CONT = 3.8
T3_MEAN_Z_MIN = 4.8
T3_PATH_SCORE_TH = 14.5
T3_BLOCK_REF_S = 0.024
T3_H12_P_TH = 0.72

# Pre-registered verdict thresholds (from experiments/h23-curved-dp-contour-tracing-plan.md)
SUP_REC_MIN = 0.40
SUP_GAIN_OVER_T2_MIN = 0.25
SUP_PREC_HARM_MIN = 0.65
SUP_PREC_RAW_MIN = 0.55
SUP_MED_HZ_MAX = 150.0
SUP_FA_MIN_MAX = 3.0
SUP_LOFO_REC_MIN = 0.35

REF_REC_MAX = 0.25
REF_MED_HZ_MIN = 250.0
REF_PREC_HARM_MAX = 0.40
REF_FA_MIN_MIN = 10.0


def fit_h12_gate(s01_det: Path, det_df: pd.DataFrame) -> Pipeline:
    """Fit exact H12 LR(C=10.0) tonal detector strictly on S01 detection train."""
    tr_df = det_df[det_df["split"] == "train"].sort_values("index").reset_index(drop=True)
    n_win = h19.TARGET_SR // 2
    feats = []
    for frel in tr_df["file"]:
        y, _sr, _dur = h19.load_resampled(s01_det / frel)
        if len(y) < n_win:
            y = np.pad(y, (0, n_win - len(y)))
        else:
            y = y[:n_win]
        feats.append(h12.extract_window_features(y)[0])
    X_tr = np.asarray(feats, dtype=np.float64)
    y_tr = tr_df["binary_label"].to_numpy(dtype=np.int64)
    clf = Pipeline(
        [
            ("sc", StandardScaler()),
            ("lr", LogisticRegression(C=10.0, max_iter=1000, random_state=20261222)),
        ]
    )
    clf.fit(X_tr, y_tr)
    return clf


def compute_h12_probs(y: np.ndarray, clf: Pipeline) -> tuple[list[int], np.ndarray]:
    """Compute H12 probabilities once per audio stream (0.5 s windows, 0.25 s hop)."""
    n_win = h19.TARGET_SR // 2
    hop = h19.TARGET_SR // 4
    n = len(y)
    if n < n_win:
        yp = np.pad(y, (0, n_win - n))
        pr = float(clf.predict_proba(h12.extract_window_features(yp)[0][None, :])[0, 1])
        return [0], np.array([pr], dtype=np.float64)
    starts = list(range(0, n - n_win + 1, hop))
    feats = [h12.extract_window_features(y[s : s + n_win])[0] for s in starts]
    probs = clf.predict_proba(np.asarray(feats, dtype=np.float64))[:, 1]
    return starts, probs


def mask_from_h12_probs(
    starts: list[int],
    probs: np.ndarray,
    n_samples: int,
    t_frames: np.ndarray,
    p_th: float,
    dilate_s: float = T4_GATE_DILATE_S,
) -> tuple[np.ndarray, float]:
    n_win = h19.TARGET_SR // 2
    if n_samples < n_win:
        mask = np.full(len(t_frames), float(probs[0]) >= p_th, dtype=bool)
        return mask, float(mask.mean()) if len(mask) else 0.0
    mask = np.zeros(len(t_frames), dtype=bool)
    for s, pr in zip(starts, probs):
        if pr >= p_th:
            t0 = s / float(h19.TARGET_SR) - dilate_s
            t1 = (s + n_win) / float(h19.TARGET_SR) + dilate_s
            mask |= (t_frames >= t0) & (t_frames <= t1)
    return mask, float(mask.mean()) if len(mask) else 0.0


def _standardize_mad(mat: np.ndarray) -> np.ndarray:
    n_t = mat.shape[1]
    frame_med = np.median(mat, axis=0, keepdims=True)
    mad = np.median(np.abs(mat - frame_med), axis=0) * 1.4826
    if n_t >= 25:
        sigma = ndimage.median_filter(mad, size=min(T4_SIGMA_SMOOTH, n_t | 1), mode="reflect")
    else:
        sigma = np.full(n_t, float(np.median(mad)), dtype=np.float32)
    sigma = np.maximum(sigma, T4_SIGMA_FLOOR).astype(np.float32)
    return ((mat - frame_med) / sigma[None, :]).astype(np.float32)


def curved_dp_ridge_map(s: np.ndarray) -> np.ndarray:
    """Bidirectional 7-step (15-frame = 40.0 ms) curved DP center-minus-flank ridge map -> z_dp."""
    n_f, n_t = s.shape
    if n_t < 2 * T4_DP_STEPS + 1 or n_f < 12:
        return np.zeros_like(s, dtype=np.float32)

    s_clip = np.clip(s.astype(np.float32), T4_CLIP_LO_DB, T4_CLIP_HI_DB)
    pad_f = max(abs(o) for o in T4_FLANK_OFFSETS)
    sp = np.pad(s_clip, ((pad_f, pad_f), (0, 0)), mode="reflect")
    flank_stack = np.stack([sp[pad_f + o : pad_f + o + n_f, :] for o in T4_FLANK_OFFSETS], axis=0)
    flank_bg = np.median(flank_stack, axis=0)
    e = (s_clip - flank_bg).astype(np.float32)

    shifts = list(range(-T4_DP_MAX_JUMP, T4_DP_MAX_JUMP + 1))
    penalties = [np.float32(T4_DP_JUMP_PEN * abs(d)) for d in shifts]

    def run_dp(arr: np.ndarray) -> np.ndarray:
        cur = arr.copy()
        nf, nt = arr.shape
        for _step in range(T4_DP_STEPS):
            prev = np.empty_like(cur)
            prev[:, 0] = cur[:, 0]
            prev[:, 1:] = cur[:, :-1]
            prev_p = np.pad(prev, ((T4_DP_MAX_JUMP, T4_DP_MAX_JUMP), (0, 0)), mode="edge")
            best = np.full((nf, nt), -1e9, dtype=np.float32)
            for d, pen in zip(shifts, penalties):
                r0 = T4_DP_MAX_JUMP + d
                cand = prev_p[r0 : r0 + nf, :] - pen
                np.maximum(best, cand, out=best)
            cur = arr + best
        return cur

    fwd = run_dp(e)
    bwd = run_dp(e[:, ::-1])[:, ::-1]
    dp_mean = (fwd + bwd - e) / np.float32(2 * T4_DP_STEPS + 1)
    return _standardize_mad(dp_mean)


def straight_ridge_map_t3(s: np.ndarray) -> np.ndarray:
    """Exact H22 straight 13-frame 9-slope center-minus-flank ridge map -> z_2d."""
    n_f, n_t = s.shape
    half = T3_WIN_L // 2
    if n_t < T3_WIN_L or n_f < 12:
        return np.zeros_like(s, dtype=np.float32)

    s_clip = np.clip(s.astype(np.float32), T4_CLIP_LO_DB, T4_CLIP_HI_DB)
    f_pad = int(np.ceil(max(abs(m) for m in T3_SLOPES) * half)) + max(abs(o) for o in T4_FLANK_OFFSETS) + 2
    sp = np.pad(s_clip, ((f_pad, f_pad), (half, half)), mode="reflect")
    flank_stack = np.stack([sp[f_pad + o : f_pad + o + n_f, :] for o in T4_FLANK_OFFSETS], axis=0)
    flank_bg = np.median(flank_stack, axis=0)
    local_ridge = sp[f_pad : f_pad + n_f, :] - flank_bg
    lr_pad = np.pad(local_ridge, ((f_pad, f_pad), (0, 0)), mode="reflect")

    best_r = np.full((n_f, n_t), -1e9, dtype=np.float32)
    ks = range(-half, half + 1)
    inv_l = np.float32(1.0 / T3_WIN_L)
    for m in T3_SLOPES:
        acc = np.zeros((n_f, n_t), dtype=np.float32)
        for k in ks:
            t0 = half + k
            shift = m * k
            f_lo = int(np.floor(shift))
            frac = np.float32(shift - f_lo)
            r0 = f_pad + f_lo
            if frac == 0.0:
                acc += lr_pad[r0 : r0 + n_f, t0 : t0 + n_t]
            else:
                acc += (1.0 - frac) * lr_pad[r0 : r0 + n_f, t0 : t0 + n_t] + frac * lr_pad[
                    r0 + 1 : r0 + 1 + n_f, t0 : t0 + n_t
                ]
        acc *= inv_l
        np.maximum(best_r, acc, out=best_r)
    return _standardize_mad(best_r)


def trace_path_integrated(
    fb: np.ndarray,
    t: np.ndarray,
    z_map: np.ndarray,
    z_seed: float,
    z_cont: float,
    mean_z_min: float,
    path_score_th: float,
    ref_dur_s: float,
    stitch: bool = True,
    gate_mask: np.ndarray | None = None,
) -> list[h19.TracedContour]:
    """Multi-ridge hysteresis linking + path-integrated scoring + optional stitching & H12 gating."""
    n_f, n_t = z_map.shape
    if n_t == 0 or n_f < 3:
        return []
    df_bin = float(fb[1] - fb[0])

    active: list[dict] = []
    finished: list[dict] = []

    for j in range(n_t):
        col = z_map[:, j]
        is_pk = (col[1:-1] >= col[:-2]) & (col[1:-1] >= col[2:]) & (col[1:-1] >= z_cont)
        idxs = np.nonzero(is_pk)[0] + 1
        if len(idxs) > 0:
            order = np.argsort(-col[idxs], kind="mergesort")
            chosen: list[int] = []
            for idx in idxs[order]:
                if all(abs(int(idx) - c) >= h19.T2_MIN_SEP_BINS for c in chosen):
                    chosen.append(int(idx))
                    if len(chosen) >= h19.T2_K_MAX:
                        break
            peaks = []
            for idx in chosen:
                a, b, c = float(col[idx - 1]), float(col[idx]), float(col[idx + 1])
                denom = a - 2.0 * b + c
                delta = 0.5 * (a - c) / denom if abs(denom) > 1e-12 else 0.0
                delta = max(-0.5, min(0.5, delta))
                peaks.append((float(fb[idx]) + delta * df_bin, b))
        else:
            peaks = []

        used_p: set[int] = set()
        if active and peaks:
            pairs = []
            for ti, tr in enumerate(active):
                gap = j - tr["frames"][-1]
                if len(tr["freqs"]) >= 2:
                    dt_f = tr["frames"][-1] - tr["frames"][-2]
                    slope = (tr["freqs"][-1] - tr["freqs"][-2]) / max(dt_f, 1)
                    slope = max(-h19.T2_DF_MAX_HZ, min(h19.T2_DF_MAX_HZ, slope))
                else:
                    slope = 0.0
                pred = tr["freqs"][-1] + 0.5 * slope * gap
                max_df = h19.T2_DF_MAX_HZ * min(gap, 2)
                for pi, (pf, ps) in enumerate(peaks):
                    err = abs(pf - pred)
                    if err <= max_df and abs(pf - tr["freqs"][-1]) <= h19.T2_DF_MAX_HZ * gap:
                        pairs.append((err, ti, pi))
            pairs.sort(key=lambda x: (x[0], x[1], x[2]))
            used_t: set[int] = set()
            for _err, ti, pi in pairs:
                if ti in used_t or pi in used_p:
                    continue
                used_t.add(ti)
                used_p.add(pi)
                pf, ps = peaks[pi]
                active[ti]["frames"].append(j)
                active[ti]["freqs"].append(pf)
                active[ti]["scores"].append(ps)

        still_active = []
        for tr in active:
            if j - tr["frames"][-1] > h19.T2_MAX_GAP:
                finished.append(tr)
            else:
                still_active.append(tr)
        active = still_active

        for pi, (pf, ps) in enumerate(peaks):
            if pi not in used_p and ps >= z_seed:
                active.append({"frames": [j], "freqs": [pf], "scores": [ps]})

    finished.extend(active)

    out: list[h19.TracedContour] = []
    for tr in finished:
        frs = np.asarray(tr["frames"], dtype=np.int64)
        fs = np.asarray(tr["freqs"], dtype=np.float64)
        sc = np.asarray(tr["scores"], dtype=np.float64)
        if len(frs) < 2:
            continue
        dur = float(t[frs[-1]] - t[frs[0]])
        if dur < h19.MIN_DUR_S:
            continue
        span_frames = int(frs[-1] - frs[0] + 1)
        if len(frs) / float(span_frames) < h19.T2_MIN_DENSITY:
            continue
        if len(fs) >= 3:
            fs_sm = ndimage.median_filter(fs, size=3, mode="nearest")
            jitter = float(np.median(np.abs(np.diff(fs_sm))))
        else:
            fs_sm = fs
            jitter = 0.0
        if jitter > h19.T2_MAX_JITTER_HZ:
            continue
        mean_z = float(np.mean(sc))
        n_eff = max(dur / ref_dur_s, 1.0)
        path_score = mean_z * float(np.sqrt(n_eff))
        if mean_z < mean_z_min or path_score < path_score_th:
            continue
        out.append(h19.TracedContour(t[frs].astype(np.float64), fs_sm.astype(np.float64), float(np.median(sc))))

    if stitch and len(out) > 1:
        out = h19.stitch_contours(out)

    if gate_mask is not None and len(out) > 0:
        kept = []
        for c in out:
            idx = np.clip(np.searchsorted(t, c.times), 0, len(gate_mask) - 1)
            if float(np.mean(gate_mask[idx])) >= T4_GATE_MIN_OVERLAP:
                kept.append(c)
        out = kept

    out.sort(key=lambda c: (c.t0, c.t1, float(c.freqs[0])))
    return out


def main(argv: list[str] | None = None) -> int:
    t_start = time.monotonic()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("s01_cls", type=Path)
    p.add_argument("s01_det", type=Path)
    p.add_argument("s02", type=Path)
    a = p.parse_args(argv)

    h19.verify_digest(a.s01_cls / "labels.csv", h19.EXPECTED_SHA256["s01_cls_labels"], "s01_cls_labels")
    h19.verify_digest(a.s01_cls / "f0.csv", h19.EXPECTED_SHA256["s01_cls_f0"], "s01_cls_f0")
    h19.verify_digest(a.s01_det / "labels.csv", h19.EXPECTED_SHA256["s01_det_labels"], "s01_det_labels")
    h19.verify_digest(a.s02 / "manifest-2011.csv", h19.EXPECTED_SHA256["s02_manifest_2011"], "s02_manifest_2011")
    h19.verify_digest(a.s02 / "manifest-eval-wavs.csv", h19.EXPECTED_SHA256["s02_manifest_eval_wavs"], "s02_manifest_eval_wavs")
    h19.verify_digest(a.s02 / "manifest-empty-dev-wavs.csv", h19.EXPECTED_SHA256["s02_manifest_empty_dev"], "s02_manifest_empty_dev")

    ann_manifest = h19.read_manifest(a.s02 / "manifest-2011.csv")
    eval_wav_manifest = h19.read_manifest(a.s02 / "manifest-eval-wavs.csv")
    empty_wav_manifest = h19.read_manifest(a.s02 / "manifest-empty-dev-wavs.csv")

    print("# H23 (`T05` · Stage 1 HEAR): Curved Bidirectional DP Ridge Integration & Duration-Fair Wild Pitch-Contour Tracing")
    print("- All 6 input manifest/table SHA-256 checksums verified.")
    print(
        f"- Frozen T4 parameters (strictly S01 train/val): 15 s rolling temporal median, 33-bin freq median, "
        f"3-frame click median, clip [{T4_CLIP_LO_DB:.0f}, {T4_CLIP_HI_DB:.0f}] dB, 15-frame (40.0 ms) bidirectional "
        f"curved DP (+-{T4_DP_MAX_JUMP} bins/frame, pen={T4_DP_JUMP_PEN} dB/bin), z_seed={T4_Z_SEED}, z_cont={T4_Z_CONT}, "
        f"mean_z>={T4_MEAN_Z_MIN}, duration-fair path_score(ref={T4_REF_DUR_S:.3f}s)>={T4_PATH_SCORE_TH}, H19 stitch, "
        f"H12 LR(C=10.0) gate p_th={T4_H12_P_TH}.\n"
    )

    det_df = pd.read_csv(a.s01_det / "labels.csv")
    clf_h12 = fit_h12_gate(a.s01_det, det_df)

    # 1. In-domain held-out sanity check (S01 test)
    cls_df = pd.read_csv(a.s01_cls / "labels.csv")
    cls_test = cls_df[cls_df["split"] == "test"].sort_values("index").reset_index(drop=True)
    f0_df = pd.read_csv(a.s01_cls / "f0.csv")
    f0_test = f0_df[f0_df["split"] == "test"]
    f0_by_idx: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    for idx_val, g in f0_test.groupby("index", sort=False):
        keep = (g["f0_conf"] >= 0.30) & (g["f0_hz"] > 0)
        if keep.sum() >= 2:
            f0_by_idx[int(idx_val)] = (g.loc[keep, "f0_time"].to_numpy(float), g.loc[keep, "f0_hz"].to_numpy(float))

    s01_tracers = ("T4", "T3_straight", "T2", "T1_fixed", "B0")
    s01_cls_res = {k: [] for k in s01_tracers}
    n_qual_cls = 0
    n_abs_cls = 0
    for _, row in cls_test.iterrows():
        idx = int(row["index"])
        pair = f0_by_idx.get(idx)
        if pair is None:
            n_abs_cls += 1
            continue
        gts = h19.segment_s01_f0(pair[0], pair[1])
        if not gts:
            n_abs_cls += 1
            continue
        n_qual_cls += 1
        y, _sr, _dur = h19.load_resampled(a.s01_cls / row["file"])
        fb, t, p_stft = h19.compute_stft(y)
        s2, z2 = h19.preprocess_t2(p_stft, t, use_temp_detrend=True)
        z_dp = curved_dp_ridge_map(s2)
        z_t3 = straight_ridge_map_t3(s2)
        s1 = h19.whiten_t1(p_stft)
        s01_cls_res["T4"].append(
            h19.evaluate_contours(
                gts,
                trace_path_integrated(fb, t, z_dp, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, None),
            )
        )
        s01_cls_res["T3_straight"].append(
            h19.evaluate_contours(
                gts,
                trace_path_integrated(fb, t, z_t3, T3_Z_SEED, T3_Z_CONT, T3_MEAN_Z_MIN, T3_PATH_SCORE_TH, T3_BLOCK_REF_S, True, None),
            )
        )
        s01_cls_res["T2"].append(h19.evaluate_contours(gts, h19.trace_multiridge(fb, t, z2, h19.T2_Z_TH, h19.T2_Z_HYST, stitch=True)))
        s01_cls_res["T1_fixed"].append(h19.evaluate_contours(gts, h19.trace_multiridge(fb, t, s1, h19.T1_TH_DB, h19.T1_HYST_DB, stitch=False)))
        s01_cls_res["B0"].append(h19.evaluate_contours(gts, h19.trace_b0(fb, t, p_stft)))

    det_test = det_df[det_df["split"] == "test"].sort_values("index").reset_index(drop=True)
    det_pos = int((det_test["binary_label"] == 1).sum())
    det_neg = int((det_test["binary_label"] == 0).sum())
    det_hits = {k: 0 for k in s01_tracers}
    det_fps = {k: 0 for k in s01_tracers}
    det_fa_cnt = {k: 0 for k in s01_tracers}
    neg_dur_s = 0.0
    for _, row in det_test.iterrows():
        y, _sr, dur_s = h19.load_resampled(a.s01_det / row["file"])
        fb, t, p_stft = h19.compute_stft(y)
        s2, z2 = h19.preprocess_t2(p_stft, t, use_temp_detrend=True)
        z_dp = curved_dp_ridge_map(s2)
        z_t3 = straight_ridge_map_t3(s2)
        starts, probs = compute_h12_probs(y, clf_h12)
        gate_t4, _ = mask_from_h12_probs(starts, probs, len(y), t, T4_H12_P_TH)
        gate_t3, _ = mask_from_h12_probs(starts, probs, len(y), t, T3_H12_P_TH)
        s1 = h19.whiten_t1(p_stft)
        trs_map = {
            "T4": trace_path_integrated(fb, t, z_dp, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, gate_t4),
            "T3_straight": trace_path_integrated(fb, t, z_t3, T3_Z_SEED, T3_Z_CONT, T3_MEAN_Z_MIN, T3_PATH_SCORE_TH, T3_BLOCK_REF_S, True, gate_t3),
            "T2": h19.trace_multiridge(fb, t, z2, h19.T2_Z_TH, h19.T2_Z_HYST, stitch=True),
            "T1_fixed": h19.trace_multiridge(fb, t, s1, h19.T1_TH_DB, h19.T1_HYST_DB, stitch=False),
            "B0": h19.trace_b0(fb, t, p_stft),
        }
        is_pos = int(row["binary_label"]) == 1
        if not is_pos:
            neg_dur_s += dur_s
        for name, trs in trs_map.items():
            if is_pos:
                det_hits[name] += int(len(trs) > 0)
            else:
                det_fps[name] += int(len(trs) > 0)
                det_fa_cnt[name] += len(trs)

    print("## 1. In-Domain Held-Out Check (`S01` OpenWhistle `test`)")
    print(f"Classification test clips: {n_qual_cls} qualifying ({n_abs_cls} abstained); Detection test clips: {det_pos} pos / {det_neg} neg.")
    print("| Tracer | DET TPR | DET FPR (FA/min) | CLS Recall <=500Hz (250/1000) | Raw / Harm-Aware Prec | Median Hz (IQR) | Cov (best/union) | Mean Frag |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in s01_tracers:
        sm = h19.summarize_eval(s01_cls_res[name])
        tpr = det_hits[name] / det_pos
        fpr = det_fps[name] / det_neg
        famin = det_fa_cnt[name] / (neg_dur_s / 60.0)
        print(
            f"| {name} | {tpr:.3f} | {fpr:.4f} ({famin:.2f}) | "
            f"{sm['rec_500']:.3f} ({sm['rec_250']:.3f}/{sm['rec_1000']:.3f}) | "
            f"{sm['prec_raw']:.3f} / {sm['prec_harm_sc']:.3f} | "
            f"{sm['med_hz']:.1f} ({sm['iqr_hz']:.1f}) | {sm['med_bcov']:.2f} / {sm['med_ucov']:.2f} | {sm['mean_frag']:.2f} |"
        )
    print()

    # 2. Wild transfer evaluation (S02 DCLDE 2011, 6 bottlenose files)
    tracers = ("T4", "T4_nogate", "T4_notemp", "T4_nostitch", "T3_straight", "T2", "T1_fixed", "B0")
    gt_per_file: list[list[h19.GTContour]] = []
    eval_meta: list[tuple[str, str, float, int, int, int, float]] = []
    tr_per_file: dict[str, list[list[h19.TracedContour]]] = {k: [] for k in tracers}
    res_per_file: dict[str, list[dict]] = {k: [] for k in tracers}

    for site, rel_stem in h19.EVAL_FILES:
        ann_rel = f"{rel_stem}.ann"
        wav_rel = f"{rel_stem}.wav"
        h19.verify_digest(a.s02 / ann_rel, ann_manifest[ann_rel], ann_rel)
        h19.verify_digest(a.s02 / wav_rel, eval_wav_manifest[wav_rel], wav_rel)

        _hdr, raw_contours = dclde_ann.read_ann(a.s02 / ann_rel)
        gts, abst = h19.qualify_dclde_contours(raw_contours)
        y, _sr, dur_s = h19.load_resampled(a.s02 / wav_rel)
        fb, t, p_stft = h19.compute_stft(y)

        s2, z2 = h19.preprocess_t2(p_stft, t, use_temp_detrend=True)
        s2_nt, _ = h19.preprocess_t2(p_stft, t, use_temp_detrend=False)
        z_dp = curved_dp_ridge_map(s2)
        z_dp_nt = curved_dp_ridge_map(s2_nt)
        z_t3 = straight_ridge_map_t3(s2)
        starts, probs = compute_h12_probs(y, clf_h12)
        gate_t4, gate_frac = mask_from_h12_probs(starts, probs, len(y), t, T4_H12_P_TH)
        gate_t3, _ = mask_from_h12_probs(starts, probs, len(y), t, T3_H12_P_TH)
        s1 = h19.whiten_t1(p_stft)

        trs_map = {
            "T4": trace_path_integrated(fb, t, z_dp, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, gate_t4),
            "T4_nogate": trace_path_integrated(fb, t, z_dp, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, None),
            "T4_notemp": trace_path_integrated(fb, t, z_dp_nt, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, gate_t4),
            "T4_nostitch": trace_path_integrated(fb, t, z_dp, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, False, gate_t4),
            "T3_straight": trace_path_integrated(fb, t, z_t3, T3_Z_SEED, T3_Z_CONT, T3_MEAN_Z_MIN, T3_PATH_SCORE_TH, T3_BLOCK_REF_S, True, gate_t3),
            "T2": h19.trace_multiridge(fb, t, z2, h19.T2_Z_TH, h19.T2_Z_HYST, stitch=True),
            "T1_fixed": h19.trace_multiridge(fb, t, s1, h19.T1_TH_DB, h19.T1_HYST_DB, stitch=False),
            "B0": h19.trace_b0(fb, t, p_stft),
        }

        gt_per_file.append(gts)
        eval_meta.append((site, Path(rel_stem).name, dur_s, len(raw_contours), abst, len(gts), gate_frac))
        for name, trs in trs_map.items():
            tr_per_file[name].append(trs)
            res_per_file[name].append(h19.evaluate_contours(gts, trs))

    print("## 2. Wild Transfer Evaluation (`S02` DCLDE 2011, 6 Bottlenose Files)")
    tot_dur = sum(m[2] for m in eval_meta)
    tot_raw = sum(m[3] for m in eval_meta)
    tot_abs = sum(m[4] for m in eval_meta)
    tot_gt = sum(m[5] for m in eval_meta)
    print(f"Total audio: {tot_dur:.2f} s ({tot_dur/60:.2f} min); raw .ann contours: {tot_raw}, abstained: {tot_abs}, qualifying GT: {tot_gt}.\n")

    print("### Overall & By Site (`T4` vs `T3_straight` vs `T2` vs `T1_fixed` vs `B0`; plus `T4` ablations)")
    print("| Scope / Tracer | N_GT | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec (2x/3x) | Median Hz (IQR) | Median st (IQR) | Cov (best/union) | Mean Frag |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    pal_idxs = [i for i, m in enumerate(eval_meta) if m[0] == "palmyra"]
    soc_idxs = [i for i, m in enumerate(eval_meta) if m[0] == "socal"]

    summaries = {}
    for scope_name, idxs in (("Overall", list(range(len(eval_meta)))), ("Palmyra", pal_idxs), ("SoCal", soc_idxs)):
        names = ("T4", "T3_straight", "T2", "T1_fixed", "B0") + (("T4_nogate", "T4_notemp", "T4_nostitch") if scope_name == "Overall" else ())
        for name in names:
            sm = h19.summarize_eval([res_per_file[name][i] for i in idxs])
            summaries[(scope_name, name)] = sm
            print(
                f"| {scope_name} `{name}` | {sm['n_gt']} | {sm['n_tr']} | "
                f"{sm['rec_500']:.3f} ({sm['rec_250']:.3f}/{sm['rec_1000']:.3f}) | "
                f"{sm['prec_raw']:.3f} / {sm['prec_1to1']:.3f} / {sm['prec_harm_sc']:.3f} ({sm['harm_2x']}/{sm['harm_3x']}) | "
                f"{sm['med_hz']:.1f} ({sm['iqr_hz']:.1f}) | {sm['med_st']:.2f} ({sm['iqr_st']:.2f}) | "
                f"{sm['med_bcov']:.2f} / {sm['med_ucov']:.2f} | {sm['mean_frag']:.2f} |"
            )

    print("\n### Per-File Breakdown (`S02` Evaluation)")
    print("| File | Site | Dur (s) | Gate% | GT | T4 Tr | T4 Rec | T4 P_raw | T4 P_harm | T4 Hz | T4 Frg | T3 Rec | T2 Rec | T1 Rec | B0 Rec | T4-T3 | T4-T2 |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    t4_beats_all_files = 0
    for i, (site, fname, dur_s, _nraw, _nabs, ngt, gfrac) in enumerate(eval_meta):
        s4 = h19.summarize_eval([res_per_file["T4"][i]])
        s3 = h19.summarize_eval([res_per_file["T3_straight"][i]])
        s2 = h19.summarize_eval([res_per_file["T2"][i]])
        s1 = h19.summarize_eval([res_per_file["T1_fixed"][i]])
        s0 = h19.summarize_eval([res_per_file["B0"][i]])
        if s4["rec_500"] > max(s3["rec_500"], s2["rec_500"], s1["rec_500"], s0["rec_500"]):
            t4_beats_all_files += 1
        print(
            f"| {fname} | {site} | {dur_s:.1f} | {100*gfrac:.1f}% | {ngt} | {s4['n_tr']} | "
            f"{s4['rec_500']:.3f} | {s4['prec_raw']:.3f} | {s4['prec_harm_sc']:.3f} | "
            f"{s4['med_hz']:.1f} | {s4['mean_frag']:.2f} | {s3['rec_500']:.3f} | {s2['rec_500']:.3f} | "
            f"{s1['rec_500']:.3f} | {s0['rec_500']:.3f} | {s4['rec_500'] - s3['rec_500']:+.3f} | {s4['rec_500'] - s2['rec_500']:+.3f} |"
        )

    # Leave-one-file-out
    lofo_rec, lofo_pr, lofo_ph, lofo_hz = [], [], [], []
    lofo_ok = True
    for drop_i in range(len(eval_meta)):
        keep = [i for i in range(len(eval_meta)) if i != drop_i]
        s4 = h19.summarize_eval([res_per_file["T4"][i] for i in keep])
        s3 = h19.summarize_eval([res_per_file["T3_straight"][i] for i in keep])
        s2 = h19.summarize_eval([res_per_file["T2"][i] for i in keep])
        s1 = h19.summarize_eval([res_per_file["T1_fixed"][i] for i in keep])
        s0 = h19.summarize_eval([res_per_file["B0"][i] for i in keep])
        lofo_rec.append(s4["rec_500"])
        lofo_pr.append(s4["prec_raw"])
        lofo_ph.append(s4["prec_harm_sc"])
        lofo_hz.append(s4["med_hz"])
        if not (s4["rec_500"] >= SUP_LOFO_REC_MIN and s4["rec_500"] > s3["rec_500"] > s2["rec_500"] > s1["rec_500"] > s0["rec_500"]):
            lofo_ok = False
    print(
        f"\nLOFO (6 folds) T4: recall {min(lofo_rec):.3f}-{max(lofo_rec):.3f}, "
        f"raw prec {min(lofo_pr):.3f}-{max(lofo_pr):.3f}, "
        f"harm prec {min(lofo_ph):.3f}-{max(lofo_ph):.3f}, "
        f"med Hz {min(lofo_hz):.1f}-{max(lofo_hz):.1f}; all 6 LOFO >= {SUP_LOFO_REC_MIN} & T4>T3>T2>T1>B0: {lofo_ok}.\n"
    )

    # 3. Whistle-free wild ocean false-alarm audit
    print("## 3. Whistle-Free Wild Ocean False-Alarm Audit (`S02` Dev, 0 Annotated Whistles)")
    print("| File | Dur (s) | Ann | Gate% | T4 FA | T4 FA/min | T4 FA/hr | T4_nogate FA/min | T4_notemp FA/min | T3 FA/min | T2 FA/min | T1 FA/min | B0 FA/min |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    wf_dur = 0.0
    wf_fa = {k: 0 for k in ("T4", "T4_nogate", "T4_notemp", "T3_straight", "T2", "T1_fixed", "B0")}
    wf_details: list[tuple[str, h19.TracedContour]] = []
    for rel_stem in h19.EMPTY_DEV_FILES:
        ann_rel = f"{rel_stem}.ann"
        wav_rel = f"{rel_stem}.wav"
        h19.verify_digest(a.s02 / ann_rel, ann_manifest[ann_rel], ann_rel)
        h19.verify_digest(a.s02 / wav_rel, empty_wav_manifest[wav_rel], wav_rel)
        _hdr, empty_contours = dclde_ann.read_ann(a.s02 / ann_rel)
        n_ann = len(empty_contours)
        assert n_ann == 0, f"Expected 0 contours in {ann_rel}, got {n_ann}"
        y, _sr, dur_s = h19.load_resampled(a.s02 / wav_rel)
        fb, t, p_stft = h19.compute_stft(y)
        s2, z2 = h19.preprocess_t2(p_stft, t, use_temp_detrend=True)
        s2_nt, _ = h19.preprocess_t2(p_stft, t, use_temp_detrend=False)
        z_dp = curved_dp_ridge_map(s2)
        z_dp_nt = curved_dp_ridge_map(s2_nt)
        z_t3 = straight_ridge_map_t3(s2)
        starts, probs = compute_h12_probs(y, clf_h12)
        gate_t4, gfrac = mask_from_h12_probs(starts, probs, len(y), t, T4_H12_P_TH)
        gate_t3, _ = mask_from_h12_probs(starts, probs, len(y), t, T3_H12_P_TH)
        s1 = h19.whiten_t1(p_stft)

        trs = {
            "T4": trace_path_integrated(fb, t, z_dp, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, gate_t4),
            "T4_nogate": trace_path_integrated(fb, t, z_dp, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, None),
            "T4_notemp": trace_path_integrated(fb, t, z_dp_nt, T4_Z_SEED, T4_Z_CONT, T4_MEAN_Z_MIN, T4_PATH_SCORE_TH, T4_REF_DUR_S, True, gate_t4),
            "T3_straight": trace_path_integrated(fb, t, z_t3, T3_Z_SEED, T3_Z_CONT, T3_MEAN_Z_MIN, T3_PATH_SCORE_TH, T3_BLOCK_REF_S, True, gate_t3),
            "T2": h19.trace_multiridge(fb, t, z2, h19.T2_Z_TH, h19.T2_Z_HYST, stitch=True),
            "T1_fixed": h19.trace_multiridge(fb, t, s1, h19.T1_TH_DB, h19.T1_HYST_DB, stitch=False),
            "B0": h19.trace_b0(fb, t, p_stft),
        }
        wf_dur += dur_s
        for k, v in trs.items():
            wf_fa[k] += len(v)
        for c in trs["T4"]:
            wf_details.append((Path(rel_stem).name, c))
        dmin = dur_s / 60.0
        print(
            f"| {Path(rel_stem).name} | {dur_s:.2f} | {n_ann} | {100*gfrac:.1f}% | {len(trs['T4'])} | "
            f"{len(trs['T4'])/dmin:.2f} | {len(trs['T4'])/dmin*60:.1f} | "
            f"{len(trs['T4_nogate'])/dmin:.2f} | {len(trs['T4_notemp'])/dmin:.2f} | "
            f"{len(trs['T3_straight'])/dmin:.2f} | {len(trs['T2'])/dmin:.2f} | "
            f"{len(trs['T1_fixed'])/dmin:.2f} | {len(trs['B0'])/dmin:.2f} |"
        )
    wf_dmin = wf_dur / 60.0
    t4_fa_min = wf_fa["T4"] / wf_dmin
    print(
        f"| **Pooled (2 files)** | **{wf_dur:.2f}** | **0** | — | **{wf_fa['T4']}** | **{t4_fa_min:.2f}** | **{t4_fa_min*60:.1f}** | "
        f"**{wf_fa['T4_nogate']/wf_dmin:.2f}** | **{wf_fa['T4_notemp']/wf_dmin:.2f}** | "
        f"**{wf_fa['T3_straight']/wf_dmin:.2f}** | **{wf_fa['T2']/wf_dmin:.2f}** | "
        f"**{wf_fa['T1_fixed']/wf_dmin:.2f}** | **{wf_fa['B0']/wf_dmin:.2f}** |\n"
    )

    if wf_details:
        print("Whistle-free T4 false alarms (first 10):")
        for fname, c in wf_details[:10]:
            print(
                f"  - {fname}: t={c.t0:.3f}..{c.t1:.3f}s (dur={c.dur*1000:.0f}ms), "
                f"f={c.freqs.min():.0f}..{c.freqs.max():.0f} Hz (span={c.freqs.max()-c.freqs.min():.0f} Hz), med_z={c.med_score:.2f}"
            )
        print()

    # 4. Counterexamples (T4 on S02 evaluation)
    longest_miss = None
    most_frag = None
    for i, (_site, fname, *_rest) in enumerate(eval_meta):
        gts = gt_per_file[i]
        flags = res_per_file["T4"][i]["gt_matched_flags"]
        frags = res_per_file["T4"][i]["gt_frag_counts"]
        for gt, fl, fr in zip(gts, flags, frags):
            if not fl:
                if longest_miss is None or gt.dur > longest_miss[0]:
                    longest_miss = (gt.dur, fname, gt.t0, gt.t1, float(gt.freqs.min()), float(gt.freqs.max()))
            else:
                if most_frag is None or fr > most_frag[0]:
                    most_frag = (fr, fname, gt.t0, gt.t1, gt.dur)
    print("## 4. Counterexamples (T4 on `S02` Evaluation)")
    if longest_miss:
        print(
            f"- Longest missed GT contour: {longest_miss[1]} t={longest_miss[2]:.3f}..{longest_miss[3]:.3f}s "
            f"(dur={longest_miss[0]:.3f}s, {longest_miss[4]:.0f}..{longest_miss[5]:.0f} Hz)"
        )
    if most_frag:
        print(
            f"- Most fragmented matched GT contour: {most_frag[1]} t={most_frag[2]:.3f}..{most_frag[3]:.3f}s "
            f"(dur={most_frag[4]:.3f}s, {most_frag[0]} fragments)"
        )
    print()

    # 5. Independent plain-loop verification
    print("## 5. Independent Plain-Loop Verification")
    for name in ("T4", "T3_straight", "T2", "T1_fixed", "B0"):
        pl_rec, pl_prec, pl_hz = h19.plain_loop_verify(gt_per_file, tr_per_file[name])
        sm = summaries[("Overall", name)]
        assert abs(pl_rec - sm["rec_500"]) < 1e-12, f"Plain-loop recall mismatch for {name}"
        assert abs(pl_prec - sm["prec_raw"]) < 1e-12, f"Plain-loop prec mismatch for {name}"
        assert abs(pl_hz - sm["med_hz"]) < 1e-12, f"Plain-loop Hz mismatch for {name}"
        print(f"- {name}: PASS (rec={pl_rec:.6f}, prec_raw={pl_prec:.6f}, med_hz={pl_hz:.3f})")
    print()

    # 6. Pre-registered verdict
    ov_t4, ov_t3, ov_t2 = summaries[("Overall", "T4")], summaries[("Overall", "T3_straight")], summaries[("Overall", "T2")]
    pal_t4, pal_t3, pal_t2, pal_t1, pal_b0 = (summaries[("Palmyra", k)] for k in ("T4", "T3_straight", "T2", "T1_fixed", "B0"))
    soc_t4, soc_t3, soc_t2, soc_t1, soc_b0 = (summaries[("SoCal", k)] for k in ("T4", "T3_straight", "T2", "T1_fixed", "B0"))

    c1 = ov_t4["rec_500"] >= SUP_REC_MIN
    c2 = (
        pal_t4["rec_500"] > max(pal_t3["rec_500"], pal_t2["rec_500"], pal_t1["rec_500"], pal_b0["rec_500"])
        and soc_t4["rec_500"] > max(soc_t3["rec_500"], soc_t2["rec_500"], soc_t1["rec_500"], soc_b0["rec_500"])
        and t4_beats_all_files == len(eval_meta)
        and (ov_t4["rec_500"] - ov_t2["rec_500"]) >= SUP_GAIN_OVER_T2_MIN
        and ov_t4["rec_500"] > ov_t3["rec_500"]
    )
    c3 = ov_t4["prec_harm_sc"] >= SUP_PREC_HARM_MIN and ov_t4["prec_raw"] >= SUP_PREC_RAW_MIN
    c4 = ov_t4["med_hz"] <= SUP_MED_HZ_MAX
    c5 = t4_fa_min <= SUP_FA_MIN_MAX
    c6 = lofo_ok

    refuted = (
        ov_t4["rec_500"] < REF_REC_MAX
        or ov_t4["med_hz"] > REF_MED_HZ_MIN
        or ov_t4["prec_harm_sc"] < REF_PREC_HARM_MAX
        or t4_fa_min > REF_FA_MIN_MIN
    )
    if c1 and c2 and c3 and c4 and c5 and c6:
        verdict = "supported"
    elif refuted:
        verdict = "refuted"
    else:
        verdict = "inconclusive"

    print("## 6. Pre-Registered Verdict")
    print(f"- C1 (overall recall >= {SUP_REC_MIN}): {ov_t4['rec_500']:.3f} -> {'PASS' if c1 else 'FAIL'}")
    print(
        f"- C2 (beats T3, T2, T1 & B0 at both sites, 6/6 files, gain over T2 >= +{SUP_GAIN_OVER_T2_MIN}): "
        f"files={t4_beats_all_files}/6, T4-T3={ov_t4['rec_500']-ov_t3['rec_500']:+.3f}, T4-T2={ov_t4['rec_500']-ov_t2['rec_500']:+.3f} -> {'PASS' if c2 else 'FAIL'}"
    )
    print(f"- C3 (harm prec >= {SUP_PREC_HARM_MIN}, raw >= {SUP_PREC_RAW_MIN}): {ov_t4['prec_harm_sc']:.3f} / {ov_t4['prec_raw']:.3f} -> {'PASS' if c3 else 'FAIL'}")
    print(f"- C4 (median Hz <= {SUP_MED_HZ_MAX}): {ov_t4['med_hz']:.1f} Hz -> {'PASS' if c4 else 'FAIL'}")
    print(f"- C5 (whistle-free FA/min <= {SUP_FA_MIN_MAX}): {t4_fa_min:.2f} FA/min -> {'PASS' if c5 else 'FAIL'}")
    print(f"- C6 (6/6 LOFO >= {SUP_LOFO_REC_MIN} & T4>T3>T2>T1>B0): {lofo_ok} -> {'PASS' if c6 else 'FAIL'}")
    print(f"plan verdict: {verdict}")
    print(f"runtime_s: {time.monotonic() - t_start:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
