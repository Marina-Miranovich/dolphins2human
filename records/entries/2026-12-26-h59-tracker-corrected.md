---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 57
question: Does H47's failed contour-complexity verdict survive H21 tracker correction (spike removal, octave-lock correction, noise-floor drop)?
result: Raw replication exact (eligible 1786, primary 1301, adjusted RD -0.0119, CI [-0.0416,+0.0249]). Corrected eligible 1783, primary 1299 (332/967, 88 outcomes), pooled 37/356 vs 98/1392, adjusted RD -0.0027, session CI [-0.0363,+0.0347], p=0.8655. Noise-floor step measures peak strength at the corrected frequency; 47 of 2544 octave-corrected frames dropped. Arm flips 69/1783 (3.87%). Shuffled control +0.0084 not supported. Luna, Neo, Nikita and Yosefa use the overall-cut fallback because their own cuts do not increase, so they have no middle group; this departs from H47's plan, which allows the fallback only below 30 training whistles. Verdict weakened failed to inconclusive, not flipped to supported. Waits for H47 (PR #44) to merge.
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels.csv, f0.csv and wav clips read outside repository (revision 1026daf811, SHA-256 verified); no audio or data redistributed. H47 design verbatim, H21 correction definitions frozen.
discovery_change: No discovery changed.
next: Wait for H47 (PR #44) merge; tracker-corrected reruns of H52/H53; complexity claim needs continuous audio with localized callers.
---
Pushed commits: plan `86823b3`, script+result `f3a692e`, record entry `d9ae55b` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Plan experiments/h59-tracker-corrected-plan.md, script experiments/h59_tracker_corrected.py, expected final line `plan verdict: inconclusive`. Raw recount PASS, two runs deterministic apart from runtime (~18 min, STFT).
