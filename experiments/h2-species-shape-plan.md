# H2 plan: contour shape tells bottlenose from common dolphins beyond equipment (NEW)

Written 2026-12-21 before any classifier was trained. Data already looked at: per-group medians from `contour_summary.py` (common dolphins in development have a lower median high frequency, 13.7 kHz against 16.4 to 16.9 kHz for bottlenose).

**Hypothesis.** The shape of a whistle contour, with absolute pitch removed, carries a species signal that survives a change of recording deployment. A rival says that any species score comes from site and equipment, which also shift absolute frequency.

- **Data:** DCLDE 2011 contours (S02), 2011 annotations: bottlenose (both sites) and common dolphins (short- and long-beaked pooled as "common"). Train and choose on `development/`. Score once on `evaluation/`.
- **Unit:** one contour for scores; one file for uncertainty. Report per file.
- **Shape-only features:** duration, number of turns (200 Hz deadband at 10 ms), the contour resampled to 20 points after subtracting its own mean log-frequency and dividing by nothing else (relative pitch in semitones), its slope profile, and the share of rising time. No absolute frequency enters.
- **Comparison models:** (a) absolute frequency only (start, end, min, max, mean); (b) all features; (c) shape-only with species labels shuffled across development files (file-level shuffle) to show chance.
- **Same-equipment check:** the evaluation set holds bottlenose CC0808-TA12 and common CC0808-TA11 and CC0808-TA22 from one 2008 cruise, and CC0707-TA04 and CC0707-TA33 (common) beside CC0704-TA15 (bottlenose). Score the frozen shape-only model on the CC0808 files alone.
- **Score:** balanced accuracy and ROC AUC on evaluation contours, with a file-level bootstrap interval.
- **Supported if:** shape-only balanced accuracy on evaluation is at least 0.65 with the bootstrap interval above 0.5, and at least 0.60 on the CC0808 subset.
- **Refuted if:** shape-only balanced accuracy on evaluation is 0.55 or below, or the CC0808 subset is 0.55 or below while the absolute-frequency model stays high (equipment, not species).
- **Abstain:** contours shorter than 50 ms.
- **Limits stated up front:** species and deployment are still partly confounded; a group's whistle repertoire on one day is not independent across its contours.
