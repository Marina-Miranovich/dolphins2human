---
date: 2026-12-22
id: T01
owner: @kirylsol
pr: draft
question: Does H5's signature-contour classifier beat a strict within-band (3-22 kHz) masked-f0 background control in March 2020 (Part A), and does subtype-mix turnover explain H8's pooled drift in SW_Luna and SW_Yosefa (Part B) (H20)?
result: Part A supported: March 2020 6-type macro-F1 whistle 0.739 vs within-band masked-f0 (W=1.0 kHz around 1x/2x/3x f0) 0.196 (diff +0.543, 95% CI +0.472 to +0.592, LOSO +0.518..+0.559; low_noise 0.150, wb_masked_p25 0.196, wb_masked_filled 0.199, wb_off_frames 0.183, hi_edge_19_22 0.159); mask-occupancy-only scores 0.612 yet whistle beats it by +0.127 (+0.073..+0.185). Part B refuted: subtype-mix turnover does not explain H8 pooled drift—SW_Luna shows JSD turnover (rho 0.096, p 0.004) yet retains partial rho|JSD 0.065 (p 0.018), JSD<=0.10 rho 0.174 (p 0.004) and within-subtype stratified rho 0.051 (p 0.042); SW_Yosefa has no significant JSD turnover (0.049, p 0.106) and retains partial rho 0.092 (p 0.010) and stratified rho 0.169 (p 0.011)
verdict: supported
sources: S01
source_use: S01 OpenWhistle classification unbalanced config rev 1026daf811 (labels.csv sha256 55fd5fe3..., f0.csv sha256 0b4cf15f..., and all 7,624 signature wav clips at 44,100 Hz processed in memory into masked 3-22 kHz STFT features and 32-point semitone DTW contours); no audio or source files redistributed
discovery_change: No discovery changed; assets/progress.json left unchanged conservatively for maintainer review (Part A rules out within-band 3-22 kHz background shortcuts on the Eilat pool, while cross-year/second-setup transfer for T01 remains open).
next: Score the frozen H5/H20 signature-contour rule on a later year or second recording setup of the same dolphins, and test whether SW_Luna and SW_Yosefa within-subtype drift reflects absolute-pitch shift vs contour-shape drift on a multi-year archive.
---
Pre-registered plan commit: `3476772` (`experiments/h20-within-band-identity-plan.md`); frozen script commit: `0e8a68a` (`experiments/h20_within_band_identity.py`). Primary track is `T01` (Part A `supported`); companion drift rival check (Part B on `NEW-signature-drift`) is `refuted` (small within-subtype drift survives in both `SW_Luna` and `SW_Yosefa`). Plain-Python-loop verification passed (`0.00e+00` diff on masked STFT, `3.33e-16` on JSD). Full tables in `theories/current/whose-whistle.md` and `theories/current/signature-drift.md`.
