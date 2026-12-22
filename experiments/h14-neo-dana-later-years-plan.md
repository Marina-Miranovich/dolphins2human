# H14 plan (T02): does Neo's whistle still predict Dana's, in that order, in 2021 to 2024?

Written 2026-12-22, before any audio of the Pretraining subset was opened or scored.

*Committed as H12 (fb054a2, amendments 2da5c66 and 0f1164c) and renamed H14 on the same day, because PRs 5 and 7 had taken H12 and H13. Only the number and file names changed.*

**Why this test.** H6 and H10 left one candidate: a Dana whistle starts about 1 s after a Neo whistle ends (74 pairs, reverse order 47). The pair was chosen and tested on the same 261 labeled sessions (November 2019 to March 2020), and unlabeled sound between the whistles could not be seen. The Pretraining subset of OpenWhistle ([S01](../SOURCES.md#s01)) has continuous segments (mean 13 s) from 2021, 2023 and 2024, never used here.

**Already looked at.** All H6 and H10 results, including the 74 to 47 imbalance and the 1.13 s median gap. For Pretraining: the dataset card, the schema and the metadata (times, year, hydrophone) of a few dozen rows. No Pretraining audio.

**Two explanations.**
1. **Succession:** a Neo whistle makes a Dana whistle more likely just afterwards. Predicts an excess of Dana after Neo, a larger excess after than before, and a gap near 1 s.
2. **Shared activity** (the strongest rival): the two types occur in the same busy moments. Predicts closeness in time, but the same amount before as after.

**Definitions.**
- **Feature:** whistle type, from a detector that uses contours of labeled *training-split* clips as fixed templates on a noise-normalized spectrogram. No neural network. A type is a contour match, not a verified caller, and Neo then Dana could be one animal producing two whistle types.
- **Prediction moment:** the end of a detected Neo whistle. **Predicted:** a Dana whistle starts 0 to 2 s later (H6's window W). A backward pair is a Dana whistle ending 0 to 2 s before a Neo whistle starts. Each Dana whistle counts at most once in each direction.
- **Data:** the published `validation` split of Pretraining (3,370 segments, 12.1 h), chosen for size only. Segments from **2019 and 2020 are development**: they may overlap the labeled sessions. Segments from **2021 onward are the test**, scored once.
- **Unit:** the segment for eligibility; for uncertainty, the recording block (consecutive rows of one year and hydrophone with increasing start times), since the dataset gives no session names.
- **Excluded or abstained:** candidates below the detector threshold; simultaneous copies on a second hydrophone, if found.

**Detector gate.** Thresholds are set on the training-split clips and the development segments, and are checked on labeled validation and test clips. The detector, its settings and its error rates are committed as an amendment to this file before any segment from 2021 onward is scored. After scoring, a random sample of detected test pairs is read by eye from spectrograms.

**Scores on the test segments.**
- **P1, association.** Forward pair count against 2,000 circular shifts of the Dana detections *within each segment*. Shifts that put a Dana on top of a Neo are redrawn, so that a mere rule against overlap cannot produce an excess. This null keeps each segment's own rate of both types over about 13 s. Passes above the null's 97.5th percentile.
- **P2, order.** log(forward / backward). Passes if the 95% interval from 2,000 bootstrap draws over recording blocks lies above 0.
- **P3, timing** (descriptive): median forward gap, expected 0.7 to 1.5 s.

**Verdict.**
- **Supported:** P1 and P2 both pass.
- **Failed:** there are at least 60 forward plus backward pairs and P1 fails, or the P2 interval includes or lies below 0 *and* its upper end is below log(74/47) = 0.454, H10's own imbalance.
- **Inconclusive:** anything else, including fewer than 60 pairs or too few Dana detections. If P1 passes and P2 does not, the text must say that closeness is supported and order is not.

**Controls.** (a) The same counts on development segments, as a positive control that the detector can see the known pattern. (b) The same two scores for every ordered pair of types with enough detections, to see whether Neo and Dana are special. (c) Results by year and hydrophone, and without the largest block.

**Limits known now.** The same pod and site as H6 and H10, so this is new recordings of the same animals, not a new population. Detector errors that depend on what came just before (for example a Neo harmonic scored as Dana) could imitate an order effect; the direct reading is there to catch that. No timing result shows that one dolphin answered another.

---

## Amendment 1, 2026-12-22: detector frozen, P1 replaced, sample-size rule

Written after work on labeled clips and the 298 development segments (2019 and 2020) only. No segment from 2021 onward had been passed through the detector.

**Detector, version 1, rejected.** 80 templates per type, raw ridge score of at least 0.60. On labeled validation clips it looked clean (Dana found in 66% of Dana clips, in 0% of Neo and 3% of Luna clips), but reading all 34 of its Dana detections in development segments showed only 11 real ones. The others were mostly Luna's arch plus downsweep, or broadband pulses.

**Detector, version 2, frozen.** Up to 150 templates per type; contrast score (path minus the cells 800 Hz above and below) of at least 0.55; no break longer than 150 ms. The threshold was picked on those 34 detections and the labeled validation clips. Share of clips detected as each type:

| Labeled clips | Split | n | as Neo | as Dana |
| --- | --- | ---: | ---: | ---: |
| Neo | validation / test | 336 / 336 | 0.56 / 0.50 | 0.00 / 0.00 |
| Dana | validation / test | 50 / 50 | 0.00 / 0.00 | 0.44 / 0.34 |
| Luna | validation / test | 440 / 440 | 0.00 / 0.00 | 0.00 / 0.00 |
| NSW_1 | validation / test | 99 / 99 | 0.00 / 0.00 | 0.01 / 0.00 |

In development segments it finds 103 Neo and 10 Dana; by eye 9 of the 10 Dana are right. It misses at least half of the real whistles, which lowers counts and power but does not depend on order. Other types are found less reliably (Luna 5%), so control (b) is weak.

**P1 as first planned has no power and is replaced.** Applied to the labeled sequences, where H10 found the pattern, the within-segment shift gave 73 forward pairs against a null median of 67 (97.5th percentile 76): segments last a few seconds, so shifted Dana whistles still land after Neo. It would have failed whatever the truth. It is still reported.

**P1, amended.** Every time stays fixed. The types of all detected whistles other than Dana are shuffled within each recording block. Score: the number of Neo whistles followed by a Dana start within 0 to 2 s. Passes above the null's 97.5th percentile. This asks the track's question directly: does it matter that the whistle before was Neo's? On the labeled sequences it gives 73 against a median of 54 (97.5th 62), and it stays at the 98.9th to 99.3rd percentile when labels are thinned to 70% (Neo), 60% (Dana) and 40% (others). A stricter shuffle within each *segment* is reported but not in the verdict: it had no power there (29th to 80th percentile).

**P2 is unchanged.** On the labeled sequences it gives a log ratio of +0.50 (+0.27 to +0.77).

**Development segments are no positive control for the pattern:** 4 forward and 3 backward pairs are too few to show it either way.

**Sample size, decided from the Dana count alone.** Run the detector on the 2021+ validation segments and print only the number of Dana detections. If below 400, add shards of the Pretraining `train` split, spaced evenly over its 142 shards, enough to expect 400, at most 40 shards. Pairs and order are not computed until the sample is fixed. Then score once. The rules for supported, failed and inconclusive stay as written, with the amended P1.

---

## Amendment 2, 2026-12-22: Dana is missing after 2020; a second test on 2019 and 2020

Written after the Dana count, the counts of the other types and an eye check of later detections. **No pair or order statistic has been computed on any segment from 2021 onward, or on any segment of the `train` split.**

**What the count showed.** 3,072 segments from 2021 onward (11.3 h) hold 3 Dana detections, and by eye none of the three is a Dana whistle. The planned top-up to 40 more shards would add about 7 detections, not 400, so it is dropped as futile. **The 2021+ test therefore ends inconclusive under the plan's own rule (too few Dana detections).** The detector is not blind there: it finds genuine runs of Neo whistles in 2021. Neo's rate is about 3 detections per hour, against 83 (2019) and 163 (2020).

**Considered and rejected: moving the test to Nana then Yosefa,** H10's other pair, whose shapes are common after 2020. With this detector's confusion of the two types applied to the labeled sequences, the known order effect (log ratio +0.76) shrinks to about 0.03, so a failure would say nothing.

**Second test (E).** The `train` split of Pretraining has 2,340 segments (6.4 h) from 2019 and 2020, none opened so far. They come from the same months as the labeled sessions and may include the same whistles, so this is **not** independent confirmation. It tests something H6 and H10 could not: whether the pattern survives when every stretch is searched by one fixed rule instead of resting on the whistles annotators chose to label.

- Same frozen detector, same amended P1 and same P2, scored once on these segments. The 298 development segments stay out, because the threshold was tuned on them.
- **E supported:** P1 and P2 pass. **E failed:** P1 fails with at least 30 forward plus backward pairs, or P2 meets the plan's failure rule with at least 60. **Otherwise inconclusive**, naming which part passed.
- Expected from development: about 80 Dana detections and 55 pairs, so P2 has only moderate power. This is stated now so that a P2 miss is not read as evidence of no order.
- All pairs that count are then read by eye, and the scores are repeated with only the pairs confirmed by eye, as a sensitivity check.
