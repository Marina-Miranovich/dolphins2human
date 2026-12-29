---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 66
question: Does bout slowdown forecast bout ending in DOLPHINFREE common dolphins (H55 analogue)?
result: Corrected continuous-coverage recount: train 3,141 (14 encounters, 10 outcomes; 199 gap-crossing rows dropped in 2020 enc 13 incl. 3 false endings), test 569 (3 encounters), primary 384, 2 outcomes; adjusted RD +0.0000, encounter CI [-0.0028,+0.0311], permutation p=1.0000. Prior pre-fix run (6f1834c): train 3,340, primary 389, 2 outcomes, RD -0.0002, CI [-0.0028,+0.0306]. Inconclusive by abstention; group bout ending rate <1%.
verdict: inconclusive
sources: S21
source_use: S21 DOLPHINFREE Zenodo 10.5281/zenodo.14637674 (record 14637675, CC BY 4.0); 275 whistle-contour JSONs and README (1.71 MB) extracted outside repo by bounded HTTP range requests, CRC-32 verified per file, no audio downloaded or redistributed.
discovery_change: No discovery changed.
next: Caller/type-separated bouts or encounter-ending outcome; do not rerun pooled-contour analogue.
---
Plan `experiments/h61-dolphinfree-slowdown-plan.md`, script `experiments/h61_dolphinfree_slowdown.py`, synthetic coverage regression tests `tests/test_h61_dolphinfree_slowdown.py`. Pushed commits: plan `73c9ac8`, initial script+result `6f1834c`, record entry `29b2901` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Post-review fixes (2026-12-28): reassigned DOLPHINFREE from colliding S14 to S21 (restoring S13 Terada links), fixed continuous outcome-window coverage bug, added stdlib regression tests, and recounted deterministically across two runs.
