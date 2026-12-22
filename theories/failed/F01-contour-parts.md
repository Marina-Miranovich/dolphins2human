# F01 · Turning-point parts are not reused more than in smooth random contours

From track [T04 · Contour parts](../current/contour-parts.md). Tested 2026-12-21 on DCLDE 2011 bottlenose contours ([S02](../../SOURCES.md#s02)).

## Plan

Written before scoring: [h1-contour-parts-plan.md](../../experiments/h1-contour-parts-plan.md). Resample each contour at 10 ms, cut at turning points with a 200 Hz deadband, code each part by direction, duration tercile and span tercile (edges from development parts). Scores: share of parts covered by the 10 most common tokens, and conditional entropy of the next token given the previous one inside a whistle. Null: 20 replicates of a smooth random contour per real whistle, matched on duration, start and end frequency, range and mean absolute slope. Supported if real beats all 20 replicates on both scores at both evaluation sites and with each file left out. Refuted if real sits inside the null range on either score at either site.

## Score

Evaluation, scored once (3,097 whistles, 4,538 parts, 6 files; 878 contours abstained):

| Site | Top-10 coverage, real | Null range | Next-token entropy (bits), real | Null range |
| --- | ---: | --- | ---: | --- |
| Palmyra | 0.821 | 0.802 to 0.816 | 2.522 | 2.467 to 2.533 (inside) |
| SoCal | 0.779 | 0.762 to 0.778 | 2.299 | 2.352 to 2.448 |

Palmyra's entropy is inside the null range, so the prediction fails. Coverage margins are 0.005 and 0.001. SoCal's win on both scores comes from one file (`CC0808-TA12-080820-154920`); without it SoCal is inside the null on coverage and worse than the null on entropy. The largest SoCal file (`CC0704-TA15-070406-140350`) is worse than the null on both scores.

## Comparison and caveats

The null's turn counts are close to real (mean turns 0.63 to 0.68 vs 0.58 at Palmyra, 0.38 to 0.42 vs 0.33 at SoCal), its fine-scale roughness is not (it is rougher than most real files, smoother than the development SoCal traces). The null has more bigrams than the real set, a bias that favours the hypothesis. Full tables, per-file and leave-one-file-out results: [T04 result](../current/contour-parts.md#result-2026-12-21) and `python3 -I experiments/h1_contour_parts.py "$D/S02"`.

## What this does not rule out

Finer part codes, parts defined by shape rather than turning points, or reuse across dolphins once repeated renditions of one whistle type are collapsed. Do not rerun this exact test expecting a different answer; change the segmentation or the unit and say so in a new plan.

## OpenWhistle rerun 2026-12-22

The same segmentation, token code and null were rerun unchanged on OpenWhistle f0 tracks ([S01](../../SOURCES.md#s01)), plan [h1o-contour-parts-openwhistle-plan.md](../../experiments/h1o-contour-parts-openwhistle-plan.md). On the published test split (1,221 whistles, 4,966 parts, 62 sessions) real whistles fall on the wrong side of the null on both scores: top-10 coverage 0.765 vs 0.917 to 0.932, next-token entropy 2.632 vs 2.183 to 2.237 bits, in every leave-one-session-out fold and in both secondaries (non-signature whistles, and entropy within signature types). The tracker contours are much rougher than the null (median absolute second difference 60 vs 34 to 37 Hz), so the rerun mostly shows that this token code reads tracker jitter as parts. It strengthens this failure for raw tracker contours rather than reproducing the DCLDE pattern. Details: [T04 replication](../current/contour-parts.md#replication-on-openwhistle-2026-12-22).
