# H54 (T02) plan: labeled session density and next-type timing

Date: 2026-12-25. Status: preregistered before scoring held-out outcomes
for this exposure. Data already looked at: prior H16/H24/H26/H31-H49
results on the same S01 splits, including the recurring dense-stretch /
annotation-density rival (H32, H35, H44, H46, H48). No H54
exposure-outcome contrast has been inspected.

## Question

Does a signature whistle A occurring in a high labeled-density stretch
predict a different signature type B starting 0.5-2.0 s after A offset
more often than a low-density A, beyond A type and session phase?
Social facilitation / a group already vocally engaged predicts a
positive lift. The central rival is annotation density itself: dense
labeled stretches are stretches where annotators labeled more of
everything, so B (and any label, before or after A) is more likely to
be recorded there with no reply mechanism at all. This test is designed
to measure that rival directly, not to assume it away.

Distinct from H38 (distinct other types in prior 120 s), H40 (session
phase), H46 (cross-type onset in prior 2 s), H48 (cumulative
session-so-far share of A's type): H54 exposure is the labeled
signature-onset rate over the prior 10 minutes, regardless of type.

## Definitions (frozen)

- Source: S01 OpenWhistle classification-unbalanced `labels.csv` only,
  revision 1026daf811, checksum verified in script. No audio.
- A: labeled signature whistle (7 SW types), finite onset/offset/SNR,
  offset > onset, offset + 2.0 s within recording, max overlap fraction
  with any other signature box < 0.5 (all earlier boxes scanned),
  onset >= 600 s so the full prior-10-minute window is observed.
- Exposure: density = signature onsets in [A onset - 600 s, A onset)
  per minute (count / 10), all types including A's type, excluding A
  itself. Train eligible terciles frozen from train split only:
  high-density exposed = density > train upper tercile;
  low-density comparison = density <= train lower tercile;
  middle tercile is the dose band.
- Outcome: any different signature type onset in
  [A offset + 0.5 s, A offset + 2.0 s].
- Caller/listener: signature types on one hydrophone, not identified
  animals; a hydrophone hearing A does not show any dolphin heard it.
  Missing B is not silence.
- Prediction moment: A offset. Only pre-onset information defines
  exposure and baseline.

## Estimator and verdict rules (frozen)

- Splits: published OpenWhistle splits; train fits tercile cuts and
  baseline; validation+test held out, scored once.
- Baseline: ridge logistic (lambda 1.0) fit on train eligible,
  A-type one-hot + duration, SNR, session progress (phase) and
  progress^2. Density and density proxies (prior counts, gaps,
  session density) are excluded from the primary baseline so the
  exposure is not adjusted away; a density-augmented baseline is a
  named sensitivity, expected to shrink the estimate if the rival
  is real.
- Primary contrast: residualized risk difference (adjusted RD),
  high vs low density, within-session strata, harmonic weights
  n1*n0/(n1+n0). Session strata (not session x type) because density
  is a session-time property and A type is in the baseline; this is
  fixed here before scoring, following the H48 lesson.
- Uncertainty: session and day cluster bootstrap 95% CIs (10,000),
  within-stratum permutation p (20,000), equal-session/day RDs,
  leave-one-session/day/type-out.
- Meaningful effect: adjusted RD >= +0.03.
- Abstain (inconclusive regardless) if primary strata hold <30
  sessions, <100 exposed, <100 comparison, or <20 outcomes.
- Supported: no abstention, adjusted RD >= +0.03, session CI lower
  bound > 0, one-sided permutation p < 0.05, and robustness bundle:
  validation and test both positive; leave-one-session/day all
  positive; dose residuals monotone high > middle and high > low;
  placebo (5,10] s and pre-window [-10,-5) s adjusted RDs below
  primary; any-label placebo below primary; cross-minus-same > 0;
  pair exclusions all positive; B-pool shift raw RDs below primary
  raw RD. Because the annotation rival predicts exactly the
  placebo/pre/any-label elevations, failing those bundle items
  blocks a supported verdict even if the primary clears +0.03.
- Failed: no abstention, adjusted RD <= 0 and session CI upper
  bound < +0.03.
- Otherwise inconclusive.

## Controls (all reported, annotation probes prominent)

Dose bands; continuous density slope within session; latency bins
[0.5,1), [1,1.5), [1.5,2], (2,4], (4,8] s; placebo (5,10] s;
pre-window [-10,-5) s; same-type outcome and cross-minus-same;
any-label placebo and any-label pre-window; B-pool circular shifts
(+30 s, -30 s raw RD); pair exclusions (Nana/Yosefa, Neo/Dana, both,
Nana/Yosefa as A or B); no-overlap and clean-turn subsets;
validation/test split; per-type counts; counterexample strata;
density-augmented and subtype/quadratic baselines; duration/SNR
matched strata; B-identity secondary (bits/B opportunity);
planted-effect calibration; independent plain-loop recount scanning
all boxes for overlap. Script run twice, deterministic apart from
runtime.

## Strongest limitation / next decisive test

Labeled density mixes true vocal activity with annotator coverage;
on these labels the two cannot be fully separated, which is why the
placebo/pre/any-label/shift probes carry the interpretation. Next
decisive test: same frozen exposure on exhaustively detected
continuous audio with localized callers, where density is measured
by a validated detector rather than selective annotation.
No discovery/progress change expected from timing alone.
