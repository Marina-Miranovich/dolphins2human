# F62 · Male sounds did not improve the next two seconds of movement prediction

[Track T-62](../current/two-second-movement.md) ·
[Plan 0622c5d](../../experiments/two-second-movement-plan.md) ·
[Code](../../experiments/two_second_movement.py) ·
[Reproduce](../../experiments/README.md#two-second-movement)

**Exploratory, failed in this sample.** In both encounters, the best
forecast was to predict the same level of activity for the next two
seconds as for the last two. Adding male sound features increased the movement
model's average error by 29.1% when the two encounters counted equally.
Most of the difference came from predicting the longer, later encounter.

## What was predicted

[Casoli et al. (2022)](https://doi.org/10.1007/s00265-022-03154-0)
measured one wild female during two interactions with males on the same
day. Their [public table](../../SOURCES.md#s15) contains 25 and 104
two-second bins. The target is the female's intensity of movement in the
**following** bin, measured by dynamic body acceleration (VeDBA, in units
of gravity, g). It does not tell us which direction she swam or why.

Each encounter's last bin only served as a target. The 127 predictions
kept the encounters separate. Training on the first and predicting the
second is chronological. Reversing them checks whether the pattern
travels the other way on the same data. There is no independent test
day or second receiver. Adjacent predictions share measurements.

## Average absolute error in g

Lower is better. Each test column scores the same targets for all models.

| Prediction | Train 1, test 2 (103) | Train 2, test 1 (24) | Equal encounter average |
| --- | ---: | ---: | ---: |
| Training median | 0.09812 | 0.07788 | 0.08800 |
| Carry current activity forward | **0.07625** | **0.05155** | **0.06390** |
| Current activity, pointing change and roll change | 0.08208 | 0.05692 | 0.06950 |
| Movement plus whether sound could be measured | 0.08425 | 0.05647 | 0.07036 |
| Movement, measurement flag and four acoustic features | 0.12239 | 0.05703 | 0.08971 |

The sound features were log centroid frequency, amplitude modulation rate,
spectral occupancy and temporal occupancy. They describe calls from the
male group across call types. Each ridge model used a penalty of 4, a free
intercept, training-only scaling and nonnegative predictions. The sound
features were missing together in 29 bins. We retained them with a flag
and filled the unknown features from training means. Noise and overlapping
calls can affect which sounds are measured. An unavailable value cannot
tell us that the animals were silent.

| Test encounter | Inputs with measured sound | Motion → full error | Inputs without measurements | Motion → full error |
| --- | ---: | ---: | ---: | ---: |
| 2 | 78 | 0.08163 → 0.13029 | 25 | 0.08348 → 0.09775 |
| 1 | 20 | 0.05018 → 0.05057 | 4 | 0.09063 → 0.08933 |

**Counterexamples.** On encounter 1 the full model won 15 of 24 individual
comparisons with movement alone. Its larger misses erased that advantage,
leaving a near tie in average error. On encounter 2 it won only 27 of
103. There were no ties. The largest full-model errors were 0.13580 g
at bin 25 of encounter 1 and 0.40741 g at bin 9 of encounter 2.

## Stress tests

- **Timing.** Rotate the four features together among the bins with
  measurable sound, separately by encounter. Hold motion and the missing
  positions fixed. Of 20 × 78 = 1,560 alignments including the original,
  1,328 (85.1%) matched or beat the observed full-model error after
  refitting. This comparison preserves order among measured bins but
  changes the elapsed gaps between them. It is descriptive. The alignments
  are dependent and do not supply 1,560 independent observations.
- **Skip one bin.** When forecasting movement two to four seconds after
  the input ended, the full model's error rose from 0.12561 to 0.12898 g
  relative to motion on encounter 2 (102 targets) and fell from 0.07294 to
  0.06606 g on encounter 1 (23 targets). Its 1.77% average improvement
  missed the planned 5% scale and it still lost to carrying activity forward
  on average. This sensitivity does not change the primary verdict.
- **Same interval.** The published analysis associated lower centroid
  frequencies with greater activity during the same interval. Our simpler
  single-feature comparison also fit negative slopes in both encounters
  (−0.00026 and −0.02547 g per training standard deviation, 21 and 79
  measured bins). Compared with a training mean, test error went from
  0.08799 to 0.08740 g on encounter 2 and 0.08182 to 0.05462 g on
  encounter 1. This uses simultaneous measurements. It does not reproduce
  the paper's statistical model or show that sound predicts later activity.

## Limits and verification

The frozen prediction failed because neither encounter's mean error
improved over motion alone. The model trained on the first encounter
had only 24 examples. Model instability, shared activity and recording
quality remain plausible explanations. Two encounters cannot support a
population interval. The source provides processed features, so we cannot
audit whether filtering across bin boundaries would permit real-time use.
We cannot identify the male responsible for each sound or establish
whether a particular call caused a response. No discovery or progress
check changed.

A separate timestamp-based pairing and augmented least-squares solution
verified predictions to 1e-12 g. The initial NumPy matrix products printed
arithmetic warnings on macOS. Replacing those products with explicit
sums left the printed scores and counts unchanged. Running with warnings
treated as errors and `--verify` checked every rotated score using the
second solver. No thresholds or features changed after scoring.
