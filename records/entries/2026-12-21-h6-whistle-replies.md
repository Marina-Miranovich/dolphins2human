---
date: 2026-12-21
id: T02
owner: @kirylsol
pr: pending
question: When one OpenWhistle signature whistle is followed within W seconds by a different signature type, can the next type be predicted from the first better than from session base rates (H6)?
result: Test, W = 2 s chosen on validation, 117 reply opportunities in 38 of 62 held-out sessions: +0.280 bits per opportunity over session base rates (session bootstrap 95% +0.092 to +0.477), above all 1,000 within-session label shuffles (97.5th percentile −0.089); +0.148 bits (+0.021 to +0.281) against type shares within ±60 s; the gain rests on Neo then Dana and Nana then Yosefa (+43.5 bits together, more than the +32.7 bit total), the other 91 opportunities lose −0.118 bits each
verdict: supported
sources: S01
source_use: S01 OpenWhistle classification (unbalanced) revision 1026daf811, only labels.csv (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa) read for split, session name, onset, offset and label of the seven signature types (8,354 rows, 7,624 signature); no audio, f0 tracks or other files read; no files redistributed
discovery_change: No discovery changed.
next: Within each session, time-shift one type's whole sequence against the others to test whether Neo then Dana and Nana then Yosefa within 2 s survive a null that keeps each type's own bout timing, and check whether those types are confusable by contour.
---
Plan committed before scoring: experiments/h6-whistle-replies-plan.md. W chosen on validation from {2, 5, 10} s; lifts fit on train only; test scored once. All three support conditions held. Implementation choices not fixed in the plan (next-whistle ordering, W tie rule, add-1 lift form, bootstrap over sessions with opportunities, M0′ prior weight 3.5 with lifts refit against M0′) are listed in experiments/README.md. Leave one test session out keeps the reply gain between +0.236 and +0.314; 22 of 38 sessions positive; 26 of 117 reply pairs overlap in time. Strongest limit: labels are not exhaustive (median 10 labeled signature whistles per test session of about 55 minutes), so "next labeled" is not "next whistle"; a signature type is not a verified caller. Details: theories/current/whistle-replies.md.
