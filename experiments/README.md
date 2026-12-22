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

The export writes the clips exactly as stored, with `labels.csv` holding split, label, session (`name`), `onset` and `offset` in the session recording, duration, subtype (`whistle_type`) and `snr_db`. The per-frame f0 track goes to `f0.csv` (split, index, frame, time, Hz, confidence); the rendered f0 spectrogram image is skipped. The baseline is a mean log spectrum plus a crude pitch track with logistic regression. For reference, the OpenWhistle paper reports 10.0 macro-F1 for chance and 32.1 for its own mean-spectrogram probe on the unbalanced task.

**First run, 2026-12-21** (classification revision 1026daf811, datasets 5.2.0, numpy 2.5.5, scikit-learn 1.10.0). The unbalanced export wrote 8,354 clips and the balanced export 3,000, matching the dataset card:

| Split | Unbalanced clips | Sessions | Balanced clips |
| --- | ---: | ---: | ---: |
| train | 5,848 | 145 | 2,100 |
| validation | 1,253 | 54 | 450 |
| test | 1,253 | 62 | 450 |

Unbalanced by type: NSW_1 658, NSW_2 27, NSW_3 45, SW_Dana 335, SW_Luna 2,934, SW_Nana 521, SW_Neo 2,239, SW_Nikita 888, SW_Shy 81, SW_Yosefa 626. The baseline scores **33.1 ± 1.3 test macro-F1** (C = 1, chance 10.0), beside the paper's 32.1 for its own probe. Per-type test F1: Neo 74.7, Luna 68.0, Nikita 59.3, NSW_1 36.7, Yosefa 33.1, Dana 30.8, Nana 28.3, NSW_2, NSW_3 and Shy 0. The labels.csv SHA-256 is 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa and f0.csv's is 0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb.

Things to know before using it:

- The labeled whistles span only 2019-11-13 to 2020-03-12 (71 days). The 2019 to 2024 span belongs to the unlabeled Pretraining set (about 79 GB, no session names).
- The published splits separate sessions but not days: 57 of 71 days appear in more than one split.
- Sessions are 50 to 60 minute recordings with a median of 25 labeled whistles, which come in clusters. Labels are probably not exhaustive, so a gap between labels is not silence.
- A label is a whistle's signature *type*, not a verified caller. SW_Dana and SW_Shy are named for animals outside the five-dolphin pod that the source describes.
- Clips are cut exactly to the whistle, so they hold no background before or after it.
- The first version of `openwhistle_export.py` failed on the image column; fixed on 2026-12-21.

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

## H5 (T01): identity a month later

