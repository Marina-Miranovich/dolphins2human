# H56 plan (T01): non-contour voice features add identity beyond contour

Written 2026-12-26 before any H56 feature was computed on February/March 2020
audio and before any H56 model was trained. Design follows the whales-transfer
packet (H56), itself written before scoring.

Data already looked at: packet; H5 plan/results (March 6-type macro-F1 0.739,
noise-only 0.150); H20 plan/results (masked-f0 and mask-occupancy controls,
STFT geometry N_FFT=2048/HOP=1024, sr 44100); H5/H20 scripts for pipeline reuse.
No H56 voice feature, score, or March audio statistic has been inspected.

**Hypothesis.** Per-whistle non-contour spectral voice features (harmonic
balance, bandwidth, centroid offset, envelope shape) carry signature-type
identity *incrementally over* the f0 contour: contour+voice beats contour-only
by >= +0.03 macro-F1 in March 2020. Rival: any gain is recording conditions /
SNR / mask geometry, already probed by H20 controls.

- **Data/split:** S01 classification-unbalanced rev 1026daf811, 7 signature
  types, H5 split exactly: fit 2019-11-13..2020-01-31, Feb 2020 secondary,
  March 2020 primary scored once. 6-type macro-F1 (Dana, Luna, Nana, Neo,
  Nikita, Yosefa; Shy reported, excluded from average, as H5). Types with
  <30 March whistles abstain from the average and are reported.
- **Contour features:** exact H5 (f0_conf thr in {0.1,0.3} chosen on fit CV,
  filled, 20 log2 points + 19 diffs + duration + min/max/mean; <5 kept frames
  abstain=wrong).
- **Voice features (frozen):** STFT Hann 2048/1024. For STFT frames containing
  >=1 f0 point with conf>=0.1, frame f0 = median of those points. Per frame:
  log10 power ratio in +-250 Hz bands around 2f0 vs f0 and 3f0 vs f0 (bands
  clipped to Nyquist; frame dropped for a ratio if band centre >21 kHz);
  -10 dB bandwidth around f0 peak bin within +-2 kHz (Hz, log10); spectral
  centroid of 3-22 kHz power minus f0 (kHz). Aggregate per whistle by median
  and IQR over frames. Envelope: clip RMS in 10 equal time bins, normalized
  by max; rise = argmax bin/9, decay slope = linear fit after peak, plus
  normalized bin values at quartiles. Missing voice features (no confident
  frame) imputed with fit median, indicator feature included.
- **Models:** H5 family/grid (logreg C {0.1,1,10} scaled; HGB depth {2,3},
  200 trees), equal class weights, selected per feature set by fit 5-fold
  session-grouped CV 6-type macro-F1. Sets: contour, voice, contour+voice,
  plus H20 controls rerun: wb_masked_w1.0 and mask_only_w1.0.
- **Controls/kill:** voice features shuffled within session in March (20 draws,
  frozen seed) must collapse >=80% of gain; SNR-stratified March gain
  (fit terciles of snr_db); session-label permutation of March predictions
  sanity; Feb reported.
- **Score/uncertainty:** March macro-F1 per set; gain = combined - contour;
  2000 shared session-bootstrap draws, 95% percentile CI for gain.
- **Supported:** gain >= +0.03, CI lower > 0, shuffle kills >=80% of gain.
  **Failed:** gain <= 0 with CI upper < +0.03. Else inconclusive.
- **Limits:** type label != caller (copying), one pod/site, harmonic bands may
  exceed Nyquist for high f0, voice features may encode distance/SNR.
