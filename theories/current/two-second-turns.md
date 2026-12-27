---
id: T-63
title: Can male sounds predict when a female dolphin turns?
needs: Several receivers and days with timed calls, independently identified callers, relative positions and synchronized movement tracks.
---
# T-63 · Can male sounds predict when a female dolphin turns?

**Exploratory, inconclusive (2026-12-26).** Adding the males' sound
measurements helped predict turns in the shorter encounter and hurt in
the longer one. Giving each encounter equal weight, the sound model's
probability error was **5.2% higher** than the motion model's. The only
test in chronological order was the longer encounter.

[Plan 9e043c3](../../experiments/two-second-turns-plan.md) ·
[Code](../../experiments/two_second_turns.py) ·
[Reproduce](../../experiments/README.md#two-second-turns) ·
[Source S15](../../SOURCES.md#s15)

## What counts as a turn?

[Casoli et al. (2022)](https://doi.org/10.1007/s00265-022-03154-0)
found an association between male call frequency and a female's change
in pointing angle **during the same two seconds**. We asked whether
sound helped predict a large change **in the next two seconds**.
[PR #62](https://github.com/kirylsol/dolphins2human/pull/62) used these
same angles to help forecast how actively she moved.

We counted a change of at least 30° in the direction her body pointed.
We chose that threshold before scoring as a simple definition of a
substantial change. It has no established behavioral meaning. Pitching
up or down counts. The data cannot tell us her swimming path, the exact
moment a turn started or whether she turned toward a male.

The tag recorded one wild female on 11 May 2015 in Sarasota Bay.
The two encounters have 25 and 104 consecutive two-second intervals.
Every interval except the last in each encounter predicts the following
one. There were 7 turns in 24 forecasts in encounter 1 and 36 in 103
in encounter 2. No eligible pairs were skipped. Consecutive forecasts
share observations, so 43 positive intervals could include parts of
the same maneuver.

## Did sound help?

We trained on one whole encounter and predicted the other. Only the
second column of numbers tests training on earlier data and predicting
later data. Each cell is the mean squared difference between forecast
probability and outcome (1 for a turn, 0 otherwise), called the Brier
score. Lower is better.

| Forecast | Test 1, reverse (24) | Test 2, forward (103) | Equal average |
| --- | ---: | ---: | ---: |
| Training turn rate | 0.20994 | **0.23070** | **0.22032** |
| Recent motion | 0.20785 | 0.23693 | 0.22239 |
| Motion and sound availability | 0.20906 | 0.24535 | 0.22720 |
| Motion, availability and sound features | **0.19378** | 0.27423 | 0.23401 |

Sound lowered error by 6.8% in encounter 1 and raised it by 15.7%
in encounter 2. Training on just 24 examples may have made the more
complex forecast unstable. The simple training rate gave the best
average score, though it could never distinguish moments within an encounter.

**New crossings.** We rescored the same predictions after intervals
with less than 30° of change, excluding 42 forecasts during large changes.
There were 4 turns in 18 opportunities in encounter 1 and 16 in 67 in
encounter 2. The motion and full scores were 0.18366 and 0.17632 in
encounter 1, then 0.18514 and 0.21134 in encounter 2. Average error rose
from 0.18440 to 0.19383. This check cannot establish a precise onset.

**Misses and false alarms.** Calling a turn at probability ≥50% gave
the following counts. This decision threshold is separate from the score.

| Forecast | Missed of 7 | False alarms of 17 | Missed of 36 | False alarms of 67 |
| --- | ---: | ---: | ---: | ---: |
| Training rate | 7 | 0 | 36 | 0 |
| Motion | 6 | 0 | 36 | 1 |
| Motion and availability | 6 | 0 | 36 | 2 |
| Full | 6 | 1 | 33 | 1 |

The full model flagged four of the 43 turns and raised two false alarms.
For example, in encounter 2 it gave a turn less than 0.1% probability
at interval 39, where one occurred, and 62% at interval 69, where none
occurred. Intervals are numbered from one within each encounter.

## Checks and limits

- Motion inputs were the just-finished interval's changes in pointing
  angle and roll plus activity (VeDBA). The full model added a measurement
  flag, log centroid frequency, amplitude modulation rate and spectral
  and temporal occupancy. We fitted penalized logistic models using
  training-only scaling and mean replacement as [planned](../../experiments/two-second-turns-plan.md).
- The authors selected male-group calls across call types. We have no
  individual caller labels or evidence of what the female heard.
  Of 129 intervals, 29 lacked measured sound features. Of 127 predictors,
  20/24 and 78/103 had sound measurements. We retained missing intervals
  as unknown. Noise, overlap, orientation and shared events can affect
  the readings. The table cannot verify strictly past-only sensor filtering.
- Keeping missing slots fixed, we shifted the four sound features together
  around each encounter's measured slots and refitted in both directions.
  **117 of 1,560** alignments (7.5%, including the original) did as well
  or better. Uneven time gaps and shared conditions limit this comparison.
  It gives no probability of a causal effect.
- A separate calculation joined rows by encounter and timestamp plus
  two seconds, converted radians to degrees and fitted the same loss with
  SciPy BFGS. It matched event counts, scores to eight decimals and the
  alignment count. Both encounters are now used. This check repeats the
  analysis on the same data.

The plan required a 5% improvement, a win against every comparison in
both encounters and a rank in the best 5% of alignments. None held.
The short encounter improved against motion, so the rule for failure
in both encounters also did not hold. One animal and day cannot settle
whether dolphins respond to these sounds.

**Next test.** Keep the cutoff and time window fixed on new days with
other females. Synchronize motion and video with independently localized
male calls. Track each male's position so we can distinguish turning
toward him, turning away and changing depth. Compare against the female's
recent motion and shared events with whole days and animals held out.
