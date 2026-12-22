---
date: 2026-12-22
id: NEW-non-signature-context
owner: @kirylsol
pr: draft
question: Do NSW_1 bouts start right after an SW_Dana whistle more often than after other signature whistles of the same session, beyond circular and local within-session time-shift nulls (H13)?
result: On 116 held-out validation+test sessions (18 with both NSW_1 and SW_Dana, 46 NSW_1 bouts at frozen G = 5 s, W = 2 s), only 2 NSW_1 bouts start after SW_Dana vs E_circ 0.11 (circular 97.5th = 1.0, 99.4th pct; passes C1) and local shift mean 0.35 (local 97.5th = 2.0, 95.5th pct; fails C2); excess rate over pooled other 6 signature types in the same 18 sessions is +3.37 per 100 whistles (95% session bootstrap CI -0.95 to +8.43; fails C3); 1 of 2 hits is an 83%-overlapping box (-0.485 s), validation has 0 hits, 16 of 18 sessions have 0 hits, and reverse NSW_1 -> SW_Dana occurs 5 times (100th pct circular and local; forward share 0.286)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification, unbalanced config, revision 1026daf811f1f134d98a977e0cdd1e1129692497, labels.csv (sha256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa): split, label_name, session name, onset, offset, recording_duration, index and snr_db of all 8,354 whistles (5,848 train for freezing G and W; 2,506 validation+test pooled scored once); f0.csv and wav audio not used; no data redistributed
discovery_change: No discovery changed.
next: Inspect spectrograms of the paired NSW_1 <-> SW_Dana events (especially the 5 held-out reverse pairs and the 83%-overlapping forward pair) to check for split or double-labeled downsweeps, ask the OpenWhistle authors how NSW_1 was separated from SW_Dana and whether sessions were annotated exhaustively, and test any timing lead on an independent exhaustively annotated dataset.
---
Plan committed before inspecting validation or test: experiments/h13-nsw1-after-dana-plan.md (commit a6a82ea). Frozen script committed before scoring validation+test pooled: experiments/h13_nsw1_after_dana.py (commit 901d7d6). Only train (145 sessions) was inspected to fix G = 5.0 s and W = 2.0 s; held-out validation+test (116 sessions) was scored once (verified bitwise deterministic across two runs). Across all 39 held-out NSW_1 sessions, SW_Luna (12 vs 1.08, R_circ 7.92, 100th circular, 99.7th local) and SW_Nikita (3 vs 0.29, R_circ 4.45) exceed SW_Dana on R_circ. Leave-one-session-out drops SW_Dana to 1 hit (below both 97.5th percentiles). No classifier, embedding, trained model, audio, or f0.csv was used. Details: theories/current/non-signature-context.md.
