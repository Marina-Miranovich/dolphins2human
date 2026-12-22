# H24 plan (T02): does a 3-semitone ending drop predict another type whistling next?

Written 2026-12-22 before downloading the S01 export for this test or inspecting
any relationship between the H24 ending-drop feature and a following whistle.
Track: [T02 whistle replies](../theories/current/whistle-replies.md). This plan
is the first commit on the research branch and is kept unchanged after scoring;
any later deviation is recorded in the result write-up, not by rewriting this
plan.

## Question and competing explanations

H15 found that a whistle whose pitch falls at least 3.0 semitones below its
opening median is unusually likely to end within 120 ms. That establishes a
production-side ending cue. It does not establish that a listener uses the cue.

**Turn-yielding hypothesis.** If the drop is also a listener-facing signal that
the current whistle is ending, then a signature whistle A with the drop should
be followed more often by a *different* signature type B starting 0.5–2.0 s
after A ends than a comparable A whistle without the drop. The excess should be
concentrated at short reply-like lags, should be larger for a different type
than for A's own type repeating, and should add information about which B
starts next beyond A's type alone.

**Bout-termination rival.** The drop may instead mark the end of A's bout or a
fall in vocal effort. That predicts the opposite direction: fewer or slower
cross-type onsets after drop whistles, or an equal change in same-type and
cross-type onsets because the whole local exchange is winding down.

**Other rivals.** Drop status may merely identify a signature type, subtype,
session, recording condition, or busy stretch in which several types are
already active. Selective labeling, the 0.400 s inter-onset dead-time,
double-labeled overlapping boxes, confusable Nana/Yosefa labels, and errors in
OpenWhistle's `f0.csv` tracker could also manufacture or hide an association.
The controls below are chosen to separate those explanations as far as these
labels allow.

## Data already seen before this plan

No H24 feature–outcome table, model, count, or plot has been inspected.

Already seen through repository summaries and prior merged work:

