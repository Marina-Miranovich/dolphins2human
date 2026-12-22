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
