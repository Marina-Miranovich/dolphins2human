# H62 plan (T02): does H52's verdict survive tracker correction?

Written 2026-12-26 before scoring corrected tracks. Track:
[T02 whistle replies](../theories/current/whistle-replies.md).
Whales analogue: rerun verdicts after sensor/tracker correction.
H21 audited f0.csv (48.3% of test clips substantial tracker error,
f0_ok sensitivity 0.2%) but corrected only H1o. H59 reran H47
tracker-corrected: raw replication exact, corrected RD -0.0046,
CI [-0.0376,+0.0315], arm flips 3.76% — H47's failed verdict
weakened to inconclusive, not supported, and H52/H53 reruns were
flagged worthwhile. H52 (initial slope -> different type,
inconclusive, adjusted RD +0.0002, session CI [-0.0328,+0.0301],
eligible held-out 1,786, primary 904) is rerun here following the
H59 method exactly. H53 is not rerun here.

## Design: H52 verbatim, one change

H52 plan, exposure (initial slope: rise first tenth to first
quarter of H15-cleaned 20 ms contour, f0_conf >= 0.2, semitones
per 100 ms), eligibility, overlap exclusion scanning all earlier
boxes, splits (train fits tercile cuts + ridge baseline incl. FM
extent; validation+test scored once pooled), estimator (session x
A-type strata, residual RD, session/day bootstrap, permutation),
meaningful RD >= +0.03, abstention minima, verdict rules and
control bundle are copied verbatim. The only change is f0
preprocessing before the H15 contour, frozen from H21 definitions
as implemented in H59, applied to H52's kept frames
(f0_conf >= 0.2, f0_hz > 0) in this order:

1. Remove isolated spike frames: H21 isolated_spike_1f/2f
   (>5 st jump returning within <=3 st in 1-2 frames).
2. Octave-lock correction via H21 whitened-STFT rule on the clip
   wav (3-22 kHz, nperseg 1024, hop 220, rolling-median whitening,
   peak_at tolerance max(150 Hz, 3% f)): 2x harmonic-lock frames
   (peak at f0/2 >= 6 dB and >= peak at f0 + 3 dB) divided by 2;
   0.5x subharmonic-lock frames (peak at 2f0 >= 6 dB and >= peak
   at f0 + 3 dB) multiplied by 2.
3. Drop noise-floor-lock frames: peak_at(f0) < 6 dB or out of
   3-22 kHz, or low-band lock (f0 <= 5 kHz with stronger >5.5 kHz
   peak >= 8 dB and >= peak_at(f0)+3 dB).

Initial slope and FM extent recomputed on corrected tracks;
tercile cuts refit on train corrected tracks (disclosed). Clips
whose corrected contour abstains (<5 frames etc., H52 rules) leave
eligibility exactly as raw abstentions did; counts reported.
Conf >= 0.1 / >= 0.3 sensitivity variants stay raw-track, as in
H59 (labelled raw sensitivity).

## Controls / kill criteria

1. Raw replication first: uncorrected pipeline must reproduce
   H52 published counts/estimate within rounding (held-out
   eligible 1,786; primary 904; RD +0.0002, CI
   [-0.0328,+0.0301]) before corrected verdict is read. If it
   does not, stop and report pipeline mismatch, no corrected claim.
2. Shuffled-track control: frame Hz shuffled within clip (frozen
   seed), then same correction + slope + arms + contrast;
   must not manufacture a supported lift.
3. Arm-flip share: share of held-out eligible whistles whose
   tercile arm (exposed/middle/comparison, each pipeline's own
   train cuts) changes under correction. If <2% flip, verdict is
   "audit insensitive", not support/failure of H52.
4. H52 full control bundle on corrected tracks (dose, latency,
   placebo, pre, same-type, any-label, pair exclusions, clean
   turn, LOO, splits, identity, raw recount, planted calibration).

## Verdict rules

Audit flips H52 only if corrected RD crosses H52's own
supported/failed boundary with its full robustness bundle
(supported: RD >= +0.03, CI > 0, etc.; failed: RD <= 0 and CI
upper < +0.03). Otherwise conclusion: "H52 verdict survives
tracker correction" if corrected verdict class = inconclusive
(H52's class); if corrected is failed, say so plainly
(strengthening against the cue, not support). Abstention minima
inherited.

## Data already looked at

H52/H59/H21 published results above; labels proposal 2026-12-26.
No corrected-track exposure-outcome table inspected.
S01 classification-unbalanced rev 1026daf811, labels/f0 SHA-256
verified in script, wav clips read in memory only, no
redistribution. Types on one hydrophone, missing B not silence.

## Reproduction

```sh
python3 -I experiments/h62_tracker_corrected.py "$D/S01/classification-unbalanced"
```

numpy/pandas/scipy; deterministic; ends
`plan verdict: supported|failed|inconclusive` (corrected H52
verdict class) plus audit conclusion line. No progress-bar change.
