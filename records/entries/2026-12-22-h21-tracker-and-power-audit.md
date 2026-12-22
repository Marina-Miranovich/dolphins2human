---
date: 2026-12-22
id: NEW-tracker-and-power-audit
owner: @kirylsol
pr: draft
question: How often does OpenWhistle's f0.csv fail raw-audio STFT checks (and does f0_ok catch it or despiking flip H1o), and which of the 42 ordered signature pairs reach 80% reply power on held-out validation + test (H21)?
result: Supported (A1, A2, B1 all pass): on 1,229 test clips (>=2 kept frames), 48.3% (593/1,229) have substantial f0.csv tracker errors (26.8% severe, 23.9% isolated 1-2 frame >5 st spikes, 5.5% 2x harmonic lock, 46.3-52.2% across all SNR quartiles), while f0_ok sensitivity is 0.2% (1/593; 0/329 severe); despiking reduces H1o mean |df/dt| by 18.1% (29,413 to 24,096 Hz/s, cov 0.765 to 0.835) without flipping H1o's refuted verdict; on held-out validation+test (116 sessions, 2,209 clean SW whistles after dropping >=50% box overlaps and 0.400 s dead-time), 0/42 signature pairs are adequately (MDRR <= 2.0x) or moderately (<= 3.5x) powered at W = 2 s (best Nikita->Luna 4.23x, Neo->Dana 6.07x, Nana->Yosefa 16.39x; at W = 5 s 0/42 adequate, 2/42 moderate)
verdict: supported
sources: S01, S10
source_use: S01 OpenWhistle classification unbalanced config rev 1026daf811 (labels.csv sha256 55fd5fe3... and f0.csv sha256 0b4cf15f..., plus 1,253 test and 210 H9 wav clips processed in memory via whitened 3-22 kHz STFT); S10 whales2human audio-ipi and T-978 listener-ceiling audit methodology adapted under MIT (no whale data used); no source files redistributed
discovery_change: No discovery changed.
next: Despike isolated >5 st jumps (or trace from raw audio) in contour analyses instead of trusting f0_ok, and run reply tests via pod-wide omnibus designs or exhaustively detected continuous audio rather than single-pair tests on sparse S01 labels.
---
Pre-registered plan commit: `a6e729a` (`experiments/h21-tracker-and-power-audit-plan.md`); frozen script commit: `1f94994` (`experiments/h21_tracker_and_power_audit.py`). Independent plain-loop recount matched all 1,253 `test` clips, all 10 per-type counts, all 24 `f0_ok=False` flags, and all 264 Part B census cells exactly; Rao-Blackwellized MDRR verified against 10,000-draw Monte Carlo on `Luna -> Neo` (`0.804` vs target `0.80`). Track page: `theories/current/tracker-and-power-audit.md`.
