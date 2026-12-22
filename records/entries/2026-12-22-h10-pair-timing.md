---
date: 2026-12-22
id: T02
owner: @kirylsol
pr: TBD
question: Are H6's Neo then Dana and Nana then Yosefa pairs (within 2 s) exchanges, two-part whistles or shared bouts, judged from label timing, a circular time-shift null and direct spectrogram reading with no trained model (H10)?
result: All 261 sessions; Neo then Dana 74 pairs vs shift-null median 3 (97.5th 9), gap median +1.13 s (IQR 0.665), 2.7% overlap, reverse 47 vs null median 3, 3 of 74 gaps under 0.5 s, 25 of 25 read pairs two distinct whistles; Nana then Yosefa 70 vs null median 1 (97.5th 9), gap median +0.26 s (IQR 0.752), 30.0% overlap, reverse 34 vs 1, 6 of 7 overlapping read pairs one contour carrying both labels; 33 of 42 ordered signature pairs beat the same null (26 of 42 against a 5 to 60 s shift)
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification (unbalanced) revision 1026daf811, labels.csv (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) session, onset, offset, recording_duration, label and snr_db for all 8,354 whistles; wav clips of 50 sampled pairs turned into our own STFT spectrograms; f0.csv not used; PNG figures derived from the clips are published under CC BY 4.0 with credit; no audio or source files redistributed
discovery_change: No discovery changed.
next: Test the Neo then Dana spacing (about 1 s, nothing under 0.5 s) on OpenWhistle sessions not used here with a hand-built, non-learned contour template, and ask the stewards who Dana and Shy are and whether overlapping boxes of two types mark one sound or two.
---
By the plan's rules, Neo then Dana is **exchange** (count above the null 97.5th, gap IQR at least 0.2 s, at most a quarter overlapping, reverse above its null median) and Nana then Yosefa is **inconclusive** (overlap share 0.300 above 0.25); shared bouts and two-part whistle are rejected for both. The entry's verdict is inconclusive because the two pairs split and because the exchange rule is a timing pattern among signature labels: the circular null is weak (33 of 42 ordered pairs beat it), and the reading shows Dana could be a second whistle type of one animal as well as a second animal. Exploratory: the pairs were chosen by H6 on the same recordings. Plan commit: 49a53e8 (experiments/h10-pair-timing-plan.md). Choices the plan left open are listed in experiments/README-h10.md. Per-pair notes: experiments/h10-pair-reading.csv. Details and figures: theories/current/whistle-replies.md, section "Round three".
