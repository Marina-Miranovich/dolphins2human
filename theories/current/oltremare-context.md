---
id: T-27
title: Behavioral grounding at Oltremare, can a rise in whistling forecast the next training session?
needs: Multiple days with independently logged trainer arrival and animal behavior, matched daytime intervals and enough separate sessions to test a frozen forecast.
---
# T-27 · Do whistles anticipate an activity?

**H30, 2026-12-23. Inconclusive.** Rising whistle counts ranked the
next training start about as well as chance. Across three daytime breaks
the mean rank score was **0.507**, compared with **0.667** for the
recent count alone. The biggest rise missed all three starts. Whistling
increased during two of the three sessions, but it also increased during
breaks. A busy recording is an unreliable guide to what happens next.

[Plan](../../experiments/h30-oltremare-context-plan.md) ·
[Analysis](../../experiments/h30_oltremare.py) ·
[Reproduce](../../experiments/README.md#h30-oltremare-behavioral-context) ·
[Source and credits](../../SOURCES.md#s12)

## What the labels can tell us

[Di Nardo, De Marco and Scaradozzi](https://doi.org/10.17882/109081)
released group recordings for seven bottlenose dolphins at Oltremare
Marine Park in Italy. [Screpanti et al.](https://doi.org/10.1371/journal.pone.0336419)
reported higher vocal activity during structured sessions than at night.
The harder question here is whether the sound changes **before** ordinary
training resumes, using other moments in the same daytime break as controls.

The workbook describes scheduled group activities. A single hydrophone
does not tell us which dolphin called, what another heard, or when an
individual started playing or eating. There is only one play session and
one special feeding session. We cannot test generalization across examples
of either activity. Trainer preparations, noise, changes in distance from
the recorder and the daily routine could all influence the recordings.

## Forecast and misses

The initial plan (`4bc66b6`) fixed the comparison before scoring. No
model was trained. At the end of each eligible five-minute file, count
single-whistle labels (`W`) in the last two files, then subtract the
count in the two files before those. The baseline uses the last two
alone. The target is whether the **next recorded file** starts an
ordinary session (ORD). A file without a workbook activity is unassigned.
It does not establish what dolphins were doing.

For each break, compare the last score with every earlier eligible
score. Give one point for beating an earlier score and half for a tie,
then divide by the number of comparisons. This is within-break AUC,
where 0.5 is chance. Each break counts equally. We know retrospectively
which breaks end in training. This does not estimate the false-alarm
rate of a live system across the full day.

| First ORD file, local recorder time | Eligible scores | Earlier 10 min | Last 10 min | Change | First 10 min of ORD | Change AUC | Count AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nov 20, 12:01:20 | 9 | 76 | 43 | −33 | 10 | 0.00 | 0.75 |
| Nov 20, 14:46:39 | 21 | 4 | 20 | +16 | 53 | 0.90 | 0.85 |
| Nov 21, 09:31:02 | 26 | 15 | 19 | +4 | 97 | 0.62 | 0.40 |

Ten minutes means two files of recorded time. Before the morning restart
the last file began 433 seconds before the next one, leaving about two
minutes unobserved. The biggest rises pointed to files starting at
11:56:19, 13:06:27 and 07:28:36 respectively. At noon **every** earlier
score beat the actual pre-start score. The script lists all false alerts
that tied or beat each pre-start score.

* Moving the final position through every possible rotation in each
  break gives 9 × 21 × 26 = 4,914 alignments. Of those, 2,402 matched
  or beat the observed mean (one-sided p = 0.489). This reference
  assumes exchangeable alignment within each break. The overlapping
  windows are not 56 independent trials.
* Leaving out one break at a time gives 0.760, 0.310 and 0.450.
  Counting multiple-whistle intervals (`MW`) once each, omitting empty
  windows or dropping labels extending past 300 seconds left 0.507
  unchanged. Excluding the irregular morning restart gave 0.450.
* The planned candidate needed mean AUC at least 0.75, improvement over
  the count baseline, all three scores above 0.5 and p at most 0.05.
  The mean barely exceeded the failure boundary of 0.5. The result
  supports neither a useful forecasting rule nor a general conclusion
  that dolphins cannot anticipate training.

## A clock discrepancy matters

We used the archive's 287 timestamped label files and the workbook's
176 activity rows. We matched each row to its nearest file within 150 s,
without reuse. Counts matched the workbook in 169/176 files. One night
row disagreed. Six mismatches occurred in the last ORD session. All
seven of its counts match if assigned **one file later**, compared with
one of seven under nearest time. That alone cannot establish when
training really began.

Moving just that session one file later changes the mean from 0.507 to
0.454 (count baseline 0.636). Moving all three starts one file earlier
or later gives 0.529 or 0.487. These boundary checks deliberately
reinterpret activity times and are not deployable forecasts. We retained
the planned timestamp match. Of five ORD runs, the initial run lacks a
preceding break and another directly follows special feeding.

An independent calculation read spreadsheet XML directly, compared
rational ranks, enumerated the rotations and counted pairs using a
nested loop with exact fractional seconds. It recovered 38/75 for the
rise, 2/3 for recent level, 2,402 qualifying rotations and every observed
timing bin. This checks the calculation on the same observation day.

## Does the half-second peak depend on activity?

The [OpenWhistle continuous test](https://github.com/kirylsol/dolphins2human/pull/26)
counted different predicted types. Here every pair of single whistles
within a file qualifies, including repeats. There are no type identities.
The comparison is about group timing. Each row below uses its own
activity labels. Gaps run from the earlier whistle's end to the later
start. Bins include their lower boundary only.

| Context | Files | W | Overlap | 0–0.5 s | 0.5–1 s | 1–2 s | Shifted 0.5–1 s mean (95% range) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary training | 39 | 719 | 6 | 224 | 92 | 181 | 54.0 (40–69) |
| Play | 9 | 186 | 0 | 112 | 68 | 138 | 33.3 (15–51) |
| Special feeding | 8 | 99 | 0 | 36 | 23 | 32 | 4.7 (1–9) |
| Night | 119 | 321 | 1 | 74 | 50 | 65 | 18.0 (9–30) |
| Other daytime | 87 | 1,222 | 92 | 359 | 296 | 521 | 128.0 (100–159) |

**Short gaps were common in every setting.** The 0.5–1 s count exceeded
the shifted reference in each row but was always lower than the first
half-second. Adding each MW interval once preserved that ordering in all
five rows. The longer 1–2 s bin is twice as wide. This provides no
evidence for a distinct half-second peak here. It cannot explain the
different-type effect in another population.

Within each file we shifted all starts together by a random signed 5–30 s,
wrapping at 300 s, with ends fixed and self matches excluded (999 draws).
The reference preserves the onset rhythm but breaks alignment with ends.
A single caller repeating in bursts could produce an excess. These ranges
describe randomized timing, not uncertainty across days.

We excluded 25 files touching 05:00–07:00 on Nov 21 because the study
reports disturbance. The archive contains 3,214 exact W tags and 233 MW
intervals before exclusions. We did not reinterpret nonstandard tags
such as lowercase `w` or `WW`. We count annotations, not unique animals
or a reconstruction of the paper's whistle total. One empty night file
contributes no pairs. It provides no evidence of silence.

## Accompanying activity, exploratory

After scoring, we compared each ORD run with the same number of immediately
preceding daytime files. Single-whistle counts per five-minute file fell
from 20.56 to 17.33 at noon (9 files each), rose from 6.71 to 26.71
in the afternoon (7 each) and rose from 7.86 to 22.57 the next morning
(7 each). Shifting that last run one file later gives 8.43 to 22.86.
Only three comparisons are available. This describes how the group
sounded during a session and cannot establish a signal of intent.

**Next test.** On separately dated recordings, log the first visible
trainer cue and the first animal action independently. Compare matched
daytime intervals at the same clock time on days with different schedules.
Freeze the rise and level rules before scoring new days. Only then test
whether whistles predict an animal's next action beyond trainer cues.
