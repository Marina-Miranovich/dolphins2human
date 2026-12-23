---
date: 2026-12-23
id: T02
owner: @Marina-Miranovich
pr: 30
question: Does a bout-opening signature whistle (no labeled signature onset in the prior 60 s, onset >=60 s) predict a different signature type starting 0.5-2.0 s after it ends, beyond session/type/duration/SNR/longer-run activity (H33)?
result: Held-out validation+test adjusted RD -0.0116 (session-bootstrap 95% CI -0.0506 to +0.0301; day CI -0.0515 to +0.0323; permutation p=0.5638 two-sided) on 555 primary-strata opportunities (243 bout-opening, 312 mid-bout, 26 outcomes; 126 strata, 73 sessions, 50 days), beside raw within-stratum RD -0.0150, pooled rates 29/447 bout-opening vs 24/375 mid-bout, dose residuals +0.0086/-0.0106/-0.0236/-0.0308 by prior-gap band, placebo (5,10]s +0.0123, any-label placebo +0.0214, same-type +0.0311 (cross-minus-same -0.0427), annotation-restart split -0.0122 any-label gap vs +0.0095 with non-signature label in prior 60 s, and identity gain +0.0044 bits/B opportunity
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv only (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) from the local export outside the repository; train sessions fit the no-prior-gap baseline, validation+test sessions were scored once; H33 read no audio and redistributed no files
discovery_change: No discovery changed.
next: Run the same frozen prior-gap exposure on exhaustively detected continuous audio with localized callers, where a 60 s gap is verified quiet, powered >=80% at +0.03, with same-type repetition contrast pre-registered alongside cross-type onset
---
Pushed commits: plan `7e0025b`, script+result `e6b9278`, record entry `e8f7bc6`. The branch was snapshot-pushed, so the original local commits are not in the pushed history and the plan and evidence commits landed seconds apart; plan-before-scoring order therefore can't be verified from the pushed history. Verdict inconclusive by pre-registered rules: adjusted RD -0.0116 leans against contact-call initiation and dose runs the wrong way, but the session CI upper bound +0.0301 just covers the +0.03 meaningful-effect bar, so a >=+3-point initiation lift is neither supported nor quite refuted. Same-type rise +0.0311 (cross-minus-same -0.0427) suggests the opener repeats itself; latency peak is at (2,4]s +0.0352, not short lag; validation -0.0470 vs test +0.0296 disagree; leave-one-session/day/type ranges stay negative; pair exclusions -0.0079 to +0.0045; density/phase/subtype/matching sensitivities -0.0251 to -0.0094. Recount passed; two runs identical apart from runtime.
