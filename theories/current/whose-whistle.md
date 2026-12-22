---
id: T01
title: Whose whistle? Signature identity across sessions and years
needs: A whistle-type rule fixed on early sessions that holds on later sessions and a later year, beside a same-session baseline that shows how much of the score is recording conditions.
---
# T01 · Whose whistle?

**Stage:** [WHO](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. First test (H5, 2026-12-21) supported: a rule fixed on November to January held on March 2020 and beat a noise-only model by a wide margin. The later-year test is still open.

Bottlenose dolphins each develop a **signature whistle**, a contour shape that works much like a name ([S04](../../SOURCES.md#s04)). OpenWhistle labels seven signature and three non-signature types for one pod of five ([S01](../../SOURCES.md#s01)).

## The question

Does a rule that tells the five Eilat dolphins apart from their whistles keep working on sessions recorded later, or is it partly learning the day, the noise or the hydrophone?

## Why the obvious result is not enough

OpenWhistle's splits already separate sessions, and published probes reach about 62 to 65 macro-F1. A session split still lets nearby days share weather, boats and equipment. A rule can also learn which dolphin tends to whistle on which days.

## A test that could fail

- **Unit:** one labeled whistle; report counts per session and per month too.
- **Prediction:** fix features and model on the earliest sessions, then score once on the latest month that has labels.
- **Comparison:** the same model scored on held-out whistles from the training sessions, and a model that sees only background noise from each clip (no whistle frames). If the noise-only model scores well above chance, recording conditions carry identity.
- **Would count against:** the later-month score falls to the noise-only score, or one session drives most of the hits.
- **Abstain:** clips with two overlapping whistles.

Start with [openwhistle_baseline.py](../../experiments/openwhistle_baseline.py) and record its score as the floor.

## Result 2026-12-21

**Verdict: supported** on all three planned conditions. Plan, committed before any model was trained: [h5-identity-later-month-plan.md](../../experiments/h5-identity-later-month-plan.md). Code: [h5_identity_later_month.py](../../experiments/h5_identity_later_month.py). Data: OpenWhistle classification, unbalanced config ([S01](../../SOURCES.md#s01)), revision 1026daf811, the seven signature types only, split by session date instead of the published splits.

Whistles / sessions per type and period:

| Type | Fit (2019-11-13 to 2020-01-31) | February 2020 | March 2020 |
| --- | ---: | ---: | ---: |
| SW_Dana | 187 / 81 | 112 / 34 | 36 / 16 |
| SW_Luna | 2223 / 141 | 541 / 43 | 170 / 22 |
| SW_Nana | 372 / 116 | 123 / 28 | 26 / 8 |
| SW_Neo | 1380 / 128 | 437 / 39 | 422 / 27 |
| SW_Nikita | 696 / 121 | 148 / 37 | 44 / 16 |
| SW_Shy | 55 / 35 | 21 / 15 | 5 / 5 |
| SW_Yosefa | 414 / 112 | 146 / 40 | 66 / 20 |
| All seven | 5327 / 173 | 1528 / 56 | 769 / 32 |

Settings chosen on the fit period by session-grouped 5-fold CV (six-type macro-F1): f0 confidence threshold 0.1 and gradient boosting depth 3 for the whistle model (CV 0.710; threshold 0.3 gave 0.697, logistic regression 0.525 to 0.558); gradient boosting depth 3 for the noise-only model (CV 0.186). Abstentions at threshold 0.1 (fewer than 5 kept frames): 93 fit, 31 February, 18 March whistles, counted as wrong. Kept f0 frames below 3 kHz in the fit period: 1 of 444,347.

Six-type macro-F1 (Dana, Luna, Nana, Neo, Nikita, Yosefa), 95% session bootstrap, 2,000 draws:

| Test | Whistles / sessions | Whistle model | Noise-only | Whistle minus noise |
| --- | ---: | ---: | ---: | ---: |
| Fit period, session-grouped CV ("near in time") | 5327 / 173 | 0.710 | 0.186 | 0.524 |
| February 2020 (secondary) | 1528 / 56 | 0.744 (0.700 to 0.771) | 0.176 (0.154 to 0.198) | 0.568 (0.520 to 0.606) |
| March 2020 (primary, scored once) | 769 / 32 | 0.739 (0.668 to 0.778) | 0.150 (0.119 to 0.179) | 0.589 (0.515 to 0.632) |

Leaving out abstentions instead of counting them wrong: March 0.753 whistle, 0.145 noise.

Per-type F1:

| Type | Feb whistle | Feb noise | Mar whistle | Mar noise |
| --- | ---: | ---: | ---: | ---: |
| SW_Dana | 0.704 | 0.139 | 0.827 | 0.060 |
| SW_Luna | 0.810 | 0.379 | 0.776 | 0.210 |
| SW_Nana | 0.679 | 0.049 | 0.531 | 0.062 |
| SW_Neo | 0.888 | 0.248 | 0.934 | 0.354 |
| SW_Nikita | 0.735 | 0.121 | 0.716 | 0.092 |
| SW_Shy (not in the average) | 0.485 | 0.000 | 0.000 | 0.000 |
| SW_Yosefa | 0.647 | 0.122 | 0.650 | 0.122 |

Against the plan:

| Condition | Needed for supported | Observed | Met |
| --- | --- | --- | --- |
| March over within-period | at least 0.75 | 0.739 / 0.710 = 1.04 | yes |
| March whistle minus noise | at least 0.15, interval above 0 | 0.589 (0.515 to 0.632) | yes |
| Leave out the March session with most correct predictions | moves less than 0.05 | Exp_03_Mar_2020_1345pm (72 of 88 correct) out: 0.752, moves 0.012 | yes |

No single March session moves the score by more than 0.026 (Exp_09_Mar_2020_1545pm). No refutation line was reached.

**Counterexamples.** SW_Shy is never right in March (0 of 5; February 0.485 on 21 whistles), so the rule says nothing about the rarest type. SW_Nana falls from 0.679 in February to 0.531 in March, and Nana and Yosefa are confused in both directions (exploratory March confusion table, added after the first run: 12 of 66 Yosefa whistles called Nana, 5 of 26 Nana called Yosefa). 18 Neo whistles were called Luna and 16 Luna called Neo. Some sessions are weak: Exp_08_Mar_2020_1345pm 0 of 3 correct, Exp_02_Mar_2020_1345pm 21 of 33. The March score is slightly above the within-period score, so the test shows no decline over one to four months but cannot measure a small one: the bootstrap interval for March is about 0.11 wide.

**Strongest limitation.** The labels are signature *types*, assigned by experts, presumably from the same spectrogram contours this model reads. Two of the seven types (SW_Dana, SW_Shy) are named for animals that are not among the five dolphins the source lists for the pod, so for those types at least the label cannot be the caller. A contour classifier that agrees with them in March shows that the contour categories, and the annotators' use of them, stayed stable; it does not by itself show that the whistles came from the named dolphins (copying adds label noise in an unknown direction) or that a dolphin could be told apart from features it does not choose to share. The noise-only control is also weaker than it looks: the f0 tracker reported almost no frames below 3 kHz (1 of 444,347 kept), so the share check cannot show that the 100 Hz to 3 kHz band is free of whistle energy, and the control was near chance even within period, so it rules out a strong conditions shortcut but not a subtle one carried inside the whistle band. Within-period CV is the best of ten configurations and so is slightly optimistic, which makes the ratio test harder, not easier. All recordings are one pool, one season and, as far as the metadata says, one recording setup.

**Next test.** Score the frozen rule unchanged on a later year or a different recording setup of the same animals, and add a conditions control drawn from within the whistle band (for example, the same clip's spectrum with the f0 track masked out) beside the noise-only model.
