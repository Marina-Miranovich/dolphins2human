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
