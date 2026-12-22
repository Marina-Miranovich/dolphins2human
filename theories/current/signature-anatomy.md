---
id: NEW-signature-anatomy
title: Signature anatomy, what each OpenWhistle signature type looks like when read by eye
needs: A fresh seeded sample of held-out sessions (or another recording setup) coded blind from the frozen core descriptions; for loops, a source with whistles not cut to a single contour.
---
# NEW-signature-anatomy · What each signature whistle looks like

**Stage:** [WHO](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. First look (H9, unblinded single reader) was inconclusive on the two-part hypothesis: each of the six common signature types had one core shape in 92 to 100% of readable clips, but almost no clip repeated its core, so the loop half failed. A strictly blind second-reader audit (2026-12-22, below) **supported** the shape-recognizability claim: reading the same 210 clips shuffled blind to type from only the frozen prose descriptions in [h9-core-shapes.md](../../experiments/h9-core-shapes.md) reached **76.2%** 7-way accuracy (160/210, 95% CI 70.5 to 81.4%, vs 14.3% chance and 23.8% duration-only baseline), with **0 of 60** Neo/Dana swaps and **13 of 60** (21.7%) Nana/Yosefa swaps.

Related: [T01 · Whose whistle?](whose-whistle.md) (a model can tell the types apart; this page says what it is looking at), [T02 · Whistle replies](whistle-replies.md) (the Neo/Dana and Nana/Yosefa pairs), [T03 · Copies](copies.md), [NEW-signature-drift](signature-drift.md).

## The question

If you look at spectrograms of OpenWhistle's signature types ([S01](../../SOURCES.md#s01)) with no model in between, does each type have one shape that a person recognises in most renditions, with renditions differing mainly in how often the shape repeats (loops), how long it is held and where its pitch sits ([S04](../../SOURCES.md#s04) describes that multi-loop pattern for wild bottlenose signatures)? The rival: a label covers several different shapes, or renditions differ in shape as much as in loop count.

## Method

Plan, committed before any spectrogram was drawn: [h9-signature-anatomy-plan.md](../../experiments/h9-signature-anatomy-plan.md). Code: [h9_signature_anatomy.py](../../experiments/h9_signature_anatomy.py). Hand codes: [h9-reading.csv](../../experiments/h9-reading.csv). Core descriptions and when each was fixed: [h9-core-shapes.md](../../experiments/h9-core-shapes.md).

- **No trained model, no dataset pitch track.** Spectrograms are our own (scipy STFT, 23 ms Hann window, 5.8 ms hop), shown 3 to 22 kHz and 0 to 2.1 s on every panel. `f0.csv` was not read.
- **Sample.** OpenWhistle classification, unbalanced export, revision 1026daf811 (labels.csv sha256 55fd5fe3...), all splits. 30 clips per type, seed 20261222, drawn round-robin over the five calendar months (Nov 2019 to Mar 2020), at most 3 per session. Shy also got 30 (81 available).
- **Reading.** For each type, an unlabeled sheet of positions 1 to 10 (caption: position and duration only), a written core description, then positions 11 to 30 coded against it: yes / partly / no / unreadable, loop count, a note.
- **Automatic check, after all codes were written.** A spectral-peak contour with a continuity rule (each step stays within 0.7 kHz of the last accepted frequency; each frequency bin's clip median is subtracted first so that the steady 3 to 5 kHz noise floor is not tracked), then start, end, 5th and 95th percentile frequency and turning points (peaks and troughs of 0.5 kHz prominence).

## Counts

| Type | Clips | Sessions | Clips per month (Nov, Dec, Jan, Feb, Mar) | Median duration (s) |
| --- | ---: | ---: | --- | ---: |
| SW_Dana | 30 | 26 | 6, 6, 6, 6, 6 | 0.96 |
| SW_Luna | 30 | 24 | 6, 6, 6, 6, 6 | 0.79 |
| SW_Nana | 30 | 24 | 6, 6, 6, 6, 6 | 0.86 |
| SW_Neo | 30 | 26 | 6, 6, 6, 6, 6 | 0.91 |
| SW_Nikita | 30 | 21 | 6, 6, 6, 6, 6 | 0.48 |
| SW_Yosefa | 30 | 28 | 6, 6, 6, 6, 6 | 0.77 |
| SW_Shy | 30 | 28 | 7, 6, 6, 6, 5 | 0.83 |

## Result 2026-12-22

**Verdict: inconclusive** by the plan's rules. The shape condition is met in 6 of 6 types (needs 5); the loop condition in 0 of 6 (needs 3); no type is below 60% (refutation needs 3).

| Type | Readable | Yes | Partly | No | Unreadable | Match (yes or partly) | Yes only | Loop counts (count: clips) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| SW_Dana | 30 | 27 | 3 | 0 | 0 | **1.000** | 0.900 | 1: 30 |
| SW_Luna | 30 | 16 | 13 | 1 | 0 | **0.967** | 0.533 | 1: 29 |
| SW_Nana | 30 | 25 | 5 | 0 | 0 | **1.000** | 0.833 | 1: 30 |
| SW_Neo | 30 | 16 | 12 | 2 | 0 | **0.933** | 0.533 | 1: 28 |
| SW_Nikita | 26 | 19 | 5 | 2 | 4 | **0.923** | 0.731 | 1: 20, 2: 2, 3: 2 |
| SW_Yosefa | 29 | 23 | 4 | 2 | 1 | **0.931** | 0.793 | 1: 27 |
| SW_Shy (not in the verdict) | 29 | 19 | 9 | 1 | 1 | 0.966 | 0.655 | 1: 25, 2: 3 |

| Condition | Needed | Observed | Met |
| --- | --- | --- | --- |
| Types with at least 80% match | 5 of 6 | 6 of 6 | yes |
| Types where loop count takes two values each held by at least 10% of readable clips | 3 of 6 | 0 of 6 (Nikita: 2 and 3 loops each 2 of 26 = 7.7%; Shy, outside the six, 3 of 29 = 10.3%) | no |
| Refutation: types below 60% match | 3 of 6 | 0 of 6 | not reached |

**Sensitivity (not in the verdict).** "Partly" is generous: it counts any recognisable piece of the core. With yes only, Dana, Nana and Yosefa stay at or near 80% (0.90, 0.83, 0.79), Nikita falls to 0.73, and Luna and Neo fall to 0.53. That is still not a refutation (two types below 60%, not three), but the shape claim rests on "partly" for Luna and Neo, and for both the partly clips are mostly fragments that hold only one part of the core.

### Automatic check of the reading

Our own contour, readable clips; medians in kHz unless stated. "Rising" is the share of clips whose last tenth sits above their first tenth.

| Type | n | Duration (s) | Start | End | Low (5th pct) | High (95th pct) | Rising | Turning points |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SW_Dana | 30 | 0.96 | 16.0 | 8.5 | 8.4 | 16.4 | 0.03 | 1 |
| SW_Luna | 30 | 0.79 | 14.2 | 8.8 | 7.6 | 16.2 | 0.20 | 3 |
| SW_Nana | 30 | 0.86 | 6.4 | 11.8 | 6.3 | 12.8 | 0.97 | 1 |
| SW_Neo | 30 | 0.91 | 8.3 | 7.0 | 6.7 | 10.8 | 0.30 | 2 |
| SW_Nikita | 26 | 0.48 | 16.4 | 9.4 | 9.1 | 17.2 | 0.19 | 1.5 |
| SW_Yosefa | 29 | 0.77 | 6.7 | 9.8 | 6.4 | 10.7 | 0.86 | 2 |
| SW_Shy | 29 | 0.87 | 7.1 | 7.9 | 6.1 | 11.2 | 0.59 | 1 |

The numbers agree with the hand descriptions: Dana and Nikita start high and fall, Nana and Yosefa rise, Neo stays under 11 kHz, Shy rises and falls back. The contour follows one-trace whistles (Dana, Nana, Neo, Yosefa) well; it breaks on Luna, whose three parts are separated by jumps of 5 kHz or more (kept share 0.79, the lowest), and it is pulled off by crossing whistles and by harmonics. Turning-point counts therefore include tracker jumps and are only a rough check. Within the two types that have loops, hand loop count rises with duration (Spearman 0.36 Nikita, 0.34 Shy) and weakly with turning points (0.10, 0.30).

![Every readable sampled clip per type, our own contour](../../assets/figures/h9/h9-contours.png)

## What the whistles look like

Each contact sheet shows all 30 sampled clips on the same axes, captioned with sample position, session, OpenWhistle subtype (`whistle_type`) and the hand code.

**Dana: a long falling slide.** One smooth downsweep from about 16 kHz to 8 or 9 kHz over most of a second, often with a short level top at the start and in three clips a fast rising onset before it. The most uniform type: 27 of 30 clear yes, never more than one sweep, never an upturn at the end.

![SW_Dana contact sheet](../../assets/figures/h9/h9-sheet-SW_Dana.png)

**Luna: up-stroke, high arch, low fall.** The only multi-part signature. A short steep up-stroke, a high arch near 17 to 18 kHz, a break, then a lower downsweep from about 11 kHz that ends in a steeper drop. Full renditions are common (16 of 30), but 13 clips hold only one or two parts, most often the low fall alone. All 5 sampled clips of subtype 41 were partly: OpenWhistle's subtype 41 looks like the low fall without the arch.

![SW_Luna contact sheet](../../assets/figures/h9/h9-sheet-SW_Luna.png)

**Nana: a slow rise that speeds up.** A long upsweep from about 6 kHz that steepens toward 10 to 13 kHz. About a third of renditions (9 of 30 notes) end in a flat cap at 15 to 17 kHz followed by a sharp drop; the cap does not belong to one subtype (it appears in subtypes 16, 17, 18, 19, 20 and 21).

![SW_Nana contact sheet](../../assets/figures/h9/h9-sheet-SW_Nana.png)

**Neo: a low arch, then a step down to a flat tone.** A gentle arch near 10 to 11 kHz that sags to about 9 kHz, then a sudden step to a short flat tone near 7 kHz, with a faint harmonic above. The step is what makes it Neo; 12 clips lack it (short pieces of the arch). Subtypes 10 and 13 (5 clips) were all such pieces, and subtype 4 (4 clips) was the arch without the step.

![SW_Neo contact sheet](../../assets/figures/h9/h9-sheet-SW_Neo.png)

**Nikita: a high short tone that drops.** The shortest type (median 0.48 s): a level or humped tone at 16.5 to 18 kHz that bends into a steep fall. It is the only one of the six that repeats: in four clips the fall bottoms out in a deep V and climbs back to the high tone, two or three times. Four clips were too short or faint to read (0.13 to 0.26 s, or very faint).

![SW_Nikita contact sheet](../../assets/figures/h9/h9-sheet-SW_Nikita.png)

**Yosefa: a plain rise.** A single upsweep from 5 to 8 kHz, ending around 9 to 10 kHz, straight or slightly concave, sometimes with a short flat start. Some renditions are steep and short (8 to 17 kHz in half a second). Only one clip (position 21) ends in a cap like Nana's.

![SW_Yosefa contact sheet](../../assets/figures/h9/h9-sheet-SW_Yosefa.png)

**Shy: a dome.** A rise from 5 to 8 kHz to a rounded top at 10 to 13 kHz and a steep fall at the end. Three clips hold two domes. Nine of 30 are partly, often a rise with no fall (position 10 looks like Nana).

![SW_Shy contact sheet](../../assets/figures/h9/h9-sheet-SW_Shy.png)

Loops, the only clips coded with more than one repeat:

![Nikita and Shy clips with repeats](../../assets/figures/h9/h9-loops.png)

## Look-alike pairs (reported, not in the verdict)

H6 found that the reply gain comes from Neo then Dana and Nana then Yosefa, and named confusion between those types as one explanation ([whistle-replies](whistle-replies.md)).

- **Neo and Dana do not look alike.** Dana starts near 16 kHz and slides down; Neo never goes above about 11 kHz and ends in a flat step. Our contours separate them almost completely on start frequency (median 8.3 vs 16.0 kHz, Mann-Whitney p 7e-10) and top frequency (10.8 vs 16.4 kHz, p 1e-9). Confusing one for the other by contour is unlikely, so a Neo-then-Dana sequence is not explained by mislabelled self-repeats. (Dana looks more like Nikita, which also starts high and falls, but is about half as long.)
- **Nana and Yosefa do look alike.** Both are single rising sweeps from the same start (median 6.4 vs 6.7 kHz, p 0.27; low 6.3 vs 6.4, p 0.96). They differ in degree: Nana climbs higher (end 11.8 vs 9.8 kHz, p 0.003; top 12.8 vs 10.7, p 0.004) and often ends in a cap (9 of 30 vs 1 of 30). A steep Yosefa and an uncapped Nana can look the same by eye (compare Yosefa 30 and Nana 12 on the sheets). For this pair, label confusion or copying remains a live explanation of the H6 result, which fits H5's finding that a contour model confuses Nana and Yosefa in both directions.

![Neo vs Dana and Nana vs Yosefa](../../assets/figures/h9/h9-lookalikes.png)

## Counterexamples

- Clips coded **no**: Luna 2 (two faint falling strokes), Neo 6 (a large 6-11-3 kHz arch then a rise) and Neo 20 (a slow 1.5 s wave), Nikita 1 (a 0.21 s low rise) and 25 (a 1.3 s rise then fall), Yosefa 4 (noise and fragments) and 14 (a wavy 7 to 11 kHz shape), Shy 15 (a steep 14 to 8 kHz fall). Each type has at most two; Dana and Nana have none.
- Other whistles inside the clip are common: 11 clips have a note about a second contour crossing or running near the labelled one, and more show faint ones that were not noted. A clip cut to "one whistle" often holds two.
- Fragments are common: many partly clips are under 0.5 s and hold one piece of the core. The label still names the type, so the annotators assigned fragments by the piece that was visible.

## Blind second-reader audit (2026-12-22)

To remove single-reader label-sight confirmation bias, an independent second agent read the exact same 210 H9 clips **strictly blind to type, session, subtype, and Reader 1's codes**.

- **Protocol & freeze.** Plan committed before viewing any blind sheet: [h9-blind-audit-plan.md](../../experiments/h9-blind-audit-plan.md) (commit `a46685d`). Scoring script: [h9_blind_audit.py](../../experiments/h9_blind_audit.py). Frozen blind codes: [h9-blind-reading.csv](../../experiments/h9-blind-reading.csv) (commit `adcfdb9`, committed before unblinding and never modified afterward).
- **Stimuli.** The 210 H9 clips (`h9_signature_anatomy.draw_sample`, seed `20261222`) were shuffled deterministically with seed `20261223` into 14 contact sheets (`B001` to `B210`, 15 panels per sheet, exact same 3 to 22 kHz and 0 to 2.1 s STFT rendering as H9, captioned only with `blind_id` and clip duration). Reader 2 read **only** the frozen prose table and loop rules in [h9-core-shapes.md](../../experiments/h9-core-shapes.md) before coding all 210 panels (`pred_type`, `match`, `loops`, `confidence`, `note`).

### Pre-registered verdict: **supported**

All four pre-registered criteria in [h9-blind-audit-plan.md](../../experiments/h9-blind-audit-plan.md) passed:

| Criterion | Required | Observed | Met |
| --- | --- | --- | --- |
| Overall 7-way blind accuracy (all 210 clips) | >= 0.600 and 95% CI lower > 0.500 | **0.762** (160/210; clip 95% CI 0.705 to 0.814; session 95% CI 0.708 to 0.812) | yes |
| Main types (of 6) with blind recall >= 0.500 | >= 5 of 6 | **6 of 6** (range 0.667 to 0.900; Shy also 0.700 -> 7 of 7) | yes |
| Inter-rater readability agreement (`readable` vs `unreadable`) | >= 0.850 | **0.976** (205/210) | yes |
| Exact loop-count agreement (clips both match true core) | >= 0.800 | **0.975** (153/157; `1` vs `>=2` 0.981, kappa 0.814) | yes |

**Baselines & generalization checks.**

- **7-way & 6-type macro-F1:** 7-way macro-F1 **0.764** (vs uniform chance `1/7 = 0.143`). On the six main types only (180 clips, chance `1/6 = 0.167`): accuracy **0.772** (139/180, clip 95% CI 0.711 to 0.833), 6-type macro-F1 **0.783**. Excluding `unreadable` clips: 160/209 (**0.766**) on Reader-2 readable and 158/204 (**0.775**) on Reader-1 readable (same on both-readable).
- **Duration-only baseline (leave-one-session-out, no contour shape):** nearest class median duration gets **0.238** accuracy (macro-F1 **0.178**); 1D Gaussian on log-duration gets **0.233** (macro-F1 **0.155**). Visible clip duration explains only a small fraction of the blind reader's **0.762** score.
- **No overfitting to Reader 1's prose-fixing clips:** blind accuracy is **0.743** (52/70) on H9 positions 1 to 10 (the clips Reader 1 used to write the prose descriptions) and **0.771** (108/140) on Reader 1's held-out positions 11 to 30.

### Per-type blind recognition and confusion matrix

| Type | True n | Pred n | TP | Precision | Recall | F1 | Recall pos 1–10 | Recall pos 11–30 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SW_Dana | 30 | 28 | 26 | 0.929 | 0.867 | 0.897 | 0.800 | 0.900 |
| SW_Luna | 30 | 36 | 24 | 0.667 | 0.800 | 0.727 | 0.800 | 0.800 |
| SW_Nana | 30 | 26 | 20 | 0.769 | 0.667 | 0.714 | 0.800 | 0.600 |
| SW_Neo | 30 | 33 | 27 | 0.818 | 0.900 | 0.857 | 0.800 | 0.950 |
| SW_Nikita | 30 | 26 | 20 | 0.769 | 0.667 | 0.714 | 0.600 | 0.700 |
| SW_Yosefa | 30 | 35 | 22 | 0.629 | 0.733 | 0.677 | 0.700 | 0.750 |
| SW_Shy | 30 | 25 | 21 | 0.840 | 0.700 | 0.764 | 0.700 | 0.700 |

Full confusion matrix (rows = true OpenWhistle type, columns = blind second-reader prediction):

| True \ Pred | SW_Dana | SW_Luna | SW_Nana | SW_Neo | SW_Nikita | SW_Yosefa | SW_Shy | unreadable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SW_Dana | **26** | 2 | 0 | 0 | 2 | 0 | 0 | 0 |
| SW_Luna | 1 | **24** | 0 | 2 | 2 | 0 | 1 | 0 |
| SW_Nana | 0 | 0 | **20** | 1 | 0 | 8 | 1 | 0 |
| SW_Neo | 0 | 2 | 0 | **27** | 0 | 0 | 1 | 0 |
| SW_Nikita | 1 | 6 | 0 | 1 | **20** | 1 | 0 | 1 |
| SW_Yosefa | 0 | 2 | 5 | 0 | 0 | **22** | 1 | 0 |
| SW_Shy | 0 | 0 | 1 | 2 | 2 | 4 | **21** | 0 |

### Pair spotlights & error structure

- **Neo vs Dana: 0 of 60 mutual swaps** (Neo -> Dana 0/30, Dana -> Neo 0/30; combined accuracy 53/60 = **0.883**). This independently confirms H9's contour-based separation: Neo and Dana are completely distinct by eye blind to labels, so Neo-then-Dana sequences in H6/H10 cannot be explained by visual look-alike confusion.
- **Nana vs Yosefa: 13 of 60 mutual swaps (21.7%)** — 8/30 Nana called Yosefa and 5/30 Yosefa called Nana (combined accuracy 42/60 = **0.700**, vs 118/150 = **0.787** on the other 5 types). Uncapped Nana renditions that rise slowly and straight (e.g., `B048` Nana #11, `B156` Nana #19) read blind as Yosefa, while steepening or capped Yosefa renditions (e.g., `B129` Yosefa #21, `B010` Yosefa #12, `B069` Yosefa #15) read blind as Nana.
- **Secondary blur — Nikita vs Luna (8 asymmetric/mutual swaps):** 6/30 Nikita clips were called Luna (`B001`, `B039`, `B046`, `B062`, `B083`, `B204`) when a break or faint middle in Nikita's high-to-low drop resembled Luna's high arch + break + lower downsweep; conversely, 2/30 Luna clips (`B043` Luna #11, `B080` Luna #8) whose high arch dropped directly into a V without a separate low downsweep were called Nikita.
- **Shy rise-only fragments -> Yosefa (4/30):** `B026` (Shy #16), `B032` (Shy #11), `B171` (Shy #2), and `B199` (Shy #23) were all coded `partly` ("rise only") by Reader 1 and blind-classified as `SW_Yosefa` by Reader 2. Without label context, a Shy dome cut off before its peak is indistinguishable from a plain rise.

### Calibration and the "partly" caveat quantified

Blind accuracy tracks both Reader 2's blind confidence and Reader 1's unblinded match grade monotonically:

| Stratification | Category | Clips | Blind correct | Accuracy |
| --- | --- | ---: | ---: | ---: |
| Reader 2 blind confidence | `high` | 131 | 113 | **0.863** |
| Reader 2 blind confidence | `medium` | 36 | 24 | 0.667 |
| Reader 2 blind confidence | `low` | 43 | 23 | 0.535 |
| Reader 1 `core_match` | `yes` | 145 | 128 | **0.883** |
| Reader 1 `core_match` | `partly` | 51 | 29 | **0.569** |
| Reader 1 `core_match` | `no` | 8 | 1 | **0.125** |
| Reader 1 `core_match` | `unreadable` | 6 | 2 | 0.333 |

When Reader 1 saw a complete core (`yes`, 145 clips), the blind second reader recovered the true type **88.3%** of the time. On fragments (`partly`, 51 clips), blind recovery fell to **56.9%**, directly quantifying H9's own caveat that one-part fragments are far less uniquely identifiable without label context. On Reader 1's `no` clips (8 clips), blind accuracy collapsed to chance (**12.5%**), confirming that those clips genuinely lack their labeled type's core shape.

### Inter-rater agreement (Reader 1 unblinded vs Reader 2 blind)

To compare `match` fairly across all 210 clips, Reader 2's blind match is also scored relative to the *true* type (`r2_true_match`: keep Reader 2's `match` when `pred_type == true_type`, `unreadable` if unreadable, and `no` if Reader 2 predicted a different type):

| Comparison | Subset (N) | Raw agreement | Cohen's kappa | Notes |
| --- | ---: | ---: | ---: | --- |
| Readability (`readable` vs `unreadable`) | All (210) | **0.976** (205/210) | 0.280 | R1 unreadable: 6; R2 unreadable: 1 (`B123` both); kappa depressed by 97%+ readable prevalence |
| True-type strict `yes` vs non-`yes` | All (210) | **0.843** (177/210) | **0.646** | Substantial agreement across all 210 clips |
| True-type 4-way (`yes`/`partly`/`no`/`unreadable`) | All (210) | 0.714 (150/210) | 0.446 | Most disagreements are blind type errors counted as `no` |
| True-type binary (`yes+partly` vs `no+unreadable`) | All (210) | 0.800 (168/210) | 0.267 | Base-rate skew: R1 coded 93.3% `yes+partly` vs R2's 74.8% blind true-type `yes+partly` |
| Conditional exact 4-way match | Correct blind type (160) | **0.888** (142/160) | **0.616** | `yes` vs non-`yes`: **0.900** (144/160), kappa **0.655** |
| Loop count (exact integer) | Both match true core (157) | **0.975** (153/157) | — | Binary `1` vs `>=2`: **0.981** (154/157), kappa **0.814** |

**Multi-loop agreement.** Every multi-loop Nikita clip found by Reader 1 (`B058` #26, `B059` #23, `B098` #12, `B208` #20) was independently identified blind as multi-loop Nikita by Reader 2 (exact count matched on 3 of 4; `B098` was 3 loops for Reader 1 vs 2 loops for Reader 2). Every multi-loop Shy clip found by Reader 1 (`B095` #13, `B157` #26, `B180` #22) was independently identified blind as 2-loop Shy by Reader 2, who additionally coded `B142` (Shy #29) and `B186` (Shy #7) as 2-loop Shy. Across the six main types, multi-loop clips remain rare under both readers, confirming that single-contour clip cutting hides most potential loop variation.

### Notable blind audit counterexamples and disagreements

- **`B129` (SW_Yosefa #21, t58, 0.92 s):** Reader 1 coded `yes` with note *"accelerating with a small cap and drop at the end (Nana-like)"*; Reader 2 blind-classified it `SW_Nana` (`yes`, `high` confidence).
- **`B068` (SW_Shy #10, t62, 0.99 s):** Reader 1 coded `partly` with note *"rise only; accelerating to 12.5 kHz (Nana-like)"*; Reader 2 blind-classified it `SW_Nana` (`yes`, `high` confidence).
- **`B048` (SW_Nana #11, t16, 2.02 s):** Reader 1 coded `yes` (*"2.0 s; very slow and straight"*); Reader 2 blind-classified it `SW_Yosefa` (`yes`, `high` confidence), illustrating how uncapped straight Nana clips overlap Yosefa's slow-rise description.
- **`B033` (SW_Neo #6, t3, 1.05 s):** Reader 1 coded `no` (*"large arch 6 to 11 to 3 kHz then rising again; not the Neo pattern"*); Reader 2 blind-classified it `SW_Shy` (`yes`, 2 loops, `high` confidence), suggesting a possible cross-type label or copy inside Neo.
- **`B046` (SW_Nikita #19, t32, 0.85 s) & `B083` (SW_Nikita #28, t33, 0.48 s):** Reader 1 coded both `yes` for Nikita; Reader 2 blind-classified both as `SW_Luna` (`yes`, `high` confidence) because a faint break in the drop looked like Luna's arch-break-downsweep.
- **`B043` (SW_Luna #11, t51, 0.56 s) & `B080` (SW_Luna #8, t40, 0.50 s):** Reader 1 coded both `partly` for Luna (*"arch runs straight into a steep drop"*, *"arch then a low V instead of the downsweep"*); Reader 2 blind-classified both as `SW_Nikita` (`yes`, `high` confidence).
- **`B041` (SW_Nikita #22, 0.61 s) & `B114` (SW_Nikita #5, 0.26 s):** Reader 1 coded both `unreadable`, whereas Reader 2 traced the faint downsweeps and blind-recovered `SW_Nikita` on both (`B123` Nikita #30 was coded `unreadable` by both readers; `B132` Yosefa #29 under heavy pulsed noise was coded `unreadable` by Reader 1 and miscalled `SW_Luna` `partly` by Reader 2).

## What the data can't answer

- **Same 210 clips, not a fresh sample.** The blind second-reader audit removes single-reader label-sight confirmation bias and shows the frozen prose descriptions are operationally recognizable on these 210 clips (76.2% blind accuracy; 88.3% on Reader 1's `yes` clips), but it is an inter-rater audit on the same recording sample, not a fresh out-of-sample test or biological replication.
- **Loops are cut away.** OpenWhistle clips are cut exactly to one contour (median 0.8 s). If the annotators split multi-loop whistles into single loops, or labelled only whole contours, loop structure would be hidden by the cut, not absent in the animals. The data cannot separate those.
- **A label is a type, not a caller.** Dana and Shy are not among the five dolphins the source lists, and copies would carry another animal's shape. What looks alike here is the labels' shapes.
- **Subtypes.** Several of OpenWhistle's `whistle_type` subtypes look like pieces of the core (Luna 41, Neo 10 and 13) or the core minus one part (Neo 4). With 1 to 5 sampled clips per minor subtype this is a lead, not a finding.
- One pool, five months, one recording setup; nothing here says whether the shapes hold in other years.

## Changes from the plan

- **H9 (initial reading):** The sample rule says "spread across the four months"; the labelled sessions span five calendar months (November to March), so the draw is round-robin over five. Luna's yes/partly boundary and the loop definition for Nikita and Shy were fixed while coding positions 11 to 30, and Luna positions 1 to 10 were re-coded under the boundary (see [h9-core-shapes.md](../../experiments/h9-core-shapes.md)). The automatic contour first tracked the 3 to 5 kHz noise floor (Dana's median start came out at 5.0 kHz); a per-bin median subtraction was added before any automatic number entered this page (hand codes were unchanged). Added beyond the plan: the yes-only sensitivity, the cap count (from the CSV notes) and the Mann-Whitney comparisons for the two pairs.
- **Blind second-reader audit:** Executed strictly as pre-registered in [h9-blind-audit-plan.md](../../experiments/h9-blind-audit-plan.md), with zero post-unblinding edits to `experiments/h9-blind-reading.csv`.

## Next test

Draw a fresh seeded sample of held-out OpenWhistle sessions (or another captive/wild recording collection) and code them blind from the frozen descriptions in [h9-core-shapes.md](../../experiments/h9-core-shapes.md) to test out-of-sample generalization. For loops, read the unlabeled long recordings around labelled Nikita and Shy whistles so that the single-contour clip cut cannot hide repeats.
