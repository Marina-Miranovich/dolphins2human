# H21 plan: OpenWhistle `f0.csv` raw-audio tracker audit and 42-pair reply-opportunity power ceiling

Track: `NEW-tracker-and-power-audit` (Stage 2/4 audit across T01, T02 and T04).
Method provenance: adapts `whales2human`'s raw-audio vs dataset tracker audit (`audio-ipi.md`) and listener opportunity census / MDRR power ceiling (`T-978`, `listener-ceiling.md`, [S10](../SOURCES.md#s10)) to OpenWhistle ([S01](../SOURCES.md#s01), classification unbalanced config, revision `1026daf811f1f134d98a977e0cdd1e1129692497`).

This plan is committed before running the audit on held-out `test` clips or computing the full 42-pair census and MDRR power table.

## Data already inspected before this plan

- Published OpenWhistle summary counts in [experiments/README.md](README.md) (8,354 clips across 261 sessions: 5,848 train / 145 sessions, 1,253 validation / 54 sessions, 1,253 test / 62 sessions; per-type totals).
- Published H1o, H6, H9, H10 and H11 results in [theories/current/](../theories/current/) and `experiments/h9-reading.csv`.
- Column headers and first four `train` rows of `labels.csv` and `f0.csv`, plus WAV header metadata of `train/000000.wav` (44,100 Hz mono PCM-16).
- **Not inspected:** `test` clip STFT spectrograms, `f0.csv` error rates, `f0_ok` error rates, H1o despiked roughness, split-level 42-pair opportunity attrition funnels, session/day concentration shares, or MDRR power ceilings.

## Input integrity

The script verifies exact SHA-256 digests before computing any number:
- `labels.csv`: `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`
- `f0.csv`: `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`

---

## Part A: OpenWhistle `f0.csv` raw-audio tracker error audit

### Question and unit

How often do OpenWhistle's `f0.csv` pitch tracks (kept at the standard `f0_conf >= 0.1` and `f0_hz > 0` rule used in H5, H7, H8, H1o and H3o) lock onto harmonics/subharmonics, fall into the noise floor or 3–5 kHz band, or produce isolated jump spikes when checked against an independent raw-audio whitened STFT? Does OpenWhistle's `f0_ok` flag catch these failures, and does despiking isolated jumps restore real/null contour smoothness balance in H1o (T04)?

- **Units:** (1) kept `f0.csv` frame (`f0_conf >= 0.1` and `f0_hz > 0`), (2) clip (whistle), (3) whistle type (all 10 types: 7 `SW_*` and 3 `NSW_*`), and (4) `snr_db` quartile.
- **Scope:**
  - **Primary audit set:** all 1,253 held-out `test` clips (`split == "test"`).
  - **Cross-reference set:** all 210 clips sampled in H9 (`experiments/h9-reading.csv`, spanning train, validation and test), cross-referenced against Reader 1 hand codes (`core_match`: `yes`, `partly`, `no`, `unreadable`) and H9's independent whitened spectral-peak contour.

### Independent raw-audio whitened STFT (3–22 kHz)

