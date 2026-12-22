# H19 plan (`T05` · Stage 1 HEAR): Adaptive scale-free lagoon-to-wild pitch-contour tracing

Written 2026-12-22 before running `T2` on `S01 test` or any `S02` DCLDE 2011 audio or annotations.

## Background and Motivation

In companion open PR #13 (`H18`), a multi-ridge tonal contour tracer (`T1_fixed`, `17.0 dB` raw whitened threshold calibrated on `S01` validation) achieved `92.4%` recall in-domain (`S01 test`, `40.4 Hz` median error) and `98.6%` precision / `52.3 Hz` error on wild `S02` DCLDE 2011 evaluation, beating the single-peak energy-gated baseline (`B0`) by `10×` on all 6 files—but was **refuted** on wild transfer because:

1. **16.5 dB lagoon-to-wild SNR domain shift:** close-range lagoon whistles in `S01` sit at `25.9 dB` median whitened SNR while wild open-ocean whistles in `S02` sit at `9.45 dB`, so a raw `17.0 dB` lagoon cutoff missed `88.4%` of wild contours (`11.6%` recall).
2. **Stationary narrowband recorder/ship lines:** pure per-frame frequency whitening left steady equipment/vessel lines intact, generating `21` false alarms in `135.95 s` (`9.27 FA/min`, `556.1 FA/hr`) on the whistle-free DCLDE development file `Qx-Tt-SC03-TAT03-060513-212000` (`20/21` on three stationary lines).
3. **Fragmentation across brief fades:** even strong wild contours split into fragments and missed single-contour `>= 50%` recall.

## Question

When calibrated **strictly on OpenWhistle (`S01`) synthetic continuous lagoon streams** (with zero tuning on `S02`), does an adaptive scale-free pitch-contour tracer (`T2`) combining **(a) rolling 15 s per-frequency temporal median subtraction**, **(b) local frequency whitening + 3-frame click suppression + robust MAD z-score CFAR**, and **(c) smooth fragment stitching across brief fades (`<= 60 ms`)**:

1. Recover at least **`40%` wild contour recall** on `S02` DCLDE 2011 evaluation (`>= 50%` time overlap and median `|f_traced - f_gt| <= 500 Hz`), beating both `B0` and `T1_fixed` at **both** Palmyra Atoll and Southern California and on all 6 files?
2. Maintain high contour accuracy (**harmonic-aware precision `>= 0.65`**, **median pitch error `<= 150 Hz`**)?
3. Suppress stationary narrowband lines to **`<= 3.0 FA/min`** (`<= 180 FA/hr`) on the two whistle-free wild DCLDE development recordings (`135.95 s`, `0` annotated whistles)?

**Competing explanation (rival):** Wild open-ocean whistles in `S02` overlap densely, fade across low-SNR stretches, and differ across Palmyra/SoCal hydrophones so strongly that no scale-free DSP tracer fixed strictly on captive lagoon audio can simultaneously clear `>= 40%` wild recall, `>= 65%` harmonic-aware precision, and `<= 3.0 FA/min` whistle-free false alarms.

## Data Already Inspected Before This Plan

