# Can we forecast avoidance distance for a new female?

2026-12-26 · Exploratory reanalysis of [Bouchard et al., Dataset S1](https://doi.org/10.1073/pnas.2531602123).
I read the published associations, including the reproductive-state by
male consortship finding, 30/34 visible reactions and playback 25. I saw
the dictionary, field types, distinct counts and state/group frequencies.
I have not scored predictions. H28 and H30 concern other populations.
No independent population, raw recordings, new playback or animal contact.

## One prediction

At the first stimulus onset, given the male identity supplied by the
researchers, the focal female's assigned state and historical social
measures, forecast metres moved away in that trial's video-scored reaction
(until return to prior activity). Expect prior history to reduce absolute
error. State might already explain most of the pattern. The state label
may use information from later that year, so this is a retrospective
comparison conditional on that label. Repeat without state.

Use all 34 S1A trials. Two whistle presentations are one trial. Keep
explicit zero avoidance including nonresponse or approach, never fill
missing values. Use recorded distances as observed, including mixed
responses. No censoring flag is available. Stop if required fields are
missing or incompatible. Do not use duration, orientation or any other
response as a predictor.

## Test and rivals

* Hold out all trials of one female plus her entire playback dates from
  training. Predict her trials only. Fit each state separately on the
  other females in that state. With no such training female, abstain and
  report coverage. Train and score with equal total weight per female,
  split evenly among her retained trials. Compare training mean to a
  linear model adding male consortship rate and pair association (SRI),
  both from earlier years. Center and scale each by the training weighted
  mean and population SD. Zero constant columns. Use ridge regression
  with penalty 2 times the sum of squared slopes added to weighted squared
  errors, free intercept. Clip predictions below zero to zero. No tuning.
* Score mean of female mean absolute errors in metres. Report paired
  reduction, each female's errors, per-state totals and each full refit
  dropping one female. Give a descriptive paired 95% percentile interval
  resampling the 17 female losses 10,000 times, seed 1401. Shared training
  sets, males and dates limit inference.
* Permute both history features jointly among trials of each female,
  preserving her stimulus pool. Refit 999 times (seed 1402). Use the
  fraction at least as good, including the observed assignment. Order
  effects can break exchangeability. Check group size added to both
  models, male rate alone, no state, and a stricter split also excluding
  every male used for the test female. Recount scores by a second fit.
* Require full coverage, >=1 m improvement (half a dolphin body length),
  interval lower bound above zero, shuffle tail <=0.05, positive gains
  after each deletion and with group size and male exclusion for a
  candidate. An upper bound below 1 m misses the practical target.
  Otherwise inconclusive, also if any essential check fails. This is
  neither a causal contrast nor a test of recognizing whistle contours.
  No progress check. Report how many sessions, days and identities are
  available, all abstentions and the strongest counterexamples.

Run with Python, NumPy and openpyxl using
`python3 -I experiments/shark_bay_avoidance.py /path/to/pnas.2531602123.sd01.xlsx`.
