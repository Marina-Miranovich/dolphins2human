# H66 could not separate individual whistles in wild recordings

**Failed transfer, 2026-12-28.** Keep automatic labels out of reply
analyses. The detector often stayed positive across many whistles and
during relatively quiet audio. A detector can do well on handpicked
half-second examples and still be poor at counting events.

[Plan](h66-transfer-plan.md) · [Scorer](h66_transfer.py) ·
[Commands](README.md#independent-h66-transfer-check) ·
[Session audit](h66_session_audit.py)

## Independent recordings

We trained on Mustun et al.'s [S01 OpenWhistle](../SOURCES.md#s01)
bottlenose recordings. We tested on Lehnhoff et al.'s
[S21 DOLPHINFREE](../SOURCES.md#s21), wild short-beaked common dolphins
recorded with an icListen hydrophone. The [data paper, sections 3.3
and 4.2](https://essd.copernicus.org/articles/17/4495/2025/) describes
semi-automatic contour extraction and human verification. Those labels
were prepared independently of H66. They may miss whistles. They do
not supply signature identities or two independently blinded reviews.

The plan was committed at `0d99640` after inspecting S21 metadata and
before inference. We selected by the hash of each file name within the
three declared strata. No threshold was tuned on S21. All 125 recordings
passed archive member CRC checks. One decoded to 36.3384 s, so we kept
only its complete windows, as documented in `031c4fd` before scoring.
The total was **7,476.3384 s** across 14 days, with 45 minutes containing
overlaps, 34 minutes 36 seconds containing isolated contours only and
45 minutes with no reference contours. We clipped two reference endpoints
to the file boundaries. No recordings or references were excluded from
the selection. Two or more contours coincided for 184.59 s in total.

### Results against the reference contours

| Measure | H66 | Same predictions shifted by 120 hops | Target |
| --- | ---: | ---: | ---: |
| One-to-one event recall | 167/2,062 (8.10%) | 163/2,062 (7.90%) | 90% |
| Recall on simultaneous contours | 35/1,109 (3.16%) | 43/1,109 (3.88%) | 80% |
| Matched alerts | 167/334 (50.0%) | 163/343 (47.52%) | 90% |
| Mean absolute onset error on matches | 4,142 ms | 4,266 ms | 50 ms |
| Merged alerts in 45 minutes without reference contours | 91 | 96 | — |

The 45 files containing overlaps had 126 matches among 1,882 contours
(6.70%), including non-overlapping events in those files. The quiet
comparison uses the lowest 1,800 complete, non-overlapping seconds by
3–20 kHz RMS across all 45 files with no reference contours. H66 called
**1,228/1,800 (68.22%)** positive. These seconds need not be consecutive. This measures activity
in relatively quiet periods. Without exhaustive negative labels it cannot establish
a false-positive rate.

H66 marked 23,985 of 29,530 sliding windows positive. Merging touching
windows as planned covered 6,419.75 s with just 334 alerts. Of these, 89
lasted at least 30 s. Even perfect placement of 334 alerts could match
at most 16.2% of the contours. On July 12, 2020, the 13:57 recording
had 114 contours and seven alerts. The one-to-one rule allowed any
positive intersection, making timing requirements generous. A separate
recount split positive indices at gaps over four hops and matched
the earliest-ending available reference first. Both event totals
agreed for every recording and both conditions.

The 30 s rotation wraps within each file's sequence of complete windows.
It keeps the number of positive decisions and can split a run at the
boundary. It controls for recording activity. It cannot separate effects
of species, equipment, noise, incomplete annotations and window length.
The 250 ms hop also limits onset resolution.

### Sensitivity to recording day

| Day | Files | Contours | Matched | Shifted matches | Alerts |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2020-07-11 | 4 | 3 | 2 | 2 | 13 |
| 2020-07-12 | 14 | 758 | 49 | 48 | 74 |
| 2020-07-13 | 21 | 353 | 26 | 20 | 48 |
| 2020-07-14 | 5 | 15 | 4 | 4 | 27 |
| 2020-07-16 | 8 | 292 | 46 | 46 | 56 |
| 2020-07-17 | 6 | 9 | 3 | 2 | 7 |
| 2020-07-18 | 5 | 3 | 2 | 1 | 10 |
| 2021-07-09 | 15 | 207 | 13 | 17 | 33 |
| 2021-07-11 | 1 | 0 | 0 | 0 | 2 |
| 2021-07-18 | 2 | 0 | 0 | 0 | 9 |
| 2022-07-16 | 24 | 59 | 6 | 6 | 24 |
| 2022-07-17 | 14 | 307 | 12 | 13 | 23 |
| 2022-07-18 | 5 | 56 | 4 | 4 | 7 |
| 2022-07-21 | 1 | 0 | 0 | 0 | 1 |

Leaving out one day at a time gave 6.84%–9.05% recall. Removing the
largest day by contour count (July 12, 2020) left 118/1,304 matches
against 115 shifted. Removing July 13 reversed the small lead to
141/1,709 against 143 shifted. This fails the planned consistency
check. The day range describes sensitivity, not a confidence interval.
The deliberately stratified sample cannot estimate population prevalence.

## Why the original pilot appeared stronger

We reproduced the primary seed-zero top-four model without oversampling
using fresh S01 features and the original supervised training sets. The
published classification and detection splits are each grouped by session,
but the two tasks assign some of the same sessions to different splits.
We joined the pinned detection manifest by filename and checked both
training sets before recounting the held-out examples. A detection
filename identifies a window. The session is in the manifest. In the
classification task alone, 51 days were shared between training and
evaluation, although no session was shared. Across tasks, 1,107 of
1,680 evaluation windows and 1,659 of 2,506 evaluation clips came
from sessions used to train the other task.

| Evaluation subset | Whistles found | Noise windows flagged | Correct types |
| --- | ---: | ---: | ---: |
| Published validation and test | 815/840 | 5/840 | 2,055/2,506 |
| Sessions absent from both training sets | 223/230 | 2/343 | 711/847 |
| Days absent from both training sets | 8/8 | 0/17 | 49/63 |

Only 25 detection windows were on entirely new days. The extra exclusions
are exploratory and address supervised training only. Ten-type macro
recall was 64.23% across published held-out clips and 62.98% after
session exclusions. Training-set SNR cuts gave accuracy 76.29%, 81.98%
and 88.56% on 890, 838 and 778 clips respectively. These scores apply
to isolated examples. On 86 separate segments of the 909.2 s S01
shard slice, the same 2,885 positive windows out of 3,345 yielded
122 alerts (483.1/h) with segment boundaries respected. Ignoring the
boundaries would give 45 alerts. The shard supplies no reference events.

A fresh end-to-end replay using the revised training script reproduced
all 68 saved weight tensors, the 2,506 type-probability vectors and
1,680 curated-window scores exactly on this machine. Running the revised
head on the same 125 external recordings reproduced all 29,530 window
probabilities and both sets of event assignments. This checks the
implementation on the same recordings. The transfer evidence comes from
using S21 after fitting only on S01.

The next test should separate the effect of the merger from classification.
Use new development audio to split long positive runs into candidate
events, test a shorter hop and a background-only control, then freeze the
rule. Reserve untouched S01 stretches for the [H60 protocol](h60-detector-labeling-plan.md),
including two blind annotators and adjudication. This transfer failure
does not measure performance on that target population. No caller,
listener, response or meaning can be assigned from this check.
