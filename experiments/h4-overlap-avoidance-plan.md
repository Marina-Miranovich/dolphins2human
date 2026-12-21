# H4 plan: wild bottlenose whistles avoid overlapping each other (NEW, precursor to T02)

Written 2026-12-21 before any timing statistic was computed. Data already looked at: per-group medians from `contour_summary.py`.

**Hypothesis.** Dolphins in a group take turns: a whistle rarely starts while another whistle is still sounding, less often than chance timing at the same local rate would give. A strong rival is annotation: crossing or overlapping contours are harder to trace, so annotators may miss overlapped whistles. A second rival is harmonics or split fragments traced as separate contours.

- **Data:** DCLDE 2011 bottlenose contours (S02). Choose settings on `development/bottlenose`, score once on `evaluation/`. Repeat with the 2025 revised annotations where the same file exists (development only; the 2025 set holds 10 bottlenose development files), to see whether re-annotation changes the overlap rate.
- **Clean-up fixed in advance:** merge contours whose time spans overlap and whose frequency ratio stays within 2 ± 0.1 or 3 ± 0.15 for most of the overlap (harmonics), keeping the fundamental. Merge contours separated by less than 30 ms whose end and start frequencies are within 1 kHz (fragments).
- **Unit:** a whistle onset. Statistic: share of onsets that fall inside another whistle's time span. Files are the unit of uncertainty.
- **Null:** jitter every onset uniformly within ±5 s (keep each duration and the file's bounds), 1,000 replicates per file. Also a ±2 s and ±20 s jitter as sensitivity.
- **Supported if:** on evaluation, the pooled observed share is below the 2.5th percentile of the pooled null, and the observed share is below the null median in at least two-thirds of files with 50 or more whistles.
- **Refuted if:** the observed share is at or above the null median pooled across evaluation files.
- **Annotation check:** compare overlap rates in high-density stretches (top quarter of local whistle rate) with low-density stretches. If avoidance appears only where tracing is hardest, call the result inconclusive.
- **Limit stated up front:** one hydrophone hears many dolphins and possibly more than one group; without caller labels this cannot say who avoided whom, and a timing pattern alone passes no check from the reply stage on.
