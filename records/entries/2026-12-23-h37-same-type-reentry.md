---
date: 2026-12-23
id: T02
owner: @Marina-Miranovich
pr: 34
question: Does a same-type re-entry signature whistle (previous same-type labeled onset >=60 s earlier, another type labeled in the prior 60 s) predict a different signature type starting 0.5-2.0 s after it ends, beyond session/type/duration/SNR/recent other-type activity (H37)?
result: Held-out validation+test adjusted RD -0.0105 (session-bootstrap 95% CI -0.0931 to +0.0723; day CI -0.0939 to +0.0721; permutation p=0.8350 two-sided) on 148 primary-strata opportunities (58 re-entry, 90 recent-same, 16 outcomes; 40 strata, 27 sessions, 24 days), beside raw within-stratum RD +0.0016, pooled rates 17/149 re-entry vs 19/164 recent-same, dose residuals -0.0097/-0.0291/+0.0115/-0.0289 by same-type-gap band, placebo (5,10]s +0.0379, any-label placebo +0.0302, same-type +0.0274 (cross-minus-same -0.0379), and identity gain -0.0828 bits/B opportunity; preregistered abstention rule triggered (27 strata sessions, 58 exposed, 16 outcomes)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv only (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) from the local export outside the repository; train sessions fit the no-same-type-gap baseline, validation+test sessions were scored once; H37 read no audio and redistributed no files
discovery_change: No discovery changed.
next: Run the same frozen same-type-gap exposure on exhaustively detected continuous audio with localized callers, where a same-type absence is verified rather than missing labels, powered >=80% at +0.03, or pool independent sessions/populations until primary strata clear the abstention minima with margin
---
Pushed commits: plan `7f98551`, script+result `e557ae0`, record entry this commit. The branch was snapshot-pushed, so the original local commits are not in the pushed history and the plan and evidence commits landed seconds apart; plan-before-scoring order therefore can't be verified from the pushed history. Verdict inconclusive by pre-registered rules: the abstention rule triggered (primary strata 148 opportunities, 58 exposed, 16 outcomes, 27 sessions), and adjusted RD -0.0105 with session CI [-0.0931,+0.0723] neither supports nor refutes a >=+3-point re-entry lift. Dose runs against re-entry (residuals -0.0097/-0.0291/+0.0115/-0.0289), placebo +0.0379 and any-label placebo +0.0302 exceed the primary, same-type rise +0.0274 (cross-minus-same -0.0379), validation +0.0195 vs test -0.0449 disagree, density/phase/subtype/matching sensitivities -0.0782 to -0.0106, planted calibration only 42% of true +0.03 worlds clear the +0.03 bar. Recount passed; two runs identical apart from runtime.
