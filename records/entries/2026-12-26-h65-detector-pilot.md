---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 72
question: Can shipped Wav2Vec2 backbone + train-only head meet H65's 10-class clip rule (>=0.85 macro recall), H60's 7-class SW clip proxy (>=0.70 macro recall, <=30% abstention), and pilot sliding-window labeling on S01?
result: Code/methodology fixes committed (exploratory, pending rerun on S01/Wav2Vec2; no rerun fabricated). Prior 37b416d numerical claims are withdrawn as superseded (held-out 10-class n=2,506 acc 0.7969, macro recall 0.6394, macro F1 0.5887, held-out-cut SNR acc 0.726/0.802/0.864, abstain >=0.7 keep 73.0% acc 0.915 / >=0.9 keep 52.0% acc 0.967; 909 s sliding window 3,345 windows, 996 s / 3,944 s/audio-hour CPU, 78 merged det = 309/h, 75.1% SW_Yosefa) because pooling used //960 instead of model._get_feat_extract_output_lengths, merging crossed segment boundaries, caches were unkeyed/unvalidated, use_safetensors=True was not enforced, SNR cuts leaked from held-out, and score targets conflated H65 10-class clip macro recall, H60 7-class SW clip proxy, and H60's untested continuous gold gate. Structural limit remains: shipped weights are backbone-only without a background class. Verified by stdlib synthetic tests (tests/test_h65_detector_pilot.py).
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle Wav2Vec2 rev 737962cf0060 safetensors CC BY 4.0 (safetensors-only enforced, no pickle weights), pretraining shard train-00000 rev 54c553f649, detection validation rev c2e89807b511 (schema inspection only), classification-unbalanced rev 1026daf811 expert clips outside repo; 2026-12-28 code/test fix ran stdlib synthetic tests only, no dataset/model download or rerun executed.
discovery_change: No discovery changed.
next: Rerun fixed experiments/h65_detector_pilot.py on verified S01 inputs with fresh caches, then fine-tune with background/noise class and pass the full H60 continuous gold gate (>=2 h) before any pseudo-label scoring.
---
Plan: `experiments/h65-detector-pilot-plan.md` (pushed `b7263c4`; original script+result `37b416d`; initial record `d5e9a67`; snapshot-pushed so original local plan-before-scoring order cannot be verified from git history). Revised script `experiments/h65_detector_pilot.py` and stdlib regression tests `tests/test_h65_detector_pilot.py` are marked **exploratory** because held-out outcomes from `37b416d` were already observed. All prior `37b416d` numbers are preserved above as superseded and withdrawn pending a fresh rerun with exact conv frame lengths (`model._get_feat_extract_output_lengths`), segment-bounded detection merging, safetensors-only model validation, versioned/safe `.npz` cache invalidation, training-only SNR terciles, and separated 10-class / 7-class `SW_*` / full H60 gold-gate reporting.
