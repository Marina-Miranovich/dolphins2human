# H44 plan (T02): cross-type overlap and next-type timing — EXPLORATORY

Date: 2026-12-24. Status: plan committed before scoring H44's frozen
contrast, but the hypothesis itself was motivated by an exploratory
specificity contrast in H41 (cross-type-overlap-only vs no overlap,
adjusted RD +0.0565) computed on the same held-out labels. H44 is
therefore **exploratory / a sensitivity check on the data that suggested
it, not independent confirmation**. Confirmation needs sessions, animals
or a population this rule never saw.

## Question

Does a signature whistle A overlapped in time by a labeled whistle of a
**different signature type** (and no same-type overlap) predict another
different signature type starting 0.5-2.0 s after A ends, more often
than a non-overlapped A, beyond session/type/local activity/duration/
SNR/habits?

Distinct from H41 (same-type overlap, failed: RD -0.0481) — H44 promotes
H41's specificity arm to the primary exposure, with the exploratory
caveat above. Distinct from H4/H4o onset avoidance.

## Prediction, caller, listener, window, direction

- Feature: at A offset, exposed = at least one other labeled signature
  whistle of a different type whose box overlaps A's box by > 0 s, and
  no same-type box overlap (all earlier boxes scanned). Comparison =
  no labeled signature box overlap of any type. A with same-type overlap
  (with or without cross-type) is a separate dose/specificity arm, not
  in the primary contrast.
- Caller/listener: labeled signature types on one hydrophone, not
  verified callers/listeners; hearing is not shown. The overlapping
  different type may already be the "reply" — B must start after A ends,
  but exchange-in-progress is the strongest rival reading.
- Outcome: first different labeled signature type starting in
  [offset+0.5, offset+2.0] s (may be the overlapping type again or a
  third type; identity split reported). Unit: one eligible A
  opportunity; contrast within session x A-type strata.
- Expected direction: exposed > comparison if cross-type overlap marks
  an ongoing exchange that continues.
- Strongest rivals: (1) exchange already in progress / the overlapping
  partner simply continues (identity control: B = overlapping type vs
  third type); (2) dense-stretch annotation; (3) local activity.

## Eligibility, abstention, score, split, failure

- Eligible A: signature type, finite onset/offset/SNR, duration > 0,
  onset >= 60 s into session, offset+2.0 <= recording duration.
- Abstain (inconclusive) if primary strata have < 30 sessions,
  < 100 exposed, < 100 comparison, or < 20 outcomes.
- Baseline: ridge logistic on train only (A type, duration, SNR,
  session progress, prior other/same/non-signature activity counts,
  log time since last cross-type onset; overlap excluded). Adjusted
  RD = strata-weighted mean residual difference.
- Split: published OpenWhistle splits; train fits baseline,
  validation+test scored once. Same held-out labels as H41's
  exploratory contrast — see exploratory disclosure.
- Meaningful support (exploratory): adjusted RD >= +0.03, session CI
  above 0, monotone dose, cross-minus-same > 0, placebo/pre-window/
  any-label probes not explaining it, and B not wholly the overlapping
  partner continuing. Failed: RD <= 0 with session CI upper < +0.03.
  Otherwise inconclusive (including abstention). Even "support" here
  is exploratory until replicated on unseen data.

## Controls

Dose by cross-type overlap count (0/1/>=2) and overlap fraction;
same-type-overlap arm (H41 replication check); B identity split
(overlapping type vs third type); latency bins; placebo (5,10] s;
pre-window; same-type outcome + cross-minus-same; any-label placebo;
permutation within strata; session and day bootstrap; validation/test
split; confusable-pair exclusions (Nana/Yosefa, Neo/Dana); clean-turn;
B-pool circular shifts; leave-one-session/day/type; identity gain;
planted +0.03 calibration; independent plain-loop recount scanning all
earlier boxes; two deterministic runs.

## Data already looked at

S01 labels used for H24/H26/H31-H43; specifically H41's exploratory
cross-type-overlap contrast (+0.0565) on this held-out set motivated
H44. Source S01 OpenWhistle classification-unbalanced revision
1026daf811, labels.csv only, CC BY 4.0, kept outside the repo.

Reproduce: `python3 -I experiments/h44_cross_overlap.py "$D/S01/classification-unbalanced"`
