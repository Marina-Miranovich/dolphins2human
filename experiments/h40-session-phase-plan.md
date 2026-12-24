# H40 plan (T02): does early-session phase predict another type next?

Written 2026-12-24 before inspecting any relationship between the H40
session-phase exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Question and competing explanations

Does a signature whistle A in the first third of its recording session
predict a different signature type B starting 0.5–2.0 s after A ends more
often than an A in the last third, beyond A type, session, local activity,
repetition, A duration, A SNR, and each type's habits?

- **Early-session social engagement** predicts a positive lift: animals
  may be settling, reuniting, or exchanging contact calls near the start
  of a session, so cross-type onsets should be especially likely after
  early A, with first-third residuals above middle- and last-third
  residuals and a short-lag peak.
- **Activity / annotation-density rival** (strongest competing
  explanation): labeled activity may simply be denser or more completely
  annotated in one phase. It predicts placebo, pre-window, same-type, and
  any-label elevations of similar size, attenuation under local-activity
  adjustment/matching, and neighbour duration/SNR clustering.
- **Warm-up / isolation rival** predicts the opposite sign: early A may
  occur before other animals are near or before the group is socially
  engaged, so cross-type onsets should be fewer early.
- Other rivals: A duration/SNR/subtype mix changing over a session,
  session length and day effects, 0.400 s label dead-time, confusable or
  double-labeled pairs (Nana/Yosefa, Neo/Dana), and selective annotation
  coverage that varies within sessions.

A positive primary alone cannot support a phase effect; bias probes must
fail to explain it. A negative primary is only descriptively consistent
with warm-up/isolation; verdict rules below govern.

## Data already looked at (disclosure)

- Repository state at upstream `ac529c0`, including H31 SNR audibility,
  H32 duration effort, and H33 bout initiation. Session progress appeared
  there only as a baseline covariate or sensitivity, never as the
  exposure. No exact first-third versus last-third test was found in
  `theories/current/whistle-replies.md`, `experiments/README.md`, or
  `LOG.md` at that commit.
- Summaries of parallel local H34–H38 tests were available in the task
  background; none tested session phase as exposure, and no H40
  exposure–outcome table/count/model/plot was inspected.
