# H66 independent detection check · T02 · 2026-12-28

Before scoring, we saw the S01 pilot results and S21 reference counts
(108 files with overlap, 43 with isolated contours only, 124 empty,
four boundaries outside by <3 ms). No S21 predictions seen. This is
an external check of the original top-four detector in #73, trained
again with seed 0, no oversampling or threshold selection. Device and
library versions can affect the fitted weights. Use S01 training
splits only. S21 is a different species, site and recorder. Equipment
and noise may explain failures. There is no identified caller or
listener, no reply prediction and no inference about communication.

Use [S21](../SOURCES.md#s21) single-hydrophone files. Within the three
groups above, sort stems by SHA-256 of the UTF-8 stem (no extension or
-contours suffix). Take the first 45, 35 and 45 respectively, without
replacement. Require at least 7200 s of decoded audio. Clip contour
endpoints to the file bounds, count each as one reference event.
Overlap requires positive shared time with another contour. Report
both the overlap-file duration and actual simultaneous time. Define
relative quiet as the 1800 lowest RMS nonoverlapping seconds among
the empty files after resampling and 3–20 kHz bandpass. Report
positive 1 s decisions there and merged alerts on empty files.
No unlabeled interval proves silence. The published semi-automated
references were checked by humans independently of H66. They do not
supply two blind annotations, adjudication or signature types.

Use 44.1 kHz mono, 1 s windows available at their end every 250 ms
within each file. Merge starts separated by at most 1 s at whistle
probability >=0.5. Assign each contiguous detection its full window
union. Score a generous upper bound on event recall by maximum
one-to-one matching with positive temporal intersection, breaking
ties by least total absolute onset error. Compare to the same decisions
rotated 30 s within each minute before merging. Report counts, reference
precision, overlap-event recall, matched onset MAE, by-day and
leave-one-day-out sensitivity. Require H60 recall >=90%, overlapping
recall >=80%, reference precision >=90%, MAE <=50 ms and better recall
than shifted in every leave-day-out split for a promising transfer.
A failure rules out deployment of this rule here. A pass still requires
a separate H60 gold test on S01 before any automatic labels are used.

## Duration correction before aggregate scoring

One selected file (20210709_113600) decoded to 18,605,261 samples at
512 kHz. Keep the selected files. Use the actual duration, score only
complete windows, and compute RMS for whole seconds. The single reference
is inside the available audio. Rotate by 120 hops modulo the valid window
count in each file. No padding, substitution or new threshold. Inference
had begun, but no aggregate scores had been computed.
