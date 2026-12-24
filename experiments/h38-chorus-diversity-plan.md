# H38 plan (T02): does chorus diversity predict another type next?

Written 2026-12-23 before inspecting any relationship between the H38
chorus-diversity exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Amendment 2026-12-23 (feasibility, before outcome scoring)

The original prior-10 s exposure almost never occurs in the labeled
data: a first run crashed on empty primary strata after printing only
attrition counts (held-out exposed 3, D=2 45, comparison 2,019; no
exposure-outcome contrast, RD, or outcome-by-arm count was printed or
inspected). Exposure counts alone (no outcomes) for wider windows:
prior-60 s held-out D>=3 about 71, still below the 100-exposed
abstention floor; prior-120 s about 137. The chorus window is therefore
amended to the prior 120 s (a bout-scale social-engagement window),
keeping D>=3 vs D<=1, the +0.03 bar, estimator, controls and verdict
rules unchanged, with total-activity adjustment now on prior-120 s
counts and longer-run history in [-300,-120) s. Activity-matching bins
become train terciles of the total prior-120 s count. Everything below
reads with 120 s in place of 10 s for the chorus/activity window.

## Question and competing explanations

Does a signature whistle A preceded in the prior 120 s by at least three
distinct other signature types predict a different signature type B
starting 0.5–2.0 s after A ends more often than an A preceded by at most
one distinct other type, beyond session, A type, total local activity
count, A duration, A SNR, longer-run history, and each type's habits?

- **Chorus / social facilitation** predicts a positive lift: when several
  different types have just whistled, more animals are vocally engaged,
  so another type should start soon after A, with the ≥3 band above the
  2 and ≤1 bands and a short-lag peak.
- **Total local activity** (strongest rival) predicts the same raw sign
  with no diversity effect: ≥3 distinct types requires at least three
  other onsets, so exposed A sits in denser stretches where any next
  onset is likelier. The primary baseline therefore adjusts for the
  total prior-120 s signature count (and same-type count), and an
  activity-matched sensitivity is required for support. A no-activity
  baseline is reported only to show attenuation.
- **Annotation density** can mimic facilitation: annotators label more
  completely in dense, clear stretches. It predicts any-label
  placebo/pre-window elevation, same-type elevation matching cross-type,
  and neighbour duration/SNR clustering.
- Other rivals: session phase, A duration/SNR/subtype mix (H32 duration
  RD was +0.0259), repetition of A itself (H26 inconclusive), 0.400 s
  label dead-time, confusable or double-labeled pairs (Nana/Yosefa,
  Neo/Dana).

A positive primary alone cannot support chorus diversity; the activity
and annotation probes must fail to explain it.

## Data already looked at (disclosure)

- Repository summaries through H33 on upstream `main` (`ac529c0`),
  including H6/H10/H14/H16/H17/H21, H24 ending-drop (failed), H26
  repetition (inconclusive), H28 whistle order, H31 SNR audibility
  (inconclusive), H32 duration effort (inconclusive, adjusted RD
  +0.0259), H33 bout initiation (inconclusive, adjusted RD −0.0116).
  No chorus/distinct-type-count exposure test exists on `main`; H38
  duplicates none of these. Prior local counts appeared only as baseline
  covariates, never as a distinct-type exposure.
- S01 OpenWhistle classification unbalanced revision `1026daf811` export
  already downloaded outside repo for H24/H26/H31–H33: `labels.csv`
  SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`.
  H38 needs `labels.csv` only; no audio read, no files redistributed.
- No H38 exposure–outcome table/count/model/plot inspected. Exposure,
  window, estimator, verdict rules fixed here. Validation/test were used
  by earlier experiments for other questions; held out from H38 fitting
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
- Prediction moment: A offset. Prior chorus, duration, SNR, history
  known by then.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Diversity D: number of distinct signature types other than A with at
  least one labeled onset in `[A_onset−120, A_onset)` s, same session.
- Exposed (diverse chorus): D ≥ 3. Comparison (sparse chorus): D ≤ 1.
  Dose bands secondary: D = 0, 1, 2, ≥3; primary contrast frozen above.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset, offset>onset;
  onset ≥120 s (so the full prior 120 s is observed; session starts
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
train eligible all D bands, D itself excluded, predicting outcome from
A type, A duration, A SNR, session progress, total prior-120 s signature
onset count, same-type prior-120 s count, non-signature prior-120 s count,
and longer-run history in [−300,−120) s before A onset: other-type count,
same-type count, non-signature count. The total-count terms are the key
rival adjustment: diversity must predict beyond how much whistling
preceded A. Same rule refit per control outcome. Report
log-loss/Brier/calibration vs intercept/A-type.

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
  dose residual mean for D≥3 above both D=2 and D≤1 bands, and
  activity-matched, density-adjusted and session-phase-adjusted RDs >0.
  Claim only "diverse-chorus labeled A predicts following labeled
  cross-type onset beyond stated rivals", not hearing/answering.
- Failed/refuted for meaningful chorus-diversity effect if RD ≤0 and
  session CI upper <+0.03. Smaller/other-population effects not ruled
  out.
- Inconclusive otherwise, including abstention or activity/annotation
  probes plausibly explaining a positive primary.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose bands D=0/1/2/≥3: counts, rates, residual means; D=2 vs D≤1
   and D≥3 vs D=1 adjusted RDs.
2. Continuous D slope (D capped at 6), stratum-demeaned residuals, per
   additional distinct type.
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
12. Exploratory: D≥4 vs D≤1, D≥2 vs D≤1, outcome windows [0.5,1] and
    [0.5,4] s. Cannot rescue failure.
13. Rival/bias probes: (a) no-activity baseline (total/same/non-signature
    prior-120 s counts dropped) to show attenuation; (b) activity
    matching: session × type × total-prior-120 s count train-tercile bin
    strata; (c) any-label placebo/pre adjusted RDs; (d) first-B duration
    and SNR after exposed vs comparison, placebo too; (e) baseline +
    labeled density in [−300,−120) s and session labeled density;
    (f) baseline + session phase (progress²) and session-median
    duration/SNR; (g) subtype-adjusted baseline adding `whistle_type`
    indicators; (h) duration/SNR matching: session × type × train
    duration-tercile × SNR-tercile strata, and baseline +
    duration²/SNR²; (i) share of first B whose type was in the prior
    chorus, exposed vs comparison (descriptive). Collapse under activity
    matching or annotation probes keeps rivals live, diversity
    unsupported.
14. B identity: train P(B|A) vs P(B|A,exposed/comparison), Laplace α=1,
    held-out log-loss gain bits/B with session CI, top-1 both.
15. Planted calibration δ 0/+0.03/+0.05 on primary strata; recovered
    means/SDs, share true +0.03 clearing +0.03 bar.
16. Independent plain-loop recount eligible/exposed/comparison/dose
    bands/outcomes/strata/raw RD; exact match required.
17. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/h38_chorus_diversity.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas; verifies labels.csv SHA-256; ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change expected; timing alone passes no REPLY check.
`assets/progress.json` not edited for H38.
