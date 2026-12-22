# H25 plan (`T05` · Stage 1 HEAR): Rigid 2D oriented ridge kernels with duration-fair scoring and H12 gating for wild pitch-contour tracing

Written 2026-12-22 before running `T5` on `S01 test` or any `S02` DCLDE 2011 audio or annotations.

## Background and Motivation

Companion open PRs `#18` (`H22`, `T3_straight`) and `#19` (`H23`, `T4`) cleanly isolated what works and what breaks in lagoon-to-wild pitch-contour tracing:

1. **Rigid 13-frame 9-slope 2D oriented ridge kernels (`H22` `T3_straight`) preserve contour integrity:** Nearly tripled wild `S02` recall (`0.137 → 0.380`, `32.5×` over `B0`) at **`96.5%` precision**, `54.1 Hz` error, `0.625` 1-to-1 ratio, `0.85` best-match coverage, `1.22` fragments, and `0.00 FA/min` whistle-free—passing 5 of 6 pre-registered criteria and missing `>= 0.400` by just `0.020` (`50` contours).
2. **Unconstrained `max`-DP (`H23` `T4`) proved why rigid kernels matter AND validated `H12 p_th = 0.50` + duration-fair scoring:** `T4` beat `T3_straight` on 3/3 SoCal files (shorter whistles, `0.358` vs `0.350`) and kept **`0.00 FA/min`** whistle-free even at `H12 p_th = 0.50`, but lost on 3/3 Palmyra files (`0.374` vs `0.404`) because unconstrained `max`-DP widened ridge peaks sideways and fragmented contours (`1.39` vs `1.22` frag; `1-to-1` `0.442` vs `0.625`).
3. **The direct synthesis (`T5`):** Keep `T3_straight`'s **razor-sharp rigid 13-frame (`34.7 ms`) 9-slope center-minus-flank 2D oriented ridge map** (zero DP peak widening!) and pair it directly with **`T4`'s duration-fair path scoring (`ref_dur = 0.050 s`) + `H12` gate at `p_th = 0.50`**, removing H22's unintended `~2×` penalty on short `60–140 ms` wild whistles.

## Question

When calibrated **strictly on OpenWhistle (`S01`) `train`/`validation` audio** (including short `80–140 ms` cropped faint validation whistles, with zero tuning on `S01 test` or any `S02` file), does `T5`:
- Stage A: H19's 15 s rolling per-frequency temporal median (on recordings `>= 5 s`) + 33-bin frequency whitening + 3-frame click suppression + `[-10, 25] dB` clipping;
- Stage B: H22's exact **rigid 13-frame (`34.7 ms`) 9-slope center-minus-flank 2D oriented ridge map** (`m ∈ {-3, -2, -1, -0.5, 0, +0.5, +1, +2, +3}` bins/frame, flank median `{f-4, f-3, f+3, f+4}`) standardized per frame by 187-frame smoothed MAD (`sigma_floor = 0.5 dB`);
- Stage C: Duration-fair multi-ridge hysteresis linking (`z_seed = 5.0`, `z_cont = 3.5`, `mean_z >= 4.2`, duration-fair `mean_z * sqrt(max(dur / 0.050, 1.0)) >= 7.5`, `DF_MAX = 350 Hz/frame`, `MAX_GAP = 4`, `MIN_DUR = 50 ms`, `MIN_DENSITY = 0.70`, `MAX_JITTER = 150 Hz`) + H19 fragment stitching + frozen H12 `LR(C=10.0)` gate (`p_th = 0.50`, `±0.10 s` dilation, `>= 30%` overlap):

clear **`>= 40%` wild contour recall** on `S02` DCLDE 2011 evaluation (`>= 50%` time overlap and median `|f_traced - f_gt| <= 500 Hz`), beating `T3_straight`, `T2`, `T1_fixed`, and `B0` at **both** sites and on **6 of 6** files, while maintaining **harmonic-aware precision `>= 0.65`** (raw `>= 0.55`), **median pitch error `<= 150 Hz`**, and **whistle-free false alarms `<= 3.0 FA/min`** (`<= 180 FA/hr`)?

