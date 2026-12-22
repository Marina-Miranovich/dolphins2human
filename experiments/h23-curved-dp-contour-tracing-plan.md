# H23 plan (`T05` · Stage 1 HEAR): Curved bidirectional dynamic-programming ridge integration and duration-fair wild pitch-contour tracing

Written 2026-12-22 before running `T4` on `S01 test` or any `S02` DCLDE 2011 audio or annotations.

## Background and Motivation

Across `T05` (`HEAR`), three prior iterations converged systematically on wild ocean pitch-contour tracing:

1. **`H12` (PR `#5`, supported):** A gain- and tilt-invariant `LR(C=10.0)` tonal detector trained strictly on `S01` OpenWhistle transferred to wild `S02` DCLDE 2011 at `0.844` F1, `0.982` PR-AUC, `0.995` precision, and `0.905` contour recall across both Palmyra Atoll and Southern California.
2. **`H19` (`T2`, PR `#16`, refuted on recall):** Solved stationary narrowband ship/recorder lines (`0.00 FA/min` via 15 s rolling temporal median subtraction) and fragment stitching (`98.3%` precision, `53.7 Hz` error), while diagnosing why single-frame CFAR stalled at `13.7%` wild recall (invariant Rayleigh noise scale in dB vs `5–15 dB` distant wild whistles).
3. **`H22` (`T3`, companion open PR `#18`, inconclusive — 5/6 criteria passed):** Combining 13-frame (`34.7 ms`) 9-slope straight 2D ridge integration + path-integrated SNR + H19 15 s temporal median + H12 detector gating nearly tripled wild recall to `0.380` (`+24.3 pp` over `T2`, `32.5×` over `B0`, Palmyra `0.404`, SoCal `0.350`, 6/6 LOFO `0.368–0.410`) at **`96.5%` precision**, `54.1 Hz` error, and **`0.00 FA/min`** whistle-free—missing the `>= 0.400` support bar by `0.020` (`50` contours).

Two physical limitations remained in `H22`:
- **Straight `35 ms` line kernels blur curved whistles:** Real bottlenose whistles curve smoothly across hooks, arches, and inflections where a straight segment loses coherence.
- **Unintended `2×` penalty on short wild whistles (`60–140 ms`):** Calibrating `mean_z * sqrt(dur / 0.024) >= 14.5` on long captive `S01` whistles (median `~0.45 s`) inadvertently required `mean_z >= 7.1–9.2 σ` for `60–100 ms` whistles (nearly half of DCLDE wild contours; published median duration `0.12–0.14 s`), leaving `~30+ pp` of unused precision headroom (`96.4%` raw precision).

## Question

When calibrated **strictly on OpenWhistle (`S01`) `train`/`validation` audio** (including short `80–140 ms` cropped faint validation whistles, with zero tuning on `S01 test` or any `S02` file), does a curved dynamic-programming ridge tracer (`T4`) combining:

1. **Stage A (Stationary-line subtraction):** H19's 15 s rolling per-frequency temporal median (on recordings `>= 5 s`) + 33-bin frequency whitening + 3-frame click suppression + `[-10, 25] dB` clipping + local center-minus-flank ridge excess `e(f, t) = s(f, t) - median{s(f-4), s(f-3), s(f+3), s(f+4)}`;
2. **Stage B (15-frame `40 ms` bidirectional curved dynamic-programming ridge map `z_dp`):** Exact finite-horizon forward (`K = 7` steps) and backward (`K = 7` steps) dynamic programming allowing `±3` bins/frame (`±105 kHz/s`) smooth curves with `0.6 dB/bin` smoothness penalty, yielding `dp_mean(f, t) = (F_7 + B_7 - e) / 15` standardized per frame by 187-frame smoothed MAD (`sigma_floor = 0.5 dB`);
3. **Stage C (Duration-fair multi-ridge linking + H19 stitching + H12 whistle-presence gate):** Linking local maxima of `z_dp` (`z_seed = 4.2`, `z_cont = 3.0`, `DF_MAX = 350 Hz/frame`, `MAX_GAP = 4`, `MIN_DUR = 50 ms`, `MIN_DENSITY = 0.70`, `MAX_JITTER = 150 Hz`), accepting tracks with `mean(z_dp) >= 3.6` AND duration-fair `mean(z_dp) * sqrt(max(dur / 0.050, 1.0)) >= 6.0`, stitching fragments (`<= 60 ms`, `<= 450 Hz`), and gating continuous recordings (`>= 5 s`) with the frozen H12 `LR(C=10.0)` detector (`p_th = 0.50`, `±0.10 s` dilation, `>= 30%` overlap):

