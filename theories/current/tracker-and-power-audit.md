---
id: NEW-tracker-and-power-audit
title: Tracker and power audit, how clean are OpenWhistle f0 tracks and which of the 42 signature pairs have power to detect replies?
needs: (a) A raw-audio STFT audit of OpenWhistle f0.csv tracker errors (harmonic jumps, noise-floor tracking) on a stratified clip sample, and (b) a 42-pair reply-opportunity census with 200-world minimum detectable relative risk (MDRR) calibration.
---
# NEW-tracker-and-power-audit · Raw-audio `f0.csv` tracker audit & 42-pair reply-opportunity census

**Stage:** Cross-cutting measurement & power audit for [HEAR](../../README.md#what-can-one-dolphin-tell-another), [WHO](../../README.md#what-can-one-dolphin-tell-another), [PATTERN](../../README.md#what-can-one-dolphin-tell-another), and [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open proposal (not yet tested; no result counted).

## Premise

Two foundational diagnostic checks from [whales2human (S10)](../../SOURCES.md#s10)—its raw-audio extractor verification (`audio-ipi`) and its listener-ceiling / opportunity census (`T-978`)—have not yet been run on OpenWhistle ([S01](../../SOURCES.md#s01)), yet both failure modes have already appeared in our results:

1. **Upstream `f0.csv` tracker noise:** In [T04](contour-parts.md) (H1o, merged PR `#2`), running turning-point contour parts on OpenWhistle `f0.csv` pushed real whistles to the *wrong side* of the smooth-random null in all 62 leave-one-session-out folds; diagnostics showed `28%` of real parts were `< 40 ms` and `35%` spanned `> 7.3 kHz`, implicating tracker jitter and octave/harmonic jumps. In open [PR #10](https://github.com/kirylsol/dolphins2human/pull/10) (H16, pending review), cross-type acoustic-mark carryover was null under tight twins (`p = 0.21`)—leaving unclear whether dolphins truly do not shift whistle acoustics in replies, or whether `f0.csv` errors drowned out subtle acoustic shifts.
2. **Uncalibrated pair-level statistical power:** OpenWhistle has 7 signature types (`42` ordered cross-type pairs), yet `T02` H6's test gain rested on just two pairs (`Neo → Dana` and `Nana → Yosefa`), one of which is heavily confounded by contour overlap/swaps (`6/7` overlapping `Nana → Yosefa` pairs were one contour in H10; `13/60 = 21.7%` blind swaps in open [PR #6](https://github.com/kirylsol/dolphins2human/pull/6)). In open [PR #7](https://github.com/kirylsol/dolphins2human/pull/7) (H13), a pre-registered `SW_Dana → NSW_1` test yielded only 2 held-out forward hits. Conversely, open [PR #11](https://github.com/kirylsol/dolphins2human/pull/11) (H17) demonstrated the value of 200-world planted calibration (`S10` `T-1034`) by turning a null into a concrete upper bound (ruling out `>= 15%` contact-call repeats).

Without auditing `f0.csv` against raw 96 kHz audio and mapping exact statistical power across all 42 ordered signature pairs, future PRs risk either measuring tracker noise or testing underpowered pairs.

## Part A · Raw-audio `f0.csv` tracker audit (adapting `S10` `audio-ipi`)

### Question
What fraction of kept OpenWhistle `f0.csv` frames (at confidence thresholds `>= 0.1`, `>= 0.3`, `>= 0.5`) accurately track the true fundamental contour visible in the raw 96 kHz wav spectrogram, versus jumping to a 2nd/3rd harmonic, snapping to a crossing contour, or tracking background noise?

### Pre-registered test design
- **Data:** `S01` OpenWhistle Classification-Finetuning (unbalanced, revision `1026daf811`), wav clips, `f0.csv`, and `labels.csv`.
- **Sample:** Stratified seeded sample of `350` clips drawn from `train` + `validation` (`50` per signature type stratified across low/mid/high `snr_db` terciles, plus `50` NSW clips), plus a blind human-verified subset (e.g., `100` clips or direct overlap with the `210` H9 spectrogram clips) for ground-truth ridge validation. Hold `test` out to score any resulting deterministic cleaning rule once.
- **Comparison:** Compare `f0.csv` frame-by-frame against an independent high-resolution STFT ridge tracker (and human-checked ground truth on the verified subset), reporting:
  - frame-level median and 90th-percentile absolute error (semitones),
  - clip-level harmonic/octave-jump rate (`|Δf0| >= 5` semitones in `<= 20 ms`),
  - off-whistle noise-floor tracking rate (frames with `conf >= 0.1` where STFT ridge SNR is below background floor),
  - breakdown by signature type, `snr_db` tercile, and overlapping-whistle flag.
- **Strongest rival:** `f0.csv` errors are rare and unbiased across types and SNRs, so H1o's roughness and H16's acoustic-mark null reflect real whistle variability rather than tracker artifacts.
- **Decision / falsification thresholds:**
  - `f0.csv` is **exonerated** if `< 5%` of clips exhibit harmonic/octave jumps, `< 5%` of kept frames track noise floor, and STFT-cleaned contours reduce within-type contour variance by `< 20%` on held-out `test`.
  - Otherwise, publish a deterministic, `train`-fixed STFT re-tracking/cleaning script and report whether H1o roughness and within-type dispersion improve on `test`.

## Part B · 42-pair reply-opportunity census & MDRR audit (adapting `S10` `T-978` + `T-1034`)

### Question
Across all 42 ordered signature pairs (`A → B`, `A ≠ B`) in OpenWhistle `train`, `validation`, and `test`, how many clean, non-overlapping, unconfusable opportunities exist at `W ∈ {1, 2, 5} s`, and what is each pair's 80%-power Minimum Detectable Relative Risk (MDRR) and Minimum Detectable Acoustic-Mark Shift?

### Pre-registered test design
- **Data:** `S01` OpenWhistle Classification-Finetuning `labels.csv` (all 261 sessions, split into `train`, `validation`, `test`), plus the blind confusion matrix from open [PR #6](https://github.com/kirylsol/dolphins2human/pull/6) (once merged, or explicitly flagged as an external sensitivity table).
- **Census table (unit: ordered pair × split, session, and day):** For every ordered pair `(A, B)`:
  - raw transitions within `W ∈ {1, 2, 5} s`,
  - strictly non-overlapping transitions (`gap >= 0.0 s` and `gap >= 0.4 s`, accounting for open PR `#10` H16's `0.400 s` dead-time),
  - count of distinct bouts, sessions, and calendar days contributing,
  - blind-confusion risk flag (highlighting high-swap pairs such as `Nana ↔ Yosefa`).
- **200-world planted-signal calibration:** Preserving the real session rates, bout geometry, and dead-time of each split, plant known directional reply lifts (`RR ∈ {1.25, 1.5, 2.0, 3.0, 5.0}`) and acoustic-mark shifts (`Δf0 ∈ {0.25, 0.5, 1.0, 2.0}` semitones) across 200 synthetic worlds, then compute the exact **80%-power MDRR** under both tight time-shift twins and exact time-reversal (`D = F − R`).
- **Power classification:**
  - **Tier A (Well-powered on labeled `S01`):** unconfusable pairs with `80%`-power `MDRR <= 1.5×` on `test`.
  - **Tier B (Large-effect only):** `1.5× < MDRR <= 2.5×`.
  - **Tier C (Underpowered on labeled `S01`):** `MDRR > 2.5×` (must be tested on continuous Pretraining audio via [NEW-continuous-turn-taking](continuous-turn-taking.md) or a larger dataset).
- **Strongest rival:** Labeled `S01` splits already provide adequate statistical power across most signature pairs, so past nulls reflect genuine absence of pair-specific reply effects.
- **Decision / falsification thresholds:** If `>= 10` unconfusable pairs achieve `MDRR <= 1.5×` on `test`, labeled `S01` supports broad pair-specific reply screening; if `< 5` pairs reach that bar, pair-specific `T02` hypotheses on `labels.csv` alone are formally underpowered and should move to continuous audio.

## What this unlocks

A reusable, audited contour pipeline (no hidden `f0.csv` artifacts) and an honest power map for `T02` so every future `PATTERN` and `REPLY` PR knows its exact measurement floor and minimum detectable effect before running.
