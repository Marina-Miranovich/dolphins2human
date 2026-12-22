---
date: 2026-12-22
id: NEW-whistle-ending
owner: @kirylsol
pr: draft
question: Does a zero-ML online 3.0-semitone drop below opening pitch (frozen on S01 train) forecast whistle termination within 120 ms better than same-session/same-file matched peers and elapsed-time hazard on held-out S01 test, and transfer unchanged to wild S02 DCLDE 2011 evaluation (Palmyra and SoCal)?
result: Supported as planned (10/10 criteria): S01 test 184/470 (39.1%) vs 130.67 (27.8%) matched peers (+11.3 pp, 95% session CI +5.8 to +16.5 pp), hazard 22.9%, equal-session +9.0 pp (46 sessions, 46/46 LOFO > 0), non-ceiling +11.5 pp, same-type +10.2 pp, NSW +18.1 pp; S02 eval unchanged 242/604 (40.1%) vs 219.33 (36.3%) peers (+3.8 pp, 6-file CI -3.6 to +8.6 pp, within-file CI -0.4 to +8.2 pp), hazard 37.1%, equal-file +3.7 pp, Palmyra +4.2 pp, SoCal +3.2 pp, non-ceiling +3.3 pp, 6/6 LOFO > 0, 4/6 files win; T-1374 secondary 60 ms slope D = +0.131 (S01 test) and +0.268 (S02 eval)
verdict: supported
sources: S01, S02, S10
source_use: S01 OpenWhistle unbalanced classification (revision 1026daf811, labels.csv sha256 55fd5fe3... and f0.csv sha256 0b4cf15f..., train to design rule, validation and test scored once); S02 DCLDE 2011 bottlenose 2011 .ann contours (17 files verified against manifest-2011.csv sha256 0cc292fa..., dev and eval Palmyra + SoCal scored once unchanged via dclde_ann.py); S10 whales2human W01 matched-peer/ceiling and T-1374 autocorrelation methodology adapted (no whale data used); no source files redistributed
discovery_change: No discovery changed; assets/progress.json left unchanged conservatively pending a larger multi-site wild sample because the S02 evaluation 6-file cluster 95% CI (-3.6 to +8.6 pp) and within-file CI (-0.4 to +8.2 pp) span zero.
next: Score the frozen script unchanged on S02 DCLDE 2025 revised annotations and a larger multi-day wild bottlenose archive (20+ recording days, e.g. Sarasota S04 with permission) to test whether the wild matched-peer 95% cluster CI clears zero, and test whether listeners time replies to the 3.0-semitone drop.
---
Plan commit: `674b37a` (`experiments/h15-whistle-ending-plan.md`), committed before inspecting `S01 validation`, `S01 test`, or any `S02` file. Frozen script commit: `295753a` (`experiments/h15_whistle_ending.py`), committed before scoring. Determinism verified across two consecutive runs (byte-identical output). Independent zero-shared-code plain-Python recount matched `S01 test` (`1,121` eligible, `470` matched, `184` hits, `130.666667` peer expected) and `S02 evaluation` (`1,486` eligible, `604` matched, `242` hits, `219.333333` peer expected) exactly. Track page: `theories/current/whistle-ending.md`.
