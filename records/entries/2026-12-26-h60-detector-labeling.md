---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 65
question: Can S01 pretraining corpus be detector-labeled well enough to remove the annotation-density rival, and what validation must pass first?
result: Pretraining downloadable 79.0 GB CC BY 4.0 rev 54c553f649, per-shard pilot feasible, no session metadata, mostly 2021/2023. Original 0e6e402 audio-peak proxy on 2,286 held-out S01 signature clips: full-set acc 0.307, macro recall 0.326 (median-centered failed 0.220), held-out-cut 70%-coverage acc 0.343 (leaked threshold, ignored margin in verdict); prior 0.540 expert-f0 score withdrawn as unverified (not computed in script). Revised exploratory script fixes train-only margin/SNR thresholds, full held-out coverage denominator, explicit tie/missing-class handling, and >=0.70 post-abstention macro recall with <=30% abstention gate (synthetic tests pass; S01 re-score pending, no new S01 scores claimed). H14 templates ~50% recall; Wav2Vec2 safetensors 380 MB exists; expected 66k-103k signature events if frozen gold gate (recall>=0.90, precision>=0.90, type>=0.85) passes.
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle pretraining revision 54c553f649 metadata only (CC BY 4.0, no corpus download); original 0e6e402 bounded proxy on local S01 classification-unbalanced rev 1026daf811; revised exploratory script verified on synthetic tests only (raw S01 inputs unavailable during revision).
discovery_change: No discovery changed.
next: Re-score revised exploratory h60_detector_labeling.py on S01 rev 1026daf811; safe-load Wav2Vec2, pilot one shard, annotate >=2h gold stretches overlap+quiet, frozen targets/abstention/SNR recall/audit 385 per stratum.
---
Plan: `experiments/h60-detector-labeling-plan.md` (pushed `a199be9`; original script+result `0e6e402`, initial record `e47437e` / `179ca7a`; snapshot-pushed so original local plan-before-scoring order cannot be verified from git history). Revised script `experiments/h60_detector_labeling.py` and synthetic regression tests `tests/test_h60_detector_labeling.py` are marked exploratory because held-out outcomes from `0e6e402` were already seen; raw S01 inputs were unavailable during revision so revised S01 scores remain pending.