clear **`>= 40%` wild contour recall** on `S02` DCLDE 2011 evaluation (`>= 50%` time overlap and median `|f_traced - f_gt| <= 500 Hz`), beating `T3_straight`, `T2`, `T1_fixed`, and `B0` at **both** sites and on **6 of 6** files, while maintaining **harmonic-aware precision `>= 0.65`** (raw `>= 0.55`), **median pitch error `<= 150 Hz`**, and **whistle-free false alarms `<= 3.0 FA/min`** (`<= 180 FA/hr`)?

**Competing explanation (rival):** Lowering the duration-fair threshold and allowing curved 40 ms DP paths recovers more faint contours only by sweeping in random ocean-noise curves and dense-chorus clutter inside H12-active windows, pushing raw precision below `0.55`, harmonic-aware precision below `0.65`, or whistle-free false alarms above `3.0 FA/min`.

## Data Already Inspected Before This Plan

- Published `H12` (PR `#5`), `H18` (PR `#13`), `H19` (PR `#16`), and `H22` (PR `#18`) summary metrics on `S01` and `S02`, plus DCLDE 2011 published median durations (`0.12–0.14 s`) in `experiments/README.md`.
- `S01` OpenWhistle `Detection-Finetuning` (`train` to fit `H12` `LR(C=10.0)`; `validation` for synthetic 30 s lagoon noise + colored ocean noise + stationary lines) and `Classification-Finetuning` (`validation` full-length and `80–140 ms` cropped whistles at `-12`, `-14`, `-16`, `-18`, `-20 dB`).
- Grid choice strictly on `S01` validation (`p_th = 0.50`, `S01` val `TPR = 0.967 / FPR = 0.0048`; `(z_seed=4.2, z_cont=3.0, mean_z_min=3.6, path_score_th=6.0)` giving `0.0 FA/min` on colored ocean noise & injected stationary lines, `2.0 FA/min` on spliced `S01` val negative clips, `0.868` recall at `-12 dB`, `0.632` at `-16 dB` (`P=0.62`), `0.474` at `-20 dB` (`P=0.62`), `0.650` on short `80–140 ms` whistles at `-14 dB` (`P=0.69`), and `0.400` at `-18 dB` (`P=0.73`)).
- **Zero `T4` runs on `S01 test` or any `S02` DCLDE file.**

## Comparators & Component Ablations (Identical Evaluation Yardstick)

1. **Prior tracers:** `T3_straight` (exact H22 straight 13-frame 9-slope ridge + `p_th = 0.72` + `path_score >= 14.5`), `T2` (H19), `T1_fixed` (H18), and `B0` (energy baseline).
2. **Component ablations of `T4`:** `T4_nogate` (drop H12 gate), `T4_notemp` (drop 15 s temporal median), and `T4_nostitch` (drop fragment stitching).

## Evaluation Rules & Units

Identical to H18, H19, and H22 (`S02` DCLDE 2011 6 evaluation files, `2,479` qualifying GT contours, `1,496` abstained; 2 whistle-free dev files, `135.95 s`, `0` annotated contours; `S01 test` sanity check). Report overall, by site (with DCLDE equipment caveat), all 6 files, 6-fold LOFO, counterexamples, and independent plain-loop verification (`< 1e-12`).

## Pre-Registered Verdict Rules

- **Supported** if ALL six conditions hold on `S02` DCLDE 2011:
  1. Overall `S02` evaluation contour recall (`<= 500 Hz`) `>= 0.40`;
  2. `T4` beats `T3_straight`, `T2`, `T1_fixed`, and `B0` in recall at **both** sites (Palmyra and SoCal) AND on **6 of 6** individual files (`T4 - T2 >= +0.25` overall and `T4 > T3_straight`);
  3. Overall `S02` evaluation harmonic-aware precision `>= 0.65` (and raw precision `>= 0.55`);
  4. Overall `S02` evaluation median frequency error `<= 150 Hz`;
  5. Pooled whistle-free false-alarm rate `<= 3.0 FA/min` (`<= 180 FA/hr`);
  6. Every one of the 6 LOFO folds maintains recall `>= 0.35` and `T4 > T3_straight > T2 > T1_fixed > B0`.
- **Refuted** if overall `S02` evaluation recall `< 0.25`, OR median frequency error `> 250 Hz`, OR harmonic-aware precision `< 0.40`, OR whistle-free false-alarm rate `> 10.0 FA/min`.
- **Inconclusive** otherwise.

## Integrity, Determinism & Verification

- Verify all 6 input SHA-256 digests plus every read `S02` `.wav` and `.ann` file.
- Independent plain-loop contour-matching verification (`< 1e-12`).
- Two consecutive runs must produce bit-for-bit identical output (excluding `runtime_s`).
- Keep `assets/progress.json` unchanged in this PR (leaving Stage 1 `transferred` promotion to maintainer review if `supported`).
