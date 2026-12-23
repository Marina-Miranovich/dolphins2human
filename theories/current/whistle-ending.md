---
id: NEW-whistle-ending
title: Whistle ending, does a 3-semitone drop below opening pitch forecast that a whistle is about to end?
needs: A genuinely independent multi-day wild bottlenose dataset outside DCLDE Palmyra (e.g. Sarasota S04 with permission or another open multi-day Atlantic/Pacific archive with a mixed up/downsweep repertoire, unlike upsweep-dominated S05 Fremantle) to test whether the wild lift transfers outside Palmyra Atoll, or a repertoire-aware closing cue that handles upsweep-heavy wild populations.
---
# NEW-whistle-ending · Whistle ending

**Stage:** [PATTERN](../../README.md#what-can-one-dolphin-tell-another). **Status:** open — H15 **supported as planned** on `S01 test` and `S02-2011 eval`, followed by H27 **inconclusive** on multi-ocean expansion (`S02-2025` revised + `S05` Fremantle + 48 non-bottlenose wild files): the frozen `3.0 st` drop survives 2025 re-annotation (`+3.3 pp`), lifts pooled non-overlapping wild bottlenose above zero (`+3.5 pp`, 95% cluster CI `+0.2 to +7.3 pp`, 15 groups), and transfers to Palmyra melon-headed whales (`+6.6 pp`, 95% CI `+2.9 to +10.5 pp`), **but** `S05` Fremantle is 88.4% upsweeps (only 5 matched triggers, failing the pre-registered `>= 30` power gate), SoCal bottlenose (`+1.2 pp`, CI `-5.5 to +7.0 pp`) and SoCal common dolphins (`-1.6 pp`) are flat/negative, and H24 showed no listener turn-yielding lift on `S01`. `assets/progress.json` remains unchanged (`PATTERN 2/4 held`).

Adapting `whales2human`'s W01 online closing forecast (`closing.md`), W04 frozen cross-ocean transfer, and T-1374 segment-autocorrelation check ([S10](../../SOURCES.md#s10)) to bottlenose dolphin pitch contours, we ask whether a simple, hand-readable, zero-ML online cue within a whistle predicts imminent whistle termination beyond elapsed duration and opening contour shape, and whether the exact rule transfers unchanged from a semi-natural lagoon pod ([S01](../../SOURCES.md#s01)) to open-ocean wild dolphins ([S02](../../SOURCES.md#s02)).

## The rule (try it by hand)

All parameters were fixed strictly on `S01 train` before inspecting `S01 validation`, `S01 test`, or any `S02` file:

1. **Clean causally and grid at 20 ms.** Keep `f0_conf >= 0.2` and `f0_hz > 0` (`S01`), or positive-frequency `.ann` contours sampled onto a 5 ms grid (`S02`). Convert Hz to semitones re 1 kHz (`12 * log2(f / 1000)`). Reject isolated single-frame jumps `> 4.0 st` unless the next sample confirms within `2.0 st`. Take the causal backward-window median over `(t_b - 20 ms, t_b]` (forward-filling empty bins). Abstain if fewer than 5 cleaned samples or duration `< 200 ms` (`< 11` bins).
2. **Opening reference (`0..100 ms`).** Compute opening median pitch `f_open = median(st[0:6])` and early slope `s_open = (st[5] - st[0]) / 0.100`.
3. **Online trigger (`t* >= 120 ms`).** Starting at bin `6` (`120 ms`), fire at the **first** bin `k*` where pitch drops at least **3.0 semitones** below `f_open` (`f_open - st[k*] >= 3.0`, i.e., `f <= 0.841 * f_open`). If never reached, abstain.
4. **Forecast.** Predict the whistle ends within `Delta = 120 ms` (`<= 6` bins remaining, `0..120 ms` left).

## Controls and plan

Plan committed before scoring `S01 validation`, `S01 test`, or `S02`: [h15-whistle-ending-plan.md](../../experiments/h15-whistle-ending-plan.md) (`674b37a`). Frozen script committed before scoring: [h15_whistle_ending.py](../../experiments/h15_whistle_ending.py) (`295753a`).

- **W01-style matched peers:** At `k*`, match up to `k = 3` other eligible whistles from the **same session** (`S01`) or **same file** (`S02`) that are still ongoing at `k*`, have not crossed the `3.0 st` drop at or before `k*`, and match opening pitch within `4.0 st` and opening slope within `20.0 st/s`, ranked strictly by `|df| + 0.2 * |ds|` (never by outcome).
- **Elapsed-time duration hazard baseline:** Leave-one-out empirical probability among all other eligible whistles in the collection surviving to `k*` of ending within `120 ms`.
- **Ceiling / scope check:** Re-score strictly on non-ceiling triggers where `t* + 120 ms < P90_duration`, guarding against hits guaranteed by upper-tail duration truncation.
- **Rival explanations:** Typical whistle duration hazard, upper-tail duration ceiling, signature-type duration confounding on `S01`, automated `f0` tracker fade-out on `S01`, and site/equipment differences on `S02` (controlled by relative semitone pitch, within-file peer matching, and scoring Palmyra and Southern California separately).

## Result 2026-12-22

**Verdict: supported as planned** (10 of 10 pre-registered criteria pass: 5 of 5 on `S01 test` and 5 of 5 on `S02 evaluation`). Two consecutive runs produced byte-identical output, and an independent zero-shared-code plain-Python recount matched eligible counts, matched counts, hits, and peer expectations to 6 decimal places on both `S01 test` (`184/470` vs `130.666667`) and `S02 evaluation` (`242/604` vs `219.333333`).

### Primary online ending forecast (`Delta = 120 ms`)

| Collection | Raw | Eligible (`>=200 ms`) | Issued | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Elapsed hazard | Equal-group obs vs peer (lift) | Non-ceiling (`<P90`) lift (n) |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- | ---: | --- | --- |
| `S01 train` (design) | 5,848 | 5,311 | 3,150 | 2,474 | 37.3% (922/2,474) | 25.6% (633.50) | +11.7 pp (+9.5 to +13.8 pp) | 22.6% | 35.1% vs 23.8% (+11.3 pp, 137s) | +11.5 pp (2,418) |
| `S01 validation` | 1,253 | 1,097 | 616 | 440 | 35.9% (158/440) | 25.4% (111.67) | +10.5 pp (+4.9 to +16.0 pp) | 22.9% | 38.6% vs 30.4% (+8.2 pp, 45s) | +10.7 pp (427) |
| **`S01 test` (primary)** | 1,253 | 1,121 | 659 | 470 | **39.1% (184/470)** | **27.8% (130.67)** | **+11.3 pp (+5.8 to +16.5 pp)** | **22.9%** | **32.8% vs 23.8% (+9.0 pp, 46s)** | **+11.5 pp (463)** |
| `S02 dev` (bottlenose, 11 files) | 3,208 | 1,846 | 780 | 733 | 38.9% (285/733) | 33.9% (248.50) | +5.0 pp (+0.1 to +9.5 pp) | 37.8% | 36.9% vs 34.8% (+2.2 pp, 9f) | +5.1 pp (720) |
| `S02 dev palmyra` (6 files) | 744* | 744 | 443 | 413 | 36.1% (149/413) | 27.1% (112.00) | +9.0 pp (+4.1 to +11.6 pp) | 35.7% | 36.4% vs 30.0% (+6.4 pp, 6f) | +9.0 pp (413) |
| `S02 dev socal` (3 files) | 1,102* | 1,102 | 337 | 320 | 42.5% (136/320) | 42.7% (136.50) | -0.2 pp (-13.8 to +2.2 pp) | 38.8% | 37.9% vs 44.3% (-6.4 pp, 3f) | +0.2 pp (305) |
| **`S02 eval` (all 6 files)** | 3,975 | 1,486 | 635 | 604 | **40.1% (242/604)** | **36.3% (219.33)** | **+3.8 pp (-3.6 to +8.6 pp)** | **37.1%** | **39.0% vs 35.3% (+3.7 pp, 6f)** | **+3.3 pp (588)** |
| `S02 eval palmyra` (3 files) | 864* | 864 | 357 | 340 | 39.1% (133/340) | 35.0% (118.83) | +4.2 pp (-3.0 to +9.6 pp) | 35.6% | 39.5% vs 35.4% (+4.1 pp, 3f) | +4.5 pp (337) |
| `S02 eval socal` (3 files) | 622* | 622 | 278 | 264 | 41.3% (109/264) | 38.1% (100.50) | +3.2 pp (-6.2 to +10.4 pp) | 38.7% | 38.6% vs 35.2% (+3.4 pp, 3f) | +2.1 pp (257) |

*\*Site sub-rows count eligible contours (`>= 200 ms`); 1,362 of 3,208 `S02 dev` contours (two empty files) and 2,489 of 3,975 `S02 eval` contours (62.6%) abstained for being `< 200 ms`.*

**Supplementary within-file whistle bootstrap 95% CI on `S02 evaluation`:** pooled lift `+3.8 pp` (within-file whistle CI `-0.4 to +8.2 pp`; equal-file CI `-1.8 to +8.5 pp`).

### Stability: per-file (`S02 evaluation`) and leave-one-group-out

- **`S01 test` leave-one-session-out:** **46 of 46** folds positive (pooled lift `+10.35 to +12.43 pp`); 25 sessions favor the forecast, 10 tie, 11 favor peers.
- **`S02 evaluation` leave-one-file-out:** **6 of 6** folds positive (pooled lift `+1.8 to +6.0 pp`); **4 of 6** individual files favor the forecast over peers:

| Site | File | Eligible | Matched | Observed | Peer expected | Lift | Hazard | Non-ceiling lift (n) |
| --- | --- | ---: | ---: | --- | --- | ---: | ---: | --- |
| socal | `B14h20m06s08jan2011y.ann` | 40 | 14 | 35.7% (5/14) | 29.8% (4.17) | +6.0 pp | 34.2% | +6.0 pp (14) |
| socal | `CC0704-TA15-070406-140350.ann` | 377 | 140 | 52.9% (74/140) | 42.5% (59.50) | +10.4 pp | 37.0% | +9.1 pp (138) |
| socal | `CC0808-TA12-080820-154920.ann` | 205 | 110 | 27.3% (30/110) | 33.5% (36.83) | -6.2 pp | 37.8% | -8.2 pp (98) |
| palmyra | `FS480Palmyra070924x03x0002.ann` | 343 | 209 | 38.8% (81/209) | 33.3% (69.50) | +5.5 pp | 38.1% | +5.5 pp (208) |
| palmyra | `palmyra072006-060808-001522.ann` | 322 | 79 | 39.2% (31/79) | 42.2% (33.33) | -3.0 pp | 36.2% | -3.0 pp (79) |
| palmyra | `palmyra072006-060808-234000.ann` | 199 | 52 | 40.4% (21/52) | 30.8% (16.00) | +9.6 pp | 33.8% | +9.8 pp (51) |

- **Trigger-time strata (`Delta = 120 ms`):** On `S01 test`, lift is `+0.0 pp` in `[0.12, 0.24) s` (`n=99`), `+16.5 pp` in `[0.24, 0.40) s` (`n=158`), `+13.3 pp` in `[0.40, 0.60) s` (`n=134`), and `+12.0 pp` in `[0.60, inf) s` (`n=79`). On `S02 evaluation`, lift rises monotonically across trigger times: `+1.6 pp` (`n=254`), `+4.6 pp` (`n=280`), `+7.3 pp` (`n=39`), and `+9.1 pp` (`n=31`).

### Diagnostics & rival checks (labelled, deciding nothing)

- **Not signature-type duration confounding (`S01 test`):** Restricting peers strictly to the **same signature type** gives `40.6%` vs `30.4%` (**`+10.2 pp`**, `n=374`, hazard `23.9%`). Non-signature whistles alone (`NSW_1..3`) give `51.4%` vs `33.3%` (**`+18.1 pp`**, `n=35`). Seven of eight non-tied types on `S01 test` are positive (`SW_Nikita +26.4 pp`, `SW_Yosefa +23.8 pp`, `NSW_1 +19.4 pp`, `SW_Luna +12.7 pp`, `SW_Nana +5.6 pp`, `SW_Neo +4.9 pp`, `SW_Shy +100.0 pp [1/1]`); only `SW_Dana` is negative (`-1.4 pp`, `2/23` vs `2.33`).
- **Not a tracker fade-out or `rem == 0` artifact (`S01 test`):** Median `f0_conf` is **higher** at trigger (`0.497`) than during the opening (`0.426`). Strictly excluding `rem == 0 ms` (advance warning) keeps **`+7.0 pp`** on `S01 test` (`32.3%` vs `25.3%`, `n=421`) and **`+3.3 pp`** on `S02 evaluation` (`35.3%` vs `32.0%`, `n=558`; note advance-warning rate `35.3%` sits slightly below unconditional hazard `36.8%` on `S02`). Predicting clip `offset` from `labels.csv` still beats matched peers (`+3.4 pp` at `120 ms`, `+6.3 pp` at `200 ms`). Lowering `f0_conf` to `0.1` gives `+10.0 pp` (`n=534`).
- **Longer horizons (`Delta = 160 / 200 ms`):** `S01 test` gives `+11.1 pp` (`47.4%` vs `36.4%`) and `+11.0 pp` (`54.5%` vs `43.5%`); `S02 evaluation` strengthens to **`+5.0 pp`** (`49.2%` vs `44.1%`, hazard `45.4%`) and **`+5.5 pp`** (`58.4%` vs `53.0%`, hazard `52.6%`).

### Secondary T-1374 check: 60 ms slope-segment autocorrelation (`>= 4` segments, `>= 240 ms`)

| Collection | Whistles | Lag-1 rho (r) | Lag-2 rho (r) | D = rho1 - rho2 (r1 - r2) | Group D_rho mean (>0 share) | Adj interior vs final rho (diff) | Group adj diff (>0 share) | Open-to-seg1 / pen / fin rho |
| --- | ---: | --- | --- | --- | --- | --- | --- | --- |
| `S01 train` | 5,165 | +0.538 (+0.113) | +0.401 (+0.060) | +0.137 (+0.053) | +0.139 (98%, 126s) | +0.550 vs +0.355 (+0.195) | +0.194 (82%) | +0.519 / -0.023 / -0.020 |
| `S01 validation` | 1,068 | +0.545 (+0.099) | +0.417 (+0.057) | +0.128 (+0.042) | +0.133 (97%, 38s) | +0.555 vs +0.373 (+0.182) | +0.246 (82%) | +0.579 / -0.026 / -0.033 |
| `S01 test` | 1,083 | +0.540 (+0.101) | +0.409 (+0.076) | +0.131 (+0.025) | +0.136 (94%, 33s) | +0.550 vs +0.362 (+0.188) | +0.208 (76%) | +0.561 / -0.065 / -0.018 |
| `S02 dev` | 1,554 | +0.731 (+0.539) | +0.466 (+0.170) | +0.265 (+0.370) | +0.294 (100%, 9f) | +0.735 vs +0.709 (+0.026) | -0.060 (44%) | +0.656 / +0.125 / +0.021 |
| `S02 eval` | 1,265 | +0.733 (+0.436) | +0.464 (+0.108) | +0.268 (+0.328) | +0.287 (100%, 6f) | +0.735 vs +0.720 (+0.015) | +0.048 (83%) | +0.649 / +0.139 / +0.030 |
| `S02 eval palmyra` | 753 | +0.698 (+0.386) | +0.414 (+0.059) | +0.284 (+0.327) | +0.319 (100%, 3f) | +0.701 vs +0.685 (+0.016) | -0.004 (67%) | +0.598 / +0.168 / +0.055 |
| `S02 eval socal` | 512 | +0.774 (+0.571) | +0.516 (+0.236) | +0.257 (+0.335) | +0.255 (100%, 3f) | +0.776 vs +0.755 (+0.021) | +0.100 (100%) | +0.741 / +0.089 / -0.033 |

Just as T-1374 found in sperm whale codas, dolphin contours show **no clock-like negative compensation** (`D > 0` in 94% of `S01 test` sessions and 100% of `S02` files), and the final segment slope is essentially uncorrelated with the opening slope (`-0.018` on `S01 test`, `+0.030` on `S02 eval`, down from `+0.561` and `+0.649` for segment 1). However, on same-lag adjacent pairs (`r_int` vs `r_fin`), `S01` shows a sharp break at the final 60 ms segment (`+0.550` vs `+0.362`, diff `+0.188`), whereas wild hand-traced `S02` contours stay nearly as smooth into their final annotated segment (`+0.735` vs `+0.720`, diff `+0.015`) — consistent with both fainter terminal tails being missed in open-ocean noise and the smaller wild lift (`+3.8 pp` vs `+11.3 pp`).

### Counterexamples

- **Long post-trigger continuations (just like W01's 13-click Pacific exception):**
  - `S02 evaluation`: `palmyra072006-060808-234000.ann` `uid=2554` (duration `2,400 ms`, triggered at `t* = 340 ms`, continued for **2,060 ms** after forecast; peer expectation `0.00`); `uid=2608` (`1,980 ms`, continued **1,780 ms**); `palmyra072006-060808-001522.ann` `uid=2464` (`1,920 ms`, continued **1,720 ms**).
  - `S01 test`: `SW_Luna` `uid=523` (`Exp_13_Dec_2019_1245pm`, `1,480 ms`, triggered at `200 ms`, continued **1,280 ms**); `SW_Neo` `uid=90` (`1,620 ms`, continued **1,220 ms**); `SW_Nana` `uid=622` (`1,580 ms`, continued **1,180 ms**).
- **Negative-lift files, sessions, and types:**
  - `S02 evaluation`: `CC0808-TA12-080820-154920.ann` (SoCal, **-6.2 pp**, `30/110` vs `36.83` expected — notably the same single-bout-dominated file that drove SoCal's outlier result in [T04](contour-parts.md)) and `palmyra072006-060808-001522.ann` (**-3.0 pp**, `31/79` vs `33.33`).
  - `S02 development` SoCal: pooled `-0.2 pp` (`Qx-Tt-SCI0608-N1-060814-121518.ann` `-13.8 pp`, `14/35` vs `18.83`; `Ziph` `-7.5 pp`).
  - `S01 test`: `SW_Dana` (`-1.4 pp`, `2/23` vs `2.33`, a long early-falling downsweep) and sessions `Exp_12_Mar_2020_1545pm` (`-21.4 pp`, `2/7` vs `3.50`), `Exp_10_Jan_2020_1545pm` (`-16.7 pp`, `2/6` vs `3.00`), `Exp_08_Dec_2019_1545pm` (`-16.7 pp`, `0/10` vs `1.67`).

### Strongest limitations

1. **Wide wild uncertainty on 6 evaluation files.** Although all five pre-registered `S02 evaluation` criteria pass (`+3.8 pp` pooled, `+3.7 pp` equal-file, both sites positive, `6/6` LOFO positive, `4/6` files positive), the 6-file cluster bootstrap 95% CI (`-3.6 to +8.6 pp`) and within-file whistle bootstrap 95% CI (`-0.4 to +8.2 pp`) both include zero, and `S02 development` SoCal is flat (`-0.2 pp`). That is why `assets/progress.json` is left unchanged.
2. **High abstention on wild contours.** Requiring `>= 200 ms` abstains on 62.6% (`2,489/3,975`) of `S02 evaluation` contours (which have median duration `0.12–0.14 s` due to fragments, masking, and short wild whistles), and another 57.3% of eligible contours never drop `3.0 st` below opening (e.g., pure upsweeps).
3. **Production vs perception.** A downward pitch drop forecasting whistle end is consistent with physical termination (e.g., declining air pressure across the phonic lips) or a closing gesture; it does not show that a listening dolphin attends to the cue or times replies by it.
4. **Equipment and annotation boundaries.** Palmyra and Southern California use different recording equipment in DCLDE 2011 ([S02](../../SOURCES.md#s02)), and human `.ann` endpoints can reflect masking rather than true vocal termination. Within-file peer matching and relative semitone thresholds mitigate equipment gain/bandpass offsets, but cannot remove annotation truncation.

### Next decisive test

Score the exact frozen script (`experiments/h15_whistle_ending.py`) unchanged on `S02` DCLDE 2025 revised annotations (`annotations2025/`) and on a larger multi-day wild bottlenose collection (such as Sarasota [S04](../../SOURCES.md#s04) with permission, or another open wild contour archive with 20+ independent recording days) to test whether the wild matched-peer lift clears a 95% cluster CI above zero across both sites and seasons. In parallel, test on `S01` (`labels.csv`) whether another dolphin's reply onset clusters more tightly after a triggered `3.0 st` ending drop than after unmatched timing.

**H24 follow-up (2026-12-22).** The listener-timing version of this test was
run on S01 labels in [T02](whistle-replies.md#ending-drop-cue-h24-2026-12-22):
after a signature whistle with the frozen 3.0-semitone drop, a different
signature type did not start 0.5–2.0 s after offset more often than after a
comparable non-drop whistle (adjusted RD −0.0034, 95% CI −0.0244 to +0.0187;
plan verdict failed for a ≥+0.03 turn-yielding lift). H15's drop therefore
remains a production-side ending forecast on current evidence, not a shown
listener-facing cue.

## H27 multi-ocean & cross-species expansion (2026-12-22)

**Verdict: inconclusive** (pre-registered `S05` power gate failed: `231` eligible, only `5` matched vs `>= 30` required; `5 of 7` primary criteria passed). Plan committed before scoring any `S02-2025`, `S05`, or non-bottlenose `S02` contour: [h27-wild-whistle-ending-expansion-plan.md](../../experiments/h27-wild-whistle-ending-expansion-plan.md) (`7d19dd8`). Frozen script: [h27_wild_whistle_ending_expansion.py](../../experiments/h27_wild_whistle_ending_expansion.py) (`c3ad341`, float64 recount assertion tolerance `1e-9` in `4a3836b`). Two consecutive runs were bit-for-bit identical apart from `runtime_s` (`66.16 s`), and all five zero-shared-code plain-Python recounts matched exact integers and peer expectations (`max_diff <= 1.93e-12`).

### Primary wild bottlenose expansion (`S02-2025` revised + `S05` Fremantle + non-overlapping 3-ocean pool)

| Collection | Eligible | Issued | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Hazard | Equal-group obs vs peer (lift) | Non-ceiling (`<P90`) lift (n) |
| --- | ---: | ---: | ---: | --- | --- | --- | ---: | --- | --- |
| `S02-2011 dev` (ref, 11f) | 1,846 | 780 | 733 | 38.9% (285/733) | 33.9% (248.50) | +5.0 pp (-0.2 to +9.6 pp) | 37.8% | 36.9% vs 34.8% (+2.2 pp, 9g) | +5.1 pp (720) |
| `S02-2011 eval` (ref, 6f) | 1,486 | 635 | 604 | 40.1% (242/604) | 36.3% (219.33) | +3.8 pp (-2.5 to +8.3 pp) | 37.1% | 39.0% vs 35.3% (+3.7 pp, 6g) | +3.3 pp (588) |
| **`S02-2025 dev` (untouched, 10f)** | 1,677 | 697 | 645 | **35.8% (231/645)** | **32.5% (209.83)** | **+3.3 pp (-2.2 to +8.8 pp)** | **35.5%** | **37.9% vs 35.5% (+2.4 pp, 8g)** | **+3.6 pp (630)** |
| `S02-2025 dev palmyra` (5f) | 526 | 299 | 277 | 37.9% (105/277) | 30.0% (83.17) | +7.9 pp (+1.5 to +11.6 pp) | 37.3% | 38.9% vs 33.1% (+5.8 pp, 5g) | +7.9 pp (277) |
| `S02-2025 dev socal` (3f) | 1,151 | 398 | 368 | 34.2% (126/368) | 34.4% (126.67) | -0.2 pp (-5.6 to +0.8 pp) | 34.5% | 36.3% vs 39.6% (-3.3 pp, 3g) | +0.2 pp (353) |
| **`S05 Fremantle` (untouched, WA)** | 231 | 8 | 5 | 20.0% (1/5) | 6.7% (0.33) | +13.3 pp (1 day only) | 51.1% | 20.0% vs 6.7% (+13.3 pp, 1g) | +13.3 pp (5) |
| **Untouched wild BN (`S02-2025 + S05`)** | 1,908 | 705 | 650 | 35.7% (232/650) | 32.3% (210.17) | +3.4 pp (-1.1 to +8.6 pp) | 36.8% | 35.9% vs 32.3% (+3.6 pp, 9g) | +3.7 pp (635) |
| **3-ocean wild BN (`eval + 2025 + S05`)** | 3,394 | 1,340 | 1,254 | **37.8% (474/1,254)** | **34.3% (429.50)** | **+3.5 pp (+0.2 to +7.3 pp)** | **36.9%** | **37.2% vs 33.5% (+3.6 pp, 15g)** | **+3.5 pp (1,230)** |
| 3-ocean region: Palmyra (8f) | 1,390 | 656 | 617 | 38.6% (238/617) | 32.7% (202.00) | +5.8 pp (+2.0 to +9.3 pp) | 36.4% | 39.1% vs 34.0% (+5.1 pp, 8g) | +5.9 pp (615) |
| 3-ocean region: SoCal (6f) | 1,773 | 676 | 632 | 37.2% (235/632) | 35.9% (227.17) | +1.2 pp (-5.5 to +7.0 pp) | 36.0% | 37.4% vs 37.4% (+0.0 pp, 6g) | +1.1 pp (611) |

- **What holds:** `S02-2025` revised annotations preserve H15's wild lift (`+3.3 pp`, `8/8` LOFO positive, `5/8` files win) and reproduce the exact 2011 regional split (`Palmyra +7.9 pp`, 95% CI `+1.5 to +11.6 pp`; `SoCal -0.2 pp`). Pooling all non-overlapping wild bottlenose files/days (`15` groups, `1,254` matched) clears zero on all three bootstrap CIs: cluster CI **`+0.2 to +7.3 pp`**, equal-group CI **`+0.1 to +7.2 pp`**, within-group whistle CI **`+0.5 to +6.6 pp`**, with `15/15` leave-one-group-out folds positive (`+2.7 to +4.5 pp`), `10/15` groups winning, and `Delta = 160 ms` strengthening to `+4.2 pp` (95% CI `+0.5 to +8.5 pp`).
- **Why H27 is `inconclusive` (and why `PATTERN` stays `2/4 held`):**
  1. **Real regional asymmetry inside `S02`:** The 3-ocean wild bottlenose lift is driven strongly by **Palmyra Atoll** (`+5.8 pp`, 95% CI `+2.0 to +9.3 pp`, 8 files), whereas **Southern California Bight** is weak/uncertain (`+1.2 pp`, 95% CI `-5.5 to +7.0 pp`, equal-file `+0.0 pp`, 6 files).
  2. **Why `S05` Fremantle yielded only 8 triggers (5 matched on 1 day):** Frozen `H25 T5` traced `327/336` clips (`97.3%`; `99.4%` of Grades 2–3) and produced `231` eligible `>= 200 ms` contours (`Dur MAE 0.112 s`, `rho = +0.497`, `f_min MAE 1,402 Hz`). Post-hoc audit of Marley et al.'s hand-measured spreadsheet revealed two structural facts: (a) **biological repertoire limit** — `266/301` (`88.4%`) of `>= 200 ms` Fremantle *Tursiops aduncus* whistles rise `>= +3.0 st` from start to end, while only `6` (`2.0%`) end `>= 3.0 st` below start and `19` (`6.3%`) ever dip `>= 3.0 st` below start, so a `3.0 st` drop-below-opening rule abstains on `>93%` of Fremantle whistles even under hand measurement; and (b) **overlapping padded `.wav` clips** — each `S05` clip includes `~1–2 s` of surrounding harbour audio containing up to `7` whistles, so purely acoustic strongest-contour selection re-traces the same loud neighboring whistle across adjacent clips in a bout (now documented in [S05](../../SOURCES.md#s05)).

### Secondary: Cross-species wild delphinids (`S02-2011`, 48 untouched files, 4 species, 3 oceans)

| Species (files, region) | Eligible | Issued | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Hazard | Equal-group obs vs peer (lift) | Non-ceiling (`<P90`) lift (n) |
| --- | ---: | ---: | ---: | --- | --- | --- | ---: | --- | --- |
| `common` (22f, SoCal/E. Pacific) | 5,128 | 980 | 933 | 36.9% (344/933) | 38.5% (358.83) | -1.6 pp (-5.5 to +2.1 pp) | 37.6% | 36.3% vs 35.5% (+0.8 pp, 18g) | -1.3 pp (891) |
| `spinner` (12f, Palmyra/C. Pacific) | 2,503 | 297 | 259 | 32.0% (83/259) | 30.8% (79.83) | +1.2 pp (-3.9 to +6.1 pp) | 27.2% | 29.2% vs 32.0% (-2.8 pp, 11g) | +1.2 pp (254) |
| **`melon-headed` (12f, Palmyra/C. Pacific)** | 3,245 | 496 | 462 | **58.7% (271/462)** | **52.1% (240.50)** | **+6.6 pp (+2.9 to +10.5 pp)** | **51.0%** | **57.9% vs 50.3% (+7.6 pp, 12g)** | **+6.9 pp (427)** |
| `spotted` (2f, AMAPPS/W. Atlantic) | 270 | 20 | 14 | 28.6% (4/14) | 39.3% (5.50) | -10.7 pp (-15.0 to +0.0 pp) | 50.7% | 35.0% vs 42.5% (-7.5 pp, 2g) | -5.6 pp (12) |
| **All non-bottlenose wild (48f, 4 spp)** | 11,146 | 1,793 | 1,668 | 42.1% (702/1,668) | 41.0% (684.67) | +1.0 pp (-1.9 to +4.0 pp) | 38.4% | 40.4% vs 39.0% (+1.4 pp, 43g) | +1.1 pp (1,609) |

- **Cross-species takeaway:** H15's `3.0 st` downward-drop ending forecast is **not** a uniform Delphinidae law (`+1.0 pp` across 48 non-bottlenose files, CI `-1.9 to +4.0 pp`). Instead it shows a sharp **site/species divergence**: strong positive transfer in **Palmyra melon-headed whales** (`+6.6 pp`, 95% CI `+2.9 to +10.5 pp`, beats hazard `51.0%`) alongside Palmyra bottlenose (`+5.8 pp`, 95% CI `+2.0 to +9.3 pp`), versus flat/negative results in **Southern California common dolphins** (`-1.6 pp`, CI `-5.5 to +2.1 pp`) and weak/uncertain results in SoCal bottlenose (`+1.2 pp`) and Palmyra spinners (`+1.2 pp`).
- **Universal T-1374 continuity across all 5 species and 4 oceans:** In contrast to the repertoire-dependent `3.0 st` ending drop, local 60 ms slope continuity without clock-like negative compensation (`D = rho1 - rho2 > 0`) holds in **100% of groups across every species and ocean tested**: `S02-2025 dev` (`D = +0.274`, `8/8`), `S05 Fremantle` (`D = +0.314`, `5/5`), `3-ocean wild BN` (`D = +0.274`, `19/19`), `common` (`+0.230`, `18/18`), `spinner` (`+0.177`, `11/11`), `melon-headed` (`+0.191`, `12/12`), and `spotted` (`+0.311`, `2/2`) — `62/62` wild files/days positive (`9,352` non-bottlenose + `2,880` wild bottlenose contours `>= 240 ms`).
- **New counterexamples (H27):** Longest post-trigger continuations on `S02-2025` (`palmyra092007FS192-070924-205305.ann` `uid=4667`, continued `2,020 ms`; `Qx-Tt-SCI0608-N1-060814-123433.ann` `uid=3560`, continued `1,920 ms`) and non-bottlenose (`Qx-Dc-SC03-TAT09-060516-173000.ann` `uid=6892`, continued `1,940 ms`); negative-lift `S02-2025` files (`Qx-Tt-SCI0608-Ziph-060819-074737.ann` `-5.6 pp`, `Qx-Tt-SCI0608-N1-060814-121518.ann` `-5.3 pp`, `palmyra102006-061030-230343_4.ann` `-4.8 pp`); and `17/43` negative-lift non-bottlenose files (e.g., `Qx-Dd-SCI0608-Ziph-060817-100219.ann` `-12.6 pp`, `56/135` vs `73.00` expected).
