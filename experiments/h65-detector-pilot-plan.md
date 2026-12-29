# H65 plan: Wav2Vec2 detector-labeling pilot (option 1 implementation)

Date: 2026-12-26. Track T02. Implements labels-proposal option 1 under H60
frozen gate. Audit: main 8880aec has H59; open PRs #65-#69 carry H60-H64;
next number H65.

Question: can shipped OpenWhistle Wav2Vec2 backbone (rev 737962cf0060,
safetensors, CC BY 4.0, 44.1 kHz, stride 960 = 21.8 ms) plus a head fit
on train sessions only reach H60 type target >=0.85 on held-out expert
clips, and what does sliding-window inference cost per audio-hour?

Design frozen before scoring: backbone frozen; mean-pooled encoder
embedding per expert clip; multinomial logistic head (C=1, class-balanced)
fit train split only; scored once validation+test. Report accuracy, macro
recall/F1, per-type recall, confusion, SNR terciles, confidence abstention
(keep >=0.5/0.7/0.9). Independent recount from saved predictions.
Continuous pilot: one pretraining shard (rev 54c553f649, train-00000),
bounded slice, 1.0 s windows hop 0.25 s, head applied per window;
detections = windows max-prob >=0.7 merged within 1 s; report
detections/hour, confidence distribution, runtime/audio-hour, 114 h
extrapolation. No hypothesis scoring on pseudo-labels. Detection-
finetuning validation windows inspected as partial gold (window labels,
not continuous annotation). Verdict: supported only if macro recall
>=0.85; else inconclusive with measured gap. Gold gate (H60: >=2 h
continuous, recall/precision >=0.90 etc.) remains required regardless.
Data already looked at: proposal, H60, model card/config (backbone only,
no head; card linear probe macro-F1 61.9%), labels.csv header.
