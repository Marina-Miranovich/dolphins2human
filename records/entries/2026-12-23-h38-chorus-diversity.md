---
date: 2026-12-23
id: T02
owner: @Marina-Miranovich
pr: 35
question: Does a signature whistle preceded by >=3 distinct other signature types in the prior 120 s predict a different type starting 0.5-2.0 s after offset, beyond total local activity count and habits?
result: Held-out primary strata 346 opportunities (101 diverse, 245 sparse, 26 outcomes, 15 sessions); pooled 11/121 vs 113/1555; raw RD -0.0016, activity-adjusted RD -0.0312, session 95% CI [-0.1082,+0.0313], permutation p 0.4225 two-sided; abstention triggered (<30 primary sessions)
verdict: inconclusive
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified by script), read outside the repo; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen D>=3 vs D<=1 prior-120 s exposure with total-count adjustment on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03 with >=30 primary sessions
---
Plan: experiments/h38-chorus-diversity-plan.md. Original prior-10 s chorus
window amended to 120 s before outcome scoring: 10 s exposure had 3
held-out exposed (attrition counts only inspected; disclosed in plan).
Dose residuals fall with diversity (D>=3 -0.0219 vs D=1 +0.0095),
continuous slope -0.0144 per distinct type, placebo +0.0783, pre-window
+0.1557, same-type -0.0827, no-activity RD -0.0067, activity-matched
-0.0449, identity gain -0.0672 bits/B. Independent recount PASS; two runs
deterministic apart from runtime. Pushed commits: plan `92ecbc0`, script+result `f762f33`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
