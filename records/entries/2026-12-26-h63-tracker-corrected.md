---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 68
question: Does H53's pitch-stability verdict survive H21/H59 tracker correction?
result: Exploratory rerun after recomputing signal strength at corrected pitch. Adjusted RD +0.0249 (session 95% CI [+0.0003, +0.0497]) vs raw-track +0.0221 and shuffled +0.0161. Among 1,783 eligible whistles, 84 changed arms. Primary analysis included 876 opportunities and 65 outcomes across 64 sessions on 46 days. Supersedes +0.0250 from the incorrect noise check.
verdict: inconclusive
sources: S01
source_use: Mustun et al. OpenWhistle classification-unbalanced rev 1026daf811. Verified labels and pitch-track checksums and used the corresponding WAV clips outside the repository for the original, corrected and shuffled analyses.
discovery_change: No discovery changed.
next: Test the frozen rule on independent continuous recordings with localized callers and complete annotation.
---
Pushed commits: plan `e2ac410`, script+result `1055cbc`, initial record `6e8c9de` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it).

Reran `python3 -I experiments/h63_tracker_corrected.py "$D/S01/classification-unbalanced"` at `f357ada` on 2026-12-28. The raw replication and independent recount passed before the corrected verdict. This reanalysis uses previously scored sessions.
