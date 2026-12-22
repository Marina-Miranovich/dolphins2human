# H16 plan (T02): omnibus multi-scale cross-type voice dependence and shadow-bout control on OpenWhistle

Written 2026-12-22, Stage 4 (REPLY), track [T02](../theories/current/whistle-replies.md), before inspecting or scoring any `S01` `validation` or `test` session outcomes. Adapts the omnibus multi-scale displaced-twin and shadow-rhythm methodology of `whales2human` T-1027 ([S10](../SOURCES.md#s10)) to OpenWhistle's seven signature whistle types ([S01](../SOURCES.md#s01)).

## Question

Taken across all seven signature whistle types (`SW_*`) and multiple lag scales simultaneously, how much cross-type timing and acoustic-mark dependence exists in held-out OpenWhistle sessions beyond each signature type's exact own-bout rhythm and near-simultaneous (`< 0.5 s`) onsets — and how much of the observed multi-scale lag-ratio curve is merely a mechanical shadow of shared bouts, pipeline dead-time, or occasional co-starts propagating through each type's own empirical bout cycle?

## Data and already-seen disclosure

- **Input:** OpenWhistle classification (unbalanced) export, revision `1026daf811` ([S01](../SOURCES.md#s01)):
  - `labels.csv`, SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`
  - `f0.csv`, SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`
- **Already seen before this commit:**
  - Published summary tables from prior repository experiments on S01 (H4o overlap avoidance, H6 next-caller transitions on `validation`/`test`, H10 pair timing on `Neo<->Dana` and `Nana<->Yosefa`). Because earlier T02 experiments used S01 `validation` and `test` for next-caller identity, H16 tests a new multi-scale omnibus scorer fit strictly on `S01 train`, paired with explicit pair and overlap ablations removing H6/H10's carrying pairs and double-labeled boxes.
  - **`S01 train` only (145 sessions, 5,338 `SW_*` whistles)** was inspected prior to this commit to set session qualification thresholds, verify `f0.csv` coverage (5,290 of 5,338 have `>= 3` frames at `f0_conf >= 0.1`), check own-type inter-onset intervals (median `2.40 s`, IQR `1.13–7.57 s`, median duration `0.84 s`), run 5-fold day-grouped cross-validation inside `train`, and calibrate synthetic worlds.
  - **Key pre-plan finding on `S01 train`:** across all 5,848 labeled `train` whistles, **zero** whistle pairs (same-type or cross-type) have `|onset_j - onset_i| < 0.4000 s` (minimum same-type `dt = 0.4000 s`, minimum cross-type `dt = 0.4009 s`). OpenWhistle's annotation/detection pipeline imposes a hard `0.400 s` inter-onset dead-time, which directly explains a massive `< 0.5 s` co-onset deficit relative to displaced twins and creates a potential mechanical shadow under short-scale displacements.
  - **`S01 validation` and `S01 test` were NOT read, counted for eligibility, or scored prior to this commit.**

## Unit, qualification, and abstention

- **Signature types:** all seven `SW_*` types (`SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Shy`, `SW_Yosefa`). Non-signature types (`NSW_1`, `NSW_2`, `NSW_3`) are excluded.
- **Qualifying session:** a session containing **at least 2 `SW_*` types each with at least 3 whistles**. Inside every qualifying session, **all `SW_*` whistles** (including rare types with 1–2 whistles in that session) are retained so rare-type exchanges are not truncated. On `S01 train`, 116 of 145 sessions across 56 days qualify (5,079 of 5,338 `SW_*` whistles).
- **Split:** fit strictly on qualifying `S01 train` sessions; score **once** on qualifying `S01 validation + test` pooled (116 total raw sessions across both held-out splits).
- **Units of uncertainty:** sessions (primary) and recording days (parsed from `Exp_DD_Mon_YYYY_...`, since sessions on the same day share conditions).
- **Abstention:** abstain if fewer than 30 held-out sessions or fewer than 10 held-out days qualify.

## Two twin families (preserving exact own-bout rhythm)

For each qualifying session, generate `M = 99` displaced twins per twin family (fixed seed `20261222`):

- Each active signature type `k` in the session keeps its exact sequence of inter-onset intervals, whistle durations, `f0` pitch summaries, and `snr_db` values, shifted as one rigid block modulo `recording_duration`:
  - `new_onset = (onset + delta_k) % recording_duration`
  - `new_offset = new_onset + duration`
- **Pairwise-separated shift sampler:** permute the `K` active types randomly. For `K = 2`, anchor type 0 at `0` and shift type 1 by `±Uniform(L, U)`. For `K >= 3`, draw `K` ordered shifts with minimum pairwise separation `>= L` over `[0, max(U, (K - 1) * L + 0.5 * (U - L))]` (anchored to `0` at index 0), preventing random shift collisions between types.
- **Wide twins (`±5–60 s`, `L = 5.0`, `U = 60.0`):** breaks second-scale coordination while preserving minute-scale co-activity and each type's exact own-bout timing.
- **Tight twins (`±0.5–2.5 s`, `L = 0.5`, `U = 2.5`):** preserves shared ~15–30 s bouts and slow acoustic-condition drift, testing fine-scale coordination or avoidance beyond short bouts.

## Feature families (15 features per session)

All whistles within a session are sorted by `(onset, offset, index)`. Cross-type pairs are pairs `(i, j)` with `i < j` and `type_i != type_j`, lag `dt = onset_j - onset_i >= 0`, and end-to-start gap `gap = onset_j - offset_i`.

1. **Positive control (1 feature, excluded from Primary):**
   - `co_0_0.5`: unordered cross-type pairs with `0 <= dt < 0.5 s`.
2. **Primary timing features (10 features, excluding `< 0.5 s` co-onsets):**
   - 5 onset-to-onset lag bins: `0.5–1`, `1–2`, `2–4`, `4–8`, `8–16 s` (half-open `[lo, hi)`).
   - 5 end-to-start lag bins, restricted to pairs with `dt >= 0.5 s` so `< 0.5 s` co-onsets do not leak into the primary score: `< 0` (tail overlap), `0–0.5`, `0.5–1`, `1–2`, `2–4 s`.
   - *(Unrestricted `e2s < 0` across all `dt >= 0` is additionally printed in the descriptive lag-ratio table.)*
3. **Acoustic mark features alone (4 features, over nearby cross-type pairs with `0 <= dt < 2.0 s`):**
   - `m_dur`: mean `|log(duration_j) - log(duration_i)|`
   - `m_pitch`: mean `|log(median_f0_j) - log(median_f0_i)|` using `f0.csv` frames with `f0_conf >= 0.1` and `f0_hz > 0` (`>= 3` valid frames required per whistle)
   - `m_range`: mean `|range_oct_j - range_oct_i|`, where `range_oct = log2(q90_f0 / q10_f0)`
   - `m_snr`: mean `|snr_db_j - snr_db_i|` (finite values only)
4. **Joint Primary + Marks (14 features):** Primary timing (10) plus Acoustic marks (4).

## Standardization, frozen omnibus scorer, and uncertainty

- Within each session and twin family, feature `f` is z-scored against its 99 twins using a floored standard deviation `sd_eff = sqrt(var_twin + floor_f^2)` (`floor = 0.5` for count features, `0.05` for `m_dur`, `m_pitch`, `m_range`, and `0.5 dB` for `m_snr`), clipped to `[-6, +6]`. If a mark feature is undefined in the real session or in fewer than 5 of 99 twins, its z-score is set to `0.0`.
- **Scorer:** for each feature family and twin family, fit an L2-regularized logistic discriminant (`alpha = 4.0`, equivalent to `C = 0.25`, `fit_intercept = False`) strictly on qualifying `S01 train` sessions (`z_real` labeled `1` with weight `1`, `z_twins` labeled `0` with weight `1/99`), then normalize weights to unit L2 norm (`||w||_2 = 1`).
- Held-out session score: `S(s) = w^T z_real(s)`. Because `fit_intercept = False` and twin z-vectors are zero-centered by construction, `E[S(s)] = 0` under the null.
- On held-out `validation + test` pooled, report for each feature family and twin family:
  - Fraction of held-out sessions scoring `> 0`, mean score, 95% **session-level bootstrap CI** (5,000 draws), 95% **day-level cluster bootstrap CI** (5,000 draws resampling days), one-sided **session sign-flip p-value** (10,000 flips), one-sided **day-level mean sign-flip p-value** (10,000 flips), and **leave-one-session-out** min/max mean score.
  - Full pooled lag-ratio profile (`real / wide-twin mean` and `real / tight-twin mean`) across every bin.

## Pre-registered verdict rules

Primary target: **Primary timing (10 features, excluding `< 0.5 s` co-onsets)** on held-out `validation + test` pooled.

- **`supported`** if ALL of the following hold:
  1. Under **Wide twins (`±5–60 s`)**: held-out session fraction positive `>= 0.60`, session sign-flip `p < 0.01`, day-level cluster bootstrap 95% CI lower bound `> 0`, and day-level sign-flip `p < 0.01`.
  2. Under **Tight twins (`±0.5–2.5 s`)**: held-out session fraction positive `>= 0.60`, session sign-flip `p < 0.01`, day-level cluster bootstrap 95% CI lower bound `> 0`, and day-level sign-flip `p < 0.01`.
  3. Leave-one-session-out minimum held-out mean score remains `> 0` under both Wide and Tight twins.
- **`refuted`** if Primary timing under Tight twins has held-out mean score `<= 0`, OR both session-level sign-flip `p >= 0.05` and day-level sign-flip `p >= 0.05`.
- **`inconclusive`** otherwise (including if Primary timing passes Wide twins only — not separable from shared short bouts — or fails the day-level or session-fraction bar).

**Pre-registered secondary readings (reported beside verdict):**
- **Marks-only:** adds fine-scale acoustic-mark dependence beyond timing only if Marks-only under Tight twins achieves session sign-flip `p < 0.05` AND day-level bootstrap 95% CI lower bound `> 0`.
- **Pair and box-overlap ablations** (scored with the same frozen train weights AND with train weights refit on the ablated train set):
  1. Dropping `SW_Neo <-> SW_Dana` and `SW_Nana <-> SW_Yosefa` pairs.
  2. Dropping heavily overlapping cross-type pairs (`>= 50%` of the shorter box's duration, removing likely double-labeled single contours).
  3. Dropping both simultaneously.

## Mandatory synthetic calibration and shadow-bout rivals

1. **Planted-world calibration** (built from `S01 train` empirical session rhythms, split 50/50 into fit and score halves, scored under Wide and Tight twins at `p < 0.05`):
   - `nothing_planted` (20 worlds): independent circular shifts over `[0, T)`.
   - `shared_30s_bouts` (10 worlds): independent shifts in `[-15, 15] s` preserving shared ~30 s bouts with no fine alignment.
   - `reply_10pct`, `reply_20pct`, `reply_40pct` (10 worlds each): fully displaced types plus 10%, 20%, or 40% of the busiest type's whistles followed `0.5–1.5 s` after offset by a whistle of the second-busiest type.
2. **Synthetic shadow-bout rivals** (10 replicates each, generated from held-out session rhythms and compared bin-by-bin against the real held-out lag-ratio profile AND scored by the frozen Primary timing scorer):
   - `shadow_shared_30s`: shared ~30 s bouts (`±15 s` independent shifts) + exact empirical own-bout rhythms (no dead-time, no fine alignment).
   - `shadow_deadtime_0.4s`: shared ~30 s bouts + exact empirical own-bout rhythms + greedy `0.400 s` chronological inter-onset dead-time censoring (tests how much of the `< 0.5 s` hole and `0.5–2 s` tight-twin peak is a mechanical shadow of OpenWhistle's `0.400 s` pipeline dead-time).
   - `shadow_phase_reset_0.4s` (reset rates `r = 0.20` and `r = 0.40`): shared ~30 s bouts + occasional bout phase-resets (a type's bout onset snaps within `±0.5 s` of another type's whistle and then keeps its exact empirical own-bout intervals) + `0.400 s` dead-time censoring.

## Strongest competing explanations and limits stated up front

1. **Pipeline `0.400 s` dead-time + clean-clip selection:** OpenWhistle labels clean single-whistle boxes with zero onset pairs under `0.400 s`. Selective omission of heavily overlapping whistles (`gap < 0`, up to ~0.8–1.0 s) can suppress `< 1 s` pairs and artificially inflate `1–2 s` ratios under tight displacements.
2. **Shared sub-10 s social bursts:** Tight twins (`±0.5–2.5 s`) absorb ~15–30 s bouts, but very short 3–5 s bursts where multiple dolphins vocalize simultaneously without responding to each other could still elevate `1–4 s` lags relative to `±5–60 s` twins.
3. **Label identity is not caller identity, and missing labels are not silence:** `SW_*` labels are contour types on one hydrophone, not localized callers; gaps between labeled whistles may contain unlabeled whistles.
4. **No progress-bar movement:** A timing correlation alone passes no check from Stage 4 (REPLY) onward (`assets/progress.json` stays unchanged regardless of verdict).
