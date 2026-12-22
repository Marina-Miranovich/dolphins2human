---
id: T02
title: Whistle replies, does one dolphin's whistle predict the next dolphin to whistle?
needs: A reply forecast that beats each dolphin's own whistle rate and a within-session time-shift null, on sessions not used to choose the window.
---
# T02 · Whistle replies

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. This is the first listener question. Tested once on OpenWhistle test sessions (H6, 2026-12-21): supported by the plan's rule, a small gain over session base rates that rests on two pairs of signature types; see [Result 2026-12-21](#result-2026-12-21).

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

## Round four: unanswered signature whistles and time-reversal control (H17, 2026-12-22)

**Question.** When signature type A whistles inside an active multi-type stretch (another signature type B ≠ A started 10 to 60 s earlier), does going unanswered for the last `C = 10 s` make dolphin A repeat its own signature sooner (contact-call persistence, `D < 0`) or fall silent for the next `H = 10 s` (conversation quit, `D > 0`)? Adapted from `whales2human` T-1317 ([S10](../../SOURCES.md#s10)) with an exact time-reversal control (`t -> recording_duration − t`, `D = F − R`) and a 200-world planted-reaction calibration.

**Verdict: inconclusive, by the plan's rule.** On the 116 held-out OpenWhistle sessions (`validation + test` pooled, scored once; 802 forward active opportunities across 82 sessions, 47 with both unanswered and answered whistles), raw stop rates look like a large contact-call effect: 43.8% (255/582) after unanswered whistles versus 64.1% (141/220) after answered whistles, giving a within-session raw contrast `F_raw = −0.1456` (95% bootstrap CI −0.2504 to −0.0376, `p_F = 0.0141`). **Reading the exact same sessions backwards in time produces an even stronger negative contrast:** `R_raw = −0.2029` (−0.3240 to −0.0705; raw backward stop rates 43.8% vs 65.6%), leaving `D_raw = F_raw − R_raw = +0.0573` (`p_D = 0.4341`). After adjusting for a history baseline fitted strictly on `train` (own last gap, own prior 60 s count, other-type count in `[10, 60)` s, burst elapsed time, session progress, and signature-type indicators), forward `F = −0.0389` (−0.1217 to +0.0499, `p_F = 0.3934`), backward `R = −0.0936` (−0.1940 to +0.0119), and **`D = F − R = +0.0547` (95% CI −0.0576 to +0.1735, `p_D = 0.3582`)**. Neither contact-call persistence nor conversation quit is supported; the verdict is **inconclusive** (rather than refuted) because `|D| = 0.0547` exceeds the pre-registered 0.05 equivalence bound and the 200-world calibration shows `SD(D) = 0.061` with low power for conversation-quit reactions on these sparse held-out sessions, though large contact-call repeat reactions (≥15% stop-to-repeat conversion) are strongly incompatible with the data (`TailVsObs <= 0.025`).

Plan, committed before any `validation` or `test` sequence was inspected: [h17-unanswered-whistles-plan.md](../../experiments/h17-unanswered-whistles-plan.md) (commit `4cd0b72`). Frozen script, committed before scoring held-out sessions: [h17_unanswered_whistles.py](../../experiments/h17_unanswered_whistles.py) (commit `b4b2fdf`; ~32 s, deterministic, seed `20261222`). Data: OpenWhistle classification (unbalanced) export, revision `1026daf811` ([S01](../../SOURCES.md#s01)), `labels.csv` only (SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`), seven signature types only. Exact involution check on `train`: `max |Fwd(mirror) − Rev(orig)| = 0.00e+00`. Independent zero-shared-code plain-loop recount inside the script matches all counts and `F`, `R`, `D` (raw and adjusted) to `5.551e-17`.

### Primary counts and scores (`C = 10 s`, `H = 10 s`, `P = 60 s`, `M = 60 s`)

| Split / direction | Opportunities | Active sessions | Qualifying (both) | Unanswered (stops, rate) | Answered (stops, rate) |
| --- | ---: | ---: | ---: | ---: | ---: |
| train, forward | 2,063 | 128 | 92 | 1,363 (548, 0.4021) | 700 (375, 0.5357) |
| train, backward | 1,915 | 128 | 95 | 1,228 (535, 0.4357) | 687 (366, 0.5328) |
| held-out, forward | 802 | 82 | 47 | 582 (255, 0.4381) | 220 (141, 0.6409) |
| held-out, backward | 765 | 81 | 49 | 541 (237, 0.4381) | 224 (147, 0.6562) |

| Estimator (116 held-out sessions) | Forward `F` (95% CI) | `p_F` | Backward `R` (95% CI) | Net `D = F − R` (95% CI) | `p_D` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Raw within-session | −0.1456 [−0.2504, −0.0376] | 0.0141 | −0.2029 [−0.3240, −0.0705] | +0.0573 [−0.0813, +0.2000] | 0.4341 |
| **History-adjusted (primary)** | **−0.0389 [−0.1217, +0.0499]** | **0.3934** | **−0.0936 [−0.1940, +0.0119]** | **+0.0547 [−0.0576, +0.1735]** | **0.3582** |
| Equal-session weighted | −0.0575 (17 pos / 30 neg of 47) | | −0.1165 (18 pos / 31 neg of 49) | +0.0589 | |
| Within-`(session × type)` | +0.0052 (52 strata) | | −0.0876 (68 strata) | +0.0927 | 0.2568 |
| No-type history model | −0.0625 | 0.1991 | −0.1216 | +0.0591 [−0.0554, +0.1865] | 0.3440 |

- **Split consistency:** `validation` (54 sessions, 396 Fwd) gives `F = −0.0924`, `R = −0.0497`, `D = −0.0427` (`p_D = 0.6147`); `test` (62 sessions, 406 Fwd) gives `F = +0.0133`, `R = −0.1439`, `D = +0.1571` (`p_D = 0.0554`). The two halves pull in opposite directions.
- **Held-out log-likelihood:** adding `unanswered` to the history model gains +0.00017 bits/opportunity in forward time, less than the +0.00223 bits/opportunity gained in backward time.
- **Leave-one-session-out (116 folds):** `D` stays between `+0.0307` (without `Exp_09_Dec_2019_1245pm`) and `+0.0739` (without `Exp_05_Dec_2019_0945am`); 116 of 116 folds are positive.

### Per-signature-type breakdown (held-out, `C = 10 s`, `H = 10 s`)

| Signature type | Fwd opps (Un / An) | Raw stop rate (Un / An) | Rev opps | `F_adj` | `R_adj` | `D_adj` | `p_D` | Qualifying sessions (F / R) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SW_Dana | 49 (14 / 35) | 0.929 / 0.886 | 63 | +0.2542 | +0.3116 | −0.0574 | 0.5711 | 6 / 7 |
| SW_Luna | 321 (258 / 63) | 0.283 / 0.413 | 276 | +0.0132 | −0.0754 | +0.0886 | 0.4793 | 16 / 17 |
| SW_Nana | 45 (29 / 16) | 0.690 / 0.750 | 48 | −0.3024 | −0.3349 | +0.0324 | 0.8746 | 3 / 5 |
| SW_Neo | 230 (191 / 39) | 0.419 / 0.538 | 203 | −0.1001 | −0.1113 | +0.0112 | 0.9574 | 17 / 15 |
| SW_Nikita | 92 (55 / 37) | 0.636 / 0.622 | 94 | +0.3065 | −0.0880 | +0.3945 | 0.0712 | 7 / 13 |
| SW_Yosefa | 58 (31 / 27) | 0.968 / 0.926 | 66 | +0.0137 | −0.1537 | +0.1674 | 0.2973 | 3 / 8 |

None of the six common signature types reaches `p_D <= 0.05`. `SW_Shy` has 7 forward opportunities (4 unanswered, 3 answered, all 7 stopped) across 0 sessions containing both cue states (`F_adj` and `D_adj` undefined; 15 backward opportunities across 3 qualifying sessions, `R_adj = −0.3897`).

### Window sensitivity (`C in {5, 10, 15, 20}` s × `H in {10, 30, 60}` s)

| `C` (s) | `H` (s) | Fwd / Rev opps | `F_raw` | `R_raw` | `D_raw` | `F_adj` | `R_adj` | `D_adj` | `p_D` |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 10 | 917 / 896 | −0.1495 | −0.2286 | +0.0791 | −0.0161 | −0.0935 | +0.0774 | 0.1468 |
| 5 | 30 | 917 / 896 | −0.1729 | −0.1854 | +0.0125 | −0.0243 | −0.0425 | +0.0182 | 0.7399 |
| 5 | 60 | 917 / 896 | −0.1306 | −0.1631 | +0.0325 | +0.0184 | −0.0237 | +0.0421 | 0.3897 |
| **10** | **10** | **802 / 765** | **−0.1456** | **−0.2029** | **+0.0573** | **−0.0389** | **−0.0936** | **+0.0547** | **0.3582** |
| 10 | 30 | 802 / 765 | −0.1753 | −0.2195 | +0.0442 | −0.0568 | −0.1014 | +0.0446 | 0.4649 |
| 10 | 60 | 802 / 765 | −0.1432 | −0.2110 | +0.0678 | −0.0289 | −0.0991 | +0.0703 | 0.2244 |
| 15 | 10 | 745 / 691 | −0.1224 | −0.1794 | +0.0570 | −0.0404 | −0.0532 | +0.0128 | 0.8062 |
| 15 | 30 | 745 / 691 | −0.1619 | −0.1869 | +0.0250 | −0.0648 | −0.0471 | −0.0177 | 0.7335 |
| 15 | 60 | 745 / 691 | −0.1413 | −0.1703 | +0.0290 | −0.0458 | −0.0371 | −0.0087 | 0.8926 |
| 20 | 10 | 666 / 625 | −0.0966 | −0.2043 | +0.1077 | −0.0286 | −0.0640 | +0.0354 | 0.5385 |
| 20 | 30 | 666 / 625 | −0.1720 | −0.2070 | +0.0351 | −0.0903 | −0.0513 | −0.0390 | 0.4765 |
| 20 | 60 | 666 / 625 | −0.1524 | −0.2056 | +0.0532 | −0.0726 | −0.0535 | −0.0191 | 0.7389 |

Note: the primary `(10, 10)` row reports `p_D = 0.3582` from 20,000 direction-flips (`0.3655` in the 5,000-flip grid pass). All 12 cells have `p_D >= 0.1468`, and `D_adj` changes sign between `C = 10 s` and `C = 15–20 s`.

### 200-world planted-reaction calibration (116 held-out timelines, `C = 10 s`, `H = 10 s`)

| Planted reaction | Mean `F` | Mean `R` | Mean `D` | `SD(D)` | False alarm / power (`p_D <= 0.05`) | Share of worlds as extreme as obs `D` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% (null) | −0.0650 | −0.0683 | +0.0033 | 0.0609 | 0.045 (false alarm) | 0.380 (`\|D\| >= 0.0547`) |
| +5% quit | −0.0367 | −0.0637 | +0.0270 | 0.0560 | 0.065 | 0.735 (`D <= +0.0547`) |
| +10% quit | −0.0135 | −0.0536 | +0.0401 | 0.0579 | 0.105 | 0.635 (`D <= +0.0547`) |
| +15% quit | +0.0114 | −0.0560 | +0.0674 | 0.0666 | 0.240 | 0.440 (`D <= +0.0547`) |
| +20% quit | +0.0351 | −0.0497 | +0.0848 | 0.0611 | 0.285 | 0.320 (`D <= +0.0547`) |
| −5% repeat | −0.0868 | −0.0692 | −0.0176 | 0.0560 | 0.050 | 0.085 (`D >= +0.0547`) |
| −10% repeat | −0.1097 | −0.0676 | −0.0421 | 0.0555 | 0.080 | 0.050 (`D >= +0.0547`) |
| −15% repeat | −0.1279 | −0.0676 | −0.0603 | 0.0548 | 0.160 | 0.005 (`D >= +0.0547`) |
| −20% repeat | −0.1383 | −0.0746 | −0.0637 | 0.0531 | 0.180 | 0.025 (`D >= +0.0547`) |

The permutation test is well calibrated (`4.5%` false alarm at 0%, `Mean D = +0.0033`), and on the sparse 116-session held-out set no tested effect up to ±20% reaches 80% detection power (max 28.5% for +20% quit and 18.0% for −20% repeat). However, because observed `D = +0.0547` leans opposite to the contact-call sign, −15% to −20% contact-call repeat reactions rarely produce `D >= +0.0547` (0.5% to 2.5% of worlds), whereas even +20% conversation-quit reactions remain compatible (`D <= +0.0547` in 32.0% of worlds).

### Counterexamples and strongest limit

- **Opportunity counterexamples:** In held-out forward time (`C = 10 s, H = 10 s`), 255 of 582 unanswered whistles still stopped within 10 s (43.8%), and 79 of 220 answered whistles still repeated within 10 s (35.9%).
- **Session counterexamples:** Qualifying sessions split sharply in both directions, from `Exp_08_Feb_2020_1045am` (`F_s = −0.387, R_s = +0.592, D_s = −0.979`) and `Exp_05_Dec_2019_0945am` (`D_s = −0.706`) on the contact-call side to `Exp_09_Dec_2019_1245pm` (`F_s = +0.412, R_s = −0.445, D_s = +0.857`) and `Exp_11_Feb_2020_0945am` (`D_s = +0.815`) on the conversation-quit side.
- **Strongest limitation — sparse, non-exhaustive annotation coverage.** The 116 held-out sessions contain only 2,286 labeled signature whistles (~20 per 55-minute session) and only 47 forward sessions with both cue states, producing two compounding problems: (1) missing labels turn genuinely answered whistles into "unanswered" and genuine repeats into "stops", attenuating any real reaction toward zero; and (2) the low active opportunity count yields `SD(D) = 0.061`, leaving low statistical power (≤28.5% at ±20% planted reactions) to rule out moderate effects. Single-hydrophone labels also cannot verify who heard whom or separate an animal's own whistle from a copy.

### Next test (H17 follow-up)

Run the exact same symmetric time-reversal scorer (`D = F − R`) on exhaustively annotated continuous multi-dolphin stretches (or localized multi-hydrophone / DTAG recordings where every whistle in the 60 s window is verified in the audio), targeting ≥2,500 active held-out opportunities so that ±10% planted reactions reach ≥80% power.
