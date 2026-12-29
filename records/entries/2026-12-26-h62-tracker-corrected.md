---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 67
question: Does H52's inconclusive initial-slope verdict survive H21 tracker correction (spike removal, octave-lock correction, noise-floor drop)?
result: Exploratory rerun after recomputing signal strength at corrected pitch. Adjusted RD −0.0053 (session 95% CI [−0.0406, +0.0259]) vs raw-track +0.0002 and shuffled −0.0295. Among 1,783 eligible whistles, 42 changed arms. Primary analysis included 894 opportunities and 56 outcomes across 69 sessions on 47 days. Supersedes −0.0012 from the incorrect noise check.
verdict: failed
sources: S01
source_use: Mustun et al. OpenWhistle classification-unbalanced rev 1026daf811. Verified labels and pitch-track checksums and used the corresponding WAV clips outside the repository for the original, corrected and shuffled analyses.
discovery_change: No discovery changed.
next: Test the frozen rule on independent continuous recordings with localized callers and complete annotation.
---
Pushed commits: plan `043248a`, script+result `c528ae8`, initial record `0a09625` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it).

Reran `python3 -I experiments/h62_tracker_corrected.py "$D/S01/classification-unbalanced"` at `2834281` on 2026-12-28. The raw replication and independent recount passed before the corrected verdict. This reanalysis uses previously scored sessions.
