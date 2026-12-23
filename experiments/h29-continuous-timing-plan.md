# H29 · Does the half-second peak survive continuous audio?

[Continuous turn-taking](../theories/current/continuous-turn-taking.md)
and [T02](../theories/current/whistle-replies.md), 2026-12-23.
Before scoring I read H14, H16, H17, H28 and the S01 ledger, checked
the first shard schema, row count and example years. No new detection
or timing outcomes seen. This is an exploratory, bounded test of Part A.
The [S01](../SOURCES.md#s01) pretraining release lacks dates, sessions
and caller IDs. We cannot verify day independence, reconstruct all missing
audio or run H17 across short segment boundaries. Never concatenate rows.

## Data and detector

Use all 17 validation shards of OpenWhistle Pretraining 54c553f649.
Primary split is 2021 onward (separate years from labeled data), with
2019–20 descriptive only because it could overlap training. H14 already
examined these recordings. A whistle here is a detected contour type.
We cannot infer who heard it, whether a label's namesake was present or
whether an undetected interval was silent.

Use H14's 10 ms ridge maps and training contour templates, up to 50
per signature type, from unbalanced classification 1026daf811 train only.
Require H14 score >=0.55. Replace time-only suppression with competition
between overlapping paths sharing frequencies. Allow simultaneous onsets.
Freeze code before continuous timing analysis. Check single-clip label
agreement on validation and retain uncertain detections as errors in this
audit. Calibrate on 50 random pairs of distinct correctly detected
validation types, mixing the same waveforms at 0, 100, 200, 300, 500 and
1000 ms, equal RMS. Compare with the same clips alone. Count both correct
types within 150 ms of their solo detected starts plus imposed offsets,
and count actual recovered short lags. Also report detections on single
clips that create a second type. Abstain from a positive interpretation
if joint recovery below 400 ms is under half of recovery at 500 and
1000 ms, fewer than 10 short pairs are resolved below 400 ms, or solo
top-type accuracy among called validation clips is under 70%.

## Comparison

At A's detected end, count all later-onset different types B in the same
segment. Include overlaps, then gaps [0,.5), [.5,1), [1,2), [2,5) s.
Test for a local maximum in [.5,1) relative to both adjacent bins per
second and to 999 tight and 999 broad circular shifts. Keep each type's
own onset pattern and durations together. Tight displacements between
two types are ±0.5–2.5 s. Use uniform whole-segment phase as the broad
control since most excerpts are shorter than H16's 60 s. Use seed 29.
Compare pooled counts against the shift distributions and bootstrap
whole segments 5,000 times for the peak minus preceding bin. Report
per year, leave-one-shard and leave-one-type-pair sensitivity, pooling
Nana/Yosefa, excluding Dana/Shy, and a 400 ms artificial onset censor
on the same detections. Check 40 synthetic shared-bout rivals (10 each
with independent type phases, aligned first starts jittered by ±0.2 s,
and both versions with 400 ms censor). Recount bins independently.

A candidate needs at least 30 contributing segments, the detector checks,
a positive lower 95% bootstrap limit for peak minus preceding bin,
a local maximum above both shift 97.5th percentiles and all rival counts,
and the same direction after pooling and past-name exclusion. A missing
peak with adequate calibration fails this detector-specific prediction.
Otherwise inconclusive. Inspect up to 50 randomly sampled short-onset
pairs and 50 peak pairs blind to predicted labels and group, flagging
single contours and harmonics. Missing reliable type validation or
>25% questionable peak pairs blocks biological interpretation.
No progress check. Next step is independently localized caller audio
with dated continuous coverage and blind verification of individual types.

### Implementation decisions before scoring the continuous sample

Calibration alone has now run. It passed the three numerical checks (254
correct of 316 called, 78/200 joint short recoveries versus 57/100 longer,
75 measured short). Low recall and differences between types are serious
limits. No tuning. Use all pair combinations, order tied onsets by end
and type. In tight controls anchor one randomly chosen type per segment
and move each other type by an independent signed 50–250 frames, so
non-anchor pairs can see differences outside that range. Broad controls
rotate all types independently. Wrap onsets only, preserving durations.
Use actual 10 ms grid lengths. For aligned shadows put the first onset
of each type around a common random center and wrap all onsets. A censor
greedily keeps the first start, then any start >=40 frames after the last
kept. Fewer than 30 later-year segments with any cross-type pair in
the scored bins means inconclusive. Report counts without a biological
verdict even if the detector test fails. For the blind screen, use H14
ridge maps with no template or group overlay. Treat unclear cases as
questionable. No claim of blind identity verification from these maps.

### Exploratory direction check after Part A

The peak differed by 89 pairs from the preceding bin, falling to 5
after pooling. Only 18 later-year detections had H17's symmetric edge
coverage. Count H17 active contexts and estimable strata in both time
directions before considering an unanswered-whistle statistic. Separately
show the time-asymmetry of the [0.5,1) s pairs for each type combination,
using a whole-segment direction flip and a maximum absolute standardized
contrast across pairs (9,999 flips). Repeat with Nana/Yosefa pooled and
Dana/Shy removed. A difference in orders could also reflect runs, label
errors or the detector. No threshold changes or new confirmatory tests.

### Exploratory label control

The two rising types alone accounted for 249 of 319 peak pairs and
126 versus 123 in opposite orders. To check whether their event times
would produce a similar peak with arbitrary assignment of these two
names, shuffle only Nana and Yosefa within each segment 999 times
(seed 29), preserving counts and all times and durations. Compare their
peak count and peak minus preceding count to the shuffle distribution.
This is conditional on the detected events, not a simulation of actual
classification errors. It cannot identify emitters.
