# H35 plan (T02): does a wider pitch sweep predict another type next?

Written 2026-12-23 before inspecting any relationship between the H35
frequency-modulation (FM) extent exposure defined below and a following
whistle. Track: [T02 whistle replies](../theories/current/whistle-replies.md).
This plan is the first commit on the research branch.

## Question and competing explanations

Does a signature whistle A with a wide frequency-modulation extent —
robust f0 range in its type's train upper tercile — predict a different
signature type B starting 0.5–2.0 s after A ends more often than a
narrow-extent A at or below its type's lower tercile cut, beyond
session, A type, A duration, A SNR, local activity/repetition, and each
type's habits?

- **Exaggerated / effortful rendition as solicitation** predicts a
  positive lift: a wider-than-usual sweep for that type is a more
  salient, effortful rendition, so another type should start soon
  after, with monotone dose across terciles and a short-lag peak.
  Distinct from H24 (ending pitch *drop* as turn-yielding cue, failed),
  H32 (box *duration* effort, inconclusive), H31 (SNR audibility), and
  a net-sweep direction cue (start-to-end signed change): extent is
  unsigned range, so a hump and a monotone sweep of equal range count
  alike.
- **Tracker / annotation artefact** (strongest rival): wide measured
  extent can come from f0 tracker jumps, harmonics, a second whistle
  inside A's box, or merged contours — all likelier in dense, active
  stretches where a following labeled B is also likelier. It predicts
  any-label placebo/pre-window elevation, same-type elevation at least
  as large, neighbour SNR/duration clustering, and collapse under
  stricter f0 confidence / `f0_ok` / no-overlap restrictions.
- **Subtype mix**: extent may proxy whistle subtype (e.g. full vs
  partial Luna renditions); a subtype-adjusted baseline should not
  erase a real rendition effect.
- Other rivals: duration (longer whistles can sweep farther; H32 RD
  +0.0259), SNR (clearer clips track wider), local co-activity,
  0.400 s label dead-time, confusable pairs (Nana/Yosefa, Neo/Dana).

A positive primary alone cannot support solicitation; bias probes must
fail to explain it.

## Data already looked at (disclosure)

- Repository summaries through H33 merged (upstream main `ac529c0`),
  including H15 ending-drop feature, H21 f0 tracker audit (48.3% of
  tested clips had substantial `f0.csv` tracker errors), H24 ending
  drop (failed; its placebo ≥3 st rise was +0.0129), H26 repetition,
  H31 SNR, H32 duration, H33 bout initiation (all inconclusive).
  H34/H36/H37 are claimed by parallel local work; H35 duplicates none
  of H24/H31/H32/H33 and is unsigned extent, not net sweep.
- S01 OpenWhistle classification unbalanced revision `1026daf811`
  export already downloaded outside repo: `labels.csv` SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
  `f0.csv` SHA-256
  `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`.
  No audio read, no files redistributed.
- No H35 exposure–outcome table/count/model/plot inspected. Exposure,
  window, estimator, verdict rules fixed here. Validation/test were
  used by earlier experiments for other questions; held out from H35
  fitting and choices, but not a fresh population.

## Source

