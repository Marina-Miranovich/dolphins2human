---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 45
question: Does a signature whistle whose type is rare so far in its session (share of prior labeled signature onsets in train lower tercile) predict a different type starting 0.5-2.0 s after offset vs common-so-far type (H48)?
result: Held-out eligible 738 (275 rare, 104 middle, 359 common, 57 outcomes); primary session strata 547 (193/354, 46 outcomes, 20 sessions); pooled 36/275 vs 16/359; raw RD +0.1043, adjusted RD +0.0409, session 95% CI [-0.0222,+0.1208], permutation p 0.1056 two-sided; abstention triggered (<30 primary sessions), equal-session RD -0.0129, pre-window +0.0392
verdict: inconclusive
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv only (SHA-256 verified by script), read outside the repo; train fits no-share baseline and tercile cuts, validation+test scored once; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Frozen session-so-far share exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03 with >=30 primary sessions, pre-window contrast pre-registered
---
Plan: experiments/h48-session-rarity-plan.md. Amendment before outcome
scoring: session x A-type strata empty, amended to session strata
(disclosed in plan). Dose residuals +0.0140/-0.0276/-0.0105;
first-occurrence 37 held-out/7 outcomes; placebo +0.0111, pre-window
+0.0392, latency rising to (4,8] +0.0637; same-type -0.0283,
cross-minus-same +0.0692; validation +0.0386, test +0.0432; identity
gain -0.0133 bits. Independent recount PASS; two runs deterministic
apart from runtime. Pushed commits: plan `ba7ec34`, script+result `49698fa`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
