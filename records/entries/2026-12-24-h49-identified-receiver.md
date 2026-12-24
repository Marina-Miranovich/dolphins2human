---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 46
question: Does an identified receiver dolphin respond vocally after an identified sender whistles (H49 design + power)?
result: Design preregistered; feasibility audit of S01-S12 found no source with identified sender+receiver localization (S01 types on one hydrophone, S04 Sarasota by-request); simulated power at baseline 0.08, effect +0.05, ICC 0.05, 20 eligible events/session: 80% at 35 sessions/700 eligible sender events, 90% at 40/800; analytic check PASS, two runs deterministic
verdict: inconclusive
sources: S01, S02, S03, S04, S05, S06, S07, S08, S12
source_use: Ledger entries read for feasibility audit only; no audio downloaded, no files redistributed, no biological outcome scored
discovery_change: No discovery changed.
next: Request S04 Sarasota access with the H49 protocol (receiver presence/caller assignment per event) or obtain multi-hydrophone/tagged identified-caller recordings, then run frozen protocol on held-out sessions once
---
Pushed commits: plan `f9ff769`, script+result `582df3e`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
Replace `pr: 46` with the real PR number once opened, then run
python3 -I tools/build_records.py.
