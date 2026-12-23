---
date: 2026-12-22
id: T02
owner: @Marina-Miranovich
pr: 22
question: Does a signature whistle with at least two same-type onsets in the previous 10 s predict a different signature type starting 0.5-2.0 s after it ends, beyond session/type/local activity and each type's habits (H26)?
result: Held-out validation+test adjusted RD +0.0082 (session-bootstrap 95% CI -0.0210 to +0.0387; day CI -0.0185 to +0.0368; permutation p=0.5875 two-sided) on 1,054 primary-strata opportunities (528 exposed, 526 comparison, 53 outcomes; 104 strata, 69 sessions, 52 days), beside raw within-stratum RD +0.0080, pooled rates 24/531 exposed vs 98/1,074 comparison, placebo (5,10]s -0.0100, same-type -0.0461, and identity gain -0.0529 bits/B opportunity
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv only (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) from the local export outside the repository; train sessions fit the no-exposure baseline and validation+test sessions were scored once; H26 read no audio and redistributed no files
discovery_change: No discovery changed.
next: Run the same frozen repetition exposure on exhaustively detected continuous audio with localized callers or an independent population, with enough primary-strata outcomes for >=80% power at a +0.03 lift
---
Plan commit 426aed5 (locally H25, renumbered H26 before submission because merged PR #21 claimed H25) was committed before inspecting any exposure-outcome relationship; frozen script commit 186b49f preceded scoring. Four later bugfix commits fixed reporting/recount/identity-mask issues without changing the estimator or primary result. The verdict is inconclusive by the pre-registered rules: adjusted RD +0.0082 is below the +0.03 meaningful-effect bar and its session-bootstrap interval covers both zero and +0.03, so solicitation at that size is neither supported nor refuted. Controls: dose non-monotone (mean residuals 0:-0.0032, 1:+0.0034, 2+:-0.0168), no short-lag peak, pre-window +0.0010, B-pool shifts -0.0059/+30s and -0.0008/+60s raw, Neo-Dana exclusion -0.0051, clean-turn +0.0111, leave-one-type-out -0.0209 without Neo to +0.0480 without Luna, exploratory windows/thresholds -0.0022 to +0.0208. Independent plain-loop recount passed; two script runs were identical apart from runtime.
