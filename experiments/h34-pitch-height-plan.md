# H34 plan (T02): does a higher-pitched signature whistle predict another type next?

Written 2026-12-23 before inspecting any relationship between the H34
pitch-height exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Question and competing explanations

Does a signature whistle A whose median f0 is in its type's upper tercile
predict a different signature type B starting 0.5–2.0 s after A ends more
often than A in the lower tercile, beyond session, A type, local activity,
A duration, A SNR, repetition, and each type's habits?

- **Pitch-height salience / solicitation** predicts a positive lift: a
  higher-than-usual rendition for that type may stand out to listeners or
  mark a stronger bid for a reply, with dose low < middle < high and a
  short-lag peak.
- **Subtype / identity marking** (strongest rival) predicts any apparent
  lift is carried by subtype mix: within-type pitch height may name a
  subtype or a different individual sharing the type label, not a
  rendition-level cue. It predicts collapse under subtype adjustment and
  no cross-minus-same advantage.
- **Tracker / annotation measurement** can mimic either sign: median f0
  from `f0.csv` suffers octave/harmonic errors (H21: tracker error is
  common), and clear, high-SNR clips may be preferentially labeled with
  their neighbours. It predicts any-label placebo/pre-window elevation,
  neighbour pitch/SNR clustering, and sensitivity to the f0 confidence
  threshold and `f0_ok` flag.
- Other rivals: local co-activity, 0.400 s label dead-time, confusable or
  double-labeled pairs (Nana/Yosefa, Neo/Dana), duration/SNR/repetition
  differences (H31/H32 exposures are covariates here, not the exposure).

A positive primary alone cannot support salience; bias probes must fail to
explain it. A negative primary is only descriptively consistent with
high renditions closing bouts; verdict rules below govern.

## Data already looked at (disclosure)

- Repository summaries through H33, including H16 acoustic marks (pitch
  differences between pair members, null vs tight twins — not A's pitch
  height as exposure), H21 tracker audit, H24 ending-drop (failed), H26
  repetition, H31 SNR audibility, H32 duration effort, H33 bout
  initiation (all inconclusive, merged PRs #28–#30). No prior test scored
  A's within-type median-f0 tercile as the exposure; pitch entered only
  as pair-difference marks (H16) or ending drop (H24).
- S01 OpenWhistle classification unbalanced revision `1026daf811` export
  already downloaded outside repo for earlier rounds: `labels.csv`
  SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
  `f0.csv` SHA-256
  `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`.
  No audio read, no files redistributed.
- No H34 exposure–outcome table/count/model/plot inspected. Exposure,
  window, estimator, verdict rules fixed here. Validation/test were used
  by earlier experiments for other questions; held out from H34 fitting
  and choices, but not a fresh population or biological replication.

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
  hydrophone cannot show hearing; median f0 is not verified pitch height
  as heard by another dolphin.
- Prediction moment: A offset. Pitch/duration/SNR/history known by then.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Pitch height: median `f0_hz` over frames with `f0_conf >= 0.2`; A needs
  at least 5 such frames or it abstains (excluded, counted).
- Exposure: pitch terciles frozen from train only, within A type
  (1/3, 2/3 quantiles of median f0 among eligible train A of that type).
  Exposed: median f0 above upper cut. Comparison: at/below lower cut.
  Middle excluded primary, dose secondary. Fallback fixed now: type with
  <90 eligible train opportunities or non-increasing cuts uses overall
  train tercile cuts; script reports fallback types.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset, offset>onset;
  onset ≥10 s; offset+2 ≤ recording duration; known split/session/day;
  finite duration and SNR; pitch height defined as above.
- Overlap primary: exclude A if another signature whistle overlaps A's box
  by ≥50% of shorter box (scan ALL earlier boxes, per H32 fix). Lesser
  overlaps kept, removed in sensitivities.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes. Missing B label is not silence.

## Split and baseline

Published splits, sessions whole: train fits terciles + baseline;
validation+test scored once pooled; each reported separately as consistency.
Baseline ridge logistic (λ=1.0 standardized, intercept unpenalized) on train
eligible all terciles, pitch excluded, predicting outcome from A type,
log duration, A SNR, session progress, other-type prior-60s count, same-type
prior-10s count, same-type [−60,−10)s count, log time since last cross-type
onset capped 300 s + none indicator, cross-type prior-10s count. Same rule
refit per control outcome. Report log-loss/Brier/calibration vs
intercept/A-type.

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
  dose residual means low ≤ middle ≤ high, density-adjusted RD >0.
  Claim only "higher median f0 predicts following labeled cross-type onset
  beyond stated rivals", not hearing/answering.
- Failed/refuted for meaningful pitch-height effect if RD ≤0 and session
  CI upper <+0.03. Smaller/other-population effects not ruled out.
- Inconclusive otherwise, including abstention or bias probes plausibly
  explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose middle vs low, high vs low, residual ordering.
2. Continuous pitch slope per +1 semitone (12·log2 median f0), stratum-
   demeaned residuals.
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
    windows [0.5,1] and [0.5,4] s, f0_conf thresholds 0.1/0.3,
    `f0_ok`-only subset, mean-f0 exposure. Cannot rescue failure.
13. Bias probes: (a) any-label placebo/pre rates high vs low;
    (b) first-B median f0, duration and SNR after high vs low, placebo too;
    (c) baseline + local labeled density prior 60/10 s;
    (d) baseline + session-median pitch/SNR;
    (e) subtype-adjusted baseline adding `whistle_type` indicators.
    Collapse/matching placebo keeps rivals live, salience unsupported.
14. B identity: train P(B|A) vs P(B|A,high), Laplace α=1, held-out
    log-loss gain bits/B with session CI, top-1 both.
15. Planted calibration δ 0/+0.03/+0.05 on primary strata; recovered
    means/SDs, share true +0.03 clearing +0.03 bar.
16. Independent plain-loop recount eligible/high/middle/low/outcomes/
    strata/raw RD; exact match required. Overlap scan checks ALL earlier
    boxes (H32 lesson).
17. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h34_pitch_height.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies labels.csv and f0.csv SHA-256; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` not edited for H34.
