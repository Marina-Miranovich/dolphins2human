---
id: NEW-signature-drift
title: Signature drift, does a dolphin's signature contour change gradually over months?
needs: A longer record of the same animals (a year or more) with whistles attributed to callers, scored with the frozen script, plus more whistles per session so that a session median is not dominated by sampling noise.
---
# NEW-signature-drift · Signature drift

**Stage:** [WHO](../../README.md#what-can-one-dolphin-tell-another). **Status:** open, first test inconclusive (near the refutation line).

Each bottlenose dolphin develops a signature whistle that works much like a name ([S04](../../SOURCES.md#s04)). Signatures are described as stable for years, but small changes over weeks or months would matter for any identity rule that is trained on early sessions and scored on later ones. This track is related to [T01 · Whose whistle?](whose-whistle.md), which asks whether an identity rule holds on later sessions.

## The question

In OpenWhistle ([S01](../../SOURCES.md#s01)), recorded at Dolphin Reef, Eilat, between November 2019 and March 2020, are the contours of one signature subtype less similar between sessions far apart in days than between sessions close in days?

**Rival explanation.** A signature is fixed over months; any change with time tracks recording conditions or which subtypes were recorded.

## The test

The plan was committed before any contour was compared across sessions: [h8-signature-drift-plan.md](../../experiments/h8-signature-drift-plan.md). Code: [h8_signature_drift.py](../../experiments/h8_signature_drift.py).

- **Contour** (as in the H7 copies plan): frames with f0 confidence at or above a threshold chosen on `train`, linearly filled onto 32 points in semitones, absolute pitch kept; fewer than 8 kept frames abstain.
- **Unit:** a session. For each signature type, its dominant subtype (`whistle_type`), and in each session with at least 3 kept whistles of it, the point-wise median contour.
- **Distance:** DTW with a band of 3 points, mean absolute semitone difference along the path. Pairs of sessions on the same day are left out.
- **Statistic:** Spearman correlation between day gap and distance over all session pairs of a type. **Null:** session dates shuffled among the type's sessions, 2,000 times, one-sided.
- **Supported** if positive with p < 0.05 in at least 4 of 6 types (Luna, Neo, Nikita, Nana, Yosefa, Dana). **Refuted** if at most 1 type is and the median correlation is at most 0.05. Otherwise inconclusive.

Choices the plan left open were fixed in the script's docstring before the drift statistics were computed: the dominant subtype is counted over all clips of the type before abstention; the contour runs from the first to the last kept frame; the permutation shuffles the date vector and recomputes the statistic exactly as observed (pairs that share a date after the shuffle are left out); a type is scored if it has at least 3 qualifying sessions on at least 2 days; session SNR is the median `snr_db` of the same whistles; a type is flagged by the condition check when its SNR correlation is positive with p < 0.05. A day-block shuffle (whole days permuted, same pair set), a leave-one-session-out range and a table by day-gap band were added as labelled checks; the verdict does not use them.

## Result 2026-12-21

**Verdict: inconclusive.** No type shows a positive correlation with p below 0.05 (the plan needs 4 of 6 for support). The refutation rule also needs the median correlation across types to be at most 0.05; it is 0.0504 (the mean of 0.0339 and 0.0670), so the test misses refutation by about 0.0004. Read plainly: there is no clear drift of the dominant signature subtype over four months, and the data do not quite meet the pre-registered bar for "no drift" either.

### Threshold chosen on train

Session-grouped 1-nearest-neighbour accuracy among the seven signature types on `train`:

| Threshold | Train signature whistles kept | 1-NN accuracy |
| ---: | ---: | ---: |
| **0.1** (chosen) | 5,218 of 5,338 | 0.779 |
| 0.3 | 4,948 of 5,338 | 0.774 |
| 0.5 | 4,458 of 5,338 | 0.753 |

### Primary: dominant subtype

| Type | Subtype | Whistles | Abstained | Sessions | Days | Span | Pairs (same-day dropped) | Spearman rho | p | p, day shuffle | Leave-one-session-out rho | SNR rho | SNR p |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Luna | 40 | 1,464 | 7 | 111 | 54 | Nov 16 to Mar 12 (117 d) | 6,011 (94) | 0.067 | 0.061 | 0.043 | 0.044 to 0.079 | 0.001 | 0.451 |
| Neo | 3 | 671 | 0 | 63 | 39 | Nov 16 to Mar 12 (117 d) | 1,922 (31) | -0.013 | 0.618 | 0.595 | -0.031 to -0.004 | -0.001 | 0.478 |
| Nikita | 32 | 194 | 3 | 21 | 18 | Nov 22 to Feb 15 (85 d) | 207 (3) | 0.113 | 0.163 | 0.182 | -0.020 to 0.213 | 0.165 | 0.073 |
| Nana | 16 | 223 | 4 | 24 | 19 | Nov 16 to Mar 11 (116 d) | 271 (5) | -0.100 | 0.897 | 0.879 | -0.145 to -0.072 | -0.039 | 0.689 |
| Yosefa | 58 | 219 | 6 | 28 | 16 | Dec 6 to Mar 9 (94 d) | 363 (15) | 0.141 | 0.085 | 0.044 | 0.102 to 0.189 | -0.044 | 0.665 |
| Dana | 66 | 222 | 1 | 28 | 21 | Nov 16 to Mar 12 (117 d) | 371 (7) | 0.034 | 0.327 | 0.316 | -0.041 to 0.088 | 0.051 | 0.195 |
| Shy | 62 | 41 | 2 | 0 | | | | not reported (plan needs 5 sessions) | | | | | |

Four of six correlations are positive, none significant. Median rho 0.0504. Luna and Yosefa fall below 0.05 only under the day-block shuffle (0.043 and 0.044), which is a sensitivity check, not the planned null.

**Condition check.** No type's SNR difference grows with the day gap at p < 0.05 (Nikita is closest, rho 0.165, p 0.073). Recording conditions as measured by SNR do not track the day gap here, so they neither explain nor mimic a drift signal.

### Median session-pair distance by day gap (descriptive)

Semitones, dominant subtype, number of pairs in brackets:

| Type | 1 to 7 d | 8 to 30 d | 31 to 60 d | 61 to 200 d |
| --- | ---: | ---: | ---: | ---: |
| Luna | 0.62 (855) | 0.59 (2,026) | 0.61 (2,053) | 0.61 (1,077) |
| Neo | 0.99 (346) | 0.95 (487) | 0.95 (649) | 0.95 (440) |
| Nikita | 0.57 (41) | 0.62 (84) | 0.67 (61) | 0.99 (21) |
| Nana | 1.03 (43) | 1.24 (67) | 1.17 (108) | 0.72 (53) |
| Yosefa | 1.54 (95) | 1.84 (95) | 1.75 (124) | 2.00 (49) |
| Dana | 0.55 (44) | 0.66 (117) | 0.62 (112) | 0.64 (98) |

Luna and Neo, with the most sessions, are flat. Nikita and Yosefa rise at the longest gaps, on few pairs.

### Secondary: all subtypes pooled

| Type | Whistles | Abstained | Sessions | Days | Pairs | Spearman rho | p | p, day shuffle | SNR rho | SNR p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna | 2,934 | 74 | 156 | 65 | 11,918 | 0.103 | 0.002 | 0.001 | 0.013 | 0.277 |
| Neo | 2,239 | 30 | 150 | 63 | 11,022 | -0.015 | 0.766 | 0.783 | 0.018 | 0.178 |
| Nikita | 888 | 52 | 97 | 52 | 4,586 | 0.041 | 0.124 | 0.117 | -0.008 | 0.572 |
| Nana | 521 | 12 | 54 | 36 | 1,408 | 0.031 | 0.216 | 0.264 | 0.056 | 0.083 |
| Yosefa | 626 | 40 | 79 | 42 | 3,023 | 0.101 | 0.009 | 0.003 | 0.021 | 0.290 |
| Dana | 335 | 3 | 40 | 29 | 765 | 0.024 | 0.352 | 0.321 | 0.004 | 0.445 |

Pooled over subtypes, Luna and Yosefa do show distance growing with the day gap (p 0.002 and 0.009), while their dominant subtype alone does not reach 0.05. That is what the rival predicts if the mix of subtypes recorded shifts over the months: the pooled median then changes without any one subtype changing. This secondary does not separate the two.

### Counterexamples

- **Nana**: rho -0.100 (every leave-one-session-out value negative); sessions more than 60 days apart are the most similar (0.72 semitones against 1.03 within a week).
- **Neo**: 63 sessions, rho -0.013, distance flat at 0.95 to 0.99 semitones across all gap bands.
- **Luna**, the best-sampled type (111 sessions), has a distance of 0.62 within a week and 0.61 beyond 60 days.

### Strongest limitation

Power. Four of the six types have only 21 to 28 qualifying sessions, and a session median can rest on 3 whistles, so sampling noise within a session is probably larger than any drift over 117 days. A drift of a tenth of a semitone would not be visible. The plan also keeps absolute pitch, so a change in pitch (for example with depth or arousal) counts as drift as much as a change in shape.

Other limits stated in the plan still hold: four months may be too short for drift; f0 extraction quality varies with noise; a session median does not say which dolphin produced each whistle (the label is the annotators' type, not a localized caller).

### Next test

Score the frozen script on a longer record of the same animals (a year or more) and raise the per-session minimum, or use whistle-level distances with a session-blocked permutation, so that within-session noise does not swamp the comparison. To settle the pooled result, test whether the share of each subtype changes with date.

## Result 2026-12-22 · Subtype-Mix Turnover Test (H20 Part B)

**Verdict (Part B): refuted** (subtype-mix turnover does **not** explain H8's pooled drift in `SW_Luna` and `SW_Yosefa`). Plan: [h20-within-band-identity-plan.md](../../experiments/h20-within-band-identity-plan.md) (`3476772`). Frozen script: [h20_within_band_identity.py](../../experiments/h20_within_band_identity.py) (`0e8a68a`, deterministic, plain-loop verified on `SW_Yosefa` JSD to `3.33e-16`).

Testing H8's proposed rival (that `SW_Luna` and `SW_Yosefa` only showed pooled drift because the mix of `whistle_type` subtypes changed with calendar date):

| Type | H8 pooled `rho` (`p`) | Subtype `JSD` vs gap `rho` (`p` / `p_day`) | `rho(JSD, DTW)` | Partial `rho \| JSD` (`p` / `p_day`) | Matched `JSD <= 0.10` `rho` (`p`, pairs) | Within-subtype stratified `rho_strat` (`p` / `p_day`, subtypes/pairs) |
| --- | --- | --- | ---: | --- | --- | --- |
| **`SW_Luna`** | **0.103** (0.0015) | **0.096** (0.0040 / 0.0010) | 0.493 | **0.065** (0.0180 / 0.0050) | **0.174** (0.0040, 600p) | **0.051** (0.0420 / 0.0310, 5 / 9,028p) |
| `SW_Neo` | −0.015 (0.7655) | −0.032 (0.9410 / 0.9445) | 0.335 | −0.004 (0.5590 / 0.5630) | +0.019 (0.3895, 242p) | −0.028 (0.8525 / 0.8530, 6 / 4,463p) |
| `SW_Nikita` | +0.041 (0.1235) | +0.031 (0.1835 / 0.1490) | 0.414 | +0.031 (0.1625 / 0.1665) | −0.312 (0.8370, 11p) | +0.080 (0.1325 / 0.1335, 4 / 348p) |
| `SW_Nana` | +0.031 (0.2160) | −0.002 (0.4895 / 0.4775) | 0.390 | +0.035 (0.1950 / 0.2170) | −0.053 (0.6175, 41p) | −0.073 (0.8090 / 0.7950, 2 / 292p) |
| **`SW_Yosefa`** | **0.101** (0.0090) | **0.049** (0.1055 / 0.1070) | 0.223 | **0.092** (0.0095 / 0.0095) | +0.119 (0.1850, 78p) | **0.169** (0.0110 / 0.0080, 3 / 454p) |
| `SW_Dana` | +0.024 (0.3520) | −0.034 (0.7015 / 0.7265) | 0.321 | +0.037 (0.2760 / 0.2555) | −0.004 (0.4960, 177p) | +0.034 (0.3125 / 0.3050, 1 / 371p) |

- **What this settles:** Subtype-mix turnover is real in `SW_Luna` (`JSD rho = 0.096`, `p = 0.0040`, attenuating `rho` from `0.103` to `0.065`), but **fails to account for pooled drift in either `SW_Luna` or `SW_Yosefa`**: `SW_Yosefa` shows no significant overall JSD turnover (`p = 0.1055`) and retains `91%` of its pooled correlation (`partial rho = 0.092`, `p = 0.0095`), while **within-subtype stratified meta-drift is positive and significant (`p < 0.05`) in BOTH `SW_Luna` (`0.051`, `p = 0.042`, driven by subtype 40 `0.067, p = 0.0485`) and `SW_Yosefa` (`0.169`, `p = 0.011`, with both subtype 56 `0.390, p = 0.047` and subtype 58 `0.141, p = 0.0485` positive)**!
- **Counterexamples & scope:** `SW_Neo` (`−0.028`), `SW_Nana` (`−0.073`), `SW_Dana` (`+0.034`), and `SW_Nikita` (`+0.080`) still show no significant within-subtype drift over 4 months. Thus small within-subtype contour drift over 4 months appears real for 2 of 6 types (`SW_Luna` and `SW_Yosefa`), not universal across the pod. A multi-year record with mean-pitch separated from shape remains the next decisive test.
