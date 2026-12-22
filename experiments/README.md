# Reproduce and extend

Run from the root of a clone with **Python 3.11 or newer** (written with 3.13). Keep all source material outside the checkout. The [source ledger](../SOURCES.md) gives each dataset's credits and terms.

## Start with one download

This reads the wild bottlenose dolphin whistle contours from DCLDE 2011 ([S02](../SOURCES.md#s02)). It needs no account and no third-party Python package. The annotations are about 60 MB.

```sh
D="$HOME/dolphin-inputs"
python3 -I experiments/fetch_dclde.py --out "$D/S02"
python3 -I experiments/contour_summary.py "$D/S02" --per-file
```

Expect 17 files and these totals, which match the counts in the DCLDE 2011 file table (two development files have no annotated whistles):

| Group | Contours | Median duration (s) | Median low (kHz) | Median high (kHz) | Median inflections |
| --- | ---: | ---: | ---: | ---: | ---: |
| development/bottlenose-palmyra | 1542 | 0.19 | 11.3 | 16.4 | 0 |
| development/bottlenose-socal | 1666 | 0.26 | 11.1 | 16.9 | 1 |
| evaluation/bottlenose-palmyra | 2170 | 0.14 | 12.4 | 17.5 | 0 |
| evaluation/bottlenose-socal | 1805 | 0.12 | 12.9 | 16.3 | 0 |

Counted on 2026-12-21 with the 2011 annotations. `fetch_dclde.py` writes `manifest-2011.csv` with the SHA-256 of every file; quote it when you report a result.

Other options: `--species common` (also `spinner`, `melon-headed`, `spotted`), `--annotations 2025` for the revised annotation set, and `--audio` for the wav files (large, 192 kHz). [dclde_ann.py](dclde_ann.py) reads one `.ann` file and can write its contour nodes to CSV.

## H3: bout repetition

Plan: [h3-bout-repetition-plan.md](h3-bout-repetition-plan.md). Track: [bout repetition](../theories/current/bout-repetition.md). Needs numpy. About 3.5 minutes on 4 cores for the DTW matrices; `--cache` keeps them in a folder outside the checkout so a rerun takes seconds.

```sh
python3 -I experiments/h3_bout_repetition.py "$D/S02" --cache "$HOME/h3-cache"
```

It prints each file's whistle count and span, the duration weight fixed on development (W = 0.15), the planned analysis, two labelled deviations and an exploratory lag profile. Expect, with the 2011 annotations:

| Setting | Group | Files | Near closer | Median of file medians (near minus far) | Bootstrap 95% | Shift-null percentile |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| Planned | bottlenose evaluation | 0 of 6 qualify | | | | |
| Planned | bottlenose development | 1 of 7 qualify | 1 of 1 | -0.003 | | 1.000 |
| Deviation A | bottlenose evaluation | 6 | 4 of 6 | -0.012 | -0.040 to 0.012 | not computable |
| Deviation A | common evaluation | 6 | 4 of 6 | -0.021 | -0.031 to 0.020 | not computable |
| Deviation B | bottlenose evaluation | 6 | 4 of 6 | -0.009 | -0.017 to 0.019 | 0.080 |

Deviation A drops the 10-minute span rule; deviation B also uses far = 30 to 120 s and shifts of at least 30 s.

## H4 overlap avoidance

Tests whether bottlenose whistle onsets avoid falling inside another whistle ([plan](h4-overlap-avoidance-plan.md), [result](../theories/current/overlap-avoidance.md)). Needs numpy. Fetch the 2025 annotations into their own folder first.

```sh
python3 -I experiments/fetch_dclde.py --out "$D/S02-2025" --annotations 2025
python3 -I experiments/fetch_dclde.py --out "$D/S02" --species common   # only for the comparison
python3 -I experiments/h4_overlap_avoidance.py "$D/S02" --ann2025 "$D/S02-2025"
```

It runs in about 16 s and is deterministic (seeds from the file names). Expected on evaluation bottlenose, ±5 s jitter, 1,000 replicates:

| Set | Whistles | Observed % | Null median % | Null 2.5th % | Percentile below |
| --- | ---: | ---: | ---: | ---: | ---: |
| evaluation bottlenose, pooled | 2133 | 66.4 | 66.5 | 65.0 | 44.3 |
| same, ±2 s | 2133 | 66.4 | 67.5 | 66.2 | 4.5 |
| same, ±20 s | 2133 | 66.4 | 65.5 | 64.0 | 86.4 |
| development bottlenose, 2011, 8 files also in 2025 | 1867 | 45.2 | 43.8 | 42.1 | 95.3 |
| same files, 2025 annotations | 2232 | 44.6 | 46.0 | 44.4 | 3.8 |
| evaluation common dolphins (comparison) | 1374 | 56.0 | 49.6 | 47.6 | 100.0 |

Clean-up on evaluation bottlenose: 3,975 contours, 1,512 removed as harmonics, 330 as fragments, 2,133 whistles kept. "Percentile below" is the share of null replicates strictly below the observed share. `--skip-common` skips the common dolphin comparison.

Choices the plan did not fix, made before scoring evaluation: file bounds are the first annotated onset and last annotated end (wav durations were not used; evaluation spans are about 120 s); "most of the overlap" for harmonics means more than half of the points on a 5 ms grid, with at least 3 points, and the merged whistle spans all its contours; fragments join when the gap is 0 to 30 ms, at most one join at each end, closest frequency first, after harmonics; the density split uses other onsets within ±5 s and the per-file 75th percentile (572 of 2,133 whistles fall in the top group because of ties). The 2011 against 2025 comparison uses the 8 development files with whistles in both sets (the 2025 set has no palmyra092007FS192-070924-210000). Overlapping fragments, leave-one-file-out, new against retained 2025 whistles and the common dolphin run are exploratory additions.

## OpenWhistle

OpenWhistle ([S01](../SOURCES.md#s01)) is on Hugging Face under CC BY 4.0. Use a virtual environment.

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install "datasets>=3" numpy soundfile scikit-learn
python3 -I experiments/openwhistle_export.py --out "$D/S01/classification-unbalanced"
python3 -I experiments/openwhistle_baseline.py "$D/S01/classification-unbalanced"
```

The export writes the clips exactly as stored, with `labels.csv` holding split, label and any other columns the dataset provides. The baseline is a mean log spectrum plus a crude pitch track with logistic regression. For reference, the OpenWhistle paper reports 10.0 macro-F1 for chance and 32.1 for its own mean-spectrogram probe on the unbalanced task.

**Not yet run on the real data.** The session that wrote these scripts could not reach huggingface.co. The baseline was checked only on synthetic whistles. The first person to run them should record the clip counts and the score here and in their entry file.

## Species from contour shape (H2)

[h2_species_shape.py](h2_species_shape.py) tests whether pitch-free contour shape tells bottlenose from common dolphins ([plan](h2-species-shape-plan.md), [track](../theories/current/species-shape.md)). It needs numpy and scikit-learn, so run it inside a virtual environment (`pip install numpy scikit-learn`), after fetching both species:

```sh
python3 -I experiments/fetch_dclde.py --out "$D/S02" --species bottlenose --species common
python3 -I experiments/h2_species_shape.py "$D/S02"
```

It reads development and evaluation, abstains on contours under 50 ms, chooses each model by file-grouped cross-validation on development, scores evaluation once and prints the tables. Seeded and deterministic; 1 to 6 minutes on 4 cores. With numpy 2.5.3 and scikit-learn 1.10.0 on the 2011 annotations expect:

| Evaluation subset | Shape | Absolute frequency | All features | Shape, file-shuffled labels (median of 20) |
| --- | ---: | ---: | ---: | ---: |
| All 12 files, balanced accuracy | 0.615 | 0.586 | 0.607 | 0.489 |
| CC0808, 1 bottlenose and 2 common files | 0.673 | 0.693 | 0.728 | 0.500 |

Counts after abstention: evaluation 3,097 bottlenose and 1,900 common contours. Other scikit-learn versions may differ slightly in the gradient-boosting fit.

## Which data count

- OpenWhistle's published train, validation and test splits separate recording sessions. Use them for benchmark numbers. For new questions, also check months and years, since nearby sessions share conditions.
- DCLDE 2011 has a development and an evaluation folder. Choose methods on development. Score evaluation once per frozen rule and record that you used it.
- Do not compare sites or species in DCLDE without a same-equipment check. Its own notes warn that equipment differs.

## H1 (T04): contour parts against matched smooth random contours

Plan: [h1-contour-parts-plan.md](h1-contour-parts-plan.md). Needs numpy. Uses the same S02 folder as above.

```sh
python3 -I experiments/h1_contour_parts.py "$D/S02"                      # evaluation, about 20 s
python3 -I experiments/h1_contour_parts.py "$D/S02" --split development  # generator check
```

It prints the bin edges, counts, a smoothness check of the null against the real contours, and the two scores by site, by file and with each file left out. Expected on evaluation with the default seed (20261221), 2011 annotations:

| Site | Whistles | Parts | Top-10 coverage, real | Null range | Next-token entropy (bits), real | Null range |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| palmyra | 1667 | 2633 | 0.821 | 0.802 to 0.816 | 2.522 | 2.467 to 2.533 |
| socal | 1430 | 1905 | 0.779 | 0.762 to 0.778 | 2.299 | 2.352 to 2.448 |

Bin edges 0.080 and 0.190 s, 1114 and 4069 Hz (from 5551 development parts); 878 of 3975 evaluation contours abstain. The last line reads `plan verdict on evaluation: refuted`. See [T04](../theories/current/contour-parts.md#result-2026-12-21) and [F01](../theories/failed/F01-contour-parts.md).

## H4o: overlap avoidance on OpenWhistle

Reruns H4 on OpenWhistle labels ([plan](h4o-overlap-avoidance-openwhistle-plan.md), [result](../theories/current/overlap-avoidance.md#replication-on-openwhistle-2026-12-22)). Needs numpy only (it imports `summary` and `local_rate` from [h4_overlap_avoidance.py](h4_overlap_avoidance.py)) and reads only `labels.csv` from the OpenWhistle export above.

```sh
python3 -I experiments/h4o_overlap_avoidance_openwhistle.py "$D/S01/classification-unbalanced"
```

It runs in about 6 s on one core, is deterministic (seed 20261222 with the session name and jitter) and checks the SHA-256 of `labels.csv` (expected `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`, revision 1026daf811). With numpy 2.x and 1,000 replicates expect:

| Set | Onsets | Observed % | Null median % | Null 2.5th % | Percentile below |
| --- | ---: | ---: | ---: | ---: | ---: |
| test, all whistles, ±5 s | 1253 | 12.37 | 14.21 | 12.45 | 1.5 |
| test, ±2 s | 1253 | 12.37 | 16.28 | 14.76 | 0.0 |
| test, ±20 s | 1253 | 12.37 | 9.26 | 7.90 | 100.0 |
| test, between signature types, ±5 s | 1143 | 2.36 | 3.24 | 2.36 | 1.5 |
| test, dense quarter, ±5 s | 492 | 20.93 | 21.75 | 18.70 | 28.7 |
| test, rest, ±5 s | 761 | 6.83 | 9.33 | 7.49 | 0.3 |
| train, all whistles, ±5 s (check) | 5848 | 13.24 | 16.21 | 15.48 | 0.0 |

Test sessions with 20 or more whistles below their null median: 11 of 20 (the rule needed 14). The last line reads `plan verdict on test: inconclusive`.

Choices the plan did not fix, written into the script before its first run: "strictly inside" means onset_other < onset < offset_other, so equal onsets do not cover each other (round one counted start_other <= onset); "below the session's null median" is strict; every statistic is read off the same jitter replicates; all sessions count in the pooled share, including one-whistle sessions; signature type is `label_name` (SW_*), and the between-type secondary ignores non-signature whistles on both sides; the dense quarter is local rate at or above each session's own 75th percentile, as round one; avoidance "shows" in a density stratum when its pooled share is below its null 2.5th percentile. Reused from round one: the jitter bounds, the seeding pattern, `summary()` and `local_rate()`; the overlap test itself is new because it is strict. Exploratory additions: same-type overlap, leave one qualifying session out, and a count of sessions tied with their null median (added after the first run; 6 of 20 on test tie, and counting ties as below would give 17 of 20, which is not the planned rule).
