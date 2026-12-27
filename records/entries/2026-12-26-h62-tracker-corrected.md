---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 67
question: Does H52's inconclusive initial-slope verdict survive H21 tracker correction (spike removal, octave-lock correction, noise-floor drop)?
result: Raw replication exact (eligible 1786, primary 904, adjusted RD +0.0002, CI [-0.0328,+0.0301]). Corrected eligible 1783, primary 899 (441/458, 56 outcomes), pooled 44/528 vs 45/650, adjusted RD -0.0012, session CI [-0.0356,+0.0297], p=0.9421. Arm flips 39/1783 (2.19%). Shuffled control -0.0052 not supported. Verdict strengthened inconclusive to failed, not flipped to supported.
verdict: failed
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels.csv, f0.csv and wav clips read outside repository (revision 1026daf811, SHA-256 verified); no audio or data redistributed. H52 design verbatim, H21 correction definitions frozen as in H59.
discovery_change: No discovery changed.
next: Tracker-corrected rerun of H53; initial-slope claim needs continuous audio with localized callers.
---
Pushed commits: plan `043248a`, script+result `c528ae8`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Plan experiments/h62-tracker-corrected-plan.md, script experiments/h62_tracker_corrected.py, expected final line `plan verdict: failed`. Raw recount PASS, two runs deterministic apart from runtime (~21 min, STFT).