- S01 OpenWhistle is the Eilat bottlenose dataset in
  [SOURCES.md](../SOURCES.md#s01), classification-unbalanced revision
  `1026daf811f1f134d98a977e0cdd1e1129692497`, CC BY 4.0. Published counts are
  8,354 labeled whistles in 261 sessions: train 5,848/145 sessions, validation
  1,253/54, test 1,253/62. Labels are signature/non-signature types, not
  localized callers, and annotation is probably not exhaustive.
- H6: next different signature type within 2 s was predictable beyond session
  base rates on test (+0.280 bits/opportunity), driven mainly by Neo→Dana and
  Nana→Yosefa.
- H10: Neo→Dana pairs were usually distinct whistles about 1.13 s apart;
  Nana→Yosefa often overlapped and sometimes was one contour carrying both
  labels.
- H14: in continuous 2019–2020 audio, Dana occurred near Neo without a clear
  order preference; Dana was not found in the sampled 2021–2024 audio.
- H15: the frozen 3.0-semitone drop rule forecast whistle ending within
  120 ms on held-out S01 test and transferred in point estimate to wild S02.
  Its stated next test included whether another dolphin's reply onset clusters
  after a triggered ending drop.
- H16: cross-type end-to-start onsets peaked at 0.5–1.0 s beyond tight/wide
  time-shift twins; acoustic marks alone were null against tight twins; labels
  have a hard 0.400 s inter-onset dead-time.
- H17: an apparent unanswered-whistle effect was erased by exact time
  reversal, showing why directional timing claims need symmetric/placebo
  controls.
- H21: 48.3% of S01 test clips had substantial `f0.csv` tracker errors by a
  raw-audio audit, `f0_ok` caught almost none, and 0/42 ordered signature
  pairs were adequately powered for ≤2× reply lifts at W = 2 s.

Validation and test sessions were used by earlier experiments for other
questions. They are held out from fitting H24's baseline and from choosing the
H24 feature, window, estimator, and verdict rules, but this is not a fresh
population or biological replication.

## Input, identity, and coverage

- **Source:** S01 OpenWhistle classification, unbalanced config, revision
  `1026daf811f1f134d98a977e0cdd1e1129692497`.
- **Files used:** only `labels.csv` and `f0.csv` from the local export produced
  by `experiments/openwhistle_export.py`, kept outside the repository. No audio
  is read by H24 and no source files are redistributed.
- **Required SHA-256:**
  - `labels.csv`:
    `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`
  - `f0.csv`:
    `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`
- **Caller/listener meaning:** A and B are labeled signature *types*
  (`SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Shy`,
  `SW_Yosefa`), not verified individual callers. One hydrophone cannot show
  that a particular dolphin heard A. “Reply” below is shorthand for a labeled
  cross-type onset in the stated window, not proof of answering or intent.
- **Coverage:** a missing B label is not proven silence. The outcome is
  therefore “a different labeled signature type starts in the window,” and
  selective annotation remains a limitation that no control here removes.

## Feature, prediction moment, and outcome

### Ending-drop feature (frozen from H15)

For each labeled whistle, use `f0.csv` frames with `f0_conf >= 0.2` and
`f0_hz > 0`, sorted by frame/time. Apply H15's causal cleaning exactly:

1. Convert pitch to semitones re 1 kHz: `12 * log2(f0_hz / 1000)`.
2. Accept the first sample. Accept a later sample if it is within 4.0 st of
   the last accepted sample; otherwise hold it as pending and accept it only
   if the immediately following sample agrees with the pending value within
   2.0 st. This rejects isolated one-frame jumps without using future outcome
   information.
3. Abstain if fewer than 5 cleaned samples remain, cleaned span is <0.200 s,
   or the 20 ms resampled contour has <11 bins.
4. Resample causally at 20 ms: bin `b` is the median cleaned pitch in
   `(t0 + (b-1)*0.020, t0 + b*0.020]` (the first bin uses the first sample);
   empty bins forward-fill the previous bin.
5. Opening pitch `f_open` is the median of bins 0–5 (0–100 ms). Opening slope
   is `(st[5] - st[0]) / 0.100` st/s.
6. `drop = 1` if any bin `k >= 6` (at or after 120 ms) has
   `f_open - st[k] >= 3.0` semitones; otherwise `drop = 0`. The first such
   bin is the trigger time for descriptive/sensitivity analyses.

No threshold is tuned in H24. The 3.0 st value, confidence threshold, cleaning,
and opening reference are inherited frozen from H15.

### Prediction moment and primary outcome

- **Prediction moment:** A's labeled `offset`. Only A's contour up to its end,
  A's label/duration/SNR, and labeled activity before A's onset are used as
  predictors or adjustment covariates.
- **Primary outcome:** `y = 1` if at least one clean labeled signature whistle
  of a different type B has onset in
  `[A.offset + 0.5, A.offset + 2.0]` seconds in the same session; otherwise
  `y = 0`.
- **First B:** for latency and identity secondaries, B is the earliest such
  different-type onset in the window; ties are broken by offset, then row
  index.
- The 0.5 s lower bound avoids counting the H16 `<0.5 s` co-onset/dead-time
  zone as the primary reply window. The 2.0 s upper bound matches the H6/H10
  reply scale and includes H16's 0.5–1.0 s peak.

## Eligibility and abstentions

An A opportunity must satisfy all of the following:

1. A is one of the seven `SW_*` signature types. Non-signature whistles are
   excluded as both A and B in the primary analysis.
2. A's session, onset, offset, duration, and recording duration are finite,
   with `0 <= onset < offset <= recording_duration`.
3. A has a non-abstaining H15 contour as defined above.
4. The full primary outcome window is inside the recording:
   `A.offset + 2.0 <= recording_duration`.
5. A is not part of any cross-type pair of label boxes overlapping by at least
   50% of the shorter box. Such whistles are also removed from the B pool.
   This follows H10/H16/H21's double-label guard.
6. For the primary within-stratum estimator, A's session × A-type stratum must
   contain at least one drop and one non-drop eligible A. Opportunities in
   strata without both feature values are counted and shown, but cannot
   contribute to the primary contrast.

No requirement is imposed that another type was recently active, because that
would select on the local exchange being tested. Local prior activity is
instead an adjustment covariate and a reported breakdown. A sensitivity
analysis restricts to “clean turns” with no different-type onset in
`[A.onset, A.offset + 0.5)`.

Report the full attrition funnel by split: labeled rows, signature rows,
finite timing, contour-eligible, complete window, overlap-clean, primary
strata, and the numbers of sessions/days/types/drop values at each step.

## Split and baseline adjustment

- **Fit split:** published OpenWhistle `train` sessions only.
- **Held-out score split:** published `validation + test` sessions pooled,
  scored once for the primary verdict. Validation and test are also reported
  separately as consistency checks. No session appears in both fit and score
  splits.
- **Baseline model:** ridge logistic regression fitted on eligible train A
  opportunities to predict the primary outcome *without* drop status.
  Predictors, all available by A offset and mostly before A onset, are:
  - A-type indicators (six indicators, one reference type);
  - log A duration;
  - A `snr_db` (median-imputed from train if missing, with a missingness
    indicator if any train value is missing);
  - opening pitch `f_open` and opening slope `s_open`;
  - session progress `A.onset / recording_duration`;
  - `log1p` counts of labeled signature whistles in the 60 s before A onset:
    same type, other types, and all signature types;
  - `log1p` seconds since the most recent other-type onset before A onset,
    capped at 300 s, plus an indicator for none in the prior 300 s;
  - `log1p` seconds since the most recent same-type onset before A onset,
    capped at 300 s, plus an indicator for none in the prior 300 s.
- Continuous predictors are standardized using train means/SDs. The ridge
  penalty is fixed at lambda = 1.0 on standardized non-intercept coefficients.
  The implementation is deterministic and uses no learned feature selection.
- The baseline is not refit on held-out data. Its held-out calibration,
  log-loss, and Brier score are reported beside a train intercept-only model
  and a train A-type-only model so a failed adjustment model is visible.

## Primary estimator and uncertainty

Let `r_i = y_i - p_hat_i` be the held-out residual from the train-fitted
no-drop baseline. Within each held-out session × A-type stratum `s` containing
`n1` drop and `n0` non-drop opportunities, compute

```text
Delta_s = mean(r_i | drop = 1) - mean(r_i | drop = 0)
w_s     = n1 * n0 / (n1 + n0)
RD_adj  = sum_s(w_s * Delta_s) / sum_s(w_s)
```

`RD_adj` is the primary adjusted risk difference in probability units. The
same harmonic-weighted within-stratum formula applied to raw `y_i` gives the
raw risk difference. Also report:

- pooled drop/non-drop outcome counts and rates;
- equal-session and equal-day versions of the stratum contrast;
- number of contributing sessions, days, strata, and opportunities;
- per-type and per-split contrasts;
- the largest positive/negative session contributions as counterexamples.

Uncertainty uses the session as the primary clustering unit and day as a
second clustering unit:

1. **Session bootstrap:** 10,000 resamples of held-out sessions with
   replacement; recompute `RD_adj` from the fixed residuals. Report the
   percentile 95% CI.
2. **Day bootstrap:** 10,000 resamples of held-out recording days (parsed from
   session names) with replacement; report the percentile 95% CI.
3. **Drop-label permutation:** 20,000 shuffles of drop labels *within* each
   held-out session × A-type stratum, holding outcomes, residuals, and stratum
   drop counts fixed. Report the two-sided permutation p-value for
   `|RD_adj|`, with the usual `(+1)/(replicates+1)` correction.
4. **Leave-one-out influence:** recompute `RD_adj` leaving out each session,
   each day, and each A type; report ranges and the most influential units.

The baseline coefficients are fixed during bootstrap/permutation. That treats
train estimation uncertainty as secondary to held-out session variation; the
raw within-stratum contrast and permutation guard against a baseline-driven
artifact.

## Secondary questions

These are reported beside the primary result and do not rescue a failed
primary verdict.

1. **Latency profile.** Repeat the raw and baseline-adjusted within-stratum
   contrast for different-type onsets in `[0.5,1.0)`, `[1.0,1.5)`,
   `[1.5,2.0]`, `(2.0,4.0]`, and `(4.0,8.0]` seconds after A offset. For each
   bin, fit the same no-drop baseline on train for that bin's outcome. A
   listener-cue pattern should be strongest in the first two bins rather than
   only at long lags.
2. **Who starts next.** Among held-out primary opportunities with a B in
   0.5–2.0 s, compare two train-fitted identity models for first B type:
   - `M0`: smoothed `P(B | A)` from train first-B counts, with add-1 smoothing
     over the six types other than A.
   - `M1`: smoothed `P(B | A, drop)` from train, shrunk toward M0 by adding
     `10 * M0(B|A)` pseudo-counts to each A × drop cell.
   Report mean log-loss gain of M1 over M0 in bits/opportunity, session
   bootstrap CI, top-1 accuracy, counts by A × drop × B, and the same score
   after excluding Nana/Yosefa and Neo/Dana pair outcomes. This secondary is
   conditional on a B occurring and therefore does not estimate whether B
   occurs.
3. **Trigger timing.** Describe trigger-to-offset time for drop whistles and
   repeat the primary contrast for the predeclared sensitivity subgroup whose
   first trigger occurs within 240 ms before A offset versus non-drop
   whistles. This checks whether an early excursion far from the end is being
   misread as an ending cue.

## Controls and attempts to disprove

The script must print all of the following, including when they contradict the
hypothesis:

1. **Placebo future window:** different-type onset in `(5.0,10.0]` s after A
   offset, with its own train-fitted no-drop baseline and the same held-out
   within-stratum contrast. A similarly large placebo effect argues for
   session/bout co-activity rather than a short-latency cue.
2. **Pre-window symmetry check:** different-type onset in
   `[-10.0,-5.0)` s relative to A offset (requiring the window to lie inside
   the recording), again with a train-fitted baseline using only pre-A-onset
   covariates. Drop status cannot cause a past onset; a similar association
   indicates local co-activity or labeling structure.
3. **Same-type outcome:** same-type onset in `[0.5,2.0]` s after A offset.
   Report its adjusted contrast and cross-type minus same-type contrast. Equal
   positive effects weaken a specifically cross-type turn-yielding reading.
4. **Placebo acoustic feature:** replace drop with a >=3.0 st *rise* above
   opening pitch at or after 120 ms, keeping the primary outcome and baseline
   residuals. A similar rise effect argues for generic contour excursion,
   duration, or tracker behavior rather than an ending drop.
5. **Local outcome time shifts:** for each held-out session, circularly shift
   all clean B-pool signature onsets by fixed offsets of +30 s and +60 s
   modulo recording duration, then recompute the raw within-stratum contrast
   for the primary window. These preserve each type's bout rhythm and session
   rates while breaking the exact A-to-B alignment. Report both shifts; they
   are controls, not a full null distribution.
6. **Confusable/double-label sensitivities:**
   - exclude opportunities whose first B forms Nana↔Yosefa with A, and also
     exclude A or B Nana/Yosefa entirely;
   - exclude Neo↔Dana first-B outcomes;
   - exclude both pair families;
   - clean-turn restriction: no different-type onset in
     `[A.onset, A.offset + 0.5)`.
   For outcome-exclusion sensitivities, an excluded first B makes `y = 0`
   unless another eligible different-type onset remains in the window; the
   exact rule is printed by the script.
7. **Tracker/threshold sensitivities (exploratory):** drop thresholds 2.0 and
   4.0 st; `f0_conf` thresholds 0.1 and 0.3. These are not used to choose the
   primary threshold and cannot overturn the primary verdict by themselves.
8. **Influence and consistency:** validation-only, test-only, per-A-type,
   leave-one-session-out, leave-one-day-out, and leave-one-type-out primary
   contrasts; sessions with the largest positive and negative contributions.
9. **Independent recount:** a separate plain-loop implementation inside the
   script, reading the CSVs with the standard library and sharing no primary
   aggregation code, recounts eligible held-out opportunities, drop counts,
   primary outcome counts, contributing strata, and the raw within-stratum
   risk difference. It must agree exactly on counts and to <1e-9 on the raw
   contrast or the script fails.
10. **Planted-effect calibration:** using held-out covariates, drop labels,
    strata, and baseline probabilities, simulate 1,000 worlds at planted
    adjusted risk differences of 0, +0.03, and +0.05 by adding the planted
    increment to drop opportunities' outcome probabilities (clipped to
    [0.001,0.999]) and drawing Bernoulli outcomes with a fixed seed. Report
    how often the primary point estimate is positive and how often a
    session-bootstrap-style sign criterion would detect it, using the observed
    session-bootstrap SE as the fixed detection scale. This is a power
    diagnostic, not evidence for the hypothesis.

