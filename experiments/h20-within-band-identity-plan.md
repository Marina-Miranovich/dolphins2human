# H20 plan (T01 + NEW-signature-drift): within-band masked-f0 conditions control and subtype-mix turnover test

Written 2026-12-22 before any H20 model was trained, before any February/March 2020 masked-spectrum score was computed, and before any subtype-date correlation or subtype-controlled drift statistic was computed.

**Data already looked at before this plan:**
- Published results of H5 ([whose-whistle.md](../theories/current/whose-whistle.md)) and H8 ([signature-drift.md](../theories/current/signature-drift.md)) on OpenWhistle classification, unbalanced config ([S01](../SOURCES.md#s01), revision `1026daf811`, `labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`, `f0.csv` SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`).
- Fit-period-only (`2019-11-13` to `2020-01-31`, 5,327 signature clips in 173 sessions) audio geometry check: all Fit wav clips are `44,100 Hz` mono (Nyquist `22.05 kHz`), `f0.csv` uses a `5 ms` time step, 50.18% of Fit `f0` frames have `f0_conf >= 0.1` (99th percentile `17.70 kHz`, max `21.77 kHz`), 38 of 5,327 Fit clips have zero frames with `f0_conf >= 0.1`, and Fit subtype counts per signature type (`whistle_type` counts in Fit only, with no date or cross-session trend inspection).
- On a 1-in-10 Fit subsample (533 clips), masking `±W` around `f0`, `2*f0`, and `3*f0` in H5's STFT (`N_FFT=2048`, `HOP=1024`) masks 13.2%, 19.7%, and 26.1% of `3–22 kHz` time-frequency bins at `W = 0.5, 1.0, 1.5 kHz` (0.0%, 0.4%, and 2.1% of clips have at least one completely masked band out of 32). Filling dropped `f0` frames linearly between first and last kept frame masks 24.2% at `W = 1.0 kHz` (0.6% with a completely masked band).
- No Part A classifier has been trained or evaluated (not even Fit CV), no February/March 2020 audio or masked features have been inspected, and no Part B subtype-date or subtype-controlled drift correlation has been computed.

---

## Part A · Within-Band Masked-`f0` Conditions Control (T01 · Whose whistle?)

**Question.** In H5, a whistle-contour rule fixed on November 2019 to January 2020 reached `0.739` six-type macro-F1 in March 2020 while a low-frequency (`0.1–3 kHz`) noise-only control scored `0.150`. However, H5 noted that `0.1–3 kHz` sits below the whistle band (`3–22 kHz`) and cannot rule out a subtle recording-condition shortcut carried *inside* the whistle band itself. Does H5's whistle-contour classifier still beat a strict **within-band (`3–22 kHz`) masked-`f0` background model** by a wide margin in March 2020, and how much of any within-band masked score comes from residual whistle/harmonic or mask-geometry leakage versus ambient background conditions?

**Competing explanations.**
- **Whistle identity hypothesis:** Signature contour identity persists across months well beyond any background spectral tint inside `3–22 kHz`; masking `f0` and its harmonics removes the main identity cue, leaving only minor background/leakage signal.
- **Within-band conditions rival:** Session/day-specific spectral coloration inside `3–22 kHz` (ambient reef/boat noise, hydrophone placement, or reverberation correlated with which dolphin is active on which days) carries substantial apparent identity signal that the `0.1–3 kHz` control missed.

### Design and Exact Rules (Part A)

- **Data & temporal split (identical to H5):** OpenWhistle S01 classification-unbalanced, 7 signature types (`SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Shy`, `SW_Yosefa`; 7,624 clips, 261 sessions; published splits ignored).
  - **Fit:** `2019-11-13` to `2020-01-31` (173 sessions, 5,327 whistles; `13-11-19-1221` dated `2019-11-13`).
  - **Secondary test:** February 2020 (56 sessions, 1,528 whistles).
  - **Primary test (scored once):** March 2020 (32 sessions, 769 whistles).
- **Unit & score:** One whistle for 6-type macro-F1 over `SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Yosefa` (`SW_Shy` reported separately, excluded from the 6-type average as in H5). One session for uncertainty: 2,000 shared session-bootstrap draws (95% percentile intervals) and March leave-one-session-out (LOSO).
- **STFT (matching H5):** Mono waveform (`44,100 Hz`), Hann window `N_FFT = 2048` (46.44 ms, bin width 21.53 Hz), hop `HOP = 1024` (23.22 ms); clips shorter than `N_FFT` zero-padded. Frame `i` spans `[i * HOP / sr, (i * HOP + N_FFT) / sr]`.
- **Feature sets compared (all selected on Fit 5-fold `StratifiedGroupKFold` by session, seed `0`):**
  1. **H5 Whistle contour (`whistle`):** Exact H5 replication (`f0_conf >= thr` with `thr in {0.1, 0.3}` chosen on Fit, linearly filled between first and last kept frame, 20 log2-Hz points + 19 diffs + clip duration + min/max/mean kHz; `< 5` kept frames abstain and count as wrong in primary score; sensitivity drops abstentions).
  2. **H5 Low-band noise-only (`low_noise`):** Exact H5 replication (`100–3000 Hz`, 32 equal-width bands, frame-mean `log10(mean_bin_power + 1e-20)`, plus clip `rms_db`).
  3. **Primary new rival — Within-band masked-`f0` residual (`wb_masked_w1.0`):**
     - Frequency band: `3,000–22,000 Hz` divided into 32 equal-width bands (`593.75 Hz` each).
     - Masking rule (`W = 1.0 kHz`, sensitivity `W in {0.5, 1.5} kHz`): in each STFT frame `i`, collect all `f0.csv` points with `f0_conf >= 0.1` and `f0_hz > 0` whose `f0_time` lies inside `[t_start_i, t_end_i]`. If non-empty, mask every frequency bin `f` falling within `[h * min(fvals) - W, h * max(fvals) + W]` for harmonics `h in {1, 2, 3}`.
     - Band summary: for each of the 32 bands, compute the **median** of `log10(power + 1e-20)` over all **unmasked** `(frame, freq_bin)` cells in that band. No overall clip RMS is included (avoiding whistle-loudness leakage).
     - Clean imputation without mask leakage: if a band is 100% masked across all frames of a clip, linearly interpolate its value from the nearest unmasked frequency bands in the same clip (edge-clamped if band 0 or 31 is missing); pass **zero** mask-indicator features to the classifier. (If an entire clip were 100% masked across all 32 bands, fall back to the Fit-fold training median.)
  4. **Mask-leakage & residual-energy audit suite (all fit/selected identically on Fit CV, scored once on Feb/Mar):**
     - **Mask-occupancy-only (`mask_only_w1.0`):** 32 features = fraction of masked TF bins in each of the 32 bands in `3–22 kHz` (`W = 1.0 kHz`), **zero audio power**. Measures exact identity information carried solely by mask geometry (`f0` and harmonic band occupancy).
     - **Width sensitivity (`wb_masked_w0.5`, `wb_masked_w1.5`):** Exact same within-band masked-`f0` median spectrum at `W = 0.5 kHz` and `W = 1.5 kHz`.
     - **Filled-span masked-`f0` (`wb_masked_filled`):** Same at `W = 1.0 kHz`, except `f0(t)` is linearly interpolated across dropped (`f0_conf < 0.1`) frames between the clip's first and last kept `f0` frame before masking `1x/2x/3x ± 1.0 kHz` — closing dropped-frame whistle holes.
     - **Ambient-floor 25th-percentile (`wb_masked_p25`):** Same as `wb_masked_w1.0`, taking the **25th percentile** of unmasked TF bins per band instead of the median, rejecting residual transient whistle/harmonic/click bursts.
     - **Off-whistle-frames only (`wb_off_frames`):** Median `log10(power + 1e-20)` across the 32 bands in `3–22 kHz` using **only** STFT frames containing zero kept `f0` points (`f0_conf < 0.1` throughout the frame); clips with zero such frames abstain (reported both with abstentions wrong and on non-abstaining clips).
     - **Combined masked-spectrum + mask-occupancy (`wb_plus_mask`):** Concatenates the 32 `wb_masked_w1.0` features and 32 `mask_only_w1.0` features (64 features) to verify whether mask geometry adds lift above the clean masked spectrum.
     - **Upper-edge high-band control (`hi_edge_19_22`):** Because S01 wav clips are sampled at `44,100 Hz` (Nyquist `22.05 kHz`), no `> 22 kHz` band exists. Instead, we score `19,000–22,000 Hz` (8 equal-width bands, above the 99th percentile of Fit `f0` = `17.70 kHz`) with `f0`, `2x`, and `3x` harmonics still masked at `W = 1.0 kHz` (median unmasked TF log-power, cleanly interpolated if any band is fully masked).
- **Model family & selection (exact H5 grid):** `logreg C in {0.1, 1, 10}` (with `StandardScaler`) and `HistGradientBoostingClassifier(max_depth in {2, 3}, max_iter=200, learning_rate=0.1, early_stopping=False, random_state=0)`, equal class weights `n / (7 * n_k)` across all 7 signature types, selected by Fit 5-fold session-grouped CV 6-type macro-F1 (ties go to earlier candidate).

### Pre-Registered Verdict Rules (Part A)

Let March 2020 6-type macro-F1 scores be `F1_whistle`, `F1_wb` (`wb_masked_w1.0`), `F1_low` (`low_noise`), `F1_mask` (`mask_only_w1.0`), and `F1_wb_p25` (`wb_masked_p25`).

- **Supported** (signature identity holds beyond within-band recording conditions) if ALL three hold in March 2020:
  1. `F1_whistle - F1_wb >= 0.25`, with the 95% session-bootstrap lower bound of `(F1_whistle - F1_wb) >= 0.15`;
  2. `F1_whistle - F1_mask > 0` with its 95% session-bootstrap lower bound `> 0` (contour timing/shape beats mask-occupancy frequency histogram alone), AND `F1_whistle` beats `F1_wb_p25` and `F1_wb_filled` by at least `0.25`;
  3. March LOSO robustness: removing the single March session with the largest reduction in `(F1_whistle - F1_wb)` keeps `F1_whistle - F1_wb >= 0.20`, and removing the March session with the most correct whistle predictions moves `F1_whistle` by `< 0.05` (matching H5).
- **Refuted** (within-band conditions carry most or all of the apparent identity signal) if `F1_whistle - F1_wb < 0.10` OR the 95% bootstrap interval of `(F1_whistle - F1_wb)` includes `0` AND the masked score does not drop by `>= 0.05` when widening `W` (`0.5 -> 1.5 kHz`) or taking the ambient `p25` floor.
- **Inconclusive** otherwise.
- **Pre-registered leakage vs conditions diagnostic:** If `F1_wb > F1_low + 0.05` in March, we distinguish residual whistle/harmonic leakage from genuine within-band conditions by checking two signatures:
  - *Residual whistle leakage signature:* score drops monotonically across `W = 0.5 -> 1.0 -> 1.5 kHz` (drop `>= 0.03`) OR drops by `>= 0.05` under `wb_masked_filled` / `wb_masked_p25`, while `hi_edge_19_22` stays near `F1_low`.
  - *Genuine within-band conditions signature:* score stays flat across `W = 0.5, 1.0, 1.5 kHz` (`|F1(0.5) - F1(1.5)| < 0.03`) AND remains elevated (`> F1_low + 0.05`) under `wb_masked_p25`, `wb_masked_filled`, and `hi_edge_19_22`.

---

## Part B · Subtype-Mix Turnover Test (NEW-signature-drift / H8)

**Question.** In H8, single-dominant-subtype contour drift across November 2019–March 2020 was non-significant in all 6 tested signature types (`0/6` at `p < 0.05`, median `rho = 0.0504`), whereas pooling all `whistle_type` subtypes within each signature type produced significant positive drift in `SW_Luna` (`rho = 0.103, p = 0.002`) and `SW_Yosefa` (`rho = 0.101, p = 0.009`). Does the `whistle_type` subtype distribution of `SW_Luna`, `SW_Yosefa`, or the other signature types shift systematically with session calendar date, and does controlling for subtype composition eliminate H8's pooled drift?

**Competing explanations.**
- **Subtype-mix turnover hypothesis (H8's rival):** Individual signature subtypes do not drift over 4 months, but the relative share of `whistle_type` subtypes recorded shifts over calendar dates; pooling subtypes into one session median therefore mixes changing proportions of distinct contours, creating apparent drift in `SW_Luna` and `SW_Yosefa`.
- **No-turnover / genuine multi-subtype drift rival:** Subtype shares do not drift systematically with calendar date, and/or controlling for subtype composition leaves H8's pooled drift intact (suggesting pooled significance came from higher session/whistle statistical power across multiple subtypes rather than subtype turnover).

### Design and Exact Rules (Part B)

- **Data & contour pipeline (exact H8 replication):** OpenWhistle S01 classification-unbalanced (`labels.csv`, `f0.csv`), all 6 tested signature types (`SW_Luna`, `SW_Neo`, `SW_Nikita`, `SW_Nana`, `SW_Yosefa`, `SW_Dana`; `SW_Shy` reported descriptively if `>= 5` qualifying sessions).
  - Exact H8 contour rule: `f0_conf >= 0.1` (fixed on `train` in H8; verified unchanged here), `>= 8` kept frames (else abstain), linearly interpolated onto 32 semitone points (`12 * log2(hz / 1000)`), banded DTW (`band = 3`, mean absolute semitone difference along minimum-cost path).
  - Qualifying sessions (exact H8 pooled set): sessions with `>= 3` kept whistles of that signature type (point-wise median contour across kept whistles in that session). Sensitivity check also computes subtype-mix turnover on ALL whistles of the type before `f0` abstention (`>= 3` whistles/session).
  - Cross-day pairs: all session pairs `(s, s')` with `|day_s - day_{s'}| > 0`.
- **Test B1 — Subtype-Mix Turnover with Session Date:**
  - For each qualifying session `s` of type `T`, compute its empirical `whistle_type` probability vector `p_s` over all subtypes observed in `T`.
  - **Primary statistic (`rho_JSD`):** Spearman correlation between cross-day gap `|day_s - day_{s'}|` and pairwise **Jensen-Shannon divergence** `JSD(p_s, p_{s'})` (base 2, range `[0, 1]`).
  - **Null:** 2,000 session-date permutations (re-evaluating over cross-day pairs after each shuffle, one-sided `p_JSD`, matching H8) plus whole-day-block permutation sensitivity (`p_JSD_day`).
  - **Companion per-subtype trends:** For every subtype `k` of type `T` with `>= 10` kept whistles across qualifying sessions, compute Spearman `rho(session_day, p_s(k))` and two-sided 2,000-date-permutation `p`, plus the permutation-adjusted `max |rho|` across subtypes of type `T` and a descriptive month-by-month subtype-share table (with Pearson chi-square across months noted as descriptive only due to within-session clustering).
- **Test B2 — Subtype-Controlled Re-analysis of H8's Pooled Drift:**
  For each of the 6 signature types, replicate H8's pooled `rho_pooled(day_gap, DTW)` and compute three subtype-controlled checks (all evaluated with 2,000 session-date permutations):
  1. **B2a — Subtype-matched session pairs (`JSD <= 0.10`):** Recompute Spearman `rho(day_gap, DTW)` restricting to cross-day pairs with `JSD(p_s, p_{s'}) <= 0.10` (sensitivity: `JSD == 0` exact match and `JSD <= 0.25`), with 2,000 date permutations re-evaluated on the same pair subset (same-day dropped after shuffle).
  2. **B2b — Partial Spearman correlation `rho_partial(day_gap, DTW | JSD)`:** Over all cross-day pooled session pairs, correlate OLS residuals of `rank(day_gap)` on `rank(JSD)` against OLS residuals of `rank(DTW)` on `rank(JSD)`, evaluated against 2,000 session-date permutations (where `day_gap` is recomputed from shuffled dates and `JSD`/`DTW` remain fixed). Also report `rho(JSD, DTW)` to verify whether subtype-mix difference predicts pooled contour distance.
  3. **B2c — Within-subtype stratified meta-drift:** For every subtype `k` of type `T` having `>= 5` qualifying sessions (`>= 3` kept whistles of subtype `k` in that session) on `>= 2` distinct days, compute H8's exact within-subtype session-median DTW matrix and cross-day `(day_gap, DTW)` pairs. Combine across all qualifying subtypes of type `T` via the pair-count-weighted mean of subtype Spearman `rho_k` (`rho_strat`), evaluated against 2,000 **joint session-date permutations** (permuting session dates consistently across all sessions of type `T` so shared sessions stay synchronized across subtypes!). Also report individual subtype `rho_k` and `p_k`.

### Pre-Registered Verdict Rules (Part B)

Evaluating specifically whether subtype-mix turnover accounts for H8's pooled drift in `SW_Luna` and `SW_Yosefa` (the two types with `p < 0.05` in H8's pooled secondary):

- **Supported** (subtype-mix turnover accounts for H8's pooled drift) if BOTH hold:
  1. `rho_JSD > 0` with `p_JSD < 0.05` in **both** `SW_Luna` and `SW_Yosefa`; AND
  2. Controlling for subtype mix removes significance (`p >= 0.05`) OR reduces `rho` by `>= 50%` relative to `rho_pooled` in **both** `SW_Luna` and `SW_Yosefa` under **both** B2b (`rho_partial | JSD`) and B2c (`rho_strat`).
- **Refuted** (subtype-mix turnover does NOT account for H8's pooled drift) if in **at least one** of `{SW_Luna, SW_Yosefa}`:
  - `p_JSD >= 0.05` AND `rho_partial | JSD` remains positive with `p < 0.05` and retains `> 50%` of `rho_pooled`; OR
  - `rho_strat` (within-subtype stratified drift across all qualifying subtypes) is positive with `p < 0.05` in **both** `SW_Luna` and `SW_Yosefa`.
- **Inconclusive** otherwise (for example, subtype turnover explains one of the two types cleanly but not the other, or attenuates pooled drift partially without eliminating it).

---

## Verification, Determinism & Limits Stated Up Front

- **Integrity & Determinism:** Script verifies exact SHA-256 checksums of `labels.csv` and `f0.csv`, pins single-threaded BLAS/OpenMP and fixed seeds, and must produce byte-identical stdout (excluding runtime) across two consecutive runs.
- **Independent plain-loop verification:** The script includes a self-contained plain-Python-loop verification (independent of pandas/vectorized masking and JSD code) that re-checks: (1) Fit/Feb/Mar clip and session counts, (2) a deterministic spot-check of masked STFT bin counts and unmasked medians on 10 clips, and (3) pairwise JSD and cross-day pair counts on a type's qualifying sessions, asserting exact agreement within `1e-10`.
- **Limits stated up front:**
  - OpenWhistle clips are cut tightly to each whistle (no pre-/post-whistle silence), and `sr = 44,100 Hz` (Nyquist `22.05 kHz`) precludes an ultrasonic `> 22 kHz` band.
  - Even with `±1.5 kHz` masking around `1x/2x/3x f0`, untracked overlapping whistles, 4th+ harmonics, broadband burst pulses, or low-confidence (`f0_conf < 0.1`) whistle segments can still leave dolphin energy inside unmasked `3–22 kHz` bins; that is why the width sweep, filled-span mask, `p25` ambient floor, mask-occupancy-only diagnostic, and `19–22 kHz` upper-edge check are pre-registered together.
  - All recordings come from one pool (Dolphin Reef, Eilat) and four months (`2019-11-13` to `2020-03-12`); a later-year or independent-recorder transfer test remains open for both `T01` and `NEW-signature-drift`.
  - Labels are expert-assigned signature *types* (`SW_Dana` and `SW_Shy` are named for animals outside the five-dolphin pod described in S01), not localized callers.
