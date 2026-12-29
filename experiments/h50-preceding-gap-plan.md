# H50 plan: preceding moderate gap (T02, 2026-12-25)

## Question

If a signature whistle A arrives after a moderate labeled gap — no
labeled signature onset 2–10 s before A's onset, but one 10–60 s
before (most recent prior labeled signature onset (10, 60] s earlier)
— does a different labeled signature type B start 0.5–2.0 s after A
ends more often than after A in dense flow (previous labeled signature
onset < 2 s before A's onset)? A "re-engagement after a pause"
account predicts yes: the group is demonstrably present (a whistle
10–60 s ago) but not mid-chorus, so A may restart an exchange.
Dense-flow continuation predicts the opposite.

Distinctness: H33 tested bout initiation (no labeled onset in prior
60 s vs previous onset 10–60 s earlier) and H46 tested exchange
underway (cross-type onset within prior 2 s vs none in prior 10 s).
H50 inverts the comparison: moderate-gap A (prior onset (10, 60] s,
any type) against dense-flow A (prior onset < 2 s, any type), with
the [2, 10] s band as dose. H33's dose residuals already lean
against this direction; H50 is the direct preregistered contrast.

## Prediction, stated before scoring

- Feature: `prior_gap`, seconds from the most recent prior labeled
  signature onset (any type, including A) in the session to A's
  onset; no prior onset is its own category.
- Exposed (moderate gap): prior onset exists and 10 < prior_gap
  <= 60 s (equivalently none in [2, 10] s before A and at least one
  in (10, 60] s). Comparison (dense flow): prior_gap < 2 s. Dose
  bands: <2 / [2, 10] / (10, 60] / >60-or-none.
- Prediction moment: A offset. Caller: labeled signature type A
  (types, not verified dolphins; Dana/Shy unresolved). Listener:
  unknown; one hydrophone cannot show hearing.
- Outcome: a different labeled signature type B with onset in
  [offset+0.5, offset+2.0] s.
- Direction: exposed > comparison; meaningful lift adjusted
  RD >= +0.03.
- Strongest rival: annotation density / local labeled activity —
  dense-flow A sits in busy, well-labeled stretches where any next
  label is likelier, and a labeled gap may be annotator non-coverage
  rather than quiet. Missing labels are not silence.

## Eligibility and abstention

Signature A with finite onset/offset/SNR, offset > onset,
onset >= 60 s (prior 60 s observed), offset+2 <= recording duration,
max overlap fraction with any other signature box < 0.5 (all earlier
boxes scanned). Abstain (verdict inconclusive) if primary strata
have < 30 sessions, < 100 exposed, < 100 comparison, or < 20
outcomes.

## Score and comparison

Within session x A-type strata, harmonic-weighted risk difference of
residuals from a ridge logistic baseline fitted on train sessions
only. Baseline features exclude anything encoding the prior-60 s gap:
A type, duration, SNR, session progress, cross/same/NSW counts
60–180 s before A. Held-out validation+test scored once. Session and
day bootstrap CIs (10,000 reps), within-stratum permutation
(20,000 reps).

Verdict: supported iff RD >= +0.03, session CI above 0, one-sided
permutation p < 0.05, and robustness bundle passes (both splits
positive, leave-one-session/day-out all positive, placebo and
pre-window below primary, dose moderate-gap band above dense and
[2, 10] bands, density/phase baselines positive, any-label placebo
below primary, cross-minus-same > 0, pair exclusions positive).
Failed iff RD <= 0 and session CI upper < +0.03. Otherwise
inconclusive; abstention forces inconclusive.

## Controls

Dose bands prior_gap <2 / [2, 10] / (10, 60] / >60-or-none, plus
[2, 10]-vs-dense and >60-or-none-vs-dense contrasts; continuous
within-stratum slope per doubling of prior_gap; latency bins
[0.5,1)/[1,1.5)/[1.5,2]/(2,4]/(4,8] s; placebo (5,10] s; pre-window
[-10,-5) s; same-type outcome and cross-minus-same; any-label
placebo/pre; B-pool circular shifts +30/+60 s; pair exclusions
(Nana/Yosefa, Neo/Dana, both, Nana/Yosefa as A or B); no-overlap and
clean-turn subsets; validation/test; leave-one-session/day/type-out;
density/phase/subtype/quadratic baselines; duration/SNR matching;
exposed split by prior onset same vs cross type; B-identity gain;
planted calibration; exploratory gap windows ((2,10] vs <2 already
dose; (10,30] vs <2; (5,60] vs <2) and outcome windows. Independent
plain-loop recount scanning all earlier boxes; two deterministic
runs.

## Data already looked at

S01 OpenWhistle classification-unbalanced labels (revision
1026daf811) have been used for H6–H49 questions on these splits,
including H33's prior-gap dose bands; the H50 moderate-gap-vs-dense
contrast has not been scored as a primary test. Source S01,
CC BY 4.0, labels.csv SHA-256 verified in script.
