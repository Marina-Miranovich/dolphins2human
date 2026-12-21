---
date: 2026-12-21
id: NEW-overlap-avoidance
owner: @kirylsol
pr: pending
question: Do wild bottlenose whistle onsets fall inside another whistle's time span less often than a ±5 s onset-jitter null predicts (H4, precursor to T02)?
result: Evaluation bottlenose, 2,133 whistles in 6 files after clean-up: 66.39% of onsets inside another whistle vs a null median of 66.48% (2.5th percentile 65.03%, 44th percentile), 2 of 6 files below their null median; ±2 s jitter 4.5th percentile, ±20 s 86th; dense stretches show excess overlap (77.4% vs 75.2%); 2025 re-annotation moved development from the 95th to the 4th percentile
verdict: inconclusive
sources: S02
source_use: S02 DCLDE 2011 bottlenose and common dolphin .ann contours (2011 development and evaluation folders, and the 2025 revised annotations for the development bottlenose files), read for contour start and end times and frequencies, merged for harmonics and fragments, and onset-jittered; checksums matched the downloaded SHA-256 manifests; no files redistributed
discovery_change: No discovery changed.
next: Test overlap between different labelled or localized callers against a null that time-shifts one caller's whole sequence, keeping each caller's own bout timing.
---
Plan committed before scoring: experiments/h4-overlap-avoidance-plan.md. Evaluation was scored once with the planned settings. Clean-up removed 1,512 harmonic and 330 fragment contours of 3,975 on evaluation (981 and 156 of 3,208 on development). Neither the support rule nor the refutation rule was met; the refutation rule missed by 0.09 percentage points at ±5 s and was met at ±20 s. Implementation choices not fixed in the plan (file bounds from the annotated span, the harmonic grid, fragment pairing, the density threshold) and exploratory additions (overlapping-fragment sensitivity, leave-one-file-out, new versus retained 2025 whistles, common dolphins) are listed in experiments/README.md. Common dolphins, reported only as a comparison, overlap more than the null (56.0% vs 49.6%). Details: theories/current/overlap-avoidance.md.
