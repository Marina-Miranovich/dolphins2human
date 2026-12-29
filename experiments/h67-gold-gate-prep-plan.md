# H67 plan: gold-gate preparation (option 1, step 3)

Date: 2026-12-27. Track T02. Preparation only: no annotation, no
pseudo-label hypothesis scoring, no GitHub writes in this step.
Audit 2026-12-27: main 8880aec (through H59), open PRs #65-#69 =
H60-H64, H65/H66 parked locally; next number H67. Basis: H60 frozen
gold gate, unmet after H65 (backbone-only, macro recall 0.639) and
H66 (window recall 0.9702/precision 0.9939 curated, type macro
0.6430/0.6532, continuous slice 86% windows whistle, 147/h).

## Frozen sample design (before annotation)

- Source: S01 pretraining rev 54c553f649, CC BY 4.0, shards
  train-00000 (already local), train-00001, train-00070,
  train-00141 (downloaded for year spread), audio outside repo.
- Unit: whole pretraining segment (5-66 s). Target 2.0 h total.
- Strata: year x hydrophone x density-proxy tercile. Density proxy
  = segment RMS + spectral-flux energy computed blind to detector
  output (detector density would bias gold toward detector-visible
  audio; proxy disclosed as deviation from H60 wording).
  Overlap-proxy = top proxy quartile segments, quota 32 min;
  quiet-proxy = bottom quartile, quota 32 min; remainder mid.
  True overlap/quiet status is annotator-confirmed; a frozen
  reserve list (same seed, next in stratum) tops up any stratum
  that annotation shows short of 30 min true overlap/quiet.
- Seed 67, deterministic shuffle within stratum, sample list
  frozen in manifest before any annotation. 2019-2020 segments
  flagged leakage-risk (H60 holdout rule), capped at 15% and
  reported separately; primary gate uses 2021+ segments.
- Two blind annotators, adjudicated; detector proposals computed
  separately, never shown in blind mode.

## Gate (H60, exact)

Recall >=0.90 overall, >=0.80 overlap stratum; precision >=0.90;
type accuracy >=0.85 matched signature events; onset MAE <=50 ms;
SNR-tercile recall (low-SNR <0.70 forces restriction/modelling);
audit n=385 per type x confidence stratum after labeling.
Matching: greedy by onset distance, proposal matches gold if
|onset diff| <=0.25 s and intervals overlap. Abstention threshold
frozen before scoring gold (H66 threshold 0.5 primary).

## Deliverables

Sample manifest + segment WAV/spectrograms (outside repo),
h67-annotate.html (blind marking, export JSON/CSV, adjudication
diff), detector proposals file (separate), gate scorer validated
on synthetic gold, annotator instructions + effort estimate.
Verdict: proposal/preparation; gate itself not run.
