---
id: T02
title: Whistle replies, does one dolphin's whistle predict the next dolphin to whistle?
needs: A reply forecast that beats each dolphin's own whistle rate and a within-session time-shift null, on sessions not used to choose the window.
---
# T02 · Whistle replies

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. This is the first listener question. Tested once on OpenWhistle test sessions (H6, 2026-12-21): supported by the plan's rule, a small gain over session base rates that rests on two pairs of signature types; see [Result 2026-12-21](#result-2026-12-21). Searched in continuous audio (H14, 2026-12-22): inconclusive. Neo's whistle still marks when Dana's is near, but not in a preferred order, and Dana's whistle is missing from the 2021 to 2024 sample; see [H14](#continuous-audio-h14-2026-12-22).

## The question

After dolphin A makes its signature whistle, is the next signature whistle within a short window more often from a particular dolphin B than you would expect from how often B whistles in that session anyway?

## Data

Labeled OpenWhistle whistles with their times within a session ([S01](../../SOURCES.md#s01)). Check first whether the exported metadata keeps session and onset times; if not, record that gap here.

## A test that could fail

- **Unit:** an opportunity is a signature whistle by A with complete annotation coverage for the following window.
- **Prediction:** for each A, name the most likely next caller and the lag, chosen on development sessions only.
- **Comparison:** (1) each dolphin's base rate in that same session, (2) shuffled caller labels within the session that keep the timing, (3) the whole sequence shifted against itself by a random offset.
- **Rival explanation:** two dolphins that whistle a lot at the same times of day will look like they reply to each other. The within-session nulls are there for this.
- **Coverage:** missing labels are not silence. Use only stretches where the annotators marked every whistle.
- **Would count against:** the forecast is no better than the base rate on held-out sessions.

## Result 2026-12-21

**Verdict: supported, by the plan's rule.** On the 62 held-out OpenWhistle test sessions ([S01](../../SOURCES.md#s01)), when one signature whistle was followed within 2 s by a different signature type, the transition model gave the actual next type +0.280 bits more log-likelihood per opportunity than session base rates (117 opportunities in 38 sessions; session bootstrap 95% interval +0.092 to +0.477). That is above every one of 1,000 within-session label shuffles (null median −0.165, 97.5th percentile −0.089). Against the stricter base of type shares within ±60 s of the first whistle, the gain shrinks to +0.148 bits (+0.021 to +0.281). All three of the plan's conditions for support hold.

In plain terms: which other signature whistle comes next is somewhat predictable from the one before, beyond who is active in that session and in that minute. But the gain comes from two pairs of types (Neo then Dana, Nana then Yosefa); without them the other reply opportunities lose on average. This is a timing pattern among labeled whistle types, not evidence that one dolphin answered another.

Plan, written and committed before any whistle sequence was looked at: [h6-whistle-replies-plan.md](../../experiments/h6-whistle-replies-plan.md). Script: [h6_whistle_replies.py](../../experiments/h6_whistle_replies.py) (about 2 s, deterministic). Data: `labels.csv` of the OpenWhistle classification (unbalanced) export, revision 1026daf811, the seven signature types only. Unit: an opportunity, a labeled signature whistle A whose next labeled signature whistle B in the same session starts no later than A's end plus W. Sessions are the unit of uncertainty. Lifts were fit on train only; validation only chose W; test was scored once.

### Counts

| Split | Sessions | Signature whistles | Opportunities W=2 (self-repeats) | W=5 | W=10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 145 | 5,338 | 2,463 (1,906) | 3,155 (2,391) | 3,613 (2,708) |
| validation | 54 | 1,143 | 442 (334) | 608 (451) | 712 (525) |
| test | 62 | 1,143 | 465 (348) | 612 (463) | 720 (539) |

Every session has at least one signature whistle. No two signature rows share session, onset and offset. Validation and test have identical counts per type (the published split appears to balance them), but different sessions. About three quarters of opportunities are self-repeats (B = A).

### Choosing W on validation

| W (s) | Validation opportunities | Gain (a), bits | Reply opportunities | Gain (b), bits |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 442 | +0.449 | 108 | **+0.229** |
| 5 | 608 | +0.408 | 157 | +0.181 |
| 10 | 712 | +0.373 | 187 | +0.155 |

W = 2 s was chosen.

### Test, scored once (W = 2 s)

| Score | Opportunities | Sessions | Mean gain, bits | Session bootstrap 95% | Shuffle null median | Null 97.5th | Percentile below |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| (a) all, M1 vs M0 | 465 | 47 | +0.456 | +0.317 to +0.620 | | | |
| **(b) replies, M1 vs M0** | 117 | 38 | **+0.280** | **+0.092 to +0.477** | −0.165 | −0.089 | 100.0 |
| (b) replies, M0′ × lift′ vs M0′ (stricter) | 117 | 38 | +0.148 | +0.021 to +0.281 | | | |
| (b) replies, M0′ × session lift vs M0′ | 117 | | +0.173 | | | | |

Sensitivity, not part of the verdict: test (b) is +0.273 bits at W = 5 s (149 opportunities, +0.136 to +0.405) and +0.251 at W = 10 s (181, +0.126 to +0.384). Leaving one test session out keeps (b) between +0.236 (without Exp_14_Jan_2020_0945am) and +0.314; it never reaches 0. 22 of the 38 sessions with reply opportunities have a positive mean gain.

The shuffle null sits below zero because the fitted lifts are wrong for random pairings; the null shows that the lifts carry real ordering information, not that a zero gain would be chance.

### Strongest train lifts (W = 2 s)

| A then B | Observed | Expected from session base rates | Lift (add-1) |
| --- | ---: | ---: | ---: |
| Nana then Yosefa | 41 | 23.0 | 1.75 |
| Neo then Dana | 46 | 28.8 | 1.58 |
| Dana then Neo | 32 | 22.2 | 1.43 |
| Neo then Nana | 2 | 37.8 | 0.08 |
| Luna then Shy | 1 | 19.4 | 0.10 |
| Nana then Luna | 8 | 53.4 | 0.17 |

Every type repeats itself more than base rates predict (self lifts 1.54 for Luna to 4.39 for Shy). Most other pairs have lifts well below 1: within 2 s, a different type follows less often than base rates say, so much of the model's skill is knowing which types rarely follow which.

### Where the test gain comes from (reply pairs, test)

| A then B | Test count | Expected under M0 | Train lift | Summed gain, bits |
| --- | ---: | ---: | ---: | ---: |
| Neo then Dana | 16 | 6.0 | 1.58 | +23.6 |
| Nana then Yosefa | 10 | 2.3 | 1.75 | +19.9 |
| Luna then Nikita | 15 | 5.4 | 0.48 | +9.6 |
| Dana then Neo | 10 | 7.7 | 1.43 | +3.5 |
| Nikita then Luna | 12 | 10.2 | 0.53 | +2.1 |
| Neo then Nana | 3 | 4.0 | 0.08 | −7.2 |
| Neo then Luna | 4 | 7.8 | 0.22 | −4.1 |
| Nana then Luna | 2 | 5.9 | 0.17 | −3.0 |

The total is +32.7 bits over 117 opportunities. Neo then Dana and Nana then Yosefa together give +43.5 bits; the other 91 reply opportunities sum to −10.8 bits (−0.118 per opportunity, a post hoc breakdown). Both pairs also run the other way at above-base rates on train (Dana then Neo 1.43, Yosefa then Nana 1.22). In 26 of the 117 test reply opportunities, B starts before A ends, so these are often overlapping whistles, not turns.

### Counterexamples

- Neo then Nana happened 3 times in test although train made it nearly forbidden (lift 0.08), costing 7.2 bits; Neo then Luna and Nana then Luna also cost more than 3 bits each.
- 16 of 38 test sessions have a negative mean gain, for example Exp_16_Dec_2019_1345pm (4 reply opportunities, −0.70 bits each) and Exp_10_Mar_2020_0845am (2, −1.44).
- Luna then Nikita gains 9.6 bits though its lift is below 1: in the six-way renormalization, Luna's other lifts are lower still. The gain says "not the others" more than "Nikita in particular".

### Annotation density (descriptive)

| Split | Set | Gaps | Median gap (s) | 90th pct (s) | ≤ 2 s | ≤ 10 s | Whistles per session (median) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| train | all labeled | 5,703 | 3.1 | 107 | 41.6% | 68.9% | 33 |
| test | all labeled | 1,191 | 3.8 | 153 | 38.0% | 66.2% | 14 |
| test | signature | 1,081 | 4.1 | 167 | 36.3% | 65.5% | 10 |

Gaps are onset to next onset of labeled whistles within a session. Labels come in tight clusters separated by minutes of nothing labeled, in sessions of about 55 minutes.

### Limits

- **Label coverage is the strongest limit.** A median 10 labeled signature whistles per test session in about 55 minutes cannot be every whistle. "Next labeled" is not "next whistle": a whistle between A and B may be unlabeled, and annotators may have labeled clusters selectively (for example, clear exchanges, or whistles they could tell apart). This test could not restrict itself to fully annotated stretches, as the track's design asks, because OpenWhistle does not say which stretches are complete.
- **A signature type is a label, not a verified caller.** If Neo's and Dana's whistles (or Nana's and Yosefa's) are sometimes confused, a self-repeat would look like a reply. The two pairs that carry the result run both ways, which fits confusion, an exchange, or two animals that stay close and whistle together.
- **Association, not reply.** Two dolphins that swim together may whistle within seconds of each other without either responding. The ±60 s base removes minute-scale co-activity but not second-scale closeness. One hydrophone cannot show who heard what. A timing pattern alone passes no check from the reply stage onward.
- **Not run:** the track's whole-sequence time-shift null, and any check on a second population.

### Next test

Shift one type's whole whistle sequence against the others within each session (keeping its own bout timing) and ask whether Neo then Dana and Nana then Yosefa within 2 s survive; then check whether those two pairs are confusable by contour (OpenWhistle f0 tracks) and whether they are animals known to associate (Dolphin Reef records, via the stewards).

## Round three: timing and direct reading (H10, 2026-12-22)

**Question.** H6's reply gain rests on Neo then Dana and Nana then Yosefa. Are these exchanges between two animals, one compound whistle split into two labels, or two types that are simply busy at the same times? This round reads the labels and the sound directly: counts, gaps, time shifts and our own spectrograms; no classifier, embedding or trained model, and no `f0.csv`.

Plan, committed before any of this round's tables or spectrograms were made: [h10-pair-timing-plan.md](../../experiments/h10-pair-timing-plan.md) (commit 49a53e8). Script: [h10_pair_timing.py](../../experiments/h10_pair_timing.py) (deterministic, seed 20261222). Per-pair notes: [h10-pair-reading.csv](../../experiments/h10-pair-reading.csv). Data: OpenWhistle classification (unbalanced) export, revision 1026daf811 ([S01](../../SOURCES.md#s01)), `labels.csv` (SHA-256 55fd5fe3…) for all 8,354 labeled whistles in all 261 sessions, and the wav clips of the 50 pairs that were read. **Exploratory** about which pairs: they were picked in H6 from the same recordings. The new parts are the time-shift null and the direct reading.

**Unit.** A pair is a labeled A whistle whose first B whistle starting after A's onset starts no later than A's offset + 2 s (each A counted once). Gap = B onset − A offset; negative means the label boxes overlap. The null shifts all of B's onsets in a session by one common circular offset, uniform over the session, A fixed, 2,000 times.

### Verdict by the plan's rules

| Pair | Count > null 97.5th | Gap IQR ≥ 0.2 s | Overlap ≤ 25% | Reverse > its null median | Two-part rules (|gap| < 0.15, IQR < 0.1, order ≥ 90%, SNR) | **Verdict** |
| --- | --- | --- | --- | --- | --- | --- |
| Neo then Dana | yes (74 vs 97.5th 9) | yes (0.665) | yes (2.7%) | yes (47 vs median 3) | no, no, no, yes | **exchange** |
| Nana then Yosefa | yes (70 vs 97.5th 9) | yes (0.752) | **no (30.0%)** | yes (34 vs median 1) | no, no, no, yes | **inconclusive** |

Shared bouts (count at or below the null's 97.5th) is rejected for both. The two-part whistle rule fails for both on gap size, gap spread and order. Read the exchange verdict with the caveats under "How strong the null is" and "Limits": the rule asked for a timing pattern, and a timing pattern among signature labels is not two animals taking turns.

### Counts against the shift null

| Role | A then B | Observed | Null median | Null 2.5th to 97.5th | Percentile below | Observed / null median |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| main | Neo then Dana | 74 | 3 | 0 to 9 | 100.0 | 24.7 |
| reverse | Dana then Neo | 47 | 3 | 0 to 9 | 100.0 | 15.7 |
| control | Luna then Nana | 22 | 5 | 0 to 16 | 99.2 | 4.4 |
| main | Nana then Yosefa | 70 | 1 | 0 to 9 | 100.0 | 70.0 |
| reverse | Yosefa then Nana | 34 | 1 | 0 to 8 | 100.0 | 34.0 |
| control | Dana then Nikita | 11 | 1 | 0 to 4 | 100.0 | 11.0 |

Controls were chosen by rule: the other signature type with the closest whistle count to A, then the remaining type closest to B (Neo 2,239 → Luna 2,934; Dana 335 → Nana 521; Nana 521 → Dana 335; Yosefa 626 → Nikita 888).

![Observed counts against the shift null](../../assets/figures/h10/null-distributions.png)

### Gaps, order and SNR

| A then B | Pairs | Sessions | Gap median (s) | Gap q25 to q75 (IQR) | Overlap share | A-then-B share of joint | B whistles with A just before | Pair abs SNR diff | Random A × B |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Neo then Dana | 74 | 45 | +1.130 | +0.830 to +1.495 (0.665) | 0.027 (2) | 0.612 (74 of 121) | 75 of 335 (22%) | 3.98 dB | 5.14 dB |
| Dana then Neo | 47 | 30 | +0.928 | +0.562 to +1.161 (0.599) | 0.085 (4) | 0.388 | 53 of 2,239 (2%) | 4.17 dB | 4.78 dB |
| Nana then Yosefa | 70 | 41 | +0.261 | −0.092 to +0.660 (0.752) | 0.300 (21) | 0.673 (70 of 104) | 72 of 626 (12%) | 2.72 dB | 4.22 dB |
| Yosefa then Nana | 34 | 17 | +0.548 | −0.078 to +0.840 (0.918) | 0.294 (10) | 0.327 | 32 of 521 (6%) | 2.34 dB | 4.21 dB |

| Pairs | n | < 0 s | 0 to 0.5 | 0.5 to 1 | 1 to 1.5 | 1.5 to 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Neo then Dana | 74 | 2 | 1 | 26 | 27 | 18 |
| Dana then Neo | 47 | 4 | 8 | 17 | 12 | 6 |
| Nana then Yosefa | 70 | 21 | 26 | 10 | 9 | 4 |
| Yosefa then Nana | 34 | 10 | 5 | 11 | 3 | 5 |
| Neo then its next Neo | 758 | 176 | 284 | 150 | 74 | 74 |
| Nana then its next Nana | 175 | 41 | 79 | 33 | 11 | 11 |

![Gap histograms](../../assets/figures/h10/gap-histograms.png)

- **Neo then Dana has a floor.** Only 3 of 74 Dana whistles start within 0.5 s of Neo's end, although Neo's own repeats within 2 s follow at a median gap of 0.26 s. Dana starts 0.5 to 2 s after Neo, most often about a second. The pattern holds in each split (median gap +1.01 s train, +1.25 validation, +1.22 test) and without the busiest session (69 pairs, +1.13 s).
- **27 of the 74 Neo then Dana pairs continue with Neo again within 2 s** (Neo, Dana, Neo). For Nana then Yosefa it is 13 of 70.
- **Nana then Yosefa is mostly back to back.** 47 of 70 gaps are below 0.5 s, 21 of them negative. 15 of the 70 pairs come from one session (Exp_06_Dec_2019_1245pm); without it the overlap share is still 29% (55 pairs, median gap +0.21 s).
- **SNR differences within pairs are smaller than between random A and B whistles of the same sessions** for both pairs. This was a part of the two-part rule, but it is a weak cue: noise and distance change slowly, so any two whistles a second apart share conditions.

### How strong the null is (descriptive, not part of the verdict)

The circular shift breaks every link between B's timing and A's except the session they share. Against it, **33 of the 42 ordered pairs of signature types** beat their 97.5th percentile, including both controls. Labeled whistles come in bursts within a session, and any two types that are both labeled in a burst look linked. A sensitivity null that moves B only 5 to 60 s either way (keeps minute-scale co-activity; not in the plan) still leaves 26 of 42 above their 97.5th. The two pairs still stand out: under the local null Neo then Dana is 74 against a mean of 20.0 (97.5th 29), Nana then Yosefa 70 against 14.6 (97.5th 24), and among the ordered pairs with at least 10 observed, the two pairs and their reverses are four of the five highest observed-to-null-mean ratios (Nana then Yosefa 39.7, Yosefa then Nana 22.0, Neo then Dana 19.9, Nikita then Dana 14.0, Dana then Neo 13.5). Rarer pairs can have higher ratios on a handful of whistles (Shy then Yosefa 31.3 on 8). So "beats the null" says little; the size of the excess and its shape are what single these pairs out. Full table: script output; percentiles: [all-pairs-percentile.png](../../assets/figures/h10/all-pairs-percentile.png).

### What the pairs look like (25 random pairs each)

Spectrograms of A's and B's clips (scipy STFT, 1,024-sample Hann window, 87.5% overlap, 2 to 22 kHz) drawn on one time axis at their real onsets. The clips hold only the labeled box, so the audio between two non-overlapping whistles cannot be seen. Where boxes overlap, the shared audio is the same recording: the overlapping samples correlate at 0.98 to 1.00 within 5 samples of the expected alignment for all 8 overlapping pairs read.

**Neo then Dana: two different whistles, in a fixed order, about a second apart.** 25 of 25 pairs are two separate sounds. Neo's whistle is a short climb to about 10.5 kHz, a slow fall, then a step down to a flat tone near 7.5 kHz (often with its harmonic near 14 to 20 kHz). Dana's is a long downsweep from about 16 kHz to about 9 kHz; when the clip catches its start it opens with a fast upsweep from about 6 to 16 kHz and a short plateau. Dana starts 5 to 10 kHz above where Neo ended, so the two do not join into one contour. Both shapes are very stereotyped from pair to pair. In plain terms: you would hear a "whee-oo" at mid pitch, a beat of about a second, then a high falling "eeeoww".

![Neo then Dana, pairs 1 to 5](../../assets/figures/h10/pairs-neo-dana-1.png)

**Nana then Yosefa: three different things under one label pair.**
- 19 of 25 are two separate sounds, mostly back to back (14 of the 19 gaps under 0.5 s; one, NAYO16, has touching boxes but no overlapping sound). Nana's whistle is a slow rise from about 7 to 10 kHz, then a quick rise to about 16 kHz, a short plateau or arch and a drop; Yosefa's is a slow, nearly straight rise from about 6 to 7 kHz to 10 to 12 kHz, sometimes with an upturn at the end. **Yosefa's whistle looks like the first half of Nana's.**
- In 3 of those 19 (NAYO05, NAYO06, NAYO10) the whistle labeled Yosefa has Nana's full shape: slow rise, arch to about 16 kHz, drop. One of these Yosefa clips (index 1265) is matched by two different Nana whistles.
- 6 of the 7 overlapping pairs read are **one contour carrying both labels**: the Yosefa box sits on the tail (or, in NAYO22, most) of a contour that the Nana box also holds, and holds nothing new. The seventh (NAYO16) is two sounds whose boxes touch: Yosefa's contour starts about 0.06 s after Nana's ends. Dataset-wide, 18 box pairs labeled Nana and Yosefa share at least half of the shorter box (104 such pairs over all type combinations, 18 Luna and Nikita, 16 Luna and NSW_1).

![Nana then Yosefa, pairs 21 to 25 (four of the five overlap)](../../assets/figures/h10/pairs-nana-yosefa-5.png)

Other things seen: one Neo box (NEDA19) holds the tail of a Neo whistle followed by a different rising sweep to about 15 kHz; one Dana box (NEDA15) starts 0.7 s before Dana's contour and holds a separate fast upsweep; one Nana box (NAYO14) has a third, falling whistle crossing Nana's. Box edges do not always match the sound.

### How the dolphins' whistling is laid out (descriptive)

Rasters of every labeled whistle by type for the two sessions with most labels (Exp_04_Jan_2020_1345pm, 195; Exp_12_Dec_2019_1045am, 164) and the session at the median count (Exp_02_Mar_2020_1145am, 25), whole session and densest minute, plus the densest minute of each pair's busiest session.

![Rasters, whole sessions](../../assets/figures/h10/raster-sessions.png)
![Rasters, densest minute](../../assets/figures/h10/raster-densest-minute.png)
![The busiest session of each pair](../../assets/figures/h10/raster-pair-sessions.png)

- Labels come in bursts of a few minutes separated by long unlabeled stretches. Within a burst one type usually dominates and repeats every 1 to 5 s (17 Neo whistles in 41 s in Exp_04_Jan_2020_1345pm; Luna boxes almost end to end).
- In Exp_01_Feb_2020_1545pm Neo whistles every 4 to 10 s for about a minute and Dana starts 0.86 to 1.56 s after three of the nine Neo whistles. In Exp_06_Dec_2019_1245pm Nana repeats every 1 to 2 s for a minute with Yosefa boxes slotted between or on top of Nana's.

Repeat or switch, next labeled whistle in the same session:

| Type | Whistles | Next within 2 s | Same type | Expected from session mix |
| --- | ---: | ---: | ---: | ---: |
| Luna | 2,934 | 1,570 | 0.853 | 0.578 |
| Neo | 2,239 | 929 | 0.804 | 0.512 |
| Nikita | 888 | 325 | 0.643 | 0.270 |
| Yosefa | 626 | 202 | 0.406 | 0.150 |
| Nana | 521 | 266 | 0.620 | 0.253 |
| Dana | 335 | 120 | **0.200** | 0.108 |
| Shy | 81 | 26 | 0.346 | 0.057 |
| NSW_1 | 658 | 344 | 0.785 | 0.273 |

Every type repeats itself more than its session share predicts, but Dana hardly repeats (20% of its quick follow-ups are Dana; Luna 85%, Neo 80%). Dana is the one signature type that mostly appears singly, and 22% of Dana whistles have a Neo whistle just before. S01 lists five dolphins (Luna, Nana, Nikita, Neo and Yosefa) but seven signature types; this repository has not found who Dana and Shy are.

### Counterexamples

- 3 of 74 Neo then Dana pairs break the 0.5 s floor (gaps −0.399, −0.077 and +0.124 s), and NEDA15, one of the two overlaps, overlaps only by box, not by sound.
- Dana then Neo has no comparable floor: 12 of 47 gaps are below 0.5 s.
- 9 of the 25 Nana then Yosefa pairs read are not two typical whistles: 6 are one contour with two labels, and in 3 the Yosefa clip has Nana's shape (two of those share one clip).
- Luna then Nikita (111 pairs, 8.6 times its null mean) is the most frequent cross-type pair and was not among H6's carriers; its gaps are spread from overlap to 2 s.

### What the data can't answer

- **Who whistled.** A signature type is a label. Neo then Dana fits two animals taking turns, and also one animal producing its own whistle and then another whistle type (for example a copy of an absent animal's signature) a second later. Dana's rarity, its few self-repeats and its tie to Neo make the second reading live. Nana then Yosefa fits two animals with similar whistles, one animal with two variants, and labels that disagree on one sound.
- **What happened in the gap.** Clips contain only labeled boxes; an unlabeled whistle between A and B is invisible, and a gap is not silence.
- **Whether box overlap is sound overlap.** 176 of 758 Neo-to-next-Neo gaps are negative, which one animal cannot produce with one whistle at a time, so box overlap is a weak stand-in for overlapping sound. The plan's overlap rule therefore partly measures annotation habits; for Nana then Yosefa the reading shows most overlaps are one sound with two labels, which none of the three explanations predicted.
- **Held-out confirmation.** The pairs were chosen in H6 on these recordings; the verdicts are exploratory. Confirmation needs other sessions or a later year of the same animals.

### Next test

Rerun on OpenWhistle's unlabeled later recordings with a fixed, non-learned contour template for Neo and Dana (built by hand from these 25 pairs) and ask whether the about-1-s Neo then Dana spacing and the 0.5 s floor hold in sessions never used here; ask the stewards who Dana and Shy are and how overlapping boxes of two types were meant (one sound or two).

## Continuous audio (H14, 2026-12-22)

**Verdict: inconclusive.** In 2019 and 2020, a Neo whistle is followed by a Dana whistle within 2 s far more often than another type is, even in audio searched by one fixed rule. But Dana comes *before* Neo about as often as after, so Neo's whistle marks a moment when Dana's is near; it is not shown to set it off. After 2020 the rule cannot be tested, because Dana's whistle was not found.

**Question.** H6 and H10 found Neo then Dana on 261 labeled sessions, chosen and tested on the same recordings, with unlabeled sound invisible. Does it hold in recordings from 2021 to 2024, and in the stretches nobody labeled? The rival is that both types occur in the same busy moments, which predicts no preferred order.

Plan and two dated amendments, all committed before the scores they govern: [h14-neo-dana-later-years-plan.md](../../experiments/h14-neo-dana-later-years-plan.md) (commits fb054a2, 2da5c66, 0f1164c, under the earlier name H12). Data: the continuous segments of OpenWhistle Pretraining and, for templates, the labeled training clips ([S01](../../SOURCES.md#s01)). Detector: contour templates, no neural network; about half of the labeled Neo clips and 34 to 44% of the labeled Dana clips are found, and none of the 672 Neo clips was called Dana or the 100 Dana clips Neo.

### 2021 to 2024: Dana is missing

| Year | Segments | Hours | Neo per hour | Dana per hour | Luna | Nana | Yosefa | Clear contours rising / falling |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2019 | 119 | 0.37 | 83.4 | 10.8 | 67.2 | 29.6 | 40.3 | 0.35 / 0.41 |
| 2020 | 179 | 0.44 | 162.7 | 13.6 | 63.3 | 54.2 | 74.6 | 0.35 / 0.40 |
| 2021 | 1,820 | 7.48 | 3.9 | 0.0 | 4.4 | 220.8 | 393.4 | 0.82 / 0.07 |
| 2023 | 1,055 | 3.34 | 2.7 | 0.9 | 6.0 | 180.6 | 383.7 | 0.64 / 0.16 |
| 2024 | 197 | 0.49 | 4.1 | 0.0 | 8.1 | 126.0 | 404.4 | 0.77 / 0.15 |

The three Dana detections of 2023 are false by eye. Under the plan's rule this part is **inconclusive: too few Dana whistles**. No pair or order score was computed on these years. The last column uses no templates: it traces the clearest contour in 1.2 s windows and asks whether it ends more than 1 kHz higher or lower, so the shift from falling to rising whistles does not come from the detector. The detector is also not blind after 2020; it finds clear runs of Neo in 2021.

This is exploratory, and **it does not show that Neo or Dana left or changed their whistles**. The later recordings may come from other hydrophones, places or times of day, or have been selected differently, and Nana and Yosefa here mean "rising sweep like that type", not a verified dolphin.

### 2019 and 2020: near Neo, in no clear order

2,340 segments (6.4 h) from the unused `train` split, scored once: 576 Neo and 117 Dana detections. These come from the same months as the labeled sessions and may contain the same whistles, so this is not independent confirmation.

| Score | Observed | Comparison | Passes |
| --- | --- | --- | --- |
| **P1** Neo whistles followed by Dana within 2 s | 44 of 576 (7.6%); other types 10 of 2,344 (0.4%) | shuffling types within recording blocks: median 34, 97.5th percentile 39 | **yes** (above every draw) |
| **P2** Dana after against before Neo | 44 after, 37 before | log ratio +0.17, 95% interval −0.09 to +0.50 (30 blocks) | **no** |
| P1, shuffling only within a segment (not in the verdict) | 44 | median 41, 97.5th percentile 44 | no |
| P1 as first planned, shifting Dana within a segment (dropped before scoring, no power) | 44 | median 42, 97.5th percentile 49 | no |
| P3 median gap from Neo's end to Dana's start | 1.19 s (quartiles 1.03 to 1.43), none under 0.5 s | H10: 1.13 s | descriptive |

P2 is a miss, not a refutation: the interval still includes H10's own imbalance (74 to 47, log ratio 0.45), so the planned failure rule is not met.

**Every counted pair was read by eye** (63 Dana whistles; 18 have a Neo on both sides). In all 63 both whistles are what the detector says, so the scores with confirmed pairs only are the same. In several cases marked "before only" or "after only", a Neo whistle the detector missed is visible on the other side.

![All 63 Dana whistles within 2 s of a Neo whistle, 2019 and 2020](../../assets/figures/h14/pairs-2019-2020.png)

### Trying to break it (exploratory, after the score)

- **One block at a time removed:** P1 stays at or above the 99.8th percentile.
- **Cut segments:** with only Dana whistles that have 3 s of audio on both sides, 18 come after Neo and 16 before (+0.11, −0.24 to +0.61).
- **Window:** 1.5 s gives 36 to 32 (+0.12, −0.20 to +0.53). **3 s gives 59 to 44 (+0.29, +0.12 to +0.51), which would have passed.** The window was fixed at 2 s in advance, so this does not count, but it is a reason not to call order disproved.
- **Dana sits inside Neo's runs.** 37 times a Dana falls between two Neo whistles, with a median silence of 1.43 s before it and 1.19 s after. Neo's next whistle then starts 5.0 s after the last one, against 1.8 s in other cases. Of 32 Dana whistles with 4 s of audio on both sides, 16 have a Neo on both sides and 5 on neither. (Missed Neo whistles inflate the 5.0 s.)
- **They almost never overlap:** 1 of 117 Dana detections overlaps a Neo.

### What this changes

H10 called this pair an "exchange". The better description is **a Dana whistle placed inside a run of Neo whistles**, with a pause of about a second on each side. Two animals taking turns would do this. So would one animal that whistles Neo's type, then Dana's, then Neo's again; the near absence of overlap fits both. The stricter shuffle also shows that, within a few seconds of audio, the pairing says little beyond both types being present.

### Limits

- Same pod, same site and, for the scored part, the same months as H6 and H10.
- A type is a contour match, not a caller, and one hydrophone cannot separate two animals from one.
- The detector misses at least half of the labeled Neo and Dana whistles. That lowers counts and hides neighbors, but it applies equally before and after.
- Blocks are inferred from increasing start times, because the dataset names no sessions.
- The later years were sampled (3,072 of 29,142 segments from 2021 onward), not searched in full.
- Nana then Yosefa was not tested: this detector's confusion of those two types would shrink the known order effect from +0.76 to about 0.03.

### Next test

Decide between one animal and two. That needs the caller's position: recordings of 2019 and 2020 with two or more synchronized hydrophones, or the stewards' notes on who was present. If Neo and Dana whistles in the same run come from clearly different places, turn-taking stays alive; if they come from one place each time, it is one animal's sequence. Ask the stewards too who Dana is and why its whistle is missing after 2020.
