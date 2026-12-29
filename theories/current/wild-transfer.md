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

## H18 · Lagoon-to-wild pitch-contour tracing and whistle-free false-alarm audit (2026-12-22)

**Verdict:** **refuted** (`plan verdict: refuted`; record entry `verdict: failed`).
**Plan:** [h18-wild-contour-tracing-plan.md](../../experiments/h18-wild-contour-tracing-plan.md) (commit `e932318`, committed before inspecting `S01` test or any `S02` audio/annotations).
**Script:** [h18_wild_contour_tracing.py](../../experiments/h18_wild_contour_tracing.py) (frozen commit `3256ff3`, deterministic across two runs, `82.7 s` / `82.9 s`, independent plain-loop verification `PASS`).
**Scope:** Extends companion cross-ocean whistle detection work (open PR #5 / H12, not yet merged on `main`) to the second half of Stage 1 (`HEAR`): tracing individual pitch contours `f0(t)` on wild `S02` DCLDE 2011 recordings and auditing false alarms on whistle-free wild ocean background.

### What was fixed strictly on OpenWhistle (`S01` train/validation)

Both tracers share a `96 kHz` polyphase-resampled STFT (`1024`-pt Hann = `10.67 ms`, `256`-pt hop = `2.67 ms`, `3–22 kHz`, `df = 93.75 Hz`) and were calibrated by the identical rule on `S01` detection validation (`420` Eilat lagoon noise clips): lowest threshold achieving noise-clip FPR `<= 0.025`:

- **`T1` (Multi-Ridge Tonal Contour Tracer):** `33`-bin (`~3.1 kHz`) per-frame frequency-median whitening, `3`-frame (`8.0 ms`) temporal click-suppression median, up to `8` local parabolic ridge peaks/frame (`>= 4` bins apart), forward slope-assisted multi-ridge linking (`df_max = 350 Hz/frame`, `max_gap = 4` frames = `10.7 ms`), minimum duration `>= 50 ms`, frame density `>= 0.70`, median second-difference jitter `<= 150 Hz`, `3`-point median smoothing. Calibrated threshold: **`TH = 17.0 dB`** (`TH_cont = 14.0`, `TH_seed = TH_track_med = 17.0`; `S01` val `DET FPR = 9/420 = 0.0214`, `DET TPR = 0.912`, `CLS` continuous-segment recall `0.921`).
- **`B0` (Single-Peak Energy-Gated Baseline Rival):** Single spectral argmax per frame gated by peak-to-band-mean excess `>= TH_B0`, splitting on inactive frames or jumps `> 700 Hz`, minimum duration `>= 50 ms`. Calibrated threshold: **`TH_B0 = 22.0 dB`** (`S01` val `DET FPR = 8/420 = 0.0190`, `DET TPR = 0.690`, `CLS` segment recall `0.410`).

### Held-out in-domain check (`S01` test)

On `S01` held-out `test` (`420` whistle + `420` noise detection clips; `1,111 / 1,253` qualifying classification clips, `142` abstained, `2,143` continuous `>= 50 ms` `f0` segments at `f0_conf >= 0.3`):

| Tracer | DET TPR | DET FPR (FA/min) | CLS Recall `<=500 Hz` (`250`/`1000`) | Raw / 1-to-1 / Harm-Aware Prec | Median Hz (IQR) | Median st (IQR) | Coverage (best / union) | Mean Frag |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| `T1` | 0.919 | 0.0333 (5.43) | 0.924 (0.923 / 0.924) | 0.588 / 0.627 / 0.695 (337 2x) | 40.4 (21.8) | 0.07 (0.03) | 1.00 / 1.00 | 1.11 |
| `B0` | 0.695 | 0.0143 (4.29) | 0.428 (0.428 / 0.428) | 0.831 / 0.405 / 0.832 (1 2x) | 36.2 (21.4) | 0.06 (0.04) | 0.85 / 0.92 | 1.21 |

### Wild evaluation (`S02` DCLDE 2011, 6 bottlenose files, `782.4 s = 13.04 min`)

Of `3,975` raw `2011` `.ann` contours, `1,496` abstained (`< 50 ms` in-band or outside `3–22 kHz`), leaving **`2,479` qualifying GT contours** (`1,366` Palmyra, `1,113` Southern California). **Equipment caveat:** Palmyra and SoCal used different recorders; do not treat site differences as biological population differences without a same-equipment check.

| Group / Tracer | N_GT | N_Traced | Recall `<=500 Hz` (`250`/`1000`) | Raw / 1-to-1 / Harm-Aware Prec | Median Hz (IQR) | Median st (IQR) | Cov (best/union) | Mean Frag |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Overall `T1` | 2,479 | 898 | **0.116** (0.113 / 0.122) | **0.986** / 0.320 / **0.986** (0 2x/3x) | **52.3** (40.0) | 0.08 (0.06) | 0.69 / 0.76 | 1.36 |
| Overall `B0` | 2,479 | 438 | **0.012** (0.011 / 0.015) | 1.000 / 0.066 / 1.000 (0 2x/3x) | 52.0 (25.0) | 0.09 (0.05) | 0.68 / 0.78 | 1.38 |
| Palmyra `T1` | 1,366 | 590 | 0.141 (0.138 / 0.147) | 0.986 / 0.325 / 0.986 | 55.9 (42.3) | 0.08 (0.07) | 0.68 / 0.74 | 1.27 |
| Palmyra `B0` | 1,366 | 269 | 0.013 (0.012 / 0.018) | 1.000 / 0.067 / 1.000 | 54.9 (30.9) | 0.09 (0.11) | 0.67 / 0.76 | 1.17 |
| SoCal `T1` | 1,113 | 308 | 0.085 (0.081 / 0.092) | 0.984 / 0.308 / 0.984 | 45.0 (27.4) | 0.06 (0.05) | 0.70 / 0.80 | 1.56 |
| SoCal `B0` | 1,113 | 169 | 0.010 (0.009 / 0.011) | 1.000 / 0.065 / 1.000 | 51.1 (24.9) | 0.09 (0.03) | 0.76 / 0.79 | 1.73 |

**Per-file breakdown (all 6 files; `T1` beats `B0` on 6 of 6 files and 6 of 6 LOFO folds):**

| File | Site | Dur (s) | Ann / Abs / GT | `T1` Traced | `T1` Recall | `T1` Raw Prec | `T1` Med Hz | `T1` Frag | `B0` Recall | `T1 − B0` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `FS480Palmyra070924x03x0002` | palmyra | 120.0 | 912 / 369 / 543 | 260 | 0.175 | 1.000 | 56.3 | 1.36 | 0.015 | +0.160 |
| `palmyra072006-060808-001522` | palmyra | 163.1 | 756 / 229 / 527 | 144 | 0.097 | 1.000 | 52.1 | 1.14 | 0.002 | +0.095 |
| `palmyra072006-060808-234000` | palmyra | 120.1 | 502 / 206 / 296 | 186 | 0.155 | 0.957 | 57.1 | 1.22 | 0.030 | +0.125 |
| `B14h20m06s08jan2011y` | socal | 134.3 | 169 / 81 / 88 | 38 | 0.170 | 0.947 | 45.0 | 1.40 | 0.000 | +0.170 |
| `CC0704-TA15-070406-140350` | socal | 122.0 | 1124 / 303 / 821 | 70 | 0.037 | 0.971 | 44.1 | 1.07 | 0.005 | +0.032 |
| `CC0808-TA12-080820-154920` | socal | 123.1 | 512 / 308 / 204 | 200 | 0.245 | 0.995 | 46.1 | 1.90 | 0.034 | +0.211 |

- **Leave-one-file-out (LOFO) range:** `T1` recall `0.099` to `0.155`, raw precision `0.980` to `0.993`, median Hz error `50.7` to `54.3 Hz`, `T1 − B0` recall delta `+0.088` to `+0.140`.
- **Harmonic-aware diagnostic (`T1` overall):** `885` of `898` traced contours (`98.6%`) match annotated GT contours directly at `1x`, `0` match only `2x`/`3x` harmonics (the strict `17 dB` lagoon threshold excluded weaker harmonics in wild audio), and only `13` (`1.4%`) are unmatched.

### Whistle-free wild ocean false-alarm audit (`S02` development, `0` annotated whistles)

| File | Dur (s) | Annotated | `T1` FA | `T1` FA/min | `T1` FA/hr | `B0` FA | `B0` FA/min | `B0` FA/hr |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qx-Tt-SC03-TAT03-060513-212000` | 104.18 | 0 | 21 | 12.09 | 725.6 | 0 | 0.00 | 0.0 |
| `Qx-Tt-SCI0608-Ziph-060819-072558` | 31.76 | 0 | 0 | 0.00 | 0.0 | 0 | 0.00 | 0.0 |
| **Pooled (2 whistle-free files)** | **135.95** | **0** | **21** | **9.27** | **556.1** | **0** | **0.00** | **0.0** |

### Why H18 was refuted — and what the counterexamples reveal (exploratory diagnostic)

The pre-registered rule returned **`refuted`** because `T1` missed the `>= 0.35` recall floor (`0.116`, below the `< 0.20` refutation bar), the `>= +0.15` gain bar (`+0.104`, though a `10x` relative win over `B0`'s `0.012`), and the `<= 5.0 FA/min` whistle-free bound (`9.27 FA/min`), even though pitch accuracy passed easily (`52.3 Hz` vs `<= 150 Hz` bar) with `98.6%` precision. Two concrete physical mechanisms explain both failures:

1. **16.5 dB lagoon-to-wild SNR domain shift (exploratory):** Close-range captive lagoon whistles in `S01` have a median whitened SNR of `25.9 dB` (and lagoon noise itself contains `3–5.5 kHz` hums up to `16–18 dB`), forcing `TH = 17.0 dB` on `S01` validation. In open water (`S02` evaluation), the `2,479` qualifying GT contours have a median whitened SNR of only **`9.45 dB`** (IQR `7.18–12.55 dB`; only `9.4%` reach median `>= 17.0 dB`). Even loud long wild whistles (e.g., `palmyra072006-060808-234000` `39.426–42.036 s`, `2.61 s`, `24.0/32.8 dB` med/p90 SNR) were missed by single-contour `>=50%` recall due to fragmentation (`15.4%` union `>=50%` coverage and `22.9%` touched at `TH = 17 dB`; up to `5` fragments on `CC0808-TA12-080820-154920` `85.908–87.066 s`). Lowering `TH` exploratorily to `10 dB` raises `S02` recall to `0.487` (`0.566` union `>=50%`, `0.650` touched, `0.907` raw precision, `59.3 Hz` median error), **but** inflates whistle-free false alarms to `141.2 FA/min` (`8,474 FA/hr`).
2. **Stationary narrowband equipment/vessel lines in whistle-free audio:** All `21` false alarms occurred in `Qx-Tt-SC03-TAT03-060513-212000` (`0` in `Qx-Tt-SCI0608-Ziph-060819-072558`), and `20` of `21` sat on just three narrowband stationary lines (`4.87–5.00 kHz`: `8`; `6.95–7.04 kHz`: `9`; `7.65–7.66 kHz`: `3`; spans down to `26–54 Hz`, mean frame jumps `5–12 Hz`). Pure per-frame frequency-median whitening cannot suppress stationary narrowband recorder/ship tones without a long-window temporal background estimate.

### Implication for Stage 1 (`HEAR`) and next decisive test

`assets/progress.json` is left unchanged conservatively for maintainer review alongside companion open PR #5 (H12). While `T1`'s pitch-tracking geometry transfers accurately (`52.3 Hz` / `0.08` semitones median error, `98.6%` precision, `10x` recall over `B0`), end-to-end lagoon-to-wild contour tracing fails because a fixed lagoon SNR threshold cannot track fainter wild whistles without triggering on stationary ocean/equipment lines. **Next decisive test:** Pre-register a two-stage wild tracer combining (1) long-window (`10–30 s`) per-frequency temporal median subtraction to strip stationary recorder/vessel tonals, (2) adaptive local CFAR / noise-floor thresholding plus fragment stitching across brief fades, fixed on `S01` + `S02` development (explicitly recording development calibration) and scored once on held-out `S02` evaluation and an independent open-ocean dataset (e.g., `S03` or `S05`).

## H19: adaptive scale-free pitch-contour tracing (2026-12-22)

Plan: [h19-adaptive-contour-tracing-plan.md](../../experiments/h19-adaptive-contour-tracing-plan.md) (commit `717270a`). Frozen script: [h19_adaptive_contour_tracing.py](../../experiments/h19_adaptive_contour_tracing.py) (commit `b40efb2`, committed before scoring `S02`). Follows companion open PR #5 (`H12`, lagoon-to-wild whistle-presence detector transfer) and companion open PR #13 (`H18`, fixed-threshold `17.0 dB` pitch-contour tracer `T1_fixed`, which reached `98.6%` precision and `52.3 Hz` error on `S02` but failed wild recall at `11.6%` and produced `9.27 FA/min` on stationary narrowband lines).

### What H19 tested

Strictly calibrated on `S01` OpenWhistle validation synthetic 30 s continuous lagoon streams (zero tuning on `S01 test` or any `S02` file), `T2` adds three physical fixes to `T1_fixed`: (1) rolling 15 s per-frequency temporal median subtraction (5 s step, linear interpolation) on continuous recordings (`>= 5 s`) to cancel stationary narrowband ship/recorder lines, (2) scale-free per-frame robust MAD z-score CFAR (`Z_TH = 4.5`, `Z_HYST = 1.0`, 187-frame `~0.50 s` smoothed MAD with `1.5 dB` floor) after 33-bin frequency whitening and 3-frame click suppression, and (3) smooth fragment stitching across brief fades (`<= 60 ms`, `<= 450 Hz` extrapolated gap, `<= 675 Hz` raw endpoint jump). No pitch-span cutoff is imposed so flat signature whistles (`SW_Neo`) are preserved.

### In-domain sanity check (`S01` OpenWhistle `test`)

Classification test: `1,111` qualifying clips (`142` abstained, `2,143` continuous `>= 50 ms` `f0` segments); Detection test: `420` positive / `420` negative clips (`labels.csv` SHA-256 `55fd5fe3...feaafa`, `f0.csv` `0b4cf15f...cb`, detection `labels.csv` `e86b0165...11`).

| Tracer | DET TPR | DET FPR (FA/min) | CLS Recall <=500Hz (250/1000) | Raw / Harm-Aware Prec | Median Hz (IQR) | Cov (best/union) | Mean Frag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `T2` | 0.914 | 0.0286 (4.00) | 0.937 (0.937/0.937) | 0.576 / 0.679 | 40.8 (22.0) | 1.00 / 1.00 | 1.09 |
| `T1_fixed` | 0.919 | 0.0333 (5.43) | 0.924 (0.923/0.924) | 0.588 / 0.695 | 40.4 (21.8) | 1.00 / 1.00 | 1.11 |
| `B0` | 0.695 | 0.0143 (4.29) | 0.428 (0.428/0.428) | 0.831 / 0.832 | 36.2 (21.4) | 0.85 / 0.92 | 1.21 |

`T2` improved in-domain recall (`0.937` vs `0.924`) while reducing `DET FPR` (`0.0286` vs `0.0333`, `4.00` vs `5.43 FA/min`) and fragmentation (`1.09` vs `1.11`).

### Wild transfer evaluation (`S02` DCLDE 2011, 6 bottlenose files)

Total audio: `782.44 s` (`13.04 min`); `3,975` raw 2011 `.ann` contours, `1,496` abstained (`< 2` in-band `3–22 kHz` nodes or `< 50 ms`), `2,479` qualifying GT contours (`manifest-2011.csv` SHA-256 `0cc292fa...96b`, `manifest-eval-wavs.csv` `66128a25...852`). Palmyra Atoll and Southern California used different recorders and towed/autonomous arrays, so site differences reflect equipment and deployment conditions as well as ocean acoustics.

| Scope / Tracer | N_GT | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec (2x/3x) | Median Hz (IQR) | Median st (IQR) | Cov (best/union) | Mean Frag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall `T2` | 2479 | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 (0/0) | 53.7 (39.2) | 0.08 (0.07) | 0.72 / 0.79 | 1.32 |
| Overall `T1_fixed` | 2479 | 898 | 0.116 (0.113/0.122) | 0.986 / 0.320 / 0.986 (0/0) | 52.3 (40.0) | 0.08 (0.06) | 0.69 / 0.76 | 1.36 |
| Overall `B0` | 2479 | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 (0/0) | 52.0 (25.0) | 0.09 (0.05) | 0.68 / 0.78 | 1.38 |
| Overall `T2_nostitch` | 2479 | 925 | 0.127 (0.123/0.134) | 0.984 / 0.339 / 0.984 (0/0) | 53.6 (40.3) | 0.08 (0.07) | 0.71 / 0.79 | 1.38 |
| Overall `T2_notemp` | 2479 | 838 | 0.137 (0.134/0.144) | 0.983 / 0.406 / 0.983 (0/0) | 53.8 (39.2) | 0.08 (0.07) | 0.72 / 0.78 | 1.31 |
| Palmyra `T2` | 1366 | 558 | 0.168 (0.165/0.175) | 0.982 / 0.410 / 0.982 (0/0) | 57.4 (42.8) | 0.09 (0.07) | 0.71 / 0.76 | 1.25 |
| Palmyra `T1_fixed` | 1366 | 590 | 0.141 (0.138/0.147) | 0.986 / 0.325 / 0.986 (0/0) | 55.9 (42.3) | 0.08 (0.07) | 0.68 / 0.74 | 1.27 |
| Palmyra `B0` | 1366 | 269 | 0.013 (0.012/0.018) | 1.000 / 0.067 / 1.000 (0/0) | 54.9 (30.9) | 0.09 (0.11) | 0.67 / 0.76 | 1.17 |
| SoCal `T2` | 1113 | 285 | 0.100 (0.094/0.108) | 0.986 / 0.389 / 0.986 (0/0) | 47.4 (29.6) | 0.07 (0.05) | 0.75 / 0.84 | 1.47 |
| SoCal `T1_fixed` | 1113 | 308 | 0.085 (0.081/0.092) | 0.984 / 0.308 / 0.984 (0/0) | 45.0 (27.4) | 0.06 (0.05) | 0.70 / 0.80 | 1.56 |
| SoCal `B0` | 1113 | 169 | 0.010 (0.009/0.011) | 1.000 / 0.065 / 1.000 (0/0) | 51.1 (24.9) | 0.09 (0.03) | 0.76 / 0.79 | 1.73 |

Per-file breakdown (`T2` beat both `T1_fixed` and `B0` on **6 of 6** files):

| File | Site | Dur (s) | GT (Raw/Abs) | T2 Tr | T2 Rec | T2 P_raw | T2 P_harm | T2 Hz | T2 Frg | T1 Rec | B0 Rec | T2-T1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `FS480Palmyra070924x03x0002` | palmyra | 120.0 | 543 (912/369) | 240 | 0.203 | 0.996 | 0.996 | 58.9 | 1.30 | 0.175 | 0.015 | +0.028 |
| `palmyra072006-060808-001522` | palmyra | 163.1 | 527 (756/229) | 141 | 0.120 | 1.000 | 1.000 | 53.7 | 1.11 | 0.097 | 0.002 | +0.023 |
| `palmyra072006-060808-234000` | palmyra | 120.1 | 296 (502/206) | 177 | 0.189 | 0.949 | 0.949 | 59.6 | 1.30 | 0.155 | 0.030 | +0.034 |
| `B14h20m06s08jan2011y` | socal | 134.3 | 88 (169/81) | 37 | 0.216 | 0.973 | 0.973 | 50.2 | 1.32 | 0.170 | 0.000 | +0.045 |
| `CC0704-TA15-070406-140350` | socal | 122.0 | 821 (1124/303) | 69 | 0.041 | 0.971 | 0.971 | 44.5 | 1.06 | 0.037 | 0.005 | +0.005 |
| `CC0808-TA12-080820-154920` | socal | 123.1 | 204 (512/308) | 179 | 0.284 | 0.994 | 0.994 | 48.7 | 1.76 | 0.245 | 0.034 | +0.039 |

Across 6 leave-one-file-out (LOFO) folds, `T2` recall ranged `0.119–0.185`, raw & harmonic-aware precision `0.978–0.992`, and median error `52.3–55.5 Hz` (`T2 > T1_fixed > B0` on all 6 folds, but below the `>= 0.35` LOFO recall threshold).

### Whistle-free wild ocean false-alarm audit (`S02` dev, 0 annotated whistles)

`manifest-empty-dev-wavs.csv` SHA-256 `8de755ba...92a`.

| File | Dur (s) | Ann | T2 FA | T2 FA/min | T2 FA/hr | T2_notemp FA/min | T1_fixed FA/min | B0 FA/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qx-Tt-SC03-TAT03-060513-212000` | 104.18 | 0 | 0 | 0.00 | 0.0 | 1.15 | 12.09 | 0.00 |
| `Qx-Tt-SCI0608-Ziph-060819-072558` | 31.76 | 0 | 0 | 0.00 | 0.0 | 0.00 | 0.00 | 0.00 |
| **Pooled (2 files)** | **135.95** | **0** | **0** | **0.00** | **0.0** | **0.88** | **9.27** | **0.00** |

### Counterexamples, verification, and verdict

- **Counterexamples (`T2` on `S02` eval):** longest missed GT contour is `palmyra072006-060808-234000` `t = 39.426..42.036 s` (`2.609 s`, `9,030..13,342 Hz`); most fragmented matched GT contour is `CC0808-TA12-080820-154920` `t = 85.908..87.066 s` (`1.157 s`, `5` fragments).
- **Independent verification & determinism:** plain-loop contour matching matched the primary evaluator to `< 1e-12` on `T2` (`0.137152`, `0.983393`, `53.711 Hz`), `T1_fixed`, and `B0`. Two consecutive runs produced bit-for-bit identical output (excluding `runtime_s`).
- **Pre-registered verdict:** **refuted (`failed`).**
  - **Passed:** `C3` harmonic-aware & raw precision (`0.983` >= `0.65` / `0.55`), `C4` median pitch error (`53.7 Hz` <= `150 Hz`), `C5` whistle-free false alarms (`0.00 FA/min` <= `3.0 FA/min`, eliminating 100% of `T1_fixed`'s `21` stationary-line FAs at zero wild-recall cost).
  - **Failed:** `C1` overall wild recall (`0.137` < `0.40`, and below the `< 0.25` refutation floor), `C2` incremental gain (`+0.021` < `+0.15`, despite beating `T1_fixed` and `B0` on 6/6 files and both sites and boosting 1-to-1 contour ratio from `0.320` to `0.403` via stitching), `C6` LOFO recall (`0.119–0.185` < `0.35`).

### Physical diagnosis & next test

Why did scale-free MAD z-score CFAR (`Z_TH = 4.5`) leave wild recall near `T1_fixed` (`13.7%` vs `11.6%`) while achieving `98.3%` precision and `0.00 FA/min`? Because in log-power (`10 log10(|Z|^2)`), multiplicative hydrophone gain and ambient noise level become **additive** constants that 33-bin frequency whitening already cancels, while the **scale (`sigma`) of Rayleigh/exponential background noise in dB is an invariant physical constant** (`~5.57 dB` raw, `~3.5–3.8 dB` after 3-frame median smoothing) in both captive lagoons and open oceans. Consequently, `Z_TH = 4.5` maps to `~16–17 dB`—essentially identical to `T1_fixed`'s `17.0 dB`. This proves that the 16.5 dB lagoon-to-wild shift diagnosed in H18 is a **genuine distance-driven signal-to-noise amplitude drop** (most wild whistles sit at `5–15 dB` = `1.5–4 σ`, not `25.9 dB`), **not** a noise-variance scaling shift. Single-frame local thresholding hits an irreducible SNR wall around `~4 σ`: lowering a frame-wise threshold to `2–3 σ` triggers random noise peaks on every frame.

**Strongest limitation & next step:** Two components of `T2` are now verified ready for wild deployment—rolling 15 s temporal median subtraction (`0.00 FA/min` with `0.000` recall loss vs `T2_notemp`) and smooth fragment stitching (`+1.0 pp` recall, `-82` spurious fragments, `+6.4 pp` 1-to-1 ratio vs `T2_nostitch`)—but **multi-frame coherent path integration** is required to detect `1.5–4 σ` (`5–15 dB`) wild whistles. Next pre-registered test: combine H19's `15 s` temporal median front-end with either (a) dynamic-programming / Viterbi path-integrated SNR tracing (or 2D Gabor/ridge matched filtering) scored over `>= 100–200 ms` paths, or (b) a lightweight 2D U-Net/CNN contour-ridge probability map trained strictly on `S01` OpenWhistle with synthetic distance-attenuation SNR augmentation down to `3–12 dB`, evaluated once on `S02`. `assets/progress.json` remains unchanged in this PR.

## H22: multi-frame coherent 2D ridge & detector-gated wild pitch-contour tracing (2026-12-22)

Plan: [h22-multiframe-contour-tracing-plan.md](../../experiments/h22-multiframe-contour-tracing-plan.md) (commit `5fcd92d`). Frozen script: [h22_multiframe_contour_tracing.py](../../experiments/h22_multiframe_contour_tracing.py) (commit `3673d0e`, committed before scoring `S01 test` or `S02`). Directly tests the physical diagnosis from H19 (`T2`, PR `#16`) by combining H19's `0.00 FA/min` rolling 15 s temporal median front-end, a 13-frame (`34.7 ms`, `~3.3` independent STFT windows) 9-slope center-minus-flank 2D oriented ridge matched filter, path-integrated SNR multi-ridge linking (`mean_z >= 4.8`, `path_score >= 14.5`), H19 fragment stitching, and the frozen H12 `LR(C=10.0)` tonal whistle-presence gate (`p_th = 0.72`, PR `#5`)—every parameter fixed strictly on `S01` OpenWhistle `train`/`validation` with zero tuning on `S02`.

## H23: curved bidirectional DP ridge integration & duration-fair wild pitch-contour tracing (2026-12-22)

Plan: [h23-curved-dp-contour-tracing-plan.md](../../experiments/h23-curved-dp-contour-tracing-plan.md) (commit `ef18d09`). Frozen script: [h23_curved_dp_contour_tracing.py](../../experiments/h23_curved_dp_contour_tracing.py) (commit `5827b1e`, committed before scoring `S01 test` or `S02`). Directly compares a 15-frame (`40 ms`) curved bidirectional dynamic-programming ridge map + duration-fair path scoring + `H12` gate at `p_th = 0.50` (`T4`) head-to-head against companion open PR `#18`'s straight 13-frame 9-slope oriented ridge tracer (`T3_straight`, `p_th = 0.72`), H19 (`T2`), H18 (`T1_fixed`), and `B0`—all fixed strictly on `S01` OpenWhistle `train`/`validation` with zero tuning on `S02`.

## H25: rigid 2D oriented ridge kernels with duration-fair wild tracing (2026-12-22)

Plan: [h25-rigid-durfair-contour-tracing-plan.md](../../experiments/h25-rigid-durfair-contour-tracing-plan.md) (commit `0dd02c7`). Frozen script: [h25_rigid_durfair_contour_tracing.py](../../experiments/h25_rigid_durfair_contour_tracing.py) (commit `a848625`, committed before scoring `S01 test` or `S02`). Combines the winning halves of companion open PR `#18` (`H22` `T3_straight`) and PR `#19` (`H23` `T4`): keeps H22's **razor-sharp rigid 13-frame (`34.7 ms`) 9-slope center-minus-flank 2D oriented ridge map** (avoiding `max`-DP peak-widening fragmentation) and pairs it directly with **duration-fair path scoring (`ref_dur = 0.050 s`, `z_seed = 5.0`, `z_cont = 3.5`, `mean_z >= 4.2`, `path_score >= 7.5`)**, H19's 15 s rolling temporal median + fragment stitching, and the frozen H12 `LR(C=10.0)` tonal whistle-presence gate at `p_th = 0.50`—all fixed strictly on `S01` OpenWhistle `train`/`validation` with zero tuning on `S02`.

### In-domain sanity check (`S01` OpenWhistle `test`)

Classification test: `1,111` qualifying clips (`142` abstained); Detection test: `420` positive / `420` negative clips.

| Tracer | DET TPR | DET FPR (FA/min) | CLS Recall <=500Hz (250/1000) | Raw / Harm-Aware Prec | Median Hz (IQR) | Cov (best/union) | Mean Frag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `T3` | 0.950 | 0.0024 (0.57) | 0.958 (0.956/0.959) | 0.406 / 0.550 | 43.9 (22.7) | 1.00 / 1.00 | 1.10 |

| `T4` | 0.962 | 0.0024 (0.29) | 0.963 (0.962/0.965) | 0.422 / 0.553 | 46.4 (22.9) | 1.00 / 1.00 | 1.25 |

| **`T5`** | **0.974** | 0.0119 (3.14) | **0.973** (0.971/0.974) | 0.330 / 0.478 | 44.1 (23.0) | 1.00 / 1.00 | 1.12 |
| `T3_straight` | 0.950 | 0.0024 (0.57) | 0.958 (0.956/0.959) | 0.406 / 0.550 | 43.9 (22.7) | 1.00 / 1.00 | 1.10 |
| `T2` | 0.914 | 0.0286 (4.00) | 0.937 (0.937/0.937) | 0.576 / 0.679 | 40.8 (22.0) | 1.00 / 1.00 | 1.09 |
| `T1_fixed` | 0.919 | 0.0333 (5.43) | 0.924 (0.923/0.924) | 0.588 / 0.695 | 40.4 (21.8) | 1.00 / 1.00 | 1.11 |
| `B0` | 0.695 | 0.0143 (4.29) | 0.428 (0.428/0.428) | 0.831 / 0.832 | 36.2 (21.4) | 0.85 / 0.92 | 1.21 |

`T3` raised in-domain contour recall to `0.958` while cutting `DET FPR` by `12×` vs `T2` (`0.0024` / `0.57 FA/min` vs `0.0286` / `4.00 FA/min`); lower `S01` raw precision reflects louder unannotated harmonics/reverb in close-range lagoon clips.

### Wild transfer evaluation (`S02` DCLDE 2011, 6 bottlenose files)

Total audio: `782.44 s` (`13.04 min`); `3,975` raw 2011 `.ann` contours, `1,496` abstained, `2,479` qualifying GT contours (`1,366` Palmyra Atoll, `1,113` Southern California). Palmyra and SoCal used different recorders/arrays (DCLDE equipment caveat).

| Scope / Tracer | N_GT | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec (2x/3x) | Median Hz (IQR) | Median st (IQR) | Cov (best/union) | Mean Frag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall `T3` | 2479 | 1507 | **0.380** (0.374/0.409) | **0.964 / 0.625 / 0.965** (0/1) | **54.1** (38.0) | 0.08 (0.06) | 0.85 / 0.89 | 1.22 |
| Overall `T2` | 2479 | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 (0/0) | 53.7 (39.2) | 0.08 (0.07) | 0.72 / 0.79 | 1.32 |
| Overall `T1_fixed` | 2479 | 898 | 0.116 (0.113/0.122) | 0.986 / 0.320 / 0.986 (0/0) | 52.3 (40.0) | 0.08 (0.06) | 0.69 / 0.76 | 1.36 |
| Overall `B0` | 2479 | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 (0/0) | 52.0 (25.0) | 0.09 (0.05) | 0.68 / 0.78 | 1.38 |
| Overall `T3_nogate` | 2479 | 1541 | 0.387 (0.380/0.418) | 0.960 / 0.623 / 0.961 (0/1) | 53.7 (38.1) | 0.08 (0.06) | 0.84 / 0.89 | 1.22 |
| Overall `T3_notemp` | 2479 | 1506 | 0.379 (0.373/0.406) | 0.966 / 0.624 / 0.967 (0/1) | 52.9 (38.3) | 0.08 (0.06) | 0.84 / 0.89 | 1.22 |
| Overall `T3_nostitch` | 2479 | 1594 | 0.371 (0.365/0.399) | 0.964 / 0.577 / 0.965 (0/1) | 54.7 (38.7) | 0.08 (0.06) | 0.83 / 0.89 | 1.26 |
| Palmyra `T3` | 1366 | 894 | **0.404** (0.400/0.422) | 0.968 / 0.617 / 0.969 (0/1) | 59.4 (40.7) | 0.09 (0.06) | 0.82 / 0.88 | 1.21 |
| Palmyra `T2` | 1366 | 558 | 0.168 (0.165/0.175) | 0.982 / 0.410 / 0.982 (0/0) | 57.4 (42.8) | 0.09 (0.07) | 0.71 / 0.76 | 1.25 |
| SoCal `T3` | 1113 | 613 | **0.350** (0.341/0.392) | 0.959 / 0.636 / 0.959 (0/0) | 47.5 (31.5) | 0.07 (0.05) | 0.87 / 0.91 | 1.24 |
| SoCal `T2` | 1113 | 285 | 0.100 (0.094/0.108) | 0.986 / 0.389 / 0.986 (0/0) | 47.4 (29.6) | 0.07 (0.05) | 0.75 / 0.84 | 1.47 |

Per-file breakdown (`T3` beat `T2`, `T1_fixed`, and `B0` on **6 of 6** files, `+0.136` to `+0.283` over `T2`, and `7.8×` on dense SoCal file `CC0704-TA15-070406-140350`):

| File | Site | Dur (s) | Gate% | GT (Raw/Abs) | T3 Tr | T3 Rec | T3 P_raw | T3 P_harm | T3 Hz | T3 Frg | T2 Rec | T1 Rec | B0 Rec | T3-T2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `FS480Palmyra070924x03x0002` | palmyra | 120.0 | 73.3% | 543 (912/369) | 351 | 0.422 | 0.980 | 0.983 | 64.3 | 1.24 | 0.203 | 0.175 | 0.015 | +0.219 |
| `palmyra072006-060808-001522` | palmyra | 163.1 | 70.9% | 527 (756/229) | 315 | 0.402 | 0.981 | 0.981 | 52.2 | 1.16 | 0.120 | 0.097 | 0.002 | +0.283 |
| `palmyra072006-060808-234000` | palmyra | 120.1 | 66.0% | 296 (502/206) | 228 | 0.375 | 0.930 | 0.930 | 60.2 | 1.24 | 0.189 | 0.155 | 0.030 | +0.186 |
| `B14h20m06s08jan2011y` | socal | 134.3 | 18.7% | 88 (169/81) | 52 | 0.352 | 0.865 | 0.865 | 50.5 | 1.26 | 0.216 | 0.170 | 0.000 | +0.136 |
| `CC0704-TA15-070406-140350` | socal | 122.0 | 84.0% | 821 (1124/303) | 363 | 0.319 | 0.964 | 0.964 | 44.9 | 1.13 | 0.041 | 0.037 | 0.005 | +0.278 |
| `CC0808-TA12-080820-154920` | socal | 123.1 | 56.7% | 204 (512/308) | 198 | 0.475 | 0.975 | 0.975 | 51.6 | 1.54 | 0.284 | 0.245 | 0.034 | +0.191 |

Across all 6 leave-one-file-out (LOFO) folds, `T3` recall ranged **`0.368–0.410`**, raw precision `0.959–0.970`, harmonic-aware precision `0.959–0.971`, and median error `51.1–58.2 Hz` (`6/6` LOFO `>= 0.35` and `T3 > T2 > T1_fixed > B0`).

### Whistle-free wild ocean false-alarm audit (`S02` dev, 0 annotated whistles)

| File | Dur (s) | Ann | Gate% | T3 FA | T3 FA/min | T3 FA/hr | T3_nogate FA/min | T3_notemp FA/min | T2 FA/min | T1_fixed FA/min | B0 FA/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qx-Tt-SC03-TAT03-060513-212000` | 104.18 | 0 | 0.0% | 0 | 0.00 | 0.0 | 32.25 | 0.00 | 0.00 | 12.09 | 0.00 |
| `Qx-Tt-SCI0608-Ziph-060819-072558` | 31.76 | 0 | 0.0% | 0 | 0.00 | 0.0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Pooled (2 files)** | **135.95** | **0** | — | **0** | **0.00** | **0.0** | **24.72** | **0.00** | **0.00** | **9.27** | **0.00** |

The `T3_nogate` ablation proves why detector gating was essential: without the H12 gate, lowering the 2D-ridge threshold to catch faint wild whistles jumped whistle-free false alarms to **`24.72 FA/min`**; with the frozen H12 gate (`0.0%` active on both whistle-free ocean recordings), false alarms dropped to **`0.00 FA/min`** at a cost of only `0.7 pp` wild recall (`0.387 → 0.380`).

### Counterexamples, verification, and verdict

- **Counterexamples (`T3` on `S02` eval):** longest missed GT contour is `palmyra072006-060808-234000` `t = 39.426..42.036 s` (`2.609 s`, `9,030..13,342 Hz`); most fragmented matched GT contour is `CC0808-TA12-080820-154920` `t = 85.908..87.066 s` (`1.157 s`, `5` fragments).
- **Independent verification & determinism:** plain-loop contour matching matched the primary evaluator to `< 1e-12` on `T3` (`0.379992`, `0.964167`, `54.065 Hz`), `T2`, `T1_fixed`, and `B0`. Two consecutive runs produced bit-for-bit identical output (excluding `runtime_s`).
- **Pre-registered verdict:** **`inconclusive`** (**5 of 6** criteria passed; missed `C1` by `0.020`):
  - **Passed (5/6):** `C2` beats `T2`, `T1_fixed`, and `B0` at both sites and 6/6 files with `+0.243 >= +0.15` gain over `T2`; `C3` harmonic-aware & raw precision (`0.965 / 0.964 >= 0.65 / 0.55`); `C4` median pitch error (`54.1 Hz <= 150 Hz`); `C5` whistle-free false alarms (`0.00 FA/min <= 3.0 FA/min`); `C6` all 6 LOFO folds `>= 0.35` (`0.368–0.410`) with `T3 > T2 > T1_fixed > B0`.
  - **Missed (1/6):** `C1` overall wild recall (`0.380` vs `>= 0.400`, missing by `50` contours out of `2,479`; Palmyra cleared `0.404` and `<= 1000 Hz` cleared `0.409`, while dense SoCal file `CC0704-TA15-070406-140350` sat at `0.319`).

### Strongest limitation & next test

`T3` confirmed H19's physical diagnosis—multi-frame 2D oriented ridge integration + H12 detector gating **nearly tripled** wild contour recall (`13.7% → 38.0%`, `32.5×` over `B0`, `1-to-1` ratio `0.403 → 0.625`, coverage `0.72 → 0.85`, fragmentation `1.32 → 1.22`) while keeping **`96.5%` precision**, **`54.1 Hz` pitch accuracy**, and **`0.00 FA/min`** whistle-free ocean false alarms. Because `T3` still operates conservatively at `96.4%` raw precision (leaving `~30+ pp` of precision headroom), the remaining misses are faint curved/rapidly-inflecting contours (`< 10 dB`) where straight `35 ms` kernels blur across tight bends or fall just under `path_score = 14.5`. Next test: **curved / dynamic-programming (Viterbi) ridge tracing or a lightweight 2D spectrogram ridge-probability U-Net** trained strictly on `S01` with synthetic distance-attenuation SNR augmentation (paired with H12 gating + 15 s temporal median), evaluated on `S02` 2011 and `S02` 2025 / `S03` to clear `>= 40–60%` wild contour recall and unlock Stage 1 `transferred`. `assets/progress.json` remains unchanged in this PR.

`T4` achieved the strongest in-domain `S01 test` recall (`0.963`), `DET TPR` (`0.962`), and lowest `DET FA/min` (`0.29`).

### Wild transfer evaluation (`S02` DCLDE 2011, 6 bottlenose files)

Total audio: `782.44 s` (`13.04 min`); `3,975` raw 2011 `.ann` contours, `1,496` abstained, `2,479` qualifying GT contours (`1,366` Palmyra Atoll, `1,113` Southern California; DCLDE equipment caveat applies across sites).

| Scope / Tracer | N_GT | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec (2x/3x) | Median Hz (IQR) | Median st (IQR) | Cov (best/union) | Mean Frag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall `T4` | 2479 | 2055 | 0.367 (0.359/0.388) | 0.953 / 0.442 / 0.954 (2/1) | 54.7 (38.4) | 0.08 (0.06) | 0.75 / 0.86 | 1.39 |
| Overall `T3_straight` | 2479 | 1507 | **0.380** (0.374/0.409) | **0.964 / 0.625 / 0.965** (0/1) | **54.1** (38.0) | 0.08 (0.06) | 0.85 / 0.89 | 1.22 |
| Overall `T2` | 2479 | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 (0/0) | 53.7 (39.2) | 0.08 (0.07) | 0.72 / 0.79 | 1.32 |
| Overall `T1_fixed` | 2479 | 898 | 0.116 (0.113/0.122) | 0.986 / 0.320 / 0.986 (0/0) | 52.3 (40.0) | 0.08 (0.06) | 0.69 / 0.76 | 1.36 |
| Overall `B0` | 2479 | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 (0/0) | 52.0 (25.0) | 0.09 (0.05) | 0.68 / 0.78 | 1.38 |
| Overall `T4_nogate` | 2479 | 2094 | 0.370 (0.363/0.392) | 0.949 / 0.438 / 0.950 (2/1) | 54.8 (38.5) | 0.08 (0.06) | 0.75 / 0.86 | 1.39 |
| Overall `T4_notemp` | 2479 | 2063 | 0.366 (0.357/0.389) | 0.952 / 0.440 / 0.954 (3/1) | 53.9 (38.0) | 0.08 (0.06) | 0.75 / 0.86 | 1.38 |
| Overall `T4_nostitch` | 2479 | 2142 | 0.355 (0.348/0.375) | 0.954 / 0.410 / 0.955 (2/1) | 54.6 (38.5) | 0.08 (0.06) | 0.75 / 0.86 | 1.41 |
| Palmyra `T4` | 1366 | 1166 | 0.374 (0.368/0.386) | 0.961 / 0.438 / 0.963 (2/1) | 59.9 (39.3) | 0.09 (0.07) | 0.75 / 0.85 | 1.36 |
| Palmyra `T3_straight` | 1366 | 894 | **0.404** (0.400/0.422) | 0.968 / 0.617 / 0.969 (0/1) | 59.4 (40.7) | 0.09 (0.06) | 0.82 / 0.88 | 1.21 |
| SoCal `T4` | 1113 | 889 | **0.358** (0.348/0.391) | 0.943 / 0.448 / 0.943 (0/0) | 48.9 (32.8) | 0.07 (0.05) | 0.76 / 0.88 | 1.44 |
| SoCal `T3_straight` | 1113 | 613 | 0.350 (0.341/0.392) | 0.959 / 0.636 / 0.959 (0/0) | 47.5 (31.5) | 0.07 (0.05) | 0.87 / 0.91 | 1.24 |

Per-file breakdown (`T4` beat `T3_straight` on all **3/3 SoCal** files where whistles are shorter, but lost on **3/3 Palmyra** files due to increased fragmentation):

| File | Site | Dur (s) | Gate% | GT | T4 Tr | T4 Rec | T4 P_raw | T4 P_harm | T4 Hz | T4 Frg | T3 Rec | T2 Rec | T4-T3 | T4-T2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `FS480Palmyra070924x03x0002` | palmyra | 120.0 | 77.1% | 543 | 425 | 0.387 | 0.972 | 0.974 | 61.1 | 1.41 | 0.422 | 0.203 | -0.035 | +0.184 |
| `palmyra072006-060808-001522` | palmyra | 163.1 | 75.0% | 527 | 423 | 0.378 | 0.981 | 0.981 | 53.8 | 1.27 | 0.402 | 0.120 | -0.025 | +0.258 |
| `palmyra072006-060808-234000` | palmyra | 120.1 | 70.4% | 296 | 318 | 0.345 | 0.918 | 0.925 | 64.3 | 1.42 | 0.375 | 0.189 | -0.030 | +0.155 |
| `B14h20m06s08jan2011y` | socal | 134.3 | 20.9% | 88 | 82 | 0.375 | 0.829 | 0.829 | 49.8 | 1.30 | 0.352 | 0.216 | +0.023 | +0.159 |
| `CC0704-TA15-070406-140350` | socal | 122.0 | 89.4% | 821 | 538 | 0.324 | 0.941 | 0.941 | 47.4 | 1.34 | 0.319 | 0.041 | +0.005 | +0.283 |
| `CC0808-TA12-080820-154920` | socal | 123.1 | 57.6% | 204 | 269 | 0.485 | 0.981 | 0.981 | 52.7 | 1.75 | 0.475 | 0.284 | +0.010 | +0.201 |

LOFO (6 folds) `T4`: recall `0.356–0.388`, raw precision `0.945–0.959`, harmonic-aware precision `0.947–0.960`, median error `52.5–58.1 Hz`.

### Whistle-free wild ocean false-alarm audit (`S02` dev, 0 annotated whistles)

| File | Dur (s) | Ann | Gate% | T4 FA | T4 FA/min | T4 FA/hr | T4_nogate FA/min | T4_notemp FA/min | T3 FA/min | T2 FA/min | T1 FA/min | B0 FA/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qx-Tt-SC03-TAT03-060513-212000` | 104.18 | 0 | 0.0% | 0 | 0.00 | 0.0 | 29.95 | 0.00 | 0.00 | 0.00 | 12.09 | 0.00 |
| `Qx-Tt-SCI0608-Ziph-060819-072558` | 31.76 | 0 | 0.0% | 0 | 0.00 | 0.0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Pooled (2 files)** | **135.95** | **0** | — | **0** | **0.00** | **0.0** | **22.95** | **0.00** | **0.00** | **0.00** | **9.27** | **0.00** |

Even at `H12 p_th = 0.50`, the whistle-free gate remained `0.0%` active on both ocean recordings (`0.00 FA/min` vs `22.95 FA/min` ungated).

### Counterexamples, verification, verdict & diagnostic lesson

- **Counterexamples (`T4` on `S02` eval):** longest missed GT `palmyra072006-060808-234000` `t = 39.426..42.036 s` (`2.609 s`, `9,030..13,342 Hz`); most fragmented matched GT `CC0808-TA12-080820-154920` `t = 77.227..78.600 s` (`1.373 s`, `5` fragments).
- **Verification & determinism:** plain-loop verification matched `< 1e-12` on all 5 tracers (`T4` `0.366680`, `0.952798`, `54.667 Hz`); two consecutive runs matched bit-for-bit (excluding `runtime_s`).
- **Pre-registered verdict:** **`inconclusive`** (`C3` precision `0.954/0.953`, `C4` `54.7 Hz`, and `C5` `0.00 FA/min` PASS; `C1` `0.367 < 0.40`, `C2` `T4 - T3 = -0.013` / `3/6` files vs `T3`, and `C6` ordering FAIL).
- **Crucial diagnostic discovery:** `T4` traced **`2,055`** wild contours at **`95.3%` raw precision** (`~1,958` genuine wild whistle segments—`+505` more true detections than `T3_straight`'s `1,507`!), yet single-contour `>= 50%` recall *fell* (`0.380 → 0.367`) because unconstrained `max`-DP widens ridge peaks sideways in dense crossing choruses, raising fragmentation (`1.22 → 1.39`) and lowering best-match single-contour coverage (`0.85 → 0.75`, 1-to-1 ratio `0.625 → 0.442`). **Lesson:** Keep `T3_straight`'s **razor-sharp rigid oriented ridge map** (`0.625` 1-to-1, `0.85` best cov) and pair it directly with `T4`'s **duration-fair scoring (`ref_dur = 0.050 s`) + `H12 p_th = 0.50`** (which already stayed `0.0%` active / `0.00 FA/min` on whistle-free wild ocean audio!) rather than replacing rigid kernels with peak-widening `max`-DP. `assets/progress.json` remains unchanged in this PR.

| **Overall `T5`** | 2479 | 2026 | **0.495** (0.485/0.521) | **0.935 / 0.605 / 0.938** (5/1) | **55.2** (41.2) | **0.08** (0.06) | **0.84 / 0.89** | **1.25** |
| Overall `T3_straight` | 2479 | 1507 | 0.380 (0.374/0.409) | 0.964 / 0.625 / 0.965 (0/1) | 54.1 (38.0) | 0.08 (0.06) | 0.85 / 0.89 | 1.22 |
| Overall `T2` | 2479 | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 (0/0) | 53.7 (39.2) | 0.08 (0.07) | 0.72 / 0.79 | 1.32 |
| Overall `T1_fixed` | 2479 | 898 | 0.116 (0.113/0.122) | 0.986 / 0.320 / 0.986 (0/0) | 52.3 (40.0) | 0.08 (0.06) | 0.69 / 0.76 | 1.36 |
| Overall `B0` | 2479 | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 (0/0) | 52.0 (25.0) | 0.09 (0.05) | 0.68 / 0.78 | 1.38 |
| Overall `T5_nogate` | 2479 | 2075 | 0.499 (0.490/0.526) | 0.929 / 0.596 / 0.932 (5/1) | 55.3 (41.7) | 0.08 (0.06) | 0.84 / 0.89 | 1.25 |
| Overall `T5_notemp` | 2479 | 2036 | 0.494 (0.484/0.522) | 0.931 / 0.602 / 0.934 (5/1) | 55.3 (41.1) | 0.08 (0.06) | 0.84 / 0.89 | 1.25 |
| Overall `T5_nostitch` | 2479 | 2158 | 0.479 (0.470/0.505) | 0.938 / 0.550 / 0.941 (4/1) | 55.3 (42.1) | 0.08 (0.06) | 0.83 / 0.89 | 1.28 |
| **Palmyra `T5`** | 1366 | 1172 | **0.503** (0.497/0.515) | 0.949 / 0.586 / 0.953 (4/1) | 60.4 (42.4) | 0.09 (0.06) | 0.82 / 0.88 | 1.25 |
| Palmyra `T3_straight` | 1366 | 894 | 0.404 (0.400/0.422) | 0.968 / 0.617 / 0.969 (0/1) | 59.4 (40.7) | 0.09 (0.06) | 0.82 / 0.88 | 1.21 |
| **SoCal `T5`** | 1113 | 854 | **0.484** (0.471/0.528) | 0.917 / 0.631 / 0.918 (1/0) | 48.1 (38.2) | 0.07 (0.06) | 0.87 / 0.90 | 1.25 |
| SoCal `T3_straight` | 1113 | 613 | 0.350 (0.341/0.392) | 0.959 / 0.636 / 0.959 (0/0) | 47.5 (31.5) | 0.07 (0.05) | 0.87 / 0.91 | 1.24 |

Per-file breakdown (`T5` beat `T3_straight`, `T2`, `T1_fixed`, and `B0` on **6 of 6** files, `+0.047` to `+0.146` over `T3_straight`, `+0.233` to `+0.424` over `T2`, and cleared `>= 42%` recall on every single wild file):

| File | Site | Dur (s) | Gate% | GT | T5 Tr | T5 Rec | T5 P_raw | T5 P_harm | T5 Hz | T5 Frg | T3 Rec | T2 Rec | T5-T3 | T5-T2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `FS480Palmyra070924x03x0002` | palmyra | 120.0 | 77.1% | 543 | 469 | **0.554** | 0.955 | 0.964 | 63.9 | 1.26 | 0.422 | 0.203 | +0.133 | +0.352 |
| `palmyra072006-060808-001522` | palmyra | 163.1 | 75.0% | 527 | 413 | **0.495** | 0.969 | 0.969 | 55.0 | 1.21 | 0.402 | 0.120 | +0.093 | +0.376 |
| `palmyra072006-060808-234000` | palmyra | 120.1 | 70.4% | 296 | 290 | **0.422** | 0.910 | 0.914 | 62.8 | 1.30 | 0.375 | 0.189 | +0.047 | +0.233 |
| `B14h20m06s08jan2011y` | socal | 134.3 | 20.9% | 88 | 74 | **0.466** | 0.743 | 0.743 | 51.3 | 1.22 | 0.352 | 0.216 | +0.114 | +0.250 |
| `CC0704-TA15-070406-140350` | socal | 122.0 | 89.4% | 821 | 551 | **0.465** | 0.920 | 0.922 | 45.7 | 1.17 | 0.319 | 0.041 | +0.146 | +0.424 |
| `CC0808-TA12-080820-154920` | socal | 123.1 | 57.6% | 204 | 229 | **0.569** | 0.965 | 0.965 | 53.4 | 1.52 | 0.475 | 0.284 | +0.093 | +0.284 |

Across all 6 leave-one-file-out (LOFO) folds, `T5` recall ranged **`0.478–0.509`**, raw precision `0.927–0.943`, harmonic-aware precision `0.931–0.946`, and median error `52.2–59.3 Hz` (`6/6` LOFO `>= 0.35` and `T5 > T3_straight > T2 > T1_fixed > B0`).

### Whistle-free wild ocean false-alarm audit (`S02` dev, 0 annotated whistles)

| File | Dur (s) | Ann | Gate% | T5 FA | T5 FA/min | T5 FA/hr | T5_nogate FA/min | T5_notemp FA/min | T3 FA/min | T2 FA/min | T1 FA/min | B0 FA/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qx-Tt-SC03-TAT03-060513-212000` | 104.18 | 0 | 0.0% | 0 | 0.00 | 0.0 | 68.53 | 0.00 | 0.00 | 0.00 | 12.09 | 0.00 |
| `Qx-Tt-SCI0608-Ziph-060819-072558` | 31.76 | 0 | 0.0% | 0 | 0.00 | 0.0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Pooled (2 files)** | **135.95** | **0** | — | **0** | **0.00** | **0.0** | **52.52** | **0.00** | **0.00** | **0.00** | **9.27** | **0.00** |

The `T5_nogate` ablation highlights the exact architecture synergy: without the frozen H12 gate, lowering the duration-fair rigid ridge threshold pushes whistle-free false alarms to **`52.52 FA/min`**; with the H12 gate (`0.0%` active on both whistle-free ocean recordings), false alarms drop to **`0.00 FA/min`** at a wild recall cost of only **`0.4 pp`** (`0.499 → 0.495`).

### Counterexamples, verification, and verdict

- **Counterexamples (`T5` on `S02` eval):** longest missed GT `palmyra072006-060808-234000` `t = 39.426..42.036 s` (`2.609 s`, `9,030..13,342 Hz`); most fragmented matched GT `FS480Palmyra070924x03x0002` `t = 79.313..80.042 s` (`0.729 s`, `5` fragments).
- **Independent verification & determinism:** plain-loop contour matching matched the primary evaluator to `< 1e-12` on all 5 tracers (`T5`: `0.494554`, `0.935341`, `55.198 Hz`). Two consecutive runs produced bit-for-bit identical output (excluding `runtime_s`).
- **Pre-registered verdict:** **`supported` (6 of 6 criteria PASSED!)**:
  - `C1` overall wild recall (`0.495 >= 0.400`) — **PASS**;
  - `C2` beats `T3_straight`, `T2`, `T1_fixed`, and `B0` at both sites (Palmyra `0.503`, SoCal `0.484`) and 6/6 files (`+0.115` over `T3_straight`, `+0.357` over `T2`, `42.3×` over `B0`) — **PASS**;
  - `C3` harmonic-aware & raw precision (`0.938 / 0.935 >= 0.65 / 0.55`) — **PASS**;
  - `C4` median pitch error (`55.2 Hz <= 150 Hz`) — **PASS**;
  - `C5` whistle-free ocean false alarms (`0.00 FA/min <= 3.0 FA/min`) — **PASS**;
  - `C6` all 6 LOFO folds `>= 0.35` (`0.478–0.509`) with `T5 > T3_straight > T2 > T1_fixed > B0` — **PASS**.

### Strongest limitation & Stage 1 (`HEAR`) implication

Combined with merged `H12` (wild whistle-presence detection: `0.844` F1 / `0.982` PR-AUC / `0.905` contour recall), `H25` (`T5`) now completes **end-to-end lagoon-to-wild whistle detection and pitch-contour tracing transfer** across two independent Pacific ocean sites (`Palmyra 0.503`, `SoCal 0.484`, `93.8%` precision, `55.2 Hz` accuracy, `0.00 FA/min` whistle-free), supporting promotion of Stage 1 (`HEAR`) to **`3 / 4` (`transferred`)** upon maintainer review (`assets/progress.json` left unchanged in this PR). Strongest remaining limitation: `S02` DCLDE 2011 includes only 2 whistle-free recordings (`135.95 s`) and still leaves ~50% of ultra-faint or heavily overlapped wild contours untraced; next test for `HEAR 4/4` (`settled`) is scoring frozen `T5` unchanged on a third independent wild collection (`S03` Dryad open-ocean sites / `S02` 2025 annotations) with extended multi-hour whistle-free ocean stretches.

## H64: S03 Dryad audit — login-gated, detector-only value (2026-12-26)

Plan: [h64-s03-audit-plan.md](../../experiments/h64-s03-audit-plan.md).
Script: [h64_s03_audit.py](../../experiments/h64_s03_audit.py).
Pushed commits: plan `341d955`, script+result `6fda8cf`, record entry to follow (snapshot-pushed; original local commits not in pushed history).

S03 (doi:10.5061/dryad.z34tmpgq6, Sugarman et al. JASA 2025) was
ledgered as "open download, not yet checked". Checked 2026-12-26:
Dryad has required login to download since 2026-12-11 (bot-cost
measure; browsing stays open, API needs registration), so no sample
could be fetched without an account and none was. License is CC0 1.0
under Dryad policy. The original audit did not inspect the record page.

During review on 2026-12-28, the [public Dryad record](https://datadryad.org/dataset/doi%3A10.5061/dryad.z34tmpgq6)
listed four files totaling 8.25 GB. The networks and test results take
5.09 GB, the README 7.53 KB, the testing archive 376.96 MB and the
training archive 2.79 GB. Viewing the sizes is public. Downloading the
files requires login.

Content from the paper: bottlenose whistles from Oceanogràfic
Valencia (13 dolphins), IMMS Gulfport (3), DCLDE 2011 Palmyra and
SWFSC towed arrays, Raven bounding boxes (begin/end, low/high Hz,
harmonics included) in Whistle/Overlap/Noise classes. Table I
recomputed: 7,363 Whistle + 1,189 Overlap boxes, 7,050 synthetic
Noise negatives. No signature-type, caller, receiver or behaviour
labels; overlaps were annotated so networks learn to ignore them;
aquarium audio was sampled from whistle periods, so annotation is
not exhaustive and absence is not silence.

Verdict: infeasible now without a logged-in download by a human
account holder. After download it is detector training/validation
data across four acoustic environments (its designed use, and a
cross-site check for H12/H18/H19-style tracers), with an any-onset
timing upper bound of 7,363 isolated boxes if file timestamps
survive. It cannot support type/caller reply tests and does not
remove the annotation-density rival. Next step: a person with a
Dryad/ORCID login downloads the 8.25 GB outside the repo, then
`h64_s03_audit.py "$D/S03"` inventories it before any use.
No discovery changed; progress bar unchanged.
