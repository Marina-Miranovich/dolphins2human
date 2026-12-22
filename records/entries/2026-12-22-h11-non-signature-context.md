---
date: 2026-12-22
id: NEW-non-signature-context
owner: @kirylsol
pr: TBD
question: Are OpenWhistle's non-signature whistles (NSW_1 to NSW_3) event whistles, concentrated in a minority of sessions and sitting in denser stretches of labeled whistles than signature whistles of the same sessions (H11)?
result: Concentration holds (top 20% of sessions hold 0.768 of 730 NSWs vs null median 0.540, 97.5th 0.568; share variance 0.02082 vs 97.5th 0.01530; both 100th percentile; holds in 3 of 4 labeling-rate quartiles) but density does not (NSW median of other whistles within ±10 s higher in 50 of 133 sessions, 0.376 vs 0.65 needed, sign test p = 0.26); six of seven signature types are concentrated by the same test; NSW_1 repeats its own type (0.72 nearest-neighbor self share vs 0.25 shuffled) and sits next to SW_Dana more than chance (16 vs 7.0)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification, unbalanced config, revision 1026daf811f1f134d98a977e0cdd1e1129692497, labels.csv (sha256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa): label_name, session name, onset and recording_duration of all 8,354 whistles; wav clips of 162 whistles turned into our own STFT spectrograms for contact sheets (PNG figures in assets/figures/h11, credited CC BY 4.0) and 1,411 clips for an exploratory peak track; f0.csv not used; no audio redistributed
discovery_change: No discovery changed.
next: Pre-register on train whether NSW_1 bouts start right after an SW_Dana whistle more than after other signature whistles of the same session (time-shift null keeping each type's bout timing), score once on validation plus test, and ask the OpenWhistle authors how NSW types were defined and whether sessions were annotated end to end.
---
Plan committed before scoring: experiments/h11-non-signature-context-plan.md (in the round-three plan commit 49a53e8). Choices the plan left open (top-20% cut, tie handling in the 65% rule, two-sided sign test, quartile null, nearest-neighbor tie rule, spectrogram settings) were written into the script docstring before the first run. The contact-sheet display was revised once after the first sheets were too noisy and small to read, before any hand code. Unplanned and exploratory: per-type concentration, self-neighbor runs, the 15:45 dip (NSW in 12 of 52 sessions vs 121 of 209), label span per session, and a spectral-peak check run after the hand codes (its first version tracked noise bands and was discarded). No classifier, embedding or trained model was used. Hand codes are one reader's: experiments/h11-nsw-reading.csv. Details: theories/current/non-signature-context.md.
