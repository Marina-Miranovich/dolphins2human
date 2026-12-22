---
date: 2026-12-22
id: NEW-signature-anatomy
owner: @kirylsol
pr: TBD
question: Read by eye from our own spectrograms (no model, no dataset pitch track), does each OpenWhistle signature type have one core shape seen in most renditions, with renditions differing mainly in loop count?
result: Of 30 seeded clips per type (210, all five months, at most 3 per session), the core shape was seen (yes or partly) in Dana 30 of 30, Luna 29 of 30, Nana 30 of 30, Neo 28 of 30, Nikita 24 of 26 readable, Yosefa 27 of 29 (6 of 6 types at 80% or more; needs 5), but loop count varied in 0 of 6 types (only Nikita repeats, 4 of 26 clips at 2 or 3 loops; needs 3 types); yes-only shares 0.53 (Luna, Neo) to 0.90 (Dana); Neo and Dana separate by start frequency (median 8.3 vs 16.0 kHz) while Nana and Yosefa share a rising shape and start (6.4 vs 6.7 kHz) and differ only in how high they end (11.8 vs 9.8 kHz)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification (unbalanced) export at revision 1026daf811, labels.csv (sha256 55fd5fe3...) for type, subtype, session, split, duration and snr_db, and 210 wav clips turned into our own STFT spectrograms and spectral-peak contours in memory; f0.csv not used; contact sheets of spectrograms (derived figures, CC BY 4.0, credited) committed under assets/figures/h9, no audio redistributed
discovery_change: No discovery changed.
next: A second reader codes the same 210 clips blind to type from the frozen core descriptions (agreement and blind accuracy, Nana vs Yosefa hardest); read unlabeled audio around Nikita and Shy whistles to see whether the clip cut hides loops
---
Plan commit: 49a53e8 (experiments/h9-signature-anatomy-plan.md), written before any spectrogram was drawn. Exploratory: one reader (an agent) fixed each type's core description after positions 1 to 10 and coded positions 11 to 30 against it (experiments/h9-core-shapes.md); Luna's yes/partly boundary and the loop definition for Nikita and Shy were fixed during coding and are stated there. Shy (not in the verdict) 28 of 29 readable, 3 clips with two loops. The automatic contour was given a per-bin median subtraction after it first tracked the 3 to 5 kHz noise floor; hand codes were written before any automatic number was seen and were not changed. Full tables in theories/current/signature-anatomy.md.
