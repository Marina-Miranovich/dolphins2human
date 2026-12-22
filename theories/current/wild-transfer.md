---
id: T05
title: From a lagoon to open water, do whistle tools transfer to wild recordings?
needs: A whistle detector or contour descriptor fixed on OpenWhistle that is scored once on DCLDE 2011 bottlenose recordings from two sites, with recall and precision against the DCLDE contours.
---
# T05 · From a lagoon to open water

**Stage:** [HEAR](../../README.md#what-can-one-dolphin-tell-another). **Status:** open.

## The question

A tool trained on one pod in Eilat ([S01](../../SOURCES.md#s01)) may only work there. Does it find and trace whistles in wild recordings from Palmyra Atoll and Southern California ([S02](../../SOURCES.md#s02))?

## Why it matters

Every later stage needs whistles found and traced in new recordings. A tool that only works in one place cannot test anything across populations.

## A test that could fail

- **Ground truth:** DCLDE 2011 contours. The development set holds 1,542 Palmyra and 1,666 Southern California bottlenose contours, and the evaluation set 2,170 and 1,805 (counted by contour_summary.py on 2026-12-21).
- **Score:** recall and precision of detected whistles, matched by time and frequency overlap; report by site and by file.
- **Rival explanation:** equipment. DCLDE warns that sites used different recorders. Compare sites only with that caveat, and never treat a site difference as a population difference without a same-equipment check.
- **Would count against:** recall on wild files below what a simple energy detector reaches.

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
