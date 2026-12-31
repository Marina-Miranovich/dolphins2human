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

## H9 signature anatomy (read by eye)

Plan: [h9-signature-anatomy-plan.md](h9-signature-anatomy-plan.md). Track: [signature anatomy](../theories/current/signature-anatomy.md). Hand codes: [h9-reading.csv](h9-reading.csv); core descriptions: [h9-core-shapes.md](h9-core-shapes.md). Needs numpy, scipy, matplotlib (with Pillow) and pandas; no trained model and no `f0.csv`.

```sh
python3 -I experiments/h9_signature_anatomy.py "$D/S01/classification-unbalanced"
# add --reading-dir "$HOME/h9-reading" to also write the unlabeled sheets the reader coded
# (positions 1 to 10 and 11 to 30 per type) and contour-overlay check sheets
```

It checks the labels.csv SHA-256 (55fd5fe3...), draws the seeded sample (210 clips: 30 per type, 6 per month, Shy 7/6/6/6/5), computes the verdict from the hand codes, prints the automatic contour features and pair comparisons, and rewrites the 10 PNGs in `assets/figures/h9/` (about 1.5 MB). About 15 to 20 s on 4 cores with the wavs cached, about 1 minute cold. Deterministic: two runs print identical output. Expect:

| Type | Readable | Yes | Partly | No | Unreadable | Match | Loop counts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| SW_Dana | 30 | 27 | 3 | 0 | 0 | 1.000 | 1:30 |
| SW_Luna | 30 | 16 | 13 | 1 | 0 | 0.967 | 1:29 |
| SW_Nana | 30 | 25 | 5 | 0 | 0 | 1.000 | 1:30 |
| SW_Neo | 30 | 16 | 12 | 2 | 0 | 0.933 | 1:28 |
| SW_Nikita | 26 | 19 | 5 | 2 | 4 | 0.923 | 1:20 2:2 3:2 |
| SW_Yosefa | 29 | 23 | 4 | 2 | 1 | 0.931 | 1:27 |
| SW_Shy | 29 | 19 | 9 | 1 | 1 | 0.966 | 1:25 2:3 |

and the line `types with >=80% match: 6 of 6 (need 5); types with >=2 loop counts each >=10%: 0 of 6 (need 3); types below 60% match: 0 of 6 (refuted at 3). Verdict: inconclusive`. Pair check: Neo vs Dana start 8.31 vs 16.03 kHz (p 6.71e-10); Nana vs Yosefa start 6.40 vs 6.68 kHz (p 0.265), end 11.80 vs 9.78 kHz (p 0.00343). The hand codes are a manual step: rerunning the script repeats the tables from the committed CSV, not the reading.

## H9 blind second-reader audit

