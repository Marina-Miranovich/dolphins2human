---
id: NEW-species-shape
title: Species shape, does pitch-free contour shape tell bottlenose from common dolphins beyond the recorder?
needs: The frozen shape-only model scored unchanged on new recordings that hold both species from one cruise and one array, with at least three files of each species, beside the absolute-frequency model.
---
# NEW-species-shape · Species shape

**Stage:** [WHO](../../README.md#what-can-one-dolphin-tell-another), at the level of species rather than individuals. **Status:** open, first test inconclusive.

## The question

Bottlenose and common dolphins whistle in overlapping bands, and DCLDE 2011 ([S02](../../SOURCES.md#s02)) warns that its recorders differ by species and site. If a classifier hears only the shape of a contour, with its own mean pitch removed, does it still tell the two species apart in files it never saw, and within a single cruise where the equipment is shared?

## Why it matters

Any later claim about what a whistle means for one population has to show that the tool hears dolphins rather than hydrophones. A species signal that survives a same-cruise check would be a first feature known to carry biology rather than equipment in these wild files.

## A test that could fail

The plan was committed before any classifier was trained: [h2-species-shape-plan.md](../../experiments/h2-species-shape-plan.md). Code: [h2_species_shape.py](../../experiments/h2_species_shape.py).

- **Unit:** one contour for scores, one file for uncertainty (stratified file bootstrap, 2,000 draws). Contours shorter than 50 ms abstain.
- **Shape-only features:** duration, turns (200 Hz deadband on a 10 ms grid), the contour at 20 points in semitones about its own mean, the 19 steps between them, share of rising time.
- **Comparisons:** absolute frequency only (start, end, min, max, mean), all features, and shape-only trained with species labels shuffled across development files (20 shuffles).
- **Model:** chosen per feature set by file-grouped 5-fold cross-validation on development only, from three logistic regressions and two gradient-boosting settings, with classes weighted equally. Fitted once on development, scored once on evaluation.
- **Supported if:** shape-only balanced accuracy on evaluation at least 0.65 with the interval above 0.5, and at least 0.60 on CC0808 (bottlenose TA12 against common TA11 and TA22).
- **Refuted if:** 0.55 or below overall, or 0.55 or below on CC0808 while the absolute-frequency model stays high.

## Result 2026-12-21

**Verdict: inconclusive.** Shape carries some species signal in unseen files and beats every shuffled-label model overall, but it missed the pre-registered 0.65, and the same-cruise check rests on a single bottlenose file.

Counts after abstention: development 2,958 bottlenose and 7,892 common contours in 9 and 15 files; evaluation 3,097 bottlenose and 1,900 common contours in 6 and 6 files (1,825 evaluation contours under 50 ms excluded, 841 of them long-beaked common).

Model choice on development (file-weighted balanced accuracy in grouped CV): shape 0.663 with gradient boosting depth 2; absolute 0.640 with logistic regression C=1; all 0.662 with gradient boosting depth 2.

| Evaluation subset | Model | Balanced accuracy (95% file bootstrap) | File-weighted | AUC |
| --- | --- | ---: | ---: | ---: |
| All, 12 files | shape | 0.615 (0.563 to 0.675) | 0.614 (0.567 to 0.664) | 0.659 (0.596 to 0.728) |
| All, 12 files | absolute | 0.586 (0.515 to 0.669) | 0.588 (0.522 to 0.658) | 0.624 (0.522 to 0.737) |
| All, 12 files | all | 0.607 (0.541 to 0.687) | 0.613 (0.553 to 0.677) | 0.646 (0.560 to 0.749) |
| All, 12 files | shape, shuffled (median, range) | 0.489 (0.393 to 0.592) | 0.494 (0.396 to 0.597) | 0.471 (0.357 to 0.627) |
| CC0808, 400 vs 298 contours, 1 vs 2 files | shape | 0.673 (0.612 to 0.714) | 0.663 | 0.726 |
| CC0808 | absolute | 0.693 (0.667 to 0.711) | 0.689 | 0.772 |
| CC0808 | all | 0.728 (0.671 to 0.767) | 0.719 | 0.813 |
| CC0808 | shape, shuffled (median, range) | 0.500 (0.356 to 0.681) | 0.498 | 0.479 |
| CC0704 vs CC0707, 1 vs 2 files | shape | 0.615 (0.551 to 0.641) | 0.596 | 0.661 |
| CC0704 vs CC0707 | absolute | 0.542 (0.421 to 0.591) | 0.506 | 0.590 |

No shuffled model reached the real shape score overall (0 of 20); on CC0808 one of 20 did.

Against the plan: the overall score 0.615 is below 0.65 but above the 0.55 refutation line; the interval is above 0.5. CC0808 passes 0.60, but the absolute-frequency model scores as high there, so that subset does not separate shape from pitch, and its interval only reflects variation between the two common files.

Per evaluation file, share of contours called bottlenose:

| File | Species | Contours | Shape | Absolute | All | Shape accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B14h20m06s08jan2011y | bottlenose | 135 | 0.50 | 0.43 | 0.55 | 0.50 |
| CC0704-TA15-070406-140350 | bottlenose | 895 | 0.50 | 0.33 | 0.46 | 0.50 |
| CC0808-TA12-080820-154920 | bottlenose | 400 | 0.67 | 0.73 | 0.82 | 0.67 |
| FS480Palmyra070924x03x0002 | bottlenose | 694 | 0.68 | 0.56 | 0.69 | 0.68 |
| palmyra072006-060808-001522 | bottlenose | 586 | 0.51 | 0.46 | 0.54 | 0.51 |
| palmyra072006-060808-234000 | bottlenose | 387 | 0.56 | 0.59 | 0.65 | 0.56 |
| CC0707-TA04-070630-145000 | common | 169 | 0.40 | 0.49 | 0.50 | 0.60 |
| CC0707-TA33-070713-202000 | common | 418 | 0.22 | 0.14 | 0.22 | 0.78 |
| CC0808-TA11-080819-220000_4 | common | 122 | 0.44 | 0.40 | 0.48 | 0.56 |
| CC0808-TA22-080824-170000 | common | 176 | 0.24 | 0.31 | 0.28 | 0.76 |
| CC0808-TA26-080826-163000 | common | 420 | 0.30 | 0.30 | 0.38 | 0.70 |
| CC0810-TA30-081029-232000 | common | 595 | 0.45 | 0.41 | 0.48 | 0.55 |

**Counterexamples.** Three of six bottlenose files (CC0704-TA15, B14 and palmyra072006-001522) sit at chance: the shape model calls about half their contours common. Common files are called better (mean per-file accuracy 0.66) than bottlenose files (0.57), with CC0707-TA33 and CC0808-TA22 doing the most work. Absolute frequency alone does worse than shape across deployments (0.542 on CC0704 against CC0707), which fits the equipment warning but also shows pitch is not a stable species cue here.

**Limits.** Species and encounter are still confounded: each file is one group on one day, so 12 evaluation files are 12 encounters, not thousands of trials. CC0808 has a single bottlenose file, so its interval cannot show variation between bottlenose groups. The 200 Hz turn deadband is in absolute Hz, a small leak of pitch into the shape set. The 50 ms abstention removed 27% of evaluation contours, unevenly by species. Evaluation has now been used once; any revised rule needs new recordings.

**Next test.** Score the frozen shape model, unchanged, on new recordings that hold both species from one cruise and one array, with at least three files of each species, beside the absolute-frequency model. Shape at 0.65 or more on that set with the absolute model no better would support the idea; shape at 0.55 or below would refute it.
