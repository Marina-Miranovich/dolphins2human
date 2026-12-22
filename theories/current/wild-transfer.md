---
id: T05
title: From a lagoon to open water, do whistle tools transfer to wild recordings?
needs: A whistle detector or contour descriptor fixed on OpenWhistle that is scored once on DCLDE 2011 bottlenose recordings from two sites, with recall and precision against the DCLDE contours.
---
# T05 · From a lagoon to open water

**Stage:** [HEAR](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. First test (H12, 2026-12-22) **supported** for window- and event-level whistle detection: a frozen detector fixed strictly on OpenWhistle beat the simple 3–22 kHz energy detector across both wild sites, all six evaluation files, and all six leave-one-file-out folds. Individual pitch-contour tracing transfer and a same-equipment check remain open.

## The question

A tool trained on one pod in Eilat ([S01](../../SOURCES.md#s01)) may only work there. Does it find and trace whistles in wild recordings from Palmyra Atoll and Southern California ([S02](../../SOURCES.md#s02))?

## Why it matters

Every later stage needs whistles found and traced in new recordings. A tool that only works in one place cannot test anything across populations.

## A test that could fail

- **Ground truth:** DCLDE 2011 contours. The development set holds 1,542 Palmyra and 1,666 Southern California bottlenose contours, and the evaluation set 2,170 and 1,805 (counted by contour_summary.py on 2026-12-21).
- **Score:** recall and precision of detected whistles, matched by time and frequency overlap; report by site and by file.
- **Rival explanation:** equipment. DCLDE warns that sites used different recorders. Compare sites only with that caveat, and never treat a site difference as a population difference without a same-equipment check.
- **Would count against:** recall on wild files below what a simple energy detector reaches.

## Result 2026-12-22 (H12: whistle detection transfer)

**Verdict: supported** on all four pre-registered conditions. Plan, committed before any DCLDE 2011 audio sample, spectrogram, `.ann` contour timestamp, or score was read: [h12-wild-transfer-plan.md](../../experiments/h12-wild-transfer-plan.md). Code: [h12_wild_transfer.py](../../experiments/h12_wild_transfer.py).

**Data and verified checksums:**
- **Train / validation / in-domain test:** OpenWhistle `Detection-Finetuning` ([S01](../../SOURCES.md#s01), revision `c2e89807b51142e106b76d486f4cf620ec63c1fb`; `labels.csv` SHA-256 `e86b0165c8ef9a415af18d2feb1ed6ee7af428f8c572a7545699fb308d178a11`): 5,600 mono 96 kHz clips of 0.500 s (`train` 3,920, `validation` 840, `test` 840; balanced 50/50 whistle vs noise; 0 abstentions).
- **Wild transfer evaluation (scored once):** All 6 DCLDE 2011 bottlenose evaluation WAV + `.ann` pairs ([S02](../../SOURCES.md#s02), 2011 annotations; `manifest-2011.csv` SHA-256 `0cc292fac087552171ba0166775f6d4746ea8dd504e25edd086737a79357996b`, `manifest-eval-wavs.csv` SHA-256 `66128a25c82c9377a2c6a9d970b8194942525047c82d02c4017604809a2dc852`, all 12 file SHA-256s verified). All 6 WAVs (192 kHz mono, 782.44 s total) were polyphase-decimated 2:1 to 96 kHz and sliced into 3,121 windows of 0.500 s with 0.250 s hop (0 abstentions).

### OpenWhistle selection and in-domain benchmark

All eight candidates trained on OpenWhistle `train` (38 gain-, tilt-, and pitch-location-invariant tonal ridge features in 3–22 kHz) reached validation PR-AUC 0.9944 to 0.9979. `LR(C=10.0)` won strictly on OpenWhistle `validation` PR-AUC (`0.9979`, ROC-AUC `0.9975`) with frozen F1-maximizing threshold `0.7200` (val F1 `0.9831`, recall `0.9667`, precision `1.0000`). Its largest standardized coefficients contrast modulated ridge prominence against stationary prominence (`ptf_max_p95` +3.59, `r_max_p90` -3.54, `run6_freq_span` +3.19, `kurtosis_p95` +2.81). The primary simple rival `B1` (`p99.5 - median` in 3–22 kHz) chose validation threshold `21.503 dB`; secondary rivals `B2` (temporal burstiness) and `B3` (3–22 vs 0.5–48 kHz band ratio) chose `2.222 dB` and `-4.227 dB`.

| OpenWhistle split (n) | Model | F1 | Recall | Precision | FPR | PR-AUC | ROC-AUC | Rec@FPR10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `train` (3,920) | OW `LR(C=10.0)` | 0.972 | 0.949 | 0.995 | 0.005 | 0.993 | 0.991 | 0.979 |
| `train` (3,920) | `B1` (peak-med) | 0.726 | 0.880 | 0.618 | 0.544 | 0.725 | 0.757 | 0.350 |
| `validation` (840) | OW `LR(C=10.0)` | 0.983 | 0.967 | 1.000 | 0.000 | 0.998 | 0.998 | 0.990 |
| `validation` (840) | `B1` (peak-med) | 0.745 | 0.886 | 0.642 | 0.493 | 0.752 | 0.776 | 0.412 |
| `test` (840) | OW `LR(C=10.0)` | 0.982 | 0.969 | 0.995 | 0.005 | 0.996 | 0.993 | 0.993 |
| `test` (840) | `B1` (peak-med) | 0.753 | 0.931 | 0.633 | 0.540 | 0.721 | 0.778 | 0.295 |
| `test` (840) | `B2` (temp-burst) | 0.667 | 0.990 | 0.502 | 0.981 | 0.470 | 0.456 | 0.076 |
| `test` (840) | `B3` (rel-band) | 0.639 | 0.817 | 0.524 | 0.740 | 0.638 | 0.618 | 0.226 |

On OpenWhistle `test` by `source_label` (60 clips each; 420 noise): OW positive rate is Dana 1.000, Nikita 1.000, Nana 0.983, Luna 0.967, Neo 0.967, Yosefa 0.950, NSW_1 0.917, and noise 0.005 (2/420) vs `B1` noise FPR 0.540 (227/420).

### DCLDE 2011 wild transfer: overall and by site

Of 3,975 annotated contours across the 6 evaluation files, 2,479 qualified (`>= 50 ms` inside 3–22 kHz; 1,366 Palmyra, 1,113 SoCal), 720 were excluded as `< 50 ms` in-band fragments, and 776 were excluded as out-of-band (all 776 have median frequency `> 22 kHz`, largely upper harmonics; 0 below 3 kHz). Annotation spans covered virtually the full duration of every file (within 0.0–3.4 s of file start/end).

| Subset (windows / pos / prev) | Model | F1 | Recall | Precision | FPR | PR-AUC | ROC-AUC | Rec@FPR10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Pooled** (3,121 / 2,134 / 0.684) | **OW `LR(C=10.0)`** | **0.844** | **0.732** | **0.995** | **0.008** | **0.982** | **0.956** | **0.903** |
| Pooled | `B1` (peak-med) | 0.313 | 0.203 | 0.675 | 0.212 | 0.709 | 0.556 | 0.117 |
| Pooled | `B2` (temp-burst) | 0.645 | 0.661 | 0.630 | 0.839 | 0.558 | 0.309 | 0.008 |
| Pooled | `B3` (rel-band) | 0.660 | 0.638 | 0.684 | 0.637 | 0.730 | 0.505 | 0.171 |
| **6-file macro mean** | **OW `LR(C=10.0)`** | **0.835** | **0.726** | **0.990** | **0.008** | **0.968** | **0.951** | **0.897** |
| 6-file macro mean | `B1` (peak-med) | 0.307 | 0.247 | 0.811 | 0.114 | 0.805 | 0.751 | 0.438 |
| **Palmyra Atoll** (1,608 / 1,287 / 0.800) | **OW `LR(C=10.0)`** | **0.836** | **0.720** | **0.996** | **0.012** | **0.988** | **0.950** | **0.890** |
| Palmyra Atoll | `B1` (peak-med) | 0.312 | 0.185 | 1.000 | 0.000 | 0.938 | 0.781 | 0.531 |
| **Southern California** (1,513 / 847 / 0.560) | **OW `LR(C=10.0)`** | **0.855** | **0.751** | **0.994** | **0.006** | **0.979** | **0.967** | **0.928** |
| Southern California | `B1` (peak-med) | 0.313 | 0.231 | 0.484 | 0.314 | 0.554 | 0.467 | 0.129 |
| Non-overlapping 0.5 s sens. (1,562 / 1,075) | OW `LR(C=10.0)` | 0.842 | 0.729 | 0.995 | 0.008 | 0.981 | 0.953 | 0.897 |
| Non-overlapping 0.5 s sens. (1,562 / 1,075) | `B1` (peak-med) | 0.319 | 0.208 | 0.679 | 0.218 | 0.709 | 0.549 | 0.112 |

Matched-FPR check (pooled): at `B1`'s FPR (`0.212`), OW reaches recall `0.930` vs `B1`'s `0.203`; at OW's FPR (`0.008`), `B1` reaches recall `0.011` vs OW's `0.732`.

Event-level merged detections (`>= 50 ms` overlap against qualifying contours):

| Scope | Model | Contour recall | Merged-event recall | Predicted-event precision | Event F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| **Pooled (6 files)** | **OW `LR(C=10.0)`** | **0.905** (2,244 / 2,479) | **0.770** (530 / 688) | **0.994** (171 / 172) | **0.868** |
| Pooled (6 files) | `B1` (peak-med) | 0.296 (733 / 2,479) | 0.190 (131 / 688) | 0.856 (101 / 118) | 0.312 |
| Palmyra Atoll | OW `LR(C=10.0)` | 0.901 (1,231 / 1,366) | 0.757 (309 / 408) | 1.000 (97 / 97) | 0.862 |
| Palmyra Atoll | `B1` (peak-med) | 0.398 (544 / 1,366) | 0.181 (74 / 408) | 1.000 (63 / 63) | 0.307 |
| Southern California | OW `LR(C=10.0)` | 0.910 (1,013 / 1,113) | 0.789 (221 / 280) | 0.987 (74 / 75) | 0.877 |
| Southern California | `B1` (peak-med) | 0.170 (189 / 1,113) | 0.204 (57 / 280) | 0.691 (38 / 55) | 0.314 |

### Per-file breakdown and leave-one-file-out robustness

| Site | File (fmt, dur, qual contours, win prev) | OW F1 | B1 F1 | OW Rec | B1 Rec | OW Prec | OW FPR | OW AP | B1 AP | OW cRec | B1 cRec |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| palmyra | `FS480Palmyra070924x03x0002` (PCM_16, 120.0 s, 543, 0.808) | 0.892 | 0.453 | 0.806 | 0.293 | 1.000 | 0.000 | 0.995 | 0.977 | 0.950 | 0.571 |
| palmyra | `palmyra072006-060808-001522` (PCM_16, 163.1 s, 527, 0.813) | 0.809 | 0.117 | 0.682 | 0.062 | 0.994 | 0.016 | 0.987 | 0.944 | 0.882 | 0.203 |
| palmyra | `palmyra072006-060808-234000` (PCM_16, 120.1 s, 296, 0.777) | 0.811 | 0.397 | 0.685 | 0.247 | 0.992 | 0.019 | 0.980 | 0.914 | 0.845 | 0.429 |
| socal | `B14h20m06s08jan2011y` (PCM_24, 134.3 s, 88, 0.211) | 0.732 | 0.244 | 0.593 | 0.292 | 0.957 | 0.007 | 0.865 | 0.222 | 0.784 | 0.352 |
| socal | `CC0704-TA15-070406-140350` (PCM_16, 122.0 s, 821, 0.944) | 0.832 | 0.017 | 0.712 | 0.009 | 1.000 | 0.000 | 0.998 | 0.981 | 0.916 | 0.013 |
| socal | `CC0808-TA12-080820-154920` (PCM_16, 123.1 s, 204, 0.560) | 0.934 | 0.614 | 0.880 | 0.578 | 0.996 | 0.005 | 0.985 | 0.792 | 0.941 | 0.721 |

OW beats `B1` on F1, recall, PR-AUC, and contour recall on **6 of 6 files**. Across all **6 leave-one-file-out folds**, OW window F1 stays between `0.829` and `0.855` (vs `B1` `0.243` to `0.372`, `dF1` `+0.475` to `+0.586`) and OW PR-AUC stays between `0.976` and `0.989` (vs `B1` `0.664` to `0.856`, `dAP` `+0.133` to `+0.315`).

Against the pre-registered decision rules:

| Condition | Needed for supported | Observed | Met |
| --- | --- | --- | --- |
| C1: Pooled F1 & PR-AUC margin | `dF1 >= 0.05` and `dPR-AUC >= 0.05` | `dF1 = +0.531`, `dPR-AUC = +0.273` | yes |
| C2: Both sites individually | `F1 > B1`, `AP > B1`, `Rec >= 0.50`, `Prec >= 0.50` at Palmyra and SoCal | Palmyra F1 0.836 (Rec 0.720, Prec 0.996, AP 0.988); SoCal F1 0.855 (Rec 0.751, Prec 0.994, AP 0.979) | yes |
| C3: Recall (`B1` FPR = 0.212 <= 0.50) | `Rec@FPR10 > B1`, window recall `>= B1`, contour recall `>= B1` | Rec@FPR10 0.903 vs 0.117; win rec 0.732 vs 0.203; contour rec 0.905 vs 0.296 | yes |
| C4: LOO and per-file consistency | Beats `B1` on F1 & AP in 6/6 LOO folds and F1 in `>= 4/6` files | 6/6 LOO folds, 6/6 individual files | yes |

No refutation line was reached.

### Equipment caveat, counterexamples, and error audit

- **Equipment shift is visible even when transfer succeeds:** `B14h20m06s08jan2011y` (the sole 24-bit `PCM_24` recording, with sparse whistles at `0.211` window prevalence) is both the hardest file for OW (`F1 = 0.732`, `PR-AUC = 0.865`, `Rec = 0.593`) and a total failure for `B1` (`PR-AUC = 0.222`, essentially chance, `FPR = 0.296`). On `CC0704-TA15-070406-140350` (towed array, `0.944` prevalence), `B1` ranks whistles well (`PR-AUC = 0.981`) yet suffers catastrophic threshold shift (`F1 = 0.017`, `Rec = 0.009`) because its 3–22 kHz peak-to-median floor sits below OpenWhistle's `21.5 dB` threshold. Because deployments use distinct hardware, the small Palmyra vs SoCal differences (`F1` `0.836` vs `0.855`) cannot be interpreted as biological population differences.
- **False positives (only 8 of 987 negative windows, FPR `0.008`, 4 Palmyra + 4 SoCal):** An exploratory check of the `.ann` contours around all 8 FP windows showed that **5 of the 8 actually overlap real annotated whistles** that fell just under the 50 ms in-band cutoff (`palmyra072006-060808-001522` at 97.75 s [45 ms overlap] and 112.25 s [17 ms]; `CC0808-TA12-080820-154920` at 96.75 s [37 ms]; `B14h20m06s08jan2011y` at 122.50 s and 122.75 s [an annotated 17.7–23.0 kHz whistle whose <22 kHz part was <50 ms]). Only **3 windows** (0.3% of negatives) had no overlapping annotation—`palmyra072006-060808-234000` at 53.00 s (`4.03 kHz`, `r95 = 21.8 dB`, `run6 = 89.7 ms`) and 113.50 s (`3.28 kHz`), and `B14h20m06s08jan2011y` at 34.00 s (`3.47 kHz`, `run6 = 103.3 ms`, the sole false-positive predicted event out of 172)—all sitting in 3.3–4.0 kHz (low-frequency tonal noise or unannotated low-pitch tonals).
- **False negatives (571 of 2,134 positive windows; 235 of 2,479 qualifying contours):** The frozen OpenWhistle threshold (`0.720`, chosen where OpenWhistle validation reached 100% precision) is conservative in open water. Exploratory oracle thresholding on DCLDE (`thr = 0.100`) raises OW window F1 from `0.844` to `0.927` (`Rec = 0.893`, `Prec = 0.965`, `FPR = 0.071`), whereas `B1`'s oracle ceiling (`F1 = 0.815`, `FPR = 0.966`) still trails frozen OW. The hardest misses (e.g., `palmyra072006-060808-001522` at 138.00 s and 40.00 s; `B14h20m06s08jan2011y` at 14.50 s) are low-SNR or short-ridge windows (`r95 = 8.6–10.2 dB`, `run6 = 13.6–27.2 ms`, `click_drop = 3.5–4.7 dB`).

### Strongest limitations

1. **Detection is not contour tracing:** This experiment detects 0.5 s windows and merged time intervals containing whistles; it does not trace individual overlapping pitch contours `f0(t)` or measure contour-tracking frequency error, fragmentation, or harmonic rejection. For that reason, the repository's Stage 1 (`HEAR`) progress bar remains at level 0.
2. **High positive prevalence in DCLDE evaluation:** 68.4% of evaluation windows contain whistles (94.4% in `CC0704`), which lifts raw PR-AUC baselines. Prevalence-invariant ROC-AUC (`0.956` pooled, `0.951` macro), Rec@FPR10 (`0.903` vs `0.117`), and the sparse 24-bit file `B14h20m06s08jan2011y` (`prev = 0.211`, OW `PR-AUC = 0.865` vs `B1` `0.222`) confirm genuine discrimination, but testing on long whistle-sparse wild recordings (hours of ocean background noise) is still needed to measure false-alarm rates per hour.
3. **Band and length exclusions:** 776 of 3,975 DCLDE contours (`19.5%`) lay above 22 kHz (mostly harmonics, plus high-frequency tails) and 720 (`18.1%`) were `< 50 ms` in 3–22 kHz; a 3–22 kHz detector cannot evaluate whistles exclusively above 22 kHz.
4. **Single target species and no same-equipment cross-site control:** Only bottlenose recordings were scored; non-bottlenose delphinids (e.g., DCLDE common dolphins) and non-whistle tonal boat/sonar noise were not explicitly tested as hard negatives.

### Next decisive test

Fix a pitch-contour tracer (and optional unsupervised noise-floor threshold adaptation) strictly on OpenWhistle ([S01](../../SOURCES.md#s01)) and score it once on DCLDE 2011 evaluation ([S02](../../SOURCES.md#s02)) for contour recall, false-positive contours per minute, fragmentation, and frequency deviation against the `.ann` ground truth, alongside whistle-free ocean background stretches (such as the two zero-whistle DCLDE development files) to measure true false-alarm rates per hour.
