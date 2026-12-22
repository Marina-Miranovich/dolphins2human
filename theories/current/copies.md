---
id: T03
title: Copies, are non-signature whistles copies of another dolphin's signature?
needs: Contour similarity between each non-signature type and each signature type, compared with similarity between signature types, on whistles not used to define the types.
---
# T03 · Copies

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. Tested once on OpenWhistle (H7, 2026-12-21): inconclusive. NSW_1 sits as close to SW_Dana as the copy-index rule asks, but a nearest-neighbour classifier puts only 17% of it with Dana; NSW_2 and NSW_3 are refuted.

Wild bottlenose dolphins sometimes copy another animal's signature whistle, which may work like calling it by name ([S04](../../SOURCES.md#s04)). OpenWhistle has three non-signature types (NSW_1 to NSW_3) beside seven signature types ([S01](../../SOURCES.md#s01)).

## The question

Is any non-signature type a close copy of one dolphin's signature, and if so, does it appear near that dolphin's own whistles more than chance?

## A test that could fail

- **Similarity:** extract a pitch contour per whistle, normalize duration, and compare with dynamic time warping. Fix the method on a development subset first.
- **Comparison:** the similarity distribution between different signature types, and between whistles of the same type.
- **Rival explanation:** the label definitions. If annotators defined NSW types partly by resemblance to a signature, similarity is built in. Check the OpenWhistle annotation notes before claiming anything.
- **Would count against:** no NSW type is closer to one signature than signature types are to each other.

## Result 2026-12-21

**Verdict: inconclusive** under the plan's rules ([h7-copies-plan.md](../../experiments/h7-copies-plan.md), written before any contour was compared; script [h7_copies.py](../../experiments/h7_copies.py)). NSW_1 passes the copy-index half of the support rule but fails the nearest-neighbour half. NSW_2 and NSW_3 are refuted (copy index at or below 0.1). The hypothesis needed one supported type, so it is neither supported nor refuted.

