---
date: 2026-12-26
id: T-62
owner: @kirylsol
pr: 62
question: Do male sounds improve prediction of one female's movement intensity over the next two seconds beyond her current motion?
result: 127 forecasts, two same-day encounters. Equal-encounter MAE 0.06950 g with motion versus 0.08971 g adding sound (+29.1% error). Carry-forward 0.06390 g. Sound lost on average in both directions. 1,328/1,560 sound alignments matched or beat the observed error.
verdict: failed
sources: S15
source_use: Casoli et al. case 1 v3 workbook and dictionary. Aligned processed male-group sound and female motion within each encounter. No source rows redistributed.
discovery_change: No discovery changed. This exploratory failure applies to a specific forecast on one animal and day.
next: Repeat with multiple independently observed days and receivers, unknown sound coverage flagged, causal filtering and shared-event controls.
---
Plan 0622c5d preceded scoring. [Result and counterexamples](../../theories/failed/F62-two-second-movement.md).
