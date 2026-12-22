# H22 plan (`T05` · Stage 1 HEAR): Multi-frame coherent 2D ridge & detector-gated wild pitch-contour tracing

Written 2026-12-22 before running `T3` on `S01 test` or any `S02` DCLDE 2011 audio or annotations.

## Background and Motivation

Merged Stage 1 (`HEAR`) work on `T05` established three complementary facts:

1. **Whistle presence detection transfers cleanly (`H12`, PR `#5`):** A gain-, tilt-, and pitch-location-invariant tonal logistic-regression detector (`LR(C=10.0)`, threshold `0.7200`, fixed strictly on `S01` OpenWhistle `Detection-Finetuning` `train`/`validation`) achieved `0.844` F1, `0.982` PR-AUC, `0.995` precision, `0.008` FPR, and **`0.905` contour recall** (`2,244 / 2,479`) on wild `S02` DCLDE 2011 evaluation across both Palmyra Atoll and Southern California.
2. **Stationary narrowband ocean lines are solved (`H19`, PR `#16`):** Adding 15 s rolling per-frequency temporal median subtraction eliminated 100% of wild stationary-line false alarms (`0.00 FA/min`, down from `9.27 FA/min` in `H18`), while fragment stitching raised 1-to-1 contour ratio from `0.320` to `0.403` at `98.3%` wild precision and `53.7 Hz` pitch error.
3. **Single-frame thresholding hits an irreducible SNR wall (`H19`, PR `#16`):** In log-power (`dB`), Rayleigh background noise has an invariant scale (`~3.5–3.8 dB` after 3-frame median) in both lagoons and open oceans. Thus single-frame MAD-CFAR (`Z_TH = 4.5` ≈ `16–17 dB`) only recovered `13.7%` of wild `S02` contours because distant wild whistles sit at `5–15 dB` (`1.5–4 σ`), below any single-frame threshold that avoids false alarms on empty ocean stretches.

## Question

When calibrated **strictly on OpenWhistle (`S01`) `train`/`validation` audio** (with zero tuning on `S01 test` or any `S02` file), does a multi-frame coherent pitch-contour tracer (`T3`) combining:

1. **Stage A (Stationary-line subtraction):** H19's rolling 15 s per-frequency temporal median subtraction (5 s step, linearly interpolated on recordings `>= 5 s`) + 33-bin frequency whitening + 3-frame click suppression + clipping to `[-10, 25] dB`;
2. **Stage B (2D oriented center-minus-flank ridge matched filtering):** `L = 13`-frame (`34.7 ms`, `~3.3` independent STFT windows) coherent averaging along 9 linear slopes (`m ∈ {-3.0, -2.0, -1.0, -0.5, 0.0, +0.5, +1.0, +2.0, +3.0}` bins/frame, `0` to `±105 kHz/s`) of local ridge excess `s(f, t) - median{s(f-4), s(f-3), s(f+3), s(f+4)}`, taking the max over slopes and standardizing per frame by 187-frame smoothed MAD (`sigma_floor = 0.5 dB`) to form `z_2d(f, t)`;
3. **Stage C (Path-integrated multi-ridge linking + H19 stitching + H12 whistle-presence gating):** Linking local peaks of `z_2d` with hysteresis (`z_seed = 5.5`, `z_cont = 3.8`, `DF_MAX = 350 Hz/frame`, `MAX_GAP = 4`, `MIN_DUR = 50 ms`, `MIN_DENSITY = 0.70`, `MAX_JITTER = 150 Hz`), accepting tracks with `mean(z_2d) >= 4.8` AND path-integrated evidence `mean(z_2d) * sqrt(dur_s / 0.024) >= 14.5`, stitching fragments (`<= 60 ms`, `<= 450 Hz` extrapolated), and gating continuous recordings (`>= 5 s`) by the frozen `H12` `LR(C=10.0)` whistle-presence detector (`p_th = 0.72`, `0.5 s` windows, `0.25 s` hop, `±0.10 s` dilation; keeping contours with `>= 30%` frames inside active windows):

recover at least **`40%` wild contour recall** on `S02` DCLDE 2011 evaluation (`>= 50%` time overlap and median `|f_traced - f_gt| <= 500 Hz`), beating `T2`, `T1_fixed`, and `B0` at **both** sites and on **6 of 6** files, while maintaining **harmonic-aware precision `>= 0.65`** (raw `>= 0.55`), **median pitch error `<= 150 Hz`**, and **whistle-free false alarms `<= 3.0 FA/min`** (`<= 180 FA/hr`)?

**Competing explanation (rival):** Even with 35 ms 2D oriented ridge integration, path-integrated SNR, and H12 whistle-presence gating, dense overlapping wild whistles and rapid pitch bends in `S02` either break 13-frame linear ridge kernels (leaving recall `< 40%`) or generate too many noise/harmonic ridges inside H12-active windows (pushing raw precision `< 55%` or harmonic-aware precision `< 65%`).

