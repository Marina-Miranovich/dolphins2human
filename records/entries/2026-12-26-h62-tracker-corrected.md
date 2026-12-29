---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 67
question: Does H52's inconclusive initial-slope verdict survive H21 tracker correction (spike removal, octave-lock correction, noise-floor drop)?
result: Corrected implementation fixed to match H59 (recomputes sf_corr at corrected hz for low-SNR and low-band checks) and pending S01 rerun (unverified; no new empirical claim). Superseded pre-fix run (buggy sf0 noise check, unverified for corrected code): raw replication exact (eligible 1786, primary 904, adjusted RD +0.0002, CI [-0.0328,+0.0301]); corrected eligible 1783, primary 899 (441/458, 56 outcomes), pooled 44/528 vs 45/650, adjusted RD -0.0012, session CI [-0.0356,+0.0297], p=0.9421, arm flips 39/1783 (2.19%), shuffled -0.0052, prior verdict failed.
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels.csv, f0.csv and wav clips read outside repository in the superseded pre-fix run (revision 1026daf811, SHA-256 verified); no audio or data redistributed. Corrected implementation matches H59 and requires rerun on checksum-verified S01 inputs.
discovery_change: No discovery changed.
next: Rerun corrected experiments/h62_tracker_corrected.py on checksum-verified S01 classification-unbalanced export to verify corrected and shuffled counts, RD, CI and verdict; then update this record.
---
Pushed commits: plan `043248a`, script+result `c528ae8`, initial record `0a09625` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Review fix: `corrected_frames` now recomputes `sf_corr` at the octave-corrected frequency for both `lowsnr` and `lowband` checks (matching H59), `all_maps` aggregates per-frame correction counts, raw replication + plain-loop recount gate stops before the corrected verdict on mismatch, and `tests/test_h62_tracker_corrected.py` adds synthetic regression coverage. Because checksum-verified S01 inputs were unavailable during the review fix, the prior `failed` verdict and corrected/shuffled scores are marked superseded and unverified for the corrected implementation. Reproduction: `python3 -I experiments/h62_tracker_corrected.py "$D/S01/classification-unbalanced"` (~21 min, STFT).
