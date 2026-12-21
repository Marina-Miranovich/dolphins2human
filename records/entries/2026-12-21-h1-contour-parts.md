---
date: 2026-12-21
id: T04
owner: @kirylsol
pr: pending
question: Cut at turning points (10 ms, 200 Hz deadband), do wild bottlenose whistles reuse part tokens more and order them more predictably than smooth random contours matched per whistle on duration, start and end frequency, range and mean absolute slope?
result: Evaluation (3,097 whistles, 4,538 parts, 6 files): top-10 token coverage 0.821 at Palmyra vs 0.802 to 0.816 in 20 null replicates and 0.779 at SoCal vs 0.762 to 0.778; next-token entropy 2.522 bits at Palmyra, inside the null's 2.467 to 2.533, and 2.299 at SoCal vs 2.352 to 2.448, a SoCal win carried by one file that vanishes when it is left out
verdict: failed
sources: S02
source_use: S02 DCLDE 2011 bottlenose .ann contours (2011 annotations), 11 development files to set token bin edges and check the null generator and 6 evaluation files scored once, read with experiments/dclde_ann.py, resampled at 10 ms and cut into parts; no files redistributed
discovery_change: No discovery changed.
next: Collapse repeated renditions of one whistle type within each file, then test whether part tokens learned on some files predict parts in held-out files and sites better than the matched null by log-likelihood
---
Plan commit: `Plan: h1-contour-parts (written before scoring)`. Failed page: [F01](../../theories/failed/F01-contour-parts.md); full tables in [T04](../../theories/current/contour-parts.md#result-2026-12-21). Development scores were seen while checking the null generator; the generator was not changed after that. One rule was added before the evaluation run: a real value outside the null range on the wrong side also counts against the hypothesis (it did not change the verdict). The null turns slightly more often than real contours and its fine-scale roughness differs by file; see the T04 page.