Data: OpenWhistle unbalanced classification ([S01](../../SOURCES.md#s01)), revision 1026daf811, f0 tracks from the export. Everything was chosen on the published train split (145 sessions) and scored once on validation plus test (116 sessions, none shared with train).

### Choices made on train

- **Confidence threshold 0.1**, from session-grouped 1-nearest-neighbour accuracy among the seven signature types: 0.779 at 0.1 (5,218 whistles kept, 120 abstain), 0.774 at 0.3 (4,948, 390), 0.753 at 0.5 (4,458, 880).
- **Nearest signature S\*** (median train DTW distance in semitones, absolute pitch):

| N | Dana | Luna | Nana | Neo | Nikita | Shy | Yosefa | S* |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| NSW_1 | **2.871** | 3.436 | 4.707 | 3.361 | 4.840 | 3.929 | 4.633 | SW_Dana |
| NSW_2 | 4.120 | 4.093 | 4.095 | 4.122 | 4.955 | **4.031** | 4.480 | SW_Shy |
| NSW_3 | **3.818** | 4.072 | 5.873 | 4.766 | 4.761 | 5.117 | 5.858 | SW_Dana |

NSW_2's choice is close to a tie: Shy, Luna and Nana lie within 0.07 semitones of each other.

### Counts

| Type | Train | Train abstained | Held-out | Held-out abstained | Held-out sessions |
| --- | ---: | ---: | ---: | ---: | ---: |
| NSW_1 | 460 | 3 | 198 | 0 | 39 |
| NSW_2 | 19 | 2 | 8 | 1 | 5 |
| NSW_3 | 31 | 2 | 14 | 1 | 7 |
| SW_Dana | 235 | 1 | 100 | 2 | 43 |
| SW_Luna | 2054 | 52 | 880 | 22 | 81 |
| SW_Nana | 365 | 7 | 156 | 5 | 61 |
| SW_Neo | 1567 | 11 | 672 | 19 | 77 |
| SW_Nikita | 622 | 29 | 266 | 23 | 64 |
| SW_Shy | 57 | 2 | 24 | 1 | 16 |
| SW_Yosefa | 438 | 18 | 188 | 22 | 63 |

Abstention means fewer than 8 frames at confidence 0.1 or more. The dataset's own `f0_ok` flag was not used (87 clips flagged; 2 of them pass the 8-frame rule).

### Held-out score (absolute pitch, planned)

| N | S* | d_NS | d_within | d_between | Copy index | 95% session bootstrap | 1-NN share to S* | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| NSW_1 | SW_Dana | 2.661 | 2.020 | 3.646 | **0.606** | 0.467 to 0.756 | **0.17** (of 198) | inconclusive |
| NSW_2 | SW_Shy | 4.423 | 3.590 | 4.290 | -0.189 | -5.419 to 1.306 | 0.00 (of 7) | refuted |
| NSW_3 | SW_Dana | 3.850 | 2.020 | 3.646 | -0.125 | -0.646 to 0.357 | 0.08 (of 13) | refuted |

The plan's support rule needs a copy index of at least 0.5 with a lower bound above 0.2 (NSW_1 meets it) and at least half of held-out N whistles assigned to S\* (NSW_1 does not: 0.17). Distances are mean absolute semitone differences along the DTW path. For NSW_2, 124 of 2,000 bootstrap draws contained no NSW_2 whistle and were dropped.

Where the nearest-neighbour classifier (train signature whistles only) puts held-out non-signature whistles:

| N | Whistles | Dana | Luna | Nana | Neo | Nikita | Shy | Yosefa |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NSW_1 | 198 | 0.17 | 0.52 | 0.01 | 0.23 | 0.05 | 0.00 | 0.03 |
| NSW_2 | 7 | 0.00 | 0.57 | 0.14 | 0.00 | 0.14 | 0.00 | 0.14 |
| NSW_3 | 13 | 0.08 | 0.46 | 0.08 | 0.08 | 0.15 | 0.00 | 0.15 |

For comparison, the same classifier labels 0.742 of 2,192 held-out signature whistles correctly (balanced 0.585), including 0.63 of Dana's own and 0.80 of Luna's.

### Secondary and sensitivity checks (not in the verdict)

| Check | NSW_1 | NSW_2 | NSW_3 |
| --- | --- | --- | --- |
| Shape only (mean removed), S* re-chosen on train | Dana, 0.628 (0.451 to 0.821), 1-NN share 0.14 | Shy, 0.372 (-1.848 to 3.060), 0.00 | Dana, -0.269 (-1.009 to 0.330), 0.15 |
| Copy index from different-session pairs only | 0.607 | -0.192 | -0.131 |
| Leave one held-out session out, range | 0.570 to 0.628 (39 sessions) | -1.025 to 0.132 (5) | -0.274 to -0.069 (7) |
| Timing, exploratory: share with an S* onset within 10 s (null median, share of 1,000 shifts at or above) | 0.045, 9 of 198 (0.000, 0.015) | 0 of 8 | 0 of 14 |

The NSW_1 copy index barely moves when same-session pairs are dropped or when any one session is left out, so no single session drives it. The timing check was planned only for a supported type, so for NSW_1 it is exploratory: 9 whistles in 39 sessions is a small count, and a timing coincidence does not show that a dolphin was addressing Dana.

### Counterexamples

- **NSW_1 is close to Dana on average but not whistle by whistle.** Its median distance to Dana (2.661) lies between Dana's own spread (2.020) and Dana against the other dolphins (3.646), yet 52% of its held-out whistles have their nearest train signature in Luna's whistles and 23% in Neo's; only 17% in Dana's.
- **NSW_3 was nearest to Dana on train (3.818) but on held-out data it is farther from Dana (3.850) than Dana is from the other signatures (3.646).**
- **NSW_2 has no clear nearest signature:** train medians to Shy, Luna and Nana differ by under 0.1 semitones, and on held-out data it is farther from Shy than Shy is from the others.

### Strongest limitation

The two halves of the support rule measure different things, and they disagree for NSW_1. The copy index compares medians, so a type spread between two or three signatures can sit near one of them on average. The 1-NN share asks about single whistles and is pulled toward types with many training examples: Luna has 2,054 train whistles, Dana 235. Neither half can tell a copy of Dana from a whistle type that shares Dana's frequency range and broad shape. Behind that sits the label rival named above: OpenWhistle does not say how annotators defined the non-signature types, so real copies may have been labelled as the signature they copy and would be invisible here.

### Next test

Split NSW_1 by the `whistle_type` subtypes that OpenWhistle already nests inside it, and rerun the frozen test per subtype that has enough held-out whistles, with each subtype's S\* chosen on train. This separates "one subtype copies Dana" from "NSW_1 is a mixture that sits near Dana on average". In parallel, look for the annotators' definition of the non-signature types in the OpenWhistle paper or from its authors.
