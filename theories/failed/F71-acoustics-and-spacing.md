# F71 · Clicking did not predict close swimming on the next trial

[T-71 and recording links](../current/acoustics-and-spacing.md) ·
[Plan febe913](../../experiments/acoustics-and-spacing-plan.md) ·
[Code](../../experiments/acoustics_and_spacing.py) ·
[Commands](../../experiments/README.md#acoustics-and-spacing)

**Exploratory failure on one pair.** Reese and Delta swam close together
in 15 of 179 target trials. Adding each male's previous click activity
made the forecast worse on all eight held-out days. A separate field
test of male pops was inconclusive. Neither experiment establishes what
a dolphin heard or what a sound meant.

## Two tagged males in Florida

[Sørensen and colleagues](../../SOURCES.md#s18) synchronized two DTAG-3
recorders and video during a cooperative button task in 2020. A positive
outcome means that at some point in the trial the dolphins swam within
one body length facing the same direction. The tag measure is each male's
percentage of time spent echolocating. The [methods](../../SOURCES.md#s17)
describe different release delays and five noise treatments. Release
delays are absent from the trial files. The whistle table uses a different
numbering scheme without a verified trial mapping.

We joined 400 individual measurements to 200 video-coded trials by
session, trial, day and treatment. Removing the end of each of 20
sessions and one noise transition in session 18 left 179 adjacent pairs.
There is no fixed time in seconds between trials. At the end of each
trial the baseline uses current close swimming, trial number and noise
treatment. We added the two click percentages or just their mean. For
a separate concurrent check the baseline omits current close swimming
because that is the outcome. That check cannot establish time order.

| Test | Events / trials | Training rate | Baseline | With clicks | Days improved | Timing rank |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Next trial, both males** | 15/179 | 0.08780 | 0.09434 | 0.09659 | 0/8 | 175/200 |
| Next trial, pair mean | 15/179 | 0.08780 | 0.09434 | 0.09550 | 2/8 | 163/200 |
| Same trial, both males | 15/200 | 0.07768 | 0.08166 | 0.08274 | 3/8 | 142/200 |

Lower probability error (Brier score) is better. The primary error
increased by **2.38%**. At a 50% decision threshold, all three models
in each test missed all 15 positive trials and raised no false alarms.
Always predicting no close swimming would get 164/179 right, which
shows why simple accuracy would be misleading.

| Held-out day | Next trial positives | Baseline | With both males |
| --- | ---: | ---: | ---: |
| 1 | 2/27 | 0.06873 | 0.06881 |
| 2 | 1/27 | 0.03702 | 0.03741 |
| 3 | 2/18 | 0.10085 | 0.10656 |
| 4 | 6/27 | 0.20053 | 0.20256 |
| 5 | 1/27 | 0.04499 | 0.04514 |
| 6 | 0/26 | 0.00547 | 0.00630 |
| 7 | 2/9 | 0.19259 | 0.19584 |
| 8 | 1/18 | 0.10457 | 0.11010 |

Dropping any one scored day left the primary gain between −0.00256
and −0.00175. The corresponding ranges were −0.00145 to −0.00077 for
mean clicks and −0.00196 to +0.00013 for concurrent classification.
Rare events, noise, task strategy and changing release delays leave
little basis for generalizing. Clicks can reflect navigation. The result
says nothing direct about a female responding to a male whistle.

## Separate wild test · Does the closest male change?

[King and colleagues](../../SOURCES.md#s19) reported that pop activity
increased **during** changes in the male nearest to the female in
Shark Bay. We asked whether the rate in one observation helped predict
a change in the **next**. The prior result and selected examples were
known before scoring. The article's localization work identifies some
callers, but the five-minute summaries used here are group measurements.

We joined all 194 nearest-male records to group observations using
2017 follow IDs and observation numbers, checking that all four shared
measurements agreed. Only 142 had a next consecutive ID in the same
follow. The other 52 ended a run or a follow. We assume IDs give time
order. There are no exact timestamps to verify the interval. Across
the wider group file there are 625 rows under 26 follow labels, while
the published analysis reports 620 periods and 25 follows. We used
only the matched subset, with no attempt to reconstruct other exclusions.

The baseline uses the current change indicator, group size, activity,
spread and whistle rate. We retained missing spread as a distinct
category. We added pop trains per group member. The broad outcome
includes another male joining the nearest one. A complete switch requires
a new male becoming closer. Each test uses its own current indicator.

| Next record | Changes | Training rate | Baseline | With pops | Follows improved | Timing rank |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Broad change | 53/142 | 0.24823 | 0.25139 | 0.24877 | 9/15 | 92/200 |
| Complete switch | 19/142 | 0.18731 | 0.20390 | 0.20202 | 10/15 | 113/200 |

Adding pops lowered error by 1.04% and 0.92%. Both models lost to the
simple training rate. For broad changes, omitting one scored follow
gave gains between −0.00164 and +0.00490. Removing follow 0062 alone,
which had one eligible pair without a change, reversed the improvement.
The complete-switch range was +0.00052 to +0.00370. At 50%, the broad
baseline missed 36 changes with 16 false alarms, versus 37 and 17
with pops. The strict comparison gave 19 misses and three false alarms
versus 17 and three. Both results are **inconclusive**.

## Checks and scope

We held out one whole day or follow at a time, equally weighting
their mean squared probability errors. The training rate is the fraction
of events in the other units. T-63 logistic models scale predictors
on the training set only. These are retrospective tests. Training can
include later observations, the same two animals across days and
repeated alliances across the 15 follows (11 alliances). Adjacent
predictions share observations. Shared social activity could change
both calling and spacing.

The timing rank counts the observed score and equally good or better
results among 199 refits after circular shifts of the added sounds.
The two males' measurements move together. Shifts stay within runs of
consecutive predictors in a session or follow. Of 36 field runs, 13
are singletons that cannot shift. Only 21 of 142 field predictors
have pops. These checks describe sensitivity to alignment. They are
poor measures of uncertainty across animals.

The plan required at least 5% improvement, a win against the training
rate, wins in a majority of units and a top 5% timing rank. No test met
all conditions. Independent table joins and SciPy fits reproduced all
scores and ranks. A checking script initially split the same-trial
rotations at the noise transition (140/200). Using the full session
as planned gave 142/200. Neither choice changed any observed forecast.
The reproduction command prints every fold and optionally every miss.
