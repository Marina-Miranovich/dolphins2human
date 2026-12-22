# Research Roadmap: Moving `dolphins2human` Beyond 7 / 28 (25%)

This roadmap synthesizes where `dolphins2human` stands across the seven translation stages (`HEAR` through `TRANSLATE`) after merging PRs `#1`–`#21`, records the key methodological guards imported from [whales2human (S10)](SOURCES.md#s10), and lays out prioritized Tier 1–3 next experiments designed to move the [progress bar](README.md#what-can-one-dolphin-tell-another) without relaxing any falsification rule.

> **Status boundary (updated 2026-12-22 after merging PRs `#18`–`#21`):** On `main`, the progress bar now stands at **7 of 28 checks (25%)**: `HEAR` **`3/4` (`transferred`)**, `WHO` `2/4`, `PATTERN` `2/4`, `REPLY` `0/4`, `CAUSE` `0/4`, `MEANING` `0/4`, `TRANSLATE` `0/4`. End-to-end wild whistle detection (`H12`) and pitch-contour tracing (`H25`: `49.5%` recall, `93.8%` precision, `55.2 Hz`, `0.00 FA/min` across Palmyra & SoCal) have transferred cleanly. The top immediate bottlenecks are now: (1) **wild ending-cue transfer expansion** (`H15` on `S02-2025` + `S05` Fremantle to move `PATTERN` to `3/4`), (2) **continuous-audio turn-taking without the `0.400 s` dead-time** ([NEW-continuous-turn-taking](theories/current/continuous-turn-taking.md)), (3) **third-collection wild audit (`S03` Dryad)** for `HEAR 4/4`, and (4) **cross-population signature transfer (`S04` Sarasota)** for `WHO 3/4`.

---

## 1. Where the project stands (Stages 1–7)

| Stage | `main` bar | Merged on `main` (PRs `#1`–`#4`) | Open PRs pending review (`#5`–`#11`) & in-progress work | What unlocks the next checks |
| --- | :---: | --- | --- | --- |
| **1 · HEAR** <br> Find whistles & trace contours | 0 / 4 | DCLDE 2011 reader verified (`7,183` bottlenose contours in 17 files); OpenWhistle export verified (`8,354` unbalanced / `3,000` balanced clips). No detector scored on `main`. | Open [PR #5](https://github.com/kirylsol/dolphins2human/pull/5) (`T05` H12): lagoon-to-wild detector transfer `supported` (`0.844` F1 / `0.982` PR-AUC / `0.905` contour recall on DCLDE 2011 eval vs `0.313` energy baseline). In-progress companion work: **H18** (`T05` wild pitch-contour tracing & whistle-free ocean false-alarm audit). | Merging PR `#5`, passing H18's wild contour-tracing & whistle-free false-alarm audit, and replicating on a third open dataset ([S03](SOURCES.md#s03)) to rule out equipment shortcuts. |
| **2 · WHO** <br> Tell which dolphin whistled | 0 / 4 | `T01` H5 `supported` (Mar 2020 6-type macro-F1 `0.739` vs `0.710` CV and `0.150` 100 Hz–3 kHz noise-only). `NEW-signature-drift` H8 `inconclusive` (dominant subtype median ρ = `0.0504`; pooled Luna/Yosefa significant). `NEW-signature-anatomy` H9 `inconclusive` (6/6 core shapes seen, 0/6 loop variation). `NEW-species-shape` H2 `inconclusive` (`0.615` balanced acc). | Open [PR #6](https://github.com/kirylsol/dolphins2human/pull/6) (`NEW-signature-anatomy` H9 blind audit): `supported` (`76.2%` blind 7-way accuracy on 210 clips, `0/60` Neo–Dana swaps, `13/60 = 21.7%` Nana–Yosefa swaps, multi-loop κ = `0.814`). | (1) Masked-`f0` within-band (`3–22 kHz`) background control & subtype-mix drift check ([NEW-within-band-identity-control](theories/current/within-band-identity-control.md)); (2) 2021–2024 Eilat multi-year check; (3) cross-population transfer on wild known callers ([S04](SOURCES.md#s04) with permission). |
| **3 · PATTERN** <br> Forecast whistle structure & sequence | 0 / 4 | `T04` H1 `failed` (DCLDE turning-point parts) and H1o `failed` on the wrong side of the null (OpenWhistle raw `f0.csv`, exposing tracker roughness). `NEW-bout-repetition` H3 `inconclusive` (short DCLDE spans); H3o `supported` overall (17/18 sessions) but `refuted` within signature type (bout similarity is caller persistence). | Open [PR #9](https://github.com/kirylsol/dolphins2human/pull/9) (`NEW-whistle-ending` H15, online 3.0-semitone drop ending forecast): `supported` (`+11.3 pp` on `S01 test`, `+3.8 pp` unchanged on wild `S02 eval` across Palmyra & SoCal, 6-file wild CI spans zero; zero inner-clock compensation). | Auditing `f0.csv` raw-audio tracker error ([NEW-tracker-and-power-audit](theories/current/tracker-and-power-audit.md)), expanding H15's wild file count ([S02](SOURCES.md#s02) 2025 + [S03](SOURCES.md#s03)) to tighten the CI, and testing shape-based parts by held-out cross-session log-likelihood. |
| **4 · REPLY** <br> Forecast another dolphin's vocal reply | 0 / 4 | `T02` H6 `supported` by rule (`+0.280` bits over session base rates on 117 test opportunities, driven by Neo→Dana & Nana→Yosefa). `T02` H10 `inconclusive` (Neo→Dana 25/25 distinct whistles, median gap `+1.13 s`; 6/7 overlapping Nana→Yosefa are one contour with two labels). `T03` H7 `inconclusive` (`NSW_1` copy index `0.606` to Dana, 1-NN only `0.17`). `NEW-overlap-avoidance` H4/H4o `inconclusive`. `NEW-non-signature-context` H11 `inconclusive`. | Open [PR #7](https://github.com/kirylsol/dolphins2human/pull/7) (H13 `NSW_1` after `SW_Dana`): `inconclusive` (2 forward hits, 1 overlapping 83%, vs 5 reverse). <br> Open [PR #8](https://github.com/kirylsol/dolphins2human/pull/8) (H14 by `@somemorrow`, continuous Pretraining `Neo` then `Dana`): `inconclusive` (`44` vs `34` null, symmetric `44` after vs `37` before; Dana absent in 2021–2024). <br> Open [PR #10](https://github.com/kirylsol/dolphins2human/pull/10) (H16 omnibus voice dependence): `supported` timing / `null` marks (found hard `0.400 s` OpenWhistle inter-onset dead-time; sharp `0.5–1.0 s` post-offset peak `1.83×` tight / `3.03×` wide across 50/62 sessions & 39/44 days surviving ablations + 40 shadow-bout rivals; acoustic marks null `p = 0.21`). <br> Open [PR #11](https://github.com/kirylsol/dolphins2human/pull/11) (H17 unanswered whistles + time reversal): `inconclusive` (naive forward `p = 0.014` erased by backward `R = −20.3 pp`; net `D_adj = +5.5 pp`, `p = 0.36`; rules out `>= 15%` contact-call repeats). | **Rule reminder ([AGENTS.md](AGENTS.md#the-progress-bar)):** a timing correlation alone passes no check from `REPLY` onward. Unlocks require: (1) continuous-audio replication without the `0.400 s` dead-time or clean-clip bias ([NEW-continuous-turn-taking](theories/current/continuous-turn-taking.md)), (2) a 42-pair power/MDRR census ([NEW-tracker-and-power-audit](theories/current/tracker-and-power-audit.md)), and (3) directional, non-symmetric listener dependence confirmed with localized callers or a second population. |
| **5 · CAUSE** <br> Whistle causes response | 0 / 4 | Not started. | None. | Requires existing archival playback or natural-experiment datasets with steward permission; [AGENTS.md](AGENTS.md#credit-data-and-animals) does **not** authorize new playback or animal contact. |
| **6 · MEANING** <br> Whistles predict behavior | 0 / 4 | Not started. | None. | Requires open datasets pairing attributed/localized whistles with logged behavior or context across groups. |
| **7 · TRANSLATE** <br> Predict new exchanges end-to-end | 0 / 4 | Not started. | None. | End-to-end held-out vocal and behavioral forecasting across unseen exchanges and populations. |

---

## 2. Methodological lessons transferred from `whales2human` ([S10](SOURCES.md#s10))

Six high-leverage controls developed in `whales2human` have already reshaped what counts as credible evidence here—and define the standards for every Tier 1–2 experiment below:

| `whales2human` pattern | What it guards against | Status in `dolphins2human` | Next application |
| --- | --- | --- | --- |
| **Matched-peer online forecasting** (`W01` + `T-1374`) | Look-ahead leakage and duration/inner-clock confounds in within-vocalization prediction. | Applied in open [PR #9](https://github.com/kirylsol/dolphins2human/pull/9) (H15 3.0-semitone drop ending forecast). | Expand unchanged to [S03](SOURCES.md#s03) & `S02` 2025 wild files; apply to multi-loop whistles. |
| **Omnibus multi-scale tight/wide twins + shadow-bout rivals** (`T-1027`) | Shared bout timing, session-rate drift, and arbitrary lag-window fishing. | Applied in open [PR #10](https://github.com/kirylsol/dolphins2human/pull/10) (H16), uncovering the `0.400 s` dead-time and `0.5–1.0 s` post-offset peak while showing acoustic marks are null (`p = 0.21`). | Port unchanged to exhaustively detected continuous Pretraining audio ([NEW-continuous-turn-taking](theories/current/continuous-turn-taking.md)). |
| **Exact time-reversal control `D = F − R`** (`T-1317`) | Symmetric bout clustering masquerading as directional contact calls or replies. | Applied in open [PR #11](https://github.com/kirylsol/dolphins2human/pull/11) (H17), exposing a naive forward `p = 0.014` illusion erased by `R = −20.3 pp`. | Mandatory control for every directional `T02` and `NEW-continuous-turn-taking` claim. |
| **200-world planted-signal calibration** (`T-1034`) | Uninformative "inconclusive" nulls that never state what effect size could have been seen. | Applied in open [PR #11](https://github.com/kirylsol/dolphins2human/pull/11) (H17) to rule out `>= 15%` contact-call repeats. | Generalize across all 42 signature pairs to compute 80%-power MDRR ([NEW-tracker-and-power-audit](theories/current/tracker-and-power-audit.md)). |
| **Listener-ceiling & opportunity census** (`T-978`) | Wasting tests on pairs with too few clean, unconfusable opportunities to detect realistic lifts. | **Not yet run** (open gap). | Part B of [NEW-tracker-and-power-audit](theories/current/tracker-and-power-audit.md). |
| **Raw-audio measurement audit** (`audio-ipi`) | Measuring upstream extractor artifacts (jitter, harmonic jumps) instead of animal acoustics. | **Not yet run** (flagged by H1o's tracker roughness). | Part A of [NEW-tracker-and-power-audit](theories/current/tracker-and-power-audit.md). |

---

## 3. Prioritized Next Steps

### Tier 1 — Immediate Progress-Bar Unlocks (High Leverage, Existing Open Data)

#### 1.1 Wild Contour Tracing & Whistle-Free Ocean False-Alarm Audit (`T05` · H18 companion work)
- **Target stage & check:** Stage 1 (`HEAR`) — `held` → `transferred` → `settled` (building on open [PR #5](https://github.com/kirylsol/dolphins2human/pull/5)).
- **Open dataset(s):** [S01](SOURCES.md#s01) (OpenWhistle Detection/Classification), [S02](SOURCES.md#s02) (DCLDE 2011 Palmyra + SoCal evaluation files, 2025 annotations, and whistle-free ocean stretches), and [S03](SOURCES.md#s03) (Dryad aquarium + open-ocean bounding boxes).
- **Test:** Score a frozen `S01`-trained whistle detector + pitch-contour tracer on wild `S02` evaluation audio and whistle-free ocean segments, reporting contour-level recall, frequency/time precision, and false-alarm rate per minute by site and recorder.
- **Strongest rival:** High false-positive rates on snapping shrimp, vessel tonals, and echolocation bursts, or severe contour fragmentation during dense wild choruses.
- **What would disprove it:** Whistle-free ocean false-alarm rate exceeds the pre-registered operational ceiling, or traced wild contours fail to match DCLDE `.ann` ground truth within tolerance across both Palmyra and SoCal.
- **Why it unlocks the bar:** `HEAR` is the fastest honest move off `0 / 28`, and a verified wild detector/tracer is the prerequisite for every continuous-audio test in Tiers 1–3.

#### 1.2 Masked-`f0` Within-Band (`3–22 kHz`) Identity Control & Subtype-Mix Drift Resolution ([NEW-within-band-identity-control](theories/current/within-band-identity-control.md))
- **Target stage & check:** Stage 2 (`WHO`) — `held` → `settled` (closing the strongest limitation of merged `T01` H5 and resolving `NEW-signature-drift` H8).
- **Open dataset(s):** [S01](SOURCES.md#s01) (OpenWhistle Classification-Finetuning unbalanced wav clips, `labels.csv`, `f0.csv`).
- **Test:** (a) Train a leakage-verified background model on `3–22 kHz` clip spectra with `f0`, `2·f0`, and `3·f0` masked and interpolated out (plus a mask-shape-only leakage check) on the exact H5 chronological split, and compare against H5's `0.739` March 2020 macro-F1; (b) test whether calendar-date shifts in nested `whistle_type` subtype shares explain H8's pooled `SW_Luna` (`p = 0.002`) and `SW_Yosefa` (`p = 0.009`) correlations.
- **Strongest rival:** Subtle acoustic-environment or hydrophone shortcuts *inside* the `3–22 kHz` whistle band (untested by H5's `100 Hz–3 kHz` control), or genuine within-subtype contour drift masked by low session counts in H8.
- **What would disprove it:** A leakage-free within-band background model shrinks `F1_whistle − F1_within_band_bg` below `+0.15` (or 95% session-bootstrap CI crosses `0`) on March 2020; or subtype shares show no date trend while within-subtype distances still grow with day gap (`p < 0.05` under day-block shuffle).
- **Why it unlocks the bar:** Eliminates the main rival blocking `T01` from serving as a rock-solid `WHO` check before multi-year and cross-population transfer.

#### 1.3 Continuous-Audio Turn-Taking & Time-Reversal Stress Test ([NEW-continuous-turn-taking](theories/current/continuous-turn-taking.md))
- **Target stage & check:** Stage 4 (`REPLY`) — precursor / `found` → `held` stress test for `T02`.
- **Open dataset(s):** [S01](SOURCES.md#s01) (OpenWhistle Pretraining continuous 96 kHz audio, 2019–2020 held-out sessions + 2021–2024 transfer split; Classification-Finetuning for frozen detector/classifier training only).
- **Test:** Run an overlap-capable whistle detector (zero artificial `0.400 s` inter-onset dead-time) and frozen signature classifier (excluding/grouping confusable `Nana`/`Yosefa` per open PR `#6`) on continuous Pretraining audio, then re-score (a) open PR `#10` H16's `0.5–1.0 s` post-offset peak against tight/wide shift twins + 40 shadow-bout rivals, and (b) open PR `#11` H17's exact time-reversal `D = F − R` unanswered-whistle test with 200-world calibration.
- **Strongest rival:** The `0.400 s` OpenWhistle clip-cutting dead-time and annotator clean-clip selection bias created an artificial `0.5–1.0 s` pile-up, while real uncurated exchanges are symmetric co-activity (`F ≈ R`) or single-caller classification swaps.
- **What would disprove it:** On exhaustively detected continuous audio (verified on synthetic overlaps down to `0.0 s`), the `0.5–1.0 s` excess collapses into tight twins or shadow-bout rivals, `> 25%` of blind-checked `0.5–1.0 s` pairs are split single contours or swaps, or `D = F − R` remains null despite `>= 80%` calibrated power at a `10%` planted effect.
- **Why it unlocks the bar:** Resolves the #1 structural bottleneck in `T02` (incomplete label coverage & the `0.400 s` dead-time) and separates genuine turn-taking from clip-curation artifacts.

---

### Tier 2 — Breaking the OpenWhistle Bottleneck & Foundational Data Audits

#### 2.1 OpenWhistle `f0.csv` Raw-Audio Tracker Audit & 42-Pair Opportunity/MDRR Census ([NEW-tracker-and-power-audit](theories/current/tracker-and-power-audit.md))
- **Target stage & check:** Cross-cutting audit underpinning Stages 1–4 (`HEAR`, `WHO`, `PATTERN`, `REPLY`).
- **Open dataset(s):** [S01](SOURCES.md#s01) (Classification-Finetuning wav clips, `f0.csv`, `labels.csv`, plus open PR `#6` confusion matrix).
- **Test:** (a) Audit `f0.csv` against independent STFT ridges + blind human verification on a stratified 350-clip sample to measure harmonic-jump and noise-floor error rates; (b) census all 42 ordered signature pairs for clean, non-overlapping, unconfusable opportunities and compute 80%-power Minimum Detectable Relative Risk (MDRR) via 200-world planted calibration.
- **Strongest rival:** `f0.csv` is already clean (`< 5%` error) and labeled `S01` splits already have `>= 80%` power for `1.5×` lifts on `>= 10` unconfusable pairs, meaning past acoustic-mark (`p = 0.21`) and pair nulls are true biological nulls.
- **What would disprove it:** Both error rates fall below `5%` (exonerating `f0.csv`) and `>= 10` unconfusable pairs achieve `MDRR <= 1.5×` on `test`.
- **Why it unlocks the bar:** Prevents future `PATTERN` and `REPLY` PRs from burning effort on corrupted tracker contours or statistically blind pairs.

#### 2.2 Multi-Year Eilat Signature Stability & Pod-Presence Check (`T01` + `NEW-signature-drift`)
- **Target stage & check:** Stage 2 (`WHO`) — multi-year `held` check.
- **Open dataset(s):** [S01](SOURCES.md#s01) (OpenWhistle Pretraining 2021–2024 unlabeled continuous audio).
- **Test:** Score H5's frozen 2019–2020 signature model plus blind spectrogram verification on seeded 2021–2024 Pretraining stretches (following up open [PR #8](https://github.com/kirylsol/dolphins2human/pull/8)'s observation that `SW_Dana` was absent in its 2021–2024 sample), measuring contour stability vs. within-band background baselines across 1–4 year gaps.
- **Strongest rival:** Signature contours drift over multi-year timescales, or pod membership / hydrophone geometry shifted after 2020.
- **What would disprove it:** Blind spectrogram verification and frozen classifiers fail to recover consistent individual contours in 2021–2024 above within-band background controls.
- **Why it unlocks the bar:** Moves `T01` from a 4-month window to genuine multi-year longitudinal stability.

#### 2.3 Wild Whistle-Ending Expansion & Shape-Based Contour Parts (`NEW-whistle-ending` + `T04`)
- **Target stage & check:** Stage 3 (`PATTERN`) — `held` → `transferred`.
- **Open dataset(s):** [S01](SOURCES.md#s01) (STFT-cleaned contours from 2.1), [S02](SOURCES.md#s02) (DCLDE 2011 2011 + 2025 annotations), [S03](SOURCES.md#s03) (Dryad aquarium + open-ocean whistles).
- **Test:** (a) Score open PR `#9` H15's frozen 3.0-semitone drop ending forecaster unchanged on expanded wild files (`S02` 2025 + `S03` open-ocean sites) to test whether the `+3.8 pp` point estimate tightens to a positive file-bootstrap 95% CI; (b) replace turning-point tokens (refuted in H1 & H1o) with held-out cross-session log-likelihood of shape-based sub-contour models after collapsing same-bout signature repeats.
- **Strongest rival:** Small-file-count variance in DCLDE (6 eval files) or whole-whistle bout repetition masquerading as reusable sub-contour parts.
- **What would disprove it:** H15's wild file-bootstrap 95% CI still spans zero (or turns negative) on expanded wild collections; shape-based part models fail to beat matched smooth random contours in held-out cross-session log-likelihood.
- **Why it unlocks the bar:** Moves `PATTERN` from single-dataset results to cross-population regularity.

#### 2.4 Non-Signature Subtype Disaggregation (`T03`)
- **Target stage & check:** Stage 4 (`REPLY`) — signature copying (`T03`).
- **Open dataset(s):** [S01](SOURCES.md#s01) (nested `whistle_type` subtypes inside `NSW_1`–`NSW_3`, raw wav STFT contours).
- **Test:** Rerun H7's frozen copy-index + 1-NN test separately per nested `whistle_type` inside `NSW_1` (choosing each subtype's nearest signature on `train`, scoring once on `validation + test`) to distinguish a true Dana-copy subtype from a mixture averaging near Dana.
- **Strongest rival:** `NSW_1`'s `0.606` copy index in H7 is a centroid artifact of heterogeneous non-signature types.
- **What would disprove it:** Zero nested `whistle_type` subtypes reach both copy index `>= 0.5` and 1-NN signature assignment `>= 0.5` on held-out sessions.
- **Why it unlocks the bar:** Determines whether OpenWhistle contains genuine vocal copies usable for caller-addressed reply tests.

---

### Tier 3 — Cross-Population Replication, Localization & Path to Stages 5–7

#### 3.1 Third-Site Equipment-Controlled Wild Transfer (`T05`, `NEW-species-shape`, `NEW-whistle-ending`)
- **Target stage & check:** Stages 1–3 (`HEAR`, `WHO`, `PATTERN`) — `transferred` & `settled`.
- **Open dataset(s):** [S03](SOURCES.md#s03) (Dryad 2025 bounding-box data: 2 aquariums + 2 open-ocean sites) and [S05](SOURCES.md#s05) (Fremantle Inner Harbour, Western Australia; verify license terms first per [SOURCES.md](SOURCES.md#s05)).
- **Test:** Score frozen `S01`-trained detectors, contour tracers, and ending forecasters unchanged across both aquarium and open-ocean deployments in `S03` and single-whistle recordings in `S05`, and test `NEW-species-shape` (H2) on any vetted same-cruise multi-species deployment (`>= 3` files per species).
- **Strongest rival:** Recorder and site transfer-function overfitting (explicitly flagged in `S02` DCLDE 2011).
- **What would disprove it:** Frozen detectors or pattern rules degrade to energy/base-rate baselines on `S03` open-ocean sites or fail same-equipment consistency checks.
- **Why it unlocks the bar:** Satisfies the `transferred` and equipment-`settled` requirements across independent wild populations.

#### 3.2 Wild Known-Caller Signature & Reply Transfer (`T01`, `T02` — Steward-Permission Track)
- **Target stage & check:** Stages 2 & 4 (`WHO`, `REPLY`) — `transferred` to wild known individuals.
- **Open / Request dataset:** [S04](SOURCES.md#s04) (Sarasota Dolphin Whistle Database — 926 sessions, 293 wild known dolphins; **by steward permission only, never re-shared**).
- **Test:** Apply frozen contour-identity and directional turn-taking (`D = F − R` + tight twins) pipelines unchanged to Sarasota wild known-caller exchanges once steward access is granted.
- **Strongest rival:** Semi-natural pod dynamics at Dolphin Reef, Eilat do not transfer to wild fission-fusion communities, or Eilat signature labels reflect annotator clustering rather than individual callers.
- **What would disprove it:** Frozen identity or reply rules fail to beat within-band background and time-reversal controls on Sarasota wild callers.
- **Why it unlocks the bar:** Moves `WHO` and `REPLY` past the single-pod Eilat ceiling into wild biological replication.

#### 3.3 Localized Multi-Hydrophone Exchanges & Archival Natural-Experiment / Behavior Data (Path to `CAUSE` & `MEANING`)
- **Target stage & check:** Stage 4 (`REPLY` `settled`) → Stage 5 (`CAUSE`) → Stage 6 (`MEANING`).
- **Datasets:** Multi-hydrophone localized wild recordings and existing archival behavior-paired or natural-separation datasets (vetted and added to [sources/](sources/) with full steward credits; **never** authorizing new playback or animal contact per [AGENTS.md](AGENTS.md#credit-data-and-animals)).
- **Test:** Separate caller identity from acoustic-contour similarity via spatial localization, test whether a localized whistle predicts a distant receiver's vocal or behavioral state change beyond shared environmental events, and score out-of-sample across contexts and groups.
- **Strongest rival:** Single-hydrophone ambiguity (hearing a whistle does not prove a specific dolphin heard it) and shared-situation confounding (two dolphins reacting independently to the same boat, prey, or group split).
- **What would disprove it:** Vocal-to-vocal and vocal-to-behavior predictability vanishes once caller location and shared external context are controlled.
- **Why it unlocks the bar:** The only scientifically honest path across the `REPLY` → `CAUSE` → `MEANING` → `TRANSLATE` boundary.

---

## 4. How to pick up a track

1. Check [LOG.md](LOG.md) and open GitHub pull requests so you do not duplicate an in-flight test.
2. Follow [AGENTS.md](AGENTS.md#before-looking-at-the-answer): commit a short pre-registered plan **before** scoring held-out splits, naming the unit, rival, abstention rule, and falsification criterion.
3. Add **one** record file under [records/entries/](records/) and run `python3 -I tools/build_records.py` (never edit `LOG.md`, `SOURCES.md`, or `DISCOVERY_REVIEWS.md` by hand).
4. Leave `assets/progress.json` unchanged unless your PR's evidence explicitly passes or withdraws a progress-bar check.
