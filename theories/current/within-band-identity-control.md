---
id: NEW-within-band-identity-control
title: Within-band identity control and subtype-mix drift, does T01 hold against 3–22 kHz masked-f0 background audio and does subtype-mix shift explain H8?
needs: (a) A leakage-verified masked-f0 within-band (3–22 kHz) background-conditions control scored beside H5's frozen T01 classifier on March 2020 OpenWhistle clips, and (b) a date-stratified subtype-share test resolving H8's pooled Luna and Yosefa drift correlations.
---
# NEW-within-band-identity-control · Within-band (`3–22 kHz`) identity control & subtype-mix drift resolution

**Stage:** [WHO](../../README.md#what-can-one-dolphin-tell-another) (hardening [T01](whose-whistle.md) H5 and resolving [NEW-signature-drift](signature-drift.md) H8). **Status:** tested in **H20** (merged PR `#15`, 2026-12-22): **Part A supported** (March `whistle` `0.739` vs within-band `3–22 kHz` masked-`f0` background `0.196`, `+0.543` margin; mask-only leakage `0.195`); **Part B refuted** (subtype-turnover rival rejected—small within-subtype drift survives in `SW_Luna` `p = 0.042` and `SW_Yosefa` `p = 0.011`). Full tables in [whose-whistle.md](whose-whistle.md) and [signature-drift.md](signature-drift.md).

## Premise

Two merged `WHO` results from PR `#2` on OpenWhistle ([S01](../../SOURCES.md#s01)) leave one shared vulnerability unresolved:

1. **H5's out-of-band noise control (`T01`):** H5's gradient-boosting contour classifier trained on Nov 2019–Jan 2020 held on March 2020 (`0.739` six-type macro-F1 vs `0.710` within-period CV and `0.150` for a `100 Hz–3 kHz` noise-only model). Yet [T01's own strongest limitation](whose-whistle.md#result-2026-12-21) notes that only `1` of `444,347` kept `f0` frames lay below `3 kHz`, and the `100 Hz–3 kHz` control sat near chance even within-period (`0.186`). That control rules out a low-frequency noise shortcut, **not** a subtle recording-condition shortcut carried *inside* the `3–22 kHz` whistle band (such as hydrophone response, tank/lagoon reverberation, snapping-shrimp band texture, or time-of-day micro-environments tied to specific dolphins).
2. **H8's pooled-vs-dominant discrepancy (`NEW-signature-drift`):** In H8, none of the 6 dominant signature subtypes drifted significantly over four months (`p >= 0.061`, median `ρ = 0.0504`). Yet when all nested `whistle_type` subtypes were pooled, both `SW_Luna` (`ρ = 0.103`, `p = 0.002`) and `SW_Yosefa` (`ρ = 0.101`, `p = 0.009`) showed significant distance growth with day gap. H8 could not separate real acoustic drift from a shift in which `whistle_type` subtypes were recorded or labeled over time.

Resolving both checks on the exact existing `S01` splits closes the primary methodological rival on `WHO` before extending to multi-year (`2021–2024`) and wild (`S04`) recordings.

## Part A · Masked-`f0` within-band (`3–22 kHz`) background control for `T01`

### Question
On the exact H5 chronological split (fit: 2019-11-13 to 2020-01-31; secondary: February 2020; primary: March 2020), how well can a background-only model predict the six OpenWhistle signature types from **`3–22 kHz` clip spectra with the whistle's `f0` track and its 2nd/3rd harmonics masked out and background-interpolated**, compared with H5's frozen contour model (`0.739`)?

### Pre-registered test design
- **Data:** `S01` OpenWhistle Classification-Finetuning (unbalanced, revision `1026daf811`), exact H5 chronological splits (`5,327` fit / `1,528` Feb / `769` Mar signature whistles across `173` / `56` / `32` sessions).
- **Masking & anti-leakage protocol (critical):**
  1. Compute STFT log-power spectrograms over `3–22 kHz` for each clip.
  2. Mask out a frequency ribbon of `±B Hz` (primary pre-registered `B = 1,000 Hz`; sensitivity `B ∈ {500, 1,500} Hz`) around `f0(t)`, `2·f0(t)`, and `3·f0(t)` at every frame where `f0` is active (plus a strict secondary check using **whistle-free pre-onset / post-offset margin frames** where available).
  3. **Fill masked TF bins** via local background median interpolation across neighboring unmasked frequency/time bins *before* computing spectral summary features, so the classifier cannot read the silhouette of the masked-out whistle hole.
  4. **Mandatory mask-leakage audit:** Train the exact same classifier on the **binary mask silhouette alone** (and on white noise masked + interpolated with the real clip's `f0` mask) to verify that the masking geometry leaks zero contour identity (`F1_mask_only` near `1/6 ≈ 0.167`).
- **Model & scoring:** Fit the exact H5 model family (session-grouped 5-fold CV on Nov 2019–Jan 2020), then score once on February 2020 and March 2020 with 2,000 session-bootstrap draws, reporting:
  - `F1_whistle` (`0.739`, frozen from H5),
  - `F1_within_band_bg` (masked-`f0` `3–22 kHz` background),
  - `F1_low_band` (`0.150`, H5 reference),
  - `F1_mask_only` (leakage check), and
  - margin `ΔF1 = F1_whistle − F1_within_band_bg` with 95% session-bootstrap CI and leave-one-session-out stability.

### Strongest rival explanations
1. **Within-band recording-condition shortcut:** Each dolphin whistles more often at particular lagoon locations, depths, or times of day whose `3–22 kHz` ambient spectrum allows a non-whistle classifier to guess the label.
2. **Mask-hole leakage:** An improperly masked spectrum encodes the whistle's pitch range via missing bins, artificially inflating `F1_within_band_bg` (guarded against by median-interpolation fill + `F1_mask_only` audit).

### What would disprove H5's within-band robustness
- H5's immunity to within-band conditions is **refuted** if a leakage-verified within-band background model (`F1_mask_only <= 0.25`) shrinks March 2020 `ΔF1 = F1_whistle − F1_within_band_bg` below `+0.15` (or its 95% session-bootstrap CI crosses `0`).
- H5 is **strengthened** if `ΔF1 >= 0.40` with 95% CI strictly above `+0.15` across all mask widths `B ∈ {500, 1000, 1500} Hz` and margin-frame checks.

## Part B · Subtype-mix drift resolution for `H8`

### Question
Does the session-level share of nested `whistle_type` subtypes within `SW_Luna` and `SW_Yosefa` change systematically with calendar date between November 2019 and March 2020, and does controlling for subtype composition eliminate H8's pooled correlations (`ρ = 0.103`, `p = 0.002` for Luna; `ρ = 0.101`, `p = 0.009` for Yosefa)?

### Pre-registered test design
- **Data:** `S01` OpenWhistle Classification-Finetuning (unbalanced, all 261 sessions), exact H8 `labels.csv` (`whistle_type`, session date, `snr_db`) and `f0.csv` contours.
- **Test 1 (Subtype-composition turnover):** For each signature type with `>= 2` subtypes appearing in `>= 10` sessions (primary targets: `SW_Luna`, `SW_Yosefa`), compute pairwise session-level Jensen–Shannon (or Bray–Curtis) divergence of subtype-share vectors vs. calendar day gap (same-day pairs excluded), scored by Spearman `ρ` against 2,000 session-date and day-block permutations.
- **Test 2 (Subtype-matched contour drift):** Recompute pooled session-pair contour distance *strictly within matching `whistle_type` subtypes* (and at the whistle-pair level with session-blocked permutation to avoid small-session median noise noted in H8's limitations), testing whether distance still increases with day gap once subtype-mix shifts are removed.
- **Covariate check:** Report whether subtype-share shifts correlate with session time-of-day, `snr_db`, or labeling density.

### Strongest rival explanation
Genuine slow contour drift across *all* subtypes of Luna and Yosefa that was simply underpowered in H8's single dominant-subtype session-median test (`28` sessions for Yosefa).

### What would disprove the subtype-mix explanation
- The subtype-mix explanation of H8's pooled result is **refuted** if:
  1. subtype-share divergence shows no positive day-gap correlation (`p >= 0.05` under day-block shuffle) in both `SW_Luna` and `SW_Yosefa`, OR
  2. strictly subtype-matched (within-subtype) whistle/session distances still increase significantly with day gap (`p < 0.05` under day-block shuffle) in `SW_Luna` and `SW_Yosefa`.

## What this unlocks

Passing Part A removes the strongest remaining methodological rival to `T01` (H5), and resolving Part B settles whether Eilat signatures are stable over four months—preparing `WHO` for multi-year (`2021–2024`) and cross-population (`S04`) transfer checks (see [ROADMAP.md](../../ROADMAP.md)).
