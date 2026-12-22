---
date: 2026-12-22
id: NEW-bout-repetition
owner: @kirylsol
pr: pending
question: On OpenWhistle's 50 to 60 minute sessions, is a whistle closer in pitch-free contour shape to the next labelled whistle (0.1 to 10 s after it ends) than to whistles 60 to 300 s later, (A) among all whistles and (B) within one signature type?
result: (A) supported: near closer in 17 of 18 qualifying test sessions (plan needs 70%), median of session medians -0.046 (session bootstrap 95% -0.070 to -0.034) vs shift-null 2.5th percentile -0.037 (null median -0.022, 0.1% of null at or below), 53 of 453 near pairs candidate repeats (11.7% vs 5%); (B) refuted: 5 of 7 sessions, -0.025 (-0.030 to +0.003, includes zero) vs null 2.5th percentile -0.033 over 4 sessions (54% of null at or below), 13 of 218 candidate repeats (6.0%); in A the near partner shares the whistle's label in 75% of pairs vs 42% of far candidates (exploratory)
verdict: supported
sources: S01
source_use: S01 OpenWhistle unbalanced classification revision 1026daf811 (labels.csv and f0.csv from openwhistle_export.py, checksums checked); test split only, 1,253 whistles in 62 sessions, f0 frames at confidence 0.1 or more resampled to 30 log-frequency points and compared by DTW within sessions using session names, onsets, offsets and labels; no files redistributed
discovery_change: No discovery changed.
next: Within each signature type, compare near renditions against a shuffle inside 60-second blocks of the same session, with far as a median, on validation and train sessions; if near still does not beat that control, the bout pattern in (A) is who is whistling rather than repetition
---
Plan commit: eebd249 (experiments/h3o-bout-repetition-openwhistle-plan.md), written before scoring. Failed theory page: theories/failed/F06-bout-repetition-openwhistle.md (part B).

Reused from round one unchanged: `dtw_batch`, `allowed_shifts` and the duration weight 0.15. Fourteen open choices are printed by the script and listed before scoring; the main ones are dropping abstaining whistles before pairing, B on `SW_` types only with sessions as the unit, and round one's rotation null (3 of 7 B sessions allow no 60 s rotation and are left out of the null).

Sensitivity, not in the verdicts: with far as a median over candidates (the plan's mean favours "near closer"), A gives -0.024 (-0.059 to -0.017) and B -0.004 (-0.016 to +0.005). The first run shared one seed stream across null, bootstrap and extras; splitting the streams moved only the null and bootstrap digits (B null share 0.56 to 0.54), not the verdicts.
