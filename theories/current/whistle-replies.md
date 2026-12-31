---
id: T02
title: Whistle replies, does one dolphin's whistle predict the next dolphin to whistle?
needs: A reply forecast that beats each dolphin's own whistle rate and a within-session time-shift null, on sessions not used to choose the window.
---
# T02 · Whistle replies

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. Tested on OpenWhistle test sessions (H6, 2026-12-21: supported by the plan's rule, resting on two pairs; [Result 2026-12-21](#result-2026-12-21)), directly read and time-shifted (H10, 2026-12-22: Neo then Dana exchange, Nana then Yosefa inconclusive; [Round three](#round-three-timing-and-direct-reading-h10-2026-12-22)), searched in continuous audio (H14, 2026-12-22: inconclusive—Neo marks Dana nearby in 2019–2020 without preferred order, and Dana is absent in 2021–2024; [H14](#continuous-audio-h14-2026-12-22)), tested with an omnibus multi-scale timing + marks + shadow-bout control across all seven signature types (H16, 2026-12-22: supported on held-out timing beyond tight twins and pair/overlap ablations, marks alone null under tight twins; [Round four](#round-four-omnibus-multi-scale-timing-marks-and-shadow-bout-control-h16-2026-12-22)), and tested for an H15 ending-drop turn-yielding cue (H24, 2026-12-22: failed for a ≥+0.03 cross-type onset lift; [Ending-drop cue](#ending-drop-cue-h24-2026-12-22)), and tested for repetition insistence (H26, 2026-12-22: inconclusive for a ≥+0.03 cross-type onset lift after a repeated signature; [Repetition insistence](#repetition-insistence-h26-2026-12-22)), and tested for SNR audibility (H31, 2026-12-23: inconclusive for a ≥+0.03 cross-type onset lift after a high-SNR signature, with annotation-bias probes live; [SNR audibility](#snr-audibility-h31-2026-12-23)), and tested for duration effort (H32, 2026-12-23: adjusted RD +0.0259 below the +0.03 bar, inconclusive, with any-label placebo and same-type rises keeping dense-stretch annotation live; [Duration effort](#duration-effort-h32-2026-12-23)), and tested for bout initiation (H33, 2026-12-23: adjusted RD −0.0116, inconclusive, interval just covering +0.03; [Bout initiation](#bout-initiation-h33-2026-12-23)), and tested for FM extent (H35, 2026-12-23: adjusted RD +0.0068, inconclusive, any-label placebo larger than the primary; [FM extent](#fm-extent-h35-2026-12-23)), and tested for chorus diversity (H38, 2026-12-23: adjusted RD −0.0312, inconclusive by abstention, leaning against; [Chorus diversity](#chorus-diversity-h38-2026-12-23)).

## Whistle order and caller identity (H28, 2026-12-23)

[H28 results and counterexamples](../failed/F28-whistle-order.md) qualify H6 and
H10 below. Dana and Shy were absent during recording. Their signature types
cannot identify them as callers. Of H6's 117 test pairs, 39 involved these
names and 12 paired Nana with Yosefa. The remaining 66 lost 13.66 bits in
total against H6's baseline. With five labels, past activity and unordered
pair preferences, adding direction failed to improve next-label prediction
across 40 days. The question of actual callers remains open.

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

## Round four: omnibus multi-scale timing, marks, and shadow-bout control (H16, 2026-12-22)

**Question.** Adapting the omnibus multi-scale displaced-twin and shadow-rhythm methodology of `whales2human` T-1027 ([S10](../../SOURCES.md#s10)) to OpenWhistle's seven signature whistle types ([S01](../../SOURCES.md#s01)): taken across all seven `SW_*` types and multiple lag scales simultaneously, how much cross-type timing and acoustic-mark dependence exists on held-out `validation + test` sessions beyond each type's exact own-bout rhythm and `< 0.5 s` co-onsets, and how much of the lag-ratio profile is a mechanical shadow of shared bouts, pipeline dead-time, or occasional co-starts?

**Verdict: supported, by the plan's rule (timing); acoustic marks alone add no fine-scale signal beyond timing.** On the 62 qualifying held-out OpenWhistle sessions (`validation + test` pooled, 44 recording days, 1,926 `SW_*` whistles), the frozen L2-regularized omnibus Primary Timing scorer (10 lag bins excluding `< 0.5 s` co-onsets, fit strictly on 116 qualifying `train` sessions) scored positive on **48 of 62 sessions (77.4%, 39/44 days)** against Wide twins (`±5–60 s`, mean `+2.035`, day 95% CI `[+1.557, +2.565]`, `p_sess = 0.0001`, `p_day = 0.0001`) and **50 of 62 sessions (80.6%, 39/44 days)** against Tight twins (`±0.5–2.5 s`, mean `+0.582`, day 95% CI `[+0.427, +0.747]`, `p_sess = 0.0001`, `p_day = 0.0001`, LOSO `[+0.548, +0.604]`). Acoustic marks alone (`< 2 s` duration, median log-pitch, pitch-range, and SNR differences) were positive only against Wide twins (`40/62`, mean `+0.544`, `p = 0.0001`, driven by minute-scale SNR/range drift) and **collapsed to null against Tight twins** (`24/62`, 38.7%, mean `+0.095`, day 95% CI `[-0.141, +0.369]`, `p_sess = 0.2143`, `p_day = 0.4730`). Unlike H6's next-caller identity gain, the multi-scale timing excess **survives dropping `Neo<->Dana` and `Nana<->Yosefa` AND dropping `>= 50%` box-overlap pairs simultaneously** (`41/62`, 66.1%, 31/44 days, Tight mean `+0.458`, `p_sess = 0.0001`, `p_day = 0.0001`).

Plan, committed before inspecting or scoring `validation` or `test`: [h16-voice-dependence-plan.md](../../experiments/h16-voice-dependence-plan.md) (commit `63a0f5d`). Frozen script, committed before running on `validation + test`: [h16_voice_dependence.py](../../experiments/h16_voice_dependence.py) (commit `8002616`; ~38 s, deterministic across two runs, verifies SHA-256 of both `labels.csv` and `f0.csv`, and passes a zero-shared-code `csv.DictReader` plain-loop recount of all 11 timing bins and unrestricted `e2s < 0`).

### Pipeline discovery: hard 0.400 s inter-onset dead-time

Across all `SW_*` whistles in S01, **zero** whistle pairs (same-type or cross-type) have onset separation strictly below `0.4000 s` (`train`: min same-type `0.4000 s`, min cross-type `0.4009 s`; held-out `val + test`: min same-type `0.4006 s`, min cross-type `0.4028 s`, 0 pairs `< 0.4 s`). OpenWhistle's detection/segmentation pipeline enforces a `0.400 s` minimum inter-onset separation across all labeled boxes. Consequently, unlike sperm whales in T-1027 (which show a `~2×` co-onset excess at `< 0.5 s`), OpenWhistle's `< 0.5 s` positive control shows a steep **deficit** (`8` real vs `22.61` Wide = `0.354×`, `45.49` Tight = `0.176×`). This `0.400 s` dead-time also explains why onset-jitter nulls at `±2 s` and `±5 s` (as in H4o) mechanically fill in an empty `0–0.4 s` zone and produce apparent overlap avoidance.

### Counts

| Split | Raw sessions | Qualifying sessions (`>=2` SW types with `>=3` whistles) | Qualifying days | SW whistles (in qual) | `f0` valid (`>=3` frames, conf `>=0.1`) | `snr_db` valid | Real `>=50%` box-overlap pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 145 | 116 | 56 | 5,338 (5,079) | 5,033 / 5,079 | 5,078 / 5,079 | 54 |
| validation | 54 | 33 | 27 | 1,143 (985) | 972 / 985 | 985 / 985 | 9 |
| test | 62 | 29 | 26 | 1,143 (941) | 915 / 941 | 941 / 941 | 8 |
| **held-out (val + test)** | **116** | **62** | **44** | **2,286 (1,926)** | **1,887 / 1,926** | **1,926 / 1,926** | **17** |

### Held-out omnibus scores (validation + test pooled, scored once)

| Feature family | Twin family | Sessions `> 0` | Days `> 0` | Mean score | Session 95% CI | Day 95% CI | `p_sess` / `p_day` | LOSO min..max |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- |
| PosCtrl (`< 0.5 s`, sign `-1`) | Wide (`±5–60 s`) | 55/62 (88.7%) | 39/44 (88.6%) | +0.224 | +0.082 to +0.356 | +0.082 to +0.343 | 0.0014 / 0.0024 | +0.203 to +0.250 |
| **PrimaryTiming (10)** | **Wide (`±5–60 s`)** | **48/62 (77.4%)** | **39/44 (88.6%)** | **+2.035** | **+1.472 to +2.637** | **+1.557 to +2.565** | **0.0001 / 0.0001** | **+1.908 to +2.095** |
| MarksOnly (4) | Wide (`±5–60 s`) | 40/62 (64.5%) | 34/44 (77.3%) | +0.544 | +0.335 to +0.758 | +0.354 to +0.743 | 0.0001 / 0.0001 | +0.506 to +0.580 |
| Joint (14) | Wide (`±5–60 s`) | 50/62 (80.6%) | 41/44 (93.2%) | +1.930 | +1.472 to +2.405 | +1.554 to +2.316 | 0.0001 / 0.0001 | +1.842 to +1.988 |
| PosCtrl (`< 0.5 s`, sign `-1`) | Tight (`±0.5–2.5 s`) | 50/62 (80.6%) | 39/44 (88.6%) | +0.585 | +0.433 to +0.740 | +0.462 to +0.704 | 0.0001 / 0.0001 | +0.553 to +0.616 |
| **PrimaryTiming (10)** | **Tight (`±0.5–2.5 s`)** | **50/62 (80.6%)** | **39/44 (88.6%)** | **+0.582** | **+0.410 to +0.746** | **+0.427 to +0.747** | **0.0001 / 0.0001** | **+0.548 to +0.604** |
| **MarksOnly (4)** | **Tight (`±0.5–2.5 s`)** | **24/62 (38.7%)** | **18/44 (40.9%)** | **+0.095** | **−0.098 to +0.328** | **−0.141 to +0.369** | **0.2143 / 0.4730** | **+0.020 to +0.120** |
| Joint (14) | Tight (`±0.5–2.5 s`) | 48/62 (77.4%) | 37/44 (84.1%) | +0.579 | +0.408 to +0.758 | +0.417 to +0.754 | 0.0001 / 0.0001 | +0.547 to +0.602 |

Split consistency (PrimaryTiming, descriptive): Wide `validation` 24/33 (72.7%, `+2.163`), `test` 24/29 (82.8%, `+1.890`); Tight `validation` 29/33 (87.9%, `+0.593`), `test` 21/29 (72.4%, `+0.568`).

### Full pooled held-out lag-ratio profile

| Feature | Real | Wide mean | Real / Wide | Mean `z_wide` | Tight mean | Real / Tight | Mean `z_tight` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `co_0_0.5` (positive control) | 8 | 22.61 | **0.354** | −0.224 | 45.49 | **0.176** | −0.585 |
| `on_0.5_1` | 42 | 23.15 | 1.814 | +0.378 | 42.45 | 0.989 | −0.028 |
| **`on_1_2`** | **122** | **46.27** | **2.637** | **+1.178** | **80.78** | **1.510** | **+0.566** |
| `on_2_4` | 185 | 95.47 | 1.938 | +1.099 | 177.38 | 1.043 | +0.049 |
| `on_4_8` | 254 | 195.54 | 1.299 | +0.417 | 265.37 | 0.957 | −0.178 |
| `on_8_16` | 363 | 401.15 | 0.905 | −0.034 | 366.41 | 0.991 | −0.060 |
| `e2s_lt0` (`dt >= 0.5 s`) | 38 | 16.05 | 2.368 | +0.473 | 33.89 | 1.121 | +0.046 |
| `e2s_0_0.5` | 42 | 21.91 | 1.917 | +0.416 | 39.97 | 1.051 | +0.005 |
| **`e2s_0.5_1`** | **70** | **23.09** | **3.031** | **+0.963** | **38.16** | **1.834** | **+0.623** |
| `e2s_1_2` | 105 | 47.14 | 2.227 | +0.925 | 87.89 | 1.195 | +0.217 |
| `e2s_2_4` | 159 | 96.81 | 1.642 | +0.771 | 166.89 | 0.953 | −0.084 |
| `e2s_lt0_ALL` (unrestricted `dt >= 0`, descriptive) | 45 | 37.94 | 1.186 | — | 77.41 | 0.581 | — |

Acoustic marks (`< 2 s` cross-type pairs, `n = 50` valid held-out sessions): `m_dur` real `0.5435` vs Wide `0.4513` / Tight `0.5177` (`z_tight = +0.056`); `m_pitch` `0.2085` vs `0.2331` / `0.2127` (`z_tight = -0.055`); `m_range` `0.2863` vs `0.3962` / `0.2989` (`z_tight = -0.093`); `m_snr` `4.191 dB` vs `7.361 dB` / `4.641 dB` (`z_tight = -0.150`). The Wide-twin mark signal is almost entirely slow SNR and pitch-range drift over 5–60 s and vanishes within `±0.5–2.5 s`.

### Pair and box-overlap ablations (PrimaryTiming, held-out)

| Ablation | Twin (weights) | Sessions `> 0` | Days `> 0` | Mean | Day 95% CI | `p_sess` / `p_day` | LOSO min..max |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| Drop `Neo<->Dana` & `Nana<->Yosefa` | Wide (frozen / refit) | 43/62 (69.4%) / 42/62 | 36/44 / 36/44 | +1.513 / +1.464 | +1.030..+2.028 / +0.984..+1.969 | 0.0001 / 0.0001 | +1.380..+1.563 |
| Drop `Neo<->Dana` & `Nana<->Yosefa` | Tight (frozen / refit) | 43/62 (69.4%) / 45/62 | 34/44 / 33/44 | +0.477 / +0.458 | +0.339..+0.627 / +0.326..+0.599 | 0.0001 / 0.0001 | +0.444..+0.499 |
| Drop `>= 50%` box-overlap pairs | Tight (frozen / refit) | 44/62 (71.0%) / 45/62 | 33/44 / 32/44 | +0.527 / +0.573 | +0.363..+0.713 / +0.386..+0.768 | 0.0001 / 0.0001 | +0.494..+0.549 |
| Drop shorter whistle of `>= 50%` pairs pre-shift | Tight (frozen / refit) | 49/62 (79.0%) / 49/62 | 39/44 / 36/44 | +0.628 / +0.657 | +0.474..+0.798 / +0.494..+0.835 | 0.0001 / 0.0001 | +0.591..+0.652 |
| **Drop BOTH (`Neo<->Dana`, `Nana<->Yosefa`, `>= 50%` ov)** | **Tight (frozen / refit)** | **41/62 (66.1%) / 42/62** | **31/44 / 30/44** | **+0.458 / +0.438** | **+0.308..+0.624 / +0.279..+0.605** | **0.0001 / 0.0001** | **+0.421..+0.479** |

### Synthetic calibration and shadow-bout rivals

Planted-world calibration (`S01 train` rhythms, 50/50 fit/score, `p < 0.05` detection rate):

| Planted world | Worlds | Wide detected (mean pos%) | Tight detected (mean pos%) |
| --- | ---: | --- | --- |
| `nothing_planted` | 20 | 1/20 (47.8%) | 0/20 (30.3%) |
| `shared_30s_bouts` | 10 | 10/10 (67.2%) | 2/10 (54.0%) |
| `reply_10pct` | 10 | 10/10 (82.6%) | 10/10 (77.9%) |
| `reply_20pct` | 10 | 10/10 (94.0%) | 10/10 (89.7%) |
| `reply_40pct` | 10 | 10/10 (99.1%) | 10/10 (96.9%) |

Synthetic shadow-bout rivals (10 replicates each on held-out session rhythms, scored with the frozen train PrimaryTiming weights):

| Rival | Frozen Wide pass (`mean`, `pos%`) | Frozen Tight pass (`mean`, `pos%`) | Tight `co_0_0.5` | Tight `on_0.5_1` | Tight `on_1_2` | Tight `e2s_0.5_1` | Real primary bins outside range (Wide / Tight) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Real held-out OpenWhistle** | **pass (`+2.035`, `77.4%`)** | **pass (`+0.582`, `80.6%`)** | **0.176** | **0.989** | **1.510** | **1.834** | — |
| `shadow_shared_30s` | 3/10 (`+0.627`, `58.1%`) | 0/10 (`+0.009`, `45.3%`) | 0.67–1.36 (1.05) | 0.69–1.23 (0.97) | 0.77–1.08 (0.97) | 0.71–1.26 (0.98) | 9/10 / 3/10 |
| `shadow_deadtime_0.4s` | 1/10 (`+0.395`, `53.5%`) | 2/10 (`+0.168`, `56.9%`) | 0.09–0.52 (0.27) | 1.11–1.58 (1.32) | 0.89–1.28 (1.08) | 0.75–1.21 (0.96) | 9/10 / 4/10 |
| `shadow_reset20_0.4s` | 0/10 (`+0.515`, `54.7%`) | 0/10 (`+0.139`, `53.9%`) | 0.45–0.81 (0.62) | 0.93–1.48 (1.18) | 0.91–1.20 (1.05) | 0.74–1.42 (1.14) | 7/10 / 2/10 |
| `shadow_reset40_0.4s` | 1/10 (`+0.582`, `54.8%`) | 1/10 (`+0.066`, `46.9%`) | 0.76–1.17 (0.97) | 0.80–1.29 (1.08) | 0.76–1.43 (1.06) | 0.76–1.30 (0.99) | 9/10 / 2/10 |

- **`shadow_deadtime_0.4s` fully explains the `< 0.5 s` hole** (`0.09–0.52×` Tight vs real `0.176×`), and casts a small mechanical shadow in `on_0.5_1` (`1.32×` Tight) and `e2s_lt0` (`1.35×` Tight), passing the frozen Tight scorer only 2/10 times (mean `+0.168`).
- **None of the four shadow rivals reproduces the real `on_1_2` (`1.510×` Tight, `2.637×` Wide) or `e2s_0.5_1` (`1.834×` Tight, `3.031×` Wide) peak.** Unlike sperm whales in T-1027 (where a phase-reset shadow passed the primary in 47 of 49 exchanges), adding 20–40% bout phase-resets to OpenWhistle's empirical rhythms raises `co_0_0.5` and fails to reach the real `0.5–1 s` end-to-start peak (`max 1.42×` Tight across all 40 shadow worlds vs real `1.834×`).

### Counterexamples

- 12 of 62 held-out sessions and 5 of 44 days scored at or below zero on Tight PrimaryTiming, including busy sessions such as `Exp_07_Jan_2020_0945am` (test, 73 `SW_*` whistles: Tight `−0.522`, Wide `+1.756`, only 2 `on_1_2` pairs vs `3.69` Tight mean), `Exp_09_Jan_2020_1245pm` (validation, 26 whistles: Tight `−0.810`, Wide `−0.358`, 0 vs `0.60`), and `Exp_25_Nov_2019_0945am` (validation, 59 whistles: Tight `−0.318`, Wide `−0.660`, 0 vs `0.47`).
- Worst held-out days (Tight PrimaryTiming mean): `07_Jan_2020` (`−0.522`), `25_Nov_2019` (`−0.318`), `17_Nov_2019` (`−0.308`), `01_Jan_2020` (`−0.122`).

### Strongest limitation and what this does not show

- **Wider clean-clip overlap censoring and selective exchange annotation remain unruled-out.** While OpenWhistle's hard `0.400 s` onset dead-time does *not* generate the `e2s 0.5–1.0 s` (`1.83×` Tight / `3.03×` Wide) peak, whistles have median duration `0.84 s`. If annotators preferentially skipped whistles overlapping any part of another whistle's full `~0.84 s` duration plus a brief separation margin — or selectively labeled clear back-to-back exchanges out of the ~180,000 raw whistles — that wider censoring/selection window could suppress `< 1 s` onset pairs and inflate `e2s 0.5–1 s` even without vocal replies. Sub-5 s shared social bursts could also contribute.
- **Timing among labels is not causal turn-taking between localized dolphins.** Signature types are labels on a single hydrophone; missing labels are not silence. By repository rule, a timing correlation alone passes no check from Stage 4 (REPLY) onward (`assets/progress.json` unchanged).

### Next test

Run the same multi-scale onset/end-to-start lag-ratio profile and tight-twin test on an **exhaustively annotated** or **multi-hydrophone localized** bottlenose whistle dataset (without clean-clip overlap selection or a `0.400 s` onset dead-time), and directly model a soft overlap-censoring rival (`P(keep)` as a function of spectrogram box overlap) to see whether the `0.5–1.0 s` end-to-start peak persists when every overlapping whistle is kept.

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

## Ending-drop cue (H24, 2026-12-22)

Numbering note: this was drafted locally as H22; it was renumbered to H24 before submission because open PRs #18 and #19 claimed H22 and H23 while the work was in progress. The hypothesis, feature, window, estimator, and verdict rules were not changed by the renumbering.

**Question.** H15 showed that a pitch drop of at least 3.0 semitones below a
whistle's opening median forecasts that the whistle itself is about to end.
Does that ending drop also act as a listener-facing turn-yielding cue: after a
signature whistle A with the drop, does a different signature type B start
0.5–2.0 s after A ends more often than after a comparable A whistle without
the drop? The rival bout-termination reading predicts fewer or slower
cross-type onsets after drop whistles.

**Verdict: failed, by the plan's rule.** On held-out validation + test
sessions, the adjusted risk difference was **−0.0034** (session-bootstrap 95%
CI **−0.0244 to +0.0187**; day-bootstrap −0.0236 to +0.0190; within-stratum
permutation p = 0.7755). The upper confidence bound is below the
pre-registered +0.03 minimum meaningful positive effect, so a turn-yielding
effect of at least 3 percentage points is refuted on these labels. The data do
not show a significant negative effect either, so bout termination is not
supported as a positive finding; the honest reading is no detectable
cross-type reply signal from the drop, with effects larger than about
+1.9 percentage points ruled out by the session-bootstrap interval.

Plan, committed before downloading the export for this test or inspecting any
drop–outcome relationship:
[h24-ending-drop-replies-plan.md](../../experiments/h24-ending-drop-replies-plan.md)
(commit `a530214`). Frozen script, committed before scoring:
[h24_ending_drop_replies.py](../../experiments/h24_ending_drop_replies.py)
(commit `4d7ca7b`; deterministic across two runs apart from runtime; seed
`20261222`). Data: OpenWhistle classification (unbalanced) export, revision
`1026daf811` ([S01](../../SOURCES.md#s01)), `labels.csv` (SHA-256
`55fd5fe3…`) and `f0.csv` (SHA-256 `0b4cf15f…`) only; no audio was read by
H24 and no source files are redistributed. An independent plain-loop recount
inside the script matched eligible counts, drop counts, outcome counts,
contributing strata, and the raw contrast exactly.

### Design in brief

- **Feature:** H15's frozen causal contour rule (`f0_conf >= 0.2`, causal
  despiking, 20 ms grid, opening median over 0–100 ms); `drop = 1` if pitch
  falls at least 3.0 semitones below opening at or after 120 ms.
- **Prediction moment:** A offset. **Outcome:** a clean labeled signature
  whistle of a different type starts in `[A.offset + 0.5, A.offset + 2.0]` s.
  Whistles in ≥50% cross-type box-overlap pairs were excluded as A and from
  the B pool.
- **Split:** a no-drop ridge logistic baseline (A type, duration, SNR, opening
  pitch/slope, session progress, prior 60 s same/other/all labeled signature
  activity, and recency of prior same/other types) was fitted only on train
  sessions. Validation + test were scored once.
- **Primary estimator:** harmonic-weighted mean residual difference
  (drop − non-drop) within held-out session × A-type strata. Uncertainty by
  session bootstrap, day bootstrap, and 20,000 drop-label permutations within
  strata.

### Counts

| Split | Labeled | Signature | Contour-eligible | Overlap-clean eligible A | Sessions |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 5,848 | 5,338 | 4,870 | 4,757 | 145 |
| validation | 1,253 | 1,143 | 1,005 | 985 | 54 |
| test | 1,253 | 1,143 | 1,019 | 994 | 61 |

Held-out eligible opportunities: 1,979 in 115 sessions and 64 days; 1,110
drop and 869 non-drop; 155 had a different type starting in the primary
window. The primary within-stratum contrast used 1,635 opportunities
(941 drop, 694 non-drop) in 165 session × type strata, 86 sessions, and
55 days. Pooled held-out rates were 92/1,110 = 8.29% after drop whistles and
63/869 = 7.25% after non-drop whistles (+1.04 percentage points pooled), but
that pooled difference did not survive within-session × type comparison and
baseline adjustment.

### Primary and secondary results

| Score | Adjusted RD | 95% CI | Notes |
| --- | ---: | --- | --- |
| **Primary cross-type [0.5,2.0] s** | **−0.0034** | session [−0.0244,+0.0187]; day [−0.0236,+0.0190] | raw within-stratum RD +0.0046; permutation p = 0.7755 |
| Latency [0.5,1.0) s | −0.0006 | [−0.0143,+0.0122] | no short-lag peak |
| Latency [1.0,1.5) s | −0.0044 | [−0.0223,+0.0123] |  |
| Latency [1.5,2.0] s | +0.0019 | [−0.0104,+0.0138] |  |
| Latency (2.0,4.0] s | −0.0098 | [−0.0334,+0.0124] |  |
| Latency (4.0,8.0] s | +0.0018 | [−0.0247,+0.0285] |  |
| Placebo future (5,10] s | +0.0010 | [−0.0311,+0.0320] | no large placebo effect |
| Pre-window [−10,−5) s | +0.0135 | [−0.0199,+0.0415] | past onsets cannot be caused by the drop |
| Same-type [0.5,2.0] s | +0.0031 | [−0.0408,+0.0448] | cross-minus-same = −0.0064 |
| Placebo ≥3 st rise | +0.0129 | [−0.0106,+0.0357] | generic excursion is, if anything, more positive |

Equal-session RD was +0.0067 and equal-day RD +0.0111, both small and
inconsistent with the harmonic-weighted primary estimate. Validation-only
adjusted RD was +0.0108; test-only was −0.0179. Leave-one-session-out RD
ranged from −0.0062 to +0.0009, leave-one-day-out from −0.0070 to +0.0024,
and leave-one-type-out from −0.0160 (without Neo) to +0.0167 (without Luna).
No single session, day, or type rescues a meaningful positive effect.

Conditional on a B occurring in the window, drop status also did not help say
who B was. A train-fitted `P(B | A, drop)` model lost **0.0650 bits** per
held-out B opportunity to `P(B | A)` alone (session-bootstrap 95% CI for the
gain −0.1353 to −0.0096; top-1 accuracy 80/155 for both). Excluding
Nana–Yosefa outcomes made the gain −0.0757 bits; excluding Neo–Dana made it
−0.1134 bits.

### Attempts to disprove / rescue the hypothesis

- **Confusable and double-labeled pairs:** excluding Nana–Yosefa outcomes
  gave adjusted RD −0.0060; excluding Neo–Dana gave −0.0066; excluding both
  gave −0.0092; excluding Nana/Yosefa as A or B gave −0.0018.
- **Clean turns:** requiring no different-type onset in
  `[A.onset, A.offset + 0.5)` gave +0.0058 (95% CI −0.0131 to +0.0256),
  still below the +0.03 meaningful-effect line.
- **Trigger timing:** median trigger-to-offset time among held-out drop
  whistles was 0.322 s; restricting drop whistles to triggers within 240 ms
  of offset gave +0.0075 against non-drop whistles, with no pre-registered
  support claim.
- **Local time shifts:** circularly shifting the B pool by +30 s gave raw RD
  +0.0080 and by +60 s gave −0.0058, comparable to the real raw +0.0046.
- **Exploratory thresholds:** 2.0 st drop gave adjusted RD +0.0054, 4.0 st
  gave +0.0025, `f0_conf >= 0.1` gave +0.0081, and `f0_conf >= 0.3` gave
  −0.0134. None approaches the pre-registered support rule and none was used
  to choose the primary threshold.
- **Power calibration:** planted-effect simulations on the held-out strata
  recovered mean estimates of 0.0000, +0.0303, and +0.0503 for planted RDs of
  0, +0.03, and +0.05, with detection shares 0.046, 0.725, and 0.975 under
  the plan's fixed-SE criterion. The test was therefore capable of seeing an
  effect at the pre-registered meaningful size most of the time.

### Counterexamples

Per-type adjusted RDs were heterogeneous and mostly based on small strata:
Dana +0.0854 (15 opportunities in primary strata), Nana +0.1516 (44), Neo
+0.0200 (577), Nikita +0.0203 (174), Luna −0.0257 (746), and Yosefa −0.1111
(79); Shy had no contributing stratum. The largest positive session
contributions came from `Exp_27_Nov_2019_1145am` (RD +0.0897) and
`Exp_11_Jan_2020_1145am` (RD +0.9005 on only 2 drop and 2 non-drop
opportunities), while `Exp_09_Jan_2020_1145am` (RD −0.0636, 55 drop and 46
non-drop) and `Exp_16_Dec_2019_1345pm` (RD −0.5494) pulled strongly the
other way. These are exactly the kind of session/type mixtures the primary
within-stratum estimator was designed not to over-read.

### Limits and next test

Signature type is not caller identity, annotation is incomplete and possibly
selective, and `f0.csv` tracker error is common (H21). A missing B label is
not proven silence, and one hydrophone cannot show who heard A. The result
refutes a ≥3-percentage-point cross-type onset lift after the H15 drop in
these labeled sessions; it does not prove that dolphins ignore ending cues in
continuous exchanges, other populations, or behavioral responses.

The next decisive test is the same frozen drop feature on exhaustively
detected continuous audio with localized callers (or an independent
population), scoring cross-type onset timing without clean-clip selection or
the 0.400 s label dead-time. Until then, H15's drop remains a production-side
ending forecast, not evidence for a listener-facing turn-yielding signal.

## Repetition insistence (H26, 2026-12-22)

Numbering note: drafted locally as H25; renumbered to H26 before submission because merged PR #21 claimed H25. Hypothesis, exposure, window, estimator, and verdict rules were not changed.

**Question.** When signature type A has already whistled at least twice in
the previous 10 s — the current A is at least the third same-type whistle
in a short run — does a different signature type B start 0.5–2.0 s after A
ends more often than after an A with no same-type whistle in the previous
10 s? Solicitation/contact-call insistence predicts a positive lift;
own-bout continuation predicts same-type continuation and fewer or slower
cross-type onsets.

**Verdict: inconclusive, by the plan's rule.** On held-out validation+test
sessions scored once (2,067 eligible opportunities in 115 sessions/64
days; primary within-session × A-type strata 1,054 opportunities — 528
exposed, 526 comparison, 53 outcomes — in 104 strata, 69 sessions, 52
days), the adjusted risk difference was **+0.0082** (session-bootstrap 95%
CI −0.0210 to +0.0387; day CI −0.0185 to +0.0368; permutation p = 0.5875
two-sided, 0.2955 one-sided), beside raw within-stratum RD +0.0080. The
estimate is positive but well below the pre-registered +0.03
meaningful-effect bar, and the interval covers both zero and +0.03, so
solicitation at that effect size is neither supported nor refuted here.
Pooled rates actually run the other way (exposed 24/531 = 4.52% vs
comparison 98/1,074 = 9.12%); the small positive contrast appears only
within session × type strata, because repeated whistles concentrate in
types and sessions with low cross-type rates (notably Luna).

Plan, committed before inspecting any exposure–outcome relationship:
[h26-repetition-insistence-plan.md](../../experiments/h26-repetition-insistence-plan.md).
Script: [h26_repetition_insistence.py](../../experiments/h26_repetition_insistence.py)
(about 60 s, deterministic, seed `20261222`; two runs identical apart from
runtime). Data: OpenWhistle classification (unbalanced) export, revision
`1026daf811` ([S01](../../SOURCES.md#s01)), `labels.csv` only (SHA-256
verified in the script); no audio read, no source files redistributed.
Train sessions fit the no-exposure baseline (held-out log-loss 0.3601 bits
vs 0.3893 intercept-only and 0.3748 A-type-only); validation-only adjusted
RD +0.0037, test-only +0.0134. Independent plain-loop recount passed.

### Trying to break it

- **Dose does not climb.** Mean residuals by prior same-type count:
  0 → −0.0032, 1 → +0.0034, 2+ → −0.0168; dose-1 vs 0 adjusted RD
  +0.0088. A solicitation gradient should rise with repetition; it does
  not.
- **No short-lag peak.** Latency adjusted RDs: [0.5,1.0)s −0.0051,
  [1.0,1.5)s +0.0042, [1.5,2.0]s −0.0017, (2,4]s −0.0190, (4,8]s
  +0.0147. Placebo (5,10]s −0.0100; pre-window [−10,−5)s +0.0010.
- **Same-type goes the other way.** Same-type onset in [0.5,2.0]s
  adjusted RD −0.0461, cross-minus-same +0.0543 — against simple own-bout
  continuation, but also consistent with a run ending (the repeated A is
  often the last of its bout) rather than an answer arriving.
- **Shifts and pairs.** Local B-pool circular shifts give raw RD −0.0059
  (+30 s) and −0.0008 (+60 s) vs real +0.0080. Excluding Neo–Dana
  outcomes flips the estimate to −0.0051 (both pairs −0.0022); excluding
  Nana–Yosefa gives +0.0110; excluding Nana/Yosefa as A or B +0.0077.
  No-overlap +0.0104; clean-turn +0.0111.
- **Influence is type-driven.** Leave-one-session-out stays positive
  (+0.0017 to +0.0146) and leave-one-day-out too (+0.0040 to +0.0148),
  but leave-one-type-out runs from −0.0209 without Neo to +0.0480 without
  Luna. Per-type stratum-weighted estimates: Neo +0.0703, Luna −0.0289,
  Nana −0.2120 (7 strata), Dana +0.3997 (2 strata, 7 exposed).
- **Identity does not sharpen.** First-B identity gain
  `P(B|A,exposed)` vs `P(B|A)` was −0.0529 bits/B opportunity (95% CI
  −0.1616 to +0.0681; 53 B opportunities; top-1 25/53 both ways).
- **Exploratory sensitivities:** run window 5 s +0.0053, 20 s +0.0208;
  ≥1 vs 0 +0.0069; ≥3 vs 0 −0.0022. None reaches the +0.03 bar.
- **Calibration:** planted RDs 0 / +0.03 / +0.05 were recovered as mean
  estimates +0.0001 / +0.0322 / +0.0481 (SD ≈ 0.017–0.022); a true +0.03
  effect clears the +0.03 estimate bar in only 56% of worlds, so this
  design cannot settle effects near the bar.

### Counterexamples and strongest limit

Counterexample strata include `Exp_09_Feb_2020_1345pm` Luna (21 exposed,
16 comparison, diff −0.0981) and `Exp_03_Jan_2020_1045am` Luna (12/24,
−0.0976) against `Exp_09_Jan_2020_1145am` Luna (37/14, +0.0932). The
strongest limitation is the usual one, sharpened by the exposure itself:
selective annotation in dense stretches can manufacture or erase
"repetition", labels are types rather than verified callers/listeners on
one hydrophone, and a missing B label is not silence. The pooled-vs-strata
sign flip also warns that who repeats, and in which sessions, dominates
the raw counts.

### Next test (H26 follow-up)

Run the same frozen exposure (≥2 same-type onsets in 10 s vs none,
0.5–2.0 s cross-type window) on exhaustively detected continuous audio
with localized callers or an independent population, where repetition and
answers are both verified in the audio rather than inferred from sparse
labels; target enough primary-strata outcomes that a +0.03 lift is
detectable with ≥80% power.

## SNR audibility (H31, 2026-12-23)

**Question.** Does a high-SNR signature whistle A — above its type's
train upper tercile cut — predict a different signature type B starting
0.5–2.0 s after A ends more often than a low-SNR A (at or below the lower
cut)? Audibility/proximity-to-group predicts a positive lift; annotation
bias predicts the same sign because clear clips and their neighbours are
preferentially labeled, so the plan required bias probes to fail before
audibility could be supported.

**Verdict: inconclusive, by the plan's rule.** On held-out validation+test
sessions scored once (2,067 eligible opportunities in 115 sessions/64
days; primary within-session × A-type strata 978 opportunities — 514
high-SNR, 464 low-SNR, 64 outcomes — in 126 strata, 71 sessions, 48
days), the adjusted risk difference was **+0.0032** (session-bootstrap 95%
CI −0.0309 to +0.0361; day CI −0.0338 to +0.0382; permutation p = 0.8511
two-sided, 0.4217 one-sided), beside raw within-stratum RD +0.0125 and
pooled rates 51/607 = 8.40% vs 59/740 = 7.97%. The interval covers both
zero and the +0.03 meaningful-effect bar, so a ≥+3-point audibility lift
is neither supported nor refuted. Validation-only was −0.0231 and
test-only +0.0302 — the split disagreement alone blocks support.

Plan: [h31-snr-audibility-plan.md](../../experiments/h31-snr-audibility-plan.md). The branch was snapshot-pushed (plan `49289e7`, script+result `697e101`, record `80a3dc8`); the original local commits are not in the pushed history and the plan and evidence commits landed seconds apart, so plan-before-scoring order can't be verified from the pushed history.
Script: [h31_snr_audibility.py](../../experiments/h31_snr_audibility.py)
(about 100 s, deterministic, seed `20261223`; two runs identical apart
from runtime). Data: OpenWhistle classification (unbalanced) export,
revision `1026daf811` ([S01](../../SOURCES.md#s01)), `labels.csv` only
(SHA-256 verified in the script); no audio read, no source files
redistributed. SNR tercile cuts were frozen from train sessions within
type (Shy used the preregistered overall fallback). Train sessions fit
the no-SNR baseline (held-out log-loss 0.3777 bits vs 0.4084
intercept-only and 0.3915 A-type-only). Independent plain-loop recount
passed. Post-review, the overlap scan was fixed to check all earlier
boxes (it stopped at the first earlier box ending before A, missing a
longer earlier overlapping box) and the script rerun: train eligible
4,722 → 4,721, held-out counts and the primary estimate/interval
unchanged, a few control values shifting in the fourth decimal
(permutation p, same-type, any-label placebo, leave-one-type-out);
verdict unchanged.

### Trying to break it

- **Dose does not climb.** Mean residuals by SNR tercile: low −0.0005,
  middle −0.0146, high −0.0040; middle vs low adjusted RD +0.0035.
  Continuous within-stratum slope was +0.0054 per +10 dB.
- **No short-lag peak.** Latency adjusted RDs: [0.5,1.0)s +0.0112,
  [1.0,1.5)s −0.0082, [1.5,2.0]s +0.0053, (2,4]s −0.0181, (4,8]s
  −0.0033. Placebo (5,10]s −0.0033; pre-window [−10,−5)s +0.0019;
  same-type +0.0065, cross-minus-same −0.0033.
- **Annotation-bias probes stay live.** Any-label onset rate in the
  placebo window was higher after high-SNR A (adjusted RD +0.0201, raw
  +0.0497), and the first B label after a high-SNR A was itself much
  clearer (mean 16.50 dB vs 11.74 dB after low-SNR A; placebo window
  16.80 vs 10.98 dB). Neighbouring labels cluster in SNR, exactly as
  selective labeling / shared conditions predict. Adding local labeled
  density to the baseline left the primary estimate at +0.0028, and
  session-median SNR at +0.0032, so those adjustments do not explain the
  small positive point estimate — but they also cannot certify it.
- **Shifts, pairs, clean turns.** B-pool circular shifts give raw RD
  +0.0121 (+30 s) and +0.0041 (+60 s) vs real +0.0125. Pair exclusions
  raise the estimate (+0.0075 Nana–Yosefa, +0.0123 Neo–Dana, +0.0169
  both); no-overlap −0.0021 and clean-turn −0.0088 flip it negative.
- **Influence is type-driven.** Leave-one-session-out −0.0035 to +0.0104;
  leave-one-day-out −0.0071 to +0.0109; leave-one-type-out −0.0192
  without Luna to +0.0159 without Neo. Per-type estimates are wildly
  heterogeneous on small strata (Dana −0.2918, Nana −0.2567, Nikita
  +0.0868, Luna +0.0321).
- **Identity does not sharpen.** First-B identity gain
  `P(B|A,high-SNR)` vs `P(B|A)` was −0.0328 bits/B opportunity (95% CI
  −0.1681 to +0.0953; 64 B opportunities; top-1 32/64 both ways).
- **Exploratory sensitivities:** overall terciles +0.0135, median split
  +0.0071, top-vs-bottom quartile +0.0205, [0.5,4.0]s window −0.0129.
  None reaches the +0.03 bar.
- **Calibration:** planted RDs 0 / +0.03 / +0.05 were recovered as mean
  estimates −0.0013 / +0.0313 / +0.0506 (SD ≈ 0.018–0.021); a true
  +0.03 effect clears the +0.03 estimate bar in only 52% of worlds.

### Counterexamples and strongest limit

Counterexample strata include `Exp_16_Feb_2020_1545pm` Neo (7 high, 2 low,
diff −0.5091) and `Exp_12_Dec_2019_0945am` Nikita (−1.1176) against
`Exp_09_Jan_2020_1145am` Luna (22/20, +0.0947). The strongest limitation
is the exposure itself: SNR at one hydrophone mixes caller loudness,
distance to the hydrophone, noise, and annotator selection, and the
neighbour-SNR clustering above shows the labels cannot separate
"heard by dolphins" from "clear to annotators". Labels are types rather
than verified callers/listeners, and a missing B label is not silence.

### Next test (H31 follow-up)

Run the same frozen SNR-tercile exposure on exhaustively detected
continuous audio with localized callers, where detection completeness
does not depend on clip clarity and distance to other dolphins — not
just to the hydrophone — can be estimated; target enough primary-strata
outcomes that a +0.03 lift is detectable with ≥80% power.

## Duration effort (H32, 2026-12-23)

**Question.** Does a long signature whistle A (above its type's train
upper duration tercile) predict a different signature type B starting
0.5–2.0 s after A ends more often than a short A (at/below the lower
tercile), beyond session/type/local activity/SNR/repetition? Effort or
solicitation predicts a positive lift; bout ending predicts the opposite;
box-duration measurement, subtype mix, and annotation in dense stretches
can mimic either sign.

Plan: [h32-duration-effort-plan.md](../../experiments/h32-duration-effort-plan.md). The branch was snapshot-pushed (plan `7be4183`, script+bugfix+result `acd5f57`, record `ec4a744`); the original local commits are not in the pushed history and the plan and evidence commits landed seconds apart, so plan-before-scoring order can't be verified from the pushed history.
Script: [h32_duration_effort.py](../../experiments/h32_duration_effort.py)
(S01 `labels.csv` only, revision `1026daf811`). Train sessions froze
within-type duration terciles (Shy used the preregistered overall fallback)
and fit a no-duration baseline; validation+test were scored once.

**Verdict: inconclusive by the preregistered rules — the closest to
support of the reply-cue tests so far, but below the bar and with the
annotation rival live.** Held-out eligible 2,067 (681 long, 669 middle,
717 short, 160 outcomes); primary session × A-type strata 1,046
opportunities (512 long, 534 short, 64 outcomes; 142 strata, 73 sessions,
48 days). Pooled rates 69/681 = 10.13% after long vs 37/717 = 5.16%
after short; raw within-stratum RD **+0.0361**, adjusted RD **+0.0259**
(session-bootstrap 95% CI [+0.0011,+0.0507]; day CI [+0.0035,+0.0497];
permutation p = 0.0865 two-sided, 0.0431 one-sided). The estimate is
below the +0.03 meaningful-effect bar, so effort at that size is neither
supported nor refuted; the interval also covers +0.03.

What helps the effort reading: dose is monotone (mean residuals short
−0.0251, middle −0.0048, long +0.0121; middle vs short +0.0155),
validation (+0.0342) and test (+0.0175) agree in sign, leave-one-session
(+0.0197 to +0.0298), leave-one-day (+0.0198 to +0.0304), and
leave-one-type (+0.0180 without Neo to +0.0397 without Luna) ranges stay
positive, placebo (5,10] s is −0.0018, B-pool shifts (+0.0089/+30 s,
−0.0022/+60 s raw) sit well below the real raw RD, and pair exclusions
stay positive (+0.0096 excluding both confusable pairs). No-overlap
(+0.0312) and clean-turn (+0.0211) sensitivities hold up.

What blocks support, beyond the sub-bar estimate: same-type onsets rise
even more after long A (+0.0344), so cross-minus-same is **−0.0085** —
long whistles mark generally active stretches, not specifically
cross-type replies. The latency profile is not a short-lag peak
([0.5,1) +0.0153, [1,1.5) +0.0091, [1.5,2] +0.0091, (2,4] +0.0318).
Any-label placebo (5,10] s adjusted RD is **+0.0561** and any-label
pre-window +0.0127, so labelled activity of every kind is elevated around
long A, as dense-stretch annotation predicts. Subtype adjustment cuts the
estimate to +0.0146, though local-density (+0.0257) and
session-median-duration/SNR (+0.0254) baselines do not move it. First-B
duration/SNR barely differ (0.88 vs 0.81 s; 13.81 vs 13.54 dB), but
placebo-window labels after long A are higher-SNR (15.66 vs 13.03 dB).
B identity gain is −0.0983 bits/B opportunity (95% CI [−0.2384,+0.0265];
top-1 35/64 baseline vs 31/64 with exposure). Per-type estimates are
heterogeneous: Dana +0.2501 and Nana +0.1374 on few strata, Yosefa
−0.0995, Luna +0.0104 on the most data. Exploratory thresholds/windows
range +0.0084 (quartile) to +0.0512 ([0.5,4] s window). Planted
calibration: a true +0.03 clears the +0.03 estimate bar in 53% of worlds.
Independent plain-loop recount passed after it caught an overlap-scan bug
(one train Neo opportunity; primary estimate unchanged at +0.0259); two
runs identical apart from runtime.

**Strongest limitation.** Labeled box duration mixes caller effort,
subtype, merged contours, and annotator selection in dense stretches;
labels are types on one hydrophone, not verified callers/listeners, and a
missing B label is not silence. The any-label placebo and same-type rise
mean "long A sits in busy, well-labeled stretches" remains a live rival
to "long A solicits a reply".

### Next test (H32 follow-up)

Run the same frozen duration-tercile exposure on exhaustively detected
continuous audio with localized callers, where detection completeness does
not depend on stretch density, powered ≥80% at +0.03, and pre-register
cross-minus-same > 0 as a support condition.

## Bout initiation (H33, 2026-12-23)

**Question.** Does a signature whistle A that opens a labeled bout (no
labeled signature onset in the prior 60 s, with ≥60 s of observed session
before A) predict a different signature type B starting 0.5–2.0 s after A
ends more often than a mid-bout A (previous labeled signature onset
10–60 s earlier), beyond session/type/duration/SNR/longer-run activity?
Contact-call initiation predicts a positive lift; isolation or an
annotation gap predicts the opposite; annotation-cluster restart can
mimic initiation.

Plan: [h33-bout-initiation-plan.md](../../experiments/h33-bout-initiation-plan.md). The branch was snapshot-pushed (plan `7e0025b`, script+result `e6b9278`, record `e8f7bc6`); the original local commits are not in the pushed history and the plan and evidence commits landed seconds apart, so plan-before-scoring order can't be verified from the pushed history. Script:
[h33_bout_initiation.py](../../experiments/h33_bout_initiation.py)
(S01 `labels.csv` only, revision `1026daf811`). Train sessions fit a
no-prior-gap baseline (duration/SNR included; features encoding the
prior-60 s gap excluded); validation+test were scored once.

**Verdict: inconclusive by the preregistered rules, leaning against
initiation.** Held-out eligible 2,024 (447 bout-opening, 375 mid-bout,
1,202 with prior gap <10 s, 155 outcomes; 115 sessions/64 days); primary
session × A-type strata 555 opportunities (243 exposed, 312 comparison,
26 outcomes; 126 strata, 73 sessions, 50 days). Pooled rates 29/447 =
6.49% after bout-opening vs 24/375 = 6.40% after mid-bout; raw
within-stratum RD **−0.0150**, adjusted RD **−0.0116** (session-bootstrap
95% CI [−0.0506,+0.0301]; day CI [−0.0515,+0.0323]; permutation
p = 0.5638 two-sided, 0.7108 one-sided). The interval's upper bound sits
just above the +0.03 meaningful-effect bar, so a ≥+3-point initiation
lift is neither supported nor quite refuted.

Dose runs the wrong way for initiation: mean residuals by prior-gap band
are +0.0086 (<2 s), −0.0106 ([2,10) s), −0.0236 ([10,60) s), −0.0308
(≥60 s), and the continuous slope is −0.0060 per doubling of prior gap —
cross-type onsets are commonest right after another signature onset, not
after quiet. Latency shows no short-lag peak ([0.5,1) −0.0003, [1,1.5)
−0.0027, [1.5,2] −0.0124; (2,4] +0.0352 and placebo (5,10] +0.0123 are
later-window elevations, not a reply-latency signal). Same-type onsets
rise after bout-opening A (+0.0311), so cross-minus-same is **−0.0427**:
the opener tends to repeat itself rather than draw another type in
0.5–2.0 s. Validation (−0.0470) and test (+0.0296) disagree in sign;
leave-one-session (−0.0184 to −0.0030), leave-one-day (−0.0243 to
−0.0033), and leave-one-type (−0.0280 without Luna to −0.0066 without
Nana) ranges stay negative. Pair exclusions move the estimate only to
−0.0025 (Nana–Yosefa), −0.0079 (Neo–Dana), +0.0012 (both); no-overlap
−0.0125, clean-turn −0.0184. Exploratory gap thresholds agree (30 s:
−0.0152; 120 s: −0.0178); the [0.5,4] s window is +0.0308, driven by
the (2,4] s band. B-pool shifts (+30 s −0.0334, +60 s −0.0382 raw) sit
below the real raw RD.

Bias probes do not rescue initiation: any-label placebo adjusted RD is
+0.0214 (pre-window is mechanically empty for both arms — 0 outcomes —
so its +0.0230 is baseline-only), the annotation-restart split gives
−0.0122 where no label of any kind precedes A (420/447 exposed) and
+0.0095 on only 27 exposed A with a non-signature label in the prior
60 s, and density (−0.0126), session-phase (−0.0113), subtype (−0.0094),
duration/SNR-quadratic (−0.0113), and duration/SNR-matched (−0.0251)
sensitivities all stay negative. Bout-opening A are slightly shorter
(0.760 vs 0.802 s) and quieter (10.54 vs 12.45 dB); first B after them is
shorter (0.70 vs 0.85 s) and lower-SNR (11.33 vs 13.96 dB). B identity
gain is +0.0044 bits/B opportunity (95% CI [−0.2452,+0.2852]; top-1
11/26 both). Per-type estimates are heterogeneous and sparse (Dana
+0.5454 on 2 strata, Nana −0.1159, Luna +0.0184 on the most strata).
Planted calibration: a true +0.03 clears the +0.03 estimate bar in 52%
of worlds (SD ≈0.030). Independent plain-loop recount passed; two runs
identical apart from runtime.

**Strongest limitation.** A labeled 60 s gap mixes true quiet, isolation,
and annotator non-coverage; labels are types on one hydrophone, not
verified callers/listeners, and a missing B label is not silence. Only 26
primary-strata outcomes leave the interval wide enough to just cover
+0.03.

### Next test (H33 follow-up)

Run the same frozen prior-gap exposure on exhaustively detected
continuous audio with localized callers, where a 60 s gap is verified
quiet rather than missing labels, powered ≥80% at +0.03, with the
same-type repetition contrast pre-registered alongside cross-type onset.

## Pitch height (H34, 2026-12-23)

**Question.** Does a signature whistle A whose median f0 (frames with
`f0_conf >= 0.2`, at least 5 frames) is in its type's train upper tercile
predict a different signature type B starting 0.5–2.0 s after A ends more
often than A in the lower tercile, beyond session/type/local
activity/duration/SNR/repetition? Pitch-height salience predicts a
positive lift; subtype/identity marking and tracker/annotation
measurement are the strongest rivals.

Plan: [h34-pitch-height-plan.md](../../experiments/h34-pitch-height-plan.md).
Pushed commits: plan `0aa30e2`, script+result `65db3ff`, record entry to follow. Snapshot-pushed: the branch is snapshot-pushed, so plan-before-scoring
order can't be verified from the snapshot-pushed history. Script:
[h34_pitch_height.py](../../experiments/h34_pitch_height.py)
(S01 `labels.csv` + `f0.csv`, revision `1026daf811`). Train sessions fit
the tercile cuts (Shy used the overall fallback) and a no-pitch baseline
(duration/SNR included); validation+test were scored once.

**Verdict: failed by the preregistered rules for a meaningful
pitch-height effect.** Held-out eligible 1,958 (613 high, 611 middle,
734 low, 155 outcomes; 115 sessions/64 days); primary session × A-type
strata 1,039 opportunities (472 exposed, 567 comparison, 69 outcomes;
140 strata, 79 sessions, 51 days). Pooled rates 45/613 = 7.34% after
high vs 62/734 = 8.45% after low; raw within-stratum RD **−0.0017**,
adjusted RD **−0.0051** (session-bootstrap 95% CI [−0.0367,+0.0258];
day CI [−0.0369,+0.0300]; permutation p = 0.7636 two-sided, 0.6158
one-sided). The estimate is at/below zero and the session interval's
upper bound sits below the +0.03 meaningful-effect bar, so a ≥+3-point
pitch-height lift is refuted on these labels; smaller effects are not.

Controls run against salience: dose residuals fall with pitch (low
+0.0003, middle −0.0059, high −0.0144) and the continuous slope is
−0.0045 per semitone. Latency is near zero at short lags ([0.5,1)
−0.0032, [1,1.5) −0.0023, [1.5,2] +0.0073; (2,4] −0.0045, (4,8]
−0.0184), placebo (5,10] −0.0137, pre-window −0.0382. Same-type onsets
rise after high A (+0.0390), so cross-minus-same is **−0.0441**: a
higher rendition tends to be followed by its own type, not another.
Validation (−0.0197) and test (+0.0095) disagree in sign;
leave-one-session (−0.0107 to +0.0013), leave-one-day (−0.0112 to
+0.0025), and leave-one-type (−0.0292 without Neo to +0.0051 without
Yosefa) ranges stay near zero. Pair exclusions give −0.0021
(Nana–Yosefa), −0.0031 (Neo–Dana), −0.0002 (both), −0.0010 (Nana/Yosefa
as A or B); no-overlap +0.0066, clean-turn −0.0061. Exploratory variants
agree (overall terciles −0.0572, median split −0.0007, quartiles
−0.0023, `f0_conf` 0.1/0.3 −0.0145/−0.0072, mean f0 −0.0159,
`f0_ok`-only −0.0051). B-pool shifts (+30 s +0.0074, +60 s +0.0081 raw)
sit above the real raw RD.

Bias probes do not rescue salience: any-label placebo adjusted RD is
+0.0062 with any-label pre-window −0.0573, density (−0.0054),
session-median-pitch/SNR (−0.0046), and subtype-adjusted (−0.0023)
baselines leave the estimate negative. First B after high A is
higher-pitched (11,932 vs 11,326 Hz; placebo window 11,816 vs
11,034 Hz), so pitch clusters in time regardless of the reply window —
consistent with session/subtype pitch drift, not a reply cue. B
identity gain is +0.1040 bits/B opportunity (95% CI [−0.0205,+0.2401];
top-1 35/69 vs 38/69), interval covering zero. Per-type estimates are
heterogeneous and sparse (Dana −0.3618 on 8 strata, Nana +0.1215,
Yosefa −0.1443, Neo +0.0422, Luna −0.0070 on the most strata). Planted
calibration: a true +0.03 clears the +0.03 estimate bar in 56% of
worlds (SD ≈0.020). Independent plain-loop recount passed (overlap
scan checks all earlier boxes); two runs identical apart from runtime.

**Strongest limitation.** Median f0 from `f0.csv` mixes rendition pitch
with subtype mix and tracker octave/harmonic error (H21); labels are
types on one hydrophone, not verified callers/listeners, and a missing
B label is not silence. The day-bootstrap interval just reaches +0.03,
so the refutation rests on the preregistered session interval.

### Next test (H34 follow-up)

Run the same frozen median-f0 tercile exposure on exhaustively detected
continuous audio with localized callers and independently tracked
contours, powered ≥80% at +0.03, with the same-type repetition contrast
pre-registered alongside cross-type onset.

## FM extent (H35, 2026-12-23)

**Question.** Does a signature whistle A with a wide frequency-modulation
extent — robust f0 range (95th−5th percentile of the H15-cleaned 20 ms
contour, semitones, `f0_conf ≥ 0.2`) in its type's train upper tercile —
predict a different signature type B starting 0.5–2.0 s after A ends more
often than a narrow-extent A at or below the lower tercile cut, beyond
session/type/duration/SNR/local activity? An exaggerated, effortful
rendition as solicitation predicts a positive lift; tracker/annotation
artefact (f0 jumps, harmonics, a second whistle in A's box, dense-stretch
labeling) predicts any-label and neighbour-SNR elevation instead. Unsigned
extent is distinct from H24's ending drop and from a signed net sweep.

Plan: [h35-fm-extent-plan.md](../../experiments/h35-fm-extent-plan.md).
Pushed commits: plan `efbdf1c`, script+result `5218f68`, record entry to follow. The branch was snapshot-pushed, so the original local commits are not in the pushed history and plan-before-scoring order can't be verified from the pushed history.
Script: [h35_fm_extent.py](../../experiments/h35_fm_extent.py) (S01
`labels.csv` + `f0.csv`, revision `1026daf811`). Train sessions fit tercile
cuts and a no-extent baseline (duration/SNR/activity included);
validation+test were scored once. No type needed the overall-cut fallback.

**Verdict: inconclusive by the preregistered rules.** Held-out eligible
1,786 (557 wide, 551 middle, 678 narrow, 142 outcomes; 113 sessions/64
days); primary session × A-type strata 887 opportunities (436 exposed,
451 comparison, 55 outcomes; 115 strata, 73 sessions, 52 days). Pooled
rates 56/557 = 10.05% after wide vs 45/678 = 6.64% after narrow; raw
within-stratum RD **+0.0194**, adjusted RD **+0.0068** (session-bootstrap
95% CI [−0.0278,+0.0408]; day CI [−0.0238,+0.0389]; permutation
p = 0.6948 two-sided, 0.3466 one-sided). The interval covers both zero and
the +0.03 meaningful-effect bar, so a ≥+3-point solicitation lift is
neither supported nor refuted. Equal-session RD is −0.0214 and equal-day
−0.0085: the positive weighted estimate rests on larger strata.

Dose is weak: mean residuals −0.0147 (narrow), −0.0155 (middle), +0.0001
(wide); middle-vs-narrow adjusted RD +0.0220 exceeds wide-vs-narrow, and
the continuous slope is only +0.0039 per +3 st. Latency has no clean
short-lag peak ([0.5,1) +0.0107, [1,1.5) −0.0133, [1.5,2] +0.0177,
(2,4] +0.0105); placebo (5,10] +0.0068 equals the primary and pre-window
is +0.0056. Same-type onsets fall after wide A (−0.0330), so
cross-minus-same is +0.0398 — the one control favouring a cross-type
reading. Validation (+0.0150) and test (−0.0002) disagree; leave-one-
session (+0.0010 to +0.0132), day (+0.0009 to +0.0122), and type
(+0.0009 without Dana to +0.0121 without Luna) ranges stay positive but
small. Pair exclusions: Nana–Yosefa +0.0033, Neo–Dana −0.0056, both
−0.0096; no-overlap +0.0140, clean-turn −0.0087. B-pool +30 s shift raw
RD (+0.0331) exceeds the real raw RD; +60 s is −0.0205.

Bias probes keep the artefact rival live: any-label placebo adjusted RD
is **+0.0463**, nearly seven times the primary, any-label pre-window
+0.0217, and first-B SNR is higher after wide A (15.03 vs 12.06 dB;
placebo window 16.18 vs 12.03 dB) — wide measured extent travels with
clearer, denser labeled stretches. Density (+0.0068), session-median
(+0.0059), subtype (+0.0067), and duration²/SNR² (+0.0062) baselines
barely move the estimate, but duration/SNR-tercile matched strata flip it
to −0.0010. Stricter f0 variants stay small-positive (conf ≥0.3 +0.0094,
conf ≥0.1 +0.0126, 90th−10th +0.0052; `f0_ok`-only identical to primary
because every eligible A is `f0_ok`), while raw max−min extent (−0.0048),
overall terciles (−0.0215), and top-vs-bottom quartile (−0.0091) go
negative. B identity gain is −0.0756 bits/B opportunity (95% CI
[−0.2011,+0.0749]; top-1 28/55 baseline vs 26/55 exposed). Per-type
estimates are sparse and heterogeneous (Dana +0.1834 on 8 strata, Luna
+0.0009 on 38, Yosefa −0.0684, Shy −0.9419 on 1 stratum). Planted
calibration: a true +0.03 clears the +0.03 estimate bar in 48% of worlds
(SD ≈0.023). Independent plain-loop recount (own f0 extent, all earlier
boxes) passed; two runs identical apart from runtime.

**Strongest limitation.** Measured extent on one hydrophone mixes true
rendition width with tracker error (H21 audit), harmonics, merged
contours, and annotator selection; labels are types, not verified
callers/listeners, and a missing B label is not silence. Only 55
primary-strata outcomes leave the interval covering +0.03.

### Next test (H35 follow-up)

Run the same frozen extent-tercile exposure on exhaustively detected
continuous audio with localized callers and independently traced contours,
where detection completeness and contour quality do not depend on clip
clarity, powered ≥80% at +0.03, with the any-label placebo contrast
pre-registered alongside cross-type onset.

## Same-type re-entry (H37, 2026-12-23)

**Question.** Does a signature whistle A whose previous same-type
labeled onset was ≥60 s earlier — while another signature type was
labeled within the prior 60 s, so the session was active and A is a
re-entry rather than a bout opening — predict a different signature
type B starting 0.5–2.0 s after A ends more often than an A whose
previous same-type onset was 10–60 s earlier (also with another type
labeled in the prior 60 s), beyond session/type/duration/SNR/recent
other-type activity/longer-run activity? A returning-caller account
predicts a positive lift; a peripheral/drifting caller predicts the
opposite; annotation coverage of the same type can mimic re-entry.
Distinct from H26 (same-type count in prior 10 s) and H33 (no labeled
signature onset of any type in prior 60 s).

Plan: [h37-same-type-reentry-plan.md](../../experiments/h37-same-type-reentry-plan.md).
Pushed commits: plan `7f98551`, script+result `e557ae0`, record entry to follow. The
branch was snapshot-pushed, so the original local commits are not in
the pushed history and the plan and evidence commits landed seconds
apart; plan-before-scoring order therefore can't be verified from the
pushed history. Script:
[h37_same_type_reentry.py](../../experiments/h37_same_type_reentry.py)
(S01 `labels.csv` only, revision `1026daf811`). Train sessions fit a
no-same-type-gap baseline (duration/SNR and recent other-type activity
included); validation+test were scored once.

**Verdict: inconclusive by the preregistered rules — the abstention
rule triggered.** Held-out eligible 788 (149 re-entry, 164 recent-same,
475 with same-type gap <10 s, 69 outcomes; 82 sessions/52 days);
primary session × A-type strata only 148 opportunities (58 exposed,
90 comparison, 16 outcomes; 40 strata, 27 sessions, 24 days), below
the preregistered minima (30 sessions, 100 exposed, 20 outcomes).
Pooled rates 17/149 = 11.41% after re-entry vs 19/164 = 11.59% after
recent-same; raw within-stratum RD **+0.0016**, adjusted RD
**−0.0105** (session-bootstrap 95% CI [−0.0931,+0.0723]; day CI
[−0.0939,+0.0721]; permutation p = 0.8350 two-sided, 0.5766
one-sided). The interval covers both zero and +0.03 with room to
spare, so a ≥+3-point re-entry lift is neither supported nor refuted;
the design is underpowered on these labels (planted calibration: a
true +0.03 clears the +0.03 estimate bar in only 42% of worlds,
SD ≈0.058).

Controls give no rescue and mostly lean against: dose residual means
by same-type-gap band are −0.0097 (<2 s), −0.0291 ([2,10) s), +0.0115
([10,60) s), −0.0289 (≥60 s), and the continuous slope is −0.0066 per
doubling of same-type gap. Latency has no short-lag peak ([0.5,1)
−0.0005, [1,1.5) −0.0419, [1.5,2] +0.0198; placebo (5,10] +0.0379 and
any-label placebo +0.0302 exceed the primary). Same-type onsets rise
after re-entry A (+0.0274), so cross-minus-same is **−0.0379**.
Validation (+0.0195) and test (−0.0449) disagree in sign;
leave-one-session (−0.0319 to +0.0085) and leave-one-type (−0.0261
without Yosefa to +0.0019 without Luna) ranges cross zero. Pair
exclusions: −0.0175 (Nana–Yosefa), +0.0017 (Neo–Dana), −0.0035
(both), −0.0581 excluding Nana/Yosefa as A or B; no-overlap −0.0309,
clean-turn +0.0052. Exploratory thresholds are more negative (30 s:
−0.0494; 120 s: −0.0645), and dropping the active-session requirement
gives −0.0091, close to H33's bout-initiation estimate. B-pool shifts
(+30 s −0.0765, +60 s −0.0983 raw) sit below the real raw RD.
Density (−0.0107), session-phase (−0.0115), subtype (−0.0144),
duration/SNR-quadratic (−0.0106), and duration/SNR-matched (−0.0782,
29 strata opportunities) sensitivities stay negative. Re-entry A are
slightly shorter (0.793 vs 0.836 s) and quieter (11.72 vs 13.85 dB);
first B after them is shorter (0.81 vs 0.99 s) and lower-SNR (12.81 vs
16.27 dB). B identity gain is −0.0828 bits/B opportunity (95% CI
[−0.2785,+0.1320]; top-1 9/16 base, 12/16 exposed-aware). Independent
plain-loop recount passed; two runs identical apart from runtime.

**Strongest limitation.** Power: the active-session requirement that
separates re-entry from bout initiation, plus session × type strata,
leaves 16 primary outcomes, so almost any plausible effect fits the
interval. Beyond that, a labeled same-type absence mixes true absence,
distance, and annotator non-coverage; labels are types on one
hydrophone, not verified callers/listeners, and a missing B label is
not silence.

### Next test (H37 follow-up)

Run the same frozen same-type-gap exposure on exhaustively detected
continuous audio with localized callers, where a same-type absence is
verified rather than missing labels, powered ≥80% at +0.03 — or pool
independent populations/sessions until primary strata clear the
abstention minima with margin.

## Chorus diversity (H38, 2026-12-23)

**Question.** Does a signature whistle A preceded in the prior 120 s by
at least three distinct other signature types predict a different
signature type B starting 0.5–2.0 s after A ends more often than an A
preceded by at most one distinct other type, beyond session/type, total
local activity count, duration/SNR and longer-run history? Chorus/social
facilitation predicts a positive lift; total local activity (the key
rival — three distinct types requires at least three other onsets) and
annotation density predict the same raw sign with no diversity effect.

Plan: [h38-chorus-diversity-plan.md](../../experiments/h38-chorus-diversity-plan.md).
The original prior-10 s window was amended to 120 s before outcome
scoring because the 10 s exposure almost never occurs (3 held-out
exposed; counts only inspected, disclosed in the plan). The branch is to
be snapshot-pushed (pushed commits: plan `92ecbc0`, script+result `f762f33`, record entry to follow); the original local
commits will not be in the pushed history and plan/evidence commits may
land seconds apart, so plan-before-scoring order can't be verified from
the pushed history. Script:
[h38_chorus_diversity.py](../../experiments/h38_chorus_diversity.py)
(S01 `labels.csv` only, revision `1026daf811`). Train sessions fit a
baseline adjusting for total/same-type/non-signature prior-120 s counts
(duration/SNR included; diversity itself excluded); validation+test were
scored once.

**Verdict: inconclusive by the preregistered rules (abstention),
leaning against chorus diversity.** Held-out eligible 1,958 (121 diverse
D≥3, 282 D=2, 1,555 sparse D≤1, 150 outcomes; 112 sessions/63 days);
primary session × A-type strata only 346 opportunities (101 exposed, 245
comparison, 26 outcomes; 34 strata, 15 sessions, 15 days), so the
<30-session abstention rule triggered. Pooled rates 11/121 = 9.09% after
diverse-chorus vs 113/1,555 = 7.27% after sparse-chorus; raw
within-stratum RD **−0.0016**, adjusted RD **−0.0312**
(session-bootstrap 95% CI [−0.1082,+0.0313]; day CI [−0.1091,+0.0302];
permutation p = 0.4225 two-sided, 0.7866 one-sided). The interval just
covers the +0.03 meaningful-effect bar, so a ≥+3-point diversity lift is
neither supported nor quite refuted, but the point estimate, dose and
controls all lean against it.

Dose runs the wrong way for facilitation: mean residuals by diversity
band are −0.0181 (D=0), +0.0095 (D=1), −0.0096 (D=2), −0.0219 (D≥3),
while mean total prior-120 s count rises 3.61 → 8.07 → 9.38 → 14.13;
the continuous slope is −0.0144 per additional distinct type, D=2 vs
D≤1 is −0.0291 and D≥3 vs D=1 is −0.0664. Latency shows no short-lag
peak ([0.5,1) −0.0011, [1,1.5) −0.0192, [1.5,2] −0.0131; (2,4] +0.0068,
(4,8] +0.0545 and placebo (5,10] **+0.0783** are later-window
elevations), and the pre-window is **+0.1557** — diverse-chorus A simply
sits inside dense stretches. Same-type onsets fall after diverse A
(−0.0827), so cross-minus-same is +0.0516, but with a negative primary
that is composition, not facilitation. Validation (−0.0311) and test
(−0.0312) agree; leave-one-session (−0.0573 to −0.0138), leave-one-day
(same) and leave-one-type (−0.0438 without Shy to −0.0192 without Dana)
ranges stay negative. Pair exclusions (−0.0202 Nana–Yosefa, −0.0175
Neo–Dana, −0.0086 both, −0.0541 Nana/Yosefa as A or B), no-overlap
(−0.0268) and clean-turn (−0.0449) stay negative. Exploratory D≥4
(−0.0450) and D≥2 (−0.0370) agree. B-pool shifts (+30 s +0.0663, +60 s
+0.0519 raw) sit far above the real raw RD −0.0016.

Rival probes: dropping the activity counts moves the estimate only to
−0.0067 (activity adjustment makes it more negative, not less), and
activity-matched strata give −0.0449, so total activity does not explain
a hidden positive diversity effect. Density (−0.0261), session-phase
(−0.0286), subtype (−0.0337), duration/SNR-quadratic (−0.0314) and
duration/SNR-matched (−0.0584) sensitivities stay negative; any-label
placebo is −0.0894 adjusted. Diverse A are longer (0.861 vs 0.811 s) and
louder (14.08 vs 12.54 dB); first B after them is higher-SNR (17.24 vs
13.78 dB, n=11) and 10/11 first B types were already in the prior chorus
(vs 45/113 after sparse A) — composition of who is present, not a timing
lift. B identity gain is −0.0672 bits/B opportunity (95% CI
[−0.1985,+0.0754]; top-1 4/26 vs 7/26). Per-type estimates are sparse
and heterogeneous (Shy +1.0151 on 1 stratum, Dana −0.3531, Neo −0.1456,
Nikita +0.0475). Planted calibration: a true +0.03 clears the +0.03
estimate bar in 53% of worlds (SD ≈0.040). Independent plain-loop
recount passed; two runs identical apart from runtime.

**Strongest limitation.** Only 15 primary sessions and 26 primary-strata
outcomes: diverse-chorus A is rare in labeled data (the 10 s version
essentially never occurs), labels are types on one hydrophone, not
verified callers/listeners, missing B labels are not silence, and a
120 s labeled chorus mixes social presence with annotation coverage.

### Next test (H38 follow-up)

Run the same frozen D≥3 vs D≤1 prior-120 s exposure, with total-count
adjustment, on exhaustively detected continuous audio with localized
callers, where chorus composition is measured rather than label-sampled,
powered ≥80% at +0.03 with ≥30 primary sessions pre-registered.

## Non-signature priming (H39, 2026-12-24)

**Question.** Does a signature whistle A preceded by at least one non-signature whistle (NSW_1/2/3) onset in the prior 5 s predict a different signature type B starting 0.5–2.0 s after A ends more often than an A with no NSW onset in the prior 60 s, beyond session/type/activity/duration/SNR/habits? Distinct from H11 (when/where NSW happen) and H13 (NSW_1 bouts after SW_Dana).

**Verdict: inconclusive — preregistered abstention triggered (underpowered).** Held-out eligible 2,024 (48 primed, 168 recency-only, 1,808 no-NSW-60 s, 155 outcomes, 115 sessions/64 days); primary strata 400 opportunities (42 exposed, 358 comparison, 19 outcomes, 32 strata, 24 sessions, 19 days), below the 30-session/100-exposed/20-outcome minima. Pooled 4/48 = 8.33% vs 142/1,808 = 7.85%; raw RD −0.0012; adjusted RD **−0.0076**, session CI **[−0.0612,+0.0477]**, day CI [−0.0650,+0.0505], permutation p=0.8542 two-sided. A ≥+3-point priming lift is neither supported nor refuted.

Plan: [h39-nsw-priming-plan.md](../../experiments/h39-nsw-priming-plan.md). Pushed commits: plan `a664296`, script+result `d47df8e`, record entry to follow (branch snapshot-pushed; original local commits are not in the pushed history and plan-before-scoring order can't be verified from the pushed history). Script: [h39_nsw_priming.py](../../experiments/h39_nsw_priming.py), labels.csv only (S01 revision 1026daf811, SHA-256 verified), recount PASS, two runs deterministic apart from runtime.

Controls lean against priming: dose residuals none60 −0.0044, recency-only −0.0414, 1-in-5 s −0.0160, ≥2-in-5 s −0.0201; primed vs recency-only −0.0468; continuous log-time-since-NSW slope +0.0035 (wrong sign); latency peak at (4,8] s (+0.0636), not short lag; placebo (5,10] +0.0155; pre-window +0.1078 — primed A sits in already-active stretches; same-type −0.1781 (cross-minus-same +0.1705, composition: primed A rarely repeats); any-label placebo −0.1343; B-pool shifts −0.0349/+0.0644 bracket raw; pair exclusions −0.0064 to +0.0050; no-overlap −0.0044; clean-turn −0.0143; validation −0.0212 vs test +0.0083; NSW_1-only −0.0051; prior-2 s +0.0066, prior-10 s −0.0006; activity-matched −0.0526; density/phase/subtype/quad −0.0118 to −0.0059; identity gain −0.0474 bits/B; planted +0.03 clears the bar 53% (SD ≈0.057).

**Strongest limitation:** power — only 48 held-out primed A (42 in primary strata, 4 pooled outcomes); NSW labels mix unknown callers, possible copies/double-labels, and annotator coverage (H11); types on one hydrophone, missing B/NSW labels are not silence.

**Next decisive test:** same frozen prior-5 s NSW exposure on exhaustively detected continuous audio with localized callers, powered ≥80% at +0.03, any-label placebo preregistered. No discovery changed; timing alone passes no REPLY check.

## Session phase (H40, 2026-12-24)

**Question.** Does a signature whistle A in the first third of its
recording session (onset ≥180 s so prior-activity history is observed)
predict a different signature type B starting 0.5–2.0 s after A ends more
often than a last-third A, beyond session, A type, local
activity/repetition, A duration, and A SNR? Early-session social
engagement predicts a positive lift; denser or more completely annotated
early activity predicts placebo/same-type elevations instead.

Plan: [h40-session-phase-plan.md](../../experiments/h40-session-phase-plan.md).
Pushed commits: plan `82a5020`, script+result `7523465`, record entry to follow (snapshot-push placeholder; original local commits
will not be in the pushed history and plan-before-scoring order can't be
verified from it). Script:
[h40_session_phase.py](../../experiments/h40_session_phase.py)
(S01 `labels.csv` only, revision `1026daf811`). Train sessions fit a
no-progress baseline (type/duration/SNR/activity/history included);
validation+test were scored once.

**Verdict: inconclusive by the preregistered rules — abstention
triggered.** Held-out eligible 1,867 (1,067 early, 405 middle, 395 late,
138 outcomes; 111 sessions/63 days), but primary session × A-type strata
hold only 318 opportunities (176 early, 142 late, 17 outcomes; 35 strata,
27 sessions, 20 days), below the 30-session/20-outcome minima. Pooled
rates are 85/1,067 = 7.97% early vs 31/395 = 7.85% late; raw
within-stratum RD **+0.0135**, adjusted RD **+0.0107**
(session-bootstrap 95% CI [−0.0546,+0.0626]; day CI [−0.0656,+0.0629];
permutation p = 0.7720 two-sided, 0.3798 one-sided). Equal-session
(−0.0279) and equal-day (−0.0309) RDs are negative, and validation
(+0.0447) and test (−0.0517) disagree in sign.

Controls run against an early-engagement reading: dose residual means
are −0.0107 (first), −0.0124 (middle), −0.0020 (last) — last third on
top — and the continuous slope is +0.0036 per +1/3 progress (wrong sign).
Latency is negative at [0.5,1) s (−0.0112) with the elevation at
[1.5,2] s (+0.0152), (4,8] s (+0.0877), and placebo (5,10] s (+0.0694);
pre-window is +0.0305. Same-type onsets rise much more after early A
(+0.0581), so cross-minus-same is **−0.0475**. B-pool shifts (+30 s
+0.0142, +60 s +0.0252 raw) bracket/exceed the real raw RD. Pair
exclusions give +0.0105/+0.0142/+0.0138, but excluding Nana/Yosefa as A
or B flips to −0.0179; no-overlap +0.0143, clean-turn −0.0107.
Exploratory first-vs-last quartile (−0.0222) and half (−0.0137) are
negative. Leave-one-session (−0.0182 to +0.0227), leave-one-day
(−0.0182 to +0.0233), and leave-one-type (−0.0077 to +0.0289) ranges
straddle zero; per-type estimates are sparse and heterogeneous (Dana
−0.3618 on 3 strata, Yosefa +0.1444 on 7, Luna +0.0107 on 12).

Bias probes keep the activity/annotation rival live: any-label placebo
+0.0534 (any-label pre-window −0.0290), no-activity baseline +0.0161 vs
activity-adjusted +0.0107, density +0.0105, session-median +0.0105,
subtype +0.0032, duration/SNR-quadratic +0.0099, duration/SNR-matched
−0.0025, activity-matched +0.0141. Early A are longer (0.824 vs 0.789 s)
and higher-SNR (13.28 vs 12.25 dB); first-B SNR is similar (14.20 vs
14.39 dB) while placebo-window B SNR is lower after early A (13.57 vs
15.07 dB). Prior other-type counts are lower early (1.29 vs 1.50) and
whole-session labeled density is identical (0.74/min both arms). B
identity gain is +0.0785 bits/B opportunity (95% CI [−0.0764,+0.2585],
top-1 7/17 baseline vs 8/17 with phase) on only 17 B opportunities.
Planted calibration: a true +0.03 clears the +0.03 estimate bar in 48%
of worlds (SD ≈0.045). Independent plain-loop recount passed (all
earlier boxes scanned for overlap); two runs identical apart from
runtime.

**Strongest limitation.** Power and strata sparsity: labeled types are
phase-clustered within sessions, so only 35 session × type strata contain
both early and late A and only 17 primary outcomes remain; the interval
fits almost any plausible effect. Labels are types on one hydrophone,
missing B is not silence, and session phase mixes animal behaviour with
annotation coverage over the recording.

### Next test (H40 follow-up)

Run the same frozen first-third vs last-third exposure on exhaustively
detected continuous audio with localized callers, powered ≥80% at +0.03
with at least 30 primary sessions, pre-registering cross-minus-same and
the placebo contrast alongside cross-type onset.

## Same-type overlap chorus (H41, 2026-12-24)

**Verdict: failed.** A signature whistle overlapped by another labeled
whistle of the same type is followed by a different type *less* often,
not more: adjusted RD **−0.0481**, session 95% CI [−0.0946,−0.0022],
day CI [−0.0903,−0.0026], permutation p = 0.0058 two-sided. A ≥+3-point
same-type-chorus solicitation lift is refuted on these labels.

Plan: [h41-overlap-chorus-plan.md](../../experiments/h41-overlap-chorus-plan.md).
Pushed commits: plan `5492585`, script+result `c548729`, record entry in PR #38 (branch snapshot-pushed; original local commits are
not in the pushed history and plan-before-scoring order can't be
verified from the pushed history). Script:
[h41_overlap_chorus.py](../../experiments/h41_overlap_chorus.py).
Distinct from H4/H4o overlap avoidance (onset placement) and H26
repetition count: exposure is simultaneous same-type box overlap.

Held-out eligible 2,232 (330 overlap, 1,902 no-overlap, 180 outcomes;
116 sessions/64 days); primary session×type strata 1,001 opportunities
(316/685, 64 outcomes, 72 strata, 51 sessions, 39 days), so no
abstention. Pooled 18/330 = 5.45% vs 162/1,902 = 8.52%; raw RD
−0.0332. Validation −0.0232, test −0.0657; leave-one-session/day/type
ranges all negative.

Controls point to same-type continuation/double-labeling, not
solicitation: dose residuals fall with overlap count (+0.0039 /
−0.0210 / −0.0809 for 0/1/≥2; count≥2 had 0/55 outcomes), continuous
slope −0.0545 per unit overlap fraction, latency negative at every bin,
placebo (5,10] s −0.0402, pre-window +0.0439, same-type outcome
+0.1427 (cross-minus-same −0.1908), any-label placebo +0.0092,
B-pool shifts +0.0301/+0.0041 vs real raw −0.0332, pair exclusions
−0.0493..−0.0276, clean-turn −0.0361, density/phase/subtype/matched
−0.0480/−0.0481/−0.0523/−0.0231, identity gain −0.1772 bits/B.
Specificity contrast cuts the other way: cross-type-overlap-only A
(91 exposed) vs no overlap gave +0.0565 — overlapping *another* type
marks exchanges, overlapping one's *own* type marks a same-type bout.
Exposed A are longer (0.99 vs 0.81 s) and higher-SNR (14.91 vs
12.62 dB), consistent with merged/double-labeled contours. Independent
plain-loop recount (all earlier boxes) PASS; two runs deterministic
apart from runtime.

Departure from plan, disclosed after review: the plan makes a whistle eligible when its onset is at least 10 s into the session, but the script (and recount) used 60 s. The numbers above are under the 60 s rule; under the plan's 10 s rule the maintainer's rerun gives adjusted RD −0.0484, session 95% CI [−0.0923, −0.0029], verdict still failed.

**Strongest limitation.** Box overlap is not sound overlap (H10): a
same-type overlapping pair may be one contour double-labeled, two
animals, or merged annotation; labels are types on one hydrophone,
missing B is not silence.

### Next test (H41 follow-up)

Same frozen same-type-overlap exposure on exhaustively detected
continuous audio with localized callers, where overlapping same-type
whistles are verified as two sources, powered ≥80% at +0.03, with the
cross-type-overlap specificity contrast pre-registered.

## Partner recency and next-type identity (H42, 2026-12-24)

**Verdict: failed for a meaningful partner-return gain.** Conditional on
a partner P (most recent other signature type before A, age ≤ 60 s) and
a different-type B starting 0.5–2.0 s after A offset, B was P in
64/109 held-out opportunities (58.7%). But a train-fit baseline with
A→candidate transition habits, session-so-far candidate shares and each
candidate's own recent activity/recency already assigned mean
P(B = P) = 0.565. Adding the frozen recency-weighted partner feature
1[candidate = P]·exp(−partner age/10 s) changed held-out identity
log-loss by **−0.0051 bits/opportunity** (session 95% CI
[−0.0194,+0.0078], day CI [−0.0185,+0.0066]; validation −0.0022, test
−0.0080; 48 sessions, 37 days), refuting the pre-registered ≥+0.05-bit
meaningful gain on these labels. Pushed commits: plan `c5bceeb`, script+result `eb2e84e`, record entry to follow (snapshot-pushed;
original local commits are not in the pushed history and
plan-before-scoring order can't be verified from it). Plan:
[experiments/h42-partner-recency-plan.md](../../experiments/h42-partner-recency-plan.md).
Script: [experiments/h42_partner_recency.py](../../experiments/h42_partner_recency.py).
Data: S01 OpenWhistle classification-unbalanced revision `1026daf811`,
`labels.csv` only, SHA-256 verified in script; train 330 eligible
opportunities (89 sessions) fit both models, validation + test scored
once.

Controls do not rescue a partner effect: shuffled-partner gains have
median −0.0137 with 97.5th percentile +0.0030 (observed at the 85.1st
percentile, so the true partner beats most shuffles but by far less
than the meaningful bar); the (5,10] s placebo window gains +0.0039
with B = P in 62.6%, i.e. partner return is a minutes-scale activity
pattern, not specific to the reply window; τ = 2 s / 30 s / plain
indicator gains are −0.0012/−0.0055/−0.0046; excluding Nana/Yosefa,
Neo/Dana, or both pairs gives −0.0064/−0.0079/−0.0098; clean turns
+0.0027; partner-age bands all ≈ −0.005. Top-1 accuracy falls from
0.624 (baseline) to 0.606 (partner model); Brier worsens slightly
(0.5293 → 0.5311); calibration of the partner model is reasonable
(max-prob ≥0.6: mean confidence 0.797, accuracy 0.758, n=62).
Leave-one-session-out gain range [−0.0078,−0.0016]. Independent
plain-loop recount passed; two runs identical apart from runtime.
Counterexamples (largest losses) are printed by the script, e.g.
Nana after Luna answered by Nikita, Luna after Yosefa answered by Neo.

**Strongest limitation.** Only 109 held-out opportunities, and the
partner feature is near-collinear with candidate recency by
construction — this refutes an *incremental* partner-identity signal
beyond activity/recency on labeled types from one hydrophone, not
partner-directed replies by identified animals. Dana/Shy labels cannot
identify callers (H28); missing labels are not silence.

### Next test (H42 follow-up)

Same frozen partner feature on exhaustively detected continuous audio
with localized callers, powered ≥80% at +0.05 bits, or an independent
population; preregister the placebo-window contrast alongside.

## Rhythm regularity (H43, 2026-12-24)

Plan: [h43-rhythm-regularity-plan.md](../../experiments/h43-rhythm-regularity-plan.md).
Pushed commits: plan `d52e15b`, script+result `e172cab`, record entry to follow (branch snapshot-pushed; original local commits are
not in the pushed history, so plan-before-scoring order can't be
verified from it). Script:
[h43_rhythm_regularity.py](../../experiments/h43_rhythm_regularity.py).

Question: does A ending a regular same-type rhythm (CV of the two
same-type inter-onset intervals ending at A, both ≤60 s, in train lower
tercile ≤0.2440) predict a different type starting 0.5–2.0 s after
offset vs irregular A (CV >0.5896), beyond session/type/activity/
duration/SNR/repetition/mean IOI/habits?

Result: inconclusive, closest positive yet alongside H32. Held-out
eligible 992 (330 regular, 359 middle, 303 irregular, 57 outcomes, 84
sessions/55 days); primary strata 546 (288/258, 26 outcomes, 64 strata,
52 sessions/43 days). Pooled 22/330=6.67% vs 15/303=4.95%; raw RD
+0.0196; adjusted RD +0.0281, session CI [−0.0123,+0.0705], day CI
[−0.0086,+0.0688], permutation p=0.1317/0.0648. Below +0.03 bar, CI
covers zero: neither supported nor refuted. Dose monotone residuals
+0.0043/−0.0119/−0.0182; continuous slope −0.0019 per +0.1 CV; latency
[0.5,1)+0.0243, [1,1.5)+0.0196, [1.5,2]−0.0206, (2,4]+0.0302; placebo
−0.0098, pre −0.0007; same-type −0.0629, cross-minus-same +0.0910;
validation +0.0325, test +0.0239; LOO session/day/type all positive;
pair exclusions +0.0069 to +0.0286; clean-turn +0.0237; quartile
+0.0251, median split +0.0186. Robustness bundle passed.

Rivals: any-label pre-window +0.1128 — regular A is embedded in dense
labeled stretches, so annotation/co-activity remains live despite
activity/mean-IOI adjustment; duration/SNR-matched RD +0.0088;
identity gain −0.4141 bits/B (CI excludes 0). Mean IOI regular 5.46 s
vs irregular 11.21 s. Counterexample strata and per-type counts are in
script output (Neo +0.0351, Luna +0.0206 dominate). Planted +0.03
clears bar 52.5% (SD 0.0229). Recount PASS, two runs deterministic.

Strongest limitation: labeled IOIs mix true rhythm with annotator
coverage; types on one hydrophone, missing B ≠ silence; 26 primary
outcomes. Next: frozen CV exposure on exhaustively detected continuous
audio with localized callers, ≥80% power at +0.03, any-label pre-window
and matched contrasts preregistered. No discovery/progress change.

## Cross-type overlap (H44, 2026-12-24, exploratory)

**Verdict: inconclusive (exploratory, abstention triggered).** A
signature whistle overlapped by a different-type labeled whistle (no
same-type overlap) is followed by a different type more often in point
estimate — adjusted RD **+0.0565** — but session 95% CI
[-0.0379,+0.1600], day CI [-0.0361,+0.1729], permutation p = 0.1979
two-sided, and primary strata (652 opportunities, 72 exposed, 55
outcomes, 29 sessions) fall below the preregistered 30-session/
100-exposed minima. **Exploratory disclosure:** H44 was motivated by
H41's specificity contrast (+0.0565) on this same held-out set, so this
is a sensitivity check on the data that suggested the rule, not
independent confirmation.

Plan: [h44-cross-overlap-plan.md](../../experiments/h44-cross-overlap-plan.md).
Pushed commits: plan `8a3ac6c`, script+result `89a9bb1`, record entry in PR #41 (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it). Script:
[h44_cross_overlap.py](../../experiments/h44_cross_overlap.py).

Held-out eligible 2,232 (91 cross-overlap, 1,811 no-overlap, 180
outcomes; 116 sessions/64 days). Pooled 23/91 = 25.27% vs
139/1,811 = 7.68%; raw RD +0.1121. Validation +0.0559, test +0.0572;
leave-one-session [+0.0291,+0.0792], but leave-one-type reaches
-0.0542 without Luna — a few Luna strata drive much of the estimate.

Controls favour exchange-in-progress over a reply cue: dose residuals
rise (-0.0009/+0.0906/+0.1859) and latency peaks at [0.5,1.0) s
(+0.0677) with placebo -0.0637 and pre-window -0.2555, but same-type
outcome rises more (+0.0833; cross-minus-same -0.0268), B is the
overlapping partner continuing in 15/23 exposed outcomes (third type
8/23), clean-turn collapses to +0.0041, B-pool shifts (+0.0521/+0.0475
raw) retain about half the raw RD, and any-label placebo is -0.1022.
Pair exclusions +0.0703..+0.0941; density/phase/subtype/matched
+0.0571/+0.0561/+0.0651/+0.0873; identity gain +0.0265 bits/B, CI
covers 0. Same-type-overlap arm replicates H41's direction (-0.0339
here vs -0.0481 in H41's primary, different comparison set).
Independent plain-loop recount (all earlier boxes) PASS; two runs
deterministic apart from runtime.

**Strongest limitation.** Exploratory reuse of the suggesting data,
plus only 91 exposed held-out whistles: the overlapping partner is
already a second caller, so "another type next" mostly measures an
exchange continuing. Labels are types on one hydrophone; missing B is
not silence.

### Next test (H44 follow-up)

Same frozen cross-type-overlap exposure on unseen sessions/population
or exhaustively detected continuous audio with localized callers,
powered >=80% at +0.03, with B=partner vs third-type split and
clean-turn contrast pre-registered. Only that can confirm H44.

## Long+regular combo (H45, 2026-12-24) — exploratory

**Question.** Does A both long for its type (H32 train upper tercile)
and ending a regular rhythm (H43 CV lower tercile) predict different
type B 0.5–2.0 s after offset vs short+irregular A, beyond
session/type/activity/SNR/habits, and beyond additive single cues?
**Exploratory disclosure:** H32 (+0.0259) and H43 (+0.0281) were
inconclusive near-support on these same validation/test splits;
combining cues selected for that inflates apparent lift. Sensitivity
check only, not confirmation.

Plan: [h45-long-regular-plan.md](../../experiments/h45-long-regular-plan.md).
Pushed commits: plan `d35929f`, script+result `3d9e939`, record entry to follow (snapshot-push placeholder; original local commits
not in pushed history, plan-before-scoring order can't be verified
from it). Script:
[h45_long_regular.py](../../experiments/h45_long_regular.py)
(S01 `labels.csv` only, revision `1026daf811`).

**Verdict: inconclusive by preregistered abstention.** Held-out
eligible 992 (LR 121, single-cue 193, SI 94, 57 outcomes; 84
sessions/55 days); primary strata only 130 opportunities (73 LR, 57
SI, **3 outcomes**; 22 strata, 20 sessions) — below minima. Pooled
10/121 = 8.26% vs 1/94 = 1.06%, but raw within-stratum RD +0.0150,
adjusted RD **+0.0191** (session CI [−0.0250,+0.0557], day CI
[−0.0254,+0.0558], permutation p = 0.5908 two-sided). The pooled gap
mostly lives outside shared session×type strata (Luna +0.0436, Neo
−0.0313; Dana LR outcomes have no SI counterpart).

**No super-additivity.** Cells pooled LR 10/121, LI 6/97, SR 2/96,
SI 1/94; residual means +0.0147/−0.0097/−0.0367/−0.0488 (dose by cue
count monotone). Stratum-demeaned interaction LR−LI−SR+SI =
**−0.0076** (session CI [−0.0938,+0.0731]); additive expectation
+0.0466 vs observed LR coefficient +0.0389. Single-cue contrasts:
LI vs SI +0.0160, SR vs SI +0.0052, LR vs LI +0.0240, LR vs SR
+0.0180.

Controls lean against a reply reading: latency peaks (2,4] s
(+0.0708) not short lag; same-type +0.0623, cross-minus-same −0.0432;
any-label placebo +0.0506 and any-label pre-window **+0.1328** (LR
sits in dense stretches); B-pool shifts +0.0212/+0.0232 raw exceed
real raw +0.0150; clean-turn +0.0046; subtype +0.0092;
duration/SNR-matched strata empty (cells disjoint in duration by
construction); identity gain −0.4740 bits on 3 B opportunities.
Validation +0.0366, test +0.0063; LOO session/day stay positive,
leave-Luna-out −0.0244. Pair exclusions +0.0051 to +0.0279.
Continuous slopes: duration +0.0105/+0.5 s, CV −0.0018/+0.1.
Planted +0.03 clears bar 53% (SD ≈0.043). Recount PASS; two runs
deterministic apart from runtime.

**Strongest limitation.** Selection on the same data plus power:
3 primary outcomes. Labels are types on one hydrophone; missing B is
not silence; long/regular mix merged contours and annotator coverage.

### Next test (H45 follow-up)

Frozen LR-vs-SI exposure and interaction on exhaustively detected
continuous audio with localized callers or an independent population
where neither cue was selected, ≥80% power at +0.03, any-label
pre-window preregistered.

## Exchange chain (H46, 2026-12-24)

Plan: [h46-exchange-chain-plan.md](../../experiments/h46-exchange-chain-plan.md).
Pushed commits: plan `ba37de0`, script+result `4795f1b`, record entry to follow (snapshot-push placeholder; original local commits
are not in the pushed history, so plan-before-scoring order can't be
verified from it). Script:
[h46_exchange_chain.py](../../experiments/h46_exchange_chain.py).

Question: does A preceded by a different-type onset within the prior
2 s (exchange underway) predict another different type starting
0.5–2.0 s after offset vs A with no cross-type onset in the prior
10 s, beyond session/type/activity/duration/SNR/habits? Distinct from
H16 (timing peak), H17 (unanswered, time reversal), H28 (order and
identity).

Result: inconclusive. Held-out eligible 2,024 (142 exchange, 267
middle, 1,615 quiet-cross, 155 outcomes, 115 sessions/64 days);
primary strata 817 (111/706, 65 outcomes, 76 strata, 49 sessions/39
days). Pooled 29/142 = 20.42% vs 97/1,615 = 6.01%; raw RD +0.0742;
adjusted RD +0.0595, session CI [−0.0157,+0.1338], day CI
[−0.0179,+0.1415], permutation p=0.1063/0.0565. Estimate exceeds the
+0.03 bar but the interval covers zero, so chain continuation is
neither supported nor refuted. Dose residuals
+0.0753/+0.0184/−0.0308/−0.0184 across since-cross bands; latency
[0.5,1) +0.0451 decaying to [1.5,2] +0.0164 but (4,8] +0.0521;
placebo +0.0289; same-type −0.0637, cross-minus-same +0.1232;
any-label placebo −0.0206; B-pool shifts +0.0011/−0.0147 vs raw
+0.0742; pair exclusions +0.0646 to +0.1023; clean-turn +0.0674;
identity gain +0.0484 bits/B, CI covers 0.

Rivals: pre-window +0.1524 and any-label pre +0.2473 — exposed A is
by construction inside a dense labeled stretch, so co-activity /
annotation density remains the strongest rival despite activity
adjustment; validation +0.1011 vs test +0.0129; the effect rests on
Luna strata (+0.1974) against Neo (−0.1472), leave-Luna-out −0.0351.
Counterexample strata are in script output. Planted +0.03 clears the
bar 44% (SD 0.036). Recount PASS, two runs deterministic.

Strongest limitation: exposure selects dense labeled stretches, so
chain continuation and annotation co-activity are entangled; types on
one hydrophone, missing B ≠ silence. Next: frozen since-cross
exposure on exhaustively detected continuous audio with localized
callers, ≥80% power at +0.03, Luna/Neo heterogeneity and any-label
pre-window preregistered. No discovery/progress change.

## Contour complexity (H47, 2026-12-24)

Question: does A with many f0 direction changes (zigzag reversal
count, 0.5-semitone hysteresis on the H15-cleaned 20 ms contour,
`f0_conf ≥ 0.2`, train within-type upper tercile) predict a different
type B starting 0.5–2.0 s after offset, beyond session/type/activity/
duration/SNR/FM extent/habits? Distinct from H35 unsigned extent,
H36 signed net sweep, H24 ending drop: reversals regardless of range
or net direction. Plan: `experiments/h47-contour-complexity-plan.md`;
script `experiments/h47_contour_complexity.py`; S01 classification
unbalanced revision `1026daf811`, CC BY 4.0.

Result: **failed**. Held-out eligible 1,786 (355 complex, 55 middle,
1,376 simple, 142 outcomes; 113 sessions/64 days); primary strata
1,301 (327/974, 91 outcomes; 129 strata, 72 sessions, 46 days).
Pooled 36/355 = 10.14% vs 98/1,376 = 7.12%, raw RD +0.0136, but
adjusted RD **−0.0119**, session CI [−0.0416,+0.0249], day CI
[−0.0406,+0.0244], permutation p=0.4907 two-sided. Failure rule fired under a departed fallback (below): a ≥+3-point
complexity lift is refuted on these labels as scored, but this is
not the preregistered test as written. No abstention.

Trying to break it: dose non-monotone (residuals simple −0.0103,
middle −0.0418, complex −0.0088; middle vs simple −0.0606);
continuous slope −0.0014 per +3 reversals; latency rises at (2,4]/
(4,8] s (+0.0235/+0.0288), not short lag; placebo +0.0179, pre
+0.0047, any-label placebo +0.0282; same-type +0.0170,
cross-minus-same −0.0289; validation +0.0327 vs test −0.0540;
pair exclusions −0.0242..+0.0016; clean-turn −0.0176; conf ≥0.3
−0.0295; hysteresis 0.25/1.0 st −0.0093/−0.0167; subtype −0.0082;
duration/SNR/FM-matched −0.0004; identity gain −0.0727 bits/B.
Equal-session/day RDs positive (+0.0134/+0.0353) — weighting
sensitivity noted, primary estimator preregistered.

Counterexamples: Luna strata drive the negative (per-type −0.0274,
n=715) while Neo/Dana are positive (+0.0295/+0.0319); most negative
stratum Exp_13_Dec_2019_1245pm Luna diff −0.0803.

Limits: reversal count mixes rendition complexity with tracker
jitter/harmonics/merged contours (H21); discrete counts make
terciles uneven and Luna/Neo/Nikita fell back to overall cuts (1,1),
so "complex" is ≥2 reversals vs ≤1 for most types. Departure from
plan, disclosed after review: the plan allows the overall-cut
fallback only below 30 eligible training whistles, but the script
also used it when a type's own tercile cuts did not increase
(Luna, Neo, Nikita), leaving those types no middle group; the
verdict above is failed under that departed fallback, not under
the plan as written; labels are types
on one hydrophone, missing B is not silence. Independent recount
PASS after it caught a float-quantile cut bug (Yosefa upper cut
0.9999999999999432 vs exact 1.0, 18 clips mis-armed); cuts rounded,
primary moved −0.0157 → −0.0119, verdict unchanged. Two runs
deterministic apart from runtime.

Next test: same frozen zigzag exposure on exhaustively detected
continuous audio with localized callers, ≥80% power at +0.03,
any-label placebo preregistered. No discovery changed; no progress
change. Pushed commits: plan `a470710`, script+result `0b55aa9`, record entry in PR #44 (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).

## Session rarity (H48, 2026-12-24)

Plan: [h48-session-rarity-plan.md](../../experiments/h48-session-rarity-plan.md).
Pushed commits: plan `ba7ec34`, script+result `49698fa`, record entry to follow (branch snapshot-pushed; original local commits are
not in the pushed history, so plan-before-scoring order can't be
verified from it). Script:
[h48_session_rarity.py](../../experiments/h48_session_rarity.py).
Amendment disclosed in plan: primary strata session × A-type were
empty (cumulative share rarely crosses both terciles within one
session-type; first run crashed before any outcome contrast), amended
to session strata with A type in baseline before scoring.

Question: does A whose type is rare so far in session (share of prior
labeled signature onsets ≤ train lower tercile 0.2553, prior count
≥20) predict a different type starting 0.5–2.0 s after offset vs
common-so-far A (share >0.6528), beyond session/type/activity/
duration/SNR/habits? Distinct from H33 bout initiation, H37 same-type
re-entry and H38 chorus diversity: cumulative composition, not gap
or diversity.

Result: inconclusive by preregistered abstention, estimate positive.
Held-out eligible 738 (275 rare, 104 middle, 359 common, 57 outcomes,
42 sessions/33 days); primary strata 547 (193/354, 46 outcomes, 20
strata/sessions, 17 days; below 30-session minimum). Pooled
36/275=13.09% vs 16/359=4.46%; raw RD +0.1043; adjusted RD +0.0409,
session CI [−0.0222,+0.1208], day CI [−0.0202,+0.1202], permutation
p=0.1056/0.0527. Estimate clears +0.03 bar but CI covers zero and
equal-session RD −0.0129 / equal-day −0.0236: a few sessions drive
the weighted estimate (LOO session +0.0128 to +0.0564). Dose
residuals +0.0140/−0.0276/−0.0105, middle vs common −0.0443;
first-occurrence (share=0) 37 held-out, 7 outcomes; continuous slope
−0.0036 per +0.1 share within session × type; validation +0.0386,
test +0.0432; pair exclusions +0.0396 to +0.0548; clean-turn +0.0427;
matched +0.0602; density/phase/subtype/quad +0.0389 to +0.0420.

Rivals live: pre-window +0.0392 ≈ primary and latency rises through
(2,4] +0.0322 to (4,8] +0.0637 rather than peaking at short lag —
rare-so-far A is embedded in already-active multi-type stretches
(any-label placebo −0.0452 and pre −0.0233 go the other way, since
common A repeats itself: same-type −0.0283, cross-minus-same
+0.0692). Placebo (5,10] +0.0111. Identity gain −0.0133 bits/B.
Planted +0.03 clears bar 50.5% (SD 0.0290). Recount PASS (all earlier
boxes scanned), two runs deterministic apart from runtime.
Counterexample strata in script output.

Strongest limitation: power/strata — only 20 primary sessions, and
session-so-far share mixes true presence with annotator coverage;
labels are types on one hydrophone, missing B is not silence.

Next test: frozen share exposure on exhaustively detected continuous
audio with localized callers, ≥80% power at +0.03, ≥30 primary
sessions, pre-window contrast pre-registered.

## Preceding moderate gap (H50, 2026-12-25)

Plan: [h50-preceding-gap-plan.md](../../experiments/h50-preceding-gap-plan.md).
Pushed commits: plan `0fd9358`, script+result `42c8c04`, record entry to follow (snapshot-push disclosure placeholder; original
local commits are not in the pushed history, so plan-before-scoring
order can't be verified from it). Script:
[h50_preceding_gap.py](../../experiments/h50_preceding_gap.py).

Question: does A after a moderate labeled gap — no labeled signature
onset 2–10 s before A, but one 10–60 s before (most recent prior
onset (10, 60] s earlier, any type) — predict a different type
starting 0.5–2.0 s after offset more than A in dense flow (previous
labeled onset < 2 s before), beyond session/type/duration/SNR/
longer-run activity? Distinct from H33 bout initiation (no onset in
prior 60 s vs 10–60 s) and H46 exchange chain (cross-type onset
within prior 2 s vs none in prior 10 s): H50 is the direct
moderate-gap-vs-dense contrast, and H33's dose already leaned
against it.

Result: **failed** by the preregistered rules. Held-out eligible
2,024 (375 moderate-gap, 611 gap [2,10] s, 591 dense, 447 gap
>60 s-or-none, 155 outcomes, 115 sessions/64 days); primary strata
720 (282/438, 50 outcomes, 105 strata, 61 sessions/45 days), no
abstention. Pooled 24/375 = 6.40% vs 54/591 = 9.14%; raw RD
−0.0296; adjusted RD **−0.0233**, session CI [−0.0651, +0.0177], day
CI [−0.0645, +0.0186], permutation p=0.2509 two-sided / 0.8731
one-sided. RD ≤ 0 with CI upper below the +0.03 bar refutes a
≥+3-point re-engagement lift on these labels; dense flow, not a
pause, precedes cross-type onsets.

Controls agree: dose residuals fall monotonically with prior gap
(+0.0086 dense / −0.0106 [2,10] / −0.0236 (10,60] / −0.0308
>60-or-none), continuous slope −0.0062 per doubling; latency
negative in every bin, placebo (5,10] −0.0290, pre-window −0.0905
(partly mechanical: dense A has a recent onset by construction);
same-type +0.0043, cross-minus-same −0.0276; any-label placebo
−0.1133; B-pool shifts +0.0182/+0.0031 sit above the real raw RD;
pair exclusions −0.0213 to −0.0257; clean-turn −0.0190, no-overlap
−0.0291, matched −0.0464; validation −0.0009, test −0.0480;
leave-one-session/day/type ranges all negative; prior-type splits
−0.0167 (same) / −0.0392 (cross); identity gain −0.0309 bits/B, CI
covers 0. Exploratory gap windows all negative ((2,10] −0.0092,
(10,30] −0.0158, (5,60] −0.0309). Counterexample strata in script
output. Planted +0.03 clears the bar 54.5% (SD 0.0243). Recount
PASS (all earlier boxes scanned), two runs deterministic apart from
runtime.

Strongest limitation: a labeled gap mixes true quiet with annotator
non-coverage, and dense flow selects well-labeled stretches, so the
negative estimate may partly measure annotation density rather than
behaviour; types on one hydrophone, missing B ≠ silence. Next:
frozen prior-gap exposure on exhaustively detected continuous audio
with localized callers (H49 protocol), where gaps are verified
quiet, powered ≥80% at +0.03. No discovery/progress change.

## Same-type doublet (H51, 2026-12-25)

Plan: [h51-same-type-doublet-plan.md](../../experiments/h51-same-type-doublet-plan.md).
Pushed commits: plan `753dc43`, script+result `1440ee0`, record entry to follow (snapshot-push disclosure placeholder).
Script: [h51_same_type_doublet.py](../../experiments/h51_same_type_doublet.py)
(S01 `labels.csv` only, revision `1026daf811`).

Question: does A second of a clean same-type doublet (exactly one
same-type onset in prior 10 s, 0.5–2.0 s before A onset) predict a
different type B 0.5–2.0 s after offset vs isolated A (no same-type
onset prior 10 s), beyond session/type/activity/duration/SNR/habits?
Distinct from H26 (≥2 prior same-type, A at least third) and H43
(IOI regularity).

Result: inconclusive, leaning against. Held-out eligible 2,067
(156 doublet, 306 single-older, 531 run, 1,074 isolated, 160 outcomes,
115 sessions/64 days); primary strata 654 (155/499, 48 outcomes, 110
strata, 68 sessions/44 days), no abstention. Pooled 12/156=7.69% vs
98/1,074=9.12%; raw RD −0.0129; adjusted RD **−0.0109**, session CI
[−0.0492,+0.0315], day CI [−0.0471,+0.0281], permutation p=0.6366
two-sided / 0.6767 one-sided. Estimate negative, CI just covers the
+0.03 bar, so a ≥+3-point doublet lift is neither supported nor
quite refuted.

Controls lean against: latency [0.5,1)+0.0082, [1,1.5)+0.0016,
[1.5,2]−0.0227, (2,4]−0.0187; placebo −0.0017, pre +0.0045;
any-label placebo **+0.0687** (doublet A sits where labels continue);
same-type −0.0701, cross-minus-same +0.0592 (doublet ends same-type
continuation without cross-type gain); dose residuals doublet
+0.0095, single-older +0.0057, run −0.0193, isolated +0.0021;
single-older vs isolated +0.0118, run vs isolated +0.0034;
continuous slope −0.0011 per prior same-type onset; gap 0.5–1.0 s
−0.0458, 1.0–2.0 s −0.0022; exploratory 0.5–3.0 s window +0.0141.
Validation +0.0178 vs test −0.0497; LOO session/day/type all
negative; pair exclusions −0.0140 to −0.0253; clean-turn −0.0088;
duration/SNR-matched −0.0442; B-pool shifts −0.0003/+0.0225 raw vs
real −0.0129; identity gain −0.1959 bits/B (CI excludes 0). Planted
+0.03 clears bar 48.0% (SD 0.0257). Recount PASS (all earlier boxes
scanned), two runs deterministic apart from runtime.

Strongest limitation: only 156 doublet A / 12 pooled exposed outcomes,
and selective annotation can manufacture or erase both doublet and B;
types on one hydrophone, missing B ≠ silence. Next: frozen doublet
exposure on exhaustively detected continuous audio with localized
callers, ≥80% power at +0.03. No discovery/progress change.

## Initial slope (H52, 2026-12-25)

Question: does a steep initial upsweep (rise from first tenth to
first quarter of the contour, within-type train upper tercile,
st/100 ms) predict a different type B 0.5–2.0 s after offset more
than a flat/falling onset (lower tercile), beyond session, type,
activity, duration, SNR and FM extent? Distinct from H36 whole-
contour net sweep, H35 FM extent, H34 pitch height, H24 ending drop,
H47 direction-change count. Plan:
`experiments/h52-initial-slope-plan.md`; script:
`experiments/h52_initial_slope.py`; S01 classification unbalanced
revision `1026daf811`, labels+f0 SHA-256 verified, no audio read.

Held-out eligible 1,786 (528 steep, 601 middle, 657 flat, 142
outcomes, 113 sessions/64 days); primary strata 904 (437/467, 56
outcomes, 121 strata, 69 sessions/47 days), no abstention. Pooled
42/528=7.95% vs 49/657=7.46%; raw RD +0.0086; adjusted RD +0.0002,
session CI [−0.0328,+0.0301], day CI [−0.0298,+0.0276], permutation
p=0.9913 two-sided. Verdict: inconclusive by frozen rules — estimate
at zero, but session CI just covers the +0.03 bar so the failed rule
(RD ≤0 and CI upper <+0.03) is not met.

Controls lean against: dose residuals flat/middle/steep
−0.0087/−0.0080/−0.0174 (steep lowest); continuous slope −0.0003 per
+1 st/100 ms; no latency peak; placebo −0.0260, pre −0.0132,
any-label placebo −0.0132, any-label pre −0.0010; same-type +0.0325,
cross-minus-same −0.0323; clean-turn −0.0030, no-overlap −0.0059;
pair exclusions −0.0031..+0.0039; validation −0.0040 vs test
+0.0043; conf/window/quartile variants −0.0117..+0.0018; identity
gain −0.0443 bits/B. One favourable sensitivity: duration/SNR/FM-
tercile matched strata +0.0621, but on only 204 strata opportunities
vs 904 primary — treat as small-strata noise unless replicated.
Planted +0.03 clears bar 49.5% (SD 0.0206). Recount PASS (all
earlier boxes scanned), two runs deterministic apart from runtime.
Counterexample strata in script output. Pushed commits: plan `c4c29fd`, script+result `ae50495`, record entry to follow
(snapshot-push disclosure placeholder).

Strongest limitation: first-quarter slope mixes rendition onset with
f0 lock-on/harmonic error and truncated box onsets (H21 tracker
audit); labels are types on one hydrophone, missing B is not silence.

Next test: frozen initial-slope exposure on exhaustively detected
continuous audio with localized callers, powered ≥80% at +0.03;
matched-strata sensitivity preregistered if pursued.

## Session density (H54, 2026-12-25)

Plan: [h54-session-density-plan.md](../../experiments/h54-session-density-plan.md).
Pushed commits: plan `4f90e02`, script+result `13e1348`, record entry to follow (snapshot-push disclosure placeholder; original
local commits will not be in the pushed history, so
plan-before-scoring order can't be verified from it). Script:
[h54_session_density.py](../../experiments/h54_session_density.py)
(S01 `labels.csv` only, revision `1026daf811`).

Question: does A in a high labeled-density stretch (signature onsets
in prior 600 s > train upper tercile 2.4/min, A onset ≥600 s) predict
a different type starting 0.5–2.0 s after offset vs low-density A
(≤0.8/min), beyond A type and session phase? Distinct from H38
chorus diversity, H40 session phase, H46 exchange chain and H48
session rarity: type-blind labeled rate over 10 minutes. The
annotation-density rival is central and was given veto power in the
robustness bundle (placebo/pre/any-label/shift must sit below the
primary).

Result: inconclusive by preregistered abstention. Held-out eligible
1,269 (211 high, 438 middle, 620 low, 91 outcomes, 105 sessions/60
days), but primary within-session strata hold only 244 opportunities
(159/85, 16 outcomes, 11 sessions/11 days): density is largely a
session-level property, so few sessions contain both arms. Pooled
18/211=8.53% vs 40/620=6.45%; raw RD +0.0651; adjusted RD +0.0606,
session CI [−0.0002,+0.1283], day CI [−0.0013,+0.1272], permutation
p=0.0683/0.0328. Estimate clears the +0.03 bar and dose residuals
are monotone (+0.0006/−0.0065/−0.0239), continuous slope +0.0104 per
+1 onset/min, latency peaks at [0.5,1) s (+0.0358) with placebo
−0.0163, both splits positive, pair exclusions +0.0421 to +0.0586,
clean-turn +0.0539, matched +0.0848.

But the rival wins the controls, exactly as preregistered to matter:
pre-window [-10,-5) s +0.0898 and any-label placebo (5,10] s +0.0837
both exceed the primary +0.0606, any-label pre-window is +0.3872,
and the +30 s B-pool shift raw RD (+0.0834) exceeds the real raw RD
(+0.0651; −30 s shift −0.0202). High-density A is followed (and
preceded) by more labels of every kind, at higher SNR (first B
16.68 vs 13.94 dB; placebo B 18.00 vs 13.66 dB) — the signature of
denser annotation / co-activity, not a reply-specific lift.
Same-type also rises (+0.0455, cross-minus-same only +0.0151);
identity gain −0.0078 bits/B. Planted +0.03 clears the bar 46.5%
(SD 0.0453). Recount PASS (all earlier boxes scanned), two runs
deterministic apart from runtime. Counterexample strata in script
output.

Strongest limitation: labeled density mixes true vocal activity with
annotator coverage and is mostly session-level (11 primary
sessions); types on one hydrophone, missing B is not silence. This
quantifies the dense-stretch rival behind H32/H44/H46/H48 rather
than supporting facilitation. Next test: same frozen exposure on
exhaustively detected continuous audio with localized callers, where
density is detector-measured, ≥30 primary sessions, any-label
pre-window preregistered as the rival contrast. No
discovery/progress change.

## Bout slowdown (H55, 2026-12-26)

Question: does a same-type bout that slows down (last inter-onset
interval / median earlier bout intervals > train upper tercile
1.6752, bout intervals ≤60 s, A at least 4th onset) end within
120 s (≤2 further same-type onsets) more often than a speeding-up
bout (ratio ≤0.7061), beyond bout length, mean interval, type,
duration, SNR, session progress and other-type activity? Bout-level
analogue of whales2human's click-slowdown ending forecast; distinct
from H15 within-whistle ending and H26/H33/H51 reply tests. This
forecasts the caller's own bout, not a reply.

Result: inconclusive by preregistered rules, estimate strongly
positive. Held-out eligible 831 (265/245/321 by tercile, 282
outcomes, 71 sessions/49 days); primary strata 535 (244/291, 169
outcomes, 60 strata, 51 sessions/41 days), no abstention. Pooled
112/265=42.26% vs 104/321=32.40%; raw RD +0.0988; adjusted RD
+0.0972, session CI [+0.0098,+0.1842], day CI [+0.0080,+0.1882],
permutation p=0.0116 two-sided / 0.0063 one-sided. Validation
+0.1355, test +0.0528; leave-one-session/day/type-out all positive
(+0.0766 to +0.1351); equal-session +0.0730, equal-day +0.0768;
continuous slope +0.0346 per doubling; elapsed-length-only baseline
RD +0.1047, so counting alone does not explain it; time-reversed
ratio −0.0972 — the reversed ratio is 1/slowdown ratio, so this
is the primary with its sign flipped and adds no independent
evidence. Planted +0.03 clears bar 50.5%. Recount PASS (831
held-out, all boxes scanned), two runs deterministic apart from
runtime. Counterexample strata 28/60 negative.

Why not supported: dose residuals +0.0364/+0.0071/+0.1169
(comparison/middle/exposed) are non-monotone — the middle tercile
ends least, so the pattern is a threshold at extreme slowdown at
best, not graded slowdown. Placebo other-type slowdown RD +0.3356
vetoes by the frozen rule, though it rests on only 15
primary-strata opportunities (placebo finite for 208/831 held-out
A), so it is a weak veto. The any-type ending control passed under the frozen rule
(+0.0855 below the primary +0.0972; script prints `any-type ok:
True`) and did not block support; what blocked support was the
placebo-type control and the non-monotone dose. The any-type
result is still close to the primary: when A's bout slows,
everything tends to stop, so session/annotation ending is not
well separated from bout ending.

Strongest limitation: labeled bouts on one hydrophone — missing
labels are not silence, types are not verified callers, and
annotation coverage ending can mimic bout ending (any-type
ending +0.0855, close to the primary though below it).
Next test: frozen ratio/cuts on exhaustively detected continuous
audio, or a preregistered extreme-slowdown threshold with a
better-powered placebo (e.g. all other types pooled) and any-type
contrast as primary rival.

Pushed commits: plan `e0065e4`, script+result `061a894`, record entry in this PR (snapshot-pushed).

## Dyadic shared state (H57, 2026-12-26)

Whales-transfer design: X-Y alternations in prior 600 s (Y = most active
other type) predicting Y onset 0.5-2.0 s after A offset, against a
stranger-session twin (same pair, alternations from a different
same-month session at the same relative position, 20 draws per
seed; the first submission used the same absolute onset instead of
the planned relative position, corrected here). Held-out eligible 1,012 (213 high >=4
alternations, 312 mid, 487 low <=1, 46 outcomes, 90 sessions); primary
session x X strata only 196 (127/69, 14 outcomes, 12 sessions), so
preregistered abstention triggered. Adjusted RD +0.0182, session CI
[-0.0990,+0.1167], permutation p=0.6791. Stranger median -0.0147
(real-minus-stranger +0.0329 on the frozen seed), but that gap is
seed-dependent: +0.0329/-0.0120/+0.0294/+0.0278/+0.0449 across
5 seeds, so it does not reliably beat the twin. Pre-window +0.0270
exceeds primary, dose non-monotone (residuals
+0.0016/-0.0211/+0.0181), validation -0.1099 vs test +0.0953,
clean-turn -0.0171, leave-one-day-out [-0.0230,+0.0700]. Verdict: inconclusive by
abstention; dyad co-activity is mostly a session property on these
labels and annotation density remains live (H54). Pushed commits: plan `9daf882`, script+result `e972d47`, record entry in this PR (snapshot-pushed; original local commits not in pushed history).

Next: same frozen design on exhaustively detected continuous audio
with localized callers and >=30 primary sessions.

## Duration transfer to wild any-onset (H58, 2026-12-26)

Question: does H32's frozen duration exposure predict near-term
whistling in wild bottlenose contours (S02 DCLDE 2011 evaluation,
Palmyra + SoCal), with the outcome honestly relabeled **any other
contour onset** 0.5–2.0 s after offset (S02 has no type labels, so
this cannot test replies)? Cuts frozen on H32-eligible S01 train
overall terciles (lo 0.7104 s, hi 0.9451 s; within-type form
impossible without types). Plan committed before S02 download;
development files used only for pipeline counts (matched README:
1542/1666/2170/1805; manifest `0cc292fa...`, 17/17 .ann verified).

Result: inconclusive by preregistered abstention — the frozen
S01-scale cuts do not transfer. Evaluation eligible 364 contours
(6 files) but only 1 long (palmyra 1, socal 0) and 6 middle vs
357 short; eligible duration median 0.140 s, p90 0.422 s, vs the
0.9451 s long cut. The one long contour was followed by an onset
(within-file RD +0.1224 resting on that single contour in 1 file,
permutation p=0.8960 two-sided; pooled short 314/357=88.0% — any
onset within 2 s is the norm in these dense annotations, leaving
little headroom). Site RDs: palmyra +0.1224 (1 long), socal
undefined (0 long). Controls are uninterpretable at n=1 exposed
(pre/placebo 0.0000, shuffled-duration null SD 0.3367).
Development with frozen cuts: 9 long/755 short, RD +0.1504.
Exploratory S02-relative terciles (cuts ~0.09–0.26 s, not the
frozen rule): RD +0.0427, no verdict and no uncertainty claim.
Recount PASS, two runs deterministic apart from runtime and a
disclosed leave-one-file-out label fix. Positive control cited:
H15 ending rule transferred to S02 eval at +3.8 pp, so S02
contours do carry some signal — duration at S01 box scale is
simply the wrong ruler for traced wild contours (fragments/
harmonics, overlap exclusion removed most contours: 364 eligible
of 3,975 evaluation contours).

Strongest limitation: scale/annotation mismatch is the finding,
not a nuisance — S01 signature boxes and S02 traced contours are
different units; contours are not verified callers, types, or
whole whistles, and missing onsets are not silence.

Next test: a duration rule designed on S02 development contours
(relative scale, harmonic/fragment merging as in H4) frozen before
scoring evaluation any-onset, or H32's exposure on exhaustively
detected continuous audio with localized callers (H49 protocol).
Pushed commits: plan `b670978`, script+result `b2a6162`, record entry to follow (snapshot-push disclosure placeholder).

## Net sweep direction (H36, 2026-12-23)

**Question.** Does a signature whistle A that ends net higher than it
started — strongly upsweeping relative to its own type — predict a
different signature type B starting 0.5–2.0 s after A ends more often
than a relatively downsweeping A, beyond session/type/activity/duration/
SNR/habits? Rising-contour solicitation predicts a positive lift;
falling-contour turn-yielding (the H15/H24 ending-drop family) predicts
the opposite; contour measurement/subtype mix can mimic either.

Plan: [h36-net-sweep-plan.md](../../experiments/h36-net-sweep-plan.md).
Pushed commits: plan `617d67e`, script+result `f437141`, record entry to follow (branch snapshot-pushed; original local commits are
not in the pushed history and plan/evidence commits may land seconds
apart, so plan-before-scoring order can't be verified from pushed
history). Script:
[h36_net_sweep.py](../../experiments/h36_net_sweep.py)
(S01 `labels.csv` + `f0.csv`, revision `1026daf811`). Net sweep is the
last-quarter minus first-quarter median pitch of the H15-cleaned 20 ms
contour; terciles frozen within type on train (Shy overall fallback).
Train sessions fit a no-net-sweep baseline (duration/SNR/activity
included); validation+test were scored once.

**Verdict: inconclusive by the preregistered rules, estimate at zero.**
Held-out eligible 1,820 (627 upsweeping, 589 middle, 604 downsweeping,
145 outcomes; 113 sessions/64 days); primary session × A-type strata 982
opportunities (498 exposed, 484 comparison, 74 outcomes; 134 strata, 73
sessions, 52 days). Pooled rates 52/627 = 8.29% after upsweeping vs
54/604 = 8.94% after downsweeping; raw within-stratum RD **−0.0041**,
adjusted RD **+0.0007** (session-bootstrap 95% CI [−0.0269,+0.0276];
day CI [−0.0260,+0.0264]; permutation p = 0.9661 two-sided, 0.4767
one-sided). The interval excludes the +0.03 meaningful-effect bar, but
the frozen failed rule also requires RD ≤ 0, so this is inconclusive,
not failed — while ruling out a ≥+3-point lift at the stated precision.

Dose is non-monotone: mean residuals −0.0027 (downsweeping), −0.0213
(middle), −0.0047 (upsweeping); middle vs downsweeping adjusted RD
−0.0071; continuous slope −0.0026 per +3 semitones. Latency shows no
short-lag peak ([0.5,1) +0.0021, [1,1.5) −0.0069, [1.5,2] +0.0005;
(2,4] −0.0048, (4,8] −0.0165, placebo (5,10] −0.0130, pre-window
−0.0188). Same-type onsets rise after upsweeping A (+0.0289), so
cross-minus-same is **−0.0283**: an upsweeping A tends to repeat its own
type rather than draw another type in 0.5–2.0 s. Validation (−0.0054)
and test (+0.0086) disagree in sign; leave-one-session (−0.0054 to
+0.0043), leave-one-day (−0.0054 to +0.0063), and leave-one-type
(−0.0128 without Luna to +0.0121 without Nikita) ranges straddle zero.
Pair exclusions: Nana–Yosefa −0.0006, Neo–Dana +0.0155, both +0.0145,
Nana/Yosefa as A or B −0.0144; no-overlap −0.0022, clean-turn +0.0018.
Exploratory definitions agree near zero (overall terciles −0.0092,
median split −0.0069, quartile +0.0083, first/last-100 ms +0.0063,
`f0_conf ≥ 0.5` −0.0006; [0.5,4] s window −0.0120). B-pool shifts
(+30 s −0.0078, +60 s +0.0232 raw) bracket the real raw RD.

Bias probes stay near zero: any-label placebo −0.0463 and any-label
pre-window −0.0345 (upsweeping A sit in quieter labeled stretches, not
denser ones), density (−0.0000), session-phase (+0.0006), subtype
(−0.0008), duration/SNR-quadratic (+0.0008), and duration/SNR-matched
(−0.0068) sensitivities; ending-drop-adjusted (+0.0147), FM-extent-
adjusted (+0.0075), and start-pitch-adjusted (+0.0045) baselines move
the estimate up but nowhere near +0.03. Net sweep is strongly entangled
with the H24 cue: ending-drop share is 0.203 after upsweeping A vs 0.882
after downsweeping A, and FM extent averages 9.49 vs 11.28 st.
Upsweeping A are slightly longer (0.875 vs 0.847 s) and quieter (12.56
vs 14.01 dB); first B after them is longer (0.90 vs 0.82 s) and
lower-SNR (13.30 vs 15.98 dB), with the same SNR gap in the placebo
window. B identity gain is −0.1201 bits/B opportunity (95% CI
[−0.1943,−0.0335]; top-1 38/74 vs 39/74): knowing sweep arm makes
which-B prediction worse. (Tercile cuts are rounded to 9 decimals;
without rounding a Luna training whistle sits exactly on the upper
cut and the identity gain is version-dependent: −0.1202 originally,
−0.1186 in the maintainer's rerun. Primary estimate unchanged.)
Per-type estimates are heterogeneous and
sparse (Yosefa +0.1734, Dana −0.1777, Nana −0.1090, Nikita −0.1031 on
few strata; Luna +0.0154 and Neo +0.0093 on the most strata; Shy has no
primary strata). Planted calibration: a true +0.03 clears the +0.03
estimate bar in 52% of worlds (SD ≈0.018). Independent plain-loop
recount passed; two runs identical apart from runtime.

**Strongest limitation.** Net sweep from `f0.csv` mixes true contour
shape, subtype, truncated/merged boxes, and tracker error (H21 audit),
and is near-collinear with the ending-drop cue; labels are types on one
hydrophone, not verified callers/listeners, and a missing B label is not
silence.

### Next test (H36 follow-up)

Run the same frozen net-sweep tercile exposure on exhaustively detected
continuous audio with localized callers and independently traced
contours, powered ≥80% at +0.03, with the same-type repetition contrast
and ending-drop adjustment pre-registered alongside cross-type onset.

## Pitch stability (H53, 2026-12-25)

**Question.** Does a pitch-stable signature whistle A — within-whistle
f0 IQR (75th−25th percentile of the H15-cleaned 20 ms contour,
semitones, `f0_conf ≥ 0.2`) at or below its type's train lower tercile
cut — predict a different signature type B starting 0.5–2.0 s after A
ends more often than a pitch-variable A above the upper cut, beyond
session/type/FM extent/duration/SNR/local activity? A stable, settled
rendition as a clear signal predicts a positive lift; tracker/annotation
artefact (flat clearly-tracked clips vs tracker jumps, harmonics,
merged contours in dense stretches) predicts same-type and any-label
elevation and collapse under matching. IQR is the central spread,
distinct from H35's 95th−5th robust range (+0.0068, inconclusive) and
H47's direction-reversal count (failed); FM extent itself is in the
baseline, so any lift is beyond sweep width.

Plan: [h53-pitch-stability-plan.md](../../experiments/h53-pitch-stability-plan.md).
Pushed commits: plan `4a592d6`, script+result `0eb6e38`, record entry to follow (snapshot-push disclosure placeholder).
Script: [h53_pitch_stability.py](../../experiments/h53_pitch_stability.py)
(S01 `labels.csv` + `f0.csv`, revision `1026daf811`). Train sessions fit
tercile cuts and a no-IQR baseline (FM extent/duration/SNR/activity
included); validation+test were scored once. No type needed the
overall-cut fallback.

**Verdict: inconclusive by the preregistered rules.** Held-out eligible
1,786 (663 stable, 560 middle, 563 variable, 142 outcomes; 113
sessions/64 days); primary session × A-type strata 886 opportunities
(438 exposed, 448 comparison, 62 outcomes; 111 strata, 65 sessions, 48
days). Pooled rates 46/663 = 6.94% after stable vs 53/563 = 9.41%
after variable; raw within-stratum RD **−0.0085**, adjusted RD
**+0.0221** (session-bootstrap 95% CI [−0.0024,+0.0462]; day CI
[−0.0027,+0.0470]; permutation p = 0.2073 two-sided, 0.1021 one-sided).
The estimate is below the +0.03 bar and the interval covers zero, so a
≥+3-point stable-signal lift is neither supported nor refuted.
Equal-session RD is +0.0043 and equal-day −0.0072.

The adjusted sign itself is fragile: it appears only after baseline
adjustment (raw −0.0085, pooled rates reversed), shrinks to +0.0057
with a baseline without FM extent, and flips to −0.0351 under
FM-extent/duration/SNR-tercile matched strata (162 strata
opportunities). Dose residuals are +0.0008 (stable), −0.0180 (middle),
−0.0181 (variable) — middle and variable are indistinguishable, not a
graded stability effect; middle-vs-variable adjusted RD +0.0049.
Continuous slope is −0.0034 per +1 st IQR, the predicted direction but
small. Latency peaks at [1.0,1.5)s (+0.0139) rather than the short lag
([0.5,1) −0.0015; [1.5,2] +0.0063; (2,4] −0.0027); placebo (5,10]
+0.0072, pre-window −0.0162, any-label placebo −0.0187 and any-label
pre −0.0263 — no annotation-density elevation after stable A, the one
bias probe that favours a real reading. But same-type onsets rise much
more after stable A (+0.0735), so cross-minus-same is −0.0515: stable A
mostly predicts more of the same type, consistent with a settled bout
continuing rather than a cross-type reply cue. Validation (+0.0213) and
test (+0.0228) agree; leave-one-session (+0.0182 to +0.0256), day
(+0.0176 to +0.0257), and type (+0.0145 without Neo to +0.0312 without
Luna) ranges stay positive. Pair exclusions +0.0132 to +0.0194
(Nana/Yosefa as A or B +0.0024); no-overlap +0.0194, clean-turn
+0.0322. B-pool +60 s shift raw RD (+0.0318) exceeds the real raw RD;
+30 s is −0.0127. Density (+0.0223), session-median (+0.0250), subtype
(+0.0194), and duration²/SNR² (+0.0222) baselines barely move the
estimate; stricter f0 variants stay small-positive (conf ≥0.3 +0.0264,
conf ≥0.1 +0.0214; `f0_ok`-only identical to primary), as do raw-range
(+0.0287), 90th−10th (+0.0196), overall terciles (+0.0369), and
quartile split (+0.0376) exploratory exposures. B identity gain is
−0.0899 bits/B opportunity (95% CI [−0.2040,+0.0122]; top-1 38/62
baseline vs 28/62 exposed). (Tercile cuts are rounded to 9 decimals;
without rounding, training whistles exactly on a cut make the
identity gain version-dependent: −0.0919 originally, −0.0899 in the
maintainer's rerun, which rounding reproduces. Primary estimate
unchanged.) Per-type estimates are sparse and
heterogeneous (Nana +0.2132 on 5 strata, Dana +0.0830, Neo +0.0408,
Luna +0.0132 on 38, Nikita −0.0297, Yosefa −0.0785, Shy +0.9409 on 1
stratum). Planted calibration: a true +0.03 clears the +0.03 estimate
bar in 56% of worlds (SD ≈0.021). Independent plain-loop recount (own
f0 IQR, all earlier boxes) passed; two runs identical apart from
runtime.

**Strongest limitation.** The positive adjusted estimate is
model-dependent — raw, pooled, equal-day, no-extent-baseline, and
matched-strata contrasts are near zero or negative — and measured IQR
on one hydrophone mixes true pitch stability with tracker behaviour,
merged contours, and annotator selection (H21 audit); labels are types,
not verified callers/listeners, and a missing B label is not silence.

### Next test (H53 follow-up)

Run the same frozen IQR-tercile exposure on exhaustively detected
continuous audio with localized callers and independently traced
contours, powered ≥80% at +0.03, with the FM-extent-matched contrast
and same-type outcome pre-registered alongside cross-type onset, since
those two controls are what the current estimate does not survive.

## Tracker-corrected H47 (H59, 2026-12-26)

Question: does H47's failed verdict (contour complexity adjusted
RD −0.0119, CI [−0.0416,+0.0249]) survive H21 tracker correction?
Design verbatim H47; only f0 preprocessing changes (spike removal,
octave-lock correction, noise-floor drop at the corrected
frequency, frozen H21 definitions).
Pushed commits: plan `86823b3`, script+result `f3a692e`, record entry `d9ae55b` (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it).
This builds on H47 (PR #44), which is not merged yet, so it should
wait for that one.

Result: weakened to inconclusive, not flipped. Raw replication
exact (eligible 1,786, primary 1,301, RD −0.0119, CI
[−0.0416,+0.0249], recount PASS). Corrected eligible 1,783,
primary 1,299 (332 exposed/967 comparison, 88 outcomes, 128
strata, 74 sessions/48 days), pooled 37/356=10.39% vs
98/1392=7.04%, raw RD +0.0201, adjusted RD −0.0027, session CI
[−0.0363,+0.0347], day CI [−0.0340,+0.0332], permutation
p=0.8655/0.5626. CI upper crosses the +0.03 failed boundary,
so verdict class moves failed -> inconclusive while the estimate
stays negative. Of 2,544 octave-corrected frames (841 2x, 1,703
0.5x), 47 are then dropped by the noise-floor step, which measures
peak strength at the corrected frequency. Arm flips 69/1783
held-out (3.87%, above the 2% insensitivity floor); 3 raw-only
eligible, 0 corrected-only.
Shuffled-track control RD +0.0084, CI [−0.0280,+0.0431] — correction
does not manufacture support. Dose residuals −0.0130/+0.0094/−0.0030
(middle highest, n=35); latency no short-lag peak, (4,8] +0.0219;
placebo +0.0078, pre +0.0056, any-label placebo −0.0015/pre −0.0355;
same-type +0.0232, cross-minus-same −0.0260; validation +0.0486 vs
test −0.0485; pair exclusions −0.0185 to +0.0069; clean-turn −0.0135;
matched −0.0053; identity gain −0.0878 bits. Planted +0.03 clears
bar 45.5%.

Disclosure: Luna, Neo, Nikita and Yosefa use the overall-cut
fallback because their own tercile cuts do not increase (both
overall cuts 1.000), so they have no middle group; for those types
the comparison is 2 or more reversals against 1 or fewer. This
departs from H47's plan, which allows the overall-cut fallback
only for types with fewer than 30 training whistles.

Strongest limitation: correction itself is H21's STFT rule, which
can misfire on genuine harmonics/overlaps; corrected estimate is
still negative with split disagreement, so no complexity cue is
supported either way. Labels are types on one hydrophone, missing
B is not silence.

Next test: H52/H53 tracker-corrected reruns are now worthwhile
(same audit, f0-exposure verdicts), and any future complexity claim
needs exhaustively detected continuous audio with localized callers.

## Detector-labeling feasibility (H60, 2026-12-26)

Plan: [h60-detector-labeling-plan.md](../../experiments/h60-detector-labeling-plan.md)
(pushed commit `a199be9`; original script+result `0e6e402`, original record
`e47437e` / `179ca7a`; snapshot-pushed so local plan-before-scoring order
cannot be verified from git history). Revised proxy script and scoring rule:
**exploratory** (held-out outcomes from `0e6e402` were already observed before
fixing the threshold and verdict rules).

S01 pretraining corpus is downloadable (79.0 GB, CC BY 4.0, revision
`54c553f649`; ~0.55 GB shards) but has no session names/dates, mostly
2021/2023, and shape mix shifts by year. In the original `0e6e402` run on
2,286 held-out S01 signature clips, the simple audio-peak centroid proxy
scored full-set accuracy `0.307`, full-set macro recall `0.326`
(median-centered variant failed at `0.220`), held-out-cut SNR tercile
accuracies `0.214 / 0.291 / 0.416`, and held-out-cut 70%-coverage accuracy
`0.343`; H14 templates reach ~50% recall, while H5/H56 contour/neural models
reach macro-F1 ~0.78. **Withdrawn unverified score:** the previously reported
`0.540` expert-f0 centroid macro recall was not computed in
[h60_detector_labeling.py](../../experiments/h60_detector_labeling.py) and is
explicitly withdrawn as unverified.

**Exploratory correction (2026-12-28).** The original script
computed only accuracy after margin abstention, cut margin and SNR thresholds
on held-out data, dropped unextractable clips from the denominator, and
ignored margin abstention in its verdict. The revised script fixes the margin
threshold and SNR terciles strictly on training data, keeps every held-out
example in the coverage/abstention denominator, explicitly abstains
nearest-centroid ties while keeping and counting threshold ties, handles
missing train/held-out/zero-kept classes explicitly, and evaluates the
intended `>= 0.70` post-abstention selective macro recall with `<= 0.30`
abstention gate (verified on synthetic regression tests in
[test_h60_detector_labeling.py](../../tests/test_h60_detector_labeling.py)).

On the same S01 split, the training-only margin of 0.2587 retained
1,686/2,286 signature clips (600 abstentions, 26.2%). Macro recall
on retained clips was 0.341 against the required 0.70, versus 0.326
without a cutoff. Counting abstentions as misses reduced macro recall
to 0.257. The classifier missed all 19 retained Shy clips. Retained
macro recall rose from 0.266 to 0.445 between low and high SNR bands.
This sensitivity to noise matters if label density varies with recording
conditions. Feasibility remains **inconclusive**.

Frozen gate before any pseudo-label scoring: ≥2 h manually checked continuous
gold stretches (overlap + quiet, two blind annotators), recall ≥0.90
(≥0.80 overlap), precision ≥0.90, type accuracy ≥0.85, onset MAE ≤50 ms,
confidence abstention, SNR-stratified recall, audit 385/stratum for ±3 pp at
p=0.9, shard/year clustering, 2019–2020 validation-only. Expected gain if
gate passes: ~66k–103k signature events. Until then, the annotation-density
rival stands and no hypothesis is scored on pseudo-labels. Next, load Wav2Vec2 safetensors, pilot
one shard, and annotate gold stretches.

## Bout slowdown transfer H61 (2026-12-26; coverage fix 2026-12-28)

H61 took H55's bout-slowdown design to [S21 DOLPHINFREE](../../sources/S21-dolphinfree.md) common dolphins
(4,637 contours, no type/caller labels, all-whistle bouts). A post-review
fix replaced the original file-start gap check (which allowed unannotated
minutes inside `(offset, offset + 120]` to pass as silence, e.g., files at
0 s and 120 s with `offset = 20.1 s`) with full continuous-span coverage
verified by synthetic regression tests (`tests/test_h61_dolphinfree_slowdown.py`).
On S21, requiring continuous coverage dropped 199 training candidates in
2020 encounter 13 (`2020-07-13T06:41:00`, including 3 false bout-ending
outcomes; eligible train 3,340 -> 3,141, train outcomes 13 -> 10, cuts
`0.5978`/`1.6845`), while all 3 held-out 2022 test encounters were already
contiguous (eligible test unchanged at 569). Corrected held-out primary:
384 in 3 encounters (2022) with 2 bout-ending outcomes; adjusted RD +0.0000,
encounter CI [-0.0028,+0.0311], permutation p=1.0000 (prior pre-fix run
`6f1834c`: primary 389, 2 outcomes, adjusted RD -0.0002, CI [-0.0028,+0.0306],
p=1.0000). Verdict remains inconclusive by abstention, and structurally:
pooled group whistling ends (<=2 onsets in next 120 s) under 1% of the time
inside annotated encounters, unlike S01 same-type bouts. The analogue needs
caller/type separation or encounter-ending as outcome, not more contours of
this kind.
Pushed commits: plan `73c9ac8`, original script+result `6f1834c`, record entry `29b2901` (snapshot-pushed; original local commits not in pushed history), plus 2026-12-28 S21 renumbering and continuous-coverage recount.

## Tracker-corrected H52 (H62, 2026-12-26)

Question: does H52's inconclusive verdict (initial slope adjusted
RD +0.0002, CI [−0.0328,+0.0301]) survive H21 tracker correction?
Design verbatim H52; only f0 preprocessing changes (spike removal,
octave-lock correction, noise-floor drop at the corrected
frequency `sf_corr`, frozen H21 definitions, as H59). Pushed
commits: plan `043248a`, script+result `c528ae8`, record entry
`0a09625` (snapshot-pushed; original local commits not in pushed
history).

### H62 rerun with corrected peak measurements (2026-12-28)

**Failed under the original H52 rule.** The adjusted risk difference was
−0.0053. Its session 95% interval [−0.0406, +0.0259] ends below the
+0.03 target. The day interval was [−0.0382, +0.0234] and the two-sided
permutation p-value was 0.7497. This exploratory correction reuses the
same [S01](../../SOURCES.md#s01) recordings.

After octave correction we measured peak strength again at the new pitch
before filtering weak frames. The uncorrected H52 run reproduced 1,786
eligible whistles, 904 primary comparisons and +0.0002 [−0.0328, +0.0301].
The correction retained 1,783 and changed the slope category of 42
(2.36%). Pooled counts were 43/530 steep and 46/646 flat. The primary
within-session and type comparison covered 894 opportunities (439 steep,
455 flat, 56 outcomes) in 120 strata across 69 sessions and 47 days.
The unadjusted within-stratum difference was +0.0035.

Dropping one day at a time gave −0.0097 to +0.0040. Matching duration,
signal-to-noise ratio and frequency range gave +0.0432 in just 205
opportunities. Shuffling pitch frames gave −0.0295 [−0.0588, −0.0036].
The shuffle did not produce the hypothesized increase, but its negative
shift argues for caution about measurement effects. The result applies
to labeled types on a single hydrophone. It cannot rule out a response
by an identified animal in continuous audio.

[Reproduce the analysis](../../experiments/h62_tracker_corrected.py) ·
[Regression tests](../../tests/test_h62_tracker_corrected.py)

**Earlier run, superseded.** Using the old peak for the noise check
gave the following results. The raw replication matched (eligible
1,786, primary 904, RD +0.0002, CI [−0.0328,+0.0301], recount
PASS); corrected eligible 1,783, primary 899 (441 exposed/458
comparison, 56 outcomes, 121 strata, 69 sessions/47 days), pooled
44/528=8.33% vs 45/650=6.92%, raw RD +0.0080, adjusted RD −0.0012,
session CI [−0.0356,+0.0297], day CI [−0.0331,+0.0270],
permutation p=0.9421/0.5296 (prior verdict `failed` rested on CI
upper +0.0297 vs +0.0300, only 0.0003 below the boundary); arm
flips 39/1783 held-out (2.19%); 3 raw-only eligible, 0
corrected-only; shuffled-track control RD −0.0052, CI
[−0.0352,+0.0225]; dose residuals −0.0137/−0.0050/−0.0130
non-monotone; placebo −0.0264, pre −0.0124, same-type +0.0324,
cross-minus-same −0.0336; validation −0.0053 vs test +0.0028;
identity gain −0.0346 bits. Labels are types on one hydrophone,
missing B is not silence; correction rule itself can misfire on
harmonics/overlaps.

## Pitch stability tracker audit (H63, 2026-12-26)

H59 flagged H52/H53 for tracker-corrected reruns. H63 reruns
H53 (pitch-stable IQR tercile vs variable, beyond FM extent;
inconclusive, RD +0.0221, CI [−0.0024,+0.0462]) verbatim with
H21/H59 frozen f0 correction (spike removal, octave-lock /2
and ×2, noise-floor drop at the corrected frequency `sf_corr`),
IQR/FM extent recomputed, cuts refit on corrected train.

### H63 rerun with corrected peak measurements (2026-12-28)

**Inconclusive.** The adjusted risk difference of +0.0249 missed the
+0.03 target. The session 95% interval was [+0.0003, +0.0497] and the
day interval was [+0.0008, +0.0495]. The two-sided permutation p-value
was 0.1679. This exploratory correction reuses the same
[S01](../../SOURCES.md#s01) recordings.

After octave correction we measured peak strength again at the new pitch
before filtering weak frames. The uncorrected H53 run reproduced 1,786
eligible whistles, 886 primary comparisons and +0.0221 [−0.0024, +0.0462].
The correction retained 1,783 and changed the stability category of 84
(4.71%). Pooled counts were 46/637 stable and 53/566 variable. The primary
within-session and type comparison covered 876 opportunities (421 stable,
455 variable, 65 outcomes) in 110 strata across 64 sessions and 46 days.
The unadjusted within-stratum difference was −0.0063.

Dropping one day at a time gave +0.0196 to +0.0287. Matching frequency
range, duration and signal-to-noise ratio reversed the sign (−0.0091
in 138 opportunities). The same-type contrast was larger (+0.0696) and
shuffled pitch frames gave +0.0161 [−0.0190, +0.0504]. Dependence on
the adjustment model and uncertain caller identity limit interpretation.
A new test needs continuous coverage and independently localized callers.

[Reproduce the analysis](../../experiments/h63_tracker_corrected.py) ·
[Regression tests](../../tests/test_h63_tracker_corrected.py)

**Earlier run, superseded.** Using the old peak for the noise check
gave the following results. The raw replication matched (eligible
1,786, primary 886, RD +0.0221, recount PASS); corrected eligible
1,783, primary 876 (420/456, 65 outcomes, 63 sessions); pooled
46/639=7.20% vs 53/567=9.35%; raw RD −0.0062; adjusted RD +0.0250,
session CI [+0.0001,+0.0498], day CI [+0.0009,+0.0495],
p=0.1685/0.0824 (prior verdict `inconclusive`: below +0.03 bar,
robustness bundle failed — dose middle ≈ variable
+0.0041/−0.0188/−0.0185, same-type +0.0638, cross-minus-same
−0.0388, FM/duration/SNR-matched −0.0089, no-FM-extent baseline
+0.0084, equal-session +0.0045, exclude Nana/Yosefa −0.0022,
identity −0.1173 bits; favouring: placebo +0.0058, pre −0.0228,
any-label probes negative, both splits positive, LOO all positive,
clean-turn +0.0319); arm flips 86/1,783=4.82%; shuffled-track RD
+0.0048.

The next test needs continuously annotated audio and localized callers.
A missing type label cannot establish silence.

Pushed commits: plan `e2ac410`, script+result `1055cbc`, record
entry `6e8c9de` (snapshot-pushed; original local commits not in
pushed history).

## Archival window coverage

**Exploratory audit, 2026-12-26.** A delayed window can miss overlapping
calls and assign an onset to an earlier stimulus. This matters for the
[H49 design](https://github.com/kirylsol/dolphins2human/pull/46), which
asks whether an identified receiver whistles in (0.5, 2] seconds after
a sender finishes. We isolate that time rule here. We do not apply H49's
bout, receiver or control criteria.

[Terada et al. (S13)](../../sources/S13-terada-playback.md) played a
separated dolphin's signature whistle to four others. Their initial test
selected only trial 1. The Q1-1 table gives 73 whistles in 44.83 minutes
during playback periods versus 19 in 27 minutes after, then 6 versus 1
and 0 versus 2 in trials 2 and 3. Trial 2 totals seven in this table,
while the paper's discussion reports eight. The reason is unresolved.
These are descriptive counts using the published exposure columns.
We did not refit the authors' model.

Q1-2 uses a shorter window, from the start of each five-stimulus block
through five seconds after its end. Trial 1 has 270 stimuli in 54 blocks
across three sessions, with 48 whistle onsets in 23 blocks. We reproduced
the published overlap count by asking whether each onset occurred during
a stimulus. We also checked every delayed window, even when another
stimulus had started. Each column counts distinct whistle onsets.

| Session | Onsets | During stimulus | In any delayed window | Delayed from most recent stimulus |
| --- | ---: | ---: | ---: | ---: |
| 1 | 4 | 1 | 2 | 2 |
| 2 | 11 | 6 | 2 | 1 |
| 3 | 33 | 17 | 12 | 8 |
| Total | 48 | 24 | 16 | 11 |

Five onsets fit both definitions. Each occurred during a stimulus and
inside the previous stimulus's delayed window. Another 19 occurred only
during a stimulus, 11 only in a delayed window and 13 in neither.
Just two began within 400 ms of a stimulus starting. This last count
does not model the OpenWhistle annotation pipeline. Omitting one session
at a time leaves 14/44, 14/37 or 4/15 in any delayed window.

For uniformly distributed onsets within each block's observation window,
the expected counts are 17.11 during and 16.28 delayed. These are the
sums of the fractions of window time covered, weighted by observed
block counts. Rotating the onsets together within each block 10,000
times gives central 95% ranges of 11–23 and 11–22. These are reference
ranges under shifted timing, not population confidence intervals.
A direct scan across all 270 stimuli and a check against the published
offset differences agree with the block calculation.

The most active session contributed 33/48 onsets. The trial was selected
for elevated activity and used a roughly 1.6 s stimulus. With this little
duration variation we cannot separate onset locking from offset locking.
The tables cannot tell which animal emitted an onset, which stimulus it
answered or whether it would have whistled anyway. These fractions
measure window coverage only. No progress check changed.

**Next test.** Freeze separate overlapping and delayed outcomes before
scoring independent sessions with varying whistle lengths and localized
callers. Compare both against the same receiver's recent activity and
time-shifted trains, track ambiguous assignments, and adjust jointly
for the two windows. Keep reciprocal exchanges as a separate analysis.

[Plan](../../experiments/archival-window-coverage-plan.md) ·
[Reproduction commands](../../experiments/README.md#t02--coverage-of-delayed-windows-in-archived-playback-data)

## Identified-receiver response design (H49, 2026-12-24)

H6–H48 test timing among signature *types* on one hydrophone; none
identifies a sender or a receiver animal. H49 preregisters the test
that could: continuous recordings capturing overlaps, detector
validated on manually checked overlap and quiet portions
(recall ≥0.90 overall, ≥0.80 overlapping; precision ≥0.90; caller
accuracy ≥0.90), whistles localized to identified callers, one
eligible sender call and the nearest verifiably-present receiver
defined before test data are examined, response = receiver onset in
`(offset+0.5, offset+2.0] s`, uncertain-identity/merged-contour/copy
events flagged and excluded from the primary count. Directional
prediction: true adjusted response RD `+0.05`, supported bar primary
adjusted RD `≥ +0.03` with 95% CI excluding 0, beyond the receiver's
own rate/bout state and shared group activity. Gated controls required
for **supported** preserve rates and bout structure: matched control
windows, mandatory pre-window control `(onset−2.0, onset−0.5] s` with
strict `pre-window RD < primary RD`, 999 circular within-session
time-shifts of the receiver train (`> 97.5th` pct), a `(5, 10] s`
placebo window, and positive leave-one-pair-out and
leave-one-session-out RDs; role-swap is reported, not gated, so two-way
exchange cannot fail support. Whole sessions are held out of
development and scored once; missed detections and ambiguous/missing
events are reported by reason.

Power was recalculated by **reduced-form** simulation
(`experiments/h49_power_analysis.py`: session+pair random intercepts
that mostly cancel in paired differences, session-cluster-robust SE)
for the **primary effect rule only** (`estimate ≥ +0.03` AND 95% CI
excludes 0) at true effect `+0.05`: baseline `0.08`, ICC `0.05`, 20
events/session gives 80% reduced-form power at 35 sessions / 700
eligible sender events (90%: 45 / 900). Because the simulation omits
the adjustment model, control-window matching, and all gated §4
controls (pre-window, circular time-shift, placebo, heterogeneity),
these sample sizes are lower bounds for the full gated protocol.

Feasibility audit (S01–S12): no ledgered source currently permits the
test. S01 OpenWhistle is mono, types not animals (Dana/Shy are not
emitters); S02/S03/S05/S08/S12 lack individual ID; S06/S07 bring no
open identified recordings; S04 Sarasota has known individuals but is
by-request and per-event receiver presence/localization is unverified.
Verdict: **proposal — design ready, test not yet runnable**; no
biological result is claimed and no REPLY check passes. Next step:
request S04 access with this protocol, asking specifically about
receiver presence/caller assignment per event, and ask S01 stewards
whether multi-hydrophone recordings with animal positions exist.
Pushed commits: plan `f9ff769`, script+result `582df3e`, record entry `2d2384d` (snapshot-pushed).

## H49 redesign

**Synthetic design check, updated 2026-12-31.** If a partner starts
whistling before the sender finishes, a test that starts after the
sender stops will miss it. We tested a rule that can detect either
overlapping or delayed responses. We did not observe any animals.

With 35 dates, 20 candidate calls per date and a true five percentage
point increase, **neither window came close to 80% support**. With a
five-point minimum estimate, 146/2,000 studies passed for an overlap
effect and 180/2,000 for a delayed effect. Lowering the minimum to
three points gave 147 and 180 passes. The only extra pass came from
the window with no planted effect.

This extends @Marina-Miranovich's [H49 proposal](https://github.com/kirylsol/dolphins2human/pull/46)
as it stood at `01e9e51`. The [archival timing audit](https://github.com/kirylsol/dolphins2human/pull/59)
motivated checking both windows and later competing stimuli. No source
rows or fitted parameters were imported.

**Why this differs from the 80% figure above.** The
[merged H49 plan](../../experiments/h49-identified-receiver-plan.md)
tested a three-point minimum and a positive lower bound in one delayed
window with 700 *eligible* calls. Here 700 *candidate* calls yield 535.7
matches on average. We also model missed detections, use simultaneous
intervals for two windows, and require the extra checks below. The two
calculations answer different questions. This proposal leaves the
original H49 protocol and its reduced simulation intact.

### Proposed test on future archived recordings

1. **Validate before scoring.** Require synchronized continuous recordings
   and independent tracks or tags for both animals. Keep later whole dates
   sealed. On development dates use #46's blind manual review of ≥2 h,
   including ≥30 min each of overlap and quiet, with two readers and
   adjudication. Require ≥90% overall recall, ≥80% overlap recall, ≥90%
   precision, ≥90% caller accuracy on verifiable detections and ≤50 ms
   median absolute onset error. Audit offset errors, close-call timing
   errors, equipment, SNR and subgroup recall before freezing the detector.
   Abstain if targets or coverage fail. A signature match alone cannot
   establish identity, as [H28](../failed/F28-whistle-order.md) shows.
2. **Define who and when.** Fix ten animal-disjoint pairs on development
   data. At the first localized sender bout onset per direction and day
   (no same sender in prior 10 s), require the assigned partner to be
   the nearest present non-sender, breaking ties by roster ID. Require
   localization probability ≥0.90 and no other non-receiver already
   whistling or beginning a call in the prior 2 s. Record both directions.
   No veto for a partner also answering in reverse. Do not substitute
   later events based on outcomes. Report counts by direction and pair.
3. **Match.** From the same session, compare the receiver at a shifted
   anchor displaced by 60–300 whole seconds with both animals present,
   no sender onset there and the same preceding quiet conditions for
   the sender. Use the same nearest-partner, other-caller and data-quality
   rules. Match prior 10 s receiver and group onset counts (0, 1, ≥2),
   receiver currently calling, distance band (≤10 m, >10 m) and activity
   code when recorded. Pick the closest time, earlier on ties. Keep a
   receiver onset at the anchor eligible. Never exclude a control for a
   subsequent call. Require continuous presence and annotation from 20 s
   before through 10 s after the real or corresponding shifted offset.
   Report unmatched events, competing anchors and overlapping observation
   spans. A reused response can correlate opposite directions within a pair.
4. **Score two outcomes.** Starting at sender onset, count any new
   localized partner onset more than 50 ms later and strictly before
   offset. Display near-simultaneous starts separately. Abstain for
   durations ≤50 ms. The realized duration ends follow-up and sets
   identical control exposure. It cannot enter a predictor at onset.
   At offset start the second forecast in (0.5, 2] s. Also tabulate
   the intervening 0–0.5 s gap. Analyze each binary endpoint once per
   event. Allow both to be true. Ambiguous IDs, clipping and unresolved
   contours give missing data. Tabulate exclusions and bound results
   under adverse assignment of missing outcomes before interpretation.
   Separately flag potential copies. Count verified emitters regardless
   of contour class.
5. **Challenge attribution.** Keep competing calls in the main result.
   Recompute with exposed onsets at or after any subsequent non-receiver
   onset discounted, including another whistle by the original sender.
   Leave the control unchanged. Compare pre-anchor (−20, −18.5] s
   and late (offset +5, +6.5] s differences. These disjoint 1.5 s checks
   detect some residual shared activity. The matched time displacement
   replaces the original circular randomization in this proposal. A
   whole-train shift analysis preserving bouts is still needed before
   making a project-level reply claim.

[Window reference code](../../experiments/h49_windows.py) assumes
prevalidated metadata, complete onset trains and eligible anchor lists.
The simulation starts after such lists would be constructed.

### Decision and uncertainty

The estimate per window is the mean paired difference in detected
onset indicators over matched events. Abstain below 30 represented
dates or ten disjoint pairs. For each date and each pair, sum the
event differences centered at the pooled estimate. For each grouping
with G units, multiply the sum of squared group totals by G/(G−1).
Add the two terms and divide by the squared event count. This working
variance deliberately counts independent cell noise twice. It sacrifices
power and does not guarantee nominal coverage with ten pairs. Use the
0.9875 Student t quantile with the smaller group count minus one degrees
of freedom for two simultaneous two-sided intervals (Bonferroni).

Either window can pass. Require a nonzero standard error, positive
lower bound, ≥5 percentage point estimate, positive difference after
removing any date or pair, positive discounted difference, and both
absolute placebo differences <2 points. Otherwise abstain from support.
Report the interval even when a check fails. An upper bound below
five points counts against that size of detected effect in that window.
Insufficient power cannot establish absence.

### Original five-point calibration

Each synthetic study has ten recurring pairs (20 animals), each
contributing one candidate in both directions per day. On average,
90% remain localized with complete coverage and 85% of those match.
The 35-day run retained 535.7/700 on average. A typical baseline risk
of 8% varies by date, pair and activity by independent random signs
times 1.2, 1.5 and 1.2 points. For overlap, duration scales that risk
by 0.8 or 1.2. Matched controls share that risk. The planted *absolute*
increase varies by independent date and pair signs with multipliers
1 ± 0.15 ± 0.20, so its expectation equals the stated increase.
All directions receive it unless marked one-way.

Detection thins both arms to 90% sensitivity for overlaps and 95%
otherwise. A competing caller precedes 10% of exposed positive windows
in expectation. Given the modeled probabilities, binary outcome draws
are independent. The model assumes no false detections, no residual
identity errors and independent attrition. It does not simulate waveform
masking, event trains, the matching algorithm, validation failure,
informative dropout or the costs of finding enough distinct pairs.

Each cell below counts studies passing either window out of 2,000.
Columns reuse the same design at different sizes. Scenarios within
each size share random draws. The first numeric column checks positive
simultaneous lower bounds only.

| Scenario (points) | Positive test at 35 days | Full rule at 35 | At 140 | At 280 |
| --- | ---: | ---: | ---: | ---: |
| Neither effect | 1 | 0 | 0 | 0 |
| Overlap +5 | 251 | 146 | 543 | 446 |
| Delayed +5 | 293 | 180 | 754 | 695 |
| Overlap +8 | 1,041 | 619 | 1,910 | 1,994 |
| Delayed +8 | 1,121 | 669 | 1,924 | 1,999 |
| Both +8 | 1,574 | 945 | 1,940 | 1,999 |
| Overlap +10 in one direction only | 263 | 145 | 536 | 462 |
| Persistent shared activity +8 | 1,041 | 0 | 0 | 0 |
| Acute shared activity +8 | 1,041 | 619 | 1,910 | 1,994 |
| Ideal observation, overlap +5 | 524 | 339 | 987 | 1,039 |

At 35 days, Wilson 95% Monte Carlo intervals are 6.24–8.52% for
overlap +5, 7.82–10.33% for delayed +5 and 0–0.19% for the null.
These quantify simulation noise only. Detection reduces five points
to 4.5 and 4.75 in expectation. With more data those estimates can
concentrate below the bar. Even ignoring every other condition, the
estimate reached five points in either window in just 793/2,000 and
888/2,000 studies at 35 days respectively. This upper bound was added
after scoring to isolate the role of the conservative variance choice.

### What changes with a three-point minimum?

After seeing the original results we recorded a [sensitivity plan](../../experiments/h49-redesign-plan.md)
in `59dda58`. We held the true effects, random draws and every other
check fixed. Each cell counts studies passing either window out of
2,000. Lowering the cutoff removed no earlier passes.

| Scenario (points) | 35 dates | 140 dates | 280 dates |
| --- | ---: | ---: | ---: |
| Neither effect | 1 | 0 | 0 |
| Overlap +5 | 147 | 1,660 | 1,984 |
| Delayed +5 | 180 | 1,691 | 1,982 |
| Overlap +8 | 621 | 1,937 | 1,999 |
| Delayed +8 | 669 | 1,940 | 1,999 |
| Both +8 | 946 | 1,940 | 1,999 |
| Overlap +10 in one direction only | 150 | 1,675 | 1,971 |
| Persistent shared activity +8 | 0 | 0 | 0 |
| Acute shared activity +8 | 621 | 1,937 | 1,999 |
| Ideal observation, overlap +5 | 345 | 1,924 | 1,998 |

At 35 dates the overlap scenario passed 7.35% of the time (Wilson 95%
Monte Carlo interval 6.29–8.58%) and delayed passed 9.00% (7.82–10.33%).
Of the 147 overlap-scenario passes, 146 were for overlap and one for
delay. Only 251 and 293 studies respectively cleared the positive
simultaneous lower bound even before other checks. A lower estimate
cutoff alone cannot overcome that limit.

At 140 dates, support reached 83.00% for overlap and 84.55% for delay.
These are conditional examples. Whether real recordings provide ten
disjoint pairs, representative matches or equivalent detection is unknown.
A short shared disturbance still passes as often as the corresponding
planted effect.

**Counterexample.** Persistent shared activity raises overlap and both
placebo risks by eight points. The controls caught it in every simulated
study. A short common shock that raises overlap alone is observationally
identical by construction to the +8 overlap effect. At 140 dates both
pass 95.5% under the five-point rule and 96.85% under the three-point rule. This is a failure of causal identification,
not a measured frequency of such shocks. Even a reproducible forecast
can have this explanation.

**Audit trail.** [Plan](../../experiments/h49-redesign-plan.md) `23287cb`.
The initial run (`f0052b6`) divided the family error twice for two-sided
coverage, using 0.99375 instead of 0.9875. Its 35-day counts of 55 and
74 for overlap and delayed +5 are superseded. Commit `a2b3423` corrects
the quantile and checks it against a numeric reference. A separate
scalar loop rechecks the first five worlds per cell. The estimate-only
diagnostic was recorded in `4319f17`. The initial local plan and results
were first pushed together. A separate recount using integer residual
numerators agreed on both window counts and their union for all ten
35-date scenarios at both cutoffs. [Run instructions](../../experiments/README.md#h49-redesign).

**Next decision.** Do not set a sample target from these numbers. Seek
an approved archive with independent presence and behavioral context.
On development dates measure attrition, overlap-specific recall, matching
yield, day and pair variation and timing of common disturbances. Replay
the complete event pipeline under realistic negative controls and planted
effects before sealing a new test. No discovery or progress check changed.

## Wav2Vec2 detector pilot (H65, 2026-12-26; code and methodology fix 2026-12-28)

Plan: [h65-detector-pilot-plan.md](../../experiments/h65-detector-pilot-plan.md)
(pushed `b7263c4`; original script+result `37b416d`, initial record `d5e9a67`;
snapshot-pushed so original local plan-before-scoring order cannot be verified
from git history). Revised script
[h65_detector_pilot.py](../../experiments/h65_detector_pilot.py) and synthetic
regression tests [test_h65_detector_pilot.py](../../tests/test_h65_detector_pilot.py)
are **exploratory** because held-out outcomes from `37b416d` were already
observed.

The corrected run used fresh caches, verified S01 audio and the published
splits. Of 2,506 validation and test clips, 2,000 were classified correctly
(79.81%). Ten-type macro recall was 65.65% against an 85% target, macro
F1 59.87%. A second calculation recovered all 2,506 predicted classes.
On 2,286 signature clips alone, macro recall was 72.11%. The head
assigned 118 of them to non-signature types. At the training-set SNR
cuts, accuracy ranged from 73.37% on the 890 lowest-SNR clips to
86.63% on the 778 highest. The numerical library warned during matrix
multiplication. Embeddings and probabilities were finite, and a separate
sum of products reproduced the output for the same float32 inputs.
A float64 refit changed seven predictions, so the last digits depend
on the implementation.

The 909.2 s slice had 86 separate segments. At confidence 0.7, 386 of
3,345 windows formed 83 clusters (328.6/h). Even at 0.9 the head gave
38 clusters. Without an explicit background class or reference events
on this slice, those counts cannot establish a whistle rate.

### Score terminology: full H60 gold gate vs H60 clip proxy vs H65 clip rule

The original H65 write-up conflated three distinct criteria:

1. **Full H60 continuous gold gate (untested here):** requires `>= 2 h` of
   manually annotated continuous stretches (overlap-dense + quiet, two blind
   annotators) with event recall `>= 0.90` overall (`>= 0.80` overlap),
   precision `>= 0.90`, **type accuracy `>= 0.85` on matched signature
   events**, and onset MAE `<= 50 ms`. Pre-cut expert clips cannot pass or
   substitute for this continuous gate.
2. **H60 bounded clip-level proxy:** evaluates the **7 `SW_*` signature
   classes only** (`n = 2,286` validation+test clips) against **macro recall
   `>= 0.70`** with **abstention `<= 30%`** (threshold fit on train only).
3. **H65's frozen clip-level rule:** evaluates **all 10 classes** (`7 SW_*` +
   `3 NSW_*`, `n = 2,506` held-out clips) against **10-class macro recall
   `>= 0.85`**. The revised script reports all three clearly and never treats
   a clip-level score as satisfying the continuous H60 gold gate.

### Code and methodology fixes (2026-12-28)

- **Exact conv frame counts:** replaced `mask.sum(1) // 960` with
  `model._get_feat_extract_output_lengths` (validating `1 <= fl <= out.shape[1]`
  and rejecting inputs shorter than the conv receptive field), preventing
  padded tail frames from contaminating mean-pooled clip and window embeddings.
- **Segment-bounded detection merging:** sliding windows now carry
  `(segment_id, window_idx)` and detections never merge across discontinuous
  pretraining audio segment boundaries.
- **Safetensors-only model loading & no-pickle cache policy:** model loading
  validates `config.json` and safetensors binary headers, forbids pickle /
  non-safetensors weight files (`.bin`, `.pt`, `.pth`, `.pkl`, `.pickle`,
  `.ckpt`, `.joblib`, `.dill`, `.h5`, `.msgpack`), and enforces
  `use_safetensors=True, local_files_only=True, trust_remote_code=False`.
  `.npz` caches are inspected in pure Python before loading (`allow_pickle=False`,
  no object dtypes), keyed by schema version, pooling method, model fingerprint,
  and input/shard fingerprints, and unsafe or stale/legacy caches are
  automatically invalidated (unlinked). Cached runs explicitly flag that fresh
  CPU embedding timing was not measured.
- **Leakage-free metrics & independent recount:** verifies `labels.csv`
  SHA-256 (`55fd5fe3...`), fits SNR terciles strictly on the training split
  (counting missing SNR explicitly), reports 7-class `SW_*` signature-only
  accuracy/macro recall/macro F1 (plus `SW_* -> NSW_*` leaks), reports
  selective and overall macro recall under abstention, and runs an independent
  plain-loop recount. All fixes are covered by stdlib regression tests in
  [test_h65_detector_pilot.py](../../tests/test_h65_detector_pilot.py).

### Structural finding and withdrawn prior scores (`37b416d`, superseded)

What remains structurally established from the model card and config is that
shipped `dolphinteam/OpenWhistle-Wav2Vec2.0` (`737962cf0060`, safetensors,
CC BY 4.0) is **backbone-only** (no shipped detector/classifier head and no
background/noise class), so a forced-choice clip classifier cannot serve as a
continuous detector.

**Earlier run (`37b416d`), superseded:** the
pre-fix script reported held-out 10-class `n = 2,506` accuracy `0.7969`,
macro recall `0.6394`, macro F1 `0.5887` (model card linear probe reference:
`0.619` macro-F1), held-out-cut SNR tercile accuracy `0.726 / 0.802 / 0.864`,
confidence abstention `>= 0.7` keeping `73.0%` at acc `0.915` and `>= 0.9`
keeping `52.0%` at acc `0.967`, and a 909 s sliding-window slice (`3,345`
windows, `996 s` on 4 CPU = `3,944 s/audio-hour` / `~125 CPU-h` for `114.3 h`,
`11.8%` windows `>= 0.7`, `78` merged detections = `309/h`, `75.1%` windows
predicted `SW_Yosefa`). Those numbers are withdrawn as unsupported because
they relied on `// 960` frame pooling, cross-segment detection merging,
held-out SNR cuts, unvalidated caches, and unverified safetensors enforcement.

The ten-class rule missed its target. No discovery or progress check
changed. Test the background-aware H66 detector on independent continuous
recordings before using automatic labels.

[Reproduce the pilot](../../experiments/README.md#h65-t02-wav2vec2-detector-labeling-pilot) ·
[Regression tests](../../tests/test_h65_detector_pilot.py)

## Wav2Vec2 fine-tune with background (H66, 2026-12-27)

Top-4-layer fine-tune (layers 8–11 + 11-class head incl. background,
`seed=0`, trained on S01 `classification-unbalanced` train clips +
`detection-finetuning` train windows).

**Independent transfer failed.** On [S21](../../SOURCES.md#s21) wild
recordings (124 min 36 s), the fixed primary detector matched 167/2,062
contours (8.10%) against 163 with a 30 s time shift. It matched 35/1,109
overlapping contours. Long positive runs collapsed many whistles into one
alert. On the quietest 1,800 seconds of reference-empty recordings, the
detector marked 1,228 positive. Quiet is relative and coverage is uncertain.
The [reproduction and external test](../../experiments/h66-transfer-results.md)
also found 1,107/1,680 detection evaluation windows shared a session
with the classification training set. On the other 573 windows the model
still detected 223/230 whistles with 2/343 noise windows flagged. These
curated clips cannot validate event timing. No progress check changed.

**Original pilot results from `b924889`**

- *Curated 0.5 s window pilot* (`detection-finetuning` val+test,
  `n=1,680`, thr `0.5`): recall `0.9702`, precision `0.9939`, noise FPR
  `0.0060` (`top4over` exploratory: `0.9738` / `0.9915`). This passes
  the curated-window pilot check, **not** H60's frozen continuous-audio
  event gates (`>=2 h` manually annotated gold stretches, event recall
  `>=0.90` overall / `>=0.80` overlap-dense, event precision `>=0.90`,
  onset MAE `<=50 ms`).
- *Isolated-clip 10-class type pilot* (`classification-unbalanced`
  val+test, `n=2,506`): 10-class macro recall `0.6430` (acc `0.8216`;
  exploratory `top4over` macro recall `0.6532`, acc `0.8284`), far below
  the `0.85` pilot target, dragged by rare types with 19–57 train
  examples that are also absent from `det_train` (`NSW_2 0/8`,
  `SW_Shy 0.417`, `NSW_3 0.429`); 7-class signature-only isolated-clip
  macro recall was `0.733`. Note that 10-class isolated-clip macro
  recall is distinct from H60's frozen matched continuous
  signature-event type accuracy gate (`>=0.85`).
- *Superseded original metrics* Held-out SNR tercile
  accuracies (`0.761/0.824/0.880`) used held-out-fit SNR cutoffs (fixed
  to train-fit cuts), and continuous 909 s shard consolidated detections
  (`147–174 det/h`) allowed merging positive starts `<=1.0 s` across
  independent recording segment boundaries (fixed to within-segment
  consolidation only). Even before recounting segment-bounded events,
  only `18–19%` of shard windows were predicted as background with
  Yosefa/Nana-dominated type shares, confirming that curated-window
  precision does not establish continuous precision.

**Audit & assumptions (2026-12-28):** The original `top4` (`seed=0`)
training model, training set, and recipe are preserved unchanged for
independent reproduction and external validation. Code fixes add
segment-bounded detection consolidation, cache schema v2 SHA-256
fingerprinting/invalidation, fail-closed rejection of pickle payloads
and non-safetensors weights, train-fit SNR terciles, separate
`validation`/`test` reporting, and split-leakage guards. Remaining
disclosed limits: OpenWhistle splits separate recording sessions rather
than days; if detection parquets omit session IDs, cross-subset
same-session cropped-window overlap between `det_train` and held-out
clips cannot be verified from parquet metadata alone; `OpenWhistle-Wav2Vec2.0`
was self-supervised pretrained on `OpenWhistle-Pretraining` (including
2019–2020 segments and the shard slice); and `top4over` is exploratory on
already-seen held-out data. Verdict **inconclusive**; no progress check
changed.

**Next** — Keep automatic labels out of reply analyses. Develop an event
separator on separate recordings and run H60 on untouched S01 stretches
with independently adjudicated references.

[Plan](../../experiments/h66-finetune-background-plan.md) ·
[Script](../../experiments/h66_finetune_background.py) ·
[Regression tests](../../tests/test_h66_finetune_background.py) ·
[Reproduction commands](../../experiments/README.md#h66-t02-fine-tune-wav2vec2-with-background-class)

## Gold-gate preparation (H67, 2026-12-27)

H60 gate is now executable: frozen 2.02 h stratified sample
(639 segments, >=32 min overlap-proxy and quiet-proxy, seed 67),
blind two-annotator tool with adjudication diff, separate H66
detector proposals, and a scorer implementing H60 targets exactly,
validated on synthetic gold. No annotation yet, so no gate verdict
and no pseudo-label scoring. Next: two blind annotators
(~6-11 person-hours), adjudicate, run gate; type macro target
0.85 remains the known risk from H66 (0.643-0.653).

Labeling toolkit (weights, proposals, manifest, calibration,
blind tool) is documented in experiments/h67-labeling-toolkit.md
for contributor annotation/audit, with binary assets on a fork
release. This changes no verdict: proposals remain provisional
until the gold gate passes.