Plan: [h9-blind-audit-plan.md](h9-blind-audit-plan.md) (committed before any blind sheet was opened). Frozen blind second-reader codes: [h9-blind-reading.csv](h9-blind-reading.csv) (committed before unblinding and never edited afterward). Track: [signature anatomy](../theories/current/signature-anatomy.md#blind-second-reader-audit-2026-12-22). Reconstructs the `B001` to `B210` blind shuffle deterministically from `labels.csv` (`h9_signature_anatomy.load_labels`, `draw_sample` seed `20261222`, permutation seed `20261223`) and scores `h9-blind-reading.csv` against OpenWhistle's true labels and Reader 1's `h9-reading.csv`. Needs numpy, pandas, scipy and matplotlib (via `h9_signature_anatomy`); reads only `labels.csv` (SHA-256 `55fd5fe3...`), no wav files and no `f0.csv`.

```sh
python3 -I experiments/h9_blind_audit.py "$D/S01/classification-unbalanced"
```

Runs in a few seconds and is deterministic (10,000 bootstrap replicates, seed `20261223`; two runs print byte-for-byte identical output). Expect:

| Metric | Expected |
| --- | --- |
| Overall 7-way blind accuracy (all 210, chance 14.3%) | **0.762** (160/210; clip 95% CI 0.705–0.814; session 95% CI 0.708–0.812); macro-F1 **0.764** |
| Six main types only (180 clips, chance 16.7%) | **0.772** (139/180; clip 95% CI 0.711–0.833); 6-type macro-F1 **0.783** |
| Duration-only LOSO baselines (no contour shape) | Nearest median acc 0.238 (macro-F1 0.178); 1D log-Gaussian acc 0.233 (macro-F1 0.155) |
| Split by H9 position | Pos 1–10: 0.743 (52/70); Pos 11–30: 0.771 (108/140) |
| Per-type recall (all 7 types >= 0.50) | Dana 0.867, Luna 0.800, Nana 0.667, Neo 0.900, Nikita 0.667, Yosefa 0.733, Shy 0.700 |
| Pair spotlights | Neo vs Dana: **0/60** mutual swaps (53/60 correct); Nana vs Yosefa: **13/60** (21.7%) mutual swaps (8 Nana→Yosefa, 5 Yosefa→Nana) |
| Accuracy by Reader 1 `core_match` | `yes` 0.883 (128/145), `partly` 0.569 (29/51), `no` 0.125 (1/8), `unreadable` 0.333 (2/6) |
| Inter-rater agreement | Readability 0.976 (205/210); true-type strict `yes` 0.843 (kappa 0.646); conditional exact match 0.888 (kappa 0.616); loop count exact 0.975 (153/157; `1` vs `>=2` 0.981, kappa 0.814) |
| Pre-registered verdict | `plan verdict: supported` |

The blind codes are a manual step frozen before unblinding; rerunning the script reproduces all scoring, bootstrap CIs, confusion matrices and agreement statistics from the committed CSVs.

## H10 (T02): pair timing and direct reading

Asks whether H6's two carrying pairs, Neo then Dana and Nana then Yosefa within 2 s, look like exchanges, two-part whistles or shared bouts ([plan](h10-pair-timing-plan.md), [result](../theories/current/whistle-replies.md#round-three-timing-and-direct-reading-h10-2026-12-22)). No classifier, embedding or trained model, and no `f0.csv`. Reads `labels.csv` from the OpenWhistle export (classification, unbalanced, revision 1026daf811; SHA-256 55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa, checked by the script) and, for the spectrogram sheets, the wav clips beside it.

Numbers only (numpy and pandas):

```sh
python3 -I experiments/h10_pair_timing.py "$D/S01/classification-unbalanced" --no-figures
```

Numbers and figures (also needs matplotlib, scipy and soundfile; writes 16 PNGs, about 2.6 MB, to `assets/figures/h10/`):

```sh
python3 -I experiments/h10_pair_timing.py "$D/S01/classification-unbalanced"
```

Where matplotlib, scipy or soundfile are installed only in the user site, `-I` hides them; run the second command as `python3 -E -P …` instead (no script or current directory on the path, environment variables ignored). Add `--sample-csv FILE` to write the 50 sampled pairs.

It takes about 12 s without figures and about 30 s with them on one core, and is deterministic (seed 20261222): two runs gave identical output apart from the runtime line, and the figure run prints the same tables. With numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, matplotlib 3.11.2 and soundfile 0.14.0 expect:

| A then B | Observed | Null median | Null 97.5th | Percentile below | Gap median (s) | Gap IQR | Overlap share | A-then-B share | Pair / random abs SNR diff (dB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Neo then Dana | 74 | 3 | 9 | 100.0 | +1.130 | 0.665 | 0.027 | 0.612 | 3.98 / 5.14 |
| Nana then Yosefa | 70 | 1 | 9 | 100.0 | +0.261 | 0.752 | 0.300 | 0.673 | 2.72 / 4.22 |
| Dana then Neo (reverse) | 47 | 3 | 9 | 100.0 | +0.928 | 0.599 | 0.085 | | |
| Yosefa then Nana (reverse) | 34 | 1 | 8 | 100.0 | +0.548 | 0.918 | 0.294 | | |
| Luna then Nana (control) | 22 | 5 | 16 | 99.2 | | | | | |
| Dana then Nikita (control) | 11 | 1 | 4 | 100.0 | | | | | |

The verdict lines read `Neo then Dana: exchange.` and `Nana then Yosefa: inconclusive.`; the all-pairs table ends `Ordered pairs above their null 97.5th: 33 of 42; above the local null's 97.5th: 26 of 42`.

Choices the plan did not fix, written into the script docstring:

- B is the first B whistle whose onset is strictly after A's onset; each A counts at most once; one B whistle may be matched by two A whistles (it happens: Yosefa index 1265).
- The null shifts B's onsets modulo the session length (`recording_duration`); A's windows are not wrapped. The percentile is the share of draws strictly below the observed count. The reverse pair shifts A's whistles.
- "Two control pairs" was read as one per main pair: A′ then B′, A′ the other signature type with the closest whistle count to A, B′ the remaining type closest to B (counts over all splits): Luna then Nana and Dana then Nikita.
- Joint occurrences for the order share are the A-then-B pairs plus the B-then-A pairs, each counted by the same rule.
- The random SNR baseline is the median absolute difference over all A × B whistle combinations within the sessions that have at least one pair (missing SNR dropped).
- Direct reading: 25 pairs per main pair drawn without replacement with the seed, in sheets of 5; STFT with a 1,024-sample Hann window and 87.5% overlap, 2 to 22 kHz, colour range from each clip's 75th to 99.8th dB percentile. Notes were written by hand from the sheets plus larger scratch renders of 12 pairs; they are a manual step another person should repeat, not a computed result.
- Raster sessions: the two sessions with most labeled whistles and the session at the median count (sorted by count, index len // 2), whole session and densest 60 s; plus each main pair's session with most pairs (ties by name), densest 60 s of those two types.

Descriptive additions, not part of the verdict: the all-pairs table, a sensitivity null that shifts B by 5 to 60 s either way, splits and leave-the-busiest-session-out, gap bins and self-repeat gaps, box-overlap sharing and dataset-wide double labels, Neo then Dana then Neo chains, and the repeat-or-switch table.

## H11: when and where the non-signature whistles happen

Plan: [h11-non-signature-context-plan.md](h11-non-signature-context-plan.md). Track: [non-signature context](../theories/current/non-signature-context.md). No classifier, embedding or trained model, and `f0.csv` is not read. The statistics need only numpy; `--figures` also needs matplotlib. Spectrograms and the sign test are written out in numpy.

`$D` is the OpenWhistle classification, unbalanced config ([S01](../SOURCES.md#s01)) as written by `openwhistle_export.py`: `labels.csv` (sha256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`, checked by the script) and `train/`, `validation/`, `test/` wav clips named `<index>.wav` with six digits.

```sh
python3 -I experiments/h11_non_signature_context.py "$D"                                   # statistics, about 20 s
python3 -I experiments/h11_non_signature_context.py "$D" --figures assets/figures/h11 --peaks  # plus figures and peak tracks
```

On the machine this was run on, matplotlib was installed only in the user's site-packages, which `-I` hides, so the second command was run as `python3 -P ...` (no script or working folder on the import path, user site kept). With figures and peak tracks it took about 80 s, most of it reading about 1,600 wav clips from a network folder. The seed is fixed (20261222); two runs print identical statistics.

Expected output (key lines):

| Step | Expected |
| --- | --- |
| Counts | 8,354 labeled whistles, 261 sessions, 730 NSW (NSW_1 658, NSW_2 27, NSW_3 45) |
| (1) Top-20% share | 0.768 (null median 0.540, 97.5th 0.568, percentile 100.0); 561 of 730 NSWs in the top 52 sessions |
| (1) Share variance | 0.02082 (null median 0.00839, 97.5th 0.01530, percentile 100.0) |
| (2) n10 per session | NSW higher in 50, lower in 63, tied in 20 of 133 sessions (0.376); two-sided sign test p = 0.2589 |
| (2) k10 per session | 40 higher, 48 lower, 45 tied (0.301); p = 0.4557 |
| Coverage | labeled per minute 0.667 with NSW vs 0.285 without; concentration holds in quartiles 2, 3 and 4 (3 of 4) |
| Self-neighbors | NSW_1 473 of 658 (0.719) vs null mean 163.6 |
| Verdict | (1) holds, (2) does not hold: **inconclusive** |

Figures written to `assets/figures/h11/`: `session-counts-vs-null.png`, `time-of-day.png`, `dense-session-timeline.png`, eleven contact sheets `sheet-*.png` (2.1 MB in all) and `sheet-index.csv`, which maps each tile to its clip. The hand codes for those tiles are in [h11-nsw-reading.csv](h11-nsw-reading.csv): one row per tile, with `shape` (downsweep, plateau-drop, hump, hump-drop, drop-flat, upsweep, flat, multi, unclear), rough `start_khz` and `end_khz` read off the tile, and `legibility` (clear, faint, unclear). They are manual and are not reproduced by the script.

## H12 (T05): lagoon-to-wild whistle detector transfer

Plan: [h12-wild-transfer-plan.md](h12-wild-transfer-plan.md). Track: [wild transfer](../theories/current/wild-transfer.md). Needs numpy, pandas, scipy, scikit-learn and soundfile. Reads OpenWhistle `Detection-Finetuning` ([S01](../SOURCES.md#s01), revision `c2e89807b51142e106b76d486f4cf620ec63c1fb`; `labels.csv` SHA-256 `e86b0165c8ef9a415af18d2feb1ed6ee7af428f8c572a7545699fb308d178a11`) and all six DCLDE 2011 bottlenose evaluation WAV + `.ann` pairs ([S02](../SOURCES.md#s02), verified against `manifest-2011.csv` and `manifest-eval-wavs.csv`).

```sh
python3 -I experiments/h12_wild_transfer.py "$D/S01/detection" "$D/S02"
```

Single-threaded, seeded (`20261222`) and deterministic (two runs printed identical output apart from the `runtime:` line; about 2 minutes on one core). It verifies all input SHA-256 checksums, selects one of eight classifiers and its F1 threshold strictly on OpenWhistle `train`/`validation` (38 gain-, tilt-, and pitch-location-invariant 3–22 kHz tonal ridge features), calibrates three simple energy baselines (`B1` peak-to-median, `B2` temporal burstiness, `B3` 3–22 vs 0.5–48 kHz band ratio) on OpenWhistle `validation`, and scores the frozen models once on OpenWhistle `test` and DCLDE 2011 evaluation (192 kHz WAVs polyphase-decimated 2:1 to 96 kHz, 0.500 s windows, 0.250 s hop).

Expected output (chosen on OpenWhistle `validation`: `LR(C=10.0)`, frozen threshold `0.7200`, val PR-AUC `0.9979`; `B1` threshold `21.503 dB`):

| Evaluation subset | Model | F1 | Recall | Precision | FPR | PR-AUC | ROC-AUC | Rec@FPR10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| OpenWhistle `test` (840 clips) | OW `LR(C=10.0)` | 0.982 | 0.969 | 0.995 | 0.005 | 0.996 | 0.993 | 0.993 |
| OpenWhistle `test` (840 clips) | `B1` (peak-med) | 0.753 | 0.931 | 0.633 | 0.540 | 0.721 | 0.778 | 0.295 |
| DCLDE pooled (3,121 windows) | OW `LR(C=10.0)` | 0.844 | 0.732 | 0.995 | 0.008 | 0.982 | 0.956 | 0.903 |
| DCLDE pooled (3,121 windows) | `B1` (peak-med) | 0.313 | 0.203 | 0.675 | 0.212 | 0.709 | 0.556 | 0.117 |
| DCLDE Palmyra Atoll (1,608 windows) | OW `LR(C=10.0)` | 0.836 | 0.720 | 0.996 | 0.012 | 0.988 | 0.950 | 0.890 |
| DCLDE Southern California (1,513 windows) | OW `LR(C=10.0)` | 0.855 | 0.751 | 0.994 | 0.006 | 0.979 | 0.967 | 0.928 |

Event-level merged detections on DCLDE pooled (2,479 qualifying contours `>= 50 ms` in 3–22 kHz out of 3,975 total): OW contour recall `0.905` (`2,244/2,479`), merged-event recall `0.770` (`530/688`), predicted-event precision `0.994` (`171/172`), event F1 `0.868` (vs `B1` contour recall `0.296`, event F1 `0.312`). OW beats `B1` on F1 and PR-AUC in 6 of 6 files and all 6 leave-one-file-out folds (`dF1` `+0.475` to `+0.586`, `dPR-AUC` `+0.133` to `+0.315`). Non-overlapping 0.5 s windows (`n = 1,562`) give OW F1 `0.842` vs `B1` `0.319`. The last line reads `plan verdict: supported`. Choices the plan left open are listed in `OPEN_CHOICES` and printed at the top of the output.

## H14 (T02): Neo then Dana in continuous audio

Plan with amendments: [h14-neo-dana-later-years-plan.md](h14-neo-dana-later-years-plan.md). Result: [T02, H14](../theories/current/whistle-replies.md#continuous-audio-h14-2026-12-22). Scripts: [h14_detector.py](h14_detector.py) (contour templates), [h14_neo_dana_later_years.py](h14_neo_dana_later_years.py) (everything scored), [h14_challenge.py](h14_challenge.py) (exploratory checks). Needs numpy, scipy, soundfile, pyarrow, fsspec, aiohttp, and matplotlib for the sheet.

Get the original parquet shards (3.4 GB labeled, 8.4 GB continuous), then build ridge maps in a work folder outside the checkout:

```sh
H=https://huggingface.co/datasets/dolphinteam; C="$D/S01/cls"; P="$D/S01/pre"; WORK="$D/h14"; mkdir -p "$C" "$P" "$WORK"
R=1026daf811f1f134d98a977e0cdd1e1129692497; V=54c553f64910e23a8d4d65365d9bb87248b5ccf6
for s in train:6 validation:2 test:2; do n=${s#*:}; for i in $(seq 0 $((n-1))); do
  curl -fL -o "$C/${s%:*}-$i.parquet" "$H/OpenWhistle-Classification-Finetuning/resolve/$R/unbalanced/${s%:*}-0000$i-of-0000$n.parquet"; done; done
for i in $(seq -w 0 16); do f=validation-000$i-of-00017.parquet; curl -fL -o "$P/$f" "$H/OpenWhistle-Pretraining/resolve/$V/data/$f"; done

S=experiments/h14_neo_dana_later_years.py
python3 -P $S labeled "$C" "$WORK"        # 8,354 clips, about 40 s
python3 -P $S segments "$P" "$WORK"       # 3,370 segments, about 3.5 min
python3 -P $S early "$WORK"               # streams about 41 GB, keeps 2,340 segments, 20 to 30 min
```

Then score, on 6 processes, deterministic (seed 20261222):

```sh
python3 -P $S check "$WORK" validation    # detector on labeled clips (also: test)
python3 -P $S score "$WORK" dev           # 2019 and 2020 segments used to tune the threshold
python3 -P $S score "$WORK" count         # 2021 onward, number of Dana detections only
python3 -P $S repertoire "$WORK"          # rates and contour direction by year
python3 -P $S score "$WORK" early         # the scored test
python3 -P $S sheet "$WORK" early pairs.png
python3 -P experiments/h14_challenge.py "$WORK"
```

| Step | Expected |
| --- | --- |
| `check`, validation / test | Neo clips found as Neo 0.56 / 0.50, as Dana 0.00 / 0.00; Dana clips found as Dana 0.44 / 0.34, as Neo 0.00 / 0.00 |
| `score count` | 2021: 0 Dana in 1,820 segments; 2023: 3 in 1,055; 2024: 0 in 197 |
| `score early` | 2,340 segments, Neo 576, Dana 117; P1 44 of 576 against 10 of 2,344, null 34, 97.5th 39; P2 44 forward, 37 backward, +0.17 [−0.09, +0.50] |
| `sheet` | 63 pairs drawn |

`-P` keeps the working folder off the import path; the scripts import each other, so `-I` also works. Two manual steps: the threshold was chosen after reading 34 development detections by eye, and the 63 counted pairs were read by eye (one reader, an agent, not blind to the question). A second count in plain loops, written separately and kept out of the repository, gave the same 44, 37 and null (34, 97.5th 39). The `score test` command exists because the plan foresaw it; it was never run.

## H13 (NEW-non-signature-context): do `NSW_1` bouts start right after `SW_Dana`?

Pre-registered test of whether `NSW_1` bout onsets start within `W` seconds after an `SW_Dana` whistle more often than after other signature whistles of the same session, beyond circular and local (`±5` to `±60 s`) within-session time-shift nulls ([plan](h13-nsw1-after-dana-plan.md), [result](../theories/current/non-signature-context.md#h13-do-nsw_1-bouts-start-right-after-sw_dana-2026-12-22)). Needs only numpy and pandas, and reads only `labels.csv` from the OpenWhistle unbalanced export ([S01](../SOURCES.md#s01), revision `1026daf811`; `labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`, checked by the script). No classifier, embedding, trained model, audio, or `f0.csv`.

```sh
python3 -I experiments/h13_nsw1_after_dana.py "$D/S01/classification-unbalanced"
```

Runs in under 1 s on one core and is deterministic (seed `20261222`; two runs printed identical output apart from the runtime line). Parameters frozen on `train` (145 sessions): bout gap `G = 5.0 s`, trigger window `W = 2.0 s`. Scored once on `validation + test` pooled (116 held-out sessions: 39 with `NSW_1` -> 98 bouts; 18 with both `NSW_1` and `SW_Dana`, holding 50 `SW_Dana` whistles and 46 `NSW_1` bouts). Expected on held-out:

| Trigger (same 18 sessions) | SW | Obs | E_circ | Circ 97.5th | Circ pct | R_circ | Loc mean | Loc 97.5th | Loc pct | Exc/100 SW |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SW_Dana | 50 | 2 | 0.11 | 1.0 | 99.4 | 4.12 | 0.35 | 2.0 | 95.5 | +3.79 |
| SW_Luna | 284 | 4 | 0.70 | 3.0 | 98.7 | 3.75 | 2.65 | 6.0 | 72.7 | +1.16 |
| Other6_pooled | 637 | 4 | 1.36 | 4.0 | 94.5 | 2.43 | 4.09 | 8.0 | 40.6 | +0.42 |

Key diagnostics: `delta_exc_rate = +3.37` per 100 whistles (95% session bootstrap CI `-0.95` to `+8.43`); 1 of 2 matched `SW_Dana -> NSW_1` bouts overlaps (`-0.485 s`, 83% of shorter box); reverse `NSW_1 -> SW_Dana` occurs 5 times (`100.0th` circular and local; forward share `0.286`); 0 hits in `validation`, 2 in `test`; 16 of 18 qualifying sessions have 0 hits; across all 39 held-out `NSW_1` sessions, `SW_Luna` has 12 hits (`R_circ = 7.92`, `100.0th` circular, `99.7th` local). The last line reads `plan verdict: inconclusive`.

## H15 (NEW-whistle-ending): online within-whistle ending forecast and cross-ocean transfer

Plan: [h15-whistle-ending-plan.md](h15-whistle-ending-plan.md). Track: [whistle ending](../theories/current/whistle-ending.md). Adapts `whales2human`'s W01 online closing forecast with matched-peer and ceiling controls, W04 frozen transfer, and T-1374 segment slope autocorrelation ([S10](../SOURCES.md#s10)) to bottlenose dolphin contours in OpenWhistle ([S01](../SOURCES.md#s01), revision `1026daf811`) and DCLDE 2011 ([S02](../SOURCES.md#s02), 2011 annotations). Needs numpy, pandas, and scipy; zero ML.

```sh
python3 -I experiments/h15_whistle_ending.py "$D/S01/classification-unbalanced" "$D/S02"
```

Runs in about 12 s on one core and is deterministic (seed `20261222`; two consecutive runs produce byte-identical output). Verifies `S01` `labels.csv` (`55fd5fe3...`), `f0.csv` (`0b4cf15f...`), and `S02` `manifest-2011.csv` (`0cc292fa...`, 17/17 `.ann` files), runs an independent zero-shared-code plain-Python recount on `S01 test` and `S02 evaluation`, and prints primary matched-peer, elapsed-hazard, non-ceiling, per-file, leave-one-group-out, counterexample, and T-1374 tables. Expected key rows (`Delta = 120 ms`):

| Collection | Eligible | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Hazard | Equal-group lift | Non-ceiling lift |
| --- | ---: | ---: | --- | --- | --- | ---: | ---: | ---: |
| `S01 train` (design) | 5,311 | 2,474 | 37.3% (922/2,474) | 25.6% (633.50) | +11.7 pp (+9.5 to +13.8 pp) | 22.6% | +11.3 pp (137s) | +11.5 pp |
| `S01 validation` | 1,097 | 440 | 35.9% (158/440) | 25.4% (111.67) | +10.5 pp (+4.9 to +16.0 pp) | 22.9% | +8.2 pp (45s) | +10.7 pp |
| `S01 test` (primary) | 1,121 | 470 | 39.1% (184/470) | 27.8% (130.67) | +11.3 pp (+5.8 to +16.5 pp) | 22.9% | +9.0 pp (46s) | +11.5 pp |
| `S02 dev` (bottlenose) | 1,846 | 733 | 38.9% (285/733) | 33.9% (248.50) | +5.0 pp (+0.1 to +9.5 pp) | 37.8% | +2.2 pp (9f) | +5.1 pp |
| `S02 eval` (all 6 files) | 1,486 | 604 | 40.1% (242/604) | 36.3% (219.33) | +3.8 pp (-3.6 to +8.6 pp) | 37.1% | +3.7 pp (6f) | +3.3 pp |
| `S02 eval palmyra` | 864 | 340 | 39.1% (133/340) | 35.0% (118.83) | +4.2 pp (-3.0 to +9.6 pp) | 35.6% | +4.1 pp (3f) | +4.5 pp |
| `S02 eval socal` | 622 | 264 | 41.3% (109/264) | 38.1% (100.50) | +3.2 pp (-6.2 to +10.4 pp) | 38.7% | +3.4 pp (3f) | +2.1 pp |

T-1374 secondary (60 ms slope segments, `>= 4` segments): `S01 test` Spearman lag-1 `+0.540` vs lag-2 `+0.409` (`D = +0.131`, 94% of 33 sessions positive; adjacent interior `+0.550` vs final `+0.362`), `S02 eval` lag-1 `+0.733` vs lag-2 `+0.464` (`D = +0.268`, 100% of 6 files positive; adjacent interior `+0.735` vs final `+0.720`). Last line reads `plan verdict: supported (ledger verdict: supported)`.

## H16 (T02): omnibus multi-scale cross-type voice dependence and shadow-bout control

Adapts `whales2human`'s T-1027 omnibus multi-scale displaced-twin and shadow-rhythm methodology ([S10](../SOURCES.md#s10)) to OpenWhistle's seven signature whistle types ([S01](../SOURCES.md#s01)) ([plan](h16-voice-dependence-plan.md), [result](../theories/current/whistle-replies.md#round-four-omnibus-multi-scale-timing-marks-and-shadow-bout-control-h16-2026-12-22)). Needs numpy, pandas and scikit-learn, and reads `labels.csv` (SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`) and `f0.csv` (SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`) from the OpenWhistle classification (unbalanced) export, revision `1026daf811`.

```sh
python3 -I experiments/h16_voice_dependence.py "$D/S01/classification-unbalanced"
```

About 38 s on one core, seeded (`--seed 20261222`) and deterministic (two runs produced byte-identical output apart from `runtime_sec`). Verifies both SHA-256 checksums and runs an independent zero-shared-code `csv.DictReader` plain-loop recount asserting exact equality on all 11 held-out real timing bins and unrestricted `e2s < 0`. Fits L2-regularized logistic discriminants (`alpha = 4.0`, `fit_intercept = False`, unit L2 norm) strictly on qualifying `S01 train` sessions (116 sessions, 56 days) and scores held-out `validation + test` pooled (62 qualifying sessions, 44 days, 1,926 `SW_*` whistles) once. Expected key outputs:

| Family / Twin (held-out `val + test`, 62 sessions, 44 days) | Sessions `> 0` | Days `> 0` | Mean | Day 95% CI | `p_sess` / `p_day` |
| --- | ---: | ---: | ---: | --- | --- |
| PosCtrl (`< 0.5 s`, sign `-1`) [wide] | 55/62 (88.7%) | 39/44 (88.6%) | +0.224 | +0.082 to +0.343 | 0.0014 / 0.0024 |
| PrimaryTiming (10) [wide] | 48/62 (77.4%) | 39/44 (88.6%) | +2.035 | +1.557 to +2.565 | 0.0001 / 0.0001 |
| MarksOnly (4) [wide] | 40/62 (64.5%) | 34/44 (77.3%) | +0.544 | +0.354 to +0.743 | 0.0001 / 0.0001 |
| PosCtrl (`< 0.5 s`, sign `-1`) [tight] | 50/62 (80.6%) | 39/44 (88.6%) | +0.585 | +0.462 to +0.704 | 0.0001 / 0.0001 |
| PrimaryTiming (10) [tight] | 50/62 (80.6%) | 39/44 (88.6%) | +0.582 | +0.427 to +0.747 | 0.0001 / 0.0001 |
| MarksOnly (4) [tight] | 24/62 (38.7%) | 18/44 (40.9%) | +0.095 | −0.141 to +0.369 | 0.2143 / 0.4730 |
| Drop `Neo<->Dana`, `Nana<->Yosefa`, & `>= 50%` overlap [tight, frozen] | 41/62 (66.1%) | 31/44 (70.5%) | +0.458 | +0.308 to +0.624 | 0.0001 / 0.0001 |

Key held-out pooled ratios: `co_0_0.5` `0.354×` Wide / `0.176×` Tight (driven by a hard `0.400 s` pipeline dead-time across all `SW_*` labels), `on_1_2` `2.637×` Wide / `1.510×` Tight, `e2s_0.5_1` `3.031×` Wide / `1.834×` Tight. Planted-world calibration: `nothing_planted` 1/20 Wide, 0/20 Tight; `shared_30s_bouts` 10/10 Wide, 2/10 Tight; `reply_10/20/40pct` 10/10 both. Shadow-bout rivals pass frozen Tight in 0–2/10 replicates (`shadow_deadtime_0.4s` max `e2s_0.5_1` Tight `1.21×` vs real `1.834×`). Final lines read `marks-only reading: no fine-scale mark signal beyond timing` and `plan verdict: supported`.

## H17 (T02): unanswered signature whistles with time-reversal control

Tests whether an unanswered signature whistle in an active multi-type stretch causes the caller to repeat sooner (contact-call persistence, `D < 0`) or fall silent (conversation quit, `D > 0`), guarded by exact time reversal (`D = F − R`) and a 200-world planted-reaction calibration ([plan](h17-unanswered-whistles-plan.md), [result](../theories/current/whistle-replies.md#round-four-unanswered-signature-whistles-and-time-reversal-control-h17-2026-12-22)). Needs numpy and pandas, and reads only `labels.csv` from the OpenWhistle classification (unbalanced) export ([S01](../SOURCES.md#s01), revision `1026daf811`; `labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`, verified at runtime).

```sh
python3 -I experiments/h17_unanswered_whistles.py --self-test
python3 -I experiments/h17_unanswered_whistles.py "$D/S01/classification-unbalanced"
```

Runs in about 32 s on one core and is strictly deterministic (seed `20261222`; two runs produced byte-for-byte identical output). Includes an exact involution check (`max |Fwd(mirror) − Rev(orig)| = 0.00e+00`), an independent zero-shared-code plain-loop recount (max abs diff `5.551e-17`), per-signature-type breakdown, leave-one-session-out bounds, a 12-cell `(C, H)` window sensitivity grid, and a 200-world planted-reaction calibration on the 116 held-out session timelines. Expected primary results (`C = 10 s`, `H = 10 s`, `P = 60 s`, `M = 60 s`, 802 forward / 765 backward held-out opportunities across 116 sessions):

| Estimator | Forward `F` (95% CI) | `p_F` | Backward `R` (95% CI) | Net `D = F − R` (95% CI) | `p_D` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Raw within-session | −0.1456 [−0.2504, −0.0376] | 0.0141 | −0.2029 [−0.3240, −0.0705] | +0.0573 [−0.0813, +0.2000] | 0.4341 |
| History-adjusted (primary) | −0.0389 [−0.1217, +0.0499] | 0.3934 | −0.0936 [−0.1940, +0.0119] | +0.0547 [−0.0576, +0.1735] | 0.3582 |

200-world calibration on the 116 held-out timelines: 0% null false-alarm rate 0.045 (`Mean D = +0.0033`, `SD(D) = 0.0609`); power reaches 0.285 at +20% quit (`Mean D = +0.0848`) and 0.180 at −20% contact-call repeat (`Mean D = −0.0637`, `TailVsObs = 0.025`; −15% repeat `TailVsObs = 0.005`). The last line reads `plan verdict: inconclusive`.

## H18 (T05): lagoon-to-wild pitch-contour tracing and whistle-free false-alarm audit

Tests whether a multi-ridge tonal contour tracer (`T1`), fixed strictly on OpenWhistle (`S01` train/validation), traces individual wild bottlenose whistle contours `f0(t)` in DCLDE 2011 (`S02`) better than a matched single-peak energy-gated baseline rival (`B0`) while keeping false alarms low on whistle-free wild ocean recordings ([plan](h18-wild-contour-tracing-plan.md), [result](../theories/current/wild-transfer.md#h18--lagoon-to-wild-pitch-contour-tracing-and-whistle-free-false-alarm-audit-2026-12-22)). Needs `numpy`, `pandas`, `scipy` and `soundfile`, plus local exports of `S01` classification-unbalanced (rev `1026daf811`), `S01` detection (rev `c2e89807b5`) and `S02` DCLDE 2011 (`manifest-2011.csv`, `manifest-eval-wavs.csv`, `manifest-empty-dev-wavs.csv`, all checked by SHA-256).

```sh
python3 -I experiments/h18_wild_contour_tracing.py \
    "$D/S01/classification-unbalanced" "$D/S01/detection" "$D/S02"
# add --verify-val to also rerun the S01 validation sanity table
```

Deterministic (~83 s on CPU; two runs printed identical output apart from `runtime_s`). Includes an independent plain-loop contour-matching verification check (`PASS`). Expected output:

| Dataset / Tracer | N_GT | N_Traced | Recall `<=500 Hz` (`250`/`1000`) | Raw / Harm-Aware Prec | Median Hz (IQR) | Mean Frag | Whistle-free FA/min (FA/hr) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `S01` test `T1` | 2,143 | 3,159 | 0.924 (0.923 / 0.924) | 0.588 / 0.695 | 40.4 (21.8) | 1.11 | 5.43 (325.7) on 420 noise clips |
| `S01` test `B0` | 2,143 | 2,265 | 0.428 (0.428 / 0.428) | 0.831 / 0.832 | 36.2 (21.4) | 1.21 | 4.29 (257.1) on 420 noise clips |
| `S02` eval `T1` (6 files) | 2,479 | 898 | 0.116 (0.113 / 0.122) | 0.986 / 0.986 | 52.3 (40.0) | 1.36 | 9.27 (556.1) on 2 empty dev files |
| `S02` eval `B0` (6 files) | 2,479 | 438 | 0.012 (0.011 / 0.015) | 1.000 / 1.000 | 52.0 (25.0) | 1.38 | 0.00 (0.0) on 2 empty dev files |

`S02` evaluation counts: 3,975 raw `.ann` contours, 1,496 abstained (`< 50 ms` or outside `3–22 kHz`), 2,479 qualifying (`1,366` Palmyra, `1,113` SoCal). `T1` beats `B0` on 6 of 6 files and 6 of 6 leave-one-file-out folds (LOFO `T1` recall `0.099–0.155`), with `0` false alarms in `Qx-Tt-SCI0608-Ziph-060819-072558` and `21` in `Qx-Tt-SC03-TAT03-060513-212000`. The final line reads `plan verdict: refuted`.

## H21: OpenWhistle `f0.csv` raw-audio tracker audit and 42-pair reply power ceiling

Plan: [h21-tracker-and-power-audit-plan.md](h21-tracker-and-power-audit-plan.md). Track: [tracker and power audit](../theories/current/tracker-and-power-audit.md). Adapts `whales2human`'s `audio-ipi.md` and `T-978` (`listener-ceiling.md`, [S10](../SOURCES.md#s10)) to OpenWhistle ([S01](../SOURCES.md#s01), classification unbalanced rev `1026daf811`). Needs numpy, pandas, scipy and soundfile; reads `labels.csv`, `f0.csv`, and the `test` + H9 wav clips.

```sh
python3 -I experiments/h21_tracker_and_power_audit.py "$D/S01/classification-unbalanced"
```

Runs in about 36 s on one core, verifies both SHA-256 checksums and an independent plain-loop recount of all 1,253 `test` clips and 264 census cells, and is deterministic (seed `20261222`; two runs produce byte-identical tables). Expected key outputs:

| Check | Expected |
| --- | --- |
| Part A (`test`, `1,229` `>=2f` clips) | `any_tracker_error` **48.3%** (`593/1,229`), `severe` **26.8%** (`329/1,229`), isolated 1–2 frame spikes **23.9%**, `2x` harmonic **5.5%** (`0.30%` frames), `0.5x` subharmonic **2.4%** |
| `f0_ok` sensitivity | **0.2%** (`1/593`) on `any_tracker_error`, **0.0%** (`0/329`) on `severe_tracker_error` (all `24` `f0_ok=False` flags are `low_confidence`) |
| H1o despiking impact | `mean \|df/dt\|` drops **−18.1%** (`29,413 -> 24,096 Hz/s`), top-10 cov `0.765 -> 0.835` (null `0.908–0.922`), entropy `2.632 -> 2.491` (null `2.256–2.306`), verdict stays **refuted** |
| Part B (`val+test`, 42 signature pairs) | `W = 2 s`: **0/42** adequately powered (`MDRR <= 2.0x`), **0/42** moderate (`<= 3.5x`), **42/42** underpowered (best: `Nikita -> Luna` `4.23x`; `Neo -> Dana` `6.07x`; `Nana -> Yosefa` `16.39x`); `W = 5 s`: **0/42** adequate, **2/42** moderate (`Luna <-> Yosefa` `3.23–3.45x`) |
| Verdict | `plan verdict: supported` (A1, A2, B1 all pass; H1o despiking flip `False`) |

## H20 (`T01` + `NEW-signature-drift`): within-band masked-`f0` conditions control & subtype-mix turnover

Plan: [h20-within-band-identity-plan.md](h20-within-band-identity-plan.md). Tracks: [T01 · Whose whistle?](../theories/current/whose-whistle.md#result-2026-12-22--within-band-masked-f0-conditions-control-h20-part-a) and [signature drift](../theories/current/signature-drift.md#result-2026-12-22--subtype-mix-turnover-test-h20-part-b). Needs numpy, pandas, scipy, scikit-learn and soundfile; reads OpenWhistle classification-unbalanced (`S01`, rev `1026daf811`: `labels.csv`, `f0.csv`, and wav clips).

```sh
python3 -I experiments/h20_within_band_identity.py "$D/S01/classification-unbalanced"
```

Single-threaded, seeded, deterministic (~4.5 min on CPU; verifies both SHA-256 checksums and plain-Python-loop spot checks of split counts, masked STFT features, and JSD). Expected key outputs:

| Part / Check | Expected |
| --- | --- |
| Part A · March `whistle` vs `wb_masked_w1.0` | **0.739** vs **0.196** (`+0.543`, 95% CI `+0.472 to +0.592`, LOSO `+0.518..+0.559`) |
| Part A · Mask-leakage audit (March) | `low_noise` 0.150, `wb_masked_p25` 0.196, `wb_masked_filled` 0.199, `wb_off_frames` 0.183, `hi_edge_19_22` 0.159, `mask_only_w1.0` 0.612 (`whistle − mask = +0.127`, CI `+0.073..+0.185`) |
| Part B · `SW_Luna` subtype turnover & control | `JSD rho` 0.096 (`p = 0.0040`), `partial rho \| JSD` 0.065 (`p = 0.0180`), `JSD <= 0.10` 0.174 (`p = 0.0040`), `rho_strat` 0.051 (`p = 0.0420`) |
| Part B · `SW_Yosefa` subtype turnover & control | `JSD rho` 0.049 (`p = 0.1055`), `partial rho \| JSD` 0.092 (`p = 0.0095`), `rho_strat` 0.169 (`p = 0.0110`) |
| Verdict | `plan verdict: Part A supported; Part B refuted` |

## H19 (T05): adaptive scale-free wild pitch-contour tracing

Plan: [h19-adaptive-contour-tracing-plan.md](h19-adaptive-contour-tracing-plan.md). Track: [wild transfer](../theories/current/wild-transfer.md#h19-adaptive-scale-free-pitch-contour-tracing-2026-12-22). Needs `numpy`, `pandas`, `scipy`, and `soundfile`, plus the `S01` OpenWhistle unbalanced classification export (`revision 1026daf811`), `S01` OpenWhistle detection export (`revision c2e89807b5`), and `S02` DCLDE 2011 annotations + audio (`manifest-2011.csv`, `manifest-eval-wavs.csv`, `manifest-empty-dev-wavs.csv`, verified by SHA-256 inside the script).

```sh
python3 -I experiments/h19_adaptive_contour_tracing.py \
    "$D/S01/classification-unbalanced" \
    "$D/S01/detection" \
    "$D/S02"
```

About 3 minutes on one core; deterministic (two consecutive runs give identical output excluding `runtime_s`) and includes an independent plain-loop contour-matching verification check (`< 1e-12`). Expected key output (`S02` DCLDE 2011 evaluation: `2,479` qualifying GT contours across 6 files, `782.44 s`; whistle-free audit: `2` dev files, `135.95 s`, `0` annotated contours):

| Scope / Tracer | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec | Median Hz (IQR) | Mean Frag | Whistle-Free FA/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `S01 test` `T2` | | 0.937 (0.937/0.937) | 0.576 / — / 0.679 | 40.8 (22.0) | 1.09 | 4.00 (`DET` neg) |
| `S02 eval` `T2` | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 | 53.7 (39.2) | 1.32 | **0.00** (`0` FA) |
| `S02 eval` `T2_nostitch` | 925 | 0.127 (0.123/0.134) | 0.984 / 0.339 / 0.984 | 53.6 (40.3) | 1.38 | |
| `S02 eval` `T2_notemp` | 838 | 0.137 (0.134/0.144) | 0.983 / 0.406 / 0.983 | 53.8 (39.2) | 1.31 | 0.88 (`2` FA) |
| `S02 eval` `T1_fixed` | 898 | 0.116 (0.113/0.122) | 0.986 / 0.320 / 0.986 | 52.3 (40.0) | 1.36 | 9.27 (`21` FA) |
| `S02 eval` `B0` | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 | 52.0 (25.0) | 1.38 | 0.00 (`0` FA) |

`T2` beat both `T1_fixed` and `B0` on 6 of 6 files (`Palmyra 0.168 vs 0.141 / 0.013`, `SoCal 0.100 vs 0.085 / 0.010`), eliminated 100% of stationary-line false alarms (`0.00 FA/min`), and maintained `98.3%` precision and `53.7 Hz` median error, but overall wild recall (`0.137`) missed the `>= 0.40` support bar and fell below the `< 0.25` refutation floor. The last line reads `plan verdict: refuted`.

## H24 (T02): ending-drop cue and next-whistle timing

Renumbered from local H22 to H24 before submission because open PRs #18/#19 claimed H22/H23; no design change.

Plan: [h24-ending-drop-replies-plan.md](h24-ending-drop-replies-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#ending-drop-cue-h24-2026-12-22).
Needs numpy and pandas, and only `labels.csv` and `f0.csv` from the
OpenWhistle classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
`f0.csv` SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`,
both verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h24_ending_drop_replies.py "$D/S01/classification-unbalanced"
```

About 55 s on one core, deterministic (seed `20261222`; two runs produced
identical output apart from `runtime_s`). It fits a no-drop ridge logistic
baseline on train sessions only, scores validation + test once, and prints the
attrition funnel, primary within-session × type contrast, latency profile,
placebo/pre-window/same-type/rise controls, local time shifts, pair and
clean-turn sensitivities, exploratory threshold/confidence sensitivities,
first-B identity log-loss, planted-effect calibration, counterexamples, and an
independent plain-loop recount. Expected key outputs:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,757; held-out 1,979 (1,110 drop, 869 non-drop, 155 outcomes) |
| Primary strata | 1,635 opportunities (941 drop, 694 non-drop), 165 strata, 86 sessions, 55 days |
| Primary raw RD | +0.0046 |
| Primary adjusted RD | **−0.0034**, session-bootstrap 95% CI [−0.0244,+0.0187], day CI [−0.0236,+0.0190], permutation p = 0.7755 |
| Validation / test adjusted RD | +0.0108 / −0.0179 |
| Placebo (5,10] s adjusted RD | +0.0010 |
| Same-type adjusted RD | +0.0031; cross-minus-same −0.0064 |
| Identity gain `P(B|A,drop)` vs `P(B|A)` | −0.0650 bits/B opportunity, 95% CI [−0.1353,−0.0096] |
| Independent recount | PASS (eligible 1,979; drop 1,110; outcomes 155; raw RD +0.004578) |
| Verdict | `plan verdict: failed` |

The failure rule is the pre-registered meaningful-effect rule: the adjusted
estimate is at or below zero and its session-bootstrap upper bound (+0.0187)
is below +0.03, ruling out a turn-yielding lift of at least 3 percentage
points on these labels. It is not evidence for a significant negative
bout-termination effect.

## H22 (T05): multi-frame coherent 2D ridge & detector-gated wild pitch-contour tracing

Plan: [h22-multiframe-contour-tracing-plan.md](h22-multiframe-contour-tracing-plan.md). Track: [wild transfer](../theories/current/wild-transfer.md#h22-multi-frame-coherent-2d-ridge--detector-gated-wild-pitch-contour-tracing-2026-12-22). Needs `numpy`, `pandas`, `scipy`, `scikit-learn`, and `soundfile`, plus the `S01` OpenWhistle unbalanced classification export (`revision 1026daf811`), `S01` OpenWhistle detection export (`revision c2e89807b5`), and `S02` DCLDE 2011 annotations + audio (`manifest-2011.csv`, `manifest-eval-wavs.csv`, `manifest-empty-dev-wavs.csv`, all SHA-256 verified inside the script).

```sh
python3 -I experiments/h22_multiframe_contour_tracing.py \

## H23 (T05): curved bidirectional DP ridge integration & duration-fair wild pitch-contour tracing

Plan: [h23-curved-dp-contour-tracing-plan.md](h23-curved-dp-contour-tracing-plan.md). Track: [wild transfer](../theories/current/wild-transfer.md#h23-curved-bidirectional-dp-ridge-integration--duration-fair-wild-pitch-contour-tracing-2026-12-22). Needs `numpy`, `pandas`, `scipy`, `scikit-learn`, and `soundfile`, plus local `S01` classification-unbalanced (`rev 1026daf811`), `S01` detection (`rev c2e89807b5`), and `S02` DCLDE 2011 (`manifest-2011.csv`, `manifest-eval-wavs.csv`, `manifest-empty-dev-wavs.csv`, all SHA-256 verified inside the script).

```sh
python3 -I experiments/h23_curved_dp_contour_tracing.py \

## H25 (T05): rigid 2D oriented ridge kernels with duration-fair wild pitch-contour tracing

Plan: [h25-rigid-durfair-contour-tracing-plan.md](h25-rigid-durfair-contour-tracing-plan.md). Track: [wild transfer](../theories/current/wild-transfer.md#h24-rigid-2d-oriented-ridge-kernels-with-duration-fair-wild-tracing-2026-12-22). Needs `numpy`, `pandas`, `scipy`, `scikit-learn`, and `soundfile`, plus local `S01` classification-unbalanced (`rev 1026daf811`), `S01` detection (`rev c2e89807b5`), and `S02` DCLDE 2011 (`manifest-2011.csv`, `manifest-eval-wavs.csv`, `manifest-empty-dev-wavs.csv`, all SHA-256 verified inside the script).

```sh
python3 -I experiments/h25_rigid_durfair_contour_tracing.py \
    "$D/S01/classification-unbalanced" \
    "$D/S01/detection" \
    "$D/S02"
```

About 7 minutes on one core; deterministic (two consecutive runs produce identical output excluding `runtime_s`) and includes an independent plain-loop contour-matching verification check (`< 1e-12`). Expected key output (`S02` DCLDE 2011 evaluation: `2,479` qualifying GT contours across 6 files, `782.44 s`; whistle-free audit: `2` dev files, `135.95 s`, `0` annotated contours):

| Scope / Tracer | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec | Median Hz (IQR) | Mean Frag | Whistle-Free FA/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `S01 test` `T3` | | 0.958 (0.956/0.959) | 0.406 / — / 0.550 | 43.9 (22.7) | 1.10 | 0.57 (`DET` neg, FPR 0.0024) |
| `S02 eval` `T3` | 1507 | **0.380** (0.374/0.409) | **0.964 / 0.625 / 0.965** | **54.1** (38.0) | 1.22 | **0.00** (`0` FA) |
| `S02 eval` `T3_nogate` | 1541 | 0.387 (0.380/0.418) | 0.960 / 0.623 / 0.961 | 53.7 (38.1) | 1.22 | 24.72 (`56` FA) |
| `S02 eval` `T3_notemp` | 1506 | 0.379 (0.373/0.406) | 0.966 / 0.624 / 0.967 | 52.9 (38.3) | 1.22 | 0.00 (`0` FA) |
| `S02 eval` `T3_nostitch` | 1594 | 0.371 (0.365/0.399) | 0.964 / 0.577 / 0.965 | 54.7 (38.7) | 1.26 | |
| `S02 eval` `T2` | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 | 53.7 (39.2) | 1.32 | 0.00 (`0` FA) |
| `S02 eval` `T1_fixed` | 898 | 0.116 (0.113/0.122) | 0.986 / 0.320 / 0.986 | 52.3 (40.0) | 1.36 | 9.27 (`21` FA) |
| `S02 eval` `B0` | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 | 52.0 (25.0) | 1.38 | 0.00 (`0` FA) |

`T3` passed 5 of 6 pre-registered criteria (`C2` +0.243 over `T2` on 6/6 files & both sites, `C3` 0.965/0.964 prec, `C4` 54.1 Hz, `C5` 0.00 FA/min, `C6` 6/6 LOFO `0.368–0.410 >= 0.35`) and missed `C1` (`>= 0.400`) by `0.020` (`0.380`; Palmyra `0.404`, SoCal `0.350`). The last line reads `plan verdict: inconclusive`.

About 5.5 minutes on one core; deterministic (two consecutive runs match bit-for-bit excluding `runtime_s`) with plain-loop verification (`< 1e-12`). Expected key output (`S02` DCLDE 2011 eval: `2,479` qualifying GT contours across 6 files, `782.44 s`; whistle-free audit: `2` dev files, `135.95 s`, `0` annotated contours):

| Scope / Tracer | N_Traced | Recall <=500Hz (250/1000) | Raw / 1-to-1 / Harm-Aware Prec | Median Hz (IQR) | Cov (best/union) | Mean Frag | Whistle-Free FA/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `S01 test` `T4` | | 0.963 (0.962/0.965) | 0.422 / — / 0.553 | 46.4 (22.9) | 1.00 / 1.00 | 1.25 | 0.29 (`DET` FPR 0.0024) |
| `S02 eval` `T4` | 2055 | 0.367 (0.359/0.388) | 0.953 / 0.442 / 0.954 | 54.7 (38.4) | 0.75 / 0.86 | 1.39 | **0.00** (`0` FA) |
| `S02 eval` `T3_straight` | 1507 | **0.380** (0.374/0.409) | **0.964 / 0.625 / 0.965** | **54.1** (38.0) | 0.85 / 0.89 | 1.22 | **0.00** (`0` FA) |
| `S02 eval` `T4_nogate` | 2094 | 0.370 (0.363/0.392) | 0.949 / 0.438 / 0.950 | 54.8 (38.5) | 0.75 / 0.86 | 1.39 | 22.95 (`52` FA) |
| `S02 eval` `T2` | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 | 53.7 (39.2) | 0.72 / 0.79 | 1.32 | 0.00 (`0` FA) |
| `S02 eval` `B0` | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 | 52.0 (25.0) | 0.68 / 0.78 | 1.38 | 0.00 (`0` FA) |

`T4` beat `T3_straight` on 3/3 SoCal files (`0.358` vs `0.350`) and `S01 test` (`0.963`, `0.29 FA/min`) while keeping `0.00 FA/min` whistle-free at `H12 p_th = 0.50`, but lost on 3/3 Palmyra files (`0.374` vs `0.404`) because unconstrained `max`-DP widened ridge peaks and increased fragmentation (`1.39` vs `1.22`). The last line reads `plan verdict: inconclusive`.

| `S01 test` `T5` | | **0.973** (0.971/0.974) | 0.330 / — / 0.478 | 44.1 (23.0) | 1.00 / 1.00 | 1.12 | 3.14 (`DET` FPR 0.0119) |
| **`S02 eval` `T5`** | **2026** | **0.495** (0.485/0.521) | **0.935 / 0.605 / 0.938** | **55.2** (41.2) | **0.84 / 0.89** | **1.25** | **0.00** (`0` FA) |
| `S02 eval` `T5_nogate` | 2075 | 0.499 (0.490/0.526) | 0.929 / 0.596 / 0.932 | 55.3 (41.7) | 0.84 / 0.89 | 1.25 | 52.52 (`119` FA) |
| `S02 eval` `T3_straight` | 1507 | 0.380 (0.374/0.409) | 0.964 / 0.625 / 0.965 | 54.1 (38.0) | 0.85 / 0.89 | 1.22 | 0.00 (`0` FA) |
| `S02 eval` `T2` | 843 | 0.137 (0.133/0.145) | 0.983 / 0.403 / 0.983 | 53.7 (39.2) | 0.72 / 0.79 | 1.32 | 0.00 (`0` FA) |
| `S02 eval` `B0` | 438 | 0.012 (0.011/0.015) | 1.000 / 0.066 / 1.000 | 52.0 (25.0) | 0.68 / 0.78 | 1.38 | 0.00 (`0` FA) |

`T5` passed all 6 pre-registered criteria: `0.495` overall wild recall (`Palmyra 0.503`, `SoCal 0.484`, `6/6` files `0.422–0.569`, `6/6` LOFO `0.478–0.509`), `+0.115` over `T3_straight`, `+0.357` (`3.6×`) over `T2`, `42.3×` over `B0`, `0.938` harmonic-aware precision, `55.2 Hz` median pitch error, and `0.00 FA/min` on whistle-free ocean audio. The last line reads `plan verdict: supported`.

## H26 (T02): repetition insistence and next-whistle timing

Renumbered from local H25 to H26 before submission because merged PR #21 claimed H25; no design change.

Plan: [h26-repetition-insistence-plan.md](h26-repetition-insistence-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#repetition-insistence-h26-2026-12-22).
Needs numpy and pandas, and only `labels.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h26_repetition_insistence.py "$D/S01/classification-unbalanced"
```

About 60 s on one core, deterministic (seed `20261222`; two runs produced
identical output apart from `runtime_s`). It compares signature whistles
with at least two same-type onsets in the previous 10 s against whistles
with none, within session × A-type strata, for a different type starting
0.5–2.0 s after offset. A no-exposure ridge logistic baseline is fitted on
train sessions only; validation + test are scored once. It prints the
attrition funnel, primary contrast, dose, latency profile,
placebo/pre-window/same-type controls, local time shifts, pair and
clean-turn sensitivities, exploratory run-window/threshold sensitivities,
first-B identity log-loss, planted-effect calibration, counterexamples, and
an independent plain-loop recount. Expected key outputs:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,722; held-out 2,067 (531 exposed, 462 dose-1, 1,074 comparison, 160 outcomes) |
| Primary strata | 1,054 opportunities (528 exposed, 526 comparison, 53 outcomes), 104 strata, 69 sessions, 52 days |
| Primary raw RD | +0.0080 |
| Primary adjusted RD | **+0.0082**, session-bootstrap 95% CI [−0.0210,+0.0387], day CI [−0.0185,+0.0368], permutation p = 0.5875 two-sided / 0.2955 one-sided |
| Validation / test adjusted RD | +0.0037 / +0.0134 |
| Placebo (5,10] s adjusted RD | −0.0100 |
| Same-type adjusted RD | −0.0461; cross-minus-same +0.0543 |
| Identity gain `P(B|A,exposed)` vs `P(B|A)` | −0.0529 bits/B opportunity, 95% CI [−0.1616,+0.0681] |
| Independent recount | PASS (eligible 2,067; exposed 531; dose-1 462; comparison 1,074; outcomes 160; raw RD +0.008050) |
| Verdict | `plan verdict: inconclusive` |

The estimate is positive but far below the pre-registered +0.03
meaningful-effect bar, and its interval covers both zero and +0.03, so by
the plan's rules the solicitation reading is neither supported nor
refuted at that effect size on these labels.

## H27 (NEW-whistle-ending): multi-ocean wild expansion and cross-species generalization

Plan: [h27-wild-whistle-ending-expansion-plan.md](h27-wild-whistle-ending-expansion-plan.md). Track: [whistle ending](../theories/current/whistle-ending.md#h27-multi-ocean--cross-species-expansion-2026-12-22). Needs `numpy`, `scipy`, and `soundfile`. Fetch all five DCLDE 2011 species, the 2025 revised bottlenose annotations, and the S05 Fremantle Inner Harbour dataset (286.78 MB, CC BY 4.0) outside the repository first:

```sh
python3 -I experiments/fetch_dclde.py --out "$D/S02" \
    --species bottlenose --species common --species spinner --species spotted --species melon-headed
python3 -I experiments/fetch_dclde.py --out "$D/S02-2025" --annotations 2025
python3 -I experiments/fetch_fremantle.py --out "$D/S05"
python3 -I experiments/h27_wild_whistle_ending_expansion.py "$D/S02" "$D/S02-2025" "$D/S05"
```

Runs in ~66 s on one core, deterministic (seed `20261222`; two consecutive runs are bit-for-bit identical apart from `runtime_s`). Verifies every loaded `.ann`, `.wav`, and `.xlsx` against pinned manifest SHA-256 digests (`manifest-2011.csv` `35e2b59f...`, `manifest-2025.csv` `158a86fa...`, `manifest-fremantle.csv` `b02194ae...`). Applies H15's exact frozen zero-ML `3.0 st` rule unchanged and extracts `S05` contours with frozen H25 `T5` unchanged (`gate_mask=None`), then validates all five primary/secondary collections with an independent zero-shared-code plain-Python recount. Expected key outputs:

| Check | Expected |
| --- | --- |
| `S02-2025 dev` (untouched, 10f, 8 non-empty) | `231/645` (35.8%) vs `209.83` (32.5%), **`+3.3 pp`** (95% cluster CI `-2.2 to +8.8 pp`), hazard `35.5%`, equal-file `+2.4 pp`, non-ceiling `+3.6 pp`; Palmyra **`+7.9 pp`** (`+1.5 to +11.6 pp`), SoCal `-0.2 pp` |
| `S05 Fremantle` (untouched, 336 clips, WA) | `T5` traced `327/336` (97.3%), `231` eligible `>=200 ms`, only `8` issued / `5` matched (1 day: `1/5` vs `0.33`, `+13.3 pp`, hazard `51.1%`) — fails pre-registered `>=30` matched power gate (hand spreadsheet is `88.4%` upsweeps, only `6.3%` ever dip `>=3 st` below start) |
| Untouched wild BN (`S02-2025 + S05`) | `232/650` (35.7%) vs `210.17` (32.3%), **`+3.4 pp`** (95% cluster CI `-1.1 to +8.6 pp`), hazard `36.8%`, equal-group `+3.6 pp` (9g) |
| 3-ocean wild BN (`eval + 2025 + S05`, 15g) | `474/1,254` (37.8%) vs `429.50` (34.3%), **`+3.5 pp`** (cluster CI **`+0.2 to +7.3 pp`**, equal-group CI `+0.1 to +7.2 pp`, whistle CI `+0.5 to +6.6 pp`), hazard `36.9%`, non-ceiling `+3.5 pp`, `15/15` LOGO > 0; Palmyra `+5.8 pp` (`+2.0 to +9.3 pp`, 8f), SoCal `+1.2 pp` (`-5.5 to +7.0 pp`, 6f) |
| Non-bottlenose wild (48 untouched files, 4 spp) | Pooled `702/1,668` (42.1%) vs `684.67` (41.0%), **`+1.0 pp`** (CI `-1.9 to +4.0 pp`): `melon-headed` **`+6.6 pp`** (`+2.9 to +10.5 pp`, 12f), `spinner` `+1.2 pp` (12f), `common` `-1.6 pp` (22f), `spotted` `-10.7 pp` (2f) |
| T-1374 60 ms slope `D = rho1 - rho2` | Positive in `62/62` wild files/days (`100%`) across all 5 species and 4 oceans (`+0.177` to `+0.314`) |
| Independent recount | PASS on all 5 collections (`max_diff <= 1.93e-12`) |
| Verdict | `plan verdict: inconclusive` (`ledger verdict: inconclusive`) |

## H28 whistle order

[Plan](h28-whistle-order-plan.md) · [Results and exclusions](../theories/failed/F28-whistle-order.md).
Use the [S01](../SOURCES.md#s01) unbalanced classification export above, revision
`1026daf811`. Only `labels.csv` is read and its SHA-256 is checked. Tested with
Python 3.14, NumPy 2.5.5, pandas 3.1.2 and SciPy 1.18.1. In a virtual environment run

```sh
python3 -m pip install numpy pandas scipy
python3 -I experiments/h28_whistle_order.py "$D/S01/classification-unbalanced" --details
python3 -I -m unittest discover -s tests -p 'test_h28.py' -v
```

Omit `--details` for summary tables. With it, every forecast lists the session,
pair of zero-based export rows, observed labels, top picks and log2 probabilities.
Expect H6 +32.71413 bits over 117 test pairs and H28 −0.000340 bits per pair
for direction over unordered pairing (111 validation and test pairs, 40 days).
The synthetic tests cover timing, date exclusion, pooling and known direction.

## H29 continuous audio

[Plan](h29-continuous-timing-plan.md) · [Results](../theories/current/continuous-turn-taking.md#h29-continuous-audio-test).
Use the original [S01](../SOURCES.md#s01) unbalanced classification
Parquet files, revision `1026daf811f1f134d98a977e0cdd1e1129692497`.
The H14 commands above fetch them into `$C` (only train and validation
needed). Keep all work products outside the repository. Python 3.11+
with curl, tested on 3.14. In a virtual environment run

```sh
python3 -m pip install numpy scipy pyarrow soundfile pillow
WORK="$D/h29"
python3 -I experiments/h29_audio.py "$WORK"
python3 -I experiments/h29_detect.py "$C" "$WORK" --score
python3 -I experiments/h29_audit.py "$WORK"
python3 -I experiments/h29_audit.py "$WORK" --ratings experiments/h29-blind.csv
python3 -I experiments/h29_timing.py "$WORK"
python3 -I -m unittest discover -s tests -v
```

The first script streams about 8.4 GB of validation shards at the pinned
Pretraining revision and converts one shard at a time to ridge maps.
Start with a fresh work directory. Existing maps are reused. To supply
shards offline put the original validation Parquets in that directory.
`h29_detect.py` without `--score` runs calibration alone. For a fresh
blind screen read the shuffled PNGs before viewing ratings or totals.
Use the panel IDs and categories described in the results. Only the
manual screen requires judgment. Expect 78/200 short mixtures recovered,
5,942 later detections, counts 208/230/319/618/1,734 and 70 peak pairs
after pooling the two rising types. The automatic tests use synthetic
data, including identical onsets and a check of all shifted lag bins.

## H30 Oltremare behavioral context

[Plan](h30-oltremare-context-plan.md) · [Results and limitations](../theories/current/oltremare-context.md) ·
[S12 credits and SHA-256](../SOURCES.md#s12). This uses the two small files
released by Di Nardo, De Marco and Scaradozzi (2025) under CC BY 4.0.
No waveform download or manual labeling is required. With `D` set to a
directory outside the checkout, in a Python virtual environment run

```sh
python3 -m pip install numpy openpyxl
mkdir -p "$D/S12"
base=https://www.seanoe.org/data/00979/109081/data
curl -fsSL "$base/122870.xlsx" -o "$D/S12/122870.xlsx"
curl -fsSL "$base/122902.zip" -o "$D/S12/122902.zip"
python3 -I experiments/h30_oltremare.py "$D/S12"
python3 -I -m unittest discover -s tests -p 'test_h30.py' -v
```

Tested on Python 3.14 with NumPy 2.5.5 and openpyxl 3.1.5. The script
checks the hashes before reading either file. Expect 287 label files,
176 assigned activity rows, 3 eligible restarts and mean rank 0.50667
versus 0.66667 for recent count, rotation p = 0.48881. It prints the
clock mismatches, all missed starts, controls and contextual timing bins.

## H31 (T02): SNR audibility and next-whistle timing

Plan: [h31-snr-audibility-plan.md](h31-snr-audibility-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#snr-audibility-h31-2026-12-23).
Needs numpy and pandas, and only `labels.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h31_snr_audibility.py "$D/S01/classification-unbalanced"
```

About 100 s on one core, deterministic (seed `20261223`; two runs produced
identical output apart from `runtime_s`). Post-review overlap-scan fix
(scan all earlier boxes, as in H32) and rerun: train eligible
4,722 → 4,721, held-out counts and primary estimate/interval unchanged,
verdict unchanged. It compares signature whistles
above their type's train upper SNR tercile cut against whistles at or
below the lower cut, within session × A-type strata, for a different type
starting 0.5–2.0 s after offset. A no-SNR ridge logistic baseline is
fitted on train sessions only; validation + test are scored once. It
prints the SNR cuts, attrition funnel, primary contrast, dose, continuous
SNR slope, latency profile, placebo/pre-window/same-type controls,
annotation-bias probes (any-label placebo/pre rates, neighbour-label SNR,
local labeled-density and session-median-SNR baselines), local time
shifts, pair and clean-turn sensitivities, exploratory
threshold/window sensitivities, first-B identity log-loss, planted-effect
calibration, counterexamples, and an independent plain-loop recount.
Expected key outputs:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,721; held-out 2,067 (607 high, 720 middle, 740 low, 160 outcomes) |
| Primary strata | 978 opportunities (514 high, 464 low, 64 outcomes), 126 strata, 71 sessions, 48 days |
| Primary raw RD | +0.0125 |
| Primary adjusted RD | **+0.0032**, session-bootstrap 95% CI [−0.0309,+0.0361], day CI [−0.0338,+0.0382], permutation p = 0.8511 two-sided / 0.4217 one-sided |
| Validation / test adjusted RD | −0.0231 / +0.0302 |
| Placebo (5,10] s adjusted RD | −0.0033; any-label placebo +0.0201 |
| Same-type adjusted RD | +0.0065; cross-minus-same −0.0033 |
| First-B SNR after high vs low A | 16.50 vs 11.74 dB |
| Identity gain `P(B|A,high-SNR)` vs `P(B|A)` | −0.0328 bits/B opportunity, 95% CI [−0.1681,+0.0953] |
| Independent recount | PASS (eligible 2,067; high 607; middle 720; low 740; outcomes 160; raw RD +0.012482) |
| Verdict | `plan verdict: inconclusive` |

The estimate is near zero and its interval covers both zero and +0.03, so
by the plan's rules the audibility reading is neither supported nor
refuted at that effect size on these labels; neighbour-label SNR
clustering keeps annotation bias a live explanation for any small
positive signal.

## H32 (T02): duration effort and next-whistle timing

Plan: [h32-duration-effort-plan.md](h32-duration-effort-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#duration-effort-h32-2026-12-23).
Needs numpy and pandas, and only `labels.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h32_duration_effort.py "$D/S01/classification-unbalanced"
```

About 100 s on one core, deterministic (seed `20261223`; two runs
identical apart from `runtime_s`). Compares long signature whistles
(above their type's train upper duration tercile) against short ones
(at/below the lower tercile), within session × A-type strata, for a
different type starting 0.5–2.0 s after offset. A no-duration ridge
logistic baseline (SNR included) is fitted on train sessions only;
validation + test are scored once. Prints attrition, primary contrast,
dose, latency, placebo/pre-window/same-type controls, B-pool shifts, pair
and clean-turn sensitivities, measurement/annotation-bias probes
(any-label windows, neighbour duration/SNR, density/session-median/
subtype baselines), identity log-loss, planted calibration,
counterexamples, and an independent plain-loop recount. Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,721; held-out 2,067 (681 long, 669 middle, 717 short, 160 outcomes) |
| Primary strata | 1,046 opportunities (512 long, 534 short, 64 outcomes), 142 strata, 73 sessions, 48 days |
| Primary raw RD | +0.0361 |
| Primary adjusted RD | **+0.0259**, session 95% CI [+0.0011,+0.0507], day CI [+0.0035,+0.0497], permutation p = 0.0865 two-sided / 0.0431 one-sided |
| Validation / test adjusted RD | +0.0342 / +0.0175 |
| Placebo (5,10] s / any-label placebo | −0.0018 / +0.0561 |
| Same-type adjusted RD | +0.0344; cross-minus-same −0.0085 |
| Subtype-adjusted RD | +0.0146 |
| Identity gain | −0.0983 bits/B opportunity, 95% CI [−0.2384,+0.0265] |
| Independent recount | PASS (eligible 2,067; long 681; middle 669; short 717; outcomes 160; raw RD +0.036091) |
| Verdict | `plan verdict: inconclusive` |

The estimate is positive with monotone dose but below the preregistered
+0.03 meaningful-effect bar, same-type onsets rise more than cross-type,
and any-label placebo elevation keeps dense-stretch annotation live, so
effort/solicitation is neither supported nor refuted at that effect size.

## H33 (T02): bout initiation and next-whistle timing

Plan: [h33-bout-initiation-plan.md](h33-bout-initiation-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#bout-initiation-h33-2026-12-23).
Needs numpy and pandas, and only `labels.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h33_bout_initiation.py "$D/S01/classification-unbalanced"
```

About 95 s on one core, deterministic (seed `20261223`; two runs
identical apart from `runtime_s`). Compares bout-opening signature
whistles (no labeled signature onset in the prior 60 s, onset ≥60 s)
against mid-bout ones (previous labeled signature onset 10–60 s earlier),
within session × A-type strata, for a different type starting 0.5–2.0 s
after offset. A no-prior-gap ridge logistic baseline (duration/SNR
included) is fitted on train sessions only; validation + test are scored
once. Prints attrition, primary contrast, prior-gap dose bands, latency,
placebo/pre-window/same-type controls, B-pool shifts, pair and clean-turn
sensitivities, annotation-restart and density/session-phase/subtype/
duration-SNR-matching probes, identity log-loss, planted calibration,
counterexamples, and an independent plain-loop recount. Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,609; held-out 2,024 (447 bout-opening, 375 mid-bout, 1,202 gap<10 s, 155 outcomes) |
| Primary strata | 555 opportunities (243 exposed, 312 comparison, 26 outcomes), 126 strata, 73 sessions, 50 days |
| Primary raw RD | −0.0150 |
| Primary adjusted RD | **−0.0116**, session 95% CI [−0.0506,+0.0301], day CI [−0.0515,+0.0323], permutation p = 0.5638 two-sided / 0.7108 one-sided |
| Validation / test adjusted RD | −0.0470 / +0.0296 |
| Placebo (5,10] s / any-label placebo | +0.0123 / +0.0214 |
| Same-type adjusted RD | +0.0311; cross-minus-same −0.0427 |
| Annotation-restart split | any-label gap −0.0122; non-signature label in prior 60 s +0.0095 (27 exposed) |
| Identity gain | +0.0044 bits/B opportunity, 95% CI [−0.2452,+0.2852] |
| Independent recount | PASS (eligible 2,024; bout-opening 447; mid-bout 375; gap<10 s 1,202; outcomes 155; raw RD −0.014965) |
| Verdict | `plan verdict: inconclusive` |

The estimate is negative with dose running against initiation, but the
interval just covers the preregistered +0.03 meaningful-effect bar, so a
≥+3-point contact-call initiation lift is neither supported nor quite
refuted on these labels.

## H34 (T02): pitch height and next-whistle timing

Plan: [h34-pitch-height-plan.md](h34-pitch-height-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#pitch-height-h34-2026-12-23).
Needs numpy and pandas, and `labels.csv` + `f0.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
`f0.csv` SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`,
both verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h34_pitch_height.py "$D/S01/classification-unbalanced"
```

About 5 min on one core, deterministic (seed `20261223`; two runs
identical apart from `runtime_s`). Compares signature whistles whose
median f0 (frames with `f0_conf >= 0.2`, at least 5 frames) is in their
type's train upper tercile against the lower tercile, within
session × A-type strata, for a different type starting 0.5–2.0 s after
offset. A no-pitch ridge logistic baseline (duration/SNR included) is
fitted on train sessions only; validation + test are scored once.
Prints attrition, primary contrast, dose, latency, placebo/pre-window/
same-type controls, B-pool shifts, pair and clean-turn sensitivities,
density/session-median/subtype probes, identity log-loss, planted
calibration, counterexamples, and an independent plain-loop recount
(overlap scan checks all earlier boxes). Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,566; held-out 1,958 (613 high, 611 middle, 734 low, 155 outcomes) |
| Primary strata | 1,039 opportunities (472 exposed, 567 comparison, 69 outcomes), 140 strata, 79 sessions, 51 days |
| Primary raw RD | −0.0017 |
| Primary adjusted RD | **−0.0051**, session 95% CI [−0.0367,+0.0258], day CI [−0.0369,+0.0300], permutation p = 0.7636 two-sided / 0.6158 one-sided |
| Validation / test adjusted RD | −0.0197 / +0.0095 |
| Placebo (5,10] s / any-label placebo | −0.0137 / +0.0062 |
| Same-type adjusted RD | +0.0390; cross-minus-same −0.0441 |
| Subtype-adjusted RD | −0.0023 |
| Identity gain | +0.1040 bits/B opportunity, 95% CI [−0.0205,+0.2401] |
| Independent recount | PASS (eligible 1,958; high 613; middle 611; low 734; outcomes 155; raw RD −0.001696) |
| Verdict | `plan verdict: failed` |

The estimate is at/below zero with dose running against pitch height
and the session interval below the preregistered +0.03
meaningful-effect bar, so a ≥+3-point pitch-height lift is refuted on
these labels; same-type onsets rise after high renditions instead.

## H35 (T02): FM extent and next-whistle timing

Plan: [h35-fm-extent-plan.md](h35-fm-extent-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#fm-extent-h35-2026-12-23).
Needs numpy and pandas, and `labels.csv` + `f0.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
`f0.csv` SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`,
both verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h35_fm_extent.py "$D/S01/classification-unbalanced"
```

A few minutes on one core, deterministic (seed `20261223`; two runs
identical apart from `runtime_s`). Compares wide-extent signature whistles
(robust f0 range, 95th−5th percentile of the H15-cleaned 20 ms contour at
`f0_conf ≥ 0.2`, above the type's train upper tercile) against narrow ones
(at/below the lower tercile), within session × A-type strata, for a
different type starting 0.5–2.0 s after offset. A no-extent ridge logistic
baseline (duration/SNR/activity included) is fitted on train sessions
only; validation + test are scored once. Prints attrition, tercile cuts,
primary contrast, dose, latency/placebo/pre-window/same-type controls,
B-pool shifts, pair/clean-turn sensitivities, f0-variant sensitivities,
annotation-bias and matching probes, identity log-loss, planted
calibration, counterexamples, and an independent plain-loop recount.
Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,183; held-out 1,786 (557 wide, 551 middle, 678 narrow, 142 outcomes) |
| Primary strata | 887 opportunities (436 exposed, 451 comparison, 55 outcomes), 115 strata, 73 sessions, 52 days |
| Primary raw RD | +0.0194 |
| Primary adjusted RD | **+0.0068**, session 95% CI [−0.0278,+0.0408], day CI [−0.0238,+0.0389], permutation p = 0.6948 two-sided / 0.3466 one-sided |
| Validation / test adjusted RD | +0.0150 / −0.0002 |
| Placebo (5,10] s / any-label placebo | +0.0068 / +0.0463 |
| Same-type adjusted RD | −0.0330; cross-minus-same +0.0398 |
| Identity gain | −0.0756 bits/B opportunity, 95% CI [−0.2011,+0.0749] |
| Independent recount | PASS (eligible 1,786; wide 557; middle 551; narrow 678; outcomes 142; raw RD +0.019444) |
| Verdict | `plan verdict: inconclusive` |

The point estimate is small-positive but the interval covers zero and the
preregistered +0.03 meaningful-effect bar, and the any-label placebo is
larger than the primary, so a ≥+3-point wide-sweep solicitation lift is
neither supported nor refuted on these labels.

## H37 (T02): same-type re-entry and next-whistle timing

Plan: [h37-same-type-reentry-plan.md](h37-same-type-reentry-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#same-type-re-entry-h37-2026-12-23).
Needs numpy and pandas, and only `labels.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h37_same_type_reentry.py "$D/S01/classification-unbalanced"
```

About 100 s on one core, deterministic (seed `20261223`; two runs
identical apart from `runtime_s`). Compares re-entry signature whistles
(previous same-type labeled onset ≥60 s earlier, another type labeled in
the prior 60 s) against recent-same ones (previous same-type onset
10–60 s earlier, another type labeled in the prior 60 s), within
session × A-type strata, for a different type starting 0.5–2.0 s after
offset. A no-same-type-gap ridge logistic baseline (duration/SNR and
recent other-type activity included) is fitted on train sessions only;
validation + test are scored once. Prints attrition, primary contrast,
same-type-gap dose bands, latency, placebo/pre-window/same-type
controls, B-pool shifts, pair and clean-turn sensitivities,
density/session-phase/subtype/duration-SNR-matching probes, identity
log-loss, planted calibration, counterexamples, and an independent
plain-loop recount. Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 2,059; held-out 788 (149 re-entry, 164 recent-same, 475 gap<10 s, 69 outcomes) |
| Primary strata | 148 opportunities (58 exposed, 90 comparison, 16 outcomes), 40 strata, 27 sessions, 24 days |
| Primary raw RD | +0.0016 |
| Primary adjusted RD | **−0.0105**, session 95% CI [−0.0931,+0.0723], day CI [−0.0939,+0.0721], permutation p = 0.8350 two-sided / 0.5766 one-sided |
| Abstention | triggered (27 strata sessions <30, 58 exposed <100, 16 outcomes <20) |
| Validation / test adjusted RD | +0.0195 / −0.0449 |
| Placebo (5,10] s / any-label placebo | +0.0379 / +0.0302 |
| Same-type adjusted RD | +0.0274; cross-minus-same −0.0379 |
| Identity gain | −0.0828 bits/B opportunity, 95% CI [−0.2785,+0.1320] |
| Independent recount | PASS (eligible 788; re-entry 149; recent-same 164; gap<10 s 475; outcomes 69; raw RD +0.001620) |
| Verdict | `plan verdict: inconclusive` |

The preregistered abstention rule triggers: requiring a prior same-type
onset plus another type in the prior 60 s leaves only 148 primary-strata
opportunities and 16 outcomes, so the interval is far too wide to
support or refute a ≥+3-point re-entry lift on these labels.

## H38 (T02): chorus diversity and next-whistle timing

Plan: [h38-chorus-diversity-plan.md](h38-chorus-diversity-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#chorus-diversity-h38-2026-12-23).
Needs numpy and pandas, and only `labels.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
verified by the script). No audio is read and no source files are
redistributed. The original prior-10 s chorus window was amended to
120 s before outcome scoring (10 s exposure: 3 held-out exposed; see
plan amendment).

```sh
python3 -I experiments/h38_chorus_diversity.py "$D/S01/classification-unbalanced"
```

About 100 s on one core, deterministic (seed `20261223`; two runs
identical apart from `runtime_s`). Compares signature whistles preceded
in the prior 120 s by ≥3 distinct other signature types against those
preceded by ≤1, within session × A-type strata, for a different type
starting 0.5–2.0 s after offset. A ridge logistic baseline adjusting for
total/same-type/non-signature prior-120 s activity counts (the key
rival), duration and SNR is fitted on train sessions only;
validation + test are scored once. Prints attrition, primary contrast,
diversity dose bands, latency, placebo/pre-window/same-type controls,
B-pool shifts, pair and clean-turn sensitivities, no-activity and
activity-matching/density/session-phase/subtype/duration-SNR-matching
probes, identity log-loss, planted calibration, counterexamples, and an
independent plain-loop recount. Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,417; held-out 1,958 (121 diverse D≥3, 282 D=2, 1,555 sparse D≤1, 150 outcomes) |
| Primary strata | 346 opportunities (101 exposed, 245 comparison, 26 outcomes), 34 strata, 15 sessions, 15 days — abstention triggered (<30 sessions) |
| Primary raw RD | −0.0016 |
| Primary adjusted RD | **−0.0312**, session 95% CI [−0.1082,+0.0313], day CI [−0.1091,+0.0302], permutation p = 0.4225 two-sided / 0.7866 one-sided |
| Validation / test adjusted RD | −0.0311 / −0.0312 |
| Placebo (5,10] s / pre-window | +0.0783 / +0.1557 |
| Same-type adjusted RD | −0.0827; cross-minus-same +0.0516 |
| No-activity / activity-matched RD | −0.0067 / −0.0449 |
| Identity gain | −0.0672 bits/B opportunity, 95% CI [−0.1985,+0.0754] |
| Independent recount | PASS (eligible 1,958; diverse 121; D=2 282; sparse 1,555; outcomes 150; raw RD −0.001629) |
| Verdict | `plan verdict: inconclusive` |

## H39 (T02): non-signature priming and next-whistle timing

Plan: [h39-nsw-priming-plan.md](h39-nsw-priming-plan.md). Tests whether a signature whistle A preceded by ≥1 non-signature (NSW_1/2/3) onset in the prior 5 s predicts a different signature type starting 0.5–2.0 s after A offset more often than A with no NSW onset in the prior 60 s, within session × A-type strata, beyond a train-fit activity/duration/SNR/history baseline ([S01](../SOURCES.md#s01), labels.csv only).

```sh
python3 -I experiments/h39_nsw_priming.py "$D/S01/classification-unbalanced"
```

Held-out eligible 2,024 (48 primed, 168 recency-only, 1,808 no-NSW-60 s, 155 outcomes); primary strata 400 opportunities (42 exposed, 358 comparison, 19 outcomes, 24 sessions) — abstention triggered. Adjusted RD −0.0076, session CI [−0.0612,+0.0477], permutation p=0.8542 two-sided. Dose/recency reversed, pre-window +0.1078, placebo +0.0155, same-type −0.1781, activity-matched −0.0526. Recount PASS; two runs deterministic apart from runtime. Verdict: **inconclusive** (underpowered). Ends `plan verdict: inconclusive`.

## H40 (T02): session phase and next-whistle timing

Plan: [h40-session-phase-plan.md](h40-session-phase-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#session-phase-h40-2026-12-24).
Needs numpy and pandas, and only `labels.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h40_session_phase.py "$D/S01/classification-unbalanced"
```

About 150–180 s on one core, deterministic (seed `20261224`; two runs
identical apart from `runtime_s`). Compares signature whistles in the
first third of a session (onset ≥180 s so prior-activity history is
observed) against last-third ones, within session × A-type strata, for a
different type starting 0.5–2.0 s after offset. A no-progress ridge
logistic baseline (type, duration, SNR, local activity/repetition/history)
is fitted on train sessions only; validation + test are scored once.
Prints attrition, primary contrast, dose by thirds, continuous progress
slope, latency, placebo/pre-window/same-type controls, B-pool shifts,
pair and clean-turn sensitivities, activity/density/subtype/
duration-SNR-matching probes, identity log-loss, planted calibration,
counterexamples, and an independent plain-loop recount. Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,240; held-out 1,867 (1,067 early, 405 middle, 395 late, 138 outcomes) |
| Primary strata | 318 opportunities (176 early, 142 late, 17 outcomes), 35 strata, 27 sessions, 20 days |
| Primary raw RD | +0.0135 |
| Primary adjusted RD | **+0.0107**, session 95% CI [−0.0546,+0.0626], day CI [−0.0656,+0.0629], permutation p = 0.7720 two-sided / 0.3798 one-sided |
| Validation / test adjusted RD | +0.0447 / −0.0517 |
| Placebo (5,10] s / any-label placebo | +0.0694 / +0.0534 |
| Same-type adjusted RD | +0.0581; cross-minus-same −0.0475 |
| Identity gain | +0.0785 bits/B opportunity, 95% CI [−0.0764,+0.2585] (17 B opportunities) |
| Independent recount | PASS (eligible 1,867; early 1,067; middle 405; late 395; outcomes 138; raw RD +0.013478) |
| Verdict | `plan verdict: inconclusive` |

The preregistered abstention rule triggered (27 primary sessions, 17
primary outcomes): within session × type, few strata contain both early
and late A. Placebo and same-type elevations exceed the primary, so an
early-session lift is neither supported nor refuted.

## H41 (T02): same-type overlap chorus and next-type timing

Tests whether a signature whistle overlapped by another labeled whistle
of the same type predicts a different type starting 0.5-2.0 s after
offset ([plan](h41-overlap-chorus-plan.md), [result](../theories/current/whistle-replies.md#same-type-overlap-chorus-h41-2026-12-24)).
Reads only `labels.csv` from the OpenWhistle export; needs numpy/pandas.

```sh
python3 -I experiments/h41_overlap_chorus.py "$D/S01/classification-unbalanced"
```

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 5,171; held-out 2,232 (330 overlap, 1,902 no-overlap, 180 outcomes) |
| Primary strata | 1,001 opportunities (316 exposed, 685 comparison, 64 outcomes), 72 strata, 51 sessions, 39 days |
| Primary raw RD | −0.0332 |
| Primary adjusted RD | **−0.0481**, session 95% CI [−0.0946,−0.0022], day CI [−0.0903,−0.0026], permutation p = 0.0058 two-sided |
| Validation / test adjusted RD | −0.0232 / −0.0657 |
| Placebo (5,10] s / any-label placebo | −0.0402 / +0.0092 |
| Same-type adjusted RD | +0.1427; cross-minus-same −0.1908 |
| Cross-type-overlap-only vs none | +0.0565 (91 exposed) |
| Identity gain | −0.1772 bits/B opportunity, 95% CI [−0.3524,−0.0223] |
| Independent recount | PASS (eligible 2,232; overlap 330; outcomes 180; raw RD −0.033178) |
| Verdict | `plan verdict: failed` |

Same-type overlap predicts *fewer* different-type onsets and many more
same-type onsets: chorus/bout continuation or double-labeling, not
cross-type solicitation. A ≥+3-point lift is refuted on these labels.

## H42 (T02): partner recency and next-type identity

Plan: [h42-partner-recency-plan.md](h42-partner-recency-plan.md). Data:
S01 OpenWhistle classification (unbalanced) export above (revision
`1026daf811`; `labels.csv` SHA-256 verified by the script). No audio is
read and no source files are redistributed.

```sh
python3 -I experiments/h42_partner_recency.py "$D/S01/classification-unbalanced"
```

About 140 s on one core, deterministic (seed `20261224`; two runs
identical apart from `runtime_s`). Conditional on a partner P (most
recent other signature type before A, age ≤ 60 s) and a different-type B
starting 0.5–2.0 s after A offset, forecasts B's identity among six
candidates. Baseline (train-fit conditional softmax: candidate intercept,
A→candidate transition log-rate, session-so-far share, candidate
activity/recency) vs the same plus a recency-weighted partner feature
1[candidate = P]·exp(−partner age/10 s). Validation + test scored once.
Prints attrition, primary bits gain with session/day bootstrap,
shuffled-partner and placebo-window controls, τ sensitivities, pair
exclusions, clean-turn and partner-age subsets, top-1/Brier/calibration,
counterexamples, and an independent plain-loop recount. Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 330 (89 sessions); held-out 109 (48 sessions, 37 days; validation 55, test 54) |
| Held-out B = partner | 64/109 = 0.587; baseline mean predicted P(B = partner) 0.565 |
| Primary gain | **−0.0051 bits/opp**, session 95% CI [−0.0194,+0.0078], day CI [−0.0185,+0.0066] |
| Validation / test gain | −0.0022 / −0.0080 |
| Shuffled partner | median −0.0137, 97.5th +0.0030; observed at 85.1st percentile |
| Placebo (5,10] s | n=131, gain +0.0039; B = partner 0.626 |
| Pair exclusions | Nana/Yosefa −0.0064; Neo/Dana −0.0079; both −0.0098 |
| Top-1 accuracy | baseline 0.624 vs partner model 0.606 |
| Independent recount | PASS (held-out 109; B = partner 64; sessions 48) |
| Verdict | `plan verdict: failed` |

B is usually the previous partner, but the baseline's candidate
recency/activity already predicts that; the explicit partner feature
adds nothing held-out and a ≥+0.05-bit gain is refuted on these labels.

## H43 (T02): rhythm regularity and next-whistle timing

Plan: [h43-rhythm-regularity-plan.md](h43-rhythm-regularity-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#rhythm-regularity-h43-2026-12-24).
Needs numpy/pandas, only `labels.csv` (revision `1026daf811`, SHA-256
verified). Exposure: CV = |I_recent-I_prev|/(I_recent+I_prev) of the two
same-type inter-onset intervals ending at A (both ≤60 s); regular =
CV ≤ train lower tercile (0.2440), irregular = CV > upper tercile
(0.5896). Outcome: different type onset 0.5–2.0 s after offset, within
session × A-type strata, no-CV ridge baseline train only.

```sh
python3 -I experiments/h43_rhythm_regularity.py "$D/S01/classification-unbalanced"
```

Held-out eligible 992 (330 regular, 359 middle, 303 irregular, 57
outcomes); primary strata 546 (288/258, 26 outcomes, 52 sessions).
Adjusted RD +0.0281, session CI [−0.0123,+0.0705], day CI
[−0.0086,+0.0688], permutation p=0.1317 two-sided / 0.0648 one-sided:
inconclusive, near the +0.03 bar but CI covers zero. Dose monotone
(residuals +0.0043/−0.0119/−0.0182), placebo −0.0098, pre −0.0007,
same-type −0.0629 (cross-minus-same +0.0910), both splits positive,
LOO ranges positive. Rivals live: any-label pre-window +0.1128 (regular
A sits in dense stretches), duration/SNR-matched RD falls to +0.0088,
identity gain −0.4141 bits. Recount PASS; deterministic apart from runtime.

## H44 (T02, exploratory): cross-type overlap and next-type timing

Tests whether a signature whistle overlapped by a different-type labeled
whistle (no same-type overlap) predicts another different type starting
0.5-2.0 s after offset ([plan](h44-cross-overlap-plan.md),
[result](../theories/current/whistle-replies.md#cross-type-overlap-h44-2026-12-24-exploratory)).
**Exploratory**: motivated by H41's specificity contrast (+0.0565) on the
same held-out labels; not independent confirmation. Reads only
`labels.csv`; needs numpy/pandas.

```sh
python3 -I experiments/h44_cross_overlap.py "$D/S01/classification-unbalanced"
```

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 5,171; held-out 2,232 (91 cross-overlap, 1,811 no-overlap, 180 outcomes) |
| Primary strata | 652 opportunities (72 exposed, 580 comparison, 55 outcomes), 56 strata, 29 sessions, 24 days — abstention triggered |
| Primary raw RD | +0.1121 |
| Primary adjusted RD | **+0.0565**, session 95% CI [-0.0379,+0.1600], day CI [-0.0361,+0.1729], permutation p = 0.1979 two-sided |
| Validation / test adjusted RD | +0.0559 / +0.0572 |
| Placebo (5,10] s / any-label placebo | -0.0637 / -0.1022 |
| Same-type adjusted RD | +0.0833; cross-minus-same -0.0268 |
| B identity split | partner 15/23 exposed outcomes, third type 8/23 |
| Clean-turn | +0.0041 |
| Independent recount | PASS (eligible 2,232; overlap 91; outcomes 180; raw RD +0.112068) |
| Verdict | `plan verdict: inconclusive` |

The point estimate is large but the interval is wide, abstention
triggered (29 sessions, 72 exposed), same-type onsets rise more than
cross-type, and clean-turn collapses the estimate: exchange-in-progress
on the data that suggested the hypothesis, not confirmation.

## H45 (T02): long+regular combo and next-whistle timing (exploratory)

Plan: [h45-long-regular-plan.md](h45-long-regular-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#longregular-combo-h45-2026-12-24).
**Exploratory:** motivated by H32 duration and H43 rhythm regularity
near-support on these same splits; combining cues chosen for looking
favourable inflates lift, so this is a sensitivity check, not
confirmation. Needs numpy and pandas, only `labels.csv` (revision
`1026daf811`, SHA-256 verified by script).

```sh
python3 -I experiments/h45_long_regular.py "$D/S01/classification-unbalanced"
```

About 230 s, deterministic (seed `20261224`). LR = long for type (H32
within-type train tercile) and regular rhythm (H43 CV lower tercile)
vs SI = short+irregular, within session × A-type strata,
no-duration/no-CV baseline train only; single-cue cells LI/SR and
interaction LR−LI−SR+SI preregistered. Expected:

| Check | Expected |
| --- | --- |
| Eligible | train 2,540; held-out 992 (LR 121, single-cue 193, SI 94, 57 outcomes) |
| Primary strata | 130 opportunities (73/57, 3 outcomes), 22 strata, 20 sessions — abstention triggered |
| Adjusted RD | **+0.0191**, session CI [−0.0250,+0.0557], p = 0.5908 two-sided |
| Cells pooled | LR 10/121, LI 6/97, SR 2/96, SI 1/94 |
| Interaction | −0.0076, session CI [−0.0938,+0.0731] (sub-additive) |
| Any-label placebo / pre | +0.0506 / +0.1328 |
| Same-type | +0.0623; cross-minus-same −0.0432 |
| Recount | PASS |
| Verdict | `plan verdict: inconclusive` |

Pooled rates look striking but primary strata hold only 3 outcomes and
the interaction is negative: no super-additive combo signal, and the
test is underpowered/exploratory.

## H46 (T02): exchange chain and next-whistle timing

Plan: [h46-exchange-chain-plan.md](h46-exchange-chain-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#exchange-chain-h46-2026-12-24).
Needs numpy/pandas, only `labels.csv` (revision `1026daf811`, SHA-256
verified). Exposure: different-type labeled onset within prior 2 s of
A's onset (exchange underway) vs no different-type onset in prior 10 s.
Outcome: different type onset 0.5–2.0 s after offset, within
session × A-type strata, no-since-cross ridge baseline train only.

```sh
python3 -I experiments/h46_exchange_chain.py "$D/S01/classification-unbalanced"
```

Held-out eligible 2,024 (142 exchange, 267 middle, 1,615 quiet-cross,
155 outcomes); primary strata 817 (111/706, 65 outcomes, 49 sessions).
Pooled 29/142 = 20.42% vs 97/1,615 = 6.01%; adjusted RD +0.0595,
session CI [−0.0157,+0.1338], day CI [−0.0179,+0.1415], permutation
p=0.1063 two-sided / 0.0565 one-sided: inconclusive — estimate above
the +0.03 bar but CI covers zero. Dose residuals
+0.0753/+0.0184/−0.0308/−0.0184; same-type −0.0637 (cross-minus-same
+0.1232); placebo +0.0289; pre-window +0.1524 (partly mechanical:
exposure is itself a recent cross-type onset); validation +0.1011,
test +0.0129; Luna strata +0.1974 vs Neo −0.1472, leave-Luna-out
−0.0351. Recount PASS; deterministic apart from runtime.

## H47 (T02): contour complexity and next-whistle timing

Plan: `experiments/h47-contour-complexity-plan.md`. Script:
`experiments/h47_contour_complexity.py`. Run:

```sh
python3 -I experiments/h47_contour_complexity.py "$D/S01/classification-unbalanced"
```

Compares signature A with many f0 direction changes (zigzag count,
0.5-semitone hysteresis, H15-cleaned 20 ms contour, `f0_conf ≥ 0.2`;
train within-type upper tercile) against few (lower tercile), within
session × A-type strata, for a different type starting 0.5–2.0 s after
offset. No-complexity ridge baseline (duration/SNR/FM extent/activity)
fitted on train; validation+test scored once. Prints dose, latency,
placebo/pre/same-type, shifts, pair/clean-turn, hysteresis/confidence
sensitivities, density/subtype/matched probes, identity, calibration,
counterexamples, independent recount (all earlier boxes scanned).

| Check | Expected |
| --- | --- |
| Eligible held-out | 1,786 (355 complex, 55 middle, 1,376 simple, 142 outcomes), 113 sessions/64 days |
| Primary strata | 1,301 (327/974, 91 outcomes), 129 strata, 72 sessions, 46 days |
| Pooled | 36/355 = 10.14% vs 98/1,376 = 7.12%; raw RD +0.0136 |
| Adjusted RD | **−0.0119**, session CI [−0.0416,+0.0249], day CI [−0.0406,+0.0244], p=0.4907 two-sided |
| Validation / test | +0.0327 / −0.0540 |
| Placebo / any-label placebo | +0.0179 / +0.0282 |
| Same-type | +0.0170; cross-minus-same −0.0289 |
| Identity gain | −0.0727 bits/B |
| Recount | PASS |
| Verdict | `plan verdict: failed` |

A ≥+3-point complexity lift is refuted on these labels (RD ≤0, CI
upper <+0.03). Discrete counts make terciles uneven (middle n=55);
Luna/Neo/Nikita used overall fallback cuts (1,1). Recount caught a
float-quantile cut bug (Yosefa hi cut 0.9999999999999432); cuts are
rounded and the fix is disclosed in the theory section.

## H48 (T02): session rarity and next-whistle timing

Plan: [h48-session-rarity-plan.md](h48-session-rarity-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#session-rarity-h48-2026-12-24).
Needs numpy/pandas, only `labels.csv` (revision `1026daf811`, SHA-256
verified). Exposure: share = prior same-type / prior all signature
onsets in session before A (prior count ≥20); rare-so-far = share ≤
train lower tercile (0.2553), common-so-far = share > upper tercile
(0.6528). Outcome: different type onset 0.5–2.0 s after offset, within
session strata (amended pre-scoring from session × A-type, which was
empty), no-share ridge baseline train only.

```sh
python3 -I experiments/h48_session_rarity.py "$D/S01/classification-unbalanced"
```

Held-out eligible 738 (275 rare, 104 middle, 359 common, 57 outcomes,
42 sessions/33 days); primary strata 547 (193/354, 46 outcomes, 20
sessions/17 days) — abstention triggered (<30 sessions). Pooled
36/275=13.09% vs 16/359=4.46%; raw RD +0.1043; adjusted RD +0.0409,
session CI [−0.0222,+0.1208], day CI [−0.0202,+0.1202], permutation
p=0.1056 two-sided / 0.0527 one-sided: inconclusive by abstention,
estimate above +0.03 bar but CI covers zero and equal-session RD is
−0.0129. Dose residuals +0.0140/−0.0276/−0.0105; first-occurrence
37 held-out, 7 outcomes; placebo +0.0111 but pre-window +0.0392 ≈
primary and latency grows to (4,8] +0.0637 — rare-so-far A sits in
already-active, multi-type stretches. Same-type −0.0283,
cross-minus-same +0.0692; both splits positive (+0.0386/+0.0432);
identity gain −0.0133 bits. Recount PASS; deterministic apart from runtime.

## H50 (T02): preceding moderate gap and next-whistle timing

Plan: [h50-preceding-gap-plan.md](h50-preceding-gap-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#preceding-moderate-gap-h50-2026-12-25).
Needs numpy/pandas, only `labels.csv` (revision `1026daf811`, SHA-256
verified). Exposure: moderate gap — most recent prior labeled
signature onset (10, 60] s before A (none 2–10 s before, one 10–60 s
before) vs dense flow — previous labeled onset < 2 s before. Outcome:
different type onset 0.5–2.0 s after offset, within session × A-type
strata, no-prior-gap ridge baseline train only.

```sh
python3 -I experiments/h50_preceding_gap.py "$D/S01/classification-unbalanced"
```

Held-out eligible 2,024 (375 moderate-gap, 611 gap [2,10] s, 591
dense, 447 gap >60 s-or-none, 155 outcomes); primary strata 720
(282/438, 50 outcomes, 61 sessions/45 days). Pooled 24/375 = 6.40%
vs 54/591 = 9.14%; raw RD −0.0296; adjusted RD −0.0233, session CI
[−0.0651, +0.0177], day CI [−0.0645, +0.0186], permutation p=0.2509
two-sided / 0.8731 one-sided: **failed** — a ≥+3-point moderate-gap
lift is refuted on these labels. Dose residuals fall monotonically
with prior gap (+0.0086 / −0.0106 / −0.0236 / −0.0308); placebo
−0.0290; same-type +0.0043 (cross-minus-same −0.0276); validation
−0.0009, test −0.0480; identity gain −0.0309 bits. Recount PASS;
deterministic apart from runtime.

## H51 (T02): same-type doublet and next-whistle timing

Plan: [h51-same-type-doublet-plan.md](h51-same-type-doublet-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#same-type-doublet-h51-2026-12-25).
Needs numpy/pandas, only `labels.csv` (revision `1026daf811`, SHA-256
verified). Exposure: A second of a clean same-type doublet (exactly one
same-type onset in prior 10 s, 0.5–2.0 s before A onset) vs isolated A
(no same-type onset prior 10 s). Outcome: different type onset
0.5–2.0 s after offset, within session × A-type strata, no-exposure
ridge baseline train only.

```sh
python3 -I experiments/h51_same_type_doublet.py "$D/S01/classification-unbalanced"
```

Held-out eligible 2,067 (156 doublet, 837 other, 1,074 isolated, 160
outcomes); primary strata 654 (155/499, 48 outcomes, 68 sessions).
Pooled 12/156 = 7.69% vs 98/1,074 = 9.12%; adjusted RD −0.0109,
session CI [−0.0492,+0.0315], permutation p=0.6366: inconclusive,
leaning against (CI just covers +0.03). Dose residuals
doublet +0.0095, single-older +0.0057, run −0.0193, isolated +0.0021;
same-type −0.0701 (cross-minus-same +0.0592); any-label placebo
+0.0687; validation +0.0178, test −0.0497; identity gain −0.1959
bits/B. Recount PASS; deterministic apart from runtime.

## H52 (T02): initial slope and next-whistle timing

Plan: [h52-initial-slope-plan.md](h52-initial-slope-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#initial-slope-h52-2026-12-25).
Needs numpy/pandas, `labels.csv` + `f0.csv` (revision `1026daf811`,
SHA-256 verified). Exposure: initial slope = (median contour st over
bins centred in [15%,25%] of span − median over bins centred <10% of
span) / (0.15·span in 100 ms units), H15-cleaned 20 ms contour,
`f0_conf ≥ 0.2`; steep = above type's train upper tercile, flat =
at/below lower tercile. Outcome: different type onset 0.5–2.0 s after
offset, session × A-type strata, no-slope ridge baseline (incl.
duration/SNR/FM extent) train only.

```sh
python3 -I experiments/h52_initial_slope.py "$D/S01/classification-unbalanced"
```

Held-out eligible 1,786 (528 steep, 601 middle, 657 flat, 142
outcomes, 113 sessions/64 days); primary strata 904 (437/467, 56
outcomes, 121 strata, 69 sessions/47 days). Pooled 42/528=7.95% vs
49/657=7.46%; raw RD +0.0086; adjusted RD +0.0002, session CI
[−0.0328,+0.0301], day CI [−0.0298,+0.0276], permutation p=0.9913
two-sided / 0.4994 one-sided: inconclusive (estimate at zero; CI
just covers +0.03, so the failed rule is not met). Dose residuals
−0.0087/−0.0080/−0.0174 (steep lowest); continuous slope −0.0003 per
+1 st/100 ms; placebo −0.0260, pre −0.0132, any-label placebo
−0.0132; same-type +0.0325, cross-minus-same −0.0323; validation
−0.0040 vs test +0.0043; identity gain −0.0443 bits. Duration/SNR/
FM-matched strata +0.0621 on only 204 strata opportunities — small-
strata sensitivity, not support. Recount PASS; deterministic apart
from runtime.

## H54 (T02): labeled session density and next-whistle timing

Plan: [h54-session-density-plan.md](h54-session-density-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#session-density-h54-2026-12-25).
Needs numpy/pandas, only `labels.csv` (revision `1026daf811`, SHA-256
verified). Exposure: density = signature onsets in prior 600 s per
minute (A onset ≥600 s); high-density = density > train upper tercile
(2.4/min), low-density = density ≤ train lower tercile (0.8/min).
Outcome: different type onset 0.5–2.0 s after offset, within session
strata, no-density ridge baseline (A type, duration, SNR, session
phase) fit on train only. Annotation-density probes (any-label
placebo/pre, B-pool shifts) are central controls.

```sh
python3 -I experiments/h54_session_density.py "$D/S01/classification-unbalanced"
```

Held-out eligible 1,269 (211 high, 438 middle, 620 low, 91 outcomes,
105 sessions/60 days); primary strata only 244 (159/85, 16 outcomes,
11 sessions/11 days) — abstention triggered, because few sessions
contain both high- and low-density stretches. Pooled 18/211=8.53% vs
40/620=6.45%; raw RD +0.0651; adjusted RD +0.0606, session CI
[−0.0002,+0.1283], day CI [−0.0013,+0.1272], permutation p=0.0683
two-sided / 0.0328 one-sided: inconclusive by abstention. The
annotation rival dominates the controls: pre-window +0.0898 and
any-label placebo +0.0837 both exceed the primary, any-label
pre-window is +0.3872, and the +30 s B-pool shift raw RD (+0.0834)
exceeds the real raw RD. Dose residuals monotone
+0.0006/−0.0065/−0.0239; latency peaks [0.5,1) +0.0358, placebo
−0.0163; same-type +0.0455, cross-minus-same +0.0151; both splits
positive (+0.0496/+0.0645); identity gain −0.0078 bits. Recount PASS;
deterministic apart from runtime. Expected final line:
`plan verdict: inconclusive`.

## H58 (T02): frozen H32 duration rule on wild any-onset (S02)

Plan: [h58-duration-transfer-plan.md](h58-duration-transfer-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#duration-transfer-to-wild-any-onset-h58-2026-12-26).
Needs numpy/pandas. S01 `labels.csv` (revision `1026daf811`, SHA-256
verified) freezes overall duration tercile cuts on H32-eligible train
(lo 0.7104 s, hi 0.9451 s; S02 has no types, so H32's overall form);
S02 DCLDE 2011 .ann contours ([S02](../SOURCES.md#s02), manifest
`0cc292fa...`, 17/17 verified, pipeline counts match the table above).
Outcome is **any other contour onset** 0.5–2.0 s after offset — not a
different-type reply.

```sh
python3 -I experiments/fetch_dclde.py --out "$D/S02"
python3 -I experiments/h58_duration_transfer.py \
  "$D/S01/classification-unbalanced" "$D/S02"
```

Evaluation (6 files): eligible 364 contours, but only **1 long**
(palmyra 1/197, socal 0/167) and 6 middle vs 357 short — S02 contour
spans (median 0.140 s) sit far below S01 signature-box scale, so the
preregistered abstention (<200 long/short per site) triggered:
**inconclusive; the frozen S01-scale cuts do not transfer**. The
single long contour had an onset after it (within-file RD +0.1224 on
1 file, permutation p=0.8960; pooled short rate 314/357=88.0%).
Development frozen cuts: 9 long/755 short, RD +0.1504. Exploratory
S02-relative terciles (not the frozen rule): RD +0.0427, no verdict.
Recount PASS; deterministic apart from runtime. H15 ending rule
remains the S02 positive control (+3.8 pp eval, cited).

## H36 (T02): net sweep direction and next-whistle timing

Plan: [h36-net-sweep-plan.md](h36-net-sweep-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#net-sweep-direction-h36-2026-12-23).
Needs numpy and pandas, and `labels.csv` + `f0.csv` from the OpenWhistle
classification (unbalanced) export above (revision `1026daf811`;
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`,
`f0.csv` SHA-256 `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`,
both verified by the script). No audio is read and no source files are
redistributed.

```sh
python3 -I experiments/h36_net_sweep.py "$D/S01/classification-unbalanced"
```

About 340 s on one core, deterministic (seed `20261223`; two runs
identical apart from `runtime_s`). Net sweep is the last-quarter minus
first-quarter median pitch (semitones) of the H15-causally-cleaned 20 ms
contour. Compares strongly upsweeping signature whistles (above their
type's train upper tercile; Shy uses overall fallback cuts) against
downsweeping ones (at/below lower tercile), within session × A-type
strata, for a different type starting 0.5–2.0 s after offset. A
no-net-sweep ridge logistic baseline (duration/SNR/activity included) is
fitted on train sessions only; validation + test are scored once. Prints
attrition, primary contrast, tercile dose, latency, placebo/pre-window/
same-type controls, B-pool shifts, pair and clean-turn sensitivities,
density/session-phase/subtype/duration-SNR-matching and
ending-drop/FM-extent/start-pitch-adjusted probes, identity log-loss,
planted calibration, counterexamples, and an independent plain-loop
recount (own contour cleaning and terciles). Expected:

| Check | Expected |
| --- | --- |
| Eligible opportunities | train 4,286; held-out 1,820 (627 upsweeping, 589 middle, 604 downsweeping, 145 outcomes) |
| Primary strata | 982 opportunities (498 exposed, 484 comparison, 74 outcomes), 134 strata, 73 sessions, 52 days |
| Primary raw RD | −0.0041 |
| Primary adjusted RD | **+0.0007**, session 95% CI [−0.0269,+0.0276], day CI [−0.0260,+0.0264], permutation p = 0.9661 two-sided / 0.4767 one-sided |
| Validation / test adjusted RD | −0.0054 / +0.0086 |
| Placebo (5,10] s / any-label placebo | −0.0130 / −0.0463 |
| Same-type adjusted RD | +0.0289; cross-minus-same −0.0283 |
| Ending-drop / FM-extent / start-pitch adjusted | +0.0147 / +0.0075 / +0.0045 |
| Identity gain | −0.1201 bits/B opportunity, 95% CI [−0.1943,−0.0335] |
| Independent recount | PASS (eligible 1,820; upsweeping 627; middle 589; downsweeping 604; outcomes 145; raw RD −0.004118) |
| Verdict | `plan verdict: inconclusive` |

The estimate is essentially zero and the interval excludes the
preregistered +0.03 meaningful-effect bar, but the frozen failed rule
also requires RD ≤ 0, so the verdict is inconclusive rather than failed:
no ≥+3-point net-upsweep solicitation lift is visible on these labels.

## H53 (T02): pitch stability and next-whistle timing

Plan: [h53-pitch-stability-plan.md](h53-pitch-stability-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#pitch-stability-h53-2026-12-25).
Needs numpy/pandas, `labels.csv` + `f0.csv` (revision `1026daf811`,
SHA-256 verified). Exposure: pitch-stable A (within-whistle f0 IQR,
75th−25th percentile of H15-cleaned 20 ms contour, at/below type's
train lower tercile) vs pitch-variable A (above upper tercile);
outcome different type onset 0.5–2.0 s after offset, within
session × A-type strata, no-IQR ridge baseline train only including
FM extent (95th−5th), duration, SNR and activity. Distinct from H35
robust range and H47 direction reversals.

```sh
python3 -I experiments/h53_pitch_stability.py "$D/S01/classification-unbalanced"
```

Held-out eligible 1,786 (663 stable, 560 middle, 563 variable, 142
outcomes; 113 sessions/64 days); primary strata 886 (438/448, 62
outcomes, 111 strata, 65 sessions/48 days). Pooled 46/663 = 6.94% vs
53/563 = 9.41%; raw RD −0.0085; adjusted RD +0.0221, session CI
[−0.0024,+0.0462], day CI [−0.0027,+0.0470], permutation p=0.2073
two-sided / 0.1021 one-sided: inconclusive — estimate below the +0.03
bar, CI covers zero, and the positive adjusted sign rests on the
FM-extent baseline (without extent +0.0057; extent/duration/SNR-matched
−0.0351; raw and pooled go the other way). Dose residuals
+0.0008/−0.0180/−0.0181; continuous slope −0.0034 per +1 st IQR;
latency peaks at [1.0,1.5)s +0.0139, not short lag; placebo +0.0072,
pre-window −0.0162, any-label placebo −0.0187; same-type +0.0735
(cross-minus-same −0.0515); validation +0.0213, test +0.0228;
clean-turn +0.0322; identity gain −0.0899 bits/B. Recount PASS;
deterministic apart from runtime (~6 min).

## H55 (T02): bout slowdown and bout ending

Plan: [h55-bout-slowdown-plan.md](h55-bout-slowdown-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#bout-slowdown-h55-2026-12-26).
Needs numpy/pandas, only `labels.csv` (revision `1026daf811`, SHA-256
verified). Bout = same-type run, intervals ≤60 s; A at least 4th onset,
≥120 s recording after offset. Exposure: slowdown ratio = last
interval / median earlier bout intervals; exposed > train upper
tercile (1.6752), comparison ≤ lower tercile (0.7061). Outcome: ≤2
further same-type onsets in (offset, offset+120 s], within
session × type strata, no-slowdown ridge baseline (train).

```sh
python3 -I experiments/h55_bout_slowdown.py "$D/S01/classification-unbalanced"
```

Held-out eligible 831 (265 exposed, 245 middle, 321 comparison, 282
outcomes, 71 sessions/49 days); primary strata 535 (244/291, 169
outcomes, 60 strata, 51 sessions/41 days), no abstention. Pooled
112/265=42.26% vs 104/321=32.40%; adjusted RD +0.0972, session CI
[+0.0098,+0.1842], day CI [+0.0080,+0.1882], permutation p=0.0116:
inconclusive by preregistered rules despite the estimate — dose
residuals +0.0364/+0.0071/+0.1169 are non-monotone (middle lowest)
and the placebo other-type slowdown RD is +0.3356, albeit on only
15 primary-strata opportunities (placebo finite 208/831 held-out).
Elapsed-length-only baseline RD +0.1047 (counting rival beaten),
time-reversed −0.0972 (the reciprocal ratio, so just the primary
sign-flipped; it adds no independent evidence). The any-type
ending control passed (+0.0855 below the primary +0.0972), though
it is close, so session/annotation ending is not well separated.
Validation +0.1355, test +0.0528; LOO all positive; equal-session
+0.0730. Recount PASS; deterministic apart from runtime.

## H56 (T01): voice fingerprint beyond contour

Plan `experiments/h56-voice-fingerprint-plan.md`. H5 split (fit Nov-Jan,
Feb secondary, March primary); contour vs non-contour voice features
(harmonic ratios, bandwidth, centroid offset, envelope) vs combined;
5-type macro-F1 (Nana 26 March whistles <30 abstains, Shy excluded as H5);
H20 masked/mask controls rerun; within-session voice shuffle; SNR strata.

```sh
python3 -I experiments/h56_voice_fingerprint.py "$D/S01/classification-unbalanced"
```

March: contour 0.781, voice-only 0.510, combined 0.788; gain +0.007,
session-bootstrap CI [-0.032,+0.044] — inconclusive (below +0.03 bar, CI
covers zero and +0.03). Feb gain +0.011. Shuffle gain -0.034 (voice
features carry real per-whistle signal, but mostly redundant with contour).
Masked control 0.215, mask-occupancy 0.667. SNR gains low +0.017, mid
-0.022, high +0.032. Session-label permutation of March predictions
(200 draws, whole-session true-label blocks permuted): contour mean
0.190, voice 0.189, combined 0.192, gain mean +0.002 (range
[-0.018,+0.027]; 26.0% of permuted gains >= observed +0.007), so scores
collapse toward chance as expected. Missing-voice indicator is 1 only
when no spectral voice features could be computed (56/7,624 whistles,
10 in March), 0 otherwise; other voice features median-imputed as
planned. Deterministic apart from runtime.

## H57 (T02): dyadic shared state vs stranger-session twin

`h57_dyad_shared_state.py` — partner Y = most active other type prior
600 s; exposure X-Y alternations prior 600 s (>=4 vs <=1, train terciles);
outcome Y onset 0.5-2.0 s after A offset. Held-out eligible 1,012;
primary strata 196 (127/69, 14 outcomes, 12 sessions), abstention
triggered. Adjusted RD +0.0182, session CI [-0.0990,+0.1167], p=0.6791;
stranger twin (relative position, as planned) median -0.0147, real-minus-stranger +0.0329 on the frozen seed but seed-dependent: +0.0329/-0.0120/+0.0294/+0.0278/+0.0449 across 5 seeds (range [-0.0120,+0.0449]), so no claim that it beats the twin; pre-window +0.0270 exceeds primary, dose non-monotone, splits disagree, leave-one-day-out [-0.0230,+0.0700]. Verdict: inconclusive by abstention. Recount PASS, deterministic.

## H59 (T02): tracker-corrected rerun of H47 contour complexity

Plan: [h59-tracker-corrected-plan.md](h59-tracker-corrected-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#tracker-corrected-h47-h59-2026-12-26).
Needs numpy/pandas/scipy, `labels.csv` + `f0.csv` + wav clips
(revision `1026daf811`, SHA-256 verified, audio read in memory).
H47 design verbatim; only f0 preprocessing changes, frozen from
H21: remove isolated spikes, octave-lock frames corrected
(2x divided by 2, 0.5x multiplied by 2, whitened-STFT rule),
noise-floor-lock frames dropped (peak strength measured at the
corrected frequency), before H15 contour/complexity.
Raw replication, arm-flip share and shuffled-track control included.
Runtime ~18 min (STFT per clip, 4 processes).
This builds on H47 (PR #44), which is not merged yet, so it should
wait for that one.

```sh
python3 -I experiments/h59_tracker_corrected.py "$D/S01/classification-unbalanced"
```

Raw replication exact: eligible 1,786, primary 1,301, adjusted RD
−0.0119, CI [−0.0416,+0.0249] (H47 failed). Corrected: eligible
1,783, primary 1,299 (332/967, 88 outcomes, 74 sessions), pooled
37/356=10.39% vs 98/1392=7.04%, adjusted RD −0.0027, session CI
[−0.0363,+0.0347], p=0.8655: inconclusive. Of 2,544
octave-corrected frames, 47 are then dropped by the noise-floor
step. Arm flips 69/1783 (3.87%). Shuffled-track control +0.0084,
CI [−0.0280,+0.0431], not supported. Audit: H47 failed verdict
weakened to inconclusive (CI upper crosses +0.03), not flipped to
supported; estimate stays negative, validation +0.0486 vs test
−0.0485, cross-minus-same −0.0260. Raw recount PASS; deterministic
apart from runtime.

Disclosure: Luna, Neo, Nikita and Yosefa use the overall-cut
fallback because their own tercile cuts do not increase (both
overall cuts 1.000), so they have no middle group; for those types
the comparison is 2 or more reversals against 1 or fewer. This
departs from H47's plan, which allows the overall-cut fallback
only for types with fewer than 30 training whistles.

## H60 (T02): detector-labeling S01 pretraining corpus — feasibility

Plan: [h60-detector-labeling-plan.md](h60-detector-labeling-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#detector-labeling-feasibility-h60-2026-12-26).
Feasibility + frozen continuous-audio validation design, no pretraining
corpus download (S01 Pretraining is 79.0 GB at revision `54c553f649`,
CC BY 4.0; per-shard ~0.55 GB pilot feasible).

Bounded clip-level proxy on the local S01 unbalanced export
(`openwhistle_export.py`, revision `1026daf811f1f134d98a977e0cdd1e1129692497`,
`labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`;
requires Python 3.11+ and `numpy` for WAV FFT contour extraction; the
synthetic regression tests need only the standard library):

```sh
python3 -I -m unittest discover -s tests -p test_h60_detector_labeling.py -v
python3 -I experiments/h60_detector_labeling.py "$D/S01/classification-unbalanced"
```

**Original run (`0e6e402`, prior scores kept visible):** Nearest-centroid
peak-frequency contour fit on train (up to 300 clips per type, deterministic
stride) and scored on validation+test (2,286 signature clips): full-set
accuracy `0.307`, full-set macro recall `0.326` (median-centered variant
failed at `0.220` macro recall); held-out-cut SNR tercile accuracies
`0.214 / 0.291 / 0.416`; abstaining the bottom 30% of held-out margins
lifted accuracy to `0.343`, but that original script leaked the margin and
SNR thresholds from held-out data, omitted unextractable clips from the
denominator, did not compute post-abstention macro recall, and ignored the
margin in its verdict. **Withdrawn unverified score:** the previously
reported `0.540` expert-f0 contour centroid macro recall was not computed
by `h60_detector_labeling.py` and is withdrawn as unverified.

**Exploratory reanalysis on S01 (2026-12-28).** Because held-out
outcomes from `0e6e402` were already observed, the revised script is
**exploratory**. It now fits the margin threshold (maximizing training
selective macro recall subject to training abstention `<= 30%`, plus a
training-only quantile sensitivity grid) and SNR terciles strictly on
training data, keeps every held-out example (including unextractable clips
and ties) in the coverage/abstention denominator, explicitly abstains
nearest-centroid ties while keeping and counting exact threshold ties,
handles missing train/held-out/zero-kept classes explicitly (zero-kept
present classes contribute `0.0` to selective macro recall), and evaluates
the intended gate (`macro recall >= 0.70` with `abstention <= 0.30`).

The training split selected a margin of `0.2587` on 5,338 clips.
On validation and test, the rule kept 1,686 of 2,286 clips and abstained on
600 (26.2%). All abstentions were due to the margin. Macro recall on kept
clips was **0.341** versus **0.326** without a cutoff. Counting abstentions
as misses gave **0.257**. Kept accuracy was 0.339 overall and
0.236 / 0.325 / 0.473 across increasing training-defined SNR bands.
The proxy met the coverage requirement and missed the 0.70 recall target.
Verdict **inconclusive**. Reproduced with Python 3.11 and NumPy 2.2.6.

H14 templates reached roughly 50% recall for Neo and 34–44% for Dana.
Continuous detection still needs manual validation for event recall,
precision and signature accuracy. At assumed recall of 0.8–0.9 and
50–70% usable events the scenarios yield 66k–103k signatures.

## H61 (T02): bout slowdown transfer to DOLPHINFREE common dolphins

Plan: [h61-dolphinfree-slowdown-plan.md](h61-dolphinfree-slowdown-plan.md).
Source [S21](../sources/S21-dolphinfree.md) DOLPHINFREE (Zenodo 10.5281/zenodo.14637674, CC BY 4.0);
contours/metadata only extracted by bounded HTTP range from the 39.9 GB zip
(CRC-32 verified), audio not downloaded. All-whistle bout analogue of H55
(no type/caller labels): slowdown ratio terciles fit 2020+2021, 2022
scored once, outcome <=2 further onsets in 120 s with full continuous
annotation across `(offset, offset + 120]`.

```sh
python3 -I -m unittest tests/test_h61_dolphinfree_slowdown.py
python3 -I experiments/h61_dolphinfree_slowdown.py "$D/DOLPHINFREE"
```

Corrected recount (2026-12-28 continuous-coverage fix): 275 files, 4,637
contours, 64 encounters; eligible train 3,141 (14 encounters, 10 outcomes;
199 rows dropped in 2020 encounter 13 including 3 false bout-ending outcomes
across unannotated gaps), test 569 (3 contiguous encounters); primary 384,
outcomes 2. Adjusted RD +0.0000, encounter CI [-0.0028,+0.0311], permutation
p=1.0000: inconclusive by abstention. Prior pre-fix run (`6f1834c`, buggy
gap check): eligible train 3,340 (13 outcomes), test 569, primary 389,
outcomes 2, adjusted RD -0.0002, CI [-0.0028,+0.0306], p=1.0000. Group
whistling almost never ends within an encounter (pooled ending rate <1%),
so the H55 bout-ending analogue is not estimable at this scale/unit.
Deterministic across two runs; recount PASS.

## H62 (T02): tracker-corrected rerun of H52 initial slope

Plan: [h62-tracker-corrected-plan.md](h62-tracker-corrected-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#tracker-corrected-h52-h62-2026-12-26).
Needs numpy/pandas/scipy, `labels.csv` + `f0.csv` + wav clips
(revision `1026daf811`, SHA-256 verified, audio read in memory).
H52 design verbatim; only f0 preprocessing changes, frozen from
H21 as in H59: remove isolated spikes, octave-lock frames corrected
(2x divided by 2, 0.5x multiplied by 2, whitened-STFT rule),
noise-floor-lock frames dropped at the corrected frequency (`sf_corr`
recomputed for both low-SNR and low-band checks, matching H59),
before H15 contour/initial slope. Raw replication and plain-loop
recount are checked before the corrected verdict; arm-flip share
and shuffled-track control are included. The script uses four worker processes.

```sh
python3 -I experiments/h62_tracker_corrected.py "$D/S01/classification-unbalanced"
python3 -I -m unittest discover -s tests -p test_h62_tracker_corrected.py -v
```

**Exploratory rerun on 2026-12-28** using `2834281` with Python 3.11,
NumPy 2.2.6, pandas 2.3.3 and SciPy 1.16.1. Both input checksums,
the raw replication and the independent recount passed. Expect
894 primary opportunities and 56 outcomes over 69 sessions and 47 days.
Adjusted risk difference −0.0053, session 95% CI [−0.0406, +0.0259],
shuffled −0.0295. The script ends with `plan verdict: failed`.

Across 7,347 clips, 2,544 of 553,388 frames received octave
corrections. The noise filter flagged 1,243 frames, including
47 that had received an octave correction. Frame counts can overlap.
NumPy reported matrix multiplication warnings on macOS. Replacing those
products with explicit `numpy.einsum` contractions in a separate check
gave the same primary estimate and interval at the reported precision.

**Earlier run, superseded.** The noise filter used the original peak
strength after changing the pitch. The raw replication matched
(eligible 1,786, primary 904, adjusted RD +0.0002, CI
[−0.0328,+0.0301], recount PASS); corrected eligible 1,783,
primary 899 (441/458, 56 outcomes, 69 sessions), pooled
44/528=8.33% vs 45/650=6.92%, adjusted RD −0.0012, session CI
[−0.0356,+0.0297], p=0.9421 (prior verdict `failed` rested on CI
upper +0.0297 vs +0.0300); arm flips 39/1783 (2.19%);
shuffled-track control −0.0052, CI [−0.0352,+0.0225]; dose
non-monotone, cross-minus-same −0.0336.

## H63 (T02): tracker-corrected rerun of H53 pitch stability

Plan: [h63-tracker-corrected-plan.md](h63-tracker-corrected-plan.md).
H53 verbatim (stable IQR tercile vs variable, FM-extent baseline,
with H53's 9-decimal quantile rounding), only f0 preprocessing
changed: H21/H59 frozen spike removal, octave-lock correction, and
noise-floor drop at the corrected frequency (`sf_corr` recomputed
for both low-SNR and low-band checks, matching H59); IQR/FM extent
recomputed, cuts refit on corrected train. Raw replication and
plain-loop recount are checked before the corrected verdict;
arm-flip share and shuffled-track control are included. Needs
numpy/pandas/scipy, S01 labels/f0/wav (revision `1026daf811`).

```sh
python3 -I experiments/h63_tracker_corrected.py "$D/S01/classification-unbalanced"
python3 -I -m unittest discover -s tests -p test_h63_tracker_corrected.py -v
```

**Exploratory rerun on 2026-12-28** using `f357ada` with Python 3.11,
NumPy 2.2.6, pandas 2.3.3 and SciPy 1.16.1. Both input checksums,
the raw replication and the independent recount passed. Expect
876 primary opportunities and 65 outcomes over 64 sessions and 46 days.
Adjusted risk difference +0.0249, session 95% CI [+0.0003, +0.0497],
shuffled +0.0161. The script ends with `plan verdict: inconclusive`.

Across 7,347 clips, 2,544 of 553,388 frames received octave
corrections. The noise filter flagged 1,243 frames, including
47 that had received an octave correction. Frame counts can overlap.
NumPy reported matrix multiplication warnings on macOS. Replacing those
products with explicit `numpy.einsum` contractions in a separate check
gave the same primary estimate and interval at the reported precision.

**Earlier run, superseded.** The noise filter used the original peak
strength after changing the pitch. The raw replication matched
(eligible 1,786, primary 886, RD +0.0221, CI [−0.0024,+0.0462],
recount PASS); corrected eligible 1,783 (639/577/567, 142
outcomes), primary 876 (420/456, 65 outcomes, 63 sessions), pooled
46/639=7.20% vs 53/567=9.35%, raw RD −0.0062, adjusted RD +0.0250,
session CI [+0.0001,+0.0498], p=0.1685/0.0824 (prior verdict
`inconclusive`, below +0.03 bar, robustness bundle failed); arm
flips 86/1,783=4.82%; shuffled-track RD +0.0048 CI
[−0.0276,+0.0351]; dose residuals +0.0041/−0.0188/−0.0185;
same-type +0.0638, cross-minus-same −0.0388; matched −0.0089;
no-FM-extent +0.0084; validation +0.0354/test +0.0154; identity
−0.1173 bits (~22 min, STFT).

## H64 (T01): S03 Dryad feasibility audit

Plan: [h64-s03-audit-plan.md](h64-s03-audit-plan.md).
Track: [wild transfer](../theories/current/wild-transfer.md).
No download, no account: Dryad requires login to download since
2026-12-11, so S03 (4 files, 8.25 GB, CC0) is infeasible without a
logged-in user. Paper Table I recomputed: 7,363 Whistle + 1,189
Overlap boxes + 7,050 synthetic Noise across two aquariums and two
open-ocean sets; no type/caller/behaviour labels, sampled not
exhaustive. Useful after download for detector training/validation
only, not reply tests.

```sh
python3 -I experiments/h64_s03_audit.py            # audit summary
python3 -I experiments/h64_s03_audit.py "$D/S03"   # + inventory a download
```

Ends `plan verdict: infeasible without login; useful after logged-in
download for detector work only`. Deterministic.

## T02 · Coverage of delayed windows in archived playback data

[Exploratory plan](archival-window-coverage-plan.md) · [S13, Terada et al.](../sources/S13-terada-playback.md) · [Results](../theories/current/whistle-replies.md#archival-window-coverage)

From the repository root, use Python 3.11+ and the three public Q1
tables. The script checks SHA-256 before reading each file.

```sh
D="$(mktemp -d)"
curl -fLsS https://ndownloader.figshare.com/files/64054879 -o "$D/Q1-1.csv"
curl -fLsS https://ndownloader.figshare.com/files/64054882 -o "$D/Q1-2_playbackdata.csv"
curl -fLsS https://ndownloader.figshare.com/files/64054885 -o "$D/Q1-2_whistledata.csv"
python3 -I experiments/archival_window_coverage.py "$D"
```

Expect 24 of 48 onsets during a stimulus, 16 in any delayed window,
11 in the latest stimulus's delayed window and 2 within 400 ms of onset.
The output includes session omissions, missed row numbers, the uniform
expectation and 10,000 rotations preserving within-block spacing.

## Shark Bay avoidance distance

[Plan](shark-bay-avoidance-plan.md) · [Post hoc baseline](shark-bay-mae-sensitivity.md) ·
[Results](../theories/current/shark-bay-avoidance.md) · [Bouchard et al., S14](../SOURCES.md#s14)

From the clone root, keep Dataset S1 and the Python environment outside
the repository. Tested with Python 3.13. The script checks the digest
before reading the workbook and uses no original R code.

```sh
D="$(mktemp -d)"
python3 -m venv "$D/env"
"$D/env/bin/python" -m pip install numpy==2.2.6 openpyxl==3.1.5
curl -fsSL https://pmc-oa-opendata.s3.amazonaws.com/PMC13273335.1/pnas.2531602123.sd01.xlsx -o "$D/S14.xlsx"
"$D/env/bin/python" -I experiments/shark_bay_avoidance.py "$D/S14.xlsx"
"$D/env/bin/python" -I -m unittest discover -s tests -p 'test_shark_bay_avoidance.py'
```

Expect 34 trials, 17 female folds, a passed independent recount, primary
errors 30.9195 and 25.4819 m, 211/999 shuffles matching or beating the
history model and an inconclusive verdict. The script prints every
female's errors and the gain after deleting her trials, followed by the
planned sensitivity checks and the separate post hoc median comparison.

## Two-second movement

[T-62](../theories/current/two-second-movement.md) · [Plan](two-second-movement-plan.md) ·
[Results](../theories/failed/F62-two-second-movement.md) · [Casoli et al., S15](../SOURCES.md#s15)

Run from the root with Python 3.13. The program checks the original
workbook's SHA-256. The [data dictionary](../sources/S15-casoli-case-one.md)
documents the columns. No external analysis code is needed.

```sh
D="$(mktemp -d)"
python3 -m venv "$D/env"
"$D/env/bin/python" -m pip install numpy==2.2.6 openpyxl==3.1.5
curl -fsSL https://ndownloader.figshare.com/files/26488034 -o "$D/case1.xlsx"
"$D/env/bin/python" -I -W error experiments/two_second_movement.py "$D/case1.xlsx" --verify
"$D/env/bin/python" -I -m unittest discover -s tests -p 'test_two_second_movement.py'
```

Expect 103 forward and 24 reverse forecasts, equal-weight movement MAE
0.0695005 g versus 0.0897094 g with sound and 1,328/1,560 alignments as
good or better. The two-second prediction failed. The program also prints
a one-bin gap sensitivity and a same-time comparison. Add `--details`
for absolute errors by target bin in each test encounter.

## Two-second turns

[T-63 results](../theories/current/two-second-turns.md) ·
[Plan](two-second-turns-plan.md) · [Casoli et al., case 1 v3](../SOURCES.md#s15)

Use Python 3.13. Keep the input and environment outside the checkout.
The script verifies the workbook digest, schema, interval spacing and
sound coverage. The [dictionary](https://ndownloader.figshare.com/files/34197606)
documents the columns and units. No manual labels are needed.

```sh
D="$(mktemp -d)"
python3 -m venv "$D/venv"
P="$D/venv/bin/python"
"$P" -m pip install numpy==2.2.6 openpyxl==3.1.5
curl -fsSL https://ndownloader.figshare.com/files/26488034 -o "$D/case1.xlsx"
"$P" -I experiments/two_second_turns.py "$D/case1.xlsx" --details
"$P" -I -m unittest discover -s tests -p test_two_second_turns.py
```

Expect 7/24 and 36/103 turns. Equal-encounter Brier scores for motion
and full models are 0.22239241 and 0.23400698 (+5.22% error), with
117/1,560 alignments as good or better. Verdict **inconclusive**.
Omit `--details` to suppress the list of individual classification errors.

## Male call types

[T-70](../theories/current/male-call-types.md) ·
[Plan](male-call-types-plan.md) · [Turn results](../theories/failed/F70-male-call-types.md)

Run with Python 3.13. Keep both papers and the workbook outside the checkout.
See [S15](../SOURCES.md#s15), [S16](../SOURCES.md#s16) and
[S17](../SOURCES.md#s17) for attribution, terms and input versions.

```sh
D="$(mktemp -d)"
python3 -m venv "$D/venv"
P="$D/venv/bin/python"
"$P" -m pip install numpy==2.2.6 openpyxl==3.1.5 pypdf==7.4.2
curl -fsSL https://ndownloader.figshare.com/files/26488034 -o "$D/case1.xlsx"
curl -fsSL 'https://research-repository.st-andrews.ac.uk/bitstream/10023/25212/1/Casoli_2022_BESS_ParameterizingAnimalSounds_CC.pdf' -o "$D/article.pdf"
curl -fsSL 'https://research-information.bris.ac.uk/ws/portalfiles/portal/383014073/Final_Copy_2023_10_03_Sorensen_P_M_PhD_Redacted.pdf' -o "$D/thesis.pdf"
"$P" -I experiments/male_call_types.py "$D/article.pdf" "$D/case1.xlsx" --details
"$P" -I experiments/pop_timing.py "$D/thesis.pdf"
"$P" -I -m unittest discover -s tests -p test_male_call_types.py
"$P" -I -m unittest discover -s tests -p test_pop_timing.py
```

The first script checks both file digests and the plotted frequency
trace before using Figure 3. The row positions and tick coordinates
were identified manually once for this PDF. No manual transcription
is needed to repeat the analysis. Expect 5/20 vs 3/13 turns, 19 wins,
28 losses, 103 ties and 67/103 circular alignments as good or better.
The second checks the normalized text digest of the thesis appendix.
Expect five female pairs, −4.40 m mean signed difference, three ties
and 32/32 sign flips as extreme. Neither script writes source data.

## Acoustics and spacing

[T-71 recordings](../theories/current/acoustics-and-spacing.md) ·
[Plan](acoustics-and-spacing-plan.md) · [Results](../theories/failed/F71-acoustics-and-spacing.md)

Run from the repository root with Python 3.13. The four files are
[Florida tag and video summaries](../SOURCES.md#s18) and
[Shark Bay field observations](../SOURCES.md#s19). No manual annotations
or raw audio are needed. The script verifies the SHA-256 digests and
checks the joins. It uses the logistic model from T-63.

```sh
D="$(mktemp -d)"
python3 -m venv "$D/venv"
P="$D/venv/bin/python"
"$P" -m pip install numpy==2.2.6 openpyxl==3.1.5
for f in Data_behaviour.csv Data_echolocation.csv
do
  curl -fsSL "https://zenodo.org/records/7545977/files/$f?download=1" -o "$D/$f"
done
for f in MOESM2_ESM.csv MOESM3_ESM.csv
do
  curl -fsSL "https://pmc-oa-opendata.s3.amazonaws.com/PMC6834747.1/10071_2019_1290_$f" -o "$D/$f"
done
"$P" -I experiments/acoustics_and_spacing.py "$D" --details
"$P" -I -m unittest discover -s tests -p test_acoustics_and_spacing.py
```

Expect 15/179 events, 0.09434350 baseline vs 0.09659048 with clicks
(175/200 timing rank). Wild broad changes 53/142, 0.25138975 vs
0.24877373 with pops (92/200). Omit `--details` to suppress individual
classification errors. The program always prints fold results.

## H49 identified-receiver response design + power analysis (2026-12-24)

Preregistered protocol for testing whether an *identified* receiver
dolphin responds vocally after an *identified* sender whistles:
continuous multi-hydrophone/tag recordings, detector validated on
manually checked overlap+quiet portions (recall/precision/caller
targets frozen), eligible sender call and nearest-present receiver
defined in advance, response = receiver onset in `(offset+0.5,
offset+2.0] s`, uncertain/merged/copy events flagged not counted,
directional prediction: true RD `+0.05`, supported bar primary adjusted
RD `≥ +0.03` with 95% CI excluding 0, beyond receiver baseline + shared
activity. Gated controls required for **supported**: matched control
windows, mandatory pre-window control `(onset−2.0, onset−0.5] s` with
strict `pre-window RD < primary RD`, circular within-session time-shift
(999 shifts, `> 97.5th` pct), placebo `(5, 10] s`, and positive
leave-one-pair/session-out RDs; role-swap is reported, not gated
(two-way exchange must not fail support). Whole sessions are held out
and scored once. Feasibility audit of S01–S12: no ledgered source
provides identified sender+receiver localization (S01 is types on one
hydrophone; S04 Sarasota is by-request). Verdict: proposal — design
ready, test not yet runnable; no biological claim. Plan:
[h49-identified-receiver-plan.md](h49-identified-receiver-plan.md).

```sh
python3 -I experiments/h49_power_analysis.py
```

`h49_power_analysis.py` (numpy only, deterministic) simulates a
**reduced form** of this design — paired response/control windows,
session+pair random intercepts (which largely cancel in paired
differences), and session-cluster-robust SE — evaluating **only the
primary effect rule** (`estimate ≥ +0.03` AND 95% CI excludes 0) at
true effect `+0.05`. It omits the adjustment model, control-window
matching, and all gated §4 control checks (pre-window, circular
time-shift, placebo, and leave-one-out heterogeneity), so full-protocol
power under all controls can be lower and these sizes are lower bounds
pending pilot data. Headline (baseline `0.08`, ICC `0.05`, 20
events/session): 80% reduced-form primary-rule power at 35 sessions /
700 events; 90% at 45 / 900. Two runs deterministic apart from runtime.
Ends `plan verdict: proposal (design ready, test not yet runnable)`.

## H49 redesign

[T02 proposal and calibration](../theories/current/whistle-replies.md#h49-redesign) ·
[Plan](h49-redesign-plan.md) · [Window scorer](h49_windows.py)

The independent model tests the full set of *simulated* decision criteria
conditional on adequate detectors and the stated availability of matched
controls. No recording or external dataset is needed. Python 3.13,
NumPy 2.2.6 and SciPy 1.16.1 were used. In an isolated environment run

```sh
python3 -m pip install numpy==2.2.6 scipy==1.16.1
python3 -I experiments/h49_redesign.py --reps 2000
python3 -I experiments/h49_redesign.py --reps 2000 --min-points 3
python3 -I -m unittest discover -s tests -p 'test_h49*' -v
```

The output reports mean usable counts, mean overlap and delayed differences
in percentage points, worlds with a positive simultaneous lower bound
(`sig-any`), worlds reaching the selected minimum on either estimate (`bar-any`),
and counts passing each window and either window. Seeds are [4902, days]
with NumPy's default generator. At 35 dates the default five-point rule
gives `pass-any` counts of
0 for null, 146 for overlap05, 180 for delayed05, 619 for overlap08 and
acute, and 339 for ideal05, each out of 2,000. With `--min-points 3`,
expect 1, 147, 180, 621, 621 and 345 respectively. This sensitivity run
also checks that no five-point pass was lost on the same draws. It
retains the two-window design and changes only the estimate cutoff.
A separate loop recounts
the first five decisions per cell. A small run with `--reps 50` is a
smoke test only. Never use these synthetic rates as sample requirements.

## H65 (T02): Wav2Vec2 detector-labeling pilot

Plan: [h65-detector-pilot-plan.md](h65-detector-pilot-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#wav2vec2-detector-pilot-h65-2026-12-26-code-and-methodology-fix-2026-12-28).
Script: [h65_detector_pilot.py](h65_detector_pilot.py).
Regression tests: [test_h65_detector_pilot.py](../tests/test_h65_detector_pilot.py).

**Exploratory rerun (2026-12-28).**
Because held-out outcomes from `37b416d` were already observed, the
revised script is **exploratory**. It fixes: (1) exact Wav2Vec2 conv
output lengths via `model._get_feat_extract_output_lengths` instead of
`mask.sum(1) // 960`; (2) segment-bounded detection merging so windows
never merge across discontinuous pretraining segments; (3) safetensors-only
model validation (`use_safetensors=True`, `local_files_only=True`,
`trust_remote_code=False`, binary header checks, forbidding pickle/legacy
`.bin`/`.pt`/`.pth`/`.pkl`/`.pickle`/`.ckpt` weights); (4) versioned,
fingerprinted `.npz` caches inspected in pure Python (`allow_pickle=False`,
forbidding object dtypes) with automatic invalidation of unsafe or
stale/legacy caches and explicit cached-timing disclosure; and
(5) `labels.csv` SHA-256 verification, training-only SNR terciles,
separate 10-class (`n = 2,506`) and 7-class `SW_*` signature-only
(`n = 2,286`) clip-proxy metrics, selective/overall macro recall under
abstention, and an independent plain-loop recount.

**Score terminology:** distinguish H65's frozen 10-class clip rule
(`macro recall >= 0.85` on all 10 classes), H60's bounded clip-level
proxy (`macro recall >= 0.70`, `abstention <= 30%` on the 7 `SW_*`
signature classes), and H60's untested full continuous gold gate
(`>= 2 h` manually annotated continuous stretches, event recall `>= 0.90`,
overlap recall `>= 0.80`, precision `>= 0.90`, matched signature type
accuracy `>= 0.85`, onset MAE `<= 50 ms`). Shipped OpenWhistle Wav2Vec2
(`737962cf0060`, safetensors, CC BY 4.0) is backbone-only with no
background/noise class, so a forced-choice clip head is not a continuous
detector and cannot satisfy the full H60 gold gate.

**Earlier run (`37b416d`), superseded:**
Prior pre-fix numbers are kept visible for the record but withdrawn as
unsupported because they used `// 960` pooling, cross-segment merging,
held-out SNR cuts, unvalidated caches, and unenforced `use_safetensors=True`:
10-class held-out `n = 2,506` acc `0.7969`, macro recall `0.6394`, macro
F1 `0.5887` (model card linear probe reference: `0.619` macro-F1);
held-out-cut SNR tercile acc `0.726 / 0.802 / 0.864`; abstain `>= 0.7`
keep `73.0%` acc `0.915`, `>= 0.9` keep `52.0%` acc `0.967`; 909 s shard
slice `3,345` windows, `996 s` on 4 CPU (`3,944 s/audio-hour`, `~125 h`
for `114.3 h`), `11.8%` windows `>= 0.7`, `78` merged detections
(`309/h`), `75.1%` windows `SW_Yosefa`.

With fresh caches and the corrected script, expect 2,000/2,506 correct,
ten-class macro recall 0.6565 and macro F1 0.5987. The 909.2 s slice
contains 86 separate segments and 3,345 windows. At confidence 0.7,
386 windows give 83 clusters (328.6/h). These are forced type choices.
The slice has no event reference and the model has no background class.

### Reproducibility

Isolated regression tests (standard library only, no credentials, no
downloads, no S01 audio or weights):

```sh
python3 -I -m unittest discover -s tests -p test_h65_detector_pilot.py -v
```

Full exploratory pilot (keep all inputs, venv, and cache outside the
repository; S01 OpenWhistle is CC BY 4.0):

```sh
D="$HOME/dolphin-inputs"
python3 -m venv "$D/h65-venv"
P="$D/h65-venv/bin/python"
"$P" -m pip install "datasets>=3" numpy pandas scipy scikit-learn soundfile pyarrow torch transformers safetensors

# 1. Expert clips (classification-unbalanced rev 1026daf811; labels.csv SHA-256 55fd5fe3...feaafa)
"$P" -I experiments/openwhistle_export.py --out "$D/S01/classification-unbalanced"

# 2. Wav2Vec2 safetensors weights only (rev 737962cf0060; no .bin/.pt/pickle files)
mkdir -p "$D/S01/wav2vec2" "$D/S01/pre" "$D/h65-cache"
HF="https://huggingface.co"
curl -fL -o "$D/S01/wav2vec2/config.json" \
  "$HF/dolphinteam/OpenWhistle-Wav2Vec2.0/resolve/737962cf00605ddfa4618df9dcde8e4f1f5586e2/config.json"
curl -fL -o "$D/S01/wav2vec2/model.safetensors" \
  "$HF/dolphinteam/OpenWhistle-Wav2Vec2.0/resolve/737962cf00605ddfa4618df9dcde8e4f1f5586e2/model.safetensors"

# 3. One pretraining shard (rev 54c553f64910e23a8d4d65365d9bb87248b5ccf6, ~0.55 GB)
curl -fL -o "$D/S01/pre/train-00000-of-00142.parquet" \
  "$HF/datasets/dolphinteam/OpenWhistle-Pretraining/resolve/54c553f64910e23a8d4d65365d9bb87248b5ccf6/data/train-00000-of-00142.parquet"

# 4. Run pilot (legacy/unsafe caches in H65_CACHE are automatically invalidated)
H65_MODEL="$D/S01/wav2vec2" \
H65_CLIPS="$D/S01/classification-unbalanced" \
H65_SHARD="$D/S01/pre/train-00000-of-00142.parquet" \
H65_CACHE="$D/h65-cache" \
  "$P" -I experiments/h65_detector_pilot.py
```

Optional: set `H65_DET` (or `--det`) to a local copy of the S01
detection validation parquet (`c2e89807b511`) to print its schema
metadata. No hypothesis is scored on pseudo-labels.

## H66 (T02): fine-tune Wav2Vec2 with background class

Plan: [h66-finetune-background-plan.md](h66-finetune-background-plan.md).
Track: [whistle replies](../theories/current/whistle-replies.md#wav2vec2-fine-tune-with-background-h66-2026-12-27).
Regression tests: [test_h66_finetune_background.py](../tests/test_h66_finetune_background.py).

Partial fine-tune (layers 8–11 + 11-class head incl. background, via
cached layer-8 hidden states, exact for stable-LN encoders) on S01
classification train clips (5,848) + detection-finetuning train windows
(3,920; 1,960 noise, 1,960 whistles across 7 source types), 3 epochs
with `seed=0`. Runtime dependencies (keep environment, data, and weights
outside the repository): Python 3.11+ with `numpy`, `pandas`, `scipy`,
`scikit-learn`, `soundfile`, `pyarrow`, `torch`, `transformers>=4.53`
(providing `transformers.masking_utils.create_bidirectional_mask`), and
`safetensors`. The synthetic regression tests use the Python standard
library only (with optional NumPy tests when installed).

```sh
python3 -I -m unittest discover -s tests -p test_h66_finetune_background.py -v
H66_MODEL=... H66_CLIPS=... H66_DET_DIR=... H66_SHARD=... H66_CACHE=... \
  python3 -I experiments/h66_finetune_background.py extract
H66_MODEL=... H66_CLIPS=... H66_DET_DIR=... H66_SHARD=... H66_CACHE=... \
  python3 -I experiments/h66_finetune_background.py train
```

**Pilot checks and H60 event gates** H66 scores two pilot checks —
isolated-clip **10-class macro recall** (`>=0.85` across 7 signature +
3 non-signature types, `n=2,506`) and **curated 0.5 s balanced-window
detection** (`recall >=0.90`, `precision >=0.90`, `n=1,680`, threshold
`0.5`). Both are distinct from H60's frozen continuous-audio event gates
(`>=2 h` manually annotated gold stretches, event recall `>=0.90`
overall and `>=0.80` overlap-dense, event precision `>=0.90`, matched
signature-event type accuracy `>=0.85`, onset MAE `<=50 ms`). Passing
curated 0.5 s windows does not satisfy H60's continuous event gates.

**Original `b924889` pilot, before corrections**
- Primary `top4` (`seed=0`, training model/set/recipe preserved):
  isolated-clip held-out type (`n=2,506`) acc `0.8216`, 10-class macro
  recall `0.6430`, macro F1 `0.6179`, 7-class signature-only macro
  `0.733` (rare types absent from `det_train` drag 10-class macro:
  `NSW_2 0/8`, `SW_Shy 0.417`, `NSW_3 0.429`; abstain `>=0.9` keeps
  `61.3%` at acc `0.962`); curated 0.5 s detection windows (`val+test`,
  `n=1,680`, thr `0.5`) recall `0.9702`, precision `0.9939`, noise FPR
  `0.0060` — passes curated-window pilot only, misses 10-class macro
  recall pilot target (`0.85`), verdict **inconclusive**.
- Exploratory `top4over` (post-hoc rare-class oversampling, +2 epochs
  after inspecting `top4` held-out results): acc `0.8284`, 10-class
  macro recall `0.6532`, curated-window recall `0.9738` / precision
  `0.9915`; still **inconclusive**.
- **Superseded figures** (1) Held-out SNR tercile accuracies
  `0.761/0.824/0.880` from `b924889` used held-out-fit SNR cutoffs
  (now fixed to train-fit cutoffs with explicit missing-SNR reporting).
  (2) Continuous 909 s shard slice consolidated detections `147–174/h`
  from `b924889` allowed merging positive starts `<=1.0 s` across
  independent recording segment boundaries (now fixed to consolidate
  only within each segment). Background window fraction on the shard
  slice was only `18–19%` with Yosefa/Nana-dominated shares, confirming
  that curated-window precision does not establish continuous precision;
  CPU runtime was ~`4,287 s/audio-hour` (~`136 h` for `114.3 h`).

**2026-12-28 code audit & safety hardening:** Enforced within-segment
consolidation (`1.0 s` window, `0.25 s` hop, `<=1.0 s` start spacing),
cache schema v2 SHA-256 fingerprinting and stale-cache invalidation,
fail-closed rejection of pickle payloads and non-safetensors weights,
train-fit SNR terciles, separate `validation`/`test` breakdowns,
stable-LN encoder check, and split-leakage audits (hard guards on
train/held-out session/file/SHA-256 overlap in `cls` and exact audio
bytes in `det`; explicit reporting of shared days, unverified
cross-subset `det_train` vs `cls` held-out session overlap when
detection parquets omit session IDs, and `OpenWhistle-Wav2Vec2.0`
pretraining exposure on `OpenWhistle-Pretraining`). No pseudo-label
hypothesis scoring.

### Independent H66 transfer check

See the [plan](h66-transfer-plan.md) and [results](h66-transfer-results.md).
Use the pinned [OpenWhistle](../SOURCES.md#s01) inputs above and the
original three-epoch top-four head. Keep data, weights and outputs
outside the checkout. Obtain the detection split manifest from
`artifacts/split_manifest.csv` in the same detection revision. The
audit checks both metadata checksums and joins detection rows by name.
Export the five H66 variables above for all commands. Use the unbalanced
S01 export from `openwhistle_export.py`, model revision
`737962cf00605ddfa4618df9dcde8e4f1f5586e2` (config.json and
model.safetensors), first train shard of Pretraining
(`54c553f64910e23a8d4d65365d9bb87248b5ccf6`) and Detection-Finetuning
(`c2e89807b51142e106b76d486f4cf620ec63c1fb`). Copy the three data parquets to
`detection-{train,validation,test}.parquet` and the manifest to
`split_manifest.csv` in the detection directory.

The primary reproduction used Python 3.11, torch 2.16.0, transformers
5.27.1, safetensors 0.8.0, numpy 2.2.6, scipy 1.16.1, pandas 2.3.3,
scikit-learn 1.9.1, soundfile 0.14.0 and pyarrow 27.0.0. Use a fresh
cache. The primary command skips the exploratory oversampling iteration.
Weights can vary by platform. The first local reproduction saved a top-four head with SHA-256
`cb5a6e56941c91e2b1d169f26b673559e2039cfd38564de8a86667619bfa0f6d`.


Use Lehnhoff and colleagues' [DOLPHINFREE](../SOURCES.md#s21)
record 14637675. Set `S21` to the extracted `Single_hydrophone`
directory with all 275 `Whistle_annotations/*-contours.json` files.
To avoid downloading the full archive, only the 125 WAVs listed below
are required in `Audio_data/`. Verify each extracted member against its archive CRC.
The published files and labels keep their CC BY 4.0 terms.

```sh
H66_DEVICE=mps python3 -I experiments/h66_finetune_background.py primary
python3 -c 'from experiments.h66_transfer import references; from pathlib import Path; import sys; print(*sorted(k + ".wav" for k in references(Path(sys.argv[1]))), sep="\n")' "$S21/Whistle_annotations"
python3 -I experiments/h66_session_audit.py "$H66_CLIPS/labels.csv" \
  "$H66_DET_DIR/split_manifest.csv" "$H66_DET_DIR" "$H66_CACHE/preds_top4.npz"
python3 experiments/h66_transfer.py "$S21" "$H66_CACHE/top4.safetensors" \
  "$H66_CACHE/independent" --device mps
```

The last command uses an unused output directory. Use `H66_DEVICE=cpu` and `--device cpu`
on machines without Apple Metal. It writes per-file probabilities and
one-second band RMS arrays, then a results report with all missed
reference indices, assignment pairs, predictions, recording-day totals
and leave-day-out estimates. Indices are zero-based in sorted time
order. Each pair of results lists H66 first and the rotated control
second. Never use the S21 test files to select a threshold for this run.

## H67 (T02): gold-gate preparation

Plan: [h67-gold-gate-prep-plan.md](h67-gold-gate-prep-plan.md).
Preparation only, no annotation/gate result. Frozen seed-67 sample
from pretraining shards 00000/00001/00070/00141 (rev 54c553f649):
639 segments, 7,255.6 s (2.02 h); overlap-proxy 1,924.8 s,
quiet-proxy 1,967.6 s, mid 3,363.2 s (proxy = RMS+spectral flux
quartile, annotator confirms true overlap/quiet; reserve list in
manifest). Years 2019-2024, leakage-risk 2019-2020 capped 600 s.
Blind annotation tool h67-annotate.html (spectrogram drag-mark,
type/unknown/uncertain, JSON/CSV export, adjudication diff,
proposals never loaded blind), instructions/effort in
h67-annotator-instructions.md (~6-11 person-hours total).
Gate scorer implements H60 exactly (recall/overlap/precision/
type/onset MAE/SNR terciles), validated on synthetic gold
(recall 0.95 recovered, gate pass; truncated proposals fail).
Detector proposals (H66 top4_over, thr 0.5, contiguous-window
merge) computed separately outside repo: 1,873 proposals,
929/h, 76% SW_Yosefa, 589 in quiet-proxy stratum — far above
H66 slice 147/h (1 s gap merge) and a warning that continuous
precision is likely poor; gate will measure it, proposals are
not labels. Audio/manifest/proposals outside repo.

```sh
H67_SHARDS=... H67_DIR=... python3 -I experiments/h67_gold_gate_prep.py sample
python3 -I experiments/h67_gold_gate_prep.py synthetic
H67_DIR=... H67_MODEL=... H67_WEIGHTS=... python3 -I experiments/h67_gold_gate_prep.py proposals
python3 -I experiments/h67_gold_gate_prep.py score gold.json proposals.json
```

Toolkit publication: [h67-labeling-toolkit.md](h67-labeling-toolkit.md)
documents fine-tuned weights, proposals, manifest, calibration and
annotation tools for contributors. Binary assets go to a fork
release (models/datasets stay outside repo); proposals are
provisional, not labels, continuous precision unknown.
