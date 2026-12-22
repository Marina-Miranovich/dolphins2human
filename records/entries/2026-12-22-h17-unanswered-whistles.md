---
date: 2026-12-22
id: T02
owner: @kirylsol
pr: draft
question: In OpenWhistle active multi-type stretches, does an unanswered signature whistle (no other type in 10 s) elicit contact-call persistence (D < 0) or conversation quit (D > 0) within 10 s after exact time-reversal control (D = F - R) and 200-world planted-reaction calibration (H17)?
result: Held-out validation + test pooled (116 sessions, 802 forward / 765 backward opportunities, 47 / 49 qualifying sessions): raw F = -0.1456 (p_F = 0.0141) is weaker than backward R = -0.2029 (D_raw = +0.0573, p_D = 0.4341); history-adjusted F = -0.0389 (95% CI -0.1217 to +0.0499, p_F = 0.3934), R = -0.0936 (-0.1940 to +0.0119), net D = F - R = +0.0547 (-0.0576 to +0.1735, p_D = 0.3582); 0 of 6 common types and 0 of 12 (C, H) windows reach p_D <= 0.05; 200-world null false-alarm rate 4.5% (SD(D) = 0.0609), power <= 28.5% at +/-20% planted reactions (but >=15% contact-call repeats give D >= obs in <=2.5% of worlds)
verdict: inconclusive
sources: S01, S10
source_use: S01 OpenWhistle classification (unbalanced) revision 1026daf811, labels.csv only (SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa), 7,624 signature-whistle rows across 145 train sessions (history model fit only) and 116 held-out validation + test sessions scored once with exact time reversal; no audio or f0.csv read and no files redistributed. S10 whales2human T-1317 time-reversal control (D = F - R) and random-direction planted-reaction calibration methodology adapted under MIT; no whale data used.
discovery_change: No discovery changed.
next: Run the exact same symmetric time-reversal scorer on exhaustively annotated continuous multi-dolphin recordings (or localized DTAG/array sessions) with at least ~2,500 active held-out opportunities so +/-10% planted reactions reach >=80% detection power without missing-label attenuation.
---
Pre-registered plan committed before inspecting validation/test: `4cd0b72` (`experiments/h17-unanswered-whistles-plan.md`). Frozen script committed before scoring held-out sessions: `b4b2fdf` (`experiments/h17_unanswered_whistles.py`). Exact time-reversal involution verified to `0.00e+00`, independent zero-shared-code plain-loop recount matched all counts and F, R, D to `5.551e-17`, and two runs produced byte-for-byte identical output. Verdict is `inconclusive` (not refuted) because `|D| = 0.0547 >= 0.05` and held-out power is low (`SD(D) = 0.0609`), though naive raw `p_F = 0.0141` is fully explained by time-symmetric monologue/type-mix clustering (`R_raw = -0.2029`) and strong contact-call repeat reactions (>=15%) are incompatible with the data. Full tables: `theories/current/whistle-replies.md` ("Round four").
