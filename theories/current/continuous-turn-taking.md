---
id: NEW-continuous-turn-taking
title: Continuous-audio turn-taking, do H16's 0.5–1.0 s reply peak and H17's time-reversal control survive without clip-cutting dead-time?
needs: Exhaustive overlap-capable whistle detection and frozen signature classification on continuous OpenWhistle Pretraining audio (zero onset dead-time), scored with H16's tight/wide shift twins + 40 shadow-bout rivals and H17's exact Forward minus Backward time-reversal control.
---
# NEW-continuous-turn-taking · Continuous-audio turn-taking

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another) (precursor / stress test for [T02](whistle-replies.md)). **Status:** [H29](#h29-continuous-audio-test) tested the short-lag peak. Evidence for turn-taking remains inconclusive.

## Premise

Merged work on [T02](whistle-replies.md) (H6 and H10, [S01](../../SOURCES.md#s01)) established strong short-lag cross-type clustering in labeled OpenWhistle clips, while flagging incomplete label coverage (median 10 labeled signature whistles per ~55-minute test session) as the strongest limit: "next labeled" is not "next whistle."

Four earlier pull requests explain why this matters.

- [PR #10](https://github.com/kirylsol/dolphins2human/pull/10) (`T02` H16, adapting [whales2human (S10)](../../SOURCES.md#s10) `T-1027`) discovered a **hard `0.400 s` inter-onset dead-time** in OpenWhistle `labels.csv`, alongside a sharp **`0.5–1.0 s` post-offset cross-type peak** (`1.83×` tight twins / `3.03×` wide twins across 50/62 test sessions and 39/44 days, surviving pair/overlap ablations and 40 shadow-bout rivals), while finding acoustic-mark carryover null under tight twins (`p = 0.21`).
- [PR #11](https://github.com/kirylsol/dolphins2human/pull/11) (`T02` H17, adapting `S10` `T-1317` + `T-1034`) showed that a naive forward unanswered-whistle contact-call signal (`p = 0.014`) was erased by the exact time-reversal backward control (`R = −20.3 pp`; net `D_adj = +5.5 pp`, `p = 0.36`), ruling out `>= 15%` contact-call repeats via 200-world planted calibration.
- [PR #8](https://github.com/kirylsol/dolphins2human/pull/8) (`T02` H14, by `@somemorrow`) scanned continuous OpenWhistle Pretraining audio for `Neo` then `Dana` and found close timing (`44` vs `34` null) but symmetric order (`44` after vs `37` before), with `Dana` absent in the 2021–2024 sample.
- [PR #6](https://github.com/kirylsol/dolphins2human/pull/6) (`NEW-signature-anatomy` blind audit) further showed `0/60` blind `Neo`–`Dana` swaps vs. `13/60` (`21.7%`) `Nana`–`Yosefa` swaps, establishing which pairs can be trusted without contour-confusion artifacts.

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

## H29 continuous audio test

**Verdict, 2026-12-23.** The detector found a rise in whistle pairs half a
second after a whistle ended, even with simultaneous starts allowed. Two
similar rising whistle types accounted for 84 of the 89 extra pairs. When
we shuffled those two labels while keeping the sounds in place, we saw
almost the same rise. **The timing alone gives no reliable evidence of
one dolphin replying to another.**

[Plan](../../experiments/h29-continuous-timing-plan.md) (initial commit
`c7e08fa`, detector frozen in `2f3d178`) · [Reproduce](../../experiments/README.md#h29-continuous-audio) ·
[Raw rating decisions](../../experiments/h29-blind.csv).
This is a bounded test of Part A. We adapted the [H16](whistle-replies.md)
controls for short excerpts. We could only check eligibility for H17.

### What we counted

Mustun et al., [OpenWhistle S01](../../SOURCES.md#s01), recorded at Eilat.
We scanned all 3,370 continuous excerpts in the 17 Pretraining validation
shards. Each excerpt was analyzed separately. These are selected passages,
not an uninterrupted record of the day. We used only years after the
labeled training period for the main comparison. H14 previously analyzed
the same release. There are no dates or session IDs for clustering by day.

For every pair of different detected types in the same excerpt we measured
the time from the earlier whistle's end to the later whistle's start. We
included nonadjacent pairs. Time bins include the left boundary only.
A pair of labels need not represent two animals. The end and start times
are fitted template boundaries. They can differ from the actual sound.

| Year | Excerpts | With scored pairs | Detections | Overlap | 0–0.5 s | 0.5–1 s | 1–2 s | 2–5 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021 | 1,820 | 510 | 4,072 | 164 | 183 | 249 | 470 | 1,335 |
| 2023 | 1,055 | 258 | 1,639 | 43 | 44 | 61 | 135 | 354 |
| 2024 | 197 | 36 | 231 | 1 | 3 | 9 | 13 | 45 |
| **Later years, 11.30 h** | **3,072** | **804** | **5,942** | **208** | **230** | **319** | **618** | **1,734** |
| 2019–20, possible training overlap | 298 | 22 | 226 | 1 | 5 | 12 | 7 | 29 |

The 319 pairs occurred in 220 excerpts. The excess over the preceding
half-second was +89 (95% segment bootstrap +42 to +137, 5,000 draws).
This treats excerpts as independent. Dependence within days could make the
interval too narrow. The next bin is twice as wide, with 309 per half-second,
close to 319. In 2023 that rate was 67.5, above the proposed peak of 61.
No single shard deletion reversed the rise over the first bin.

### Challenges to the result

| Control on later years | 0–0.5 s | 0.5–1 s | 1–2 s |
| --- | ---: | ---: | ---: |
| Detector as run | 230 | 319 | 618 |
| Impose a 400 ms onset cutoff afterwards | 223 | 305 | 592 |
| Pool Nana and Yosefa | 65 | 70 | 177 |
| Remove Dana and Shy types | 207 | 290 | 550 |
| Tight within-excerpt shifts, mean | 267.59 | 257.40 | 533.85 |
| Uniform within-excerpt shifts, mean | 332.42 | 321.78 | 609.21 |

* Both shift controls rotate each type's whole sequence while keeping
  durations. The tight control exceeded or equaled 319 in 0 of 999 draws
  (adjusted for the observed draw, upper-tail p = 0.001). Under uniform
  shifts 319 was ordinary (95% range 289 to 356, p = 0.568). This differs
  from shifting by 5–60 seconds within hour-long sessions in H16.
  Wraparound and the boundaries of short excerpts affect the comparison.
* The 40 synthetic comparisons yielded 287–340 peak pairs under independent
  rotations, 258–303 after the cutoff, 225–253 with aligned first starts
  and 129–158 after alignment and cutoff. The real count falls within the
  range of the independent rotations. The planned requirements for a
  robust peak were not met.
* Pooling Nana and Yosefa removes their 249 peak pairs and 165 preceding
  pairs. The remaining 70 are below the next bin's rate of 88.5 per
  half-second. These two types also comprise 5,412 of 5,942 detections.
  High prevalence and classifier confusion are competing explanations.
  Names denote shapes even when the animal is absent. See the
  [source paper, Figures 1B and 5B](https://sumbre-lab.github.io/assets/papers/openwhistle-paper.pdf?v=20261113#page=15).
* **Exploratory after seeing the counts.** Randomly reassigning only the
  two rising names within each excerpt, keeping all times and label counts,
  produced a mean excess of 80.38 versus 84 observed for that pair (95%
  range 53–106, upper-tail p = 0.406). The rhythm can survive a change of
  labels. This is not an estimate of the actual error rate.
* **Exploratory order check.** Nana then Yosefa appeared 126 times in the
  peak bin, the reverse 123. No pair stood out under 9,999 whole-excerpt
  time reversals with a maximum statistic across pairs (smallest adjusted
  p = 0.8544). After pooling and removing past names, the pooled type
  versus Nikita split 20 to 20, and versus Neo 1 to 0.
* **H17 coverage.** Only 18 later-year detections had the required 60 s
  on both sides. Thirteen had active context forward, 16 backwards.
  In each direction only one excerpt contained both answered and
  unanswered opportunities. We abstained from an H17 effect estimate
  and planted-power claims. Joining passages would invent conversations.

### Can the detector hear overlapping whistles?

We used 319 H14 contour templates from 5,338 training signatures, a 10 ms
grid, the fixed 0.55 threshold and competition for shared frequency paths
or harmonics. There is no minimum onset separation. In real later audio
59 different-type pairs began less than 400 ms apart. Even so, the detector
found far fewer overlapping pairs than either shift control predicted.

On 1,143 validation clips the detector returned at least one label for
316, got the highest-ranked type right on 254 (80.4% of calls), abstained
on 827 and produced no multiple-type calls. Accuracy varied greatly.
It labeled 171 of 336 Neo clips correctly but only 5 of 440 Luna clips
and 22 of 78 Nana clips. Errors and changes in the repertoire across
years make the results particularly sensitive to which shapes are heard.

We mixed the same 50 different-type pairs at each lag, drawn only from
correctly identified validation clips. A recovery requires both types
near their isolated detected onsets (within 150 ms each, shifted for the
imposed delay). These clear examples likely overstate real sensitivity.

| Imposed lag, ms | 0 | 100 | 200 | 300 | 500 | 1,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Both recovered out of 50 | 19 | 21 | 19 | 19 | 23 | 34 |
| Both recovered and measured below 400 ms | 18 | 20 | 19 | 18 | 7 | 0 |

The detector passed the minimum calibration checks but missed 122 of
200 short mixtures. Timing error also moved seven 500 ms examples across
the cutoff. The artificial gap is gone, but acoustic masking remains.

One Codex reader inspected 100 shuffled ridge-map panels without predicted
labels or group captions before seeing the timing totals. A rating of
`two` means at least two plausible traces. We flagged crowded, unclear,
single-contour and harmonic cases (8/50 short, 5/50 peak). Panel 30
shows a harmonic stack and 53 may show a split contour. Timing is visible
and similar rising sweeps often recur. The screen cannot validate type
assignments or confirm two callers. The scripts recount bins with a
separate loop. The uncertainty estimates do not include detector error.

**Next test.** On continuous, dated audio with independent caller locations,
verify whether adjacent rising whistles come from different animals.
Compare actual caller changes in the two half-second bins while preserving
each caller's recent activity. Keep shared-location repeats as a control.
No progress check changed.
