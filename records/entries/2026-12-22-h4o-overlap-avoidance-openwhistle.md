---
date: 2026-12-22
id: NEW-overlap-avoidance
owner: @kirylsol
pr: pending
question: Do OpenWhistle whistle onsets fall strictly inside another labeled whistle less often than a ±5 s onset-jitter null predicts (H4o, replication of H4 on S01)?
result: Test split, 1,253 whistles in 62 sessions: 12.37% of onsets inside another whistle vs a null median of 14.21% (2.5th percentile 12.45%, 1.5th percentile), but only 11 of 20 sessions with 20 or more whistles below their null median (14 needed); ±2 s 0.0th percentile, ±20 s 100th; between signature types 2.36% vs 3.24% (1.5th percentile); train 13.24% vs 16.21% with 60 of 104 sessions below
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification, unbalanced config, revision 1026daf811f1f134d98a977e0cdd1e1129692497, labels.csv only (sha256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa): session name, onset, offset, recording_duration and label_name for all 8,354 labeled whistles, read for whistle spans and onset-jittered within each session; no audio used; no files redistributed
discovery_change: No discovery changed.
next: Repeat on OpenWhistle detections that are not filtered for clean classification, then test between-type overlap against a null that shifts one signature type's whole sequence within a session, keeping each type's own bout timing.
---
Plan committed before scoring: experiments/h4o-overlap-avoidance-openwhistle-plan.md. Test was scored with the planned settings; choices the plan left open were written into the script docstring before its first run. The pooled half of the support rule was met by 0.08 percentage points, the session half was not, and the refutation rule was not met. Six of 20 test sessions sit exactly on their null median because per-session shares are coarse; counting ties as below (exploratory, not the planned rule) would give 17 of 20. Leaving one qualifying test session out moves the pooled percentile between 0.8 and 7.8. As on DCLDE 2011, the direction flips from avoidance at short jitters to excess overlap at ±20 s, which fits bout clustering. Selection of clean clips (rival 1) cannot be ruled out. Details: theories/current/overlap-avoidance.md.
