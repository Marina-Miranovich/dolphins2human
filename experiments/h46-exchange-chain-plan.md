# H46 plan: exchange chain (T02, 2026-12-24)

## Question

If a signature whistle A arrives while a cross-type exchange is already
underway — a different labeled signature type started within the prior
2 s — does another different type B start 0.5–2.0 s after A ends more
often than after A with no cross-type onset in the prior 10 s?

Distinctness: H16 established a 0.5–1.0 s cross-type timing peak; H17
tested unanswered whistles under time reversal; H28 tested whether
order improves next-type identity. None used "exchange already
underway at A" as the exposure for a further cross-type onset. H33
(bout initiation, no labeled onset in prior 60 s) and H37 (same-type
re-entry) are the nearest contrasts and point the other way.

## Prediction, stated before scoring

- Feature: time from the most recent different-type labeled signature
  onset before A's onset to A's onset (`since_cross`).
- Exposed: `since_cross <= 2.0` s. Comparison: `since_cross > 10` s
  or no earlier cross-type onset in the session. Middle band
  (2, 10] s is dose only.
- Prediction moment: A offset. Caller: labeled signature type A
  (types, not verified dolphins; Dana/Shy unresolved). Listener:
  unknown; one hydrophone cannot show hearing.
- Outcome: a different labeled signature type B with onset in
  [offset+0.5, offset+2.0] s.
- Direction: exposed > comparison; meaningful lift adjusted
  RD >= +0.03.
- Strongest rival: local labeled activity / annotation density —
  exposed A sits in busy, well-labeled stretches where any next label
  is likelier. Also same-type bout continuation.

## Eligibility and abstention

Signature A with finite onset/offset/SNR, offset > onset,
onset >= 60 s (prior history observed), offset+2 <= recording
duration, max overlap fraction with any other signature box < 0.5
(all earlier boxes scanned). Abstain (verdict inconclusive) if
primary strata have < 30 sessions, < 100 exposed, < 100 comparison,
or < 20 outcomes.

## Score and comparison

Within session x A-type strata, harmonic-weighted risk difference of
residuals from a ridge logistic baseline fitted on train sessions
only. Baseline features (no `since_cross`): A type, duration, SNR,
session progress, cross-type count 10–60 s before A, same-type and
NSW counts in prior 60 s, cross/same/NSW counts 60–180 s before A.
Held-out validation+test scored once. Session and day bootstrap CIs
(10,000 reps), within-stratum permutation (20,000 reps).

Verdict: supported iff RD >= +0.03, session CI above 0, one-sided
permutation p < 0.05, and robustness bundle passes (both splits
positive, leave-one-session/day-out all positive, placebo and
pre-window below primary, dose exposed band above both middle bands,
density/phase baselines positive, any-label placebo below primary,
cross-minus-same > 0, pair exclusions positive). Failed iff
RD <= 0 and session CI upper < +0.03. Otherwise inconclusive;
abstention forces inconclusive.

## Controls

Dose bands since_cross <=2 / (2,5] / (5,10] / >10 s; continuous
within-stratum slope per doubling of since_cross; latency bins;
placebo (5,10] s; pre-window [-10,-5) s; same-type outcome and
cross-minus-same; any-label placebo/pre; B-pool circular shifts
+30/+60 s; pair exclusions (Nana/Yosefa, Neo/Dana); no-overlap and
clean-turn subsets; validation/test; leave-one-session/day/type-out;
density/phase/subtype/quadratic baselines; duration/SNR matching;
B-identity gain; planted calibration; exploratory exposure windows
1 s / 4 s and comparison >30 s. Independent plain-loop recount
scanning all earlier boxes; two deterministic runs.

## Data already looked at

S01 OpenWhistle classification-unbalanced labels (revision
1026daf811) have been used for H6–H43 questions on these splits;
the H46 exposure–outcome relationship has not been scored. Missing
labels are not silence.
