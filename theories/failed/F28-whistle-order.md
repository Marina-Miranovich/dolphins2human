# F28 · Adding direction did not improve the next whistle forecast

[T02](../current/whistle-replies.md) · [Plan](../../experiments/h28-whistle-order-plan.md)
(`312a39c`) · [Code](../../experiments/h28_whistle_order.py) ·
[Run instructions](../../experiments/README.md#h28-whistle-order) · 2026-12-23

**The model that knew which types often occurred together got 73 of 111
next labels right. Giving it separate preferences for each direction got
71 right.** The planned probability score also showed no useful improvement.
This rules against this particular forecasting rule on these labels. It leaves
open whether dolphins answer one another.

## A name on a spectrogram can be misleading

In the Eilat recordings [Mustun et al., OpenWhistle](../../SOURCES.md#s01)
identify five animals present during the study. Their
[Figures 1B and 5B](https://sumbre-lab.github.io/assets/papers/openwhistle-paper.pdf?v=20261113#page=15)
show Dana and Shy as former group members. [H5](../current/whose-whistle.md)
already flagged this limitation. A Neo-type whistle followed by a Dana-type
whistle cannot be evidence of Dana answering Neo. We do not know who
made either sound. Likewise, the 2021–24 absence of Dana-*type* detections
in H14 does not date an animal's departure.

We reproduced [H6](../current/whistle-replies.md#result-2026-12-21) exactly,
keeping all its seven-type probabilities and overlapping pairs. The score
compares the probability assigned to the observed label with the session
baseline. A gain of one bit means double the probability. Negative contributions
explain how two subsets can together account for more than the total.

| Mutually exclusive part of H6 test | Pairs | Overlaps | Total bits | Bits per pair |
| --- | ---: | ---: | ---: | ---: |
| Either endpoint Dana or Shy | 39 | 6 | +24.65 | +0.632 |
| Nana and Yosefa in either order | 12 | 4 | +21.73 | +1.811 |
| All remaining pairs | 66 | 16 | −13.66 | −0.207 |
| **All 38 contributing sessions** | **117** | **26** | **+32.71** | **+0.280** |

Even among the 50 nonoverlapping remaining pairs the original score was
−7.92 bits in total. This is an exploratory breakdown of the old model.
It does not estimate how a model trained on fewer types would perform.
[H9](../current/signature-anatomy.md) found 13 swaps in 60 blind readings
of Nana and Yosefa. That motivates a sensitivity check, without assuming
any specific label is wrong.

## A stricter question

At the end of a whistle, suppose we know the next labeled signature will
be a different type starting within two seconds. Can we predict which one?
We only score cases where both endpoints are among Luna, Nana, Neo, Nikita
and Yosefa. We never skip over another signature to create a pair.
The target is conditional on the next label qualifying. There is no
prediction of whether a reply will occur.

All models have the four other types to choose from. **H** knows each
candidate's usual frequency and its past activity within the session.
**S** also learns how often that type pairs with the current one, using
the same coefficient in either direction. **D** can further favor one
order over the other. Candidate frequency can already make conditional
probabilities unequal in S. The new test asks whether additional directional
preferences improve forecasts.

The [plan](../../experiments/h28-whistle-order-plan.md) fixed the models,
threshold and comparisons before this calculation. H6 and other work had
already used these recordings. We kept the published splits, trained on
train only and excluded each scoring date from its fit (273 to 298 training
pairs left). No day contributed to its own fitted model. These are
held-out predictions within an exploratory reanalysis of one pod.

| Split | Signature labels | Sessions / days | Last | Gap >2 s | Repeat | Overlap | Past name | Eligible | Active sessions / days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 5,338 | 145 / 59 | 145 | 2,730 | 1,906 | 120 | 139 | 298 | 98 / 48 |
| Validation | 1,143 | 54 / 40 | 54 | 647 | 334 | 25 | 30 | 53 | 22 / 20 |
| Test | 1,143 | 62 / 44 | 62 | 616 | 348 | 26 | 33 | 58 | 30 / 25 |

We dropped 730 non-signatures first. The five exclusion columns then
apply from left to right. Calendar dates can appear in several splits.
The 111 evaluation pairs span 52 sessions on 40 distinct days.

## Decision

| Contrast | Pairs | Gain in bits per pair | 95% day bootstrap |
| --- | ---: | ---: | ---: |
| S over H | 111 | +0.0766 | −0.0388 to +0.2002 |
| **D over S, primary** | **111** | **−0.0003** | **−0.0346 to +0.0370** |
| D over S, validation | 53 | −0.0175 | −0.0670 to +0.0395 |
| D over S, test | 58 | +0.0154 | −0.0391 to +0.0661 |
| D over S, Nana and Yosefa pooled and refit | 93 | −0.0065 | −0.0192 to +0.0041 |
| D over S, forward minus reverse on matching pairs | 106 | +0.0538 | −0.0202 to +0.1336 |

**Failed by the planned rule.** The primary upper bound was below the
+0.05 bits minimum. Intervals use 10,000 whole-day resamples of fixed
predictions, weighted by pair count. They omit uncertainty from refitting
and do not cover generalization to other groups. H, S and D respectively
missed 49, 38 and 40 times. After pooling, the models got 57, 62 and 62
of 93 right, with S gaining only +0.0037 bits over H (−0.0594 to +0.0755).
Pooling changes the task, so compare gains within each version.

* The primary gain was positive on 20/40 days and 28/52 sessions. Leaving
  out each day gave −0.0093 to +0.0075 bits. Removing the largest session
  (9 pairs, `Exp_09_Feb_2020_1345pm`) gave +0.0058.
* In `Exp_13_Jan_2020_1045am`, Nana was followed by Luna. H picked Luna,
  S and D picked Yosefa and D lost 0.863 bits against S. In
  `Exp_07_Jan_2020_0945am`, D gained 0.892 bits across three cases.
* When time ran backwards, five pairs lost adjacency. On the 106 shared
  pairs D gained +0.0004 forward and −0.0534 backwards. The difference
  is mostly a reverse loss. Its interval includes zero.
* Gains in 2019 (42 pairs) and 2020 (69) were −0.0205 and +0.0119.
  The labels cannot separate changes in noise, recorder conditions,
  shared activity and selection of clear whistles. Unlabeled gaps can
  hide intervening events. No hydrophone observation establishes hearing.

A second implementation used CSV rows, direct H6 counts and a Newton
solver independent of the main optimizer. Counts, H6 totals and both
forward model contrasts with and without pooling agreed to five decimals.
This checks computation on the same recordings. The first date parser
stopped on a nonstandard session name before scoring. The corrected
version uses H5's date for that session. No thresholds changed.

**Next test.** Freeze these comparisons on continuous recordings with
independently localized callers. Require overlap detection, score who
actually responds and separate changes of whistle type by the same
animal from changes of caller. Keep the former members' signatures as
a check on false caller assignments.
