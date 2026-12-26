# H52 plan (T02): does a steep initial upsweep predict another type next?

Written 2026-12-25 before inspecting any relationship between the H52
initial-slope exposure below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). First
commit on the research branch.

## Question and competing explanations

Does signature whistle A with a steep initial upsweep — initial slope
in its type's train upper tercile — predict a different signature
type B starting 0.5–2.0 s after A ends more often than A with a
flat/falling onset at/below its type's lower tercile cut, beyond
session, A type, activity, duration, SNR, FM extent, and each type's
habits?

- **Onset upsweep as solicitation/attention cue** predicts a positive
  lift: monotone dose, short-lag peak, cross-minus-same > 0. Distinct
  from H36 (signed net sweep over the whole contour, inconclusive),
  H35 (unsigned FM extent, inconclusive), H34 (median pitch height,
  failed), H24 (ending pitch drop, failed), H47 (direction-change
  count, failed): H52 uses only the first quarter of the contour, so
  a whistle that rises early then falls scores high here but near
  zero on H36 net sweep.
- **Tracker/annotation artefact** (strongest rival): the first bins
  are where f0 lock-on, harmonic jumps, truncated box onsets and a
  preceding whistle's tail live — all likelier in dense stretches
  where a following labeled B is also likelier (H21: 48.3% of clips
  had substantial tracker errors). Predicts any-label placebo/pre
  elevation, same-type ≥ cross-type, collapse under stricter f0
  confidence / `f0_ok` / no-overlap.
- **Subtype/duration mix**: steep onsets may mark a subtype or short
  boxes (slope divides by duration); duration and FM extent are in
  the baseline, subtype-adjusted and matched controls must not erase
  a real effect.

## Data already looked at (disclosure)

- Repository summaries through H49 (H36/H41/H44/H47/H49 in open PRs
  #33/#38/#41/#44/#46; upstream main `e29bbfd` includes H34, H35,
  H37–H40, H42, H43, H45, H46, H48 merged). No prior test uses
  initial slope as exposure.
- S01 OpenWhistle classification unbalanced revision `1026daf811`,
  labels.csv SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
  f0.csv SHA-256
  `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`,
  export outside repo. No audio read, no redistribution.
- No H52 exposure–outcome table inspected. Validation/test used by
  earlier experiments for other questions; held out from H52 fitting.

## Source

S01 OpenWhistle (Mustun et al., Dolphin Reef, Eilat), classification
unbalanced revision `1026daf811`, CC BY 4.0; see
[sources/S01-openwhistle.md](../sources/S01-openwhistle.md).

## Unit, caller, listener, prediction moment

Unit: one eligible labeled signature whistle A; sessions primary unit
of uncertainty, days checked. Caller: labeled type A, not verified
individual (Dana/Shy unresolved). Listener: any other labeled type
B ≠ A same session; one hydrophone cannot show hearing; missing
labels are not silence. Prediction moment: A offset.

## Exposure, outcome, eligibility, abstention

- Contour: `f0.csv` frames `f0_conf ≥ 0.2`, H15 causal despiking +
  20 ms backward-median contour in semitones re 1 kHz (as H24/H35/
  H47). Abstain if contour cannot be built (<5 confident frames,
  <0.200 s span, <11 bins).
- Initial slope (semitones per 100 ms): let T = contour span
  (n_bins−1)×20 ms. Early level = median contour value over bins
  whose centre time < 0.10·T; quarter level = median over bins with
  centre time in [0.15·T, 0.25·T]. Slope = (quarter − early) /
  (0.15·T in units of 100 ms), i.e. rise between the first tenth
  and the first quarter, normalised by the 0.15·T gap between the
  window midpoints (0.05·T and 0.20·T). FM extent (95th−5th
  percentile st) computed alongside as covariate.
- Tercile cuts per A type from train eligible; type with <30 train
  eligible or non-increasing cuts uses overall train cuts (reported).
  Exposed (steep): slope above upper cut. Comparison (flat/falling):
  at/below lower cut. Middle is dose only.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible: seven signature types; finite onset/offset, offset>onset;
  onset ≥60 s; offset+2 ≤ recording duration; known split/session/
  day; finite duration/SNR; slope defined.
- Overlap primary: exclude A overlapped ≥50% of shorter box by
  another signature whistle, scanning **all** earlier boxes.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes.

## Split and baseline

Published splits, sessions whole: train fits cuts and baseline;
validation+test scored once pooled, each reported separately.
Baseline ridge logistic (λ=1.0 standardized) on train eligible all
terciles, slope excluded, from A type, duration, SNR, FM extent,
session progress, other-type count prior 60 s, same-type counts prior
10 s and [−60,−10) s, log time since last cross-type onset (+flag),
cross-type count prior 10 s. Same rule refit per control outcome.

## Estimator and uncertainty

Primary strata: held-out session × A-type with both arms. Residual
r=y−p; stratum weight n1·n0/(n1+n0); adjusted RD weighted mean
residual difference; raw RD same with y. Session bootstrap 10,000
seed 20261225 percentile 95% CI; day bootstrap likewise. Permutation
within strata 20,000, two-sided + one-sided. Equal-session/day RDs.

## Verdict rules

Meaningful positive RD ≥ +0.03.
- Supported only if RD ≥+0.03, session CI >0, one-sided perm p<0.05,
  validation and test RDs >0, all leave-one-session/day RDs >0,
  placebo and pre-window RDs < primary, cross-minus-same >0, pair
  exclusions >0, dose monotone, subtype-adjusted RD >0, stricter-f0
  (`f0_ok`, conf ≥0.3) RD >0. Claim only labeled-A prediction.
- Failed if RD ≤0 and session CI upper <+0.03.
- Inconclusive otherwise, including abstention or live bias probes.

## Controls

Dose terciles; continuous slope per +1 st/100 ms; latency bins;
placebo (5,10] s; pre-window; same-type + cross-minus-same;
permutation; B-pool shifts; pair exclusions; no-overlap/clean-turn;
leave-one-session/day/type; validation vs test; conf ≥0.1/≥0.3,
`f0_ok`, slope-window variants ([0.25,0.35] quarter level;
least-squares slope over first quarter); any-label placebo/pre;
first-B duration/SNR; density/subtype/matched (duration/SNR/FM
extent) probes; B identity gain bits; planted calibration;
independent plain-loop recount scanning all earlier boxes; two runs
deterministic apart from runtime.

## Reproduction

```sh
python3 -I experiments/h52_initial_slope.py "$D/S01/classification-unbalanced"
```

numpy/pandas; verifies both SHA-256s; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