**Competing explanation (rival):** Even with rigid oriented ridge kernels, lowering the duration-fair threshold to recover short faint wild whistles admits too many noise/clutter ridges inside H12-active windows (pushing raw precision `< 0.55` or harmonic-aware `< 0.65`) or fails to push overall recall to `>= 0.40` across both Palmyra and SoCal.

## Data Already Inspected Before This Plan

- Published `H12` (PR `#5`), `H18` (PR `#13`), `H19` (PR `#16`), `H22` (PR `#18`), and `H23` (PR `#19`) metrics on `S01` and `S02`.
- `S01` OpenWhistle `Detection-Finetuning` (`train` for H12 fit; `validation` for synthetic 30 s lagoon noise, colored ocean noise, and stationary lines) and `Classification-Finetuning` (`validation` full and `80–140 ms` cropped whistles at `-12`, `-14`, `-16`, `-18`, `-20 dB`).
- Grid selection rule fixed strictly on `S01` validation: lowest threshold tuple achieving `OcP == 0`, `OcL == 0`, `S01P <= 1.0 FA/min`, `Short-14dB prec >= 0.60`, and `Short-18dB prec >= 0.60` → uniquely selected `(z_seed=5.0, z_cont=3.5, mean_z_min=4.2, path_score_th=7.5)` (`OcP = 0`, `OcL = 0`, `S01P = 1.0 FA/min`, `-12 dB = 0.842`, `-16 dB = 0.684`, `-20 dB = 0.474`, `Short-14 dB = 0.625 (P=0.60)`, `Short-18 dB = 0.400 (P=0.67)`).
- **Zero `T5` runs on `S01 test` or any `S02` DCLDE file.**

## Comparators & Component Ablations (Identical Evaluation Yardstick)

1. **Prior tracers:** `T3_straight` (H22), `T2` (H19), `T1_fixed` (H18), and `B0` (energy baseline).
2. **Component ablations of `T5`:** `T5_nogate` (drop H12 gate), `T5_notemp` (drop 15 s temporal median), and `T5_nostitch` (drop fragment stitching).

## Evaluation Rules & Pre-Registered Verdict

Identical to H22 and H23 (`S02` DCLDE 2011 6 evaluation files, `2,479` qualifying GT contours, `1,496` abstained; 2 whistle-free dev files, `135.95 s`, `0` annotated contours; `S01 test` sanity check; plain-loop `< 1e-12` check; all 6 SHA-256 digests; bit-for-bit determinism):

- **Supported** if ALL six conditions hold on `S02` DCLDE 2011:
  1. Overall `S02` evaluation contour recall (`<= 500 Hz`) `>= 0.40`;
  2. `T5` beats `T3_straight`, `T2`, `T1_fixed`, and `B0` in recall at **both** sites (Palmyra and SoCal) AND on **6 of 6** individual files (`T5 - T2 >= +0.25` overall and `T5 > T3_straight`);
  3. Overall `S02` evaluation harmonic-aware precision `>= 0.65` (and raw precision `>= 0.55`);
  4. Overall `S02` evaluation median frequency error `<= 150 Hz`;
  5. Pooled whistle-free false-alarm rate `<= 3.0 FA/min` (`<= 180 FA/hr`);
  6. Every one of the 6 LOFO folds maintains recall `>= 0.35` and `T5 > T3_straight > T2 > T1_fixed > B0`.
- **Refuted** if overall `S02` evaluation recall `< 0.25`, OR median frequency error `> 250 Hz`, OR harmonic-aware precision `< 0.40`, OR whistle-free false-alarm rate `> 10.0 FA/min`.
- **Inconclusive** otherwise.

Keep `assets/progress.json` unchanged in this PR (leaving Stage 1 `transferred` promotion to maintainer review if `supported`).
