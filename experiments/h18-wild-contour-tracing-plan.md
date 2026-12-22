# H18 Plan · Lagoon-to-wild pitch-contour tracing and whistle-free false-alarm audit (`T05`)

**Track:** `T05` · From a lagoon to open water ([theories/current/wild-transfer.md](../theories/current/wild-transfer.md))
**Stage:** Stage 1 (`HEAR`) — extending cross-ocean whistle detection (companion open PR #5 / H12) to individual pitch-contour `f0(t)` tracing and whistle-free ocean false-alarm auditing.
**Status:** Pre-registered before inspecting any `S01` test split or any `S02` DCLDE 2011 audio, annotations, manifests, or outcomes.

## 1. Question and prediction

Does a domain-invariant multi-ridge tonal contour tracer (`T1`), with all DSP and threshold parameters fixed strictly on OpenWhistle (`S01` Eilat lagoon, `train` and `validation` splits only), accurately trace individual wild bottlenose dolphin whistle pitch contours `f0(t)` in DCLDE 2011 (`S02`, Palmyra Atoll and Southern California Bight), beat a matched single-peak spectral-argmax energy-gated baseline rival (`B0`, also fixed strictly on `S01` validation), and maintain a controlled false-alarm rate on whistle-free wild ocean recordings?

**Expected direction:** `T1` will achieve higher individual contour recall than `B0` on all six wild DCLDE evaluation files (overall gain `>= +0.15`), trace matched wild contours with sub-150 Hz median frequency error, and stay at or below `5.0` false contours/minute (`300` FA/hour) on whistle-free wild ocean audio.

## 2. Data already looked at vs. held-out data

- **Inspected to design and calibrate `T1` and `B0`:**
  - `S01` OpenWhistle `classification-unbalanced` (revision `1026daf811`, `labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`, `f0.csv` SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`), **`train` and `validation` splits only** (`44.1 kHz` wav clips + `f0.csv`).
  - `S01` OpenWhistle `detection` (revision `c2e89807b5`, `labels.csv` SHA-256 `e86b0165c8ef9a415af18d2feb1ed6ee7af428f8c572a7545699fb308d178a11`), **`train` and `validation` splits only** (`96 kHz` `0.5 s` whistle and lagoon-noise clips).
- **Never inspected before this commit (scored once after freezing the script):**
  - `S01` `classification-unbalanced` and `detection` **`test` splits** (in-domain held-out check).
  - `S02` DCLDE 2011 evaluation bottlenose audio (`192 kHz` `.wav`) and `2011` `.ann` annotations for the six evaluation files (3 Palmyra Atoll: `FS480Palmyra070924x03x0002`, `palmyra072006-060808-001522`, `palmyra072006-060808-234000`; 3 Southern California: `B14h20m06s08jan2011y`, `CC0704-TA15-070406-140350`, `CC0808-TA12-080820-154920`).
  - `S02` DCLDE 2011 whistle-free development bottlenose audio (`development/bottlenose/Qx-Tt-SC03-TAT03-060513-212000.wav` and `development/bottlenose/Qx-Tt-SCI0608-Ziph-060819-072558.wav`, both with `0` annotated contours in their `.ann` files).

## 3. Acoustic front-end and frozen tracers

Both tracers share the exact same front-end so any difference is due solely to the tracing rule:

- **Resampling:** Mix multi-channel audio to mono (`float64`) and resample via polyphase FIR (`scipy.signal.resample_poly`) to `TARGET_SR = 96,000 Hz` (`1:2` decimation for `192 kHz` DCLDE, identity for `96 kHz` `S01` detection, `320:147` for `44.1 kHz` `S01` classification).
- **STFT:** Hann window `NPERSEG = 1024` (`10.67 ms`, `df = 93.75 Hz`), `HOP = 256` (`2.67 ms`, 75% overlap), `boundary=None`, `padded=False`. Restrict to `3,000 <= f <= 22,000 Hz` (`203` frequency bins). Compute log-power `P(f, t) = 10 * log10(|Z(f, t)|^2 + 1e-18)` (`float32`).

### Primary tracer `T1` (Multi-Ridge Tonal Contour Tracer)

1. **Per-frame local frequency-median whitening:** `W(f, t) = P(f, t) - median_f(P, size=33 bins ≈ 3.1 kHz, mode='reflect')`. Removes arbitrary recorder frequency response, spectral tilt, and broadband click elevation without depending on clip length.
2. **Temporal click suppression:** 3-frame temporal median filter `S(f, t) = median_t(W, size=3 frames = 8.0 ms, mode='reflect')`. Suppresses single-frame impulse transients while preserving steep sweeps (75% STFT overlap keeps ridges within adjacent bins across 3 frames).
3. **Multi-ridge local peak extraction:** In each frame `t`, find all interior local frequency maxima (`S[k, t] > S[k-1, t]` and `S[k, t] >= S[k+1, t]`) with `S[k, t] >= TH_CONT`. Enforce minimum separation `MIN_PEAK_SEP = 4 bins` (`375 Hz`) greedily in descending SNR order, keeping up to `K_MAX = 8` peaks per frame, with parabolic 3-point sub-bin frequency interpolation (`delta` clamped to `[-0.5, 0.5]`).
4. **Forward multi-ridge linking:** Maintain active tracks. Any track silent for `> MAX_GAP = 4 frames` (`10.7 ms`) is finalized. Match active tracks to current-frame peaks greedily by smallest `|f_peak - f_pred|`, where `f_pred = f_last + 0.5 * clip(slope, -DF_MAX, +DF_MAX) * gap` (`slope` from the last two linked nodes when available, else `0`), subject to `|f_peak - f_pred| <= DF_MAX * gap` and `|f_peak - f_last| <= 1.5 * DF_MAX * gap`, with `DF_MAX = 350.0 Hz/frame`. Unmatched peaks with `S >= TH_SEED` spawn new tracks.
5. **Track acceptance and smoothing:** Keep tracks with:
   - at least `5` nodes and duration `t_end - t_start >= 0.050 s`,
   - frame density `n_nodes / ((last_frame - first_frame) + 1) >= 0.70`,
   - median peak whitened SNR `>= TH_TRACK_MED`,
   - median second-difference frequency jitter `median(|f[i] - 0.5 * (f[i-1] + f[i+1])|) <= 150.0 Hz`.
   Apply a 3-point median filter (`scipy.signal.medfilt(freqs, 3)`) along the accepted frequency trajectory.

### Baseline rival `B0` (Single-Peak Energy-Gated Tracer)

- Uses the identical `P(f, t)` STFT grid (`96 kHz`, `1024`-pt Hann, `256`-pt hop, `3–22 kHz`).
- In each frame `t`, picks the single global argmax bin `k*(t) = argmax_f P(f, t)` and gates the frame active iff its peak-to-band-mean excess `P(k*, t) - mean_f P(f, t) >= TH_B0` (gain-invariant simple band-energy gate; no local frequency whitening, no click suppression, single peak only).
- Groups consecutive active frames into a contour, splitting on inactive frames or single-frame frequency jumps `> 700.0 Hz`, and keeps contours with `>= 5` nodes and duration `>= 0.050 s`.

### Calibration rule fixed on `S01` validation

For both tracers, select the lowest scalar threshold on the pre-specified grid achieving noise-clip FPR `<= 0.025` (`<= 10 / 420`) on the `420` `S01` `detection` validation noise clips (ties broken by highest segment recall on `S01` `classification-unbalanced` validation):

- `T1` grid `TH in {12, 13, 14, 15, 16, 17, 18} dB` with `TH_CONT = TH - 3.0`, `TH_SEED = TH_TRACK_MED = TH`: selects **`TH = 17.0 dB`** (`TH_CONT = 14.0`, `TH_SEED = 17.0`, `TH_TRACK_MED = 17.0`), yielding `S01` validation `DET FPR = 0.0214` (`9/420`, `4.00 FA/min`), `DET TPR = 0.912` (`383/420`), `CLS` continuous-segment recall `0.921` (`1,829/1,985`), median error `40.7 Hz` (IQR `20.4 Hz`), median coverage `1.00`, mean fragmentation `1.12`.
- `B0` grid `TH_B0 in {14, 16, 18, 20, 22, 24, 26} dB`: selects **`TH_B0 = 22.0 dB`**, yielding `S01` validation `DET FPR = 0.0190` (`8/420`, `3.14 FA/min`), `DET TPR = 0.690` (`290/420`), `CLS` continuous-segment recall `0.410` (`814/1,985`), median error `36.4 Hz` (IQR `24.8 Hz`), median coverage `0.88`, mean fragmentation `1.15`.

No parameter is changed after this commit.

## 4. Units, qualification, abstention, and scoring

- **Unit of comparison:** Individual tonal contour (`>= 50 ms` inside `3–22 kHz`) for accuracy, recall, precision, fragmentation, and coverage; per-file and leave-one-file-out summaries for uncertainty across recordings; false contours per minute and per hour for whistle-free ocean audio.
- **`S01` classification reference qualification (`test` split):** Clips with `f0_ok == True`; `f0.csv` frames with `f0_conf >= 0.3` inside `3–22 kHz`, split into continuous tonal segments at internal gaps `> 30 ms` or frequency jumps `> 1,500 Hz`, keeping segments with `>= 5` nodes and duration `>= 50 ms`. Clips/segments failing qualification abstain and are counted.
- **`S02` DCLDE 2011 GT contour qualification (6 evaluation files):** Read `2011` `.ann` contours via `experiments/dclde_ann.py`, restrict nodes to `3,000 <= f <= 22,000 Hz`, sort by time (averaging duplicate timestamps if any), and keep contours with `>= 2` nodes and in-band duration `t_max - t_min >= 0.050 s`. Shorter or out-of-band `.ann` contours abstain and are counted per file.
- **Contour matching rule:** For a GT contour `(t_gt, f_gt)` spanning `[t_gt0, t_gt1]` (`D_gt = t_gt1 - t_gt0`) and a traced contour `(t_tr, f_tr)` spanning `[t_tr0, t_tr1]` (`D_tr = t_tr1 - t_tr0`):
  - Overlap `[ov0, ov1] = [max(t_gt0, t_tr0), min(t_gt1, t_tr1)]`, `D_ov = max(0, ov1 - ov0)`.
  - Evaluate linearly interpolated `f_gt(t)` and `f_tr(t)` on a `5 ms` grid over `[ov0, ov1]` (at least endpoints `[ov0, ov1]` when `D_ov > 0`):
    - `med_err_hz = median(|f_tr(t) - f_gt(t)|)`
    - `med_err_st = median(|12 * log2(f_tr(t) / f_gt(t))|)`
  - **Individual Contour Recall (primary):** Fraction of qualifying GT contours matched by at least one traced contour with `D_ov / D_gt >= 0.50` AND `med_err_hz <= 500 Hz`. Sensitivity checks also reported at `<= 250 Hz` and `<= 1,000 Hz`.
  - **Frequency error (Hz and semitones):** Median and IQR across matched GT contours using each matched GT contour's best matching traced contour (smallest `med_err_hz` among matches satisfying `D_ov / D_gt >= 0.50` and `<= 500 Hz`).
  - **Temporal coverage & fragmentation:** For matched GT contours, report median best-contour overlap `D_ov / D_gt`, median union coverage across all traced contours overlapping with `med_err_hz <= 500 Hz` and `D_ov >= 15 ms`, and **fragmentation** = mean count of distinct traced contours overlapping a matched GT contour with `D_ov >= 15 ms` and `med_err_hz <= 500 Hz`.
  - **Contour Precision & Harmonic-Aware Diagnostic:**
    - `Raw segment precision`: fraction of traced contours that overlap at least one qualifying GT contour with `D_ov / D_tr >= 0.50` AND `med_err_hz <= 500 Hz` (`TP_f0 / N_traced`).
    - `Strict 1-to-1 precision`: `matched_GT / N_traced` (each GT contour credits at most one traced contour).
    - `Harmonic-aware diagnostic`: among traced contours not counted in `TP_f0`, flag those matching `m * f_gt(t)` (`m in {2, 3}`) of any qualifying GT contour with `D_ov / D_tr >= 0.50` and `median(|f_tr(t) - m * f_gt(t)|) <= 500 * m` Hz (and also report strict `<= 500 Hz` tolerance). Report `Harmonic-aware precision = (TP_f0 + N_harm_2x3x) / N_traced` and the remaining unmatched fraction separately.
  - **Whistle-free wild ocean audit (2 DCLDE development files):** Verify `0` annotated contours in both `.ann` files; run `T1` and `B0` on the full recordings and report exact false contour counts, total analyzed minutes, `FA/min`, and `FA/hour` per file and pooled.
  - **Breakdowns and verification:** Report S02 evaluation metrics pooled overall, by site (Palmyra vs. SoCal), per file (all 6 files), and leave-one-file-out (6 folds). Include an independent plain-loop contour-matching verification check asserting exact agreement (`<= 1e-12`) with the main evaluator, verify determinism across two runs, verify all input SHA-256 checksums, and print concrete counterexamples (worst misses, most fragmented matched whistles, and whistle-free false alarms).

## 5. Strongest competing explanation and caveats

1. **Equipment and ambient-noise differences (DCLDE warning):** Eilat lagoon (`S01`), Palmyra Atoll, and Southern California (`S02`) used different hydrophones, recorders, and ocean environments. Local frequency-median whitening corrects smooth spectral tilt but cannot eliminate stationary narrowband recorder tones, ship tonals, or dense echolocation click-train multipath comb ripples. Any site difference between Palmyra and SoCal cannot be interpreted as a biological population difference without a same-equipment check.
2. **Annotation floor and non-bottlenose sounds:** DCLDE 2011 annotations include faint whistles near visual detection limits as well as some harmonics; conversely, real unannotated whistles or harmonics can lower raw precision. Whistle-free bottlenose files may still contain non-whistle biological or anthropogenic tonals (one file is named `Qx-Tt-SCI0608-Ziph-...`, indicating Ziphiidae/beaked whale presence).

## 6. Pre-registered verdict rules

- **`supported`** if ALL four hold on `S02` DCLDE 2011:
  1. `T1` overall evaluation contour recall (`>= 50%` overlap, `<= 500 Hz`) exceeds `B0` by at least `+0.15` AND `T1` beats `B0` on all 6 evaluation files (and in every leave-one-file-out fold).
  2. `T1` evaluation contour recall is `>= 0.35` overall AND `>= 0.25` in both Palmyra Atoll and Southern California.
  3. `T1` median frequency error on matched evaluation contours is `<= 150 Hz`.
  4. `T1` pooled false-alarm rate on the 2 whistle-free DCLDE development files is `<= 5.0 FA/min` (`<= 300 FA/hour`).
- **`refuted`** if ANY of the following hold on `S02` DCLDE 2011:
  1. `T1` overall evaluation contour recall `<= B0` overall evaluation contour recall, OR
  2. `T1` overall evaluation contour recall `< 0.20`, OR
  3. `T1` median frequency error on matched evaluation contours `> 250 Hz`, OR
  4. `T1` pooled whistle-free false-alarm rate `> 20.0 FA/min` (`> 1,200 FA/hour`).
- **`inconclusive`** otherwise (mixed transfer: beats `B0` with accurate matched pitch, but misses either the recall floor or the strict `<= 5.0 FA/min` false-alarm bound).
