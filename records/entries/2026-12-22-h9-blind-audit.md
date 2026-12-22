---
date: 2026-12-22
id: NEW-signature-anatomy
owner: @kirylsol
pr: draft
question: Using only the frozen prose descriptions in experiments/h9-core-shapes.md and blind shuffled spectrograms (B001..B210, seed 20261223), can an independent second reader recognize OpenWhistle signature types blind to labels and agree with Reader 1?
result: Blind 7-way accuracy 160 of 210 (76.2%, clip 95% CI 70.5 to 81.4%, session 95% CI 70.8 to 81.2%, macro-F1 0.764 vs 14.3% chance and 23.8% duration-only LOSO baseline); 6 of 6 main types >= 50% recall (range 66.7 to 90.0%, Shy 70.0%); pos 1-10 74.3% vs pos 11-30 77.1%; Neo vs Dana 0 of 60 mutual swaps vs Nana vs Yosefa 13 of 60 (21.7%: 8 Nana->Yosefa, 5 Yosefa->Nana); accuracy 88.3% on Reader 1 yes clips vs 56.9% on partly and 12.5% on no; inter-rater readability agreement 97.6% (205/210), true-type strict yes 84.3% (kappa 0.646), loop-count exact agreement 97.5% (153/157; 1 vs >=2 kappa 0.814)
verdict: supported
sources: S01
source_use: S01 OpenWhistle classification (unbalanced) export at revision 1026daf811, labels.csv (sha256 55fd5fe3...) and 210 wav clips rendered outside the repo as blind STFT spectrograms (B001..B210, no labels or sessions shown); f0.csv not used; frozen blind codes committed in experiments/h9-blind-reading.csv (CC BY 4.0, credited), no audio or raw data redistributed
discovery_change: No discovery changed.
next: Code a fresh seeded sample of held-out sessions (or another recording setup) blind from experiments/h9-core-shapes.md, and inspect unlabeled long recordings around Nikita and Shy whistles for loop repeats
---
Plan commit: a46685d (experiments/h9-blind-audit-plan.md), written before opening any blind sheet. Frozen blind codes commit: adcfdb9 (experiments/h9-blind-reading.csv), locked before unblinding and verified unchanged afterward (git diff adcfdb9 empty). Scoring script experiments/h9_blind_audit.py deterministically reconstructs the B001..B210 shuffle from labels.csv via h9_signature_anatomy.draw_sample (seed 20261222) and permutation seed 20261223. Full tables, confusion matrix, and counterexamples in theories/current/signature-anatomy.md.
