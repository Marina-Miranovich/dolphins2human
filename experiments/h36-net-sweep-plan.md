# H36 plan (T02): does net sweep direction predict another type next?

Written 2026-12-23 before inspecting any relationship between the H36
net-sweep exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Question and competing explanations

Does a signature whistle A whose pitch ends net higher than it started —
strongly upsweeping relative to its own type — predict a different
signature type B starting 0.5–2.0 s after A ends more often than a
relatively downsweeping A, beyond session, A type, local activity, A
duration, A SNR, repetition, and each type's habits?

- **Rising-contour solicitation** predicts a positive lift: a whistle
  that climbs overall may function like a question or contact bid, so
  another type should start soon after, with dose downsweeping ≤ middle
  ≤ upsweeping and a short-lag peak.
- **Falling-contour turn-yielding** (strongest directional rival)
  predicts the opposite sign: H15/H24 studied a final pitch drop as an
  ending cue; if listeners use contour direction at all, a net-falling
  whistle may be the one that yields the floor, so cross-type onsets
  should be fewer after upsweeping A.
- **Contour measurement / subtype mix** can mimic either sign: net sweep
  from `f0.csv` mixes true contour shape, subtype, merged or truncated
  boxes, and tracker error (H21: 48.3% of test clips had substantial
  tracker errors). It predicts any-label placebo/pre-window elevation,
  neighbour duration/SNR clustering, and collapse under subtype,
  start-pitch, ending-drop, or FM-extent adjustment.
- Other rivals: local co-activity, 0.400 s label dead-time, confusable
  or double-labeled pairs (Nana/Yosefa, Neo/Dana), duration/SNR/
  repetition differences (H32 duration RD was +0.0259).

Distinctness: H24 scored a frozen ≥3.0-semitone drop below the opening
median at any later bin (final-drop cue), not net first-to-last change;
H15 forecast A's own ending. No prior test on main `ac529c0` scored net
sweep direction as a reply exposure. A positive primary alone cannot
support solicitation; bias probes must fail to explain it. A negative
primary is only descriptively consistent with turn-yielding; verdict
rules below govern.

## Data already looked at (disclosure)

