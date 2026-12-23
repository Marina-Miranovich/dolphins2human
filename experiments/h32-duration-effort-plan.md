# H32 plan (T02): does a longer signature whistle predict another type next?

Written 2026-12-23 before inspecting any relationship between the H32
duration exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Question and competing explanations

Does a long signature whistle A predict a different signature type B
starting 0.5–2.0 s after A ends more often than a short A, beyond
session, A type, local activity, A SNR, repetition, and each type's habits?

- **Effort / solicitation** predicts a positive lift: a longer whistle
  costs more and carries more signal, so it may be a stronger bid for a
  reply, with dose short < middle < long and a short-lag peak.
- **Bout ending / exhaustion** (strongest directional rival) predicts the
  opposite sign: a long whistle may close A's bout, so cross-type onsets
  should be fewer or slower after long A.
- **Box-duration measurement / annotation** can mimic either sign: long
  labeled boxes may merge contours, overlap neighbours, or be preferentially
  labeled in dense stretches; subtype mix may make "long" name a subtype
  rather than effort. It predicts any-label placebo/pre-window elevation,
  neighbour duration/SNR clustering, and overlap-rule sensitivity.
- Other rivals: local co-activity, 0.400 s label dead-time, confusable or
  double-labeled pairs (Nana/Yosefa, Neo/Dana), SNR/repetition differences.

A positive primary alone cannot support effort; bias probes must fail to
explain it. A negative primary is only descriptively consistent with
bout-ending; verdict rules below govern.

## Data already looked at (disclosure)

- Repository summaries through H27, including H6/H10/H14/H16/H17/H21,
  H24 ending-drop (failed), H26 repetition (inconclusive), H27 wild ending
  (inconclusive), and H31 SNR audibility (inconclusive, our PR #28). Open
  PRs claim H28 order, H29 continuous timing, H30 Oltremare, H31 SNR;
  titles/summaries seen, H32 duplicates none. No prior test scored A's
  duration as exposure; duration was only a covariate in H24/H26/H31.
- S01 OpenWhistle classification unbalanced revision `1026daf811` export
  already downloaded outside repo for H24/H26/H31: `labels.csv` SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`.
  H32 needs `labels.csv` only; no audio read, no files redistributed.
- No H32 exposure–outcome table/count/model/plot inspected. Exposure,
  window, estimator, verdict rules fixed here. Validation/test were used
  by earlier experiments for other questions; held out from H32 fitting and
  choices, but not a fresh population or biological replication.

## Source

S01 OpenWhistle (Mustun et al., Dolphin Reef, Eilat), classification
unbalanced, revision `1026daf811`, CC BY 4.0; see
[sources/S01-openwhistle.md](../sources/S01-openwhistle.md) and
[S01 ledger](../SOURCES.md#s01).

## Unit, caller, listener, prediction moment

- Unit: one eligible labeled signature whistle A. Sessions primary unit of
  uncertainty; days checked. Bout clips are not independent.
- Caller: labeled signature type A, not a verified individual; Dana/Shy
  identity unresolved; a copy would carry A's label.
- Listener: any other labeled signature type B ≠ A same session. One
  hydrophone cannot show hearing; box duration is not verified effort.
- Prediction moment: A offset. Duration/SNR/history known by then.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Exposure: duration terciles frozen from train only, within A type
  (1/3, 2/3 quantiles of offset−onset among eligible train A of that type).
  Exposed: duration above upper cut. Comparison: at/below lower cut.
  Middle excluded primary, dose secondary. Fallback fixed now: type with
  <90 eligible train opportunities or non-increasing cuts uses overall
  train tercile cuts; script reports fallback types.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset, offset>onset;
  onset ≥10 s; offset+2 ≤ recording duration; known split/session/day;
  finite duration and SNR.
- Overlap primary: exclude A if another signature whistle overlaps A's box
  by ≥50% of shorter box. Lesser overlaps kept, removed in sensitivities.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes. Missing B label is not silence.

## Split and baseline

Published splits, sessions whole: train fits terciles + baseline;
validation+test scored once pooled; each reported separately as consistency.
Baseline ridge logistic (λ=1.0 standardized, intercept unpenalized) on train
eligible all terciles, duration excluded, predicting outcome from A type,
A SNR, session progress, other-type prior-60s count, same-type prior-10s
count, same-type [−60,−10)s count, log time since last cross-type onset
capped 300 s + none indicator, cross-type prior-10s count. Same rule refit
per control outcome. Report log-loss/Brier/calibration vs intercept/A-type.

## Estimator and uncertainty

Primary strata: held-out session × A-type with both arms. Residual
r=y−p (train baseline); stratum weight n1·n0/(n1+n0); adjusted RD weighted
mean residual difference; raw RD same with y. Session bootstrap 10,000,
seed 20261223, percentile 95% CI; day bootstrap likewise. Exposure
permutation within strata 20,000, two-sided + one-sided p. Equal-session
and equal-day RDs reported.

## Verdict rules

Meaningful positive RD ≥ +0.03.
- Supported only if RD ≥+0.03, session CI >0, one-sided perm p<0.05,
  validation and test RDs >0, all leave-one-session/day RDs >0, placebo
  and pre-window RDs < primary, cross-minus-same >0, pair exclusions >0,
  dose residual means short ≤ middle ≤ long, density-adjusted RD >0.
  Claim only "long duration predicts following labeled cross-type onset
  beyond stated rivals", not hearing/answering.
- Failed/refuted for meaningful effort effect if RD ≤0 and session CI
  upper <+0.03. Smaller/other-population effects not ruled out.
- Inconclusive otherwise, including abstention or bias probes plausibly
  explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose middle vs short, long vs short, residual ordering.
2. Continuous duration slope per +0.5 s, stratum-demeaned residuals.
3. Latency [0.5,1),[1,1.5),[1.5,2],(2,4],(4,8] s.
4. Placebo future (5,10] s (offset+10 inside recording; n reported).
5. Pre-window [offset−10, offset−5) s.
6. Same-type outcome [0.5,2] s; cross-minus-same.
7. Exposure permutation within strata.
8. B-pool circular shifts +30/+60 s modulo duration, raw RD.
9. Pair exclusions Nana–Yosefa, Neo–Dana, both, Nana/Yosefa as A or B.
10. No-overlap and clean-turn sensitivities (no other signature onset
    during A or [offset,offset+0.5); no same-type in [offset,first B)).
11. Leave-one-session/day/type ranges; validation vs test; per-type
    counts/contributions; counterexample sessions/types.
12. Exploratory: overall terciles, median split, quartile contrast,
    windows [0.5,1] and [0.5,4] s. Cannot rescue failure.
13. Bias probes: (a) any-label placebo/pre rates long vs short;
    (b) first-B duration and SNR after long vs short, placebo too;
    (c) baseline + local labeled density prior 60/10 s;
    (d) baseline + session-median duration/SNR;
    (e) subtype-adjusted baseline adding `whistle_type` indicators.
    Collapse/matching placebo keeps rivals live, effort unsupported.
14. B identity: train P(B|A) vs P(B|A,long), Laplace α=1, held-out
    log-loss gain bits/B with session CI, top-1 both.
15. Planted calibration δ 0/+0.03/+0.05 on primary strata; recovered
    means/SDs, share true +0.03 clearing +0.03 bar.
16. Independent plain-loop recount eligible/long/middle/short/outcomes/
    strata/raw RD; exact match required.
17. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h32_duration_effort.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies labels.csv SHA-256; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` not edited for H32.
