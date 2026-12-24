# H45 long+regular combo and next-whistle timing (T02) — EXPLORATORY

Written 2026-12-24, before scoring H45 exposure-outcome relationships.
**Exploratory disclosure:** H45 is motivated by H32 duration (adjusted
RD +0.0259, inconclusive near support) and H43 rhythm regularity
(+0.0281, inconclusive near support), both scored on these same S01
validation/test splits. Combining two near-support cues chosen because
they looked favourable on the same data inflates apparent lift; any
H45 result is a sensitivity check, not confirmation. Confirmation
needs sessions/populations neither cue was chosen on.
Data already looked at: H24/H26/H31-H43 results on same splits.
No H45 cell/outcome relationship inspected before this plan.

## Question
Does signature A that is BOTH long for its type AND ends a regular
same-type rhythm predict different type B starting 0.5-2.0 s after A
offset more often than short+irregular A, beyond
session/type/activity/SNR/habits — and beyond the additive expectation
from each cue alone (interaction)?

## Exposure (frozen, inherited cuts)
Eligibility as H43: >=2 prior same-type onsets in session, both IOIs
<=60 s, offset+2 <= recording duration, finite duration/SNR, max
overlap fraction <0.5 (all earlier boxes scanned).
- Duration: H32 within-type train terciles (overall fallback if train
  type n<90, e.g. Shy): long = duration > upper cut, short = <= lower.
- Rhythm: H43 CV=|I_recent-I_prev|/(I_recent+I_prev), train overall
  terciles: regular = CV <= lower cut, irregular = CV > upper cut.
Cells (middle bands excluded from 2x2): LR long+regular (exposed),
SI short+irregular (comparison), LI long+irregular, SR short+regular
(single-cue cells). Interaction contrast (adjusted, same strata/
baseline): LR - LI - SR + SI; >0 = super-additive.

## Prediction / outcome / verdict
At A offset: different labeled signature type onset in
[offset+0.5, offset+2.0] s. Unit: whistle opportunity, primary LR vs
SI within session x A-type strata, residuals from ridge logistic
baseline fitted train only WITHOUT duration/CV (A type, SNR, progress,
other-type count prior 60 s, cross count prior 10 s, same-type count
prior 10 s, log mean IOI, log time since last cross onset, NSW count
prior 60 s). Held-out validation+test scored once.
Meaningful: adjusted RD >= +0.03, session CI above 0, permutation
one-sided p<0.05, interaction >0, robustness bundle (both splits >0,
LOO session/day >0, placebo/pre/any-label < primary, cell ordering
LR highest, density/phase >0, cross-minus-same >0, pair exclusions
>0). Even then verdict wording stays exploratory. Failed: RD <=0 and
session CI upper < +0.03. Else inconclusive. Abstain (inconclusive)
if primary strata <30 sessions or <100 exposed or <100 comparison or
<20 outcomes.

## Strongest rivals
Selection on same data (above); dense/well-annotated bouts (H32/H43
any-label placebos); long = merged contours/subtype; regular rhythm =
annotator coverage; same-type continuation; confusable pairs.

## Controls
Single-cue cells + interaction, dose (cue count 0/1/2 and tercile
bands), continuous duration/CV slopes, latency bins, placebo (5,10]s,
pre-window, same-type + cross-minus-same, any-label placebo/pre,
B-pool shifts, pair exclusions, no-overlap, clean-turn, splits, LOO,
density/phase/subtype/quad/matched baselines, identity gain, planted
calibration, independent plain-loop recount (all earlier boxes), twice.

## Limits
Labels are signature types on one hydrophone, not verified
callers/listeners; missing B is not silence. Timing alone passes no
REPLY check. Next decisive test: frozen LR-vs-SI exposure +
interaction on exhaustively detected continuous audio with localized
callers or independent population, >=80% power at +0.03.
