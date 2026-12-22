# H15 plan (NEW-whistle-ending): online within-whistle ending forecast and cross-ocean transfer

Written 2026-12-22 before inspecting `S01 validation`, `S01 test`, or any `S02` DCLDE 2011 contour file. This adapts `whales2human`'s W01 online closing forecast and matched-peer/ceiling controls (`closing.md`), W04 rule-transfer discipline, and T-1374 segment-autocorrelation and free-ending checks ([S10](../SOURCES.md#s10)) to bottlenose dolphin pitch contours.

## Data already looked at before this plan

- **S01 OpenWhistle (`classification-unbalanced`, revision `1026daf811`):** `train` split ONLY (`5,848` clips in `145` sessions; `labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`, `f0.csv` SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`). Explored causal despiking, 20 ms resampling, per-type contour profiles, and candidate zero-ML online cues (`drop_max`, `steep_down`, `sustained_down`, `drop_below_open`, `steep_abs`, `flatten`, `reversal_down`, `accel_down`) plus T-1374 60 ms / 80 ms slope-segment correlations strictly on `S01 train`. On `S01 train` (`f0_conf >= 0.2`, `N = 5,311` kept whistles), the chosen rule (`drop_below_open >= 3.0 st`, `t_min = 120 ms`, `Delta = 120 ms`) gave `37.3%` vs `25.6%` matched peers (`+11.7 pp`, `2,474` matched), vs `22.6%` elapsed-time hazard, equal-session `35.1%` vs `23.8%` (`+11.3 pp`), non-signature (`NSW_1` to `NSW_3`) `43.3%` vs `24.0%` (`+19.3 pp`), and short train whistles (`200–460 ms`) `59.9%` vs `52.8%` (`+7.1 pp`, vs `54.9%` hazard).
- **Previously published repository summaries:** Public clip/contour counts and median durations already printed in [experiments/README.md](README.md) (including that `S02` DCLDE 2011 bottlenose contours have shorter median durations, `0.12–0.14 s` on evaluation and `0.19–0.26 s` on development, and that `H1o` documented raw `f0.csv` tracker jumps).
- **Never inspected before this commit:** `S01 validation`, `S01 test`, and all `S02` DCLDE 2011 `.ann` files (`development` and `evaluation`).

## Hypothesis and competing explanations

- **Acoustic feature:** Causally cleaned pitch contour in semitones relative to 1 kHz (`12 * log2(f / 1000 Hz)`), resampled at `20 ms`.
- **Moment of prediction (`t*`):** The first `20 ms` grid point at or after `t_min = 120 ms` where pitch drops at least `3.0` semitones (`~15.9%` in Hz) below the whistle's own opening median pitch (`0..100 ms`).
- **Caller / listener / unit:** Single-whistle internal structure (Stage 3 · PATTERN). A hydrophone recording a whistle does not establish who heard it, and OpenWhistle labels are signature types rather than localized callers; DCLDE 2011 wild contours have no individual caller IDs. The unit of forecast is one eligible triggered whistle with at least one matched peer; the unit of independence is a recording session (`S01`) or recording file (`S02`).
- **Prediction & direction:** A whistle crossing the `3.0`-semitone drop below its opening pitch at `t*` will end within `Delta = 120 ms` (`0..120 ms` remaining) at a higher rate than matched same-session/same-file peer whistles that are still ongoing at `t*`, share similar opening pitch and early slope, and have not yet crossed the cue, and at a higher rate than the unconditional elapsed-time duration hazard at `t*`. This frozen zero-ML rule transfers unchanged from semi-natural `S01` to wild Pacific bottlenose whistles in `S02` (`evaluation`, Palmyra Atoll and Southern California Bight).

**Strongest competing explanations:**
1. *Elapsed-time duration hazard:* Longer elapsed time `t*` makes both a downward excursion and imminent termination more probable simply because whistles have a typical duration distribution. Tested by same-`t*` matched peers AND an unconditional leave-one-out elapsed-time hazard baseline.
2. *Duration ceiling / upper-tail truncation (W01 ceiling trap):* Triggers issued near the upper tail of the whistle duration distribution are nearly forced to end within `Delta`. Tested by a non-ceiling check restricting to triggers with `t* + Delta < P90_duration`.
3. *Caller-type / signature-duration confounding on `S01`:* `S01` is 91% stereotyped signature whistles from a small pod; a cue might only separate shorter falling signature types from longer rising ones. Controlled by opening-pitch and early-slope matching, same-type matched peers, the non-signature (`NSW_1..3`) subset, and cross-ocean transfer to wild `S02` whistles.
4. *Automated `f0` tracker dropout / fade-out artifact on `S01`:* A pitch tracker might drift downward right before confidence falls below threshold. Controlled by comparing trigger vs opening `f0_conf`, a strict advance-warning check (`remaining > 0 ms`), a clip-`offset` check from `labels.csv`, and transfer to human-annotated `S02` contours (no pitch tracker).
5. *Equipment / site differences on `S02`:* DCLDE 2011 warns that Palmyra and Southern California recordings use different equipment. Because the rule uses relative pitch in semitones (`f_open - f(t)`) and matches peers strictly within the same recording file, equipment gain or passband offsets cannot create within-file lift; both sites are also scored separately.

## Frozen preprocessing, eligibility, and online rule

All parameters below were fixed strictly on `S01 train`:

1. **Input extraction:**
   - `S01` (`f0.csv`): keep frames with `f0_conf >= 0.2` and `f0_hz > 0`, sorted by `(frame, f0_time)`.
   - `S02` (`.ann`, 2011 annotations read via `experiments/dclde_ann.py`): keep nodes with `freq > 0`, sorted by `time`; require at least `2` nodes and span `>= 0.200 s`; sample the continuous hand-traced polyline onto a `5 ms` (`0.005 s`) grid via `contour_summary.resample` so sparse anchor points share the same `5 ms` time base as `S01`.
2. **Strictly causal despiking and `20 ms` grid (`causal_clean_20ms`):**
   - Convert Hz to semitones re 1 kHz: `st = 12 * log2(hz / 1000.0)`.
   - Causal despike: accept sample `0`; for each subsequent sample `k`, accept if `|st[k] - last_accepted| <= 4.0 st`. Otherwise store as `pending` and accept only if the immediately following sample agrees within `2.0 st` of `pending` (rejects isolated 1-frame tracker glitches without peeking ahead).
   - **Abstention:** abstain if fewer than `5` cleaned samples remain, cleaned span `< 0.200 s`, or resampled length `< 11` bins (`< 0.200 s`).
   - Resample causally at `t_b = t_0 + b * 0.020 s` (`b = 0 .. floor(span / 0.020)`): take the median of cleaned samples in `(t_b - 0.020, t_b]` (at `t_0` for `b = 0`); if a bin has no samples, causally forward-fill the last bin value.
3. **Opening features (`0..100 ms`, bins `0..5`):**
   - `f_open = median(st[0:6])` (semitones).
   - `s_open = (st[5] - st[0]) / 0.100` (semitones / s).
4. **Online trigger & forecast:**
   - Scan `k = 6, 7, ..., n_bins - 1` (`t >= t_min = 120 ms`).
   - Trigger at the **first** bin `k*` where `f_open - st[k*] >= 3.0` semitones. If never reached, **abstain** (no forecast issued).
   - Forecast: whistle ends within `Delta = 120 ms`, i.e., `(n_bins - 1) - k* <= 6` bins (`0..120 ms` remaining).

## Controls, splits, and scoring

- **Splits:**
  - `S01 train`: rule design only (reported for reference).
  - `S01 validation`: untouched held-out session check (reported for reference).
  - `S01 test`: primary OpenWhistle held-out evaluation (scored once).
  - `S02 development` (`bottlenose`, Palmyra + SoCal): wild transfer check (reported for reference; never used for tuning).
  - `S02 evaluation` (`tursiops_truncatus-palmyra`, `tursiops_truncatus-socal`, 6 files): primary wild cross-ocean transfer evaluation (scored once, unchanged).
- **W01-style matched-peer control:** For each whistle `w` triggered at bin `k*`, find all other eligible whistles `p` in the **same session** (`S01`) or **same file** (`S02`) such that:
  1. `p` is still ongoing at `k*` (`p.n_bins - 1 >= k*`);
  2. `p` has not triggered at or before `k*` (`p.k* is None or p.k* > k*`);
  3. `|p.f_open - w.f_open| <= 4.0` semitones and `|p.s_open - w.s_open| <= 20.0` semitones/s.
  Rank peers strictly by pre-trigger distance `d = |df| + 0.2 * |ds|` (deterministic tie-break by whistle ID, never by outcome) and average the hit indicator `((p.n_bins - 1) - k* <= 6)` over up to `k = 3` nearest peers.
- **Elapsed-time duration hazard baseline:** For each matched forecast at `k*`, compute the fraction of all other eligible whistles in the same split/collection surviving to `k*` (`n_bins - 1 >= k*`) that end within `Delta = 120 ms` of `k*`.
- **Ceiling / scope check:** Re-score matched forecasts with `t* + Delta < P90_duration` (90th percentile duration of eligible whistles in that split/collection).
- **Uncertainty & checks:**
  - Pooled and equal-session (`S01`) / equal-file (`S02`) hit rate vs peer expectation and lift (percentage points).
  - Cluster bootstrap 95% CIs (`2,000` replicates, seed `20261222`, resampling sessions on `S01` and files on `S02`; because `S02 evaluation` has only 6 files, also report whistle-level within-file bootstrap 95% CI, per-file table, and exact leave-one-file-out).
  - Leave-one-session-out (`S01 test`) and leave-one-file-out (`S02 evaluation`).
  - Independent plain-loop recount inside the frozen script verifying matched counts, hits, and peer expectations without shared helper code.
  - Concrete counterexamples (longest post-trigger continuations and negative-lift sessions/files).

## Pre-registered verdict criteria

- **Holds on `S01 test`** if ALL five hold on `S01 test`:
  1. Pooled matched lift over same-session peers `> +3.0 pp` and session-bootstrap 95% CI lower bound `> 0`;
  2. Equal-session lift over peers `> 0`;
  3. Pooled matched hit rate exceeds the elapsed-time hazard baseline;
  4. Non-ceiling (`t* + Delta < P90_duration`) pooled lift over peers `> 0`;
  5. Pooled lift over peers `> 0` in every leave-one-session-out fold.
- **Transfers unchanged to wild `S02` evaluation** if ALL five hold on `S02 evaluation` (6 files):
  1. Pooled matched lift over same-file peers `> +3.0 pp` and equal-file lift `> 0`;
  2. Positive pooled lift over peers at **both** Palmyra Atoll and Southern California separately;
  3. Pooled matched hit rate exceeds the elapsed-time hazard baseline;
  4. Non-ceiling (`t* + Delta < P90_duration`) pooled lift over peers `> 0`;
  5. Positive pooled lift in all 6 leave-one-file-out folds AND at least 4 of 6 individual evaluation files have `observed > peer expected`.
- **Plan verdict:**
  - **supported:** holds on `S01 test` AND transfers unchanged to wild `S02` evaluation (ledger verdict: `supported`).
  - **held-only:** holds on `S01 test` but fails wild `S02` transfer (ledger verdict: `inconclusive`, recording that captive/semi-natural holding did not transfer to wild DCLDE contours).
  - **refuted:** fails on `S01 test` with pooled lift `<= 0`, OR matched hit rate `<=` elapsed-time hazard baseline, OR session-bootstrap 95% CI spans zero with pooled lift `< +1.0 pp` (ledger verdict: `failed`).
  - **inconclusive:** any intermediate outcome (ledger verdict: `inconclusive`).

## Secondary checks (deciding nothing for the primary verdict)

1. **T-1374-style segment slope autocorrelation & free-ending check:** On every eligible contour with `>= 4` non-overlapping `60 ms` (`3`-bin) segments (`duration >= 240 ms`), compute segment slopes `m_j = (st[(j+1)*3] - st[j*3]) / 0.060` (`j = 0 .. K-1`). Report both Spearman `rho` (primary, robust to residual jumps) and Pearson `r`, pooled and within-session/within-file (groups with `>= 10` qualifying whistles):
   - Lag-1 `r_1 = corr(m_j, m_{j+1})` vs lag-2 `r_2 = corr(m_j, m_{j+2})`, and `D = r_1 - r_2` (`D > 0` = local continuity/drift; `D < 0` = clock-like negative compensation).
   - Same-lag final-segment check: interior adjacent `r_int = corr(m_j, m_{j+1})` (`j <= K-3`) vs penultimate-to-final `r_fin = corr(m_{K-2}, m_{K-1})`.
   - Opening-to-final check: `corr(m_0, m_1)` and `corr(m_0, m_{K-2})` vs `corr(m_0, m_{K-1})`.
2. **Diagnostic / sensitivity checks (labelled, deciding nothing):**
   - Horizons `Delta = 160 ms` and `Delta = 200 ms`.
   - Strict advance-warning check (`remaining > 0 ms` for both triggered whistle and peers).
   - On `S01`: same-signature-type matched peers, `NSW_1..3` subset, `f0_conf` at opening vs trigger, clip-`offset` ending check from `labels.csv`, and `f0_conf >= 0.1` sensitivity.
   - On `S02`: `development` split (Palmyra and SoCal) reported for reference.

## Limits stated up front

- On `S01`, whistle end is defined as the last causally kept `f0_conf >= 0.2` frame (supplemented by clip `offset` as a diagnostic); on `S02`, it is the last annotated node of a human-traced `.ann` contour (which may be cut short by masking, overlapping whistles, or annotation criteria).
- `S02 evaluation` has only 6 files (3 Palmyra, 3 SoCal), so file-level statistical power is limited.
- A downward pitch drop forecasting whistle end describes how whistles are structured or terminated acoustically (including possible sub-phonic air-pressure drop); it does not by itself show that listening dolphins use the cue or that it carries a lexical meaning.
