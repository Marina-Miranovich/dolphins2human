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

## Which data count

- OpenWhistle's published train, validation and test splits separate recording sessions. Use them for benchmark numbers. For new questions, also check months and years, since nearby sessions share conditions.
- DCLDE 2011 has a development and an evaluation folder. Choose methods on development. Score evaluation once per frozen rule and record that you used it.
- Do not compare sites or species in DCLDE without a same-equipment check. Its own notes warn that equipment differs.
