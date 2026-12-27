---
date: 2026-12-25
id: T02
owner: @Marina-Miranovich
pr: 50
question: Does a signature whistle with a steep initial upsweep (rise first tenth to first quarter, train within-type upper tercile, st/100ms) predict a different type starting 0.5-2.0 s after offset more often than a flat/falling onset, beyond session/type/activity/duration/SNR/FM extent (H52)?
result: Held-out primary strata 904 opportunities (437 steep, 467 flat, 56 outcomes, 69 sessions); pooled 42/528 vs 49/657; raw RD +0.0086, adjusted RD +0.0002, session 95% CI [-0.0328,+0.0301], permutation p 0.9913 two-sided; dose steep lowest, placebo -0.0260, same-type +0.0325, cross-minus-same -0.0323, validation -0.0040 vs test +0.0043
verdict: inconclusive
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv+f0.csv (SHA-256 verified by script), read outside the repo; train fits tercile cuts and no-slope baseline, validation+test scored once; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen initial-slope exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03
---
Plan: experiments/h52-initial-slope-plan.md. Initial slope =
(median st bins centred [15%,25%] of span - median bins centred <10%)
/ (0.15*span in 100ms), H15-cleaned 20ms contour, f0_conf>=0.2; FM
extent in baseline. Estimate at zero; session CI just covers +0.03
so failed rule not met. Duration/SNR/FM-matched +0.0621 on 204
strata opps disclosed as small-strata sensitivity. Recount PASS;
two runs deterministic apart from runtime.
Pushed commits: plan `c4c29fd`, script+result `ae50495`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
