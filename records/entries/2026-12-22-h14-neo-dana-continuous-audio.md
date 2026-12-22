---
date: 2026-12-22
id: T02
owner: @somemorrow
pr: pending
question: Does Neo's whistle still predict Dana's, in that order, in continuous OpenWhistle audio, both from 2021 to 2024 and in unlabeled stretches of 2019 and 2020 (H14)?
result: 2021 to 2024 untestable, 3 Dana detections in 3,072 segments (11.3 h), all false by eye; 2019 to 2020 (2,340 unused segments, 6.4 h, same months as the labels), 44 of 576 Neo whistles were followed by Dana within 2 s against a type-shuffle median of 34 (97.5th 39; other types 10 of 2,344), but Dana came 44 times after and 37 times before Neo, log ratio +0.17 (95% −0.09 to +0.50), so closeness holds and order is not shown
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification (unbalanced) revision 1026daf811, audio and labels of 8,354 clips (training clips as contour templates, validation and test clips to check the detector); OpenWhistle Pretraining revision 54c553f649, audio, times, year and hydrophone of all 3,370 validation-split segments and the 2,340 train-split segments of 2019 and 2020, turned into our own ridge maps; one PNG of 63 derived spectrograms published under CC BY 4.0 with credit; no audio or source files redistributed
discovery_change: No discovery changed.
next: Tell one animal from two by locating Neo and Dana whistles of the same run on two or more synchronized hydrophones, and ask the stewards who Dana is and why its whistle is missing after 2020.
---
Plan commit fb054a2, amendments 2da5c66 and 0f1164c, made as H12 and renamed H14 because PRs 5 and 7 had taken H12 and H13. Changes before scoring: detector version 1 was rejected after reading its development detections (11 of 34 Dana right); the first P1 null had no power on the labeled sequences and was replaced; the planned top-up of later shards was dropped as futile. Nana then Yosefa was considered and rejected because the detector confuses the two. All 63 counted Dana whistles were confirmed by eye. Exploratory: a 3 s window would have passed the order test (59 to 44, +0.12 to +0.51), 1.5 s would not; 37 Dana whistles sit between two Neo whistles; rising contours go from 35% of clear traces in 2019 and 2020 to 64 to 82% later. Details: theories/current/whistle-replies.md, section "Continuous audio".
