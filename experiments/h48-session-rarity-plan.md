# H48 session rarity and next-whistle timing (T02)

Written 2026-12-24, before scoring exposure-outcome relationships.
Data already looked at: prior H24/H26/H31-H43 results on same S01 splits
(validation/test reused for other questions; not biological replication).
No H48 exposure-outcome relationship inspected before this plan.
Distinct from H33 (no labeled onset in prior 60 s), H37 (same-type gap
>=60 s with other type active), H38 (distinct other types prior 120 s):
H48 exposure is A's type share of labeled signature onsets so far in
the session, a cumulative composition measure, not a gap or diversity.

## Question
Does a signature whistle A whose type is rare so far in its session
predict a different signature type B starting 0.5-2.0 s after A offset,
beyond session/type/activity/duration/SNR/habits?

## Exposure (frozen)
share = prior same-type labeled signature onsets in session (onset <
A onset) / prior labeled signature onsets of any type (onset < A onset).
Eligible only if prior signature count >= 20 (share stable, session
under way), offset+2 <= recording duration, finite duration/SNR,
max overlap fraction < 0.5 (all earlier boxes scanned).
Train overall share terciles frozen: exposed = share <= lower tercile
(rare-so-far, includes first-occurrence share=0), comparison =
share > upper tercile (common-so-far), middle = dose band.
First-occurrence (share=0) reported as dose sub-band.

## Prediction / outcome
At A offset: different labeled signature type onset in
[offset+0.5, offset+2.0] s. Unit: whistle opportunity, primary contrast
within session strata, residuals from no-share ridge logistic
baseline fitted train only (A type, duration, SNR, progress, other-type
count prior 60 s, cross count prior 10 s, same-type count prior 10 s,
log prior signature count, log time since last cross onset, NSW count
prior 60 s). Held-out validation+test scored once. Meaningful lift:
adjusted RD >= +0.03, session CI above 0, permutation one-sided
p<0.05, robustness bundle (both splits >0, LOO session/day >0,
placebo/pre/any-label < primary, dose rare > middle and > common,
density/phase >0, cross-minus-same >0, pair exclusions >0).
Failed: RD <=0 and session CI upper < +0.03. Else inconclusive.
Abstain (inconclusive) if primary strata <30 sessions or <100 exposed
or <100 comparison or <20 outcomes.

## Strongest rivals
Rare-so-far A marks a newly arrived / newly annotated type in a stretch
where annotation just widened (coverage), or a type whose bout is
starting while others are active (activity, adjusted); common-so-far A
marks a dominant bout whose own type continues (same-type); session
phase confounding (progress adjusted, phase probe); confusable pairs.

## Controls
Dose share terciles + first-occurrence band, continuous share slope,
latency bins, placebo (5,10]s, pre-window, same-type +
cross-minus-same, any-label placebo/pre, B-pool shifts, pair
exclusions, no-overlap, clean-turn, splits, LOO, density/phase/
subtype/quad/matched baselines, identity gain, planted calibration,
independent plain-loop recount (all earlier boxes), twice.

## Limits
Labels are signature types on one hydrophone, not verified
callers/listeners; missing B is not silence; session-so-far share mixes
true presence with annotator coverage. Timing alone passes no REPLY
check. Next decisive test: frozen share exposure on exhaustively
detected continuous audio with localized callers, >=80% power at +0.03.

Amendment 2026-12-24, before any outcome contrast was printed: first
run crashed on empty session x A-type strata (cumulative share rarely
crosses both terciles within one session-type; only attrition counts
and baseline log-loss seen, no RD/outcome contrast inspected).
Primary strata amended to session only, A type handled by baseline;
all other frozen choices unchanged.
