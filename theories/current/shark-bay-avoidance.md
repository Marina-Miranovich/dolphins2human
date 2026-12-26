---
id: NEW-shark-bay-avoidance
title: Does social history improve prediction of avoidance distance in response to male signature whistles?
needs: Independent archived playback trials with reproductive state determined before onset, new listeners and male stimuli, and an explicit observation end or censoring flag.
---
# How far will a female move away from a playback?

**Exploratory, inconclusive · 2026-12-26.** On 34 archived trials with
17 females, adding social history reduced mean absolute error from
30.92 to 25.48 m against the planned state-specific mean. However,
211 of 999 shuffles of which male history went with which trial did at
least as well. Our test cannot securely attribute the gain to the
history of the particular male whose whistle played.

[Plan](../../experiments/shark-bay-avoidance-plan.md) ·
[Code](../../experiments/shark_bay_avoidance.py) ·
[Reproduce](../../experiments/README.md#shark-bay-avoidance-distance) ·
[Credits and terms](../../SOURCES.md#s14)

## What the test uses

[Bouchard and colleagues](https://doi.org/10.1073/pnas.2531602123)
reported that females classified as reproductively available responded
more strongly to the recorded signatures of males more often seen
in consortships. We knew this result when designing the test. We ask
whether two historical measures reduce errors for a withheld female.
This reuses the same observations and does not replicate the study.

The trial starts at the first playback. The researchers presented a
signature whistle twice per trial. The male's identity is supplied,
and the listener is the designated focal female. We cannot infer
recognition, who else heard it, or what the sound meant. The outcome
is the observer's estimate of metres moved away during the response.
There is no fixed observation horizon or censoring indicator in the
table. We retain recorded distances without extrapolating through
unobserved periods. All 34 trials have complete inputs. Fifteen
distances were explicitly zero, including four with zero response
duration and five with approach only. One trial included both
approach and avoidance. Its avoidance distance enters unchanged.

The predictors are the male's historical share of observation days
in consortships and the Simple Ratio Index of association for the
female–male pair, from 2001–2023 surveys. Researchers selected males
to vary social histories within each female's pool. The playback
sample is consequently selective. Reproductive state partly depends
on whether a female was consorted that year, so its availability at
playback onset is uncertain. Treat results as conditional on the
published classification.

## Out-of-sample comparisons

Across 18 dates in 2024 there were 34 distinct pairs involving 11
males. No separate session ID is supplied. We held out one female at
a time, removed all her playback dates from training and scored only
her trials. The primary fit used 8–21 training trials from 5–9 other
females of the same state, 7–11 males and 6–14 dates per fold. The
17 folds cover one to three test trials each. In 16 folds training
included observations after the first test date. This tests transfer
to a different female within this archive. It cannot validate a
prospective forecast.

Each female has equal weight in fitting and scoring. Compare a mean
against ridge regression with the two history features. Fit scaling
and slopes inside the fold. The gain is baseline error minus model
error, in metres. A separate augmented least-squares fit rebuilt the
folds and matched both errors per female within 0.00000001 m.

| Comparison | Baseline MAE | Model MAE | Gain |
| --- | ---: | ---: | ---: |
| Primary, state-specific mean | 30.92 | 25.48 | +5.44 |
| Available, 7 females and 12 trials | 52.87 | 39.51 | +13.36 |
| Unavailable, 10 females and 22 trials | 15.55 | 15.66 | −0.11 |
| Group size in both models | 33.30 | 27.88 | +5.42 |
| Add only the male consortship rate | 30.92 | 28.02 | +2.90 |
| Omit reproductive state in both | 31.05 | 33.31 | −2.26 |
| Also exclude all the test female's stimulus males | 32.18 | 28.02 | +4.16 |

The model improved 11/17 female scores. The largest improvement was
36.90 m in fold 10. Fold 16 worsened by 9.85 m. Refitting after dropping
one female at a time gave gains from 1.15 to 7.32 m. A paired bootstrap
of female errors gives a descriptive 95% interval from 0.56 to 11.20 m.
It fixes the fitted predictions and ignores dependence from shared
training data, males and dates. This interval cannot establish transfer
to other populations.

The planned shuffle keeps the two history values together and swaps
them among each female's assigned trials. We refit all models and
compare with the correctly aligned gain. Five females had only one
trial, so their histories could not move. Trial order and context may
also limit exchangeability. The reference tail of 0.212 missed the
planned 0.05 criterion despite the average gain clearing 1 m.

## How much does the baseline matter?

[Post hoc check](../../experiments/shark-bay-mae-sensitivity.md).
After scoring, a reviewer suggested the state-specific weighted lower
median because absolute loss favors a median. We already knew its
approximate result before implementing the check. Against this baseline
the gain shrank to **0.83 m** (26.31 versus 25.48), improving only 5/17
female scores. With the test males also excluded the model lost
**1.74 m** (26.27 versus 28.02). The original verdict stands.

**Next test.** Freeze the median comparison on independent archived
trials and require time-stamped state information available before
playback, explicit tracking completeness, separate days and unseen
males and females. Score all trials including observed zeros. This
analysis changes no discovery or progress check.
