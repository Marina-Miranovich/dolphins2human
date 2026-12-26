# Can male sounds predict a large change in body direction?

**Exploratory.** [Casoli et al., case 1 v3](https://doi.org/10.6084/m9.figshare.14040218.v3)
(S15) covers one tagged female, two encounters with allied males and one day.
[PR #62](https://github.com/kirylsol/dolphins2human/pull/62) already used
these angles as inputs to predict activity. We know the workbook, sound
coverage, activity results and the [published](https://doi.org/10.1007/s00265-022-03154-0)
same-interval association with centroid frequency. This plan precedes
counting threshold crossings and scoring turn forecasts. No untouched day exists.

- **Target.** At the end of each two-second interval predict whether absolute
  change in the female's pointing angle in the next interval reaches π/6
  radians (30°, a round cutoff for a substantial reorientation, with no
  assumed biological boundary). This includes pitch. Neither swimming path
  nor direction relative to a male is known. Also score the same forecasts
  restricted to current changes below 30° to isolate new crossings.
- **Opportunities.** Use all adjacent pairs inside each encounter, never
  joining across them (24 and 103). Reject a changed archive or time gap.
  Train on 1, test 2, then reverse as a retrospective check. With fewer
  than three events or three non-events in either test encounter, call the
  result inconclusive. Abstain from fitting a one-class training set.
- **Rivals.** Compare the training event rate, current motion (pointing
  change, roll change and VeDBA), motion plus a sound-measurement flag,
  and the latter plus log centroid frequency, amplitude modulation rate
  and spectral and temporal occupancy. Use only current-bin inputs.
  Male-group calls are selected by the authors. A missing measurement
  cannot establish silence. Shared activity, noise and tag orientation
  could affect both motion and recorded sound. Filter timing is unverified.
- **Model.** Logistic regression with summed negative log likelihood
  plus 2 times the sum of squared slopes, free intercept. Fill missing
  values with training means then standardize by training population SD,
  ignoring constant columns. No tuning. Compare mean squared probability
  error (Brier score, lower wins), averaging the two encounter scores
  equally. Report event counts, false alarms and misses at probability
  ≥0.5 and list individual errors. The thresholded counts are descriptive.
- **Timing.** Rotate the four measured sound columns together among
  observed predictor slots independently within each encounter. Keep
  missing positions fixed. Refit and count alignments (including unshifted)
  with equal or better full score within 1e-12. This tests alignment
  descriptively. Uneven gaps and shared day preclude a population test.
- **Decision.** Expect sound to lower average error by at least 5% versus
  motion, beat all three comparisons in each encounter and rank in the
  best 5% of alignments. Retire this prediction if it fails to improve
  on motion in either direction (both scores equal or worse), subject to
  the count rule. Otherwise mixed evidence is inconclusive. The new-crossing
  check cannot rescue the primary prediction. Verify counts and scores
  independently before reporting. Repeat on new days and animals with
  synchronized bearings, verified callers and past-only inputs.

Run `python3 -I experiments/two_second_turns.py /path/to/case1.xlsx --details`
on Figshare file 26488034 with NumPy 2.2.6 and openpyxl 3.1.5.
