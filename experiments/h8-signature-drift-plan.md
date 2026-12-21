# H8 plan (NEW): a dolphin's signature contour drifts over months

Written 2026-12-21 before any contour was compared across sessions.

Data already looked at before this plan (all from S01 OpenWhistle classification, revision 1026daf811, exported 2026-12-21): clip counts by type, split and month; session counts; the table of whistle_type subtypes nested in each type; a dozen metadata rows; that clips are cut exactly to the whistle; the overall f0 confidence distribution. No contour shapes, whistle timing sequences or model scores had been looked at, except that `openwhistle_baseline.py` was run on the published split at the same time (its features and question differ).

**Hypothesis.** Between November 2019 and March 2020, each dolphin's signature whistle changes gradually: sessions further apart in days have less similar contours of the same signature subtype than sessions close in days. The rival says a signature is fixed over months and any change tracks recording conditions or the mix of subtypes.

- **Data:** OpenWhistle classification, unbalanced ([S01](../SOURCES.md#s01)), f0 tracks from `f0.csv`, session dates from `name` (`13-11-19-1221` is 2019-11-13). All splits are used, because this is a test against a permutation null, not a held-out prediction; the contour settings are chosen on `train` only.
- **Contour:** as in H7: confidence threshold chosen on train from {0.1, 0.3, 0.5} by session-grouped 1-nearest-neighbour accuracy among signature types, linear fill, 32 points in semitones, absolute pitch kept; fewer than 8 kept frames abstain.
- **Unit:** a session. For each signature type, take its dominant subtype (`whistle_type`, the one with the most whistles) and, in each session with at least 3 such whistles, the point-wise median contour.
- **Distance:** DTW (band 3 points) between session median contours, mean absolute semitone difference. Pairs from the same day are left out, so day conditions cannot make near pairs similar.
- **Statistic:** Spearman correlation between the day gap and the distance over all session pairs of a type.
- **Null:** permute session dates among that type's qualifying sessions, 2,000 times; one-sided p is the share of permutations with a correlation at least as large.
- **Types tested:** the six with enough sessions: Luna, Neo, Nikita, Nana, Yosefa, Dana (SW_Shy reported if it has at least 5 qualifying sessions).
- **Supported if:** the correlation is positive with p below 0.05 in at least 4 of the 6 types.
- **Refuted if:** at most 1 of the 6 types has a positive correlation with p below 0.05 and the median correlation across types is at most 0.05.
- **Otherwise:** inconclusive.
- **Condition check:** repeat with the session median `snr_db` difference in place of contour distance; if SNR difference also grows with the day gap, report that drift in conditions could explain the result. Also report the analysis pooled over all subtypes as a secondary.
- **Limits stated up front:** four months may be too short for drift; f0 extraction quality varies with noise; a session median hides which dolphin produced each whistle.
