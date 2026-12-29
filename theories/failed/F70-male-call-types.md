# F70 · Quacks did not reliably predict fewer turns in the next two seconds

[T-70 and separate playback check](../current/male-call-types.md) ·
[Plan 47da898](../../experiments/male-call-types-plan.md) ·
[Code](../../experiments/male_call_types.py) ·
[Reproduce](../../experiments/README.md#male-call-types)

**Exploratory failure.** One female turned after **5/20** quack-only
intervals (25%) and **3/13** intervals with other identified calls (23%).
The difference was small. The predicted advantage also missed after
accounting for whether she was already turning. Including intervals with
uncertain call timing reversed the direction of the comparison.

## Recovering the call categories

Casoli, Johnson, McHugh, Wells and Tyack studied a female and her calf
with allied males in Sarasota Bay on 11 May 2015. The team attributed
calls to the males collectively by excluding the tagged mother and calf
using sound arrival angles and tag recordings. We cannot tell which male
called or what the female heard. The paper reports a negative quack
coefficient for *simultaneous* change in pointing angle. We tested the
direction of that association **one interval later**. The angle outcomes
were already used in [T-63](../current/two-second-turns.md).

The [workbook](../../SOURCES.md#s15) has no call-type field.
[Figure 3 of the paper](../../SOURCES.md#s16) plots the call categories
for one encounter. We verified the longer encounter by comparing all
77 vertices of its plotted centroid-frequency trace with the corresponding
workbook values (correlation 0.99999961). This verifies which encounter
was plotted. It cannot establish subsecond alignment.

We read the centres of the vector marks from the PDF using the 0 and
200 s ticks on the top axis, rounding to tenths of a second. There were
340 burst, 448 quack, 351 indeterminate, 57 whistle and 115 click-series
marks. They span sound activity and can overlap. They are **not counts
of independent calls**. The authors filtered the numerical acoustic
measurements for quality. Presence of any plotted mark disagreed with
availability of those measurements in 8/104 intervals using start times
and 5/104 using centres. Neither source can be treated as a silence label.

The workbook has 104 two-second intervals. The last supplies only an
outcome. We varied the grid offset from −0.1 to +1.0 s in 0.1 s steps,
including both edge conventions at zero and the centre convention.
Of 103 predictor intervals, 25 changed category composition across
these grids. Of the rest, 17 lacked marks, 16 had only indeterminate
sounds, four had quacks with indeterminate sounds and eight had quacks
mixed with other named sounds. We excluded those 70 and kept 33.

## Which intervals preceded a turn?

A turn means a change of at least 30° in the direction the female's
body pointed, including pitch. It gives no bearing relative to a male.

| Stable predictor composition | Next turns / intervals |
| --- | ---: |
| Quack alone | 5/20 |
| Burst alone | 1/5 |
| Burst and click series | 0/3 |
| Click series alone | 0/1 |
| Whistle and click series | 2/4 |

No stable whistle-only interval qualified. The four whistle mixtures
cannot isolate a whistle effect. Average change in movement intensity
(next minus current VeDBA) was +0.00217 g for quacks and +0.02691 g
for the other intervals combined. This descriptive check has no
independent validation.

## Comparing similar moments

We paired every quack-only interval with every eligible other interval
where the female had the same current turn status. A rule using just
that status would tie each comparison. The quack hypothesis wins when
only the other interval precedes a turn and loses in the reverse case.

| Current interval | Next turns after quacks | After others | Wins | Losses | Ties |
| --- | ---: | ---: | ---: | ---: | ---: |
| Below 30° | 3/14 | 1/9 | 11 | 24 | 91 |
| At least 30° | 2/6 | 2/4 | 8 | 4 | 12 |
| Total | 5/20 | 3/13 | 19 | 28 | 103 |

The score, (wins − losses) / 150, is **−6
percentage points**. It weights each stratum by the number of pairs,
which explains why it differs from the raw rate difference. The 150
comparisons reuse just 33 intervals. One counterexample is the three
turns following quacks from below threshold against eight non-turns
after other sounds, producing 24 of the 28 losses.

Shifting the whole label sequence, including exclusions, relative to
the 103 fixed motion pairs gave **67/103** alignments as good or better,
including the original. This preserves the sequence around a circular
boundary. Bouts, shared events and nonstationary behavior limit its use
as an uncertainty check.

| Planned check | Matched intervals, quack / other | Wins / losses / ties | Score in percentage points |
| --- | ---: | ---: | ---: |
| Stable, burst alone as comparator | 14 / 5 | 11 / 12 / 47 | −1.43 |
| Stable, one intervening interval | 20 / 13 | 36 / 30 / 84 | +4.00 |
| Start convention only | 25 / 18 | 63 / 39 / 138 | +10.00 |
| Centre convention only | 25 / 19 | 64 / 52 / 144 | +4.62 |

The primary score was nonpositive with at least five matched intervals
per arm. It fails the recorded prediction. The sensitivity checks cannot
replace it. Timing uncertainty affects which observations qualify, and
using agreement across grids is a retrospective filter. Sensor processing
may also use adjacent samples. Recent turn status alone cannot control
for evolving activity, group position or sound detectability.

A separate extraction with pdfplumber and explicit pair enumeration
reproduced the counts, scores and rotation rank. Nothing was fitted or
tuned. One encounter, one receiver and one day cannot establish a
general effect or its absence. Both studies concern existing records.