## Verdict rules

A minimum meaningful primary effect is fixed in advance at **+0.03**
(3 percentage points) in adjusted probability of a different labeled type
starting 0.5–2.0 s after A offset.

- **Supported** if all of the following hold on held-out validation + test:
  1. at least 30 contributing sessions, at least 10 contributing days, and at
     least 100 drop and 100 non-drop opportunities in primary strata;
  2. `RD_adj >= +0.03`;
  3. session-bootstrap 95% CI lower bound > 0;
  4. two-sided within-stratum permutation p < 0.05;
  5. every leave-one-session-out `RD_adj` remains > 0;
  6. validation-only and test-only point estimates are both > 0;
  7. the 5–10 s placebo adjusted contrast is < +0.03 or its session-bootstrap
     95% CI includes 0; and
  8. cross-type minus same-type adjusted contrast is > 0.
- **Failed / refuted** if the primary sample-size guard in (1) holds and
  either:
  - `RD_adj <= 0` and the session-bootstrap 95% CI upper bound is < +0.03,
    ruling out the predeclared meaningful positive effect; or
  - `RD_adj < 0` with session-bootstrap 95% CI entirely below 0, supporting
    the bout-termination direction over turn-yielding.
- **Inconclusive** otherwise, including a positive but small/imprecise effect,
  a CI spanning both 0 and +0.03, split inconsistency, placebo/same-type
  patterns that make the mechanism ambiguous, or insufficient contributing
  sessions/days/opportunities.

