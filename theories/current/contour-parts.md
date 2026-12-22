---
id: T04
title: Contour parts, are whistles built from reusable pieces?
needs: A segmentation fixed in advance whose pieces recur across whistles and dolphins more than pieces cut from smooth random contours with the same frequency range and length.
---
# T04 · Contour parts

**Stage:** [PATTERN](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. The turning-point token test failed on DCLDE 2011 ([F01](../failed/F01-contour-parts.md)) and failed again, with real whistles on the wrong side of the null, on OpenWhistle ([2026-12-22](#replication-on-openwhistle-2026-12-22)).

## The question

Signature whistles often repeat a loop several times. Do whistles across dolphins and populations share a small set of parts, such as rises, falls and loops, that recombine?

## Data

DCLDE 2011 contours from wild bottlenose and common dolphins ([S02](../../SOURCES.md#s02)) and OpenWhistle contours once extracted ([S01](../../SOURCES.md#s01)). [contour_summary.py](../../experiments/contour_summary.py) gives the first counts.

## A test that could fail

- **Segmentation:** cut at inflection points with a deadband fixed before scoring (the summary script uses 200 Hz at 10 ms; record any change).
- **Comparison:** synthetic contours from a smooth random process with the same duration, range and slope statistics. Real whistles must reuse parts more than these, or the "parts" are just what cutting any curve produces.
- **Would count against:** part reuse in real whistles is within the range of the synthetic ones.

## Result 2026-12-21

**Verdict: failed as planned** ([F01](../failed/F01-contour-parts.md)). Plan: [h1-contour-parts-plan.md](../../experiments/h1-contour-parts-plan.md), committed before scoring. Script: [h1_contour_parts.py](../../experiments/h1_contour_parts.py). Data: DCLDE 2011 bottlenose contours ([S02](../../SOURCES.md#s02)), 2011 annotations; settings fixed on `development/bottlenose`, `evaluation/` scored once.

Parts were cut at turning points (10 ms resample, 200 Hz deadband) and coded as 27 tokens (rise, fall or flat by duration tercile by span tercile; edges from 5,551 real development parts: 0.080 and 0.190 s, 1,114 and 4,069 Hz). The null is 20 replicates of a smooth random contour per real whistle, matched on duration, start and end frequency, range and mean absolute slope.

Evaluation counts: 6 files (3 Palmyra, 3 SoCal), 3,975 contours, 878 abstained (shorter than 50 ms or fewer than 5 points), 3,097 whistles scored, 4,538 parts.

| Site | Whistles | Parts | Top-10 coverage, real | Null range (20) | Next-token entropy (bits), real | Null range (20) |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| Palmyra | 1,667 | 2,633 | 0.821 | 0.802 to 0.816 | 2.522 | 2.467 to 2.533 (inside) |
| SoCal | 1,430 | 1,905 | 0.779 | 0.762 to 0.778 | 2.299 | 2.352 to 2.448 |

The plan's refutation rule is met: Palmyra's order entropy sits inside the null range. Coverage beats every replicate at both sites, but only by 0.005 and 0.001.

**Per file.** Only one of six evaluation files beats the null on both scores: SoCal `CC0808-TA12-080820-154920` (coverage 0.895 vs 0.853 to 0.894; entropy 1.622 vs 2.084 to 2.258). SoCal `CC0704-TA15-070406-140350`, the largest SoCal file (895 whistles), is on the wrong side of the null on both scores (coverage 0.787 vs 0.790 to 0.803; entropy 2.327 vs 2.127 to 2.315). The other four files sit inside the null on coverage, and three of them on entropy.

**Leave one file out.** No site passes in every fold. SoCal without `CC0808-TA12` falls inside the null on coverage (0.777 vs 0.772 to 0.785) and to the wrong side on entropy (2.381 vs 2.187 to 2.363), so SoCal's site-level win comes from that one file. Palmyra without `palmyra072006-060808-234000` falls inside on coverage and to the wrong side on entropy.

**Development** (used to check the generator, not to pick the verdict): Palmyra coverage inside the null, entropy on the wrong side; SoCal coverage inside, entropy better than all replicates. A second seed on evaluation (`--seed 1`) gives the same pattern.

**Is the null as smooth as the real contours?** Turn counts are close but the null turns slightly more often: mean turns per whistle 0.58 real vs 0.63 to 0.68 null at Palmyra, 0.33 vs 0.38 to 0.42 at SoCal; share with 2 or more turns 0.095 vs 0.101 to 0.116 and 0.048 vs 0.052 to 0.071. Fine-scale texture differs more: the median absolute second difference is 31 Hz real vs 44 to 48 null at Palmyra and 22 vs 41 to 45 at SoCal on evaluation, while on development SoCal real contours are rougher than the null (62 vs 37 to 40). Annotators traced some files as near-straight segments and others with jitter, so local texture follows the file, not the animal. The null has about 13 to 21% more bigrams than the real set, which biases its plug-in entropy upward and favours the hypothesis; Palmyra still does not beat it.

**Counterexample worth keeping.** `CC0808-TA12` has strongly predictable part order (0.5 bits below the null). One file dominated by repeated renditions of one whistle type, such as a signature whistle bout, would produce exactly this, without any parts being shared across dolphins.

**Limits.** The 27-token code is coarse, so top-10 coverage is high for any curve (0.76 to 0.90). Three files per site at evaluation; files are the independent unit and a single file can flip a site. Annotations are hand traces with file-specific styles. The null matches range and mean slope so closely that it may absorb some genuine structure. This refutes this segmentation and token code, not every notion of contour parts.

**Next test.** Collapse repeated renditions of one whistle type within each file first (cluster whole contours on development settings), then ask whether part tokens learned on some files predict parts in other files and sites better than the matched null, scored by held-out log-likelihood.

## Replication on OpenWhistle 2026-12-22

**Verdict: refuted as planned, on the wrong side of the null.** Plan: [h1o-contour-parts-openwhistle-plan.md](../../experiments/h1o-contour-parts-openwhistle-plan.md), committed before any part statistic was computed on OpenWhistle. Script: [h1o_contour_parts_openwhistle.py](../../experiments/h1o_contour_parts_openwhistle.py), which imports round one's parts, tokens, scores, smoothness check and null generator from [h1_contour_parts.py](../../experiments/h1_contour_parts.py) unchanged. Data: OpenWhistle unbalanced classification ([S01](../../SOURCES.md#s01)), revision 1026daf811, f0 tracks from `f0.csv`; bin edges from the published `train` split, `test` scored once.

Contours keep frames with f0 confidence at or above 0.1, filled linearly and resampled every 10 ms in Hz from the first to the last kept frame. Bin edges from 25,999 real train parts: 0.040 and 0.160 s, 1,593 and 7,345 Hz.

Test counts: 1,253 clips in 62 sessions; 32 clips abstained (fewer than 2 kept frames, under 50 ms or fewer than 5 points); 1,221 whistles scored with 4,966 parts; 195 whistles have one part and give no bigram, so 1,026 enter the entropy score; every session keeps at least one whistle (median 13, max 119).

| Test set | Whistles | Parts | Top-10 coverage, real | Null range (20) | Next-token entropy (bits), real | Null range (20) |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| All whistles (primary) | 1,221 | 4,966 | 0.765 | 0.917 to 0.932 (wrong side) | 2.632 | 2.183 to 2.237 (wrong side) |
| Non-signature only, NSW_1 to NSW_3 (secondary a) | 109 | 418 | 0.811 | 0.891 to 0.938 (wrong side) | 2.293 | 1.887 to 2.137 (wrong side) |
| Signature, pooled (reference) | 1,112 | 4,548 | 0.774 | 0.920 to 0.936 (wrong side) | 2.625 | 2.180 to 2.234 (wrong side) |
| Signature, entropy within type, mean of 7 types (secondary b) | 1,112 | | | | 2.111 | 1.852 to 1.966 (wrong side) |

Real whistles reuse fewer part tokens and order them less predictably than matched smooth random contours, by a wide margin on both scores. **Leave one session out:** all 62 folds are on the wrong side on both scores (real coverage 0.759 to 0.773, real entropy 2.616 to 2.639). Within signature types, 5 of 7 are on the wrong side and 2 (SW_Nikita, SW_Shy) inside the null; none beats it. Taking entropy within type lowers it for real and null alike (real 2.625 pooled to 2.111 within type; null 2.180 to 2.234 pooled to 1.852 to 1.966), partly because the plug-in estimate falls on smaller samples, so whole-whistle repetition does not give real whistles an edge here. The new rival in the plan (stereotyped signature whistles beating the null without shared parts) never arises, because nothing beats the null.

**Is the null as smooth as the real contours?** No. These are tracker contours, much rougher than DCLDE hand traces: median absolute second difference 60 Hz real vs 34 to 37 null, mean turns per whistle 3.07 real vs 3.30 to 3.49 null (DCLDE: about 0.3 to 0.6). An exploratory bin-share diagnostic shows where the gap comes from: 28% of real parts are shorter than 40 ms (null 7 to 9%) and 35% span more than 7.3 kHz (null 20 to 22%), which points to f0 tracker jitter and jumps cutting short, tall pieces. Because bin edges are terciles of real train parts, real parts spread evenly over the bins by construction, while the null crowds into the middle bins; that alone favours the null on coverage. The train split, run first as a generator check, shows the same pattern (coverage 0.769 vs 0.919 to 0.925; entropy 2.642 vs 2.218 to 2.249).

**Limits.** The f0 tracker, not a human tracer, made these contours; at a 0.1 confidence threshold its jitter and jumps dominate the turning-point parts, so this test measures tracker texture as much as whistle structure. The token code and null were carried over unchanged, as planned, so this is a replication of a method, not a better method. Signature whistles are 91% of the test set.

**Next test.** Do not rerun turning-point tokens on raw tracker output. Either clean the tracker contours first with a rule fixed on train (drop isolated jumps, require continuity) and check that their roughness matches the null before scoring, or move to a shape-based part definition and held-out log-likelihood across sessions, as the round-one next step proposed.
