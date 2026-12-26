# H57 plan: dyadic shared state vs stranger-session twin (T02)

Date: 2026-12-26. Whales analogue: shared-state synchrony against stranger
controls. Here the stranger is the same type-pair in a different session.

## Question and prediction

A = signature whistle type X, onset >=600 s into session, offset+10 s within
recording. Partner Y = other signature type with most onsets in prior
[onset-600, onset); ties or no other type abstain. Exposure = X-Y alternations
(adjacent type changes in the X/Y onset sequence) in prior 600 s.
Exposed: alternations >= train upper tercile. Comparison: <= train lower
tercile. Outcome: Y onset in (offset+0.5, offset+2.0] s.
Directional prediction: adjusted RD >= +0.03.

Baseline ridge logistic fit on train only: X, Y, duration, SNR, session
progress, total other-type rate prior 60/600 s, Y rate prior 600 s (Y
availability priced in). Primary contrast: residual RD within session x X
strata containing both arms, validation+test scored once pooled.
Session and day cluster bootstrap CIs; within-stratum permutation.

## Controls with veto power

1. Stranger twin: same X-Y pair, alternations computed in a randomly drawn
   different session matched on month (frozen seed, 20 draws, same relative
   position), arms by same cuts, same estimator. Real-minus-stranger must
   be >= +0.03 for support; stranger RD >= primary vetoes.
2. Placebo partner Z = least active other type in prior 600 s (ties ->
   alphabetical first among minima, disclosed); Z outcome same window,
   exposure unchanged. Must be below primary.
3. Pre-window Y onset in [onset-2.0, onset-0.5) and any-label outcome
   (any signature type != X in outcome window; any label incl. NSW placebo
   window (offset+5, offset+10]) probes below primary (H54 veto rule).
4. Same-type X outcome reported; dose by alternation band; latency bins;
   validation/test split; leave-one-session/day/type-out; pair exclusions;
   clean-turn (no overlap of A with any signature box, scanning all earlier
   boxes); identity secondary not applicable (Y fixed by design).

## Verdicts and abstention

Supported: RD >= +0.03, session CI > 0, real-minus-stranger >= +0.03,
all probes below primary, dose monotone.
Failed: RD <= 0 and session CI upper < +0.03.
Otherwise inconclusive. Abstain (inconclusive) if primary strata have
<30 sessions, <100 per arm, or <20 outcomes.

## Data and limits

S01 OpenWhistle classification-unbalanced revision 1026daf811, labels.csv
only, SHA-256 verified in script, CC BY 4.0. Types on one hydrophone are
not identified callers/listeners; labeled co-activity mixes vocal activity
with annotator coverage (H54); missing Y is not silence. Splits reused for
other questions; design from whales-transfer packet 2026-12-25, no H57
outcomes inspected before this plan. Train alternation terciles inspected
for feasibility only (cuts 1 and 4).