S01 OpenWhistle (Mustun et al., Dolphin Reef, Eilat), classification
unbalanced, revision `1026daf811`, CC BY 4.0; see
[sources/S01-openwhistle.md](../sources/S01-openwhistle.md) and
[S01 ledger](../SOURCES.md#s01).

## Unit, caller, listener, prediction moment

- Unit: one eligible labeled signature whistle A. Sessions primary
  unit of uncertainty; days checked. Bout clips are not independent.
- Caller: labeled signature type A, not a verified individual;
  Dana/Shy identity unresolved; a copy would carry A's label.
- Listener: any other labeled signature type B ≠ A same session. One
  hydrophone cannot show hearing; missing labels are not silence.
- Prediction moment: A offset. Extent, duration, SNR, history known
  by then.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- FM extent: from `f0.csv` frames with `f0_conf ≥ 0.2`, H15 causal
  despiking + 20 ms backward-median contour (as in H24); extent =
  95th − 5th percentile of contour semitones. Abstain if the contour
  cannot be built (<5 confident frames, <0.200 s span, <11 bins).
- Tercile cuts per A type from train eligible A; a type with <30 train
  eligible uses overall train cuts (reported). Exposed: extent above
  upper cut. Comparison: extent at or below lower cut. Middle tercile
  is dose only.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset,
  offset>onset; onset ≥60 s; offset+2 ≤ recording duration; known
  split/session/day; finite duration and SNR; FM extent defined.
- Overlap primary: exclude A if another signature whistle overlaps
  A's box by ≥50% of shorter box, scanning **all** earlier boxes
  (a long earlier box can overlap even when the preceding box ends
  before A starts). Lesser overlaps kept, removed in sensitivities.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes.

## Split and baseline

Published splits, sessions whole: train fits tercile cuts and baseline;
validation+test scored once pooled; each reported separately.
Baseline ridge logistic (λ=1.0 standardized, intercept unpenalized) on
train eligible all terciles, FM extent excluded, predicting outcome
from A type, A duration, A SNR, session progress, and history:
other-type count prior 60 s, same-type counts prior 10 s and
[−60,−10) s, log time since last cross-type onset (+ none-yet flag),
cross-type count prior 10 s. Same rule refit per control outcome.
Report log-loss/Brier/calibration vs intercept/A-type.

## Estimator and uncertainty

Primary strata: held-out session × A-type with both arms. Residual
r=y−p (train baseline); stratum weight n1·n0/(n1+n0); adjusted RD
weighted mean residual difference; raw RD same with y. Session
bootstrap 10,000, seed 20261223, percentile 95% CI; day bootstrap
likewise. Exposure permutation within strata 20,000, two-sided +
one-sided p. Equal-session and equal-day RDs reported.

## Verdict rules

Meaningful positive RD ≥ +0.03.
- Supported only if RD ≥+0.03, session CI >0, one-sided perm p<0.05,
  validation and test RDs >0, all leave-one-session/day RDs >0,
  placebo and pre-window RDs < primary, cross-minus-same >0, pair
  exclusions >0, dose residual means monotone across terciles,
  subtype-adjusted RD >0, and stricter-f0 sensitivities
  (`f0_ok`-only, conf ≥0.3) RD >0. Claim only "wide-extent labeled A
  predicts following labeled cross-type onset beyond stated rivals",
  not hearing/answering/intent.
- Failed/refuted for meaningful solicitation effect if RD ≤0 and
  session CI upper <+0.03. Smaller/other-population effects not
  ruled out.
- Inconclusive otherwise, including abstention or bias probes
  plausibly explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose terciles: counts, rates, residual means; middle vs lower RD.
2. Continuous extent slope, stratum-demeaned residuals, per +3 st.
3. Latency [0.5,1),[1,1.5),[1.5,2],(2,4],(4,8] s.
4. Placebo future (5,10] s; pre-window [offset−10, offset−5) s.
5. Same-type outcome [0.5,2] s; cross-minus-same.
6. Exposure permutation within strata.
7. B-pool circular shifts +30/+60 s modulo duration, raw RD.
8. Pair exclusions Nana–Yosefa, Neo–Dana, both, Nana/Yosefa as A/B.
9. No-overlap and clean-turn sensitivities.
10. Leave-one-session/day/type ranges; validation vs test; per-type
    counts/contributions; counterexample sessions/types.
11. Exploratory: conf ≥0.1 / ≥0.3, `f0_ok`-only, raw max−min extent,
    90th−10th percentile extent, windows [0.5,1] and [0.5,4] s.
    Cannot rescue failure.
12. Bias probes: any-label placebo/pre rates; first-B duration/SNR
    after exposed vs comparison (placebo too); baseline + session
    labeled density and session-median duration/SNR; subtype-adjusted
    baseline; duration/SNR-tercile matching strata; baseline +
    duration²/SNR². Collapse keeps artefact rival live.
13. B identity: train P(B|A) vs P(B|A,exposed/comparison), Laplace
    α=1, held-out log-loss gain bits/B with session CI, top-1 both.
14. Planted calibration δ 0/+0.03/+0.05 on primary strata.
15. Independent plain-loop recount eligible/exposed/comparison/dose/
    outcomes/strata/raw RD, scanning all earlier boxes; exact match.
16. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h35_fm_extent.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies both SHA-256s; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` not edited for H35.
