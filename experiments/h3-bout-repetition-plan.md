# H3 plan: wild bottlenose whistles repeat in bouts (NEW)

Written 2026-12-21 before any whistle-to-whistle similarity was computed. Data already looked at: per-group medians from `contour_summary.py`.

**Hypothesis.** Signature whistles are produced in bouts of near-identical repeats. If wild bottlenose groups do the same, a whistle should resemble whistles that follow it within a few seconds more than whistles from the same recording minutes away. A rival says that slow change (who is near the hydrophone, noise, the group's mix) makes nearby whistles similar without any repetition.

- **Data:** DCLDE 2011 bottlenose contours (S02), 2011 annotations. Fix the method on `development/bottlenose`. Score once on `evaluation/` (both sites). Repeat on common dolphins as a comparison species, reported separately.
- **Unit:** a pair of whistles in the same file. The test statistic is per file; files are the unit of uncertainty.
- **Similarity:** each contour resampled to 30 points over its duration, as log-frequency; shape distance = DTW distance after subtracting each contour's mean (pitch-free); also report a distance that keeps absolute pitch. Add the log duration ratio as a second term with weight fixed on development.
- **Near pairs:** the next whistle that starts 0.1 to 10 s after a whistle ends (excludes fragments of the same whistle). **Far pairs:** for the same whistle, a whistle starting 60 to 300 s later in the same file.
- **Within-file null:** circularly shift the sequence of contour shapes against the sequence of start times by a random offset of at least 60 s, 1,000 times, and recompute the near-minus-far difference.
- **Supported if:** near pairs are closer than far pairs in at least 70 percent of evaluation files with 50 or more whistles, the pooled file-level median difference has a bootstrap interval that excludes zero, and the observed difference is beyond the 97.5th percentile of the shift null pooled across files.
- **Refuted if:** near and far pairs are equally similar (interval includes zero) on evaluation.
- **Abstain:** files with fewer than 50 whistles or less than 10 minutes of span; contours shorter than 50 ms.
- **Also report:** the share of near pairs that are near-identical (distance below the 5th percentile of far pairs), as a count of candidate repeats, and two counterexample files.
