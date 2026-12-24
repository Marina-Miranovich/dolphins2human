# H43 rhythm regularity and next-whistle timing (T02)

Written 2026-12-24, before scoring exposure-outcome relationships.
Data already looked at: prior H24/H26/H31-H38 results on same S01 splits
(validation/test reused for other questions; not biological replication).
No H43 exposure-outcome relationship inspected before this plan.

## Question
Does a signature whistle A ending a regular same-type rhythm predict a
different signature type B starting 0.5-2.0 s after A offset, beyond
session/type/activity/duration/SNR/repetition/mean interval/habits?

## Exposure (frozen)
For A with at least two prior same-type labeled onsets p1 (latest) and
p2 in same session: I_recent = onset_A - p1, I_prev = p1 - p2.
CV = |I_recent - I_prev| / (I_recent + I_prev) in [0,1]; 0 = perfectly
regular. Eligible only if both intervals <= 60 s (rhythm within a bout,
not session-scale spacing), offset+2 <= recording duration, finite
duration/SNR, max overlap fraction < 0.5 (all earlier boxes scanned).
Train overall CV terciles frozen: exposed = CV <= lower tercile
(regular), comparison = CV > upper tercile (irregular), middle = dose.

## Prediction / outcome
At A offset: different labeled signature type onset in
[offset+0.5, offset+2.0] s. Unit: whistle opportunity, primary contrast
within session x A-type strata, residuals from no-CV ridge logistic
baseline fitted train only (A type, duration, SNR, progress, other-type
count prior 60 s, cross count prior 10 s, same-type count prior 10 s,
log mean IOI, log time since last cross onset, NSW count prior 60 s).
Held-out validation+test scored once. Meaningful lift: adjusted RD
>= +0.03, session CI above 0, permutation one-sided p<0.05, robustness
bundle (both splits >0, LOO session/day >0, placebo/pre/any-label <
primary, dose regular > middle and > irregular, density/phase >0,
cross-minus-same >0, pair exclusions >0). Failed: RD <=0 and session
CI upper < +0.03. Else inconclusive. Abstain (inconclusive) if primary
strata <30 sessions or <100 exposed or <100 comparison or <20 outcomes.

## Strongest rivals
Regular rhythm marks dense/well-annotated bouts or a settled caller
whose own type continues (same-type), not solicitation; mean-rate
confounding (adjusted); annotation coverage; dead-time; confusable pairs.

## Controls
Dose CV terciles, continuous CV slope, latency bins, placebo (5,10]s,
pre-window, same-type + cross-minus-same, any-label placebo/pre,
B-pool shifts, pair exclusions, no-overlap, clean-turn, splits, LOO,
density/phase/subtype/quad/matched baselines, identity gain, planted
calibration, independent plain-loop recount (all earlier boxes), twice.

## Limits
Labels are signature types on one hydrophone, not verified
callers/listeners; missing B is not silence; labeled IOIs mix true
rhythm with annotator coverage. Timing alone passes no REPLY check.
Next decisive test: frozen CV exposure on exhaustively detected
continuous audio with localized callers, >=80% power at +0.03.
