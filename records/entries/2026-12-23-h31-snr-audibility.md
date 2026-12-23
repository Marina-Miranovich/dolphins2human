---
date: 2026-12-23
id: T02
owner: @Marina-Miranovich
pr: 28
question: Does a high-SNR signature whistle (above its type's train upper tercile cut) predict a different signature type starting 0.5-2.0 s after it ends, beyond session/type/local activity/duration and each type's habits (H31)?
result: Held-out validation+test adjusted RD +0.0032 (session-bootstrap 95% CI -0.0309 to +0.0361; day CI -0.0338 to +0.0382; permutation p=0.8509 two-sided) on 978 primary-strata opportunities (514 high-SNR, 464 low-SNR, 64 outcomes; 126 strata, 71 sessions, 48 days), beside raw within-stratum RD +0.0125, pooled rates 51/607 high vs 59/740 low, placebo (5,10]s -0.0033, any-label placebo +0.0200, first-B SNR 16.50 vs 11.74 dB, same-type +0.0064, and identity gain -0.0328 bits/B opportunity
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv only (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) from the local export outside the repository; train sessions froze within-type SNR tercile cuts and fit the no-SNR baseline, validation+test sessions were scored once; H31 read no audio and redistributed no files
discovery_change: No discovery changed.
next: Run the same frozen SNR-tercile exposure on exhaustively detected continuous audio with localized callers, where detection completeness does not depend on clip clarity, with enough primary-strata outcomes for >=80% power at a +0.03 lift
---
Plan commit 200c32e was committed before inspecting any exposure-outcome relationship; frozen script commit b57690d preceded scoring. The verdict is inconclusive by the pre-registered rules: adjusted RD +0.0032 with a session-bootstrap interval covering both zero and +0.03, so a >=+0.03 audibility lift is neither supported nor refuted. Validation-only -0.0231 vs test-only +0.0302. Controls: dose non-monotone (residual means low -0.0005, middle -0.0146, high -0.0040), continuous slope +0.0054 per +10 dB, no short-lag peak, pre-window +0.0019, B-pool shifts +0.0121/+30s and +0.0041/+60s raw, clean-turn -0.0088, leave-one-type-out -0.0192 without Luna to +0.0160 without Neo, exploratory thresholds/windows -0.0129 to +0.0205. Annotation-bias probes stay live: any-label placebo adjusted RD +0.0200 and neighbour-label SNR clustering (first B 16.50 vs 11.74 dB; placebo 16.80 vs 10.98 dB), though local labeled-density (+0.0028) and session-median-SNR (+0.0032) baselines do not move the estimate. Independent plain-loop recount passed; two script runs were identical apart from runtime.
