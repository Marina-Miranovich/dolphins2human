---
date: 2026-12-23
id: T02
owner: @Marina-Miranovich
pr: 29
question: Does a long signature whistle (above its type's train upper duration tercile) predict a different signature type starting 0.5-2.0 s after it ends, beyond session/type/local activity/SNR/repetition and each type's habits (H32)?
result: Held-out validation+test adjusted RD +0.0259 (session-bootstrap 95% CI +0.0011 to +0.0507; day CI +0.0035 to +0.0497; permutation p=0.0865 two-sided) on 1,046 primary-strata opportunities (512 long, 534 short, 64 outcomes; 142 strata, 73 sessions, 48 days), beside raw within-stratum RD +0.0361, pooled rates 69/681 long vs 37/717 short, monotone dose residuals -0.0251/-0.0048/+0.0121, placebo (5,10]s -0.0018, any-label placebo +0.0561, same-type +0.0344 (cross-minus-same -0.0085), subtype-adjusted +0.0146, and identity gain -0.0983 bits/B opportunity
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv only (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) from the local export outside the repository; train sessions froze within-type duration tercile cuts and fit the no-duration baseline, validation+test sessions were scored once; H32 read no audio and redistributed no files
discovery_change: No discovery changed.
next: Run the same frozen duration-tercile exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03, with cross-minus-same > 0 pre-registered as a support condition
---
Pushed commits: plan `7be4183`, script+bugfix+result `acd5f57`, record entry `ec4a744`. The branch was snapshot-pushed, so the original local commits are not in the pushed history and the plan and evidence commits landed seconds apart; plan-before-scoring order therefore can't be verified from the pushed history. One post-scoring bugfix fixed an overlap scan the independent recount caught (one train Neo opportunity; primary estimate unchanged). Verdict inconclusive by pre-registered rules: adjusted RD +0.0259 is below the +0.03 meaningful-effect bar and its interval covers +0.03, so effort at that size is neither supported nor refuted, despite monotone dose, sign agreement validation +0.0342/test +0.0175, and positive leave-one-session/day/type ranges. Blocking rivals: same-type rise +0.0344 (cross-minus-same -0.0085), latency peak at (2,4]s +0.0318 rather than short lag, any-label placebo +0.0561, subtype adjustment +0.0146. Pair exclusions +0.0096 to +0.0255, clean-turn +0.0211, B-pool shifts +0.0089/-0.0022 raw vs real +0.0361, exploratory +0.0084 to +0.0512. Recount passed; two runs identical apart from runtime.
