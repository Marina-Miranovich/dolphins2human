---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 43
question: Does a signature whistle preceded by a different-type onset within 2 s predict another different type 0.5-2.0 s after offset vs no cross-type onset in prior 10 s (H46)?
result: Held-out primary strata 817 opportunities (111 exchange, 706 quiet-cross, 65 outcomes, 49 sessions); pooled 29/142 vs 97/1615; adjusted RD +0.0595, session CI [-0.0157,+0.1338], permutation p=0.1063 two-sided; CI covers zero, validation +0.1011 vs test +0.0129, Luna +0.1974 vs Neo -0.1472
verdict: inconclusive
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified), outside repo; no audio, no redistribution
discovery_change: No discovery changed.
next: Frozen since-cross exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03, Luna/Neo heterogeneity and any-label pre-window preregistered
---
Pushed commits: plan `ba37de0`, script+result `4795f1b`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
Estimate above +0.03 bar but CI covers zero; dense-stretch rival live
(pre-window +0.1524). Recount PASS; two runs deterministic apart from
runtime. Details in theory H46 section.