- Published `H18` (open PR #13) summary metrics and root-cause diagnostics on `S01` and `S02`.
- `S01` OpenWhistle `Detection-Finetuning` (`validation` noise clips only, rev `c2e89807b5`) and `Classification-Finetuning` (`validation` clips + `f0.csv` only, rev `1026daf811`), stitched into synthetic 30 s continuous lagoon calibration streams (`120 s` noise/injected-lines + `40` embedded validation whistles at `0 dB`, `-12 dB`, `-16 dB`).
- **Zero `T2` runs on `S01 test` or any `S02` DCLDE file.**

## Frozen `T2` Pipeline (Fixed Strictly on `S01` Validation Synthetic Streams)

1. **Front-end (identical to H18):** Mono audio polyphase-resampled to `TARGET_SR = 96,000 Hz`, STFT with `NPERSEG = 1024` Hann (`10.67 ms`, `df = 93.75 Hz`), `HOP = 256` (`2.67 ms`), band `3,000–22,000 Hz`, `p = 10 * log10(|Z|^2 + 1e-18)`.
2. **Stage A — Long-window temporal stationary-line subtraction:** On continuous recordings (`dur >= 5.0 s` and `>= 200` frames), compute each frequency bin's temporal median over sliding `15.0 s` windows evaluated at `5.0 s` block centers, linearly interpolated along time, and subtract (`p_dt = p - bg_t`). On isolated clips (`< 5.0 s`, e.g., `S01` single-whistle clips), `p_dt = p` (so flat whistles filling a short clip are not cancelled).
3. **Stage B — Frequency whitening, click suppression & scale-free MAD-CFAR:**
   - Subtract 33-bin (`~3.1 kHz`) frequency-axis median (`w = p_dt - bg_f`).
   - Apply 3-frame (`8.0 ms`) temporal median filter for click suppression (`s`).
   - Per frame, compute `frame_med = median_f(s)` and robust noise scale `mad = 1.4826 * median_f(|s - frame_med|)`; smooth `mad` temporally with a `187`-frame (`~0.50 s`) median filter (`sigma = max(smooth_mad, 1.5 dB)`).
   - Scale-free CFAR score: `z(f, t) = (s(f, t) - frame_med(t)) / sigma(t)`.
4. **Stage C — Multi-ridge linking & fragment stitching:**
   - Same parabolic local-peak extraction (`K_MAX = 8`, `MIN_SEP_BINS = 4`) and slope-assisted greedy multi-ridge linking as `T1` (`DF_MAX_HZ = 350 Hz/frame`, `MAX_GAP = 4`, `MIN_DUR_S = 0.050 s`, `MIN_DENSITY = 0.70`, `MAX_JITTER_HZ = 150 Hz`, 3-point median smoothing), replacing raw dB thresholds with scale-free **`Z_TH = 4.5`**, **`Z_HYST = 1.0`** (`z_cont = 3.5`, `z_seed = z_track_med = 4.5`), chosen on `S01` validation synthetic streams as the lowest grid value in `{3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.2, 4.5, 5.0}` achieving `pure lagoon noise FA/min <= 1.0` (`0.0 FA/min`) AND `injected stationary-lines FA/min <= 2.5` (`2.0 FA/min`, down `82×` from `T1_fixed`'s `164.0 FA/min`), giving `0.890` recall at `0 dB`, `0.548` at `-12 dB`, and `0.384` at `-16 dB`. No pitch-span cutoff is imposed (`min_span_hz = 0`) so flat dolphin whistles (`SW_Neo`) are preserved.
   - **Fragment stitching:** Iteratively merge the lowest-cost pair of traced contours `(a, b)` with `0 < b.t0 - a.t1 <= 0.060 s` whenever forward/backward 4-point linear extrapolations agree within `<= 450 Hz` and raw endpoint jump `<= 675 Hz`.

## Comparators (Apples-to-Apples on Identical Evaluation Yardstick)

1. **`B0` (Single-Peak Energy-Gated Baseline Rival, `TH_B0 = 22.0 dB`):** Exact H18 baseline.
2. **`T1_fixed` (H18 Unadapted Lagoon-Threshold Multi-Ridge Tracer, `TH = 17.0 dB`):** Exact H18 tracer (no temporal detrending, raw lagoon dB threshold, no stitching), measuring the direct incremental gain of H19's fixes.

## Evaluation Rules & Units

- **Ground truth & matching (identical to H18):**
  - `S02` DCLDE 2011 evaluation: 6 bottlenose 192 kHz `.wav` + 2011 `.ann` files (`3` Palmyra Atoll, `3` Southern California); contours restricted to `3–22 kHz` with `>= 2` nodes and in-band duration `>= 50 ms` (`2,479` qualifying contours; `1,496` abstained).
  - Match criterion: `>= 50%` of GT contour duration overlapped AND median `|f_traced - f_gt| <= 500 Hz` on a `5 ms` grid (sensitivities reported at `250 Hz` and `1000 Hz`).
  - Precision: raw traced-segment precision (`>= 50%` of traced duration matching a GT contour within `500 Hz`) AND harmonic-aware precision (also crediting `2×`/`3×` harmonics of annotated whistles within `500*m Hz`), plus `1-to-1` ratio `hits_500 / n_tr`.
  - Accuracy & fragmentation: median & IQR frequency error (`Hz` and semitones), median best-match & union coverage, mean fragments per matched GT contour (`>= 15 ms` overlap within `500 Hz`).
  - Site & file uncertainty: overall pooled, Palmyra Atoll vs Southern California (with explicit DCLDE equipment caveat), all 6 files individually, and 6-fold leave-one-file-out (LOFO).
- **Whistle-free false-alarm audit:** 2 whistle-free DCLDE development `.wav` files (`Qx-Tt-SC03-TAT03-060513-212000.wav`, `104.18 s`; `Qx-Tt-SCI0608-Ziph-060819-072558.wav`, `31.76 s`; pooled `135.95 s`, `0` annotated contours) — report `FA`, `FA/min`, and `FA/hr`.
- **In-domain sanity check:** `S01 test` (`1,253` classification clips, `2,143` continuous `>= 50 ms` `f0` segments; `840` detection clips).

## Pre-Registered Verdict Rules

- **Supported** if ALL six conditions hold on `S02` DCLDE 2011:
  1. Overall `S02` evaluation contour recall (`<= 500 Hz`) `>= 0.40`;
  2. `T2` beats **both** `B0` and `T1_fixed` in recall at **both** sites (Palmyra and SoCal) AND on **6 of 6** individual files (`T2 - T1_fixed >= +0.15` overall);
  3. Overall `S02` evaluation harmonic-aware precision `>= 0.65` (and raw precision `>= 0.55`);
  4. Overall `S02` evaluation median frequency error `<= 150 Hz`;
  5. Pooled whistle-free false-alarm rate `<= 3.0 FA/min` (`<= 180 FA/hr`);
  6. Every one of the 6 LOFO folds maintains recall `>= 0.35` and `T2 > T1_fixed > B0`.
- **Refuted** if overall `S02` evaluation recall `< 0.25`, OR median frequency error `> 250 Hz`, OR harmonic-aware precision `< 0.40`, OR whistle-free false-alarm rate `> 10.0 FA/min`.
- **Inconclusive** otherwise.

## Integrity, Determinism & Verification

- Verify all 6 input SHA-256 digests (`s01_cls_labels`, `s01_cls_f0`, `s01_det_labels`, `s02_manifest_2011`, `s02_manifest_eval_wavs`, `s02_manifest_empty_dev`) plus every read `S02` `.wav` and `.ann` file.
- Include an independent plain-loop contour-matching verification check asserting exact agreement with the primary evaluator (`tol < 1e-12`).
- Two consecutive runs must produce bit-for-bit identical output (excluding runtime).
- Keep `assets/progress.json` unchanged conservatively in this PR, documenting which Stage 1 (`HEAR`) checks the combined H12 + H19 evidence supports for maintainer review.
