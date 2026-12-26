---
date: 2026-12-25
id: T02
owner: @Marina-Miranovich
pr: 48
question: Does a signature whistle after a moderate labeled gap (no onset 2-10 s before, one 10-60 s before) predict a different type 0.5-2.0 s after offset vs dense flow (previous onset <2 s before) (H50)?
result: Held-out primary strata 720 opportunities (282 moderate-gap, 438 dense, 50 outcomes, 61 sessions); pooled 24/375 vs 54/591; adjusted RD -0.0233, session CI [-0.0651,+0.0177], permutation p=0.2509 two-sided; dose falls monotonically with prior gap, validation -0.0009 vs test -0.0480
verdict: failed
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified), outside repo; no audio, no redistribution
discovery_change: No discovery changed.
next: Frozen prior-gap exposure on exhaustively detected continuous audio with localized callers (H49 protocol), gaps verified quiet, powered >=80% at +0.03
---
Pushed commits: plan `0fd9358`, script+result `42c8c04`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
RD <= 0 with CI upper below +0.03 refutes a >=+3-point moderate-gap
lift on these labels; annotation-density rival noted. Recount PASS;
two runs deterministic apart from runtime. Details in theory H50
section.