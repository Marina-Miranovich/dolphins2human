---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 40
question: Does a signature whistle ending a regular same-type rhythm (CV of two prior same-type inter-onset intervals in train lower tercile) predict a different type starting 0.5-2.0 s after offset vs irregular rhythm?
result: Held-out primary strata 546 opportunities (288 regular, 258 irregular, 26 outcomes); pooled 22/330 vs 15/303; adjusted RD +0.0281, session CI [-0.0123,+0.0705], permutation p=0.1317 two-sided; dose monotone, same-type -0.0629, any-label pre-window +0.1128, matched +0.0088
verdict: inconclusive
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified), outside repo; no audio, no redistribution
discovery_change: No discovery changed.
next: Frozen CV exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03, any-label pre-window and matched contrasts preregistered
---
Pushed commits: plan `d52e15b`, script+result `e172cab`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
Estimate near +0.03 bar but CI covers zero. Recount PASS; two runs
deterministic apart from runtime. Details in theory H43 section.
