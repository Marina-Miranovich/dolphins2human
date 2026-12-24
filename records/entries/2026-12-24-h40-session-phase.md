---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 37
question: Does a signature whistle in the first third of its session predict a different type starting 0.5-2.0 s after offset more often than a last-third whistle, beyond type/activity/duration/SNR (H40)?
result: Held-out primary strata 318 opportunities (176 early, 142 late, 17 outcomes, 27 sessions); pooled 85/1067 vs 31/395; raw RD +0.0135, adjusted RD +0.0107, session 95% CI [-0.0546,+0.0626], permutation p 0.7720 two-sided; abstention triggered (<30 primary sessions, <20 outcomes), placebo +0.0694, same-type +0.0581, cross-minus-same -0.0475
verdict: inconclusive
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified by script), read outside the repo; train fits no-progress baseline, validation+test scored once; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen first-third vs last-third exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03 with >=30 primary sessions, cross-minus-same and placebo pre-registered
---
Plan: experiments/h40-session-phase-plan.md. Dose residual means
-0.0107/-0.0124/-0.0020 by thirds (last on top), continuous slope
+0.0036 per +1/3 progress, latency negative at [0.5,1)s, validation
+0.0447 vs test -0.0517, exploratory quartile/half negative, any-label
placebo +0.0534, subtype +0.0032, duration/SNR-matched -0.0025,
activity-matched +0.0141, identity gain +0.0785 bits/B on 17 B
opportunities. Independent recount PASS; two runs deterministic apart
from runtime. Pushed commits: plan `82a5020`, script+result `7523465`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
