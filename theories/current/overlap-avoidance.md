---
id: NEW-overlap-avoidance
title: Overlap avoidance, do wild bottlenose whistles avoid starting while another whistle sounds?
needs: A between-caller overlap test that keeps each caller's own bout timing, on data with caller labels or localized sources, since a hydrophone-level jitter null cannot separate turn-taking from bout clustering and one animal's own spacing.
---
# Overlap avoidance (NEW, precursor to T02)

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another), precursor. **Status:** open. Tested on DCLDE 2011 bottlenose evaluation files (2026-12-21): inconclusive, with no avoidance at the hydrophone level. Replicated on the OpenWhistle test split (2026-12-22): inconclusive, with pooled avoidance at ±5 s that fails the per-session rule and flips to excess overlap at ±20 s.

## The question

If dolphins in a group take turns, a whistle should rarely start while another whistle is still sounding, less often than chance timing at the same local rate would give. This is a cheap first check before [T02](whistle-replies.md): it needs only onset and end times, not caller labels.

Plan, written and committed before any timing statistic was computed: [h4-overlap-avoidance-plan.md](../../experiments/h4-overlap-avoidance-plan.md). Script: [h4_overlap_avoidance.py](../../experiments/h4_overlap_avoidance.py). Data: DCLDE 2011 contours ([S02](../../SOURCES.md#s02)), 2011 and 2025 annotation sets.

## Result 2026-12-21

**Verdict: inconclusive.** On the six evaluation bottlenose files, 66.39% of whistle onsets fell inside another whistle, against a ±5 s onset-jitter null median of 66.48% (2.5th percentile 65.03%; 44.3% of null replicates were lower). Only 2 of 6 files were below their null median (the rule needed 4). The support rule failed. The refutation rule (pooled observed at or above the null median) missed by 0.09 percentage points, so by the plan's wording this is inconclusive. In plain terms: at the hydrophone level, bottlenose whistles overlap about as often as jittered timing predicts.

Unit: a whistle onset after clean-up. Files are the unit of uncertainty. Each null keeps every whistle's duration and redraws its onset uniformly within ±J s inside the file bounds; 1,000 replicates per file.

### Clean-up

Harmonic merges removed 1,512 and fragment merges removed 330 of 3,975 evaluation contours, leaving 2,133 whistles (development: 981 and 156 of 3,208, leaving 2,071). The harmonic share is large because the annotators traced many 2nd and 3rd harmonics (in one file, 366 of 512 contours).

### Per file, evaluation, ±5 s

| File | Whistles | Observed % | Null median % | Null 2.5th % | Percentile below |
| --- | ---: | ---: | ---: | ---: | ---: |
| palmyra/FS480Palmyra070924x03x0002 | 378 | 79.1 | 72.8 | 69.3 | 100.0 |
| palmyra/palmyra072006-060808-001522 | 469 | 57.8 | 62.3 | 58.8 | 0.4 |
| palmyra/palmyra072006-060808-234000 | 267 | 47.6 | 56.9 | 52.4 | 0.0 |
| socal/B14h20m06s08jan2011y | 100 | 33.0 | 26.0 | 19.0 | 97.1 |
| socal/CC0704-TA15-070406-140350 | 779 | 79.8 | 78.3 | 76.1 | 92.1 |
| socal/CC0808-TA12-080820-154920 | 140 | 45.7 | 45.7 | 39.3 | 45.7 |
| **pooled** | 2133 | 66.4 | 66.5 | 65.0 | 44.3 |

Sensitivity (pooled): ±2 s gives 66.4% against 67.5% (4.5th percentile, 3 of 6 files below median, rule not met); ±20 s gives 66.4% against 65.5% (86.4th percentile, which meets the refutation rule). Merging fragments that overlap by up to 30 ms (not the planned rule) gives 65.1% against 66.1% (7.1st percentile, 3 of 6). Leaving one file out moves the pooled percentile between 3.0 and 93.7, so no single direction survives the removal of one file.

### Density split (annotation check)

Top quarter of local rate (other onsets within ±5 s) in each file, where crossing contours are hardest to trace, against the rest, pooled:

| Stretch | Whistles | Observed % | Null median % | Percentile below |
| --- | ---: | ---: | ---: | ---: |
| high density | 572 | 77.4 | 75.2 | 92.5 |
| rest | 1561 | 62.3 | 63.3 | 14.4 |

The annotation-bias rival predicts avoidance concentrated where tracing is hardest. That is not what happens: dense stretches show more overlap than the null. The two files with clear avoidance show it in both strata. Dense stretches are also where bout clustering below 5 s is strongest, which raises observed overlap above a ±5 s jitter null.

### 2011 against 2025 annotations (development, 8 files with whistles in both)

| Version | Whistles | Observed % | Null median % | Percentile below |
| --- | ---: | ---: | ---: | ---: |
| 2011 | 1867 | 45.2 | 43.8 | 95.3 |
| 2025 | 2232 | 44.6 | 46.0 | 3.8 |

Re-annotation added whistles and moved the development result from excess overlap (95th percentile) to apparent avoidance (4th percentile), mostly through one file (Qx-Tt-SCI0608-N1-060814-123433: 100th to 61st percentile). Of the 2025 whistles, the 823 with no 2011 counterpart started inside another whistle more often (47.4%) than the 1,409 with one (42.9%), which fits annotators in 2011 missing some overlapped contours. The matching is rough (447 of 1,867 2011 whistles have no 2025 counterpart under it). The lesson is that annotation choices move this statistic by about as much as any effect we could hope to see.

### Comparison: common dolphins (Delphinus), not part of the verdict

Evaluation common dolphins overlap more than the null: 56.0% against 49.6% (100th percentile), 0 of 6 files below median; development 68.4% against 63.6%. Different equipment and group sizes, so this is no species difference, but it shows the method can detect a departure from the null and that the departure seen in large groups is excess overlap, not avoidance.

### Counterexamples

The only avoidance is in the two palmyra072006 files, recorded on the same deployment about 23 hours apart (0.4th and 0.0th percentile). FS480Palmyra070924 and B14h20m06s08jan2011y show clear excess overlap (100th and 97th percentile). In development, palmyra092007FS192-070924-205305 shows avoidance (0.0th percentile) and Qx-Tt-SCI0608-N1-060814-123433 excess overlap (100th, 2011 annotations).

### Which way each bias pushes

- **Bout clustering below the jitter scale** pushes the null overlap down relative to real data, so it works against finding avoidance. The trend across jitters (4.5th percentile at ±2 s, 44th at ±5 s, 86th at ±20 s) and the excess overlap in dense stretches and in common dolphins fit this. Modest avoidance could be hidden by it.
- **Annotators missing overlapped or crossing contours** removes real overlaps and pushes toward false avoidance. The 2025 additions overlap slightly more than retained whistles, so this bias exists, but the density split does not show avoidance concentrated in dense stretches.
- **Harmonic merges that join two animals whose whistles sit near a 2:1 or 3:1 ratio** remove real overlaps and push toward false avoidance.
- **Overlapping fragments left unmerged** add spurious overlaps and push against avoidance (merging them moved the pooled percentile from 44 to 7).
- **One animal does not overlap its own whistles**, and signature whistles come in loops with short gaps. Jitter breaks that spacing, so self-spacing alone pushes toward avoidance without any turn-taking between dolphins.
- **Several groups on one hydrophone** add independent streams and pull the result toward the null.
- **File bounds** are the annotated span (about 120 s per evaluation file, so likely the whole file). Redrawing onsets inside the bounds nudges 10% of null onsets inward, which slightly raises null overlap and pushes toward avoidance.

### Limits

Six evaluation files from two sites and about five deployments; two of the files share one deployment. No caller labels: a hydrophone hears many dolphins, so nothing here says who avoided whom, and a timing pattern alone passes no check from the reply stage onward. Overlap is measured on traced contours, not on sound; a missing contour is not silence. File bounds and several clean-up details are implementation choices, listed in the [experiments README](../../experiments/README.md#h4-overlap-avoidance).

### Next test

Measure overlap between different callers against a null that shifts one caller's whole sequence in time and so keeps every caller's own bout timing. That needs caller labels (OpenWhistle, [S01](../../SOURCES.md#s01)) or localized sources from multichannel recordings. If between-caller overlap is not below that null, the turn-taking idea fails at this level.

## Replication on OpenWhistle 2026-12-22

Plan, written and committed before any overlap share was computed on OpenWhistle: [h4o-overlap-avoidance-openwhistle-plan.md](../../experiments/h4o-overlap-avoidance-openwhistle-plan.md). Script: [h4o_overlap_avoidance_openwhistle.py](../../experiments/h4o_overlap_avoidance_openwhistle.py). Data: OpenWhistle classification, unbalanced ([S01](../../SOURCES.md#s01)), revision 1026daf811, `labels.csv` only (session `name`, `onset`, `offset`, `recording_duration`, `label_name`). Captive pod of five at Dolphin Reef, Eilat; one row is one expert-cut whistle, no clean-up.

**Verdict: inconclusive.** On the published test split, 12.37% of 1,253 whistle onsets fell strictly inside another labeled whistle, against a ±5 s onset-jitter null median of 14.21% (2.5th percentile 12.45%; 1.5% of null replicates were lower). The pooled half of the support rule is met, by 0.08 percentage points. The session half is not: 11 of the 20 test sessions with 20 or more whistles sit below their own null median, and the rule needed 14. The refutation rule (pooled observed at or above the null median) is not met either.

Unit: a whistle onset. Sessions are the unit of uncertainty. Each null keeps every whistle's duration and redraws its onset uniformly within ±J s inside 0 and the session's recording length; 1,000 replicates per session.

### Counts

| Split | Whistles | Signature whistles | Sessions | Sessions with ≥ 20 whistles |
| --- | ---: | ---: | ---: | ---: |
| train | 5848 | 5338 | 145 | 104 |
| validation (counted only) | 1253 | 1143 | 54 | 26 |
| test | 1253 | 1143 | 62 | 20 |

### Pooled results, test (train as a check)

| Set | Onsets | Observed % | Null median % | Null 2.5th % | Percentile below |
| --- | ---: | ---: | ---: | ---: | ---: |
| test, all whistles, ±5 s (primary) | 1253 | 12.37 | 14.21 | 12.45 | 1.5 |
| test, ±2 s | 1253 | 12.37 | 16.28 | 14.76 | 0.0 |
| test, ±20 s | 1253 | 12.37 | 9.26 | 7.90 | 100.0 |
| test, between signature types (secondary), ±5 s | 1143 | 2.36 | 3.24 | 2.36 | 1.5 |
| test, between types, ±2 s | 1143 | 2.36 | 3.67 | 2.88 | 0.1 |
| test, between types, ±20 s | 1143 | 2.36 | 2.27 | 1.49 | 56.5 |
| test, same signature type (exploratory), ±5 s | 1143 | 10.24 | 10.94 | 9.36 | 16.8 |
| train, all whistles, ±5 s | 5848 | 13.24 | 16.21 | 15.48 | 0.0 |
| train, ±2 s | 5848 | 13.24 | 18.18 | 17.42 | 0.0 |
| train, ±20 s | 5848 | 13.24 | 11.29 | 10.58 | 100.0 |
| train, between signature types, ±5 s | 5338 | 2.30 | 3.78 | 3.32 | 0.0 |

Sessions with ≥ 20 whistles below their null median: test 11 of 20 at ±5 s, 15 of 20 at ±2 s, 7 of 20 at ±20 s; train 60 of 104 at ±5 s. Train meets the pooled half clearly but also fails the session half (it needed 70), so the planned rule reads inconclusive on train too.

### Per session, test, ±5 s

| Session | Onsets | Observed % | Null median % | Percentile below |
| --- | ---: | ---: | ---: | ---: |
| Exp_01_Jan_2020_1545pm | 31 | 0.00 | 3.23 | 0.0 |
| Exp_02_Mar_2020_1145am | 25 | 8.00 | 8.00 | 28.5 |
| Exp_04_Jan_2020_0945am | 41 | 12.20 | 14.63 | 22.8 |
| Exp_06_Dec_2019_0945am | 21 | 4.76 | 9.52 | 14.6 |
| Exp_06_Feb_2020_1145am | 29 | 3.45 | 6.90 | 8.2 |
| Exp_06_Jan_2020_0945am | 65 | 10.77 | 15.38 | 5.3 |
| Exp_07_Dec_2019_1345pm | 36 | 13.89 | 13.89 | 49.1 |
| Exp_07_Jan_2020_0945am | 73 | 9.59 | 21.92 | 0.0 |
| Exp_08_Dec_2019_1545pm | 25 | 4.00 | 8.00 | 5.9 |
| Exp_09_Dec_2019_1245pm | 41 | 7.32 | 14.63 | 2.2 |
| Exp_09_Jan_2020_1145am | 120 | 9.17 | 17.50 | 0.1 |
| Exp_12_Mar_2020_1545pm | 21 | 0.00 | 9.52 | 0.0 |
| Exp_13_Dec_2019_1245pm | 87 | 31.03 | 29.89 | 50.8 |
| Exp_14_Jan_2020_0945am | 26 | 15.38 | 7.69 | 80.3 |
| Exp_15_Jan_2020_0945am | 38 | 5.26 | 10.53 | 4.8 |
| Exp_16_Dec_2019_1345pm | 32 | 15.62 | 12.50 | 64.0 |
| Exp_17_Nov_2019_1545pm | 56 | 7.14 | 7.14 | 45.7 |
| Exp_19_Nov_2019_1345pm | 32 | 6.25 | 6.25 | 21.5 |
| Exp_20_Nov_2019_1145am | 40 | 12.50 | 12.50 | 36.7 |
| Exp_27_Nov_2019_1145am | 56 | 19.64 | 19.64 | 40.3 |

Only 3 of the 20 sessions sit above their null median. Six sit exactly on it: shares in a session of 25 to 56 onsets move in steps of 2 to 4 points, so the median often lands on the observed count. Counting those ties as below (an exploratory reading added after the first run, not the planned rule) gives 17 of 20 on test and 71 of 104 on train. The planned rule said "below" and the script fixed strict below before scoring, so the verdict stays inconclusive. Leaving one qualifying test session out moves the pooled percentile between 0.8 and 7.8, so the pooled half of the rule is itself fragile.

### Density split (annotation check)

| Stretch, test, ±5 s | Onsets | Observed % | Null median % | Null 2.5th % | Percentile below |
| --- | ---: | ---: | ---: | ---: | ---: |
| dense quarter | 492 | 20.93 | 21.75 | 18.70 | 28.7 |
| rest | 761 | 6.83 | 9.33 | 7.49 | 0.3 |

Avoidance shows in the sparser stretches, not in the dense ones, so the planned density clause (avoidance only in dense stretches means inconclusive) would not have applied. On train both strata show it (22.1% vs 26.8% dense, 8.2% vs 10.2% rest, both at the 0.0th percentile).

### What it means

Against round one, OpenWhistle labels show fewer overlaps than a ±2 s or ±5 s jitter predicts, on train clearly and on test just at the planned threshold, and the between-type secondary points the same way (2.36% against 3.24%). But the direction depends on the jitter scale: at ±20 s the observed share is above every null replicate on both splits. That is the same trend as on DCLDE 2011 (avoidance against short jitters, excess against long ones), the signature of whistles clustered into bouts a few tens of seconds long. A short jitter keeps the bouts and tests spacing inside them; a long one spreads the bouts out and lowers the null. So inside bouts, labeled whistles are spaced out more than chance at the same local rate; across the session, they are packed into bouts.

### Which way each rival pushes

- **Selection of clean clips** (rival 1). OpenWhistle labels whistles clean enough to classify and type, which plausibly drops overlapped ones. That pushes toward false avoidance and this test cannot separate it from turn-taking. It fits the small, consistent deficit seen at short jitters.
- **One dolphin cannot overlap itself** (rival 2). Same-type overlap (10.24% against 10.94%, 16.8th percentile on test) shows no clear deficit, so self-spacing is not the source of the pooled effect on test. Between-type overlap is rarer than the null at ±2 s and ±5 s, which is the turn-taking direction, but it is equally what selection would give, and at ±20 s it is at the null (56.5th percentile).
- **Bout clustering** pushes the null overlap down at long jitters and works against finding avoidance there; it explains the ±20 s flip.
- **Label coverage.** Labels are not exhaustive. Of about 180,000 whistles in OpenWhistle only 8,354 are labeled, so most real overlaps may involve unlabeled whistles; a missing label is not silence.

### Limits

One captive pod of five in one enclosure, 62 test sessions over November 2019 to March 2020, of which 20 have 20 or more labeled whistles. Shares are small (about 1 in 8 onsets) and coarse per session. Signature type is the label, not a localized caller, so between-type overlap is between signature whistle types, not proven between animals (other dolphins can copy a signature whistle). A timing pattern alone passes no check from the reply stage onward. Choices the plan did not fix are listed in the [experiments README](../../experiments/README.md#h4o-overlap-avoidance-on-openwhistle).

### Next test

Use the OpenWhistle detection subset or the pretraining whistles, if they carry onset times and are not filtered for clean classification, to see whether the short-jitter deficit survives without the selection step. If it does, test between-type overlap against a null that shifts one signature type's whole sequence within the session (keeping each type's own bout timing), which separates turn-taking from bout clustering.
