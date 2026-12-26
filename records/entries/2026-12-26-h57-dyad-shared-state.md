---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 55
question: Does X-Y alternation co-activity in prior 600 s (Y most active other type) predict Y onset 0.5-2.0 s after A offset vs low co-activity, beyond Y availability and a stranger-session twin?
result: Held-out eligible 1012; primary strata 196 (127/69, 14 outcomes, 12 sessions), abstention triggered. Adjusted RD +0.0182, session CI [-0.0990,+0.1167], p=0.6791. Stranger twin at same relative position (as planned; first submission used absolute onset) median -0.0147, real-minus-stranger +0.0329 frozen seed, seed range [-0.0120,+0.0449] over 5 seeds, so no beats-twin claim; pre-window +0.0270 exceeds primary; dose non-monotone; splits disagree; leave-one-day-out [-0.0230,+0.0700].
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels.csv only (revision 1026daf811, SHA-256 verified), read outside repository; no redistribution. Train froze terciles/baseline; validation+test scored once.
discovery_change: No discovery changed.
next: Frozen design on exhaustively detected continuous audio with localized callers, >=30 primary sessions.
---
Plan: experiments/h57-dyad-shared-state-plan.md. Pushed commits: plan `9daf882`, script+result `e972d47`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Script experiments/h57_dyad_shared_state.py ends `plan verdict: inconclusive`. Recount PASS, deterministic.
