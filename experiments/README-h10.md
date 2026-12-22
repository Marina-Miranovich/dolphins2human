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
