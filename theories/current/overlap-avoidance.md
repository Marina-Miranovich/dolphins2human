---
id: NEW-overlap-avoidance
title: Overlap avoidance, do wild bottlenose whistles avoid starting while another whistle sounds?
needs: A between-caller overlap test that keeps each caller's own bout timing, on data with caller labels or localized sources, since a hydrophone-level jitter null cannot separate turn-taking from bout clustering and one animal's own spacing.
---
# Overlap avoidance (NEW, precursor to T02)

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another), precursor. **Status:** open. Tested once on DCLDE 2011 bottlenose evaluation files: inconclusive, with no avoidance at the hydrophone level.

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
