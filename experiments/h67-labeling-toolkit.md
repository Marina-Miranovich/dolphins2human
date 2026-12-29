# H67 labeling toolkit: weights, proposals, and annotation tools

Published so other contributors can annotate, audit, and improve the
S01 detector-labeling pipeline (H60-H66) without redoing it.
Models, datasets, and large files stay outside this repo per repo
rules: tools and docs are here, binary assets are attached to a
release on the contributor fork. Nothing here is a validated label
set.

## What exists

| Asset | Where | Notes |
|---|---|---|
| Base model | https://huggingface.co/dolphinteam/OpenWhistle-Wav2Vec2.0 rev `737962cf0060` | CC BY 4.0, safetensors, backbone only (no head, no background class), 44.1 kHz mono |
| `top4.safetensors` | fork release asset | H66 fine-tune: layers 8-11 + 11-class head (10 types + background), 113,452,828 bytes, sha256 `0aabb59bf26ae11ebb2cefb0897db94c9abfaebda7414ddcb790ae6159c38b6e` |
| `top4_over.safetensors` | fork release asset | H66 rare-class-oversampled iteration, 113,452,828 bytes, sha256 `1239a13aaa92e47f4e5e5a3b4ba375a4035fc594cf297488f17df789fab6d53a` |
| `proposals.json` | fork release asset (small-files zip) | 1,873 detector proposals on the H67 gold sample, sha256 `ccfa1f1762c034ed41fa05a60ec467249851ab0cf5eff7d8038f428fddc4f5a1` |
| `manifest.json` | fork release asset (small-files zip) | Frozen seed-67 gold sample: 639 segments, 7,255.6 s, sha256 `ca99c5a8809aae7474168640229efcc3dc98fe91e7e7233befcf937c446f0b63` |
| `h67-annotate.html` | this repo + release zip | Blind annotation tool: spectrogram drag-mark onset/offset, type/unknown/uncertain, JSON/CSV export, adjudication diff |
| `h67-annotator-instructions.md` | this repo + release zip | Annotator instructions and effort estimate (~6-11 person-hours total) |
| `dolphin-calibration.html` | fork release asset | 4 labeled practice + 20 blind known clips; measure your whistle/not-whistle agreement before annotating |
| Gate scorer | `h67_gold_gate_prep.py score` | Implements H60 gate exactly; validated on synthetic gold |

Fine-tuned weights are partial: they cover layers 8-11 plus head and
must be combined with the base backbone (see H66 script). Safe-load
safetensors only; never load `.pt`/pickle weights.

## Proposals are NOT labels

`proposals.json` holds 1,873 H66 `top4_over` proposals (threshold
0.5, contiguous-window merge) over the 2.02 h gold sample: 929/hour,
76% `SW_Yosefa`, 589 in the quiet-proxy stratum. Continuous-audio
precision is unknown and likely poor. Do not score hypotheses on
proposals, do not treat absence as silence, and do not load them in
the blind annotation tool. Their purpose is to be scored against
human gold annotation (H60 gate: recall >=0.90, overlap recall
>=0.80, precision >=0.90, type >=0.85, onset MAE <=50 ms).

Validated numbers so far (held-out, curated): window recall 0.9702,
precision 0.9939; type accuracy 0.8216-0.8284, type macro recall
0.6430-0.6532 vs 0.85 target (rare types NSW_2/Shy/NSW_3 bind);
confidence >=0.9 keeps ~65% of clips at 0.956 accuracy.

## Regenerate everything

Inputs (outside repo, CC BY 4.0): S01 classification clips,
detection-finetuning windows rev `c2e89807b511`, pretraining shards
rev `54c553f649` (00000/00001/00070/00141 for the gold sample), base
model above. CPU torch + transformers; ~4,300 s per audio-hour.

```sh
# H65 pilot: frozen backbone + head, held-out validation
H65_MODEL=... H65_CLIPS=... H65_SHARD=... H65_DET=... H65_CACHE=... \
  python3 -I experiments/h65_detector_pilot.py
# H66 fine-tune with background class (train/eval/continuous phases)
H66_MODEL=... H66_CLIPS=... H66_DET_DIR=... H66_SHARD=... H66_CACHE=... \
  python3 -I experiments/h66_finetune_background.py all
# H67 gold sample, proposals, scorer
H67_SHARDS=... H67_DIR=... python3 -I experiments/h67_gold_gate_prep.py sample
H67_DIR=... H67_MODEL=... H67_WEIGHTS=... \
  python3 -I experiments/h67_gold_gate_prep.py proposals
python3 -I experiments/h67_gold_gate_prep.py synthetic
python3 -I experiments/h67_gold_gate_prep.py score gold.json proposals.json
```

## How to contribute

1. **Calibrate first.** Open `dolphin-calibration.html`, do the
   practice examples, then the 20 blind clips. Binary
   whistle/not-whistle agreement >=90% is the bar for audit work;
   type labels need training and a second annotator.
2. **Annotate blind.** Download the gold-sample audio segments
   (regenerate from `manifest.json` + pretraining shards; audio is
   not redistributed), open `h67-annotate.html`, mark every whistle
   onset/offset with type-or-unknown and uncertain flags. Never view
   proposals while annotating.
3. **Adjudicate.** Two annotators export JSON; use the tool's diff
   view for A-only/B-only/type disagreements; confirm true
   overlap/quiet strata (manifest strata are proxies).
4. **Score the gate.** Run the scorer on adjudicated gold vs
   `proposals.json`. Report recall/precision/type/onset/SNR strata
   whatever the outcome; a failed gate is a result.
5. **Mini-audit alternative.** Check ~100 random proposals
   whistle/not-whistle to estimate continuous precision (+/-10%)
   before committing to full annotation.

## Warnings

- No pseudo-label hypothesis scoring until the H60 gate passes.
- Type macro recall is far below target; rare-type and
  Nana/Yosefa-confusable claims are noise at current quality.
- Detector bias is SNR-dependent (tercile accuracy
  0.761/0.824/0.880); report SNR strata with any result.
- 2019-2020 gold segments are leakage-risk (labeled period), capped
  and flagged in the manifest.
- License: base model and S01 data CC BY 4.0; attribute OpenWhistle.
  Calibration audio excerpts derive from S01 under the same license.
