# H1 plan: whistles reuse contour parts more than smooth random curves (T04)

Written 2026-12-21 before any part statistics were computed. Data already looked at: the per-group medians that `contour_summary.py` prints (duration, low and high frequency, inflection count). Nothing about part shapes or sequences has been seen.

**Hypothesis.** Wild bottlenose whistles are assembled from a small set of recurring parts. Cut at turning points, real whistles reuse a small set of part shapes, and the order of parts inside a whistle is more predictable, than in smooth random contours with the same duration, frequency range and slope statistics.

- **Data:** DCLDE 2011 bottlenose contours (S02), 2011 annotations. Choose every setting on `development/bottlenose`. Score once on `evaluation/` (Palmyra and SoCal separately).
- **Unit:** one contour (whistle). Parts are nested in whistles; whistles are nested in files. Report counts at all three levels.
- **Feature:** resample each contour at 10 ms. Cut at turning points with a 200 Hz deadband (the summary script's setting). Each part becomes a token: direction (rise, fall, flat), duration bin and frequency-span bin, with bin edges fixed as development-set terciles.
- **Scores:** (1) share of all parts covered by the 10 most common tokens; (2) conditional entropy of the next token given the previous token within a whistle (whistles with 2 or more parts).
- **Comparison:** for each real whistle, a synthetic contour from a smooth random process matched on duration, start and end frequency, frequency range and mean absolute slope. 20 synthetic replicates of the whole set give a null range.
- **Supported if:** on the evaluation set, in both sites, real whistles beat all 20 replicates on both scores (higher top-10 coverage and lower conditional entropy), and the result holds when each file is left out in turn.
- **Refuted if:** real values sit inside the synthetic range on either score at either site.
- **Abstain:** contours shorter than 50 ms or with fewer than 5 resampled points.
- **Strongest rival:** cutting any smooth curve at turning points produces a few generic shapes, so apparent reuse is a property of the cutting rule. The matched synthetic contours test exactly this. A second rival is annotator style: annotators may trace contours with a habitual smoothness. Report whether the synthetic smoothness matches the real one.
