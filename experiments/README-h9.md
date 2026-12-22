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
