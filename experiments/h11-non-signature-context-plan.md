# H11 plan (T03): when and where the non-signature whistles happen

Written 2026-12-22, round three ("read the data directly, no trained models"), before this round's session or neighbor tables or spectrograms were made.

Data already looked at before this plan: H7 (round two) compared NSW contours with signature contours from the dataset's f0 tracks (NSW_1 closest to Dana, inconclusive); H4o and H6 looked at timing of all labeled whistles. The distribution of NSW whistles across sessions, times of day and neighbors has not been tabulated, and no NSW spectrogram has been looked at by eye.

**Method rule for the round.** No classifier, embedding or trained model. Allowed: counts, tables, permutations, spectrograms, our own spectral-peak contours and hand-coded categories.

**Hypothesis.** Non-signature whistles (NSW_1, NSW_2, NSW_3) are event whistles: they are concentrated in a minority of sessions and, within a session, they sit in dense stretches with many other labeled whistles of several types, more than signature whistles of the same sessions do.

**Rivals.** (a) Annotation coverage: NSWs appear where annotators labeled more of everything; (b) NSWs are spread like signature whistles and carry no timing pattern.

- **Data:** OpenWhistle unbalanced, all 261 sessions (`labels.csv`), plus wav clips for spectrograms. Session date and start time are read from the session name (for example `Exp_11_Dec_2019_1145am`).
- **(1) Concentration across sessions.** Statistic: the share of all NSWs that fall in the top 20% of sessions ranked by NSW count, and the variance of the per-session NSW share. Null: keep each session's total of labeled whistles and shuffle the NSW / SW labels across all whistles in the dataset, 2,000 times. Concentrated if both statistics are above the null's 97.5th percentile.
- **(2) Local density.** For each whistle, the number of other labeled whistles starting within ±10 s, and the number of distinct types among them. Compare NSW with SW whistles in the same sessions (only sessions with at least one of each), per session medians, sign test over sessions. Dense if NSW is higher in at least 65% of such sessions and the sign test gives p below 0.05.
- **Coverage check (rival a):** report whether sessions with NSWs have more labeled whistles per minute than sessions without, and repeat (1) inside quartiles of labeled whistles per minute.
- **Supported if** (1) and (2) both hold and (1) still holds within at least 3 of the 4 coverage quartiles.
- **Refuted if** neither (1) nor (2) holds.
- **Otherwise:** inconclusive.
- **Described, not in the verdict:** NSW share by time of day and by month; which signature types are the nearest labeled neighbors of each NSW type compared with a shuffle of types within session; contact sheets of NSW_1, NSW_2, NSW_3 spectrograms with a short description of each type's shape and how variable it is, read by eye before automatic measures.
- **Limits stated up front:** labels skip many whistles; a missing label is not silence; who made an NSW is unknown; time of day comes from the session name, which is the recording start.
