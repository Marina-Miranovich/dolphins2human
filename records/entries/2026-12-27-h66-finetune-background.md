---
date: 2026-12-27
id: T02
owner: @Marina-Miranovich
pr: 73
question: Does partial Wav2Vec2 fine-tuning with background class reach H60 type/window targets?
result: Window recall 0.9702 precision 0.9939 (n=1680) passes; type macro recall 0.6430 (0.6532 oversampled) vs 0.85 target, acc 0.8216/0.8284 n=2506; continuous slice bg 18-19%, 147-174 det/h
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle Wav2Vec2 rev 737962cf0060 safetensors CC BY 4.0, classification train clips, detection-finetuning rev c2e89807b511 train/val/test windows (sha256 verified), pretraining shard slice rev 54c553f649; nothing redistributed, no pickle weights
discovery_change: No discovery changed.
next: H60 continuous gold annotation >=2h overlap/quiet strata; measure in-situ recall/precision/type before pseudo-label scoring
---
Plan experiments/h66-finetune-background-plan.md, script experiments/h66_finetune_background.py, verdict inconclusive. Eval reruns identical both models. Pushed commits: plan `ba4d1e1`, script+result `b924889`, record entry this commit (snapshot-pushed; original local commits not in pushed history).
