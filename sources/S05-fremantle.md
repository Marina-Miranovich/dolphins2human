---
id: S05
title: Underwater recordings of the whistles of bottlenose dolphins in Fremantle Inner Harbour, Western Australia
stewards: Sarah A. Marley, Christine Erbe, Chandra P. Salgado Kent
year: 2017
link: https://doi.org/10.6084/m9.figshare.5011637
version: Figshare article 5011637 v1 (DOI 10.6084/m9.figshare.5011637.v1, published 2017-09-10; 337 files verified via experiments/fetch_fremantle.py, manifest-fremantle.csv SHA-256 b02194ae2ca01b2c4eadbe05f6ae36ea55ab44b44da8c8b4955b7800e0943ae0; spreadsheet SHA-256 1219646327c9ad2552ed9667e3585c10fdd56ba504d4b9cded0418802cc2e4cb)
terms: CC BY 4.0 (Figshare web page and Scientific Data descriptor; note the Figshare v2 JSON API license field returns null, so verify attribution requirements on the published page and do not redistribute raw audio in this repository)
access: Open download via Figshare API / experiments/fetch_fremantle.py (336 wav clips + 1 xlsx, 286.78 MB total, MD5-verified)
---
336 single-whistle wav clips (96 kHz, mono, PCM_16, 2.4–4.9 s each) of wild Indo-Pacific bottlenose dolphins (*Tursiops aduncus*) across 10 recording dates (May–June 2015) with a companion spreadsheet (`Marley et al - Fremantle Dolphin Whistles.xlsx`) listing date, time, SNR grade (172 Grade 1 faint, 120 Grade 2 clear, 44 Grade 3 prominent), duration, and hand-measured start/end/min/max frequencies.

Important caveats verified in H27 (2026-12-22):
- **Overlapping padded clips:** each `Wh_XXXX.wav` clip carries ~1–2 s of surrounding harbour audio, so consecutive whistles in a bout appear inside neighboring `.wav` clips (automated `T5` tracing finds up to 7 contours per clip). Naive per-clip "pick strongest contour" extraction re-traces the same loud neighboring whistle across adjacent clips unless constrained to the target whistle's time/frequency window.
- **Upsweep-dominated repertoire:** in the companion spreadsheet, 266 of 301 whistles >= 200 ms (88.4%) rise >= +3.0 semitones from start to end, while only 6 (2.0%) end >= 3.0 st below start and 19 (6.3%) ever dip >= 3.0 st below start.
