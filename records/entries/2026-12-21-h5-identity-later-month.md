---
date: 2026-12-21
id: T01
owner: @kirylsol
pr: pending
question: Does a signature-type rule fixed on OpenWhistle sessions from Nov 2019 to Jan 2020 still tell the seven types apart in March 2020, beyond a model that hears only the 100 Hz to 3 kHz background?
result: March 2020 six-type macro-F1 0.739 (session bootstrap 0.668 to 0.778) on 769 whistles in 32 sessions, beside 0.710 within-period session-grouped CV (ratio 1.04, needed 0.75) and 0.150 for the noise-only model (difference 0.589, 0.515 to 0.632, needed 0.15); February 0.744 vs 0.176; leaving out the best March session moves it by 0.012; SW_Shy 0 of 5 in March
verdict: supported
sources: S01
source_use: S01 OpenWhistle classification unbalanced config, revision 1026daf811, exported locally: labels.csv metadata, f0.csv pitch tracks and the wav clips of the seven signature types, reduced in memory to f0 contour features and a 100 Hz to 3 kHz mean log spectrum per clip; no files redistributed
discovery_change: No discovery changed.
next: Score the frozen whistle model unchanged on a later year or another recording setup of the same animals, beside a conditions control taken from inside the whistle band (spectrum with the f0 track masked out)
---
Plan commit: experiments/h5-identity-later-month-plan.md, written before scoring. Chosen on the fit period: f0 confidence threshold 0.1, gradient boosting depth 3 (whistle CV 0.710, noise CV 0.186). Abstentions (fewer than 5 kept f0 frames) 93 fit, 31 February, 18 March, counted as wrong. Open choices fixed before scoring are in the script docstring; the March confusion table was added after the first run and is exploratory. Main limit: the labels are expert-assigned signature types, likely from the same contours, so agreement shows stable categories rather than caller identity. Full tables in theories/current/whose-whistle.md.
