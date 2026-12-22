---
id: NEW-continuous-turn-taking
title: Continuous-audio turn-taking, do H16's 0.5–1.0 s reply peak and H17's time-reversal control survive without clip-cutting dead-time?
needs: Exhaustive overlap-capable whistle detection and frozen signature classification on continuous OpenWhistle Pretraining audio (zero onset dead-time), scored with H16's tight/wide shift twins + 40 shadow-bout rivals and H17's exact Forward minus Backward time-reversal control.
---
# NEW-continuous-turn-taking · Continuous-audio turn-taking

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another) (precursor / stress test for [T02](whistle-replies.md)). **Status:** open proposal (not yet tested; no result counted).

## Premise

Merged work on [T02](whistle-replies.md) (H6 and H10, [S01](../../SOURCES.md#s01)) established strong short-lag cross-type clustering in labeled OpenWhistle clips, while flagging incomplete label coverage (median 10 labeled signature whistles per ~55-minute test session) as the strongest limit: "next labeled" is not "next whistle."

Three open pull requests (pending maintainer review, not yet merged on `main`) sharpen this exact bottleneck:

- Open [PR #10](https://github.com/kirylsol/dolphins2human/pull/10) (`T02` H16, adapting [whales2human (S10)](../../SOURCES.md#s10) `T-1027`) discovered a **hard `0.400 s` inter-onset dead-time** in OpenWhistle `labels.csv`, alongside a sharp **`0.5–1.0 s` post-offset cross-type peak** (`1.83×` tight twins / `3.03×` wide twins across 50/62 test sessions and 39/44 days, surviving pair/overlap ablations and 40 shadow-bout rivals), while finding acoustic-mark carryover null under tight twins (`p = 0.21`).
- Open [PR #11](https://github.com/kirylsol/dolphins2human/pull/11) (`T02` H17, adapting `S10` `T-1317` + `T-1034`) showed that a naive forward unanswered-whistle contact-call signal (`p = 0.014`) was erased by the exact time-reversal backward control (`R = −20.3 pp`; net `D_adj = +5.5 pp`, `p = 0.36`), ruling out `>= 15%` contact-call repeats via 200-world planted calibration.
- Open [PR #8](https://github.com/kirylsol/dolphins2human/pull/8) (`T02` H14, by `@somemorrow`) scanned continuous OpenWhistle Pretraining audio for `Neo` then `Dana` and found close timing (`44` vs `34` null) but symmetric order (`44` after vs `37` before), with `Dana` absent in the 2021–2024 sample.
- Open [PR #6](https://github.com/kirylsol/dolphins2human/pull/6) (`NEW-signature-anatomy` blind audit) further showed `0/60` blind `Neo`–`Dana` swaps vs. `13/60` (`21.7%`) `Nana`–`Yosefa` swaps, establishing which pairs can be trusted without contour-confusion artifacts.

Until H16's omnibus turn-taking test and H17's time-reversal control are run on **continuous, exhaustively detected audio with zero artificial onset dead-time**, we cannot tell whether the `0.5–1.0 s` cross-type peak is biological turn-taking or an artifact of clip cutting and clean-whistle selection.

## The question

On continuous OpenWhistle Pretraining 96 kHz audio ([S01](../../SOURCES.md#s01)) detected without a `0.400 s` inter-onset dead-time or clean-clip curation:

1. **Part A (Omnibus post-offset peak):** Does cross-type whistle density still show a distinct `0.5–1.0 s` post-offset excess above tight/wide shift twins and 40 shadow-bout rivals once `0.0–0.4 s` overlaps and short lags are faithfully detected?
2. **Part B (Directional unanswered-whistle & reply asymmetry):** Does the exact time-reversal contrast `D = F − R` (forward minus backward) rise above zero for unanswered signature whistles or for any unconfusable ordered pair once continuous coverage raises sample size?

## Pre-registered test design

- **Data:** OpenWhistle Pretraining continuous 96 kHz audio ([S01](../../SOURCES.md#s01)), strictly separated into:
  - *Same-era held-out split:* 2019–2020 Pretraining sessions disjoint from every session used to train or tune the detector and signature classifier.
  - *Later-year transfer split:* 2021–2024 Pretraining sessions (scored once, with caller-presence check since `SW_Dana` may be absent).
- **Overlap-capable detector & calibration (mandatory pre-check):** Use a frozen whistle detector (e.g., from open [PR #5](https://github.com/kirylsol/dolphins2human/pull/5) or `S01` Detection-Finetuning, fixed before touching Pretraining timing) configured to resolve frequency-separated simultaneous contours down to `0.0 s` inter-onset lag. Before scoring real audio, run a **synthetic overlap calibration** (mixing pairs of real `S01` clips at lags `0.0, 0.1, 0.2, 0.3, 0.5, 1.0 s`) and confirm the detector does not re-introduce an artificial `< 0.4 s` dead-time.
- **Frozen signature classifier & abstention:** Fit a contour-only signature classifier on Classification-Finetuning `train` only, fix a confidence abstention threshold on `validation`, and report results (a) across all classified signature types, (b) excluding or merging the confusable `Nana`/`Yosefa` pair, and (c) leaving out each single pair and each single day.
- **Manual blind verification:** Blindly inspect spectrograms of 100 seeded detected cross-type pairs (`50` in `0.0–0.4 s`, `50` in `0.5–1.0 s`) to measure split single contours, harmonic ghosts, and misclassification swaps.
- **Units & statistics:**
  - *Uncertainty unit:* Recording session and calendar day (report session-level and day-level counts and block-bootstrap 95% CIs).
  - *Part A:* Measure cross-type post-offset density across pre-registered bins (`< 0 s` overlap, `0.0–0.5 s`, `0.5–1.0 s`, `1.0–2.0 s`, `2.0–5.0 s`) against (1) tight local/circular shift twins preserving each type's bout timing, (2) wide shift twins, and (3) 40 matched shadow-bout rivals (per open PR `#10` H16 / `S10` `T-1027`).
  - *Part B:* Measure exact time-reversal difference `D = F − R` for unanswered-whistle repeats and directional pair replies, plus 200-world planted-signal calibration (per open PR `#11` H17 / `S10` `T-1317`, `T-1034`) to report the exact 80%-power minimum detectable effect size.

## Strongest rival explanations

1. **Clip-cutting & clean-clip artifact:** OpenWhistle's `0.400 s` hard dead-time and annotator preference for isolated clean whistles artificially emptied `0.0–0.4 s` and created a spurious rebound peak at `0.5–1.0 s`.
2. **Detector overlap masking:** A single-ridge or aggressive-NMS detector suppresses simultaneous whistles and recreates the dead-time even on continuous audio (ruled in or out by the synthetic overlap calibration).
3. **Symmetric co-activity or caller confusion:** Two dolphins vocalizing in the same social bout produce symmetric lags (`F ≈ R`), or classifier swaps break one caller's bout into fake cross-type turns (checked by `D = F − R` and the 100-pair blind spectrogram audit).

## What would disprove it

- **Part A is refuted** if, on synthetic-overlap-verified continuous audio:
  - the `0.5–1.0 s` post-offset cross-type ratio falls inside the 95% interval of tight twins or 40 shadow-bout rivals; OR
  - the `0.5–1.0 s` peak disappears relative to `0.0–0.5 s` (showing monotone co-activity clustering rather than a turn-taking lag); OR
  - `> 25%` of blind-audited `0.5–1.0 s` pairs are split single whistles, harmonics, or classifier swaps.
- **Part B is refuted** if `D = F − R` has a day-bootstrap 95% CI spanning zero across all unconfusable pairs while 200-world planted calibration confirms `>= 80%` power at a `10%` planted effect.

## What this does (and does not) unlock

Passing Part A confirms a continuous-audio turn-taking substrate without clip-curation bias; passing Part B establishes directional vocal dependence beyond symmetric bout geometry. Per [AGENTS.md](../../AGENTS.md#the-progress-bar), **a timing correlation alone passes no check from `REPLY` onward**—advancing the progress bar still requires verifying caller attribution beyond single-hydrophone timing and replicating across a second population (see [ROADMAP.md](../../ROADMAP.md)).
