---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 36
question: Does a signature whistle preceded by >=1 non-signature (NSW_1/2/3) onset in the prior 5 s predict a different signature type starting 0.5-2.0 s after it ends, vs no NSW onset in the prior 60 s (H39)?
result: Held-out eligible 2,024 (48 primed, 168 recency-only, 1,808 no-NSW60, 155 outcomes); primary strata 400 (42/358, 19 outcomes, 24 sessions); adjusted RD -0.0076, session CI [-0.0612,+0.0477], permutation p=0.8542; abstention triggered; dose/recency reversed, pre-window +0.1078, placebo +0.0155, same-type -0.1781, activity-matched -0.0526
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv only (SHA-256 verified in script) from local export outside repo; train fits baseline, validation+test scored once; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen prior-5 s NSW exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03, any-label placebo pre-registered
---
Pushed commits: plan `a664296`, script+result `d47df8e`, record entry this commit. The branch was snapshot-pushed, so the original local commits are not in the pushed history and plan-before-scoring order can't be verified from the pushed history. Verdict inconclusive by abstention (42 exposed strata opportunities, 19 outcomes, 24 sessions); recount PASS; two runs deterministic apart from runtime.
