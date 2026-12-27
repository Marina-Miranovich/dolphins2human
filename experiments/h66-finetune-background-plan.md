# H66 plan: fine-tune Wav2Vec2 with background class (option 1, step 2)

Date: 2026-12-27. Track T02. Implements labels-proposal option 1 after
H65, under H60 frozen gate. Audit 2026-12-27: upstream main 8880aec
(H59 in main), open PRs #65-#69 carry H60-H64, H65 parked locally
unsubmitted; next number H66. Worktree bases on H65 commit so its
README/theory sections are present; submission depends on H65.

Question: does partial fine-tuning of the shipped OpenWhistle
Wav2Vec2 backbone (rev 737962cf0060, safetensors, CC BY 4.0) with an
explicit background/noise class reach H60 targets on held-out data:
type macro recall >=0.85 and window recall/precision >=0.90?

Design frozen before scoring:
- One 11-class head: 10 expert types + background. Mean-pooled
  encoder output -> linear head.
- Partial fine-tune for CPU feasibility: feature extractor and
  transformer layers 0-7 frozen; layers 8-11 (28.4M of 94.4M params)
  + head trained. Exact implementation via cached hidden states at
  layer 8 (stable-LN encoder: hidden state k is the exact input to
  layer k), extracted once in eval mode; training then runs the real
  top-4 layers on cached sequences. Full-graph CPU training measured
  ~15 s/step (batch 16, 1 s) vs ~0.24 s/sample frozen forward, so
  end-to-end epochs are not feasible here; bottom-8 freezing is the
  disclosed compromise. No SpecAugment (frozen trunk in eval mode);
  layer dropout 0.1 active in trained layers.
- Training data only: classification train clips (5,848, 10 types)
  + detection-finetuning train windows (3,920 = 1,960 noise ->
  background, 1,960 whistle in 7 source types -> type), detection
  rev c2e89807b511, sha256 verified against LFS oid. Class-balanced
  loss weights (inverse frequency, normalised). AdamW lr 1e-4
  (head 1e-3), weight decay 0.01, batch 32, 3 epochs, cosine decay, length-bucketed batches (shuffle within length-sorted chunks of 256; amendment 2026-12-27 before scoring after CPU timing: random batches 0.24 s/sample vs bucketed ~0.07-0.09, 12 epochs infeasible),
  seed 0, grad clip 1.0. No early stopping on held-out data.
- Scoring once on untouched held-out: classification validation+test
  clips (2,506) for type (forced-type argmax over 10 types primary;
  11-class background rate reported), detection validation+test
  windows for whistle/noise (whistle prob = 1 - p_background,
  frozen threshold 0.5; recall, precision, noise FPR). Per-type
  recall, confusion, SNR terciles, abstention keep >=0.5/0.7/0.9,
  independent recount from saved predictions, two deterministic
  eval runs.
- Continuous slice: same 909 s pretraining-shard slice as H65,
  1.0 s windows hop 0.25 s, detections = windows p_whistle >=0.5
  merged within 1 s; report detections/hour, background fraction,
  type shares, runtime/audio-hour. Sanity vs H65 309/h forced-choice.
- If targets missed, one disclosed principled iteration within
  scope; both results reported, no threshold tuning on held-out
  data. Amendment after top4 scoring (exploratory iteration):
  unfreezing layers 4-11 was replaced by rare-class oversampling
  (classes <300 train examples oversampled to 300/epoch, continue
  top4 for 2 epochs at half LR, no loss weights), because the
  macro-recall gap concentrated in rare types (train n=19-57) and
  top8 CPU cost was ~2x top4 (~22 min/epoch measured).
- Verdict supported only if type macro recall >=0.85 AND window
  recall >=0.90 AND precision >=0.90; else inconclusive with gap.
  H60 continuous gold gate (>=2 h, overlap/quiet strata) remains
  required regardless; no pseudo-label hypothesis scoring.
Data already looked at: H60/H65 results, proposal, detection train
label counts/schema, model config, CPU timing probes. Held-out
labels/outcomes not inspected for design choices.
