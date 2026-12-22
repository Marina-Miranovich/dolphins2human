# H12 plan (T05): lagoon-to-wild whistle detector transfer

Written 2026-12-22 before any DCLDE 2011 audio sample, spectrogram, `.ann` contour timestamp, or detector score was read or computed.

**Data already looked at before this plan:**
- `S01/detection/labels.csv` (OpenWhistle Detection-Finetuning, revision `c2e89807b51142e106b76d486f4cf620ec63c1fb`, SHA-256 `e86b0165c8ef9a415af18d2feb1ed6ee7af428f8c572a7545699fb308d178a11`): split counts (`train` 3,920, `validation` 840, `test` 840; balanced 50/50 whistle vs noise; 7 whistle source labels Dana, Luna, NSW_1, Nana, Neo, Nikita, Yosefa) and WAV header metadata (`sf.info` only: all 5,600 clips are 96,000 Hz, mono, 48,000 samples = 0.500 s). No S01 audio samples or spectrograms were inspected.
- `S02/manifest-2011.csv` (SHA-256 `0cc292fac087552171ba0166775f6d4746ea8dd504e25edd086737a79357996b`), `S02/manifest-eval-wavs.csv` (SHA-256 `66128a25c82c9377a2c6a9d970b8194942525047c82d02c4017604809a2dc852`), and `sf.info` headers of the 6 DCLDE 2011 bottlenose evaluation WAV files (all 192,000 Hz mono, durations 119.99 s to 163.07 s, five `PCM_16` and one `PCM_24`), plus the contour counts and median frequency summaries already published in `experiments/README.md`. No DCLDE audio samples, spectrograms, `.ann` files, or scores were read.

## Hypothesis

