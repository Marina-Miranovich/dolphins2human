---
id: NEW-tracker-and-power-audit
title: Tracker and power audit, how reliable is OpenWhistle's f0.csv and which signature pairs are testable?
needs: Exhaustively detected continuous recordings (or a larger multi-day localized archive) to lift pairwise reply MDRR below 2.0x, plus despiked or raw-audio-retracted pitch contours for derivative-sensitive contour tests.
---
# NEW-tracker-and-power-audit · OpenWhistle `f0.csv` raw-audio audit & 42-pair power ceiling

**Stage:** [WHO / REPLY / PATTERN audit](../../README.md#what-can-one-dolphin-tell-another) (across [T01](whose-whistle.md), [T02](whistle-replies.md), [T04](contour-parts.md)). **Status:** open, first audit **supported** (`H21`, 2026-12-22).

Directly adapts two foundational infrastructure audits from [whales2human](../../SOURCES.md#s10): `audio-ipi.md` (raw-audio vs dataset tracker audit) and `T-978` (`listener-ceiling.md`, opportunity census & minimum detectable risk ratio ceiling) to OpenWhistle ([S01](../../SOURCES.md#s01), classification unbalanced config, revision `1026daf811`).

- **Plan (committed before running audit):** [h21-tracker-and-power-audit-plan.md](../../experiments/h21-tracker-and-power-audit-plan.md) (`a6e729a`)
- **Frozen script:** [h21_tracker_and_power_audit.py](../../experiments/h21_tracker_and_power_audit.py) (`1f94994`, deterministic, ~36 s on CPU, verified by independent plain-loop recount of all 1,253 clips and 264 census cells)

## Verdict (2026-12-22)

**Plan verdict: `supported`** (3 of 3 pre-registered conditions met; H1o despiking does not flip H1o from `refuted` to `supported`, so verdict is `supported` rather than `correction`):

- **A1 (tracker error prevalence `>= 10%`):** **48.3%** (`593 / 1,229` `test` clips with `>= 2` kept frames) — **PASS** (`26.8%` severe: `329 / 1,229`).
- **A2 (`f0_ok` sensitivity `< 50%`):** **0.2%** (`1 / 593` against `any_tracker_error`; **0.0%** `0 / 329` against `severe_tracker_error`) — **PASS**.
- **B1 (fewer than half of 42 ordered signature pairs adequately powered at `W = 2 s`):** **0 / 42** adequately powered (`MDRR <= 2.0x`, `n_sess >= 10`) — **PASS** (in fact **0 / 42** are even moderately powered `<= 3.5x` at `W = 2 s`, and only **2 / 42** reach moderate power at `W = 5 s`).

---

## Part A · OpenWhistle `f0.csv` Raw-Audio Tracker Error Audit

Audited all **1,253 held-out `test` clips** (`1,229` with `>= 2` kept frames at `f0_conf >= 0.1`, `102,008` kept frames, `100,770` transitions) plus all **210 H9 clips**, against an independent 3–22 kHz whitened raw-audio STFT (`1024`-pt Hann, `220`-pt hop = `4.99 ms`, `47`-bin frequency-median whitening).

### Overall `test` error rates

| Metric | Frame count / share | Clip count / share (of `1,229` `>=2f` clips) |
| --- | ---: | ---: |
| `2x` harmonic lock (`f0/2 >= 6 dB` and `+3 dB` stronger) | 305 (0.30%) | 67 / 1,229 (5.5%) |
| `0.5x` subharmonic lock (`2*f0 >= 6 dB` and `+3 dB` stronger) | 147 (0.14%) | 30 / 1,229 (2.4%) |
| Low-SNR bin (`< 6 dB` above frame median) | 1,382 (1.35%) | 6 / 1,229 (0.5%) |
| `3–5 kHz` steady band lock | 10 (0.01%) | 0 / 1,229 (0.0%) |
| Isolated 1-frame spike (`> 5 st`) | 394 (0.39%) | 254 / 1,229 (20.7%) |
| Isolated 1–2 frame spike (`> 5 st`) | 610 (0.60%) | 294 / 1,229 (23.9%) |
| Large discontinuities (`> 5 st/frame`) | 2,291 / 100,770 (2.27%) | 592 `>=2` jumps (48.2%); 871 `>=1` (70.9%) |
| **Any substantial tracker error (primary)** | — | **593 / 1,229 (48.3%)** |
| **Severe tracker error** | — | **329 / 1,229 (26.8%)** |
| Loose box (`>= 40%` empty frames `< 8 dB`) | median empty 7.9% | 38 / 1,253 (3.0%) |
| Energy at clip edge (`<= 15 ms` start/end) | start 88.3%, end 85.2% | 1,213 / 1,253 (96.8%) |

- **Not just low-SNR clips:** Error rates stay high across every `snr_db` quartile: `Q1` (lowest) **46.3%**, `Q2` **44.8%**, `Q3` **49.5%**, `Q4` (highest) **52.2%** (longer high-SNR whistles have more frames and multi-part jumps, especially `SW_Luna` at **62.5%**, `NSW_2` **75.0%**, `NSW_3` **71.4%**, `SW_Shy` **50.0%**, `NSW_1` **49.5%**).
- **`f0_ok` blind spot:** All `24` `f0_ok == False` flags on `test` are `low_confidence` (`< 2` kept frames in `16` of them); among `>= 2`-frame clips, `f0_ok` misses **592 of 593** tracker errors (**99.8% FNR**) and **329 of 329** severe errors (**100.0% FNR**).
- **H9 overlap cross-reference (210 clips):** Clips noted as having overlapping whistles in H9 (`16`) show `50.0%` any-error (`0.80%` octave frames) vs `37.4%` (`0.45%`) for non-overlap clips, so overlapping whistles explain only part of the jump/octave errors. Median `|f0.csv - H9 spectral-peak contour|` is `52–53 Hz` on readable clips.
- **Concrete failure examples (`test`, all marked `f0_ok = True`):** clip `1220` (`SW_Nana`, `17,497 -> 8,072 -> 8,258 Hz`, `13.4 st` jump), `405` (`SW_Nana`, `8,742 -> 17,492 Hz`, exact `12.0 st` octave jump), `448` (`SW_Neo`, `SNR 21.4 dB`, `16.5%` octave frames, `5,071 -> 16,854 Hz`, `20.8 st`), `625` (`SW_Luna`, `SNR 19.0 dB`, `3,541 -> 17,270 Hz`, `27.4 st`).

### Downstream H1o (`T04`) despiking & roughness check

| Pipeline (`test`, `seed=20261221`) | Whistles | Parts | Mean `\|df/dt\|` real (null) Hz/s | Med `\|2nd diff\|` real (null) Hz | Top-10 cov real (null) | Entropy real (null) | H1o verdict |
| --- | ---: | ---: | --- | --- | --- | --- | --- |
| Raw H1o (baseline) | 1,221 | 4,966 | 29,413 (27,175–27,717) | 60.1 (34.3–36.8) | 0.765 (0.917–0.933) | 2.632 (2.186–2.238) | refuted |
| **Despiked H1o (drop `>5 st` spikes)** | 1,221 | 4,379 | **24,096** (23,146–23,389) | **54.6** (27.3–29.8) | **0.835** (0.908–0.922) | **2.491** (2.256–2.306) | **refuted** |
| Despiked + `SNR >= 6 dB` (diagnostic) | 1,218 | 3,808 | 21,066 (20,390–20,603) | 63.2 (22.1–24.2) | 0.866 (0.917–0.931) | 2.380 (2.256–2.308) | refuted |

Despiking removes **18.1%** of excess `mean |df/dt|` roughness and shrinks the H1o coverage gap by nearly half (`0.765 -> 0.835`), but H1o still stays firmly on the wrong side of the synthetic null, showing that H1o's refutation is not purely a single-frame spike artifact (multi-frame jumps and true multi-part breaks such as `SW_Luna` remain).

---

## Part B · 42-Pair Reply-Opportunity Census & 80%-Power MDRR Ceiling

Across all `261` OpenWhistle sessions (`104` cross-type `>= 50%` box-overlap double-labeled pairs dataset-wide), held-out `validation + test` (`116` sessions, `103` multi-type) retains **2,209** clean `SW_*` whistles (`189` clean `NSW_1`) after removing double-labeled overlaps and enforcing the causal `0.400 s` inter-onset dead-time.

### Power classification across all 42 ordered signature pairs (`validation + test`, 116 sessions)

| Window | Adequately powered (`MDRR <= 2.0x`, `n_sess >= 10`) | Moderately powered (`2.0 < MDRR <= 3.5x`, `n_sess >= 10`) | Underpowered (`MDRR > 3.5x` or `n_sess < 10`) | Best-powered signature pair (MDRR) |
| --- | :---: | :---: | :---: | --- |
| **`W = 2.0 s` (primary)** | **0 / 42** | **0 / 42** | **42 / 42** | `Nikita -> Luna` (**4.23×**) |
| `W = 5.0 s` (secondary) | **0 / 42** | **2 / 42** (`Luna <-> Yosefa`) | **40 / 42** | `Yosefa -> Luna` (**3.23×**) |

Selected key pairs on held-out `validation + test` (`W = 2.0 s` circular-shift null, `2,000` draws; `1,000` Rao-Blackwellized background draws validated against 10,000-draw direct Monte Carlo on `Luna -> Neo`: `0.804` vs target `0.80`):

| Pair (`A -> B`) | Clean `N_opp` (`±60 s`) | Sess / Days | Top-1 sess % | `W = 2 s` obs / `mu_0` (`k_crit`) | `W = 2 s` MDRR | `W = 5 s` MDRR | Class (`W = 2 s`) |
| --- | ---: | --- | ---: | --- | ---: | ---: | --- |
| `Nikita -> Luna` | 229 (117) | 49 / 34 | 11.8% | 22 / 1.90 (6) | 4.23× | 3.51× | underpowered |
| `Luna -> Nikita` | 677 (317) | 49 / 34 | 10.8% | 21 / 2.50 (8) | 4.29× | 3.69× | underpowered |
| `Neo -> Luna` | 510 (119) | 56 / 43 | 8.2% | 14 / 3.26 (11) | 4.35× | 3.82× | underpowered |
| `Luna -> Yosefa` | 567 (219) | 48 / 35 | 12.3% | 15 / 2.10 (7) | 4.41× | 3.45× | underpowered |
| `Yosefa -> Luna` | 153 (73) | 48 / 35 | 9.2% | 11 / 1.78 (6) | 4.47× | 3.23× | underpowered |
| `Luna -> Neo` | 721 (154) | 56 / 43 | 10.1% | 13 / 3.43 (12) | 4.56× | 4.49× | underpowered |
| `Neo -> Dana` | 410 (215) | 34 / 28 | 10.2% | 27 / 0.92 (4) | **6.07×** | 4.68× | underpowered |
| `Dana -> Neo` | 85 (58) | 34 / 28 | 9.4% | 15 / 0.85 (4) | **6.44×** | 4.52× | underpowered |
| `Nana -> Yosefa` | 100 (38) | 35 / 27 | 10.0% | 16 / 0.26 (3) | **16.39×** | 8.06× | underpowered |
| `SW -> NSW_1` (pooled) | 1,023 (332) | 36 / 28 | 10.6% | 25 / 3.99 (11) | 3.55× | 3.00× | underpowered |
| `NSW_1 -> SW` (pooled) | 189 (158) | 36 / 28 | 7.9% | 37 / 4.02 (10) | **3.21×** | 2.83× | moderate |

- **Median concentration across the 42 signature pairs:** top-1 session share **12.1%**, top-1 day share **15.9%** (well spread across sessions for frequent pairs, up to `23–46%` for rare `SW_Shy` pairs).
- **Optimistic ceiling note:** These MDRRs use whole-session circular shifts, which are *more* liberal than local `±5–60 s` bout-preserving nulls. Under stricter local co-activity nulls, every pair requires even larger lifts to reach 80% power.

## Strongest Limitation & What Follows

- **Limit (Part A):** Single-peak STFT checks cannot always distinguish a true multi-part contour jump (such as `SW_Luna`'s arch-to-low-fall break) or an overlapping second whistle from an `f0` tracker glitch; however, isolated 1–2 frame spikes (`23.9%` of clips) and exact octave snaps (`5.5%` `2x`, `2.4%` `0.5x`) are unambiguous tracker artifacts missed `99.8%` of the time by `f0_ok`.
- **Limit (Part B):** OpenWhistle's classification subset labels only `8,354` of ~`180,000` whistles. Consequently, **0 of 42** individual signature pairs can detect a modest (`<= 2x–3.5x`) reply lift at 80% power on held-out `validation + test` at `W = 2 s`.
- **Actionable guidance:**
  1. Never trust `f0_ok == True` to filter out pitch jumps; always despike isolated `> 5 st` jumps (or trace directly from raw audio) before computing contour derivatives or turning points.
  2. Do not run single-pair (`A -> B`) reply tests on OpenWhistle `labels.csv` expecting to detect `1.5×–3×` effects; use **pod-wide omnibus tests** or **exhaustively detected continuous audio** (`OpenWhistle Pretraining` or multi-hydrophone wild arrays).
