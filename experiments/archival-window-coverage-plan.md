# T02 · Which recorded onsets can the proposed reply window count?

Exploratory measurement audit, 2026-12-26. Already seen are the published
Terada et al. results (24/48 overlaps, trial 1 selected), the data headers
and sample rows, H16, H24, H29, H31–H58 and the H49 proposal in #46.
There is no untouched split. No new playback or contact with animals.

Use the three Q1 CSVs from [Terada et al.](https://doi.org/10.6084/m9.figshare.32112508.v1).
Check counts and exposure minutes by trial in Q1-1. For trial 1 only,
reconstruct 54 five-stimulus blocks in Q1-2 from row order, ending 5 s
after the last stimulus ends. Verify consecutive groups, unambiguous
window membership and the published overlap count. Stop and report any
mismatch before interpreting results.

At each recorded playback offset, H49 would search (0.5, 2] seconds
later. I expect fewer than half of the archived whistle onsets to be in
the union of these windows. Count each whistle once, even if it also
overlaps a later playback. Cross-tabulate onsets during a stimulus
versus inside any delayed window. Also show the most recent stimulus
only and how many onsets begin less than 400 ms after a stimulus starts.
Recount using an independent direct interval scan. Report by session
(18 consecutive blocks), leave one session out, and list missed row IDs.

A regular stimulus schedule could explain much of the coverage. Compare
observed counts to exact expected counts under uniform onset times in
each occupied block, preserving its count. As a sensitivity check rotate
all onsets within a block together to preserve their circular spacing.
No decision based on a p-value. Three sessions in a selected trial
cannot establish population uncertainty. Missing receiver IDs, spontaneous
whistles and adjacent stimuli preclude estimating true reply recall,
assigning a listener or testing H49 itself. No progress change.
