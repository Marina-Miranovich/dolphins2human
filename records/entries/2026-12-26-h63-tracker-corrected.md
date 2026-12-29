---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 68
question: Does H53's pitch-stability verdict survive H21/H59 tracker correction?
result: Corrected implementation fixed to match H59 (recomputes sf_corr at corrected hz for low-SNR and low-band checks) and pending S01 rerun (unverified; no new empirical claim). Superseded pre-fix run (buggy sf0 noise check, unverified for corrected code): raw replication exact (eligible 1786, primary 886, RD +0.0221, CI [-0.0024,+0.0462]); corrected eligible 1783, primary 876 (420/456, 65 outcomes, 63 sessions), pooled 46/639 vs 53/567, adjusted RD +0.0250, session CI [+0.0001,+0.0498], p=0.1685, arm flips 4.82%, shuffled RD +0.0048, prior verdict inconclusive.
verdict: inconclusive
sources: S01
source_use: S01 classification-unbalanced rev 1026daf811 labels/f0/wav read in memory in the superseded pre-fix run (CC BY 4.0, no redistribution). Corrected implementation matches H59 and requires rerun on checksum-verified S01 inputs.
discovery_change: No discovery changed.
next: Rerun corrected experiments/h63_tracker_corrected.py on checksum-verified S01 classification-unbalanced export to verify corrected and shuffled counts, RD, CI and verdict; then update this record.
---

Plan: experiments/h63-tracker-corrected-plan.md. Pushed commits: plan `e2ac410`, script+result `1055cbc`, initial record `6e8c9de` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Review fix: `corrected_frames` now recomputes `sf_corr` at the octave-corrected frequency for both `lowsnr` and `lowband` checks (matching H59), `all_maps` aggregates per-frame correction counts, quantile rounding matches current H53, raw replication + plain-loop recount gate stops before the corrected verdict on mismatch, and `tests/test_h63_tracker_corrected.py` adds synthetic regression coverage. Because checksum-verified S01 inputs were unavailable during the review fix, the prior `inconclusive` verdict and corrected/shuffled scores are marked superseded and unverified for the corrected implementation. Reproduction: `python3 -I experiments/h63_tracker_corrected.py "$D/S01/classification-unbalanced"` (~22 min, STFT).
