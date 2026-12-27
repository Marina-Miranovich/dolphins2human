# H60 plan: detector-labeling S01 pretraining corpus — feasibility and frozen validation design

Date: 2026-12-26. Track T02 (label infrastructure for reply tests).
Status: feasibility + bounded validation only. No GitHub writes in this step;
pushed commits TBD (snapshot-push disclosure placeholder).

## Question

Can S01 OpenWhistle's unlabeled pretraining corpus (31,780 continuous
segments, 114.3 h, ~180,000 whistles claimed) be detector-labeled well enough
that "no label" means "detector saw nothing", removing the
annotation-density rival that vetoed H44/H46/H48/H54/H55/H57 — and what
validation must pass before any hypothesis is scored on those labels?

## What is downloadable (checked 2026-12-26, HF API metadata only)

| Item | Revision | Size | License |
|---|---|---|---|
| dolphinteam/OpenWhistle-Pretraining | 54c553f64910e23a8d4d65365d9bb87248b5ccf6 | 79.0 GB, 162 files, 142 train shards (~0.55 GB each) | CC BY 4.0 |
| dolphinteam/OpenWhistle-Classification-Finetuning | 1026daf811f1f134d98a977e0cdd1e1129692497 | 4.64 GB | CC BY 4.0 |
| dolphinteam/OpenWhistle-Detection-Finetuning | current 7fe48c117164 (repo pins c2e89807b511) | 0.237 GB, 5,600 0.5 s windows | CC BY 4.0 |
| dolphinteam/OpenWhistle-CNN-VGG16 (weights) | 81a0a9a5b276 | 63.9 MB .pt | not stated on card |
| dolphinteam/AVES-OpenWhistle-Stage-2-320-100pct | 961e81492325 | 377.6 MB torchaudio .pt | MIT |
| dolphinteam/OpenWhistle-Wav2Vec2.0 | 737962cf0060 | 380.2 MB safetensors | CC BY 4.0 |

Full pretraining corpus (79 GB) is NOT downloaded in this step (>2 GB rule).
Per-shard download (~0.55 GB) makes a bounded pilot feasible. Weights are
small but loading .pt files is unpickling external objects — barred by repo
rules without a safe loader review; safetensors Wav2Vec2 is the safe-format
candidate. H14's template detector (no neural net) already ran on
pretraining segments and is the in-repo baseline detector.

Known composition limits (SOURCES.md, from H14): pretraining segments have
no whistle labels, no session names, no dates; only year + hydrophone +
segment start/end. Most is 2021 (16,196) and 2023 (10,940); only 2,638
segments from 2019–2020, the labeled period. Whistle-shape mix differs
strongly by year (Dana effectively absent later). Session holdout therefore
cannot be reconstructed from pretraining metadata alone; shard/year must
serve as the grouping unit, and 2019–2020 segments overlapping labeled
sessions are a leakage risk to exclude or flag.

## Frozen validation design (before any hypothesis scoring)

1. **Gold stretches.** Manually annotate continuous stretches sampled
   stratified by year × hydrophone × detector-density decile, including
   overlap-dense and quiet stretches (H49 protocol): ≥2 h total, ≥30 min
   overlap-dense, ≥30 min quiet, two blind annotators, adjudicated.
   Annotators mark every whistle onset/offset/type-or-unknown; uncertain
   events flagged, not forced.
2. **Targets (frozen).** Event recall ≥0.90 overall and ≥0.80 in
   overlap-dense stretches; precision ≥0.90; type accuracy ≥0.85 on
   matched signature events; onset MAE ≤50 ms. Abstain (do not label
   corpus) if any target missed on gold stretches.
3. **Confidence abstention.** Detector emits per-event confidence;
   threshold frozen on gold stretches to meet precision target; events
   below threshold are "unknown", excluded from primary tests, counted
   and sensitivity-included. Report abstention rate by year/SNR.
4. **SNR-stratified recall.** Recall reported in SNR terciles (gold
   stretches) and by year; if low-SNR recall <0.70, primary tests must
   either restrict to high-SNR events or model detection probability —
   detector bias must not silently replace annotation bias.
5. **Audit sample.** After labeling, human-audit random pseudo-labels
   stratified type × confidence band: n=384 per stratum bounds a
   proportion to ±5 pp at 95% worst-case (±3 pp at p=0.9 needs n≈384;
   ±2 pp needs n≈864). Minimum viable: 7 types × 2 bands × 200 = 2,800
   audits (±~4 pp at p=0.9 per stratum).
6. **Holdout.** Detector/classifier fit on train sessions only (published
   splits). Gold stretches drawn from shards/years not used for threshold
   tuning. Hypothesis tests on pseudo-labels use whole shards/years as
   clusters; 2019–2020 segments are validation-only (leakage), primary
   pseudo-labeled tests use 2021+ segments.
7. **Expected eligible n.** 114.3 h at labeled-period density
   (8,354 whistles / 261 sessions ≈ 32/session-hour... see script for
   arithmetic) — scenarios at recall 0.8/0.9, precision-filtered,
   signature share ~91%: order 10^4–10^5 events, vs 2,506 held-out expert
   labels now. Even the pessimistic scenario clears the ≥5,000 eligible
   opportunity criterion if bout/reply eligibility rates hold.

## Bounded validation run in this step

No corpus download. Instead, a clip-level proxy on local expert labels:
nearest-centroid contour classifier (peak-frequency contour, 32 points,
semitones) fit on train clips, scored once on validation+test signature
clips, with margin-based abstention and SNR-stratified accuracy. This
bounds type-classification quality of a simple in-repo-style method; it
does NOT measure continuous detection recall/false alarms, which need the
gold stretches above. Verdict rules: feasible if macro recall ≥0.70 with
abstention ≤30% at the frozen margin; inconclusive otherwise. This is a
feasibility gate, not evidence about dolphins.

Data already looked at: proposal, SOURCES.md S01 entry, HF metadata,
labels.csv counts. No pretraining audio downloaded or scored.
