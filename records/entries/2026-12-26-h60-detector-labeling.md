---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 65
question: Can S01 pretraining corpus be detector-labeled well enough to remove the annotation-density rival, and what validation must pass first?
result: Exploratory rerun on 2,286 validation and test signature clips. Training-only margin 0.2587 kept 1,686 (600 abstentions, 26.2% vs 30% maximum). Kept macro recall 0.341 vs 0.70 required and 0.326 without a cutoff, or 0.257 counting abstentions as misses. Original held-out-cut accuracy 0.343 used a leaked threshold. The unverified expert-f0 score of 0.540 is withdrawn. Continuous detection remains unvalidated.
verdict: inconclusive
sources: S01
source_use: Mustun et al. OpenWhistle pretraining rev 54c553f649 metadata only. Classification-unbalanced rev 1026daf811 labels and clips for the original and revised contour proxy, checksum verified outside the repository.
discovery_change: No discovery changed.
next: Validate continuous detection on at least two hours of independently annotated audio including overlap and quiet periods.
---
Plan: `experiments/h60-detector-labeling-plan.md` (pushed `a199be9`; original script+result `0e6e402`, initial record `e47437e` / `179ca7a`; snapshot-pushed so original local plan-before-scoring order cannot be verified from git history). Revised script `experiments/h60_detector_labeling.py` and synthetic regression tests `tests/test_h60_detector_labeling.py` are marked exploratory because held-out outcomes from `0e6e402` were already seen. The 2026-12-28 rerun used the scoring code at `43d81d5`.