No progress-bar check moves on this timing association alone, regardless of
verdict, per AGENTS.md.

## Reproduction contract

The analysis script will be `experiments/h24_ending_drop_replies.py`. It must:

- accept the S01 export folder as its only required argument;
- verify both SHA-256 checksums before computing results;
- use a fixed seed (`20261222`) for bootstrap, permutation, and calibration;
- print the attrition funnel, primary counts, raw and adjusted contrasts,
  uncertainty, secondaries, controls, counterexamples, independent recount,
  and a final `plan verdict:` line;
- produce identical output on repeated runs apart from an optional runtime
  line; and
- keep all source data outside the repository.

Expected command shape, with the export folder outside the checkout:

```sh
python3 -I experiments/h24_ending_drop_replies.py "$D/S01/classification-unbalanced"
```

## Limits stated up front

- Signature type is not caller identity; Dana and Shy are not among the five
  named pod members in the source summary, and one animal could in principle
  produce more than one labeled type.
- Annotation coverage is incomplete and possibly selective. Absence of a B
  label in 0.5–2.0 s is not proof that no dolphin whistled.
- `f0.csv` tracker error is common (H21). Causal despiking and threshold
  sensitivities reduce isolated-spike influence but cannot prove every drop
  is acoustic rather than tracker fade-out or harmonic switching.
- The published splits separate sessions but not all days; day bootstrap and
  leave-one-day-out checks are therefore required.
- A positive result would show predictive timing structure among labels. It
  would not by itself prove hearing, intention, turn-taking between localized
  animals, meaning, or translation. The decisive next evidence would be
  exhaustively detected continuous audio with localized callers or an
  independent population.
