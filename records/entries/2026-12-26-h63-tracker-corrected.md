---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 68
question: Does H53's pitch-stability verdict survive H21/H59 tracker correction?
result: Raw replication exact (eligible 1786, primary 886, RD +0.0221, CI [-0.0024,+0.0462]). Corrected eligible 1783, primary 876 (420/456, 65 outcomes, 63 sessions), pooled 46/639 vs 53/567, adjusted RD +0.0250, session CI [+0.0001,+0.0498], p=0.1685. Arm flips 4.82%; shuffled RD +0.0048.
verdict: inconclusive
sources: S01
source_use: S01 classification-unbalanced rev 1026daf811 labels/f0/wav read in memory, CC BY 4.0, no redistribution.
discovery_change: No discovery changed.
next: Frozen corrected IQR exposure on exhaustively detected continuous audio with localized callers; H52 rerun completes f0 audit set.
---

Plan: experiments/h63-tracker-corrected-plan.md. Pushed commits: plan `e2ac410`, script+result `1055cbc`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Script experiments/h63_tracker_corrected.py ends `plan verdict: inconclusive`. Raw recount PASS, two runs deterministic apart from runtime (~22 min STFT).
