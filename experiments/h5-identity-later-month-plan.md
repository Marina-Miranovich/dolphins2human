# H5 plan (T01): signature types still tell apart a month later, beyond recording conditions

Written 2026-12-21 before any model was trained on these features.

Data already looked at before this plan (all from S01 OpenWhistle classification, revision 1026daf811, exported 2026-12-21): clip counts by type, split and month; session counts; the table of whistle_type subtypes nested in each type; a dozen metadata rows; that clips are cut exactly to the whistle; the overall f0 confidence distribution. No contour shapes, whistle timing sequences or model scores had been looked at, except that `openwhistle_baseline.py` was run on the published split at the same time (its features and question differ).

**Hypothesis.** A rule fixed on whistles recorded from November 2019 to January 2020 tells the seven OpenWhistle signature types apart in March 2020 sessions almost as well as it does within the earlier period, and well above a model that hears only the low-frequency background of each clip. The rival says that much of any identity score comes from the day, the noise or the hydrophone, which also change over months.

- **Data:** OpenWhistle classification, unbalanced config ([S01](../SOURCES.md#s01)), the seven signature types (SW_Dana, SW_Luna, SW_Nana, SW_Neo, SW_Nikita, SW_Shy, SW_Yosefa). Non-signature types are left out. The published splits are not used here; this test splits by date instead.
- **Split:** fit and choose on sessions dated 2019-11-13 to 2020-01-31 (the session named `13-11-19-1221` counts as 2019-11-13). February 2020 is a secondary test. March 2020 is the primary test, scored once.
- **Unit:** one whistle for the score; one session for uncertainty. Report whistles and sessions per type in each period.
- **Whistle model features:** the f0 track from `f0.csv`, keeping frames with confidence at or above a threshold chosen on the fit period from {0.1, 0.3}, linearly filled over dropped frames, resampled to 20 points in log2 Hz (absolute pitch kept, since a signature includes its pitch), the 19 steps between those points, duration, and min, max and mean f0. Whistles with fewer than 5 kept frames abstain and are counted.
- **Noise-only control:** the mean log power spectrum of each clip between 100 Hz and 3 kHz in 32 bands, plus the clip's overall RMS level in dB. Whistle fundamentals mostly sit above 3 kHz; report the share of kept f0 frames below 3 kHz in the fit period.
- **Models:** for each feature set, choose from logistic regression (C in {0.1, 1, 10}) and gradient boosting (depth 2 and 3, 200 trees) by session-grouped 5-fold cross-validation on the fit period, macro-F1, classes weighted equally. Refit on the whole fit period and score once on February and once on March.
- **Within-period comparison:** the chosen whistle model's session-grouped CV macro-F1 on the fit period. This is the "near in time" score.
- **Score:** macro-F1 over the six signature types with at least 20 March whistles (Dana, Luna, Nana, Neo, Nikita, Yosefa). SW_Shy is scored and reported but left out of the primary average. 95% intervals from 2,000 session-bootstrap draws.
- **Supported if** all three hold: March macro-F1 is at least 0.75 times the within-period CV macro-F1; March whistle minus noise-only macro-F1 is at least 0.15 with the session-bootstrap interval of the difference above 0; leaving out the single March session with the most correct predictions moves March macro-F1 by less than 0.05.
- **Refuted if** March macro-F1 is below 0.5 times the within-period score, or March whistle minus noise-only is below 0.05.
- **Otherwise:** inconclusive.
- **Limits stated up front:** a signature type label says whose signature the whistle is, not who made it, so copying adds label noise. Four months is short. The noise-only band could still carry dolphin sound (for example burst pulses) and so overstate how much is conditions. 57 of 71 days are shared between the published splits, which is why the published splits are not used here.
