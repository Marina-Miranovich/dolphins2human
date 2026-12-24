# H37 plan (T02): does a type re-entering after a minute predict another type next?

Written 2026-12-23 before inspecting any relationship between the H37
same-type re-entry exposure defined below and a following whistle.
Track: [T02 whistle replies](../theories/current/whistle-replies.md).
This plan is the first commit on the research branch.

## Question and competing explanations

Does a signature whistle A whose previous same-type labeled onset was
at least 60 s earlier — while at least one *other* signature type was
labeled within the prior 60 s, so the session was vocally active and A
is a re-entry, not a bout opening — predict a different signature type
B starting 0.5–2.0 s after A ends more often than an A whose previous
same-type onset was 10–60 s earlier (also with another type labeled in
the prior 60 s), beyond session, A type, A duration, A SNR, recent
other-type activity, longer-run repetition/activity, session phase,
and each type's habits?

Distinct from earlier tests: H26 exposed on same-type repetition count
in the prior 10 s (insistence); H33 exposed on no labeled signature
onset of any type in the prior 60 s (bout initiation, adjusted RD
−0.0116). H37 requires the opposite of H33 on other types — another
type was labeled recently — and varies only how long *this* type was
absent.

- **Re-entry / returning caller** predicts a positive lift: a type
  absent for a minute while others whistled, then whistling again, is
  rejoining the exchange, so another type should start soon after,
  with the ≥60 s same-type-gap band above the 2–10 s and 10–60 s
  bands and a short-lag peak.
- **Peripheral / drifting caller** (strongest directional rival)
  predicts the opposite sign: a type absent for a minute may be far
  from the group or leaving, so cross-type onsets should be fewer
  after re-entry A despite recent other-type labels somewhere on the
  hydrophone.
- **Annotation coverage** can mimic re-entry: if the annotator missed
  or skipped same-type whistles for a minute and resumes at A,
  neighbours after A may be labeled more completely too. It predicts
  any-label placebo/pre-window elevation and neighbour duration/SNR
  clustering.
- Other rivals: local co-activity (recent other-type labels mean an
  active stretch with more chances for B), session phase, A
  duration/SNR/subtype mix (H32 duration RD was +0.0259), 0.400 s
  label dead-time, confusable or double-labeled pairs (Nana/Yosefa,
  Neo/Dana).

A positive primary alone cannot support re-entry; bias probes must
fail to explain it. A negative primary is only descriptively
consistent with the peripheral-caller rival; verdict rules govern.

## Data already looked at (disclosure)

- Repository summaries through H33, including H6/H10/H14/H16/H17/H21,
  H24 ending-drop (failed), H26 repetition (inconclusive), H31 SNR
  audibility (inconclusive), H32 duration effort (inconclusive,
  adjusted RD +0.0259), H33 bout initiation (inconclusive, −0.0116).
  Same-type prior gap appeared only inside baseline covariates
  (counts in fixed windows), never as the exposure with other-type
  activity required.
