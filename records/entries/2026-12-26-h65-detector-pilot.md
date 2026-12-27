---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 72
question: Can shipped Wav2Vec2 backbone + train-only head meet H60 type target and label S01 continuously?
result: Held-out n=2506 acc 0.7969 macro recall 0.6394 macro F1 0.5887 vs target 0.85; sliding window 909s, 3944 s/audio-hour CPU, no background class (75.1% windows SW_Yosefa)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle Wav2Vec2 rev 737962cf0060 safetensors CC BY 4.0, pretraining shard train-00000 rev 54c553f649, detection validation rev c2e89807b511, expert clips local; nothing redistributed, no pickle weights
discovery_change: No discovery changed.
next: Fine-tune backbone with background/noise class from detection-finetuning, then H60 gold gate before pseudo-label scoring
---
Plan experiments/h65-detector-pilot-plan.md, script experiments/h65_detector_pilot.py, verdict inconclusive. Two runs identical headline numbers (run2 cached embeddings). Pushed commits: plan `b7263c4`, script+result `37b416d`, record entry this commit (snapshot-pushed; original local commits not in pushed history).
