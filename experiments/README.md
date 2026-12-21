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