- S01 OpenWhistle classification unbalanced revision `1026daf811`
  export already downloaded outside the repo for earlier tests:
  `labels.csv` SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`.
  H37 needs `labels.csv` only; no audio read, no files redistributed.
- No H37 exposure–outcome table/count/model/plot inspected. Exposure,
  window, estimator, verdict rules fixed here. Validation/test were
  used by earlier experiments for other questions; held out from H37
  fitting and choices, but not a fresh population or replication.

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
  hydrophone cannot show hearing; a labeled same-type absence is not
  verified silence by that type.
- Prediction moment: A offset. Same-type gap, other-type recency,
  duration, SNR, history known by then.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Same-type gap: A onset minus the most recent prior labeled onset of
  A's own type in the same session. A with no prior same-type onset
  in the session abstains from the primary contrast (first appearance
  is a different question).
- Active-session requirement (both arms): at least one other-type
  labeled signature onset in `[A_onset−60, A_onset)`. This excludes
  H33 bout openings by construction.
- Exposed (re-entry): same-type gap ≥60 s. Comparison (recent
  same-type): same-type gap in [10, 60) s. Dose bands secondary,
  all with the active-session requirement: <2, [2,10), [10,60),
  ≥60 s; primary contrast frozen as above.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset,
  offset>onset; onset ≥60 s (full prior 60 s observed);
  offset+2 ≤ recording duration; known split/session/day; finite
  duration and SNR; prior same-type onset exists.
- Overlap primary: exclude A if another signature whistle overlaps
  A's box by ≥50% of the shorter box (scan all earlier boxes).
  Lesser overlaps kept, removed in sensitivities.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes. Missing B label is not silence.

## Split and baseline

Published splits, sessions whole: train fits baseline;
validation+test scored once pooled; each reported separately as
consistency. Baseline ridge logistic (λ=1.0 standardized, intercept
unpenalized) on train eligible all dose bands, same-type-gap exposure
excluded, predicting outcome from A type, A duration, A SNR, session
progress, recent other-type activity (other-type count and log time
since last other-type onset in prior 60 s; non-signature count prior
60 s), and longer-run history in [−180,−60) s: other-type count,
same-type count, non-signature count. Same-type counts inside the
prior 60 s are excluded because they deterministically encode the
exposure. Same rule refit per control outcome. Report
log-loss/Brier/calibration vs intercept/A-type.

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
  exclusions >0, dose residual mean for ≥60 s above both [2,10) and
  [10,60) bands, density/session-phase-adjusted RD >0, and any-label
  placebo RD < primary. Claim only "re-entry labeled A predicts
  following labeled cross-type onset beyond stated rivals", not
  hearing/answering/returning.
- Failed/refuted for meaningful re-entry effect if RD ≤0 and session
  CI upper <+0.03. Smaller/other-population effects not ruled out.
- Inconclusive otherwise, including abstention or bias probes
  plausibly explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose bands <2 / [2,10) / [10,60) / ≥60 s same-type gap: counts,
   rates, residual means; [2,10) and <2 each vs [10,60) adjusted RDs.
2. Continuous log same-type-gap slope (gap capped 600 s),
   stratum-demeaned residuals, per doubling of gap.
3. Latency [0.5,1),[1,1.5),[1.5,2],(2,4],(4,8] s.
4. Placebo future (5,10] s (offset+10 inside recording; n reported).
5. Pre-window [offset−10, offset−5) s.
6. Same-type outcome [0.5,2] s; cross-minus-same.
7. Exposure permutation within strata.
8. B-pool circular shifts +30/+60 s modulo duration, raw RD.
9. Pair exclusions Nana–Yosefa, Neo–Dana, both, Nana/Yosefa as A/B.
10. No-overlap and clean-turn sensitivities (no other signature onset
    during A or [offset,offset+0.5); no same-type in [offset,first B)).
11. Leave-one-session/day/type ranges; validation vs test; per-type
    counts/contributions; counterexample sessions/types.
12. Exploratory: gap thresholds 30 s (≥30 vs [10,30)) and 120 s
    (≥120 vs [10,60)), windows [0.5,1] and [0.5,4] s, and exposed
    without the active-session requirement (bout-opening overlap
    check vs H33). Cannot rescue failure.
13. Bias probes: (a) any-label placebo/pre rates exposed vs
    comparison; (b) first-B duration and SNR after exposed vs
    comparison, placebo too; (c) baseline + labeled density in
    [−180,−60) s and session labeled density; (d) baseline + session
    phase (progress²) and session-median duration/SNR; (e)
    subtype-adjusted baseline adding `whistle_type` indicators;
    (f) duration/SNR matching: session × type × train
    duration-tercile × SNR-tercile strata, and baseline +
    duration²/SNR². Collapse keeps rivals live, re-entry unsupported.
14. B identity: train P(B|A) vs P(B|A,exposed/comparison), Laplace
    α=1, held-out log-loss gain bits/B with session CI, top-1 both.
15. Planted calibration δ 0/+0.03/+0.05 on primary strata; recovered
    means/SDs, share true +0.03 clearing +0.03 bar.
16. Independent plain-loop recount eligible/exposed/comparison/dose
    bands/outcomes/strata/raw RD; exact match required.
17. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h37_same_type_reentry.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies labels.csv SHA-256; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` not edited for H37.
