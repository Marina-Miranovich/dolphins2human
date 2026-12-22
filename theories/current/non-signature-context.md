---
id: NEW-non-signature-context
title: Non-signature context, when and where do OpenWhistle's non-signature whistles happen?
needs: Sessions annotated without gaps (every whistle in a fixed stretch labeled, or a note of which stretches were skipped) plus a behavior or activity log per session, so that "NSWs cluster in some sessions" can be told apart from "annotators labeled more in some sessions" and from "some animals were near the hydrophone".
---
# Non-signature context (NEW, beside T03)

**Stage:** [PATTERN](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. Tested twice on OpenWhistle: H11 (2026-12-22, **inconclusive**) found that non-signature whistles are strongly concentrated in a minority of sessions (also inside 3 of 4 labeling-rate quartiles), but do not sit in denser stretches than signature whistles of the same sessions, and 6 of 7 signature types are concentrated by the same test; H13 (2026-12-22, **inconclusive**) tested whether `NSW_1` bouts start right after `SW_Dana` on the 116 held-out `validation + test` sessions and found only 2 preceded bouts (1 an 83%-overlapping box, 0 in validation, failing the local shift null and specificity CI), while the reverse direction (`NSW_1 -> SW_Dana`) occurred 5 times (100th percentile on both circular and local nulls).

OpenWhistle labels 8,354 whistles from 261 sessions into seven signature types and three non-signature types, NSW_1 (658), NSW_2 (27) and NSW_3 (45) ([S01](../../SOURCES.md#s01)). [T03 · Copies](copies.md) asked whether an NSW type copies one dolphin's signature. This track asks the simpler question first: when and next to what do they happen, and what do they look like to the eye.

Plan, committed before any session table, neighbor table or spectrogram was made: [h11-non-signature-context-plan.md](../../experiments/h11-non-signature-context-plan.md). Script: [h11_non_signature_context.py](../../experiments/h11_non_signature_context.py). Hand codes: [h11-nsw-reading.csv](../../experiments/h11-nsw-reading.csv). Method rule for the round: no classifier, embedding or trained model, and the dataset's own pitch tracks (`f0.csv`) were not used. Everything below is counts, permutations and spectrograms read by eye.

## The question

Are NSWs "event whistles": concentrated in a minority of sessions and, inside a session, sitting in dense stretches with many other labeled whistles of several types, more than signature whistles of the same sessions?

Rivals named in the plan: (a) annotation coverage, NSWs appear where annotators labeled more of everything; (b) NSWs are spread like signature whistles and carry no timing pattern.

## Result 2026-12-22

**Verdict: inconclusive** by the plan's rules. Concentration (1) holds and holds in 3 of 4 coverage quartiles, but local density (2) does not hold. Supported needed both; refuted needed neither.

Unit: one labeled whistle; sessions are the unit for concentration and for the sign test. All three published splits are used together because nothing is fitted.

### (1) Concentration across sessions

Null: keep every session's number of labeled whistles and permute the NSW/SW label across all 8,354 whistles, 2,000 times.

| Statistic | Observed | Null median | Null 97.5th | Percentile |
| --- | ---: | ---: | ---: | ---: |
| Share of NSWs in the top 20% of sessions (52 of 261) | **0.768** (561 of 730) | 0.540 | 0.568 | 100.0 |
| Variance of per-session NSW share | **0.02082** | 0.00839 | 0.01530 | 100.0 |
| Sessions with at least one NSW (not in the rule) | 133 of 261 | 202 | | |

Both statistics are above every null replicate. NSWs are in fewer sessions than chance would spread them over, and pile up in some: the top sessions are Exp_11_Mar_2020_1145am (26 NSW of 59 labeled), Exp_17_Dec_2019_1245pm (26 of 33) and Exp_08_Feb_2020_1345pm (24 of 39).

![Per-session NSW counts against the null](../../assets/figures/h11/session-counts-vs-null.png)

**The same test on every type (exploratory).** This is the main caution on reading (1):

| Type | Whistles | Top-20% share (null 97.5th) | Variance percentile | Concentrated by the rule |
| --- | ---: | --- | ---: | --- |
| NSW_1 | 658 | 0.810 (0.574) | 99.8 | yes |
| NSW_2 | 27 | 1.000 (1.000) | 78.4 | no |
| NSW_3 | 45 | 1.000 (1.000) | 85.5 | no |
| SW_Dana | 335 | 0.699 (0.636) | 94.9 | no |
| SW_Luna | 2934 | 0.709 (0.510) | 100.0 | yes |
| SW_Nana | 521 | 0.722 (0.593) | 100.0 | yes |
| SW_Neo | 2239 | 0.677 (0.517) | 100.0 | yes |
| SW_Nikita | 888 | 0.670 (0.555) | 100.0 | yes |
| SW_Shy | 81 | 0.963 (0.938) | 100.0 | yes |
| SW_Yosefa | 626 | 0.626 (0.577) | 100.0 | yes |

Six of seven signature types are concentrated by the same rule. Session-to-session swings in which types get labeled are the normal state of this dataset (which animals were near the hydrophone, which stretches were annotated), so concentration does not set NSWs apart. NSW_2 and NSW_3 are too rare for this test: with 27 and 45 whistles all of them fit in 52 sessions under any shuffle, so the top-20% share is 1.000 in data and null alike.

### (2) Local density

For each whistle, the number of other labeled whistles starting within ±10 s (n10) and the number of distinct types among them (k10). Per session, median for its NSWs against median for its signature whistles, over the 133 sessions that have both.

| Measure | NSW higher | NSW lower | Tied | Share higher (need 0.65) | Sign test, two-sided p | Holds |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| n10 (verdict) | 50 | 63 | 20 | **0.376** | 0.259 | no |
| k10 | 40 | 48 | 45 | 0.301 | 0.456 | no |

Pooled medians are the same for both (n10 = 3, k10 = 1). If anything NSWs sit in slightly sparser stretches. By type: NSW_1 median n10 3 (mean 3.31), NSW_2 median 1 (mean 1.78), NSW_3 median 0 (mean 1.38). NSW_3 is usually the only labeled whistle within ±10 s.

### Coverage check (rival a)

Sessions with NSWs have more labeled whistles per minute of recording: median 0.667 per minute (IQR 0.420 to 1.100) against 0.285 (IQR 0.109 to 0.475) in the 128 sessions without; permutation p below 1 in 2,000. Labels also run further into the recording in sessions with NSWs (last labeled onset at a median 0.86 of the recording against 0.66; exploratory). The labels of 77 of 261 sessions stop before half the recording. So rival (a) is real: part of "which sessions have NSWs" is "which sessions were labeled more".

Repeating (1) inside quartiles of labeling rate, with the null permuting labels only within the quartile:

| Quartile (labeled per min) | Sessions | NSW / labeled | Top-20% share (null 97.5th) | Variance (null 97.5th) | Holds |
| --- | ---: | --- | --- | --- | --- |
| 1 (0.017 to 0.200) | 66 | 23 / 370 | 1.000 (0.870) | 0.02537 (0.04150) | no |
| 2 (0.218 to 0.473) | 68 | 91 / 1254 | 0.802 (0.527) | 0.01795 (0.00529) | yes |
| 3 (0.480 to 0.800) | 64 | 290 / 2157 | 0.590 (0.369) | 0.02682 (0.00485) | yes |
| 4 (0.818 to 3.545) | 63 | 326 / 4573 | 0.623 (0.429) | 0.00899 (0.00140) | yes |

Concentration survives among sessions labeled at a similar rate (3 of 4 quartiles, exactly the number the plan asked for). The lowest quartile has too few NSWs (23) to tell. Coverage explains some of the spread, not all of it.

### When: time of day and month (described, not in the verdict)

Session start hour comes from the session name, which is when the recording started, not when the whistle happened.

| Start hour | Sessions | With NSW | Labeled | NSW | NSW share |
| --- | ---: | ---: | ---: | ---: | ---: |
| 08 | 23 | 5 | 247 | 16 | 0.065 |
| 09 | 38 | 19 | 1178 | 109 | 0.093 |
| 10 | 22 | 13 | 948 | 72 | 0.076 |
| 11 | 41 | 31 | 1325 | 172 | 0.130 |
| 12 | 32 | 20 | 1229 | 120 | 0.098 |
| 13 | 45 | 32 | 2087 | 199 | 0.095 |
| 15 | 52 | 12 | 1288 | 41 | **0.032** |
| other (00, 05, 06, 07, 17, 19) | 8 | 1 | 52 | 1 | |

![NSW share by start hour](../../assets/figures/h11/time-of-day.png)

Late-morning and midday sessions (11:45 to 13:45) carry the most NSWs. Sessions starting at 15:45 have them in 12 of 52 against 121 of 209 for all others (exploratory, not planned). This is the clearest "when" pattern here, but the data cannot say why: the 15:45 slot may differ in activity, staff presence, feeding, tide or annotation effort, and none of these is recorded in the labels.

| Month | Sessions | With NSW | Labeled | NSW | NSW share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nov 2019 | 55 | 23 | 1173 | 136 | 0.116 |
| Dec 2019 | 46 | 28 | 1899 | 150 | 0.079 |
| Jan 2020 | 72 | 40 | 2733 | 192 | 0.070 |
| Feb 2020 | 56 | 27 | 1666 | 138 | 0.083 |
| Mar 2020 | 32 | 15 | 883 | 114 | 0.129 |

No trend across the four months. NSW_1 appears on 56 days in 115 sessions and no session holds more than 4% of it; NSW_2 on 13 days in 17 sessions; NSW_3 on 20 days in 27 sessions. All three types recur across the whole period, so none is a one-day event.

### Next to what (described, not in the verdict)

**NSWs come in runs of their own type.** For 473 of 658 NSW_1 whistles (0.72) the nearest labeled whistle in time is another NSW_1, against 0.25 when labels are permuted within sessions (1,000 shuffles, all above none). NSW_2 (5 of 27) and NSW_3 (9 of 45) also repeat more than chance. Signature types do the same (Luna 0.81, Neo 0.79 against about 0.55 and 0.52 under the shuffle). In timing, NSW_1 behaves like a signature type: it is produced in bouts of repeats.

**Which other types sit next to them.** Null: keep the NSW type's whistles fixed and permute every other label within its session (1,000 times). Observed count against null mean, percentile in brackets (columns for the other NSW types are in the script output):

| NSW | Dana | Luna | Nana | Neo | Nikita | Shy | Yosefa |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NSW_1 (185 non-self) | **16 vs 7.0 (100)** | 94 vs 73.6 (100) | 6 vs 13.4 (1) | 21 vs 38.8 (0) | 29 vs 28.8 (47) | 2 vs 2.1 (37) | 15 vs 18.5 (16) |
| NSW_2 (22 non-self) | 1 vs 0.8 | 6 vs 6.2 | 1 vs 1.2 | 7 vs 7.0 | 2 vs 1.9 | 2 vs 0.5 (92) | 2 vs 2.1 |
| NSW_3 (36 non-self) | **7 vs 1.6 (100)** | 8 vs 12.7 (2) | 2 vs 2.7 | 9 vs 9.0 | 2 vs 4.4 (4) | 1 vs 0.5 | 2 vs 1.8 |

NSW_1 and NSW_3 sit next to SW_Dana more than within-session composition predicts (about twice and four times), NSW_1 also next to Luna more and next to Neo and Nana less. These are the same two NSW types that H7 found closest to Dana in contour. The counts are small (16 and 7) and Dana is not one of the five animals our source note names for the pod (Luna, Nana, Nikita, Neo, Yosefa), so this is a lead, not a finding: "a whistle shaped like Dana's appears near Dana's signature" fits copying, but it also fits one animal producing both, or annotators assigning ambiguous downsweeps to one label or the other within a stretch.

![The session with most NSWs](../../assets/figures/h11/dense-session-timeline.png)

The session with most NSWs (Exp_11_Mar_2020_1145am) shows the pattern: a run of NSW_1 in the first minute, two more short runs before minute 3, among scattered signature whistles of five types, and no labels after minute 17 of a 55-minute recording.

## What they look like

Spectrograms computed here (numpy STFT, Hann 512, hop 128, each frame minus its median over frequency, dB re the clip maximum above 3 kHz, -35 to 0 dB), all tiles on the same axes: 0 to 2.3 s, 0 to 22 kHz. I looked at 48 random NSW_1 clips, all 27 NSW_2 and all 45 NSW_3, and 6 random clips of each signature type for comparison (42 in all), and hand-coded each tile (shape, rough start and end frequency, legibility) before computing any automatic measure. Codes are rough readings off a small tile: frequencies to about ±1 kHz.

| Type | Tiles | Shapes (hand codes) | Median start / end (kHz, readable tiles) | Faint or unreadable |
| --- | ---: | --- | --- | ---: |
| NSW_1 | 48 | downsweep 24, plateau then drop 18, hump then drop 2, unclear 4 | 12.0 / 7.5 | 14 |
| NSW_2 | 27 | unclear 11, upsweep 6, hump 5, flat 2, multi-element 2, downsweep 1 | 8.0 / 9.5 | 16 |
| NSW_3 | 45 | downsweep 32, plateau then drop 3, hump then drop 2, drop then flat 2, upsweep 2, hump 1, flat 1, unclear 2 | 16.0 / 6.0 | 12 |

**NSW_1, a mid-frequency falling whistle with a sharp end.** Starts around 11 to 14 kHz, often with a short rise or hook, then a flat or slowly falling stretch near 10 to 12 kHz, then a steep fall to 3 to 8 kHz; about 0.3 to 0.9 s long. Very consistent across tiles: no NSW_1 tile rises or loops. Compared with SW_Dana it is the same direction but starts lower (Dana starts near 16 to 17 kHz and glides smoothly to about 8 kHz over about 1 s) and ends with a sharper drop.

![NSW_1 contact sheet](../../assets/figures/h11/sheet-nsw1a.png)

**NSW_2, a grab bag of short, often faint whistles.** Many tiles show only a short smear under 0.3 s; the readable ones split into short upsweeps (for example 5 to 9 kHz), humps that rise to 11 to 13 kHz and fall back, and two flat or wavy whistles near 10 to 11 kHz with repeated elements. I could not see one shape that defines it; it reads as "non-signature whistles that are not NSW_1 or NSW_3" more than as one call. All 27 carry the same dataset subtype (90).

![NSW_2 contact sheet](../../assets/figures/h11/sheet-nsw2a.png)

**NSW_3, a high, steep downsweep.** Most tiles start near 15 to 21 kHz and fall steeply to 4 to 8 kHz within 0.2 to 0.6 s, sometimes after a brief high plateau or a short rise to 17 to 19 kHz. Two tiles drop and then hold a long flat tone near 7 kHz (an L shape). Four tiles are long smooth downsweeps from about 15 to about 8 kHz that look much like SW_Dana. So NSW_3 is mostly "steeper and higher than NSW_1", with a Dana-like minority.

![NSW_3 contact sheet](../../assets/figures/h11/sheet-nsw3a.png)

Signature types on the same axes, for comparison: Dana long smooth downsweeps (6 of 6), Nana and Yosefa upsweeps (6 and 5 of 6), Neo flat or stepped tones near 11 and 7 kHz (5 of 6), Shy humps near 11 to 12 kHz (5 of 6), Luna multi-part whistles with a high segment near 17 kHz and a low falling part (5 of 6), Nikita mixed.

![Signature comparison sheet](../../assets/figures/h11/sheet-signaturea.png)

All sheets: [NSW_1 a](../../assets/figures/h11/sheet-nsw1a.png), [b](../../assets/figures/h11/sheet-nsw1b.png), [c](../../assets/figures/h11/sheet-nsw1c.png); [NSW_2 a](../../assets/figures/h11/sheet-nsw2a.png), [b](../../assets/figures/h11/sheet-nsw2b.png); [NSW_3 a](../../assets/figures/h11/sheet-nsw3a.png), [b](../../assets/figures/h11/sheet-nsw3b.png), [c](../../assets/figures/h11/sheet-nsw3c.png); [signature a](../../assets/figures/h11/sheet-signaturea.png), [b](../../assets/figures/h11/sheet-signatureb.png), [c](../../assets/figures/h11/sheet-signaturec.png). Tile-to-clip index: [sheet-index.csv](../../assets/figures/h11/sheet-index.csv).

**Automatic check, done after the hand codes (exploratory).** A simple spectral-peak track (strongest bin from 3 to 22 kHz per frame, after removing each frame's and each frequency row's median, frames within 15 dB of the clip maximum) on every NSW clip and 100 random clips per signature type: NSW_1 falls by more than 2 kHz in 79% of clips (median start 11.6, end 6.7 kHz), NSW_3 in 67%, NSW_2 in 22% (rises in 41%). It agrees with the eye on direction and on the signature types (Dana falls 78%, Nana rises 54%, Yosefa 51%) but puts NSW_3's start at a median 10.7 kHz against about 16 kHz by eye: the steep high onsets are short and faint and the tracker misses them. A first version without the row-median step followed steady 3 to 6 kHz noise bands (Nana came out flat) and was discarded.

## Counterexamples

- Density runs the wrong way in 63 of 133 sessions (NSW in sparser stretches than signature whistles of the same session).
- The lowest coverage quartile does not show concentration (23 NSWs in 66 sessions).
- Dana, the signature type NSW_1 and NSW_3 most resemble and sit next to, is itself not concentrated by the rule (variance at the 94.9th percentile).
- NSW_1 tiles 1b-01 and 1b-02 show the whistle only in the last half of the clip, so the clip bounds are not always tight to the visible whistle.
- 4 of 48 NSW_1 tiles and 11 of 27 NSW_2 tiles showed no readable contour at this resolution.

## What the data can't answer

- **Who made an NSW.** Labels say which type a whistle is, not who produced it. "NSW_1 near Dana" cannot separate copying from self-production or from labeling habits.
- **Silence.** Labels skip many whistles, and in 77 sessions they stop before half the recording. A missing label is not silence, so the density measure counts labeled neighbors only.
- **Behavior.** There is no activity, feeding or staff log in the labels, so the 15:45 dip and the session concentration have no explanation here.
- **How the NSW types were defined.** If annotators grouped "falling whistles that are not quite Dana" into NSW_1, the shape description partly restates the labeling rule. The OpenWhistle annotation notes should be checked (same open item as T03).
- **Hand codes are one reader's.** No second coder; frequencies read off small tiles.

## H13: do `NSW_1` bouts start right after `SW_Dana`? (2026-12-22)

**Verdict: inconclusive** by the pre-registered plan's rules.

Plan, committed before any `validation` or `test` row was inspected: [h13-nsw1-after-dana-plan.md](../../experiments/h13-nsw1-after-dana-plan.md). Script, frozen and committed before scoring held-out splits: [h13_nsw1_after_dana.py](../../experiments/h13_nsw1_after_dana.py). Method rule: `labels.csv` timestamps and labels only (S01 revision `1026daf811`, SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`); no classifier, embedding, trained model, audio, or `f0.csv`.

### Parameter freeze on `train` (145 sessions)

Consecutive `NSW_1` whistles in `train` (460 whistles in 76 sessions; 384 consecutive pairs) have median offset-to-onset gap 1.98 s (IQR 0.33 to 28.19 s), with density dropping sharply past 2–5 s. Grouping consecutive `NSW_1` whistles whenever `onset[i] - running_max_offset <= G` with **`G = 5.0 s`** collapses 460 train whistles into 240 bouts (mean 1.92 whistles/bout; 46 sessions contain both `NSW_1` and `SW_Dana`). Comparing `W in {2, 5, 10}` s on those 46 train sessions selected **`W = 2.0 s`**, where `SW_Dana` achieved its highest smoothed circular excess ratio (`R_circ = 5.54` vs `4.99` at 5 s and `4.84` at 10 s), highest smoothed local excess ratio (`R_loc = 2.99` vs `2.22` and `1.91`), and highest local-shift percentile (`98.9th` vs `96.0th` and `96.9th`), matching H6/H10's 2 s window.

### Primary result on `validation + test` pooled (116 held-out sessions, scored once)

Unit: one `NSW_1` bout onset (`G = 5.0 s`) for trigger counts; one session for circular shifts (`[0, R)`), local co-activity shifts (`±5` to `±60 s`, preserving minute-scale co-activity), 2,000-draw session bootstrap CIs, and leave-one-session-out sensitivity. Trigger condition: at least one whistle of trigger set `T` in the same session with `sw_on < b_on <= sw_off + 2.0 s`.

Held-out counts: 198 `NSW_1` whistles in 39 of 116 sessions collapse into 98 bouts (median size 1.0, mean 2.02, 44 multi-whistle); 100 `SW_Dana` whistles appear in 43 sessions. **18 held-out sessions** (10 `validation`, 8 `test`) contain both `NSW_1` and `SW_Dana`, holding 50 `SW_Dana` whistles and 46 `NSW_1` bouts.

**Same-session comparison on the 18 `SW_Dana`-qualifying held-out sessions:**

| Trigger | Sess | SW | Bouts | Obs | E_circ | Circ 97.5th | Circ pct | R_circ | Loc mean | Loc 97.5th | Loc pct | R_loc | Obs/100 SW | Exc/100 SW |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SW_Dana | 18 | 50 | 46 | **2** | 0.11 | 1.0 | 99.4 | 4.12 | 0.35 | 2.0 | 95.5 | 2.93 | 4.00 | +3.79 |
| SW_Luna | 18 | 284 | 46 | 4 | 0.70 | 3.0 | 98.7 | 3.75 | 2.65 | 6.0 | 72.7 | 1.43 | 1.41 | +1.16 |
| SW_Nana | 13 | 56 | 30 | 0 | 0.10 | 1.0 | 0.0 | 0.84 | 0.19 | 1.0 | 0.0 | 0.73 | 0.00 | -0.17 |
| SW_Neo | 14 | 135 | 36 | 0 | 0.28 | 2.0 | 0.0 | 0.64 | 0.50 | 2.0 | 0.0 | 0.50 | 0.00 | -0.21 |
| SW_Nikita | 14 | 73 | 36 | 1 | 0.16 | 1.0 | 87.5 | 2.29 | 0.58 | 3.0 | 57.4 | 1.38 | 1.37 | +1.16 |
| SW_Shy | 4 | 11 | 12 | 0 | 0.02 | 1.0 | 0.0 | 0.96 | 0.02 | 0.0 | 0.0 | 0.96 | 0.00 | -0.21 |
| SW_Yosefa | 17 | 78 | 43 | 0 | 0.19 | 1.0 | 0.0 | 0.72 | 0.36 | 2.0 | 0.0 | 0.58 | 0.00 | -0.25 |
| Other6_pooled | 18 | 637 | 46 | 4 | 1.36 | 4.0 | 94.5 | 2.43 | 4.09 | 8.0 | 40.6 | 0.98 | 0.63 | +0.42 |

Across **all 39 held-out `NSW_1` sessions** (each type on its own qualifying subset), `SW_Luna` (12 obs vs `E_circ = 1.08`, `R_circ = 7.92`, `100.0th` circular, `99.7th` local) and `SW_Nikita` (3 obs vs `0.29`, `R_circ = 4.45`, `99.5th` circular, `88.6th` local) exceed `SW_Dana` on `R_circ` (`SW_Dana` ranks #3/7 across all held-out `NSW_1` sessions, though #1/7 on same-session `R_circ`, `R_loc`, and `exc/100 SW`).

**Session-bootstrap 95% CIs (2,000 draws over the 18 qualifying held-out sessions):**

- `SW_Dana` triggered bouts: **2** (95% CI `0.0` to `5.0`)
- `SW_Dana` excess trigger rate per 100 whistles: **+3.79** (95% CI `-0.28` to `+8.82`)
- `Other6_pooled` excess trigger rate per 100 whistles: **+0.42** (95% CI `-0.20` to `+1.45`)
- Difference `delta_exc_rate` (`SW_Dana` minus `Other6_pooled`): **+3.37** per 100 whistles (95% CI **`-0.95` to `+8.43`**, crosses zero)
- `SW_Dana` `R_circ`: **4.12** (95% CI `0.79` to `9.35`) vs `Other6_pooled` `R_circ`: **2.43** (95% CI `0.29` to `6.15`); difference `+1.69` (95% CI `-3.59` to `+7.76`)

**Verdict check against the plan:**

- Qualifying sessions `>= 10`: **yes** (18)
- (C1) `obs(SW_Dana) > circ_p975`: **yes** (`2 > 1.0`, `99.4th` pct)
- (C2) `obs(SW_Dana) > loc_p975`: **no** (`2 <= 2.0`, `95.5th` pct)
- (C3) `R_circ(SW_Dana) > R_circ(Other6_pooled)` and `delta_exc_rate` 95% CI `> 0`: **no** (CI `-0.95` to `+8.43` crosses 0)
- Overlap share `<= 0.50`: **yes** (`1/2 = 0.500`, right on the boundary)

Because (C1) passed while (C2) and (C3) failed (and point estimates still favored `SW_Dana` over `Other6_pooled`), the pre-registered verdict is **inconclusive**.

### Mandatory rival diagnostics (held-out)

1. **Overlap / box-sharing check:** Only 2 `SW_Dana -> NSW_1` bout onsets exist in all 116 held-out sessions, and **1 of the 2 (50.0%) is a heavily overlapping box pair**:
   - `Exp_16_Dec_2019_1345pm` (`test`): `SW_Dana` idx 181 (`1151.22–1152.14 s`) and `NSW_1` idx 1068 (`1151.65–1152.24 s`, single-whistle bout), gap **`-0.485 s`**, sharing **83%** of the shorter box.
   - `Exp_08_Feb_2020_1045am` (`test`): `SW_Dana` idx 256 (`3220.95–3222.32 s`) followed by `NSW_1` idx 383 (`3223.55–3225.96 s`, 2-whistle bout), gap **`+1.228 s`**, zero overlap.
   Thus there is only **1 cleanly separated `SW_Dana -> NSW_1` bout onset** in the entire held-out dataset.
2. **Directionality / asymmetry:** On the same 18 held-out sessions, the **reverse** order is more than twice as common as the forward order and beats both nulls at the 100th percentile:

| Direction | Observed | Circ mean | Circ 97.5th | Circ pct | Loc mean | Loc 97.5th | Loc pct | Forward share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forward: `SW_Dana -> NSW_1` bout start | 2 | 0.11 | 1.0 | 99.4 | 0.35 | 2.0 | 95.5 | — |
| Reverse (end): `NSW_1` bout end `-> SW_Dana` | **5** | 0.10 | 1.0 | 100.0 | 0.32 | 2.0 | 100.0 | **0.286** (2/7) |
| Reverse (start): `NSW_1` first whistle `-> SW_Dana` | **5** | 0.10 | 1.0 | 100.0 | 0.36 | 2.0 | 100.0 | **0.286** (2/7) |

   Together with `train` (forward 4 vs reverse 3 at `W = 2 s`), held-out asymmetry runs *against* one-way `SW_Dana -> NSW_1` triggering (forward share `0.286`) and points instead toward shared bouts, reverse ordering (`NSW_1 -> SW_Dana`), or boundary/label confusion between two falling downsweep types.
3. **Split breakdown and leave-one-session-out sensitivity:** All 2 held-out triggers fall in `test` (8 sessions, 27 `SW_Dana`, 18 bouts); `validation` has **0** triggers across 10 qualifying sessions (23 `SW_Dana`, 28 bouts, `R_circ = 0.89` vs `Other6_pooled = 2.64`). Dropping *either* `Exp_08_Feb_2020_1045am` or `Exp_16_Dec_2019_1345pm` reduces `SW_Dana` to `obs = 1` (`<= circ_p975 = 1.0`, circular `90.3–91.6th` pct, local `70.8–80.0th` pct).
4. **Parameter sensitivity (descriptive):** Widening `W` to 5 s or 10 s at `G = 5 s` yields only 2 and 3 `SW_Dana` triggers (failing the local null at `86.9th` and `85.9th` pct; at `W = 5 s`, `Other6_pooled` beats `SW_Dana` on `R_circ`, `3.76` vs `3.57`). Varying `G` across `{2, 10, 30}` s at `W = 2 s` leaves `SW_Dana` at `obs = 2` throughout.
5. **Counterexamples:** **16 of 18** qualifying held-out sessions have zero `SW_Dana -> NSW_1` triggers, including `Exp_03_Jan_2020_1045am` (`validation`: 6 `SW_Dana`, 5 `NSW_1` bouts, 0 triggers), `Exp_15_Jan_2020_0945am` (`test`: 7 `SW_Dana`, 3 `NSW_1` bouts, 0 triggers), `Exp_09_Feb_2020_1345pm` (`validation`: 2 `SW_Dana`, 5 `NSW_1` bouts, 0 triggers), and `Exp_20_Nov_2019_1145am` (`test`: 2 `SW_Dana`, 4 `NSW_1` bouts, 0 Dana triggers vs 1 Other6 trigger).

### Strongest limitation of H13

Statistical power is severely constrained once `NSW_1` runs are properly collapsed into bouts and held out from `train`: only 18 held-out sessions contain both `SW_Dana` (50 whistles) and `NSW_1` (46 bouts), yielding just 2 forward hits (1 overlapping). Even with that low power, however, the rival checks already show why `SW_Dana -> NSW_1` triggering is unsupported here: one of two hits is an 83%-overlapping box, `validation` shows 0 of 28 bouts, `SW_Luna` beats both nulls across all 39 held-out `NSW_1` sessions, and the reverse `NSW_1 -> SW_Dana` order is stronger (5 vs 2) than forward.

## Next test

Two concrete follow-ups can resolve what remains open without overfitting OpenWhistle's `labels.csv`:
1. **Direct spectrogram audit and annotation inquiry (descriptive/mechanistic):** Inspect spectrograms of the paired `NSW_1 <-> SW_Dana` events (especially the 5 held-out reverse `NSW_1 -> SW_Dana` pairs and the 83%-overlapping forward pair in `Exp_16_Dec_2019_1345pm`) to check whether they are two distinct contours or split/double-labeled downsweeps, and ask the OpenWhistle authors how `NSW_1`–`NSW_3` were separated from `SW_Dana`, what differs about the 15:45 sessions, and whether sessions were annotated end to end.
2. **Independent dataset confirmation:** Any further timing test of `NSW_1` against `SW_Dana` (including the exploratory reverse `NSW_1 -> SW_Dana` or `SW_Luna -> NSW_1` leads, which have now been seen on all splits of S01) requires new recordings with exhaustive annotation coverage and caller/behavior context.