A whistle detector whose features, classifier, and decision threshold are fixed strictly on OpenWhistle 0.5 s lagoon clips ([S01](../SOURCES.md#s01), Dolphin Reef, Eilat) transfers to open-water bottlenose dolphin recordings from Palmyra Atoll and Southern California ([S02](../SOURCES.md#s02), DCLDE 2011 evaluation set) and outperforms a simple 3–22 kHz band-energy detector calibrated on the same OpenWhistle validation split.

**Strongest competing explanations:**
1. **Equipment and ambient-noise shift:** DCLDE 2011 warns that sites and deployments used different recorders (towed arrays, seafloor/surface units, 16-bit vs 24-bit, differing frequency responses and flow/ship/shrimp noise). A detector trained in one semi-natural lagoon may fail on open-water noise or fire on non-whistle tonal self-noise and echolocation clicks, or show large site-to-site gaps driven by hardware rather than dolphins.
2. **Threshold miscalibration:** Even if scale- and tilt-invariant tonal features separate wild whistles from background noise, a fixed OpenWhistle decision threshold may drift under open-water SNR and noise statistics.
3. **Simple energy suffices:** If wild bottlenose whistles are mostly high-SNR peaks in 3–22 kHz, a 1-parameter peak-to-median band-energy detector may match or beat a multi-feature OpenWhistle-trained classifier.

## Data and sampling-rate harmonization

- **Training / selection / in-domain test:** OpenWhistle `Detection-Finetuning` ([S01](../SOURCES.md#s01), revision `c2e89807b51142e106b76d486f4cf620ec63c1fb`), using its published splits: `train` (3,920 clips: 1,960 whistle, 1,960 noise), `validation` (840 clips: 420 whistle, 420 noise), and `test` (840 clips: 420 whistle, 420 noise). All clips are 96,000 Hz mono, 0.500 s (48,000 samples).
- **Wild transfer evaluation (scored once, never used for fitting, selection, or thresholding):** All 6 DCLDE 2011 bottlenose evaluation recordings ([S02](../SOURCES.md#s02), 2011 annotations):
  - Palmyra Atoll (3 files, 403.11 s): `FS480Palmyra070924x03x0002`, `palmyra072006-060808-001522`, `palmyra072006-060808-234000`.
  - Southern California (3 files, 379.33 s): `B14h20m06s08jan2011y`, `CC0704-TA15-070406-140350`, `CC0808-TA12-080820-154920`.
- **Sampling-rate harmonization:** Every waveform with sample rate `sr != 96000` Hz is resampled to 96,000 Hz using `scipy.signal.resample_poly(x, up, down)` with `g = gcd(sr, 96000)`, `up = 96000 // g`, `down = sr // g` (for 192 kHz, an exact 2:1 anti-aliased Kaiser-windowed polyphase decimation). Every DCLDE recording is then sliced into 0.500 s (48,000-sample) windows with 0.250 s (24,000-sample) hop; trailing partial windows shorter than 0.500 s are dropped. (Non-overlapping 0.500 s windows—even-indexed windows—are also reported as a sensitivity check.)
- **Abstention:** Any 0.500 s window with zero variance (`std(x) <= 1e-12`, digital silence) abstains and is scored negative (probability 0) and counted explicitly.

## Acoustic features (scale-, tilt-, and pitch-location-invariant)

For every 0.500 s (48,000-sample) window at 96,000 Hz:
1. Remove DC mean and normalize by window RMS (`x = (x - mean(x)) / (rms(x) + 1e-12)`) so every feature is strictly invariant to recorder gain.
2. Compute the STFT with a 1,024-sample Hann window (10.67 ms), 256-sample hop (2.67 ms), no zero padding (`184` frames, `df = 93.75 Hz`), keeping the 203 frequency bins in `[3000, 22000]` Hz (bins 32 to 234 inclusive). Convert power to dB: `S(f, t) = 10 * log10(P(f, t) + 1e-20)`.
3. **Frequency-local background subtraction:** `P_freq(f, t) = S(f, t) - median_f(S, 33 bins)` (~3.1 kHz running median along frequency, `mode="nearest"`). This removes smooth hydrophone frequency-response tilt and broadband energy offsets.
4. **Click suppression:** `R(f, t) = median_t(P_freq, 5 frames)` (~13.3 ms median filter along time, `mode="nearest"`). This suppresses single-frame echolocation clicks and impulsive transients while preserving whistles (>= 50 ms).
5. **Temporal modulation contrast:** `P_tf(f, t) = R(f, t) - median_t(R(f, t))`, separating modulated/transient whistles from stationary narrowband self-noise.
6. Extract 38 pitch-location-invariant features (no absolute frequency bin indices, so the classifier cannot memorize the five Eilat dolphins' specific pitch bands):
   - Ridge prominence quantiles of `r_max(t) = max_f R(f, t)` (p50, p75, p90, p95, p99, max) and temporal contrasts (`p95 - p25`, `p99 - p50`) [8].
   - Modulated ridge quantiles of `ptf_max(t) = max_f P_tf(f, t)` (p90, p95, p99, max) [4].
   - Continuous ridge persistence in `R` at `tau in {4, 6, 8, 10, 12}` dB: longest contiguous frame run (fraction of frames) and active-frame fraction where consecutive frames stay within `|df| <= 4` bins (`<= 375 Hz` per 2.67 ms) [10].
   - Continuous ridge persistence in `P_tf` at `tau in {6, 8}` dB (longest run and active-frame fraction) [4].
   - 2D prominence pixel fractions `R >= 6 dB` and `R >= 10 dB` [2].
   - Ridge track coherence and modulation: coherent-step fraction (`|df| <= 4` bins) and median `|df|` among adjacent top-25% `r_max` frames; frequency span and mean `|df|` along the longest `R >= 6 dB` ridge [4].
   - Whitened spectral tonality: p05 and p15 across time of frame spectral flatness of `W = 10^(R/10)`; p90 and p95 across time of frame excess kurtosis of `R(f, t)` along frequency [4].
   - Click drop `p95_t(max_f P_freq) - p95_t(r_max)` and narrowband energy ratio (mean over top-10% `r_max` frames of `10*log10(sum_{±2 bins} W / sum_{±16 bins} W)`) [2].

## Detector candidates, training, and baseline rivals

- **OpenWhistle detector candidates (all trained strictly on OpenWhistle `train`, with `StandardScaler` fit on `train` only, seed `20261222`):**
  - `LogisticRegression` (L2, `C in {0.01, 0.1, 1.0, 10.0}`, `max_iter=1000`).
  - `RandomForestClassifier` (`n_estimators=300`, `max_depth in {6, 10}`, `min_samples_leaf=5`).
  - `GradientBoostingClassifier` (`n_estimators=200`, `learning_rate=0.05`, `max_depth in {2, 3}`, `subsample=0.8`).
- **Model selection (strictly on OpenWhistle `validation`):** Pick the single candidate maximizing validation PR-AUC (Average Precision); ties broken by simpler model (`LR > RF > GBT`, then smaller `C` or `max_depth`). Do not refit on validation.
- **Threshold selection (strictly on OpenWhistle `validation`):** On validation predicted probabilities from the winning model, evaluate the 199-point grid `0.005, 0.010, ..., 0.995` and pick the threshold maximizing validation F1 (ties broken by the midpoint of thresholds within `1e-12` of the maximum).
- **Primary simple rival (`B1`, peak-to-median 3–22 kHz spectral energy):** Per-window scalar `p99.5(S) - median(S)` (in dB, computed on the same 3–22 kHz STFT `S(f, t)`, strictly gain-invariant). Its single threshold is selected on OpenWhistle `validation` over the 199 quantiles `0.5%, 1.0%, ..., 99.5%` of validation `B1` scores to maximize validation F1 (same tie rule).
- **Secondary simple energy rivals (reported alongside `B1`, thresholded identically on OpenWhistle `validation`):**
  - `B2`: temporal 3–22 kHz band-energy burstiness `p95_t(E_db) - median_t(E_db)`, where `E_db(t) = 10 * log10(sum_{f in [3,22] kHz} P(f, t) + 1e-20)`.
  - `B3`: relative 3–22 kHz band-energy ratio `10 * log10(E_{3-22 kHz} / E_{0.5-48 kHz})`.

## Units of evaluation and ground truth on DCLDE 2011

- **Qualifying DCLDE contours:** From each `.ann` file (read with `experiments/dclde_ann.py`), restrict each contour to nodes with `3000 <= freq_hz <= 22000`. A contour qualifies if it has at least 2 in-band nodes and an in-band time span `t1 - t0 >= 0.050 s` (50 ms). Excluded contours (out-of-band or `< 50 ms`) are counted and reported per file.
- **Window-level ground truth (primary unit):** A 0.500 s window `[w0, w1]` is positive if at least one qualifying contour overlaps `[w0, w1]` by at least 50 ms (`min(t1, w1) - max(t0, w0) >= 0.050`).
- **Event-level ground truth (secondary unit):** Adjacent/overlapping predicted positive windows are merged into contiguous predicted events `[p_start, p_end]`. Report:
  - **Contour recall:** fraction of qualifying DCLDE contours overlapped by at least 50 ms by at least one predicted event.
  - **Merged-event recall, precision, and F1:** union overlapping qualifying DCLDE contours into ground-truth whistle intervals; a ground-truth interval is recalled if overlapped >= 50 ms by a predicted event, and a predicted event is precise if it overlaps >= 50 ms with a qualifying contour.
- **Breakdowns and uncertainty:** Report OpenWhistle `train`, `validation`, and `test` (overall + per-`source_label` recall); on DCLDE 2011 evaluation, report overall pooled, 6-file macro mean, by site (Palmyra Atoll vs Southern California), per file (all 6 files), and all 6 leave-one-file-out (LOO) folds. Windows from the same file/bout are not independent, so site, per-file, and LOO spreads carry the uncertainty rather than i.i.d. window standard errors.

## Decision rules (scored once on DCLDE 2011 evaluation)

Primary comparison is the frozen OpenWhistle detector vs the primary simple energy rival `B1`.

- **Supported if ALL FOUR hold:**
  1. Pooled DCLDE window F1 exceeds `B1` by at least `+0.05` AND pooled DCLDE window PR-AUC exceeds `B1` by at least `+0.05`.
  2. On **both** Palmyra Atoll and Southern California individually, the frozen detector achieves window F1 > `B1`, window PR-AUC > `B1`, window recall >= 0.50, and window precision >= 0.50.
  3. Pooled recall at fixed FPR = 0.10 exceeds `B1`'s recall at FPR = 0.10, AND (whenever `B1` is non-degenerate with FPR <= 0.50) pooled fixed-threshold window recall and contour recall are at least as high as `B1`. (If `B1` is degenerate with FPR > 0.50 due to threshold shift, report that explicitly and judge recall by fixed-FPR = 0.10 and matched-FPR recall.)
  4. In all 6 leave-one-file-out folds, the frozen detector beats `B1` on both window F1 and PR-AUC, and beats `B1` on window F1 in at least 4 of 6 individual files.
- **Refuted if ANY of these hold:**
  1. Pooled DCLDE window F1 is below `B1` or below `0.50`.
  2. Pooled DCLDE window PR-AUC is below `B1`.
  3. Pooled recall at FPR = 0.10 is below `B1` (or pooled fixed-threshold window recall is below `0.30`).
  4. At either site (Palmyra Atoll or Southern California), the frozen detector fails to beat `B1` on window PR-AUC.
- **Otherwise: Inconclusive** (e.g., tonal representation beats `B1` on PR-AUC at both sites, but OpenWhistle threshold calibration drifts on open-water noise or fails on specific recorders).

## Diagnostics and limits stated up front

- **Equipment caveat:** Palmyra (`FS480` 2007 vs `palmyra072006` 2006) and SoCal (`B14h20m06s08jan2011y` 24-bit vs `CC0704`/`CC0808` towed arrays) use different recorders. Any site or file gap will be inspected for recorder/noise differences and never interpreted as a biological population difference.
- **Error audit:** After scoring, inspect the top false-positive and false-negative windows per site (timestamps, acoustic features, contour overlaps) and report concrete counterexamples.
- **What this test cannot establish:** Window-level whistle detection and merged event detection do not trace individual pitch contours (`HEAR` requires both finding whistles and tracing contours). Even a supported verdict here addresses whistle detection transfer, not contour extraction or species separation.
