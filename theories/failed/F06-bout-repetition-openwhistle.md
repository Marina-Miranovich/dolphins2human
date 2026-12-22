# F06 · Nearby renditions of one signature type are not closer than renditions minutes apart

From track [NEW · Bout repetition](../current/bout-repetition.md#replication-on-openwhistle-2026-12-22), part (B) of the OpenWhistle replication. Tested 2026-12-22 on the OpenWhistle unbalanced classification test split ([S01](../../SOURCES.md#s01)). Part (A) of the same plan, all whistles together, was supported and stays on the track page.

## Plan

Written before scoring: [h3o-bout-repetition-openwhistle-plan.md](../../experiments/h3o-bout-repetition-openwhistle-plan.md). Contours from f0 frames at confidence 0.1 or more, 30 points in log frequency; DTW after removing each contour's mean, plus 0.15 times the absolute log duration ratio. For each whistle, near = the next whistle of the same signature type starting 0.1 to 10 s after it ends; far = the mean distance to same-type whistles starting 60 to 300 s later. Per session, the median of near minus far over whistles with both; a session qualifies with at least 10 such whistles and 10 minutes of span. Supported if near is closer in at least 70% of sessions, the session-bootstrap interval of the median of session medians is below zero and the observed value is below the 2.5th percentile of a within-type circular shift null. Refuted if the interval includes zero.

## Score

| Qualifying sessions | Near closer | Median of session medians | Session bootstrap 95% | Shift null (4 sessions) | Candidate repeats |
| ---: | ---: | ---: | --- | --- | ---: |
| 7 | 5 of 7 | -0.025 | -0.030 to +0.003 | observed -0.013 vs null median -0.014; 54% of null at or below | 13 of 218 (6.0%, 5% if near = far) |

The interval includes zero, so the prediction fails by the plan's rule. With far as a median over candidates instead of the mean, which round one showed is biased towards "near closer", the median is -0.004 (-0.016 to +0.005) and near is closer in 4 of 7 sessions. Counterexamples: `Exp_06_Jan_2020_0945am` (+0.025) and `Exp_17_Nov_2019_1545pm` (+0.002). Run: `python3 -I experiments/h3o_bout_repetition_openwhistle.py "$D/S01/classification-unbalanced"`.

## What this does not rule out

The sample is thin: 7 sessions, 218 whistles with both partners, and the interval's upper end is only +0.003. Labels are not exhaustive, so the "next labelled" rendition may not be the next one produced, and a signature type is not a verified caller. Bouts at a finer scale (renditions within one or two seconds), or a closeness that shows in absolute pitch rather than in pitch-free shape, are untested here. Rerun with more sessions (validation and train sessions were not scored) or a different unit, and say so in a new plan.
