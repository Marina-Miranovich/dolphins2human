---
date: 2026-12-27
id: T02
owner: @Marina-Miranovich
pr: 73
question: Does partial Wav2Vec2 fine-tuning with a background class pass H66 isolated-clip 10-class macro recall (>=0.85) and curated 0.5 s window (>=0.90) pilot checks (distinct from H60 continuous event gates)?
result: S21 transfer failed on 7,476.34 s from 14 days. Matched 167/2,062 contours against 163 shifted, 35/1,109 overlapping contours, 1,228/1,800 relatively quiet seconds positive. S01 curated windows from unseen supervised sessions gave 223/230 whistles found and 2/343 noise windows flagged. Prior scores retained in the theory.
verdict: failed
sources: S01, S21
source_use: S01 OpenWhistle Wav2Vec2 rev 737962cf0060 safetensors CC BY 4.0 (fail-closed safetensors only), classification train/val/test clips, detection-finetuning rev c2e89807b511 train/val/test 0.5 s windows (sha256 verified), pretraining shard slice rev 54c553f649; nothing redistributed, no pickle payloads or non-safetensors weights. S01 split manifest audited. S21 DOLPHINFREE record 14637675, all 275 contour files for sampling and 125 CRC-checked icListen WAVs for one-to-one evaluation, no redistribution.
discovery_change: No discovery changed.
next: Separate long runs into individual events on development data, then test the frozen rule on untouched adjudicated S01 recordings under H60.
---
Plan `experiments/h66-finetune-background-plan.md`, script `experiments/h66_finetune_background.py`, regression tests `tests/test_h66_finetune_background.py`, pilot verdict **inconclusive**, transfer **failed**. Original pushed commits: plan `ba4d1e1`, script+result `b924889`, record entry `1a39bc3` (snapshot-pushed; original local commits not in pushed history). 2026-12-28 PR revision merged `origin/main` (`da92c4b`), removed copied H65 docs, enforced within-segment-only shard detection consolidation (1.0 s windows, 0.25 s hop, `<=1.0 s` starts within segment), cache schema v2 SHA-256 invalidation, fail-closed pickle and non-safetensors guards, train-fit SNR terciles, split-leakage audit/assumption reporting, and explicit separation of H66 pilot checks from H60 continuous event gates; original `top4` (`seed=0`) model, training set, and recipe preserved. External plan `0d99640`, duration correction `031c4fd`, results in `experiments/h66-transfer-results.md`.
