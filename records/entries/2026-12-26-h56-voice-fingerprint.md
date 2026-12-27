---
date: 2026-12-26
id: T01
owner: @Marina-Miranovich
pr: 54
question: Do non-contour voice features add signature-type identity beyond f0 contour in March 2020 (H5 split)?
result: March 5-type macro-F1 contour 0.781, voice-only 0.510, combined 0.788; gain +0.007, session CI [-0.032,+0.044]. Feb gain +0.011. Shuffle gain -0.034. Masked 0.215, mask-occupancy 0.667. Session-label permutation (200 draws) means contour 0.190, voice 0.189, combined 0.192, gain +0.002. Missing-voice indicator fixed after review (56/7,624 missing, 10 in March); voice-only moved 0.524 to 0.510, gain unchanged.
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels/f0/wav, revision 1026daf811, checksums verified, outside repo, no redistribution.
discovery_change: No discovery changed.
next: Larger March-equivalent sample or independent population; voice features with less contour redundancy (e.g. click/burst-pulsed components).
---
Plan: experiments/h56-voice-fingerprint-plan.md. Pushed commits: plan `1ff5221`, script+result `54c6a2c`, record entry `bc366ee` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Script experiments/h56_voice_fingerprint.py ends `plan verdict: inconclusive`. Two runs deterministic apart from runtime.
