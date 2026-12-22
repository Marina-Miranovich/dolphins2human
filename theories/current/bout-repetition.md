---
id: NEW-bout-repetition
title: Bout repetition, does a wild whistle resemble the next whistle more than one a few minutes later?
needs: Bottlenose recordings annotated without gaps for 10 minutes or more, scored with the frozen script and a control that keeps slow drift but breaks the order within a minute.
---
# Bout repetition

**Stage:** [PATTERN](../../README.md#what-can-one-dolphin-tell-another). **Status:** open, inconclusive on DCLDE 2011 because its evaluation files are too short for the planned test.

Bottlenose signature whistles are often produced in bouts of near-identical repeats, a pattern described mainly from recordings of known animals such as Sarasota's ([S04](../../SOURCES.md#s04)). If wild groups recorded on one hydrophone do the same, a whistle should resemble the whistle that follows it within seconds more than whistles from the same recording minutes away. This track is related to [T03 · Copies](copies.md) (similarity between whistle types) and [T01 · Whose whistle?](whose-whistle.md) (a bout of repeats would be one animal's signature).

## The question

In wild bottlenose recordings ([S02](../../SOURCES.md#s02)), is a whistle closer in pitch-free contour shape to the next whistle (starting 0.1 to 10 s after it ends) than to a whistle 60 to 300 s later in the same file, beyond what a circular shift of the shape sequence against the timeline gives?

## Plan

The plan was committed before any scoring: [h3-bout-repetition-plan.md](../../experiments/h3-bout-repetition-plan.md). The script is [h3_bout_repetition.py](../../experiments/h3_bout_repetition.py). Shape distance is DTW on 30-point, mean-subtracted log frequency, plus 0.15 times the absolute log duration ratio. The weight 0.15 was fixed on development bottlenose files as the ratio of the median shape distance to the median log duration ratio over all within-file pairs, a scale match that does not look at near or far pairs.

**Rival explanation.** Slow drift: who is near the hydrophone, their distance, the noise and the group's mix change over minutes, so nearby whistles are similar without any animal repeating itself.

## Result 2026-12-21

**Verdict: inconclusive.** The planned test abstained on every evaluation file. No bottlenose or common dolphin evaluation file reaches the plan's 10 minutes of span (they run 1.7 to 2.7 minutes), so the planned criteria could not be scored. Only one development file (15.2 minutes) qualifies. Relaxed sensitivity analyses, labelled as deviations, lean against the hypothesis but cannot decide it.

### Planned analysis (50 or more whistles and 10 minutes or more)

| Group | Files qualifying | Result |
| --- | ---: | --- |
| Bottlenose evaluation | 0 of 6 | abstain |
| Common evaluation | 0 of 6 | abstain |
| Common development | 0 of 12 | abstain |
| Bottlenose development | 1 of 7 | Qx-Tt-SCI0608-N1-060814-123433: 1,417 whistles, 1,403 with both partners; median near 0.185 vs far 0.186; file median of near minus far -0.003; shift-null percentile 1.00 (the shifted sequences gave near pairs even closer than observed); 122 candidate repeats (8.7% of near pairs, 5% expected if near and far were alike) |

### Deviation A: span rule dropped, everything else as planned

Files with at least 50 whistles of 50 ms or more. Far pairs then exist only for whistles in the first minute of a 2-minute file, and no 2-minute file allows a shift of 60 s for every shape, so the shift null cannot be computed on evaluation.

| Group | Files near closer | Median of file medians (near minus far) | Bootstrap 95% over files | Shift-null percentile | Whistles with both partners | Candidate repeats |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Bottlenose evaluation | 4 of 6 (67%, plan needs 70%) | -0.012 | -0.040 to 0.012 | not computable | 1,242 | 85 (6.8%) |
| Common evaluation | 4 of 6 | -0.021 | -0.031 to 0.020 | not computable | 1,072 | 71 (6.6%) |
| Bottlenose development | 7 of 7 | -0.011 | -0.140 to -0.006 | 0.981 (2 files) | 2,159 | 183 (8.5%) |
| Common development | 9 of 12 | -0.011 | -0.017 to 0.002 | 0.419 (6 files) | 6,424 | 393 (6.1%) |

Per file, bottlenose evaluation (deviation A):

| File | Whistles | Span (min) | With both partners | Near median | Far median | Near minus far | Candidate repeats |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FS480Palmyra070924x03x0002 | 694 | 2.0 | 238 | 0.194 | 0.237 | -0.021 | 14 |
| palmyra072006-060808-001522 | 586 | 2.7 | 280 | 0.188 | 0.235 | -0.042 | 24 |
| palmyra072006-060808-234000 | 387 | 2.0 | 202 | 0.233 | 0.251 | -0.038 | 17 |
| B14h20m06s08jan2011y | 135 | 2.2 | 78 | 0.180 | 0.169 | 0.023 | 6 |
| CC0704-TA15-070406-140350 | 895 | 2.0 | 353 | 0.189 | 0.181 | -0.003 | 16 |
| CC0808-TA12-080820-154920 | 400 | 2.0 | 91 | 0.236 | 0.235 | 0.001 | 8 |

### Deviation B: span rule dropped, far = 30 to 120 s, shifts of at least 30 s

| Group | Files near closer | Median of file medians | Bootstrap 95% | Shift-null percentile |
| --- | ---: | ---: | --- | ---: |
| Bottlenose evaluation | 4 of 6 | -0.009 | -0.017 to 0.019 | 0.080 (4 files) |
| Common evaluation | 4 of 6 | -0.019 | -0.035 to 0.025 | 0.995 (2 files) |
| Bottlenose development | 6 of 7 | -0.010 | -0.039 to -0.003 | 0.718 (5 files) |

Neither deviation meets any of the plan's three criteria on evaluation. Under the plan's refutation rule the deviation A interval includes zero, but the verdict does not rest on a deviation.

### Other numbers

- **Absolute pitch** (no mean subtraction) separates near from far more clearly than shape does: bottlenose evaluation near 0.501 vs far 0.637 (deviation A, median of file medians), common evaluation 0.551 vs 0.614. Similar pitch nearby is what slow drift or one animal staying close would also give.
- **Lag profile** (exploratory, median distance to every later whistle by gap): bottlenose development 0.205 at 0.1 to 10 s, rising to 0.224 at 120 to 300 s; bottlenose evaluation flat, 0.221 at 0.1 to 10 s and 0.219 at 120 to 300 s. A gradual rise is the drift pattern. There is no sharp drop at short gaps.
- **Failed first version, kept for the record.** The first run took the far distance as the mean over every candidate 60 to 300 s later. Distances are right-skewed, so one near draw minus a mean is biased towards "near closer": that version gave 6 of 6 bottlenose evaluation files near closer (median -0.026). The plan names "a whistle", so the script now draws one far whistle per whistle with a fixed seed. Far as the median over every candidate gives 5 of 6 (median -0.014).

### Counterexamples

- **B14h20m06s08jan2011y** (bottlenose, Southern California, 2011): the next whistle is farther than a whistle a minute later, near 0.180 vs far 0.169 (deviation A), and again in deviation B (+0.022).
- **CC0808-TA12-080820-154920** (bottlenose, Southern California): near 0.236 vs far 0.235 (deviation A), +0.016 in deviation B.
- For common dolphins, CC0808-TA26-080826-163000 has near 0.188 vs far 0.166.

### Limits

- **Files too short.** Every evaluation file covers about 2 minutes, so far pairs come from the first minute only and the 60-second shift null cannot be drawn. That is why the verdict is inconclusive and not failed.
- **The planned null does not test drift, or even chance.** A circular shift moves the whole shape sequence against the clock, so neighbouring shapes stay neighbours. It asks whether clock gaps matter beyond order. On the one long file the shifted sequences gave near pairs closer than observed (percentile 1.00), probably because the observed near pairs exclude whistles that overlap or follow within 0.1 s, while shifted ones include them.
- **Drift is not ruled out.** Near closer than far is what both bouts and drift predict. A between-group difference here could also reflect equipment, which differs by site and species in DCLDE.
- **One hydrophone, many animals.** Nothing here says which dolphin made a whistle, so a repeat of a shape is not shown to come from one animal.
- **Annotation choices.** Analysts may split one whistle into parts more than 0.1 s apart, which would count as near-identical near pairs.
- **Small effects.** File-level differences are about 0.01 against distances near 0.2, with one random far whistle per whistle.

### Next test

Find bottlenose recordings annotated without gaps for at least 10 minutes, ideally from several groups. Run the frozen script, and add a control that shuffles shapes within 60-second blocks. That keeps drift and breaks the order inside a bout. Bouts predict that near pairs beat the block shuffle. Drift predicts that they do not.
