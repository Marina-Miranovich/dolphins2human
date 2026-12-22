# H7 plan (T03): a non-signature type is a copy of one dolphin's signature

Written 2026-12-21 before any contour was compared.

Data already looked at before this plan (all from S01 OpenWhistle classification, revision 1026daf811, exported 2026-12-21): clip counts by type, split and month; session counts; the table of whistle_type subtypes nested in each type; a dozen metadata rows; that clips are cut exactly to the whistle; the overall f0 confidence distribution. No contour shapes, whistle timing sequences or model scores had been looked at, except that `openwhistle_baseline.py` was run on the published split at the same time (its features and question differ).

**Hypothesis.** At least one of OpenWhistle's three non-signature types (NSW_1, NSW_2, NSW_3) has a pitch contour close to one particular signature type, nearly as close as that signature's own whistles are to each other. The rival says non-signature types are no closer to any signature than signatures are to each other, which the label definitions may build in.

- **Data:** OpenWhistle classification, unbalanced ([S01](../SOURCES.md#s01)), f0 tracks from `f0.csv`. Choose everything on the published `train` split; score on `validation` and `test` pooled ("held-out", sessions never in train).
- **Contour:** frames with f0 confidence at or above a threshold chosen on train from {0.1, 0.3, 0.5}, linearly filled, resampled to 32 points in semitones (12 log2 Hz, absolute pitch kept, since a copy should match pitch too). Fewer than 8 kept frames abstain. The threshold is the one giving the best session-grouped 1-nearest-neighbour accuracy among signature types on train.
- **Distance:** dynamic time warping with a band of 3 points, mean absolute semitone difference along the path. Secondary: the same with each contour's own mean removed (shape only).
- **Nearest signature:** for each non-signature type N, the signature type S* with the smallest median train distance to N.
- **Held-out quantities:** d_NS = median distance between held-out N and held-out S* whistles; d_within = median distance between held-out S* whistles from different sessions; d_between = median distance between held-out S* whistles and held-out whistles of the other signature types. Copy index = (d_between − d_NS) / (d_between − d_within). 95% interval from 2,000 session-bootstrap draws.
- **Supported for N if:** copy index at least 0.5 with its interval lower bound above 0.2, and a 1-nearest-neighbour classifier over signature train whistles assigns at least half of held-out N whistles to S*.
- **Refuted for N if:** copy index at or below 0.1.
- **The hypothesis** is supported if any N is supported, refuted if all three are refuted, inconclusive otherwise.
- **Timing (secondary, exploratory):** for a supported N, the share of N whistles with an S* whistle starting within 10 s, against 1,000 circular time shifts of the N onsets within each session.
- **Limits stated up front:** NSW_2 and NSW_3 have only 8 and 14 held-out whistles. OpenWhistle does not say here how annotators defined the non-signature types; if they were defined as "not a signature", copies of signatures may have been labeled as that signature instead and would be invisible to this test.