- Repository summaries through H33, including H6/H10/H14/H16/H17/H21,
  H24 ending-drop (failed), H26 repetition (inconclusive), H31 SNR
  audibility (inconclusive, PR #28), H32 duration effort (inconclusive,
  adjusted RD +0.0259, PR #29), H33 bout initiation (inconclusive,
  adjusted RD −0.0116, PR #30). H34/H35 are assigned in parallel by the
  contributor (H35: FM extent); titles only, H36 duplicates neither.
  Contour direction appeared only descriptively (type shapes, H14
  rising/falling shares), never as a reply exposure.
- S01 OpenWhistle classification unbalanced revision `1026daf811` export
  already downloaded outside repo for H24/H26/H31–H33: `labels.csv`
  SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
  `f0.csv` SHA-256
  `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`.
  No audio read, no files redistributed.
- No H36 exposure–outcome table/count/model/plot inspected. Exposure,
  window, estimator, verdict rules fixed here. Validation/test were used
  by earlier experiments for other questions; held out from H36 fitting
  and choices, but not a fresh population or biological replication.

## Source

S01 OpenWhistle (Mustun et al., Dolphin Reef, Eilat), classification
unbalanced, revision `1026daf811`, CC BY 4.0; see
[sources/S01-openwhistle.md](../sources/S01-openwhistle.md) and
[S01 ledger](../SOURCES.md#s01).

## Unit, caller, listener, prediction moment

- Unit: one eligible labeled signature whistle A. Sessions primary unit
  of uncertainty; days checked. Bout clips are not independent.
- Caller: labeled signature type A, not a verified individual; Dana/Shy
  identity unresolved; a copy would carry A's label.
- Listener: any other labeled signature type B ≠ A same session. One
  hydrophone cannot show hearing; net sweep is a tracker-derived label
  property, not verified perceived pitch.
- Prediction moment: A offset. Full contour, duration, SNR, history
  known by then.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Contour: H15/H24 causal cleaning exactly — `f0.csv` frames with
  `f0_conf ≥ 0.2`, `f0_hz > 0`; semitones re 1 kHz; despiking (accept
  within 4.0 st of last accepted, else pending accepted only if the next
  sample agrees within 2.0 st); 20 ms backward-window median bins,
  empty bins forward-filled. Abstain if <5 cleaned samples, cleaned span
  <0.200 s, or <11 bins.
- Net sweep (semitones): median pitch of the last quarter of contour
  bins minus median pitch of the first quarter (quarter = max(1,
  floor(n_bins/4)) bins each end).
- Exposure: net-sweep terciles frozen from train only, within A type
  (1/3, 2/3 quantiles among eligible train A of that type). Exposed
  (upsweeping): net sweep above upper cut. Comparison (downsweeping):
  at/below lower cut. Middle excluded primary, dose secondary. Fallback
  fixed now: type with <90 eligible train opportunities or
  non-increasing cuts uses overall train tercile cuts; script reports
  fallback types.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset, offset>onset;
  onset ≥10 s; offset+2 ≤ recording duration; known split/session/day;
  finite duration and SNR; non-abstaining contour.
- Overlap primary: exclude A if another signature whistle overlaps A's
  box by ≥50% of shorter box. Lesser overlaps kept, removed in
  sensitivities.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes. Missing B label is not silence.

## Split and baseline

Published splits, sessions whole: train fits terciles + baseline;
validation+test scored once pooled; each reported separately as
consistency. Baseline ridge logistic (λ=1.0 standardized, intercept
unpenalized) on train eligible all terciles, net sweep excluded,
predicting outcome from A type, A duration, A SNR, session progress,
other-type prior-60s count, same-type prior-10s count, same-type
[−60,−10)s count, log time since last cross-type onset capped 300 s +
none indicator, cross-type prior-10s count. Same rule refit per control
outcome. Report log-loss/Brier/calibration vs intercept/A-type.

## Estimator and uncertainty

Primary strata: held-out session × A-type with both arms. Residual
r=y−p (train baseline); stratum weight n1·n0/(n1+n0); adjusted RD
weighted mean residual difference; raw RD same with y. Session bootstrap
10,000, seed 20261223, percentile 95% CI; day bootstrap likewise.
Exposure permutation within strata 20,000, two-sided + one-sided p.
Equal-session and equal-day RDs reported.

## Verdict rules

Meaningful positive RD ≥ +0.03.
- Supported only if RD ≥+0.03, session CI >0, one-sided perm p<0.05,
  validation and test RDs >0, all leave-one-session/day RDs >0, placebo
  and pre-window RDs < primary, cross-minus-same >0, pair exclusions >0,
  dose residual means downsweeping ≤ middle ≤ upsweeping,
  density-adjusted RD >0, and ending-drop/FM-extent/start-pitch-adjusted
  RDs >0. Claim only "net upsweep predicts following labeled cross-type
  onset beyond stated rivals", not hearing/answering.
- Failed/refuted for meaningful solicitation effect if RD ≤0 and
  session CI upper <+0.03. Smaller/other-population effects not ruled
  out.
- Inconclusive otherwise, including abstention or bias probes plausibly
  explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose middle vs downsweeping, upsweeping vs downsweeping, residual
   ordering.
2. Continuous net-sweep slope per +3 semitones, stratum-demeaned
   residuals.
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
    windows [0.5,1] and [0.5,4] s, first/last-100 ms net-sweep
    definition, `f0_conf ≥ 0.5` contour. Cannot rescue failure.
13. Bias probes: (a) any-label placebo/pre rates upsweeping vs
    downsweeping; (b) first-B duration and SNR after upsweeping vs
    downsweeping, placebo too; (c) baseline + local labeled density
    prior 60/10 s; (d) baseline + session-median duration/SNR;
    (e) subtype-adjusted baseline adding `whistle_type` indicators;
    (f) baseline + H24 ending-drop indicator and max drop; (g) baseline
    + FM extent (max−min contour pitch); (h) baseline + start pitch
    (first-quarter median) and contour-bin count. Collapse under
    (e)–(h) keeps subtype/tracker rivals live, solicitation unsupported.
14. B identity: train P(B|A) vs P(B|A,exposed/comparison), Laplace α=1,
    held-out log-loss gain bits/B with session CI, top-1 both.
15. Planted calibration δ 0/+0.03/+0.05 on primary strata; recovered
    means/SDs, share true +0.03 clearing +0.03 bar.
16. Independent plain-loop recount eligible/exposed/comparison/middle/
    outcomes/strata/raw RD (recomputing contours and terciles without
    shared code); exact match required.
17. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h36_net_sweep.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies labels.csv and f0.csv SHA-256; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` not edited for H36.