## Data Already Inspected Before This Plan

- Published `H12` (PR `#5`), `H18` (PR `#13`), and `H19` (PR `#16`) summary metrics on `S01` and `S02`.
- `S01` OpenWhistle `Detection-Finetuning` (`train` to fit `H12` `LR(C=10.0)`; `validation` for synthetic 30 s continuous lagoon calibration streams + synthetic colored ocean noise with injected stationary lines) and `Classification-Finetuning` (`validation` clips + `f0.csv` only, embedded at `0`, `-12`, `-16`, and `-20 dB` attenuation).
- Grid selection strictly on `S01` validation streams (`p_th = 0.72` exact H12 validation threshold with `0.0000` validation FPR; `(z_seed=5.5, z_cont=3.8, mean_z_min=4.8, path_score_th=14.5)` giving `0.0 FA/min` on colored ocean noise and injected lines, `2.0 FA/min` on spliced `S01` val negative clips, `0.961` recall at `0 dB`, `0.737` at `-12 dB`, `0.618` at `-16 dB`, and `0.421` at `-20 dB` with `0.64` precision—more than `2×` H19 `T2`'s `0.289` at `-16 dB` and `0.211` at `-20 dB`).
- **Zero `T3` runs on `S01 test` or any `S02` DCLDE file.**

## Comparators & Component Ablations (Identical Evaluation Yardstick)

1. **Prior tracers:** `T2` (H19 adaptive MAD-CFAR), `T1_fixed` (H18 fixed `17.0 dB` lagoon threshold), and `B0` (H18 single-peak energy baseline, `22.0 dB`).
2. **Component ablations of `T3`:** `T3_nogate` (drop H12 detector gate), `T3_notemp` (drop 15 s rolling temporal median), and `T3_nostitch` (drop fragment stitching).

## Evaluation Rules & Units

Identical to H18 and H19:
- `S02` DCLDE 2011 evaluation: 6 bottlenose 192 kHz `.wav` + 2011 `.ann` files (`3` Palmyra Atoll, `3` Southern California; `2,479` qualifying `3–22 kHz`, `>= 2` nodes, `>= 50 ms` contours; `1,496` abstained). Report overall, by site (with DCLDE equipment caveat), all 6 files, and 6-fold leave-one-file-out (LOFO).
- Match criterion: `>= 50%` GT duration overlapped AND median `|f_traced - f_gt| <= 500 Hz` on a `5 ms` grid (sensitivities at `250 Hz` and `1000 Hz`). Report raw precision, 1-to-1 ratio, harmonic-aware precision (`2×`/`3×`), median & IQR error (`Hz` and semitones), best/union coverage, and mean fragments per matched GT contour.
- Whistle-free wild ocean audit: 2 whistle-free DCLDE development `.wav` files (`135.95 s`, `0` annotated whistles) — report `FA`, `FA/min`, and `FA/hr`.
- In-domain sanity check: `S01 test` (`1,253` classification clips, `840` detection clips; H12 gate runs per `0.5 s` clip on `DET` and is skipped on isolated single-whistle `CLS` clips `< 5 s`, matching H19's `< 5 s` continuous-stream rule).

## Pre-Registered Verdict Rules

- **Supported** if ALL six conditions hold on `S02` DCLDE 2011:
  1. Overall `S02` evaluation contour recall (`<= 500 Hz`) `>= 0.40`;
  2. `T3` beats `T2`, `T1_fixed`, and `B0` in recall at **both** sites (Palmyra and SoCal) AND on **6 of 6** individual files (`T3 - T2 >= +0.15` overall);
  3. Overall `S02` evaluation harmonic-aware precision `>= 0.65` (and raw precision `>= 0.55`);
  4. Overall `S02` evaluation median frequency error `<= 150 Hz`;
  5. Pooled whistle-free false-alarm rate `<= 3.0 FA/min` (`<= 180 FA/hr`);
  6. Every one of the 6 LOFO folds maintains recall `>= 0.35` and `T3 > T2 > T1_fixed > B0`.
- **Refuted** if overall `S02` evaluation recall `< 0.25`, OR median frequency error `> 250 Hz`, OR harmonic-aware precision `< 0.40`, OR whistle-free false-alarm rate `> 10.0 FA/min`.
- **Inconclusive** otherwise.

## Integrity, Determinism & Verification

- Verify all 6 input SHA-256 digests (`s01_cls_labels`, `s01_cls_f0`, `s01_det_labels`, `s02_manifest_2011`, `s02_manifest_eval_wavs`, `s02_manifest_empty_dev`) plus every read `S02` `.wav` and `.ann` file.
- Include an independent plain-loop contour-matching verification check asserting exact agreement with the primary evaluator (`tol < 1e-12`).
- Two consecutive runs must produce bit-for-bit identical output (excluding `runtime_s`).
- Keep `assets/progress.json` unchanged in this PR (leaving Stage 1 `transferred` promotion to maintainer review if `supported`).
