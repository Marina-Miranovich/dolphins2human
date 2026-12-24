---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 39
question: Given a partner P (most recent other signature type before A, age <=60 s) and a different-type B starting 0.5-2.0 s after A offset, does a recency-weighted partner feature predict B's identity beyond transition habits, session-so-far shares and candidate activity/recency?
result: Held-out 109 opportunities (48 sessions, 37 days); B = partner 64/109 = 0.587 vs baseline mean predicted P(B = partner) 0.565; partner-model gain -0.0051 bits/opportunity, session 95% CI [-0.0194,+0.0078], day CI [-0.0185,+0.0066]; shuffled-partner 97.5th +0.0030, placebo (5,10]s gain +0.0039, top-1 0.624 baseline vs 0.606 partner model
verdict: failed
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified by script), read outside the repo; train sessions fit both conditional-softmax models, validation+test scored once; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen partner feature on exhaustively detected continuous audio with localized callers, powered >=80% at +0.05 bits, or an independent population; preregister the placebo-window contrast alongside
---
Plan: experiments/h42-partner-recency-plan.md. Distinct from H6
(A-only transitions) and H28 (candidate recency + ordered vs unordered
pairs): triadic return to the most recent other type before A, with
H28-style candidate activity/recency inside the baseline. Partner
coefficient on train +0.3823 but held-out gain negative in both splits
(validation -0.0022, test -0.0080); tau sensitivities and pair
exclusions all <= +0.0027; B = partner is already predicted by
candidate recency, and the placebo window shows the same partner
return, so this is a minutes-scale activity pattern on labeled types,
not a reply-window identity signal. Recount PASS; two runs identical
apart from runtime. Pushed commits: plan `c5bceeb`, script+result `eb2e84e`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
