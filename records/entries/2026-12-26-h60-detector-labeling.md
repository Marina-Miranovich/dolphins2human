---
date: 2026-12-26
id: T02
owner: "@Marina-Miranovich"
pr: 65
question: Can S01 pretraining corpus be detector-labeled well enough to remove the annotation-density rival, and what validation must pass first?
result: Pretraining downloadable 79.0 GB CC BY 4.0 rev 54c553f649, per-shard pilot feasible, no session metadata, mostly 2021/2023. Simple contour proxies macro recall 0.326 (audio) / 0.540 (expert f0), H14 templates ~50% recall — below frozen targets recall>=0.90 precision>=0.90 type>=0.85. Neural weights exist (Wav2Vec2 safetensors 380 MB). Expected 66k-103k signature events if gold validation passes.
verdict: inconclusive (feasibility conditional on neural detector passing manually checked continuous gold stretches)
sources: S01
source_use: S01 OpenWhistle pretraining revision 54c553f649 metadata only, CC BY 4.0, no corpus download; bounded validation on local expert labels.
discovery_change: No discovery changed.
next: safe-load Wav2Vec2, pilot one shard, annotate >=2h gold stretches overlap+quiet, frozen targets/abstention/SNR recall/audit 385 per stratum.
---
Plan experiments/h60-detector-labeling-plan.md. Pushed commits: plan `a199be9`, script+result `0e6e402`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Script experiments/h60_detector_labeling.py ends `plan verdict: inconclusive`.
