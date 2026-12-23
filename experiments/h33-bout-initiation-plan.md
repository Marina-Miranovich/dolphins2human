# H33 plan (T02): does opening a bout predict another type next?

Written 2026-12-23 before inspecting any relationship between the H33
bout-initiation exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Question and competing explanations

Does a signature whistle A that opens a labeled bout — no labeled
signature onset in the prior 60 s — predict a different signature type B
starting 0.5–2.0 s after A ends more often than a mid-bout A whose
previous labeled signature onset was 10–60 s earlier, beyond session,
A type, A duration, A SNR, longer-run repetition/local activity, session
phase, and each type's habits?

- **Contact-call initiation** predicts a positive lift: an opening
  signature whistle after a quiet stretch is a bid to re-establish
  contact, so another type should start soon after, with the ≥60 s band
  above the 2–10 s and 10–60 s bands and a short-lag peak.
- **Isolation / annotation gap** (strongest directional rival) predicts
  the opposite sign: a lone labeled A may mean no dolphin is near, or
  the annotator was not labeling that stretch, so cross-type onsets
  should be fewer after bout-opening A.
- **Annotation-cluster restart** can mimic initiation: if the annotator
  resumes labeling at A, neighbours after A are more likely labeled too.
  It predicts any-label placebo/pre-window elevation, an effect
  concentrated where no label of any kind (including non-signature)
  precedes A, and neighbour duration/SNR clustering.
- Other rivals: local co-activity, session phase, A duration/SNR/subtype
  mix (H32 duration RD was +0.0259), 0.400 s label dead-time, confusable
  or double-labeled pairs (Nana/Yosefa, Neo/Dana).

A positive primary alone cannot support initiation; bias probes must
fail to explain it. A negative primary is only descriptively consistent
with isolation/annotation-gap; verdict rules below govern.

## Data already looked at (disclosure)

- Repository summaries through H27, including H6/H10/H14/H16/H17/H21,
  H24 ending-drop (failed), H26 repetition (inconclusive), H27 wild
  ending (inconclusive), H31 SNR audibility (inconclusive, our PR #28),
  H32 duration effort (inconclusive, adjusted RD +0.0259, our PR #29).
  Open PRs claim H28 order, H29 continuous timing, H30 Oltremare, H31
  SNR, H32 duration; titles/summaries seen, H33 duplicates none. H17
  scored unanswered-whistle repetition of A itself inside active
  stretches, not bout-opening A predicting a different type. Prior-gap
  quantities appeared only as baseline covariates, never as exposure.
- S01 OpenWhistle classification unbalanced revision `1026daf811` export
  already downloaded outside repo for H24/H26/H31/H32: `labels.csv`
  SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`.
  H33 needs `labels.csv` only; no audio read, no files redistributed.
- No H33 exposure–outcome table/count/model/plot inspected. Exposure,
  window, estimator, verdict rules fixed here. Validation/test were used
  by earlier experiments for other questions; held out from H33 fitting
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
  hydrophone cannot show hearing; a labeled gap is not verified silence.
- Prediction moment: A offset. Prior gap, duration, SNR, history known
  by then.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Prior gap: A onset minus the most recent prior labeled signature
  onset (any of the seven types, including A) in the same session; if
  none, gap is A onset (seconds of observed session before A).
- Exposed (bout-opening): prior gap ≥60 s. Comparison (mid-bout):
  prior gap in [10, 60) s. Dose bands secondary: <2, [2,10), [10,60),
  ≥60 s; primary contrast frozen as above.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset, offset>onset;
  onset ≥60 s (so the full prior 60 s is observed; session starts
  abstain); offset+2 ≤ recording duration; known split/session/day;
  finite duration and SNR.
- Overlap primary: exclude A if another signature whistle overlaps A's
  box by ≥50% of shorter box. Lesser overlaps kept, removed in
  sensitivities.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes. Missing B label is not silence.

## Split and baseline

Published splits, sessions whole: train fits baseline; validation+test
scored once pooled; each reported separately as consistency.
Baseline ridge logistic (λ=1.0 standardized, intercept unpenalized) on
train eligible all gap bands, prior-gap exposure excluded, predicting
outcome from A type, A duration, A SNR, session progress, and longer-run
history in [−180,−60) s before A onset: other-type count, same-type
count, non-signature count. Features that deterministically encode the
prior-60 s gap (prior-60/10 s counts, time since last onset) are
excluded from the primary baseline so they cannot absorb the exposure.
Same rule refit per control outcome. Report log-loss/Brier/calibration
vs intercept/A-type.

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
  dose residual mean for ≥60 s above both [2,10) and [10,60) bands,
  density/session-phase-adjusted RD >0, and the effect is not confined
  to the any-label-gap subgroup (annotation-restart probe: exposed A
  with a non-signature label in the prior 60 s also RD >0 vs comparison).
  Claim only "bout-opening labeled A predicts following labeled
  cross-type onset beyond stated rivals", not hearing/answering.
- Failed/refuted for meaningful initiation effect if RD ≤0 and session
  CI upper <+0.03. Smaller/other-population effects not ruled out.
- Inconclusive otherwise, including abstention or bias probes plausibly
  explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose bands <2 / [2,10) / [10,60) / ≥60 s: counts, rates, residual
   means; [2,10) and <2 each vs [10,60) adjusted RDs.
2. Continuous log prior-gap slope (gap capped 600 s), stratum-demeaned
   residuals, per doubling of gap.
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
12. Exploratory: gap thresholds 30 s (≥30 vs [10,30)) and 120 s
    (≥120 vs [10,60), onset ≥120 s subset), windows [0.5,1] and
    [0.5,4] s. Cannot rescue failure.
13. Bias probes: (a) any-label placebo/pre rates exposed vs comparison;
    (b) annotation-restart: exposed split by any label (incl.
    non-signature) in prior 60 s, each vs comparison; any-label prior
    gap bands; (c) first-B duration and SNR after exposed vs comparison,
    placebo too; (d) baseline + labeled density in [−180,−60) s and
    session labeled density; (e) baseline + session phase (progress²)
    and session-median duration/SNR; (f) subtype-adjusted baseline
    adding `whistle_type` indicators; (g) duration/SNR matching:
    session × type × train duration-tercile × SNR-tercile strata, and
    baseline + duration²/SNR². Collapse or restart-confinement keeps
    rivals live, initiation unsupported.
14. B identity: train P(B|A) vs P(B|A,exposed/comparison), Laplace α=1,
    held-out log-loss gain bits/B with session CI, top-1 both.
15. Planted calibration δ 0/+0.03/+0.05 on primary strata; recovered
    means/SDs, share true +0.03 clearing +0.03 bar.
16. Independent plain-loop recount eligible/exposed/comparison/dose
    bands/outcomes/strata/raw RD; exact match required.
17. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h33_bout_initiation.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies labels.csv SHA-256; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` not edited for H33.
