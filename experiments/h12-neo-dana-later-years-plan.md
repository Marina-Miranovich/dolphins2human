# H12 plan (T02): does Neo's whistle still predict Dana's, in that order, in 2021 to 2024?

Written 2026-12-22, before any audio of the Pretraining subset was opened or scored.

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