Tests whether a rule fixed on November 2019 to January 2020 still tells the seven OpenWhistle signature types apart in March 2020, beside a model that hears only 100 Hz to 3 kHz background ([plan](h5-identity-later-month-plan.md), [result](../theories/current/whose-whistle.md#result-2026-12-21)). Needs numpy, pandas, scikit-learn and soundfile, and the export from the OpenWhistle section above.

```sh
python3 -I experiments/h5_identity_later_month.py "$D/S01/classification-unbalanced"
```

Single thread, seeded and deterministic (two runs printed identical numbers). About 85 s with the clips in the file cache; the first read of the 7,624 wav clips can take several minutes on slow storage (8.5 minutes on the first run here). It prints counts per type and period, abstentions, the model-choice table, February and March scores with session-bootstrap intervals, per-type F1, an exploratory March confusion table, the leave-one-session-out table and a final `plan verdict:` line. Expected with OpenWhistle classification revision 1026daf811 (labels.csv SHA-256 55fd5fe3...feaafa), numpy, pandas and scikit-learn 1.10.0:

| Score (six-type macro-F1) | Whistles / sessions | Whistle model | Noise-only | Whistle minus noise (95% session bootstrap) |
| --- | ---: | ---: | ---: | --- |
| Fit period, session-grouped CV | 5327 / 173 | 0.710 | 0.186 | |
| February 2020 | 1528 / 56 | 0.744 | 0.176 | 0.568 (0.520 to 0.606) |
| March 2020 | 769 / 32 | 0.739 | 0.150 | 0.589 (0.515 to 0.632) |

Chosen: f0 confidence threshold 0.1, gradient boosting depth 3 for both feature sets. Abstentions 93 / 31 / 18. Leaving out the March session with the most correct predictions moves March to 0.752. The last line reads `plan verdict: supported`. Choices the plan left open (abstentions counted as wrong, selection on the six-type score, band layout, boosting learning rate 0.1, bootstrap details) are listed in the script's docstring and were fixed before March was scored.

## H6 (T02): whistle replies

Tests whether the next signature whistle from a different dolphin, within W seconds, can be predicted from the one before better than from session base rates ([plan](h6-whistle-replies-plan.md), [result](../theories/current/whistle-replies.md#result-2026-12-21)). Needs numpy and pandas, and only `labels.csv` from the OpenWhistle export above (classification, unbalanced, revision 1026daf811; `labels.csv` SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa).

```sh
python3 -I experiments/h6_whistle_replies.py "$D/S01/classification-unbalanced"
```

It runs in about 2 s on one core and is deterministic (seed 20261221); two runs gave identical output apart from the runtime line. With numpy 2.5.5 and pandas 3.1.2 expect W = 2 s chosen on validation (reply gain +0.229 bits, against +0.181 at 5 s and +0.155 at 10 s) and on test:

| Score | Opportunities | Sessions | Mean gain, bits | Session bootstrap 95% | Shuffle-null percentile |
| --- | ---: | ---: | ---: | --- | ---: |
| (a) all, M1 vs M0 | 465 | 47 | +0.4561 | +0.317 to +0.620 | |
| (b) replies, M1 vs M0 | 117 | 38 | +0.2796 | +0.092 to +0.477 | 100.0 (null median −0.1651, 97.5th −0.0888) |
| (b) replies, M0′ × lift′ vs M0′ | 117 | 38 | +0.1476 | +0.021 to +0.281 | |

The last line reads `plan verdict: supported`. Counts: 5,338, 1,143 and 1,143 signature whistles in 145, 54 and 62 train, validation and test sessions.

Choices the plan did not fix, made before scoring test and listed in the script's docstring: B is the next signature whistle in (onset, offset, row) order; ties in W go to the smaller W; lifts used on test are fit on train only, as (observed + 1) / (expected + 1), and (b) uses the same lifts as (a); the bootstrap draws among test sessions that have at least one opportunity of that kind (percentile interval); the null percentile is the share of replicates strictly below the observed gain; M0′ smooths the ±60 s counts toward the session share with prior weight 3.5, and the stricter line refits the lifts on train against M0′. The test-pair table, the overlap count, the other windows, the per-session table, leave-one-session-out and the gap table are descriptive additions, not part of the verdict.

## H7 (T03): copies

Tests whether a non-signature type (NSW_1 to NSW_3) is a pitch-contour copy of one signature type in OpenWhistle ([S01](../SOURCES.md#s01)) ([plan](h7-copies-plan.md), [result](../theories/current/copies.md#result-2026-12-21)). Needs numpy and pandas, and the `labels.csv` and `f0.csv` written by `openwhistle_export.py` (revision 1026daf811; the script prints both SHA-256 values and checks them against the plan).

```sh
python3 -I experiments/h7_copies.py "$D/S01/classification-unbalanced"
```

About 3 minutes on one core (numpy 2.5.5, pandas 3.1.2, Python 3.13). Every DTW pair is computed, with no sampling; it is deterministic (seed 20261221) and two runs gave identical output. It chooses the f0 confidence threshold (0.1) and each type's nearest signature on train, then scores validation and test pooled. Expected:

| N | S* (train) | d_NS | d_within | d_between | Copy index | 95% session bootstrap | 1-NN share to S* | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| NSW_1 | SW_Dana | 2.661 | 2.020 | 3.646 | 0.606 | 0.467 to 0.756 | 0.17 of 198 | inconclusive |
| NSW_2 | SW_Shy | 4.423 | 3.590 | 4.290 | -0.189 | -5.419 to 1.306 | 0.00 of 7 | refuted |
| NSW_3 | SW_Dana | 3.850 | 2.020 | 3.646 | -0.125 | -0.646 to 0.357 | 0.08 of 13 | refuted |

Train 1-NN accuracy among signatures: 0.779, 0.774 and 0.753 at thresholds 0.1, 0.3 and 0.5. The last lines read `plan verdict: inconclusive` and one verdict per type. The script also prints the shape-only secondary, a cross-session-pairs and leave-one-session-out sensitivity, and the timing check (exploratory here, since no type was supported). The choices the plan left open are printed at the top of the output.

## H8 (NEW): signature drift

Tests whether each OpenWhistle signature subtype's session median contour grows less similar with the day gap between sessions ([plan](h8-signature-drift-plan.md), [track](../theories/current/signature-drift.md)). Needs numpy, scipy and pandas. Uses the OpenWhistle export above (`labels.csv` and `f0.csv`, revision 1026daf811).

```sh
python3 -I experiments/h8_signature_drift.py "$D/S01/classification-unbalanced"
```

About 8 minutes on one core, most of it the 1-nearest-neighbour DTW on train that chooses the confidence threshold. Seeded and deterministic (two runs gave identical output). It prints the threshold choice, the primary table, a distance-by-gap table, the SNR condition check, the pooled-subtype secondary and `plan verdict: inconclusive`. Threshold chosen on train: 0.1 (1-NN accuracy 0.779, against 0.774 at 0.3 and 0.753 at 0.5). Expected primary results:

| Type | Dominant subtype | Sessions | Days | Pairs | Spearman rho | p | SNR rho | SNR p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SW_Luna | 40 | 111 | 54 | 6011 | 0.067 | 0.0610 | 0.001 | 0.4505 |
| SW_Neo | 3 | 63 | 39 | 1922 | -0.013 | 0.6180 | -0.001 | 0.4775 |
| SW_Nikita | 32 | 21 | 18 | 207 | 0.113 | 0.1625 | 0.165 | 0.0725 |
| SW_Nana | 16 | 24 | 19 | 271 | -0.100 | 0.8970 | -0.039 | 0.6885 |
| SW_Yosefa | 58 | 28 | 16 | 363 | 0.141 | 0.0845 | -0.044 | 0.6650 |
| SW_Dana | 66 | 28 | 21 | 371 | 0.034 | 0.3270 | 0.051 | 0.1945 |

0 of 6 types positive with p < 0.05; median rho 0.0504, just above the 0.05 refutation line. SW_Shy has no session with 3 whistles of its dominant subtype and is not reported. Pooled over subtypes, SW_Luna (rho 0.103, p 0.0015) and SW_Yosefa (0.101, p 0.0090) are positive. Choices the plan left open are listed in the script's docstring; the day-block shuffle, leave-one-session-out range and gap-band table are labelled additions.

## H1o (T04): contour parts on OpenWhistle

Plan: [h1o-contour-parts-openwhistle-plan.md](h1o-contour-parts-openwhistle-plan.md). Reruns round one's test on OpenWhistle f0 tracks ([S01](../SOURCES.md#s01), revision 1026daf811). Needs numpy and pandas and the folder written by `openwhistle_export.py`. It imports round one's parts, tokens, scores and null generator from `h1_contour_parts.py` unchanged.

```sh
python3 -I experiments/h1o_contour_parts_openwhistle.py "$D/S01/classification-unbalanced"               # test, about 15 s on 1 core
python3 -I experiments/h1o_contour_parts_openwhistle.py "$D/S01/classification-unbalanced" --split train # generator check, about 90 s
```

It checks the two input checksums, prints the open choices, bin edges from train, counts at clip, part and session level, the smoothness check, the primary scores, every leave-one-session-out fold, an exploratory bin-share diagnostic and the two secondaries. Seeded and deterministic (two runs gave identical output). Expected on test with the default seed (20261221), numpy 2.5.5 and pandas 3.1.2:

| Test set | Whistles | Parts | Top-10 coverage, real | Null range | Next-token entropy (bits), real | Null range |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| all | 1221 | 4966 | 0.765 | 0.917 to 0.932 | 2.632 | 2.183 to 2.237 |
| NSW | 109 | 418 | 0.811 | 0.891 to 0.938 | 2.293 | 1.887 to 2.137 |
| SW pooled | 1112 | 4548 | 0.774 | 0.920 to 0.936 | 2.625 | 2.180 to 2.234 |
| SW, mean within type | 1112 | | | | 2.111 | 1.852 to 1.966 |

Bin edges 0.040 and 0.160 s, 1593 and 7345 Hz (from 25999 train parts); 32 of 1253 test clips abstain; 0 of 62 leave-one-session-out folds beat the null. The last line reads `plan verdict on test: refuted`. See [T04](../theories/current/contour-parts.md#replication-on-openwhistle-2026-12-22).

## H3o: bout repetition on OpenWhistle

Plan: [h3o-bout-repetition-openwhistle-plan.md](h3o-bout-repetition-openwhistle-plan.md). Track: [bout repetition](../theories/current/bout-repetition.md#replication-on-openwhistle-2026-12-22). Needs numpy and pandas, and the `labels.csv` and `f0.csv` written by `openwhistle_export.py` (S01 revision 1026daf811). It reuses `dtw_batch` and `allowed_shifts` from `h3_bout_repetition.py` and round one's duration weight 0.15.

```sh
python3 -I experiments/h3o_bout_repetition_openwhistle.py "$D/S01/classification-unbalanced"
```

About 3 s on one core. It checks both input checksums, prints the 14 choices fixed before scoring, a per-session table for (A) all whistles and (B) same signature type, labelled sensitivity lines, two counterexamples and the lines `plan verdict (A): supported` and `plan verdict (B): refuted`. Seeded and deterministic (two runs gave identical output). Expected on the published test split (1,253 whistles, 62 sessions, 37 abstain):

| Part | Qualifying sessions | Near closer | Median of session medians (near minus mean far) | Bootstrap 95% | Shift null 2.5th percentile | Share of null at or below observed | Candidate repeats |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| (A) all whistles | 18 | 17 of 18 | -0.046 | -0.070 to -0.034 | -0.037 | 0.001 | 53 of 453 (11.7%) |
| (B) same signature type | 7 | 5 of 7 | -0.025 | -0.030 to +0.003 | -0.033 (4 sessions) | 0.536 | 13 of 218 (6.0%) |

With far as a median over candidates instead of the planned mean (sensitivity): (A) -0.024, (B) -0.004.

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