For each WAV clip (mono float64, sample rate `sr`, nominal 44,100 Hz):
1. Compute STFT with `scipy.signal.stft(x, fs=sr, window="hann", nperseg=1024, noverlap=1024 - 220, boundary="zeros", padded=True)` (~23.2 ms window, ~4.99 ms hop matching `f0.csv`'s 5 ms step, ~43.1 Hz frequency bins, frame centers covering `[0, duration]`).
2. Restrict to `3,000 Hz <= f <= 22,000 Hz` and convert power to dB: `P_raw = 10 * log10(|Z|^2 + 1e-12)`.
3. **Spectral whitening along the frequency axis** (removes broadband spectral tilt and steady broadband 3–5 kHz noise shelves without cancelling flat tonal whistles inside tight clips): for each frame `t`, subtract a 47-bin (~2.02 kHz) running median across frequency (`scipy.ndimage.median_filter(P_raw, size=(47, 1), mode="nearest")`), yielding `P_white(f, t)`. Define whitened prominence above frame median:
   `S_w(f, t) = P_white(f, t) - median_f(P_white[:, t])` (dB).
4. Align each kept `f0.csv` frame timestamp `f0_time` to the nearest STFT frame `t_idx = argmin_t |t_stft - f0_time|`.
5. For any target frequency `f_target`, measure its local peak prominence inside tolerance `tol(f) = max(150.0, 0.03 * f)` Hz:
   `peak_at(f_target, t) = max_{|f - f_target| <= tol(f_target)} S_w(f, t)` (NaN if `f_target` is outside `[3000, 22000]` Hz).

### Threshold-locked error definitions

On every kept frame (`f0_conf >= 0.1` and `f0_hz > 0`):
1. **`2x` harmonic lock:** `f0_hz / 2 >= 3000 Hz`, `peak_at(f0_hz / 2, t) >= 6.0 dB`, and `peak_at(f0_hz / 2, t) >= peak_at(f0_hz, t) + 3.0 dB` (when `f0_hz` is within 3–22 kHz; if `f0_hz > 22000 Hz`, treated as out-of-band harmonic if `peak_at(f0_hz / 2, t) >= 6.0 dB`).
2. **`0.5x` subharmonic lock:** `2 * f0_hz <= 22000 Hz`, `peak_at(2 * f0_hz, t) >= 6.0 dB`, and `peak_at(2 * f0_hz, t) >= peak_at(f0_hz, t) + 3.0 dB` (when `f0_hz >= 3000 Hz`).
   - Combined `octave_lock` = `harmonic_2x` OR `subharmonic_05x`.
3. **Low-SNR / noise-floor lock:**
   - `low_snr_bin`: `f0_hz` inside 3–22 kHz with `peak_at(f0_hz, t) < 6.0 dB` (or `f0_hz` outside `[3000, 22000]` Hz).
   - `low_band_3_5khz_lock`: `f0_hz <= 5000 Hz` while a stronger tonal peak exists above 5.5 kHz (`max_{f > 5500} S_w(f, t) >= 8.0 dB` and `>= peak_at(f0_hz, t) + 3.0 dB`).
   - Combined `noise_floor_lock` = `low_snr_bin` OR `low_band_3_5khz_lock`.
4. **Pitch jump discontinuities and isolated spike jumps** (on the ordered kept frames `(t_k, f_k)` of each clip, `k = 0 .. K-1`):
   - Frame-to-frame step in semitones: `d_k = 12 * log2(f_{k+1} / f_k)`.
   - `large_jump`: `|d_k| > 5.0` semitones.
   - `isolated_spike_1f`: frame `k` (`1 <= k <= K-2`) with `|12 * log2(f_k / f_{k-1})| > 5.0` st and `|12 * log2(f_{k+1} / f_{k-1})| <= 3.0` st.
   - `isolated_spike_2f`: frames `k, k+1` (`1 <= k <= K-3`) not already 1-frame spikes where `|12 * log2(f_k / f_{k-1})| > 5.0` st, `|12 * log2(f_{k+1} / f_{k-1})| > 5.0` st, and `|12 * log2(f_{k+2} / f_{k-1})| <= 3.0` st.
   - Combined `isolated_spike`: union of `isolated_spike_1f` and `isolated_spike_2f` frames.
5. **Clip-boundary mismatch** (over all STFT frames of the clip):
   - A frame has strong tonal energy if `S_best(t) = max_{3-22 kHz} S_w(f, t) >= 8.0 dB`.
   - `empty_frame_share`: fraction of STFT frames with `S_best(t) < 8.0 dB`; clip flagged `loose_box` if `empty_frame_share >= 0.40`.
   - `start_cutoff` / `end_cutoff`: `S_best(t) >= 8.0 dB` in any STFT frame within the first 15 ms (`t <= 0.015 s`) or last 15 ms (`t >= duration - 0.015 s`), respectively.

### Clip-level error flags and `f0_ok` audit

Among clips with `>= 2` kept frames:
- **`any_tracker_error`** (primary clip error flag): clip has (`octave_lock_share >= 0.10` and `>= 2` octave-lock frames) OR (`noise_floor_lock_share >= 0.25` and `>= 3` noise-floor frames) OR (`>= 1` isolated spike frame) OR (`>= 2` large jumps `> 5 st`).
- **`severe_tracker_error`** (secondary): clip has (`octave_lock_share >= 0.20` and `>= 3` frames) OR (`noise_floor_lock_share >= 0.50` and `>= 5` frames) OR (`>= 3` large jumps `> 5 st`).
- **`f0_ok` audit:** Treat `f0_ok == False` as OpenWhistle's error flag. Report confusion matrix, sensitivity (`P(f0_ok=False | error)`), specificity (`P(f0_ok=True | clean)`), precision, and false-negative rate against both `any_tracker_error` and `severe_tracker_error` (and also including abstaining clips `< 2` kept frames), plus counts by `f0_bad_reason`.
- **Breakdowns:** Report all frame-level and clip-level rates by all 10 whistle types (`SW_*` + `NSW_*`) and by `snr_db` quartile (test quartiles).
- **10 worst failure clips:** Rank `test` clips with `>= 5` kept frames deterministically by `severity = max_abs_jump_st + 50.0 * (octave_lock_share + noise_floor_lock_share)`, tie-broken by `index`, and print clip `index`, `label_name`, session `name`, `snr_db`, `f0_ok`, kept frames, error rates, and exact largest Hz jump (`f_before -> f_spike -> f_after`).

### Downstream H1o (T04) despiking & roughness check

Import `h1_contour_parts` (`parts`, `tokens`, `tercile_edges`, `top_coverage`, `cond_entropy`, `smoothness`, `synthetic`, `DEADBAND`, `STEP`, `MIN_DURATION`, `MIN_POINTS`, `REPLICATES`, `SEED`) and `contour_summary.resample` unchanged. Compare three fixed pipelines (bin edges always fit on `train` using the same preprocessing rule, `test` scored once with seed `20261221` and 20 synthetic null replicates):
1. **Raw H1o (baseline):** `f0_conf >= 0.1` and `f0_hz > 0`, 10 ms resample (reproducing H1o).
2. **Despiked H1o (primary check):** remove `isolated_spike` frames (`> 5 st` returning within 2 frames) before 10 ms linear resampling.
3. **Despiked + SNR-cleaned H1o (exploratory diagnostic):** additionally remove `low_snr_bin` frames (`peak_at(f0, t) < 6.0 dB` from raw audio STFT) before 10 ms resampling.

For each pipeline, report real vs synthetic-null range for: `mean |df/dt|` (Hz/s), `median |2nd diff|` (Hz per 10 ms²), `mean turns`, `top-10 coverage`, and `next-token conditional entropy (bits)`.

### Competing explanations (Part A)

- **Harmonic/subharmonic ambiguity:** real dolphin whistles can have a strong second harmonic; a peak at `f0/2` or `2*f0` could reflect genuine harmonic energy vs fundamental attenuation due to hydrophone/propagation geometry rather than pure algorithmic failure, though a pitch tracker that jumps between fundamental and harmonic still corrupts contour derivatives.
- **Overlapping whistles:** a second simultaneous whistle in the same clip can create a stronger peak above 5.5 kHz or at `2*f0`, causing our single-peak STFT check to flag the target whistle's `f0` even if `f0.csv` tracked the target. Cross-referencing against H9's hand-coded notes (which explicitly mark overlapping whistles) bounds this rival explanation.

---

## Part B: 42-pair reply-opportunity census & 80%-power MDRR ceiling

### Question and unit

After removing double-labeled overlapping boxes, enforcing a causal `0.400 s` inter-onset dead-time, and conditioning on sessions where the listener type is active, how many clean cue–listener opportunities remain for each of the 42 ordered signature pairs `A -> B` (`A != B`) plus `SW -> NSW_1` and `NSW_1 -> SW` across OpenWhistle's published splits? How concentrated are they in single sessions and days, and what is the exact minimum detectable risk ratio (MDRR) at 80% power (`alpha = 0.05`) on held-out `validation + test` (116 sessions)?

- **Units:** cue whistle opportunity (`A`), session (`name`), calendar day (parsed from `name` via H9's `session_date`), and ordered type pair (`A -> B`).
- **Splits reported:** `train` (145 sessions), `validation` (54 sessions), `test` (62 sessions), and `validation + test` pooled (116 sessions; held-out power evaluation split).

### Exact attrition funnel (deterministic, strictly causal at cue onset)

Sort all rows of `labels.csv` stably by `(name, onset, offset, index)`.
- **Step 0 (`Total A`):** all labeled whistles of cue type `A` in the split.
- **Step 1 (`Multi-type sess`):** cues from Step 0 in sessions having `>= 2` distinct labeled types (across all 10 types).
- **Step 2 (`No >=50% box-overlap`):** identify all cross-type double-labeled box pairs within each session (`label_name[i] != label_name[j]` and `min(off_i, off_j) - max(on_i, on_j) >= 0.5 * min(off_i - on_i, off_j - on_j)`, matching H10's exact definition). Exclude every whistle participating in at least one such cross-type `>= 50%` overlap pair from both the cue pool and the clean listener reply pool.
- **Step 3 (`0.400 s dead-time`):** enforce a causal `0.400 s` inter-onset dead-time across surviving whistles within each session: iterate in `(onset, offset, index)` order and retain a cue whistle `A` only if its onset is at least `0.400 s` after the immediately preceding retained whistle onset of any type in that session (`onset_A - prev_onset >= 0.400 s`, always keeping the first surviving whistle of the session). Because this uses only past/simultaneous onsets, it never conditions cue eligibility on future listener whistles.
- **Step 4 (`B active in session`, primary clean opportunities `N_opp`):** cues from Step 3 whose session contains at least 1 clean (Step-2 surviving) whistle of listener type `B`.
- **Step 5 (`B active ±60 s`, active-stretch sensitivity):** cues from Step 4 with at least 1 clean whistle of type `B` having `|onset_B - onset_A| <= 60.0 s` (reported alongside Step 4; not used as the primary MDRR denominator so cue eligibility does not look forward into future `B` bursts).

For the two aggregate boundary pairs:
- `SW -> NSW_1`: cue type `A` = any `SW_*` whistle, listener type `B` = `NSW_1`.
- `NSW_1 -> SW`: cue type `A` = `NSW_1`, listener type `B` = any `SW_*` whistle.

### Concentration metrics

For every pair on `validation + test` pooled (Step 4 clean opportunities):
- Qualifying sessions (`n_sess`) and qualifying calendar days (`n_days`).
- `top1_sess_share`: share of `N_opp` from the single busiest qualifying session.
- `top1_day_share`: share of `N_opp` from the single busiest calendar day.
- `eff_sess`: inverse Herfindahl effective session count `1 / sum_s (n_s / N_opp)^2`.

### 80%-power Minimum Detectable Risk Ratio (MDRR) on `validation + test`

Evaluated for every pair at two windows: **`W = 2.0 s` (primary, matching H6/H10)** and **`W = 5.0 s` (secondary)**:
1. **Clean reply event:** given a clean cue `A` at `[onset_A, offset_A]` in a session of length `R = recording_duration`, a reply occurs if at least one clean `B` onset falls in `(onset_A + 0.400, min(offset_A + W, R)]` (enforcing the `0.400 s` inter-onset dead-time inside the reply window as well; cue windows do not wrap around `R`).
2. **Circular time-shift null (`N_NULL = 2,000` draws):** per qualifying session, draw independent circular shifts `s ~ Uniform(0, R)`, shift all clean `B` onsets modulo `R`, and sum cue hits across qualifying sessions to obtain `Y_null[1..2000]`.
   - Baseline expected hits `mu_0 = mean(Y_null)` and per-opportunity baseline rate `p_0 = mu_0 / N_opp`.
   - Exact one-sided `alpha <= 0.05` critical threshold: `k_crit = min {k >= 1 : mean(Y_null >= k) <= 0.05}`.
3. **Planted reply probability simulation (`N_BG = 1,000` independent circular-shift background draws):**
   - Draw an independent set of 1,000 circular-shift background realizations `Y_bg[1..1000]` (preserving exact empirical bout overdispersion of both `A` and `B`).
   - Under true Risk Ratio `RR >= 1.0`, target per-opportunity hit probability is `p_1 = min(1.0, RR * p_0)`. Each un-hit opportunity (`N_opp - Y_bg[m]`) receives an independent planted reply with probability `q(RR) = (p_1 - p_0) / (1 - p_0)` (so exact marginal hit probability is `p_0 + (1 - p_0) * q = RR * p_0`).
   - Exact Rao-Blackwellized power at `RR`:
     `Power(RR) = (1 / N_BG) * sum_{m=1}^{N_BG} P(Binomial(N_opp - Y_bg[m], q(RR)) >= max(0, k_crit - Y_bg[m]))`.
   - Find `MDRR` via 40 iterations of bisection on `[1.0, 1.0 / p_0]` such that `Power(MDRR) = 0.80` (tolerance `< 1e-4`). If `N_opp == 0`, `mu_0 == 0`, or `Power(1 / p_0) < 0.80`, `MDRR = inf`.
   - Independently validate the Rao-Blackwellized power formula against direct coin-flip Monte Carlo simulation inside the script on the top pair (must agree within `<= 0.03` in power).
4. **Pre-registered power classification (held-out `validation + test`):**
   - **Adequately powered:** `n_sess >= 10` AND `MDRR <= 2.0`.
   - **Moderately powered:** `n_sess >= 10` AND `2.0 < MDRR <= 3.5`.
   - **Underpowered:** `n_sess < 10` OR `MDRR > 3.5` (including `inf`).

### Competing explanations (Part B)

- **Non-exhaustive annotation coverage:** as H11 showed, 77 of 261 sessions stop labeling before half the recording. Non-exhaustive labeling both reduces apparent `N_opp` and concentrates `A` and `B` into annotated stretches, inflating `p_0` under circular shifts relative to true uniform silence while still leaving unannotated replies unseen.
- **Whole-session circular shift vs local-bout shift:** whole-session shifts preserve each type's bout structure but break shared minute-scale co-activity; therefore `MDRR` computed against whole-session shifts is an **optimistic lower bound** (best-case power ceiling) compared with a stricter local-shift null (`±5–60 s`). Any pair declared underpowered here is a fortiori underpowered under stricter local-bout controls.

---

## Independent verification and determinism

- Fixed master seed `20261222` (deterministic per-pair RNG streams).
- Two full runs must produce byte-for-byte identical tables (excluding elapsed runtime).
- Independent plain-loop verification built into the script:
  - Part A: independently recount total `test` clips, per-type clip counts, `f0_ok == False` counts, and H9 clip merge counts using plain Python loops reading raw CSV rows.
  - Part B: independently recount the entire attrition funnel (Steps 0–4) for all 44 pairs across `validation + test` using plain Python loops (no pandas groupby/vectorized filtering) and assert exact integer equality on every single cell.

## Pre-registered verdict criteria

- **Condition A1 (tracker error prevalence):** clip-level `any_tracker_error` rate among `test` clips with `>= 2` kept frames is `>= 0.10`.
- **Condition A2 (`f0_ok` blind spot):** `f0_ok` sensitivity against `any_tracker_error` on `test` is `< 0.50`.
- **Condition B1 (pairwise power ceiling):** fewer than half (`< 21` of `42`) of ordered signature pairs are adequately powered (`n_sess >= 10` and `MDRR <= 2.0`) on held-out `validation + test` at `W = 2.0 s`.
- **Verdict:**
  - `correction`: if despiking isolated `> 5 st` jumps in Part A flips H1o's primary `test` verdict from `refuted` (`wrong side`) to `supported` (`beats all` on both coverage and entropy).
  - `supported`: otherwise, if `A1`, `A2` and `B1` all hold.
  - `failed`: if neither `A1` nor `B1` holds.
  - `inconclusive`: otherwise.
