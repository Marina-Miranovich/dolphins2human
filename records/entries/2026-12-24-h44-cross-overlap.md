---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 41
question: Does a signature whistle overlapped by a different-type labeled whistle (no same-type overlap) predict another different type starting 0.5-2.0 s after offset vs no overlap (H44, exploratory)?
result: Held-out primary strata 652 opportunities (72 exposed, 580 comparison, 55 outcomes, 29 sessions); pooled 23/91 vs 139/1811; raw RD +0.1121, adjusted RD +0.0565, session 95% CI [-0.0379,+0.1600], permutation p 0.1979 two-sided; abstention triggered (<30 sessions, <100 exposed); same-type +0.0833, cross-minus-same -0.0268, clean-turn +0.0041, B=overlapping partner 15/23
verdict: inconclusive
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified by script), read outside the repo; train fits baseline, validation+test scored once; no audio read, no files redistributed. EXPLORATORY: hypothesis motivated by H41 specificity contrast +0.0565 on same held-out labels; not independent confirmation
discovery_change: No discovery changed.
next: Same frozen cross-type-overlap exposure on unseen sessions/population or exhaustively detected continuous audio with localized callers, powered >=80% at +0.03, B=partner vs third-type and clean-turn pre-registered
---
Pushed commits: plan `8a3ac6c`, script+result `89a9bb1`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
Estimate large but CI wide and abstention triggered; controls favour
exchange-in-progress. Recount PASS; two runs deterministic apart from
runtime. Details in theory H44 section.
