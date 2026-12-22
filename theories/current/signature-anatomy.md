---
id: NEW-signature-anatomy
title: Signature anatomy, what each OpenWhistle signature type looks like when read by eye
needs: A second reader who codes the same 210 clips blind from the frozen core descriptions (agreement), then a fresh seeded sample of later sessions; for loops, a source with whistles not cut to a single contour.
---
# NEW-signature-anatomy · What each signature whistle looks like

**Stage:** [WHO](../../README.md#what-can-one-dolphin-tell-another). **Status:** open, first look inconclusive and **exploratory** (one reader). Each of the six common signature types has one core shape that the reader found in 92 to 100% of readable clips, but almost no clip repeats its core, so the half of the hypothesis about loops failed.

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

## What the data can't answer

- **One reader, so exploratory.** The same agent fixed the core descriptions and applied them; there is no second reader and no agreement score. The reader knew the type of each sheet (it is in the sheet title), so "yes" means "fits the description I wrote for this type", not "I would have picked this type blind". A blind test would show the reader mixed clips and ask for the type.
- **Loops are cut away.** OpenWhistle clips are cut exactly to one contour (median 0.8 s). If the annotators split multi-loop whistles into single loops, or labelled only whole contours, loop structure would be hidden by the cut, not absent in the animals. The data cannot separate those.
- **A label is a type, not a caller.** Dana and Shy are not among the five dolphins the source lists, and copies would carry another animal's shape. What looks alike here is the labels' shapes.
- **Subtypes.** Several of OpenWhistle's `whistle_type` subtypes look like pieces of the core (Luna 41, Neo 10 and 13) or the core minus one part (Neo 4). With 1 to 5 sampled clips per minor subtype this is a lead, not a finding.
- One pool, five months, one recording setup; nothing here says whether the shapes hold in other years.

## Changes from the plan

- The sample rule says "spread across the four months"; the labelled sessions span five calendar months (November to March), so the draw is round-robin over five.
- Luna's yes/partly boundary and the loop definition for Nikita and Shy were fixed while coding positions 11 to 30, and Luna positions 1 to 10 were re-coded under the boundary (see [h9-core-shapes.md](../../experiments/h9-core-shapes.md)).
- The automatic contour first tracked the 3 to 5 kHz noise floor (Dana's median start came out at 5.0 kHz). A per-bin median subtraction was added before any automatic number entered this page; the hand codes were already written and were not changed.
- Added beyond the plan: the yes-only sensitivity, the cap count (from the CSV notes) and the Mann-Whitney comparisons for the two pairs.

## Next test

Have a second reader code the same 210 clips blind to type, from the frozen descriptions in [h9-core-shapes.md](../../experiments/h9-core-shapes.md), and report agreement and blind type accuracy, with Nana against Yosefa as the hardest case. For loops, read the unlabeled long recordings around labelled Nikita and Shy whistles, so that the clip cut cannot hide repeats.
