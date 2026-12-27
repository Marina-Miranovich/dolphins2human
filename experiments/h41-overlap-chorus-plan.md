# H41 plan (T02): same-type overlap chorus and next-type timing

Date: 2026-12-24. Status: plan committed before scoring exposure-outcome
relationships for H41.

## Question

Does a signature whistle A that is overlapped in time by another labeled
whistle of the **same signature type** predict a different signature type
starting 0.5-2.0 s after A ends, more often than a non-overlapped A,
beyond session/type/local activity/duration/SNR/habits?

Distinct from H4/H4o (whether onsets avoid falling inside another
whistle) and from H26 (same-type count in prior 10 s) / H38 (distinct
types in prior 120 s): here the exposure is simultaneous same-type
box overlap with A itself.

## Prediction, caller, listener, window, direction

- Feature: at A offset, exposed = at least one other labeled whistle of
  A's signature type whose box overlaps A's box by > 0 s (earlier or
  later onset; all earlier boxes scanned, not just the predecessor).
  Comparison = no same-type box overlap.
- Caller/listener: labeled signature types on one hydrophone, not
  verified callers/listeners; hearing is not shown. Same-type overlap
  may be two animals, one animal double-labeled, or merged contours.
- Outcome: first different labeled signature type starting in
  [offset+0.5, offset+2.0] s. Unit: one eligible A opportunity;
  contrast within session x A-type strata.
- Expected direction: exposed > comparison if same-type chorus marks
  social arousal / joint calling that draws another type.
- Strongest rivals: (1) dense-stretch annotation — overlap only occurs
  where annotators labeled densely, so neighbours are also labeled;
  (2) double-labeling of one contour (box overlap is not sound overlap,
  H10); (3) local activity / bout continuation, predicting same-type
  rather than cross-type onsets.

## Eligibility, abstention, score, split, failure

- Eligible A: signature type, finite onset/offset/SNR, duration > 0,
  onset >= 10 s into session (activity features), offset+2.0 <=
  recording duration. No max-overlap exclusion (overlap is exposure).
- Abstain (inconclusive) if primary strata have < 30 sessions,
  < 100 exposed, < 100 comparison, or < 20 outcomes — same-type
  overlap may be rare.
- Baseline: ridge logistic on train only (A type, duration, SNR,
  session progress, prior other/same/non-signature activity counts,
  log time since last cross-type onset; overlap excluded). Adjusted
  RD = strata-weighted mean residual difference.
- Split: published OpenWhistle splits; train fits baseline,
  validation+test scored once.
- Meaningful support: adjusted RD >= +0.03, session CI above 0,
  monotone dose (overlap count/fraction), cross-minus-same > 0,
  placebo/pre-window/any-label probes not explaining it.
  Failed: RD <= 0 with session CI upper < +0.03. Otherwise
  inconclusive (including abstention).

## Controls

Dose by same-type overlap count (0/1/>=2) and max overlap fraction
bands; continuous overlap fraction; latency bins; placebo (5,10] s;
pre-window; same-type outcome + cross-minus-same; any-label placebo;
permutation within strata; session and day bootstrap; validation/test
split; confusable-pair exclusions (Nana/Yosefa, Neo/Dana); clean-turn;
cross-type-overlap comparison arm (specificity); B-pool circular
shifts; leave-one-session/day/type; identity gain; planted +0.03
calibration; independent plain-loop recount scanning all earlier
boxes; two deterministic runs.

## Data already looked at

S01 labels were used for H24/H26/H31-H38; no H41 exposure-outcome
relationship has been inspected. Source S01 OpenWhistle
classification-unbalanced revision 1026daf811, labels.csv only,
CC BY 4.0, kept outside the repo.

Reproduce: `python3 -I experiments/h41_overlap_chorus.py "$D/S01/classification-unbalanced"`
