---
date: 2026-12-21
id: NEW-bout-repetition
owner: @kirylsol
pr: pending
question: Is a wild bottlenose whistle closer in pitch-free contour shape to the next whistle (0.1 to 10 s after it ends) than to a whistle 60 to 300 s later in the same file, beyond a within-file circular shift null?
result: Planned test abstained: 0 of 6 bottlenose and 0 of 6 common dolphin evaluation files reach the 10-minute span rule (all 1.7 to 2.7 min); the one qualifying development file gave near 0.185 vs far 0.186 (median difference -0.003, shift-null percentile 1.00). Deviation without the span rule: near closer in 4 of 6 bottlenose evaluation files (plan needs 70%), median difference -0.012 (bootstrap 95% -0.040 to 0.012), shift null not computable, 85 candidate repeats among 1,242 near pairs (6.8% vs 5% expected); common dolphins 4 of 6, -0.021 (-0.031 to 0.020)
verdict: inconclusive
sources: S02
source_use: S02 2011 .ann contours from development/bottlenose, development/common and the four evaluation folders (39 files, checked against the SHA-256 manifest), resampled to 30 log-frequency points per contour and compared by DTW within files; no files redistributed
discovery_change: No discovery changed.
next: Score the frozen script on bottlenose recordings annotated without gaps for 10 minutes or more, adding a control that shuffles shapes within 60-second blocks, so that bouts and slow drift give different predictions
---
Plan commit: af78596 (experiments/h3-bout-repetition-plan.md), written before scoring. Duration weight 0.15 fixed on development bottlenose by scale matching, not by the near-versus-far outcome.

Deviations, all labelled in the script output and on the track page: (A) span rule dropped; (B) span rule dropped with far = 30 to 120 s and shifts of at least 30 s. Neither meets the plan's criteria on evaluation, and the verdict does not rest on them.

Failed first version: far distance as the mean over every far candidate. Right-skewed distances bias that version towards "near closer" (6 of 6 bottlenose evaluation files, median -0.026). Replaced by one far whistle drawn per whistle with a fixed seed, as the plan's wording says; far as the median over candidates gives 5 of 6 (median -0.014).

The planned circular-shift null keeps neighbouring shapes together, so it does not separate bouts from slow drift. Track page: theories/current/bout-repetition.md.