- S01 OpenWhistle classification unbalanced revision `1026daf811` export
  already downloaded outside the repo: `labels.csv` SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`.
  H40 needs `labels.csv` only; no audio read, no files redistributed.
- Validation/test sessions were used by earlier experiments for other
  questions; they are held out from H40 fitting and choices, but this is
  not a fresh population or biological replication.

## Source

S01 OpenWhistle (Mustun et al., Dolphin Reef, Eilat), classification
unbalanced, revision `1026daf811`, CC BY 4.0; see
[sources/S01-openwhistle.md](../sources/S01-openwhistle.md) and
[S01 ledger](../SOURCES.md#s01).

## Unit, caller, listener, prediction moment

- Unit: one eligible labeled signature whistle A. Sessions are the
  primary unit of uncertainty; days are checked. Bout clips are not
  independent trials.
- Caller: labeled signature type A, not a verified individual; Dana/Shy
  identity is unresolved and a copy would carry A's label.
- Listener: any other labeled signature type B ≠ A in the same session.
  One hydrophone cannot show that a particular dolphin heard A.
- Prediction moment: A offset. Session progress uses A onset divided by
  recording duration, known by then; duration, SNR, and prior activity
  are also known by then.
- Predicted: any B onset in the window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Progress: `A onset / recording_duration`.
- Exposed (early): progress `< 1/3`. Comparison (late): progress
  `>= 2/3`. Middle third (`1/3 <= progress < 2/3`) is the dose band.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset,
  offset > onset; onset `>= 180` s so the full prior-activity history
  windows are observed; offset+2 <= recording duration; known
  split/session/day; finite duration and SNR. This means "first third"
  is tested after the first 180 s, not from the literal first whistle.
- Overlap primary: exclude A if another signature whistle overlaps A's
  box by at least 50% of the shorter box. Lesser overlaps are kept and
  removed in sensitivities. The overlap scan checks all earlier boxes,
  not only the immediately preceding box.
- Abstain/inconclusive if primary strata have <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes. A missing B label is not silence.

## Split and baseline

Published splits, sessions whole: train fits the baseline;
validation+test are scored once pooled and also reported separately.
Baseline ridge logistic (λ=1.0 standardized, intercept unpenalized) on
train eligible A from all thirds, session progress excluded, predicting
the outcome from A type, A duration, A SNR, prior other-type count in
[-60,0) s, prior same-type count in [-10,0) s, log time since last
cross-type onset (capped at 300 s, with a no-cross-yet indicator), and
longer-run history in [-180,-60) s: other-type, same-type, and
non-signature counts. The same rule is refit for each control outcome.
Report log-loss/Brier/calibration beside intercept and A-type baselines.

## Estimator and uncertainty

Primary strata: held-out session × A-type with both early and late A.
Residual `r = y - p` from the train baseline; stratum weight
`n1*n0/(n1+n0)`; adjusted RD is the weighted mean residual difference;
raw RD is the same with `y`. Session bootstrap 10,000, seed 20261224,
percentile 95% CI; day bootstrap likewise. Exposure permutation within
strata 20,000, two-sided and one-sided p. Equal-session and equal-day RDs
are reported.

## Verdict rules

Meaningful positive RD >= +0.03.
- Supported only if RD >= +0.03, session CI > 0, one-sided permutation
  p < 0.05, validation and test RDs > 0, all leave-one-session/day RDs
  > 0, placebo and pre-window RDs < primary, cross-minus-same > 0, pair
  exclusions > 0, first-third residual mean above both middle- and
  last-third means, continuous progress slope < 0, and density,
  subtype, duration/SNR-quadratic, and duration/SNR-matched sensitivities
  > 0. Claim only "early-session labeled A predicts following labeled
  cross-type onset beyond stated rivals", not hearing or answering.
- Failed/refuted for a meaningful early-session lift if RD <= 0 and the
  session CI upper bound < +0.03. Smaller or other-population effects
  are not ruled out.
- Inconclusive otherwise, including abstention or bias probes plausibly
  explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose by thirds: counts, rates, residual means; first vs middle and
   middle vs last adjusted RDs.
2. Continuous progress slope: stratum-demeaned residuals per +1/3 of
   session progress (negative predicted).
3. Latency [0.5,1), [1,1.5), [1.5,2], (2,4], (4,8] s.
4. Placebo future (5,10] s (offset+10 inside recording; n reported).
5. Pre-window [offset-10, offset-5) s.
6. Same-type outcome [0.5,2] s; cross-minus-same.
7. Exposure permutation within strata.
8. B-pool circular shifts +30/+60 s modulo recording duration, raw RD.
9. Pair exclusions Nana–Yosefa, Neo–Dana, both, and Nana/Yosefa as A or B.
10. No-overlap and clean-turn sensitivities (no other signature onset
    during A or [offset, offset+0.5); no same-type onset in
    [offset, first B)).
11. Leave-one-session/day/type ranges; validation vs test; per-type
    counts/contributions; counterexample sessions/types.
12. Exploratory: first vs last quartile, first vs last half, and outcome
    windows [0.5,1] and [0.5,4] s. These cannot rescue a failure.
13. Bias probes: (a) any-label placebo/pre-window adjusted RDs;
    (b) first-B and placebo-window B duration/SNR after early vs late A;
    (c) A duration/SNR means by phase; (d) no-activity baseline (type,
    duration, SNR only) beside the primary activity-adjusted estimate;
    (e) baseline + labeled density in [-180,-60) s and whole-session
    labeled density (sensitivity only; whole-session density uses later
    labels); (f) subtype-adjusted baseline adding `whistle_type`
    indicators; (g) duration/SNR-quadratic baseline; (h)
    duration/SNR-matched session × type × train-tercile strata; and
    (i) activity-matched session × type × prior-other-60 train-tercile
    strata. Collapse under activity controls or equal placebo/pre/same
    elevations keep the density rival live.
14. B identity: train P(B|A) vs P(B|A, early/late), Laplace α=1,
    held-out log-loss gain in bits/B opportunity with session CI, top-1
    for both.
15. Planted calibration δ 0/+0.03/+0.05 on primary strata; recovered
    means/SDs and share of true +0.03 worlds clearing the +0.03 bar.
16. Independent plain-loop recount of eligible/early/middle/late/
    outcomes/strata/raw RD, scanning all earlier boxes for overlap;
    exact match required.
17. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h40_session_phase.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies `labels.csv` SHA-256; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` is not edited for H40.
