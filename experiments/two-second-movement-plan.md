# Can sound improve a two-second movement forecast?

Exploratory plan, 2026-12-26. [Casoli et al., case 1](https://doi.org/10.6084/m9.figshare.14040218.v3)
reports one tagged wild female in two interactions with males on one day.
The [paper](https://doi.org/10.1007/s00265-022-03154-0) reports a negative
association between male sound centroid frequency and **concurrent**
female activity. That result, the data dictionary, input structure,
timestamps, counts and missingness were known before planning. No
forecast scores were examined. Earlier work on the project includes
H30 and the playback study in #61 on other data.

## Prediction and limits

At the end of a two-second interval, predict the female's activity
intensity (VeDBA in g, a measure of dynamic body acceleration) over the
next two seconds. I expect the male group's recent sounds to improve
prediction beyond her current movement. Movement persistence, shared
activity and changes in which sounds can be measured are rivals.
The table cannot attribute each call to a particular male or establish
what the female heard. It pools different call types. No raw signals
are available here to check filter timing, noise or source labels.

Use the v3 workbook, all 25 and 104 consecutive bins (21 and 79 with
sound measurements). Require complete motion and strictly two-second
spacing within each interaction. Stop on checksum, schema, completeness
or timing mismatch. Never bridge interactions. Each last bin supplies a
target only. Train on interaction 1 and forecast 2, then reverse as a
retrospective transfer check. Keep the two results separate and weight
them equally. No tuning. One day and one receiver preclude a day or
animal holdout and any population inference.

## Frozen comparisons

- Primary motion model uses current VeDBA, change in pointing angle and
  change in roll. Compare to motion plus a sound-measured flag and four
  current sound features (natural log centroid Hz, modulation rate,
  spectral and temporal occupancy). Also score motion plus the flag
  alone. Treat missing acoustics as unknown. Fill missing features
  with the training mean among measured inputs. Standardize predictors
  with training means and population standard deviations after filling,
  zero constant columns. Fit ridge with free intercept and penalty
  4 times squared slopes added to summed squared errors. Clip negative
  predictions to zero. Also score a training median and persistence
  (repeat current activity).
- Score mean absolute error (MAE) in g. Average the two fold MAEs, then
  calculate percent reduction against motion alone. Show denominators,
  wins, ties, losses and worst miss per fold, plus errors for measured
  versus missing inputs. Recount with a separate solver and independent
  lag construction. Print individual forecast errors on request.
- As a timing check, rotate the four sound features together among
  measured **input** bins, preserving each interaction's availability
  pattern. Enumerate all pairs of circular offsets, including the
  original alignment, refitting for each. Report the fraction with
  equally low or lower average error (tolerance 1e-12). This is a
  descriptive alignment comparison, not a population p-value. Rotation
  preserves order among measured bins, not elapsed gaps or shared trends.
- Sensitivities only, using the same fitting rule. Leave one whole
  interval between input and target to probe adjacent-bin dependence.
  For comparison with the published association also predict current
  VeDBA from the training mean versus log centroid alone on measured
  rows, and report slope signs. This second task is not a forecast.

Call it a useful lead only if the full model lowers average error by
at least 5% against motion (a practical pilot threshold), beats motion,
flag-only augmentation, persistence and the median in both folds, and
the rotation fraction is at most 0.05. If it fails to beat motion in
both folds individually (neither improves), the specified improvement
prediction fails here. Otherwise report inconclusive. No progress
change. A stronger claim needs new days and animals.

Run with NumPy and openpyxl using
`python3 -I experiments/two_second_movement.py case1.xlsx`.
