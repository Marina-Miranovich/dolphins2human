# H63 plan (T02): does H53's verdict survive tracker correction?

Written 2026-12-26 before scoring corrected tracks. Track:
[T02 whistle replies](../theories/current/whistle-replies.md).
H59 reran H47 tracker-corrected: failed weakened to inconclusive
(corrected RD -0.0046, CI [-0.0376,+0.0315], 3.76% arm flips),
flagging H52/H53 reruns as worthwhile. H63 is the H53 rerun.
H53 (pitch stability: IQR at/below type train lower tercile vs
above upper tercile, beyond FM extent) was inconclusive:
adjusted RD +0.0221, session CI [-0.0024,+0.0462], held-out
eligible 1,786, primary 886 (438/448, 62 outcomes).

## Design: H53 verbatim, one change

H53 plan, exposure (f0 IQR of H15-cleaned 20 ms contour,
f0_conf >= 0.2, stable = low IQR exposed), FM-extent baseline
covariate, eligibility, overlap exclusion scanning all earlier
boxes, splits (train fits tercile cuts + ridge baseline;
validation+test scored once pooled), estimator (session x A-type
strata, residual RD, session/day bootstrap, permutation),
meaningful RD >= +0.03, abstention minima, verdict rules and
control bundle copied verbatim. Only change: f0 preprocessing
before H15 contour, frozen H21/H59 definitions, applied to
kept frames (f0_conf >= 0.2, f0_hz > 0) in order:

1. Remove isolated spikes (>5 st returning within <=3 st in
   1-2 frames).
2. Octave-lock correction via whitened-STFT rule (3-22 kHz,
   nperseg 1024, hop 220): 2x harmonic-lock frames /2,
   0.5x subharmonic-lock frames x2 (peak >=6 dB and >= peak
   at f0 +3 dB).
3. Drop noise-floor-lock frames (peak_at(f0) <6 dB/out of
   band, or low-band lock).

IQR and FM extent recomputed on corrected tracks; tercile cuts
refit on train corrected tracks (disclosed). Corrected-contour
abstentions leave eligibility as raw abstentions did.

## Controls / kill criteria

1. Raw replication first: uncorrected pipeline must reproduce
   H53 published counts/estimate within rounding (eligible
   1,786; primary 886; RD +0.0221, CI [-0.0024,+0.0462]).
   Else stop, report mismatch, no corrected claim.
2. Shuffled-track control: frame Hz shuffled within clip
   (frozen seed), same correction + IQR + arms + contrast;
   must not manufacture supported lift.
3. Arm-flip share held-out, own train cuts; <2% = audit
   insensitive.
4. H53 full control bundle on corrected tracks (dose,
   latency, placebo, pre, same-type, any-label, pair
   exclusions, clean turn, matched, LOO, splits, identity,
   recount of raw pipeline, planted calibration). Conf
   sensitivities (0.1/0.3, f0_ok) remain raw-track as in H53,
   labelled as such.

## Verdict rules

H53 supported/failed boundaries unchanged (supported RD
>=+0.03, CI>0, full bundle; failed RD<=0 and CI upper<+0.03).
Report corrected verdict class vs H53 inconclusive plainly:
strengthening toward support, weakening, or unchanged.
Abstention minima inherited.

## Data already looked at

H53/H59/H21 published results above. No corrected-track
exposure-outcome table inspected. S01 classification-unbalanced
rev 1026daf811, checksums verified in script, wav in memory,
no redistribution. Types one hydrophone, missing B not silence.

## Reproduction

```sh
python3 -I experiments/h63_tracker_corrected.py "$D/S01/classification-unbalanced"
```

numpy/pandas/scipy; deterministic; ends `plan verdict: ...`
(corrected H53 class) plus audit conclusion. No progress change.
