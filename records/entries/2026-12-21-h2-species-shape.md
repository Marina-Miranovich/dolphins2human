---
date: 2026-12-21
id: NEW-species-shape
owner: @kirylsol
pr: pending
question: Does pitch-free contour shape tell bottlenose from common dolphins in unseen DCLDE 2011 files and within one 2008 cruise, beyond what absolute frequency and equipment explain?
result: Shape-only balanced accuracy 0.615 (file bootstrap 0.563 to 0.675) on 4,997 evaluation contours in 12 files, beside 0.586 for absolute frequency, 0.607 for all features and a median 0.489 (max 0.592, 0 of 20 at or above) for file-shuffled labels; on CC0808 (400 vs 298 contours, 1 vs 2 files) shape 0.673 beside absolute 0.693 and shuffled max 0.681; below the pre-registered 0.65, above the 0.55 refutation line
verdict: inconclusive
sources: S02
source_use: S02 2011 .ann contours of bottlenose and short- and long-beaked common dolphins from the development and evaluation folders, read with dclde_ann.py and reduced to per-contour shape and frequency features in memory; no files redistributed
discovery_change: No discovery changed.
next: Score the frozen shape model unchanged on new recordings with both species from one cruise and one array, at least three files per species, beside the absolute-frequency model
---
Plan commit: experiments/h2-species-shape-plan.md, written before scoring. Model chosen by file-grouped CV on development (gradient boosting depth 2 for shape). Evaluation scored once. 1,825 evaluation contours under 50 ms abstained. Three of six bottlenose evaluation files sit at chance. Full tables in theories/current/species-shape.md.
