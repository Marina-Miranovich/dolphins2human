---
date: 2026-12-22
id: T02
owner: @Marina-Miranovich
pr: 20
question: Does H15's 3.0-semitone ending drop predict a different signature type starting 0.5-2.0 s after the whistle ends, beyond type/session/local activity and each type's habits (H24)?
result: Held-out validation+test adjusted RD -0.0034 (session-bootstrap 95% CI -0.0244 to +0.0187; day CI -0.0236 to +0.0190; permutation p=0.7755) on 1,635 primary-strata opportunities (941 drop, 694 non-drop; 86 sessions, 55 days), beside raw within-stratum RD +0.0046, placebo (5,10]s +0.0010, same-type +0.0031, and identity gain -0.0650 bits/B opportunity
verdict: failed
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811, labels.csv (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) and f0.csv (SHA-256 0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb) from the local export outside the repository; train sessions fit the no-drop baseline and validation+test sessions were scored once; H24 read no audio and redistributed no files
discovery_change: No discovery changed.
next: Run the same frozen drop feature on exhaustively detected continuous audio with localized callers or an independent population, without clean-clip selection or the 0.400 s label dead-time
---
The plan was committed before downloading the export for this test or inspecting any drop-outcome relationship; it was drafted locally as H22 and renumbered to H24 before submission because open PRs #18 and #19 claimed H22 and H23, with no design change. The failure is the pre-registered meaningful-effect rule: adjusted RD <= 0 and the session-bootstrap upper bound (+0.0187) is below +0.03, ruling out a turn-yielding lift of at least 3 percentage points on these labels; it is not a significant negative bout-termination effect. Controls: latency bins all near zero, pre-window +0.0135, placebo rise +0.0129, local B-pool shifts +0.0080/+30s and -0.0058/+60s raw, pair exclusions -0.0060 to -0.0092, clean-turn +0.0058, exploratory thresholds/confidence -0.0134 to +0.0081. Independent plain-loop recount passed; two script runs were identical apart from runtime.
