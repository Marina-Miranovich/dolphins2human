---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 38
question: Does a signature whistle overlapped by another labeled whistle of the same type predict a different type starting 0.5-2.0 s after offset, beyond session/type/activity/duration/SNR?
result: Held-out primary strata 1,001 opportunities (316 overlap, 685 no-overlap, 64 outcomes); pooled 18/330 vs 162/1,902; raw RD -0.0332, adjusted RD -0.0481, session 95% CI [-0.0946,-0.0022], permutation p 0.0058 two-sided; same-type +0.1427, cross-minus-same -0.1908
verdict: failed
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified by script), read outside the repo; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen same-type-overlap exposure on exhaustively detected continuous audio with localized callers verifying two sources, powered >=80% at +0.03, cross-type-overlap specificity contrast pre-registered
---
Plan: experiments/h41-overlap-chorus-plan.md. Departure from plan, disclosed after review: the plan makes a whistle eligible when its onset is at least 10 s into the session, but the script (and recount) used 60 s. The reported numbers are under the 60 s rule; under the plan's 10 s rule the maintainer's rerun gives adjusted RD -0.0484, session 95% CI [-0.0923,-0.0029], verdict still failed. Dose falls with overlap
count (residuals +0.0039/-0.0210/-0.0809; count>=2 0/55 outcomes),
placebo -0.0402, pre-window +0.0439, any-label placebo +0.0092,
cross-type-overlap-only vs none +0.0565, clean-turn -0.0361, identity
gain -0.1772 bits/B. Independent recount PASS; two runs deterministic
apart from runtime. Pushed commits: plan `5492585`, script+result `c548729`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
