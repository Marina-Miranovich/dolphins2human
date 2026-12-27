---
date: 2026-12-25
id: T02
owner: @Marina-Miranovich
pr: 51
question: Does a pitch-stable signature whistle (within-whistle f0 IQR at/below its type's train lower tercile) predict a different signature type starting 0.5-2.0 s after it ends, beyond session/type/FM extent/duration/SNR/local activity (H53)?
result: Held-out validation+test adjusted RD +0.0221 (session-bootstrap 95% CI -0.0024 to +0.0462; day CI -0.0027 to +0.0470; permutation p=0.2073 two-sided, 0.1021 one-sided) on 886 primary-strata opportunities (438 stable, 448 variable, 62 outcomes; 111 strata, 65 sessions, 48 days), beside raw within-stratum RD -0.0085, pooled rates 46/663 stable vs 53/563 variable, dose residuals +0.0008/-0.0180/-0.0181 by IQR tercile, placebo (5,10]s +0.0072, any-label placebo -0.0187, same-type +0.0735 (cross-minus-same -0.0515), FM-extent/duration/SNR-matched RD -0.0351, baseline-without-FM-extent RD +0.0057, and identity gain -0.0899 bits/B opportunity
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) and f0.csv (SHA-256 0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb) from the local export outside the repository; train sessions fit IQR tercile cuts and the no-IQR baseline (FM extent included), validation+test sessions were scored once; H53 read no audio and redistributed no files
discovery_change: No discovery changed.
next: Run the same frozen IQR-tercile exposure on exhaustively detected continuous audio with localized callers and independently traced contours, powered >=80% at +0.03, with the FM-extent-matched contrast and same-type outcome pre-registered alongside cross-type onset
---
Pushed commits: plan `4a592d6`, script+result `0eb6e38`, record entry this commit. The branch was snapshot-pushed, so original local commits are not in the pushed history and plan-before-scoring order can't be verified from it.
Verdict inconclusive by preregistered rules: adjusted RD +0.0221 below the +0.03 bar with CI covering zero, so a >=+3-point stable-signal lift is neither supported nor refuted. The positive adjusted sign is model-dependent: raw RD -0.0085, pooled rates reversed (46/663 vs 53/563), equal-day RD -0.0072, baseline without FM extent +0.0057, FM-extent/duration/SNR-matched strata -0.0351, and same-type onsets rise far more after stable A (+0.0735, cross-minus-same -0.0515). Favouring a real reading: any-label placebo -0.0187 and pre-window -0.0162 show no annotation-density elevation, validation/test agree (+0.0213/+0.0228), dose residuals order stable above middle/variable, continuous slope -0.0034 per +1 st IQR. Independent plain-loop recount (own f0 IQR, all earlier boxes) passed; two runs identical apart from runtime.
