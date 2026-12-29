---
date: 2026-12-27
id: T02
owner: @Marina-Miranovich
pr: 73
question: Does partial Wav2Vec2 fine-tuning with a background class pass H66 isolated-clip 10-class macro recall (>=0.85) and curated 0.5 s window (>=0.90) pilot checks (distinct from H60 continuous event gates)?
result: Original b924889 run (preserved top4 seed=0 recipe, pending independent rerun after 2026-12-28 fixes): curated 0.5 s window pilot recall 0.9702 precision 0.9939 (n=1,680) passes curated check only (not H60 continuous event gates); 10-class isolated-clip macro recall 0.6430 (exploratory top4over 0.6532) misses 0.85 target (acc 0.8216/0.8284, n=2,506); shard bg 18-19% (prior 147-174 det/h and held-out-cut SNR terciles superseded pending rerun after segment-bounded consolidation and train-fit SNR fixes)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle Wav2Vec2 rev 737962cf0060 safetensors CC BY 4.0 (fail-closed safetensors only), classification train/val/test clips, detection-finetuning rev c2e89807b511 train/val/test 0.5 s windows (sha256 verified), pretraining shard slice rev 54c553f649; nothing redistributed, no pickle payloads or non-safetensors weights
discovery_change: No discovery changed.
next: Independent reproduction of preserved top4 seed=0 recipe after 2026-12-28 fixes + external validation; then H60 continuous gold annotation >=2 h (overlap/quiet strata) to test in-situ event recall/precision/onset MAE/signature accuracy before any pseudo-label scoring
---
Plan `experiments/h66-finetune-background-plan.md`, script `experiments/h66_finetune_background.py`, regression tests `tests/test_h66_finetune_background.py`, verdict **inconclusive**. Original pushed commits: plan `ba4d1e1`, script+result `b924889`, record entry `1a39bc3` (snapshot-pushed; original local commits not in pushed history). 2026-12-28 PR revision merged `origin/main` (`da92c4b`), removed copied H65 docs, enforced within-segment-only shard detection consolidation (1.0 s windows, 0.25 s hop, `<=1.0 s` starts within segment), cache schema v2 SHA-256 invalidation, fail-closed pickle and non-safetensors guards, train-fit SNR terciles, split-leakage audit/assumption reporting, and explicit separation of H66 pilot checks from H60 continuous event gates; original `top4` (`seed=0`) model, training set, and recipe preserved unchanged with no fabricated reruns.
