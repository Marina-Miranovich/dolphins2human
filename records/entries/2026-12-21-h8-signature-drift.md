---
date: 2026-12-21
id: NEW-signature-drift
owner: @kirylsol
pr: pending
question: Between November 2019 and March 2020, does each OpenWhistle signature subtype's session median contour become less similar as the day gap between sessions grows, beyond a date-shuffle null?
result: 0 of 6 signature types show a positive gap-distance Spearman correlation with p < 0.05 against 2,000 date shuffles (plan needs 4 for support); rho Luna 0.067 (p 0.061, 111 sessions), Neo -0.013 (0.618), Nikita 0.113 (0.163), Nana -0.100 (0.897), Yosefa 0.141 (0.085), Dana 0.034 (0.327); median rho 0.0504 against the 0.05 refutation line; no type's SNR difference grows with the gap; pooled over subtypes Luna 0.103 (p 0.002) and Yosefa 0.101 (p 0.009)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification (unbalanced) export at revision 1026daf811, labels.csv (sha256 55fd5fe3...) for type, subtype, session name, split and snr_db, and f0.csv (sha256 0b4cf15f...) f0 tracks reduced in memory to 32-point semitone contours and session medians, all splits; no files redistributed
discovery_change: No discovery changed.
next: Test whether the share of each signature subtype changes with date (to explain the pooled Luna and Yosefa result), then score the frozen script on a longer record of the same animals with more whistles per session
---
Plan commit: 141304f (experiments/h8-signature-drift-plan.md), written before any contour was compared across sessions. Confidence threshold 0.1 chosen on train by session-grouped 1-NN accuracy (0.779 vs 0.774 at 0.3 and 0.753 at 0.5). Open choices were fixed in the script docstring before the drift statistics were computed. Labelled additions: a day-block shuffle (Luna p 0.043, Yosefa p 0.044, not the planned null), leave-one-session-out rho ranges and a distance-by-gap table. SW_Shy has no qualifying session. The refutation rule was missed by about 0.0004 in median rho (0.0504). Full tables in theories/current/signature-drift.md.
