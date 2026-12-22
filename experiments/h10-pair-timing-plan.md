# H10 plan (T02): are Neo then Dana and Nana then Yosefa exchanges, two-part whistles, or shared bouts?

Written 2026-12-22, round three ("read the data directly, no trained models"), before this round's timing tables or spectrograms were made.

Data already looked at before this plan: H6 (round two) found that its reply gain on the test split rests on Neo then Dana and Nana then Yosefa within 2 s, using `labels.csv` of S01 OpenWhistle classification, revision 1026daf811. H4o looked at overlaps of all labeled whistles. The gaps between those pairs, their order statistics, their SNR and their spectrograms have not been looked at. Because the pairs were picked from the same recordings, this test is **exploratory** about which pairs; its new part is the null and the direct reading.

**Method rule for the round.** No classifier, embedding or trained model. Allowed: counts, gap histograms, time shifts and shuffles, spectrograms and our own spectral-peak contours, and hand-coded notes.

**Three explanations, decided before looking.**
1. **Exchange:** two animals take turns. B starts after A ends with a gap that varies (not fixed), overlap is uncommon, the reverse order also occurs at some rate, and the A then B count beats a null that keeps each type's own bout timing.
2. **Two-part whistle:** one animal makes a compound whistle that annotators split into two types. Gaps are near zero and tightly fixed (IQR under 0.1 s), the order is almost always A then B, B rarely appears without A just before it, and A and B in a pair have similar SNR.
3. **Shared bouts:** both animals whistle a lot at the same times; a circular time shift of B's whole sequence within the session reproduces the A then B count.

- **Data:** OpenWhistle unbalanced, all 261 sessions in all splits (`labels.csv` onset, offset, session, label, snr_db) and the wav clips for the spectrograms.
- **Pair:** A's labeled whistle followed by a B whistle starting no later than A's end plus 2 s (H6's W), gap = B onset minus A offset (negative means overlap).
- **Null:** for each session, shift every B onset and offset by one common circular offset drawn uniformly over the session's recording duration, keeping A fixed, 2,000 draws. Report the count's percentile. Also the reverse pair (B then A) and two control pairs with similar counts chosen by rule: the other signature types with the closest number of whistles to A and to B.
- **Exchange supported if,** for a pair, the observed A then B count is above the null's 97.5th percentile, the gap IQR is at least 0.2 s, at most a quarter of pairs overlap, and the reverse order also beats its own null median.
- **Two-part whistle supported if** the median absolute gap is under 0.15 s with IQR under 0.1 s, at least 90% of joint occurrences are in A then B order, and the median absolute SNR difference within pairs is below the median for random A and B whistles from the same sessions.
- **Shared bouts supported if** the observed count is at or below the null's 97.5th percentile.
- Any other combination is **inconclusive**, reported as such.
- **Direct reading:** for up to 25 pairs per pair type, place A's and B's spectrograms on one time axis at their real onsets and write one note per pair (does it look like one continuous sound, two sounds, how they relate in pitch); describe what is seen.
- **Limits stated up front:** labels skip many whistles, so a missing label is not silence; a signature type is not a verified caller (the dolphin that owns a signature may not be the one whistling it, for example when a copy is made); SNR depends on distance and orientation, so it is a weak cue.
