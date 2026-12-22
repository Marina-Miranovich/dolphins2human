---
date: 2026-12-22
id: T04
owner: @kirylsol
pr: pending
question: Rerunning round one's turning-point part test unchanged on OpenWhistle f0 tracks, do whistles reuse part tokens more and order them more predictably than smooth random contours matched per whistle?
result: Test (1,221 whistles, 4,966 parts, 62 sessions; 32 of 1,253 clips abstained): top-10 coverage 0.765 vs 0.917 to 0.932 in 20 null replicates and next-token entropy 2.632 bits vs 2.183 to 2.237, both on the wrong side, in all 62 leave-one-session-out folds; non-signature whistles 0.811 vs 0.891 to 0.938 and 2.293 vs 1.887 to 2.137; signature entropy within type 2.111 vs 1.852 to 1.966
verdict: failed
sources: S01
source_use: S01 OpenWhistle unbalanced classification (revision 1026daf811, CC BY 4.0), labels.csv for split, session name and type and f0.csv tracks exported by experiments/openwhistle_export.py; frames with f0 confidence at least 0.1 resampled at 10 ms, train parts set token bin edges, test scored once; no files redistributed
discovery_change: No discovery changed.
next: Clean tracker contours with a rule fixed on train (drop isolated jumps, require continuity) and confirm their roughness matches the null before scoring, or switch to shape-based parts scored by held-out log-likelihood across sessions
---
Plan commit: `Plan: h1o-contour-parts-openwhistle (written before scoring)`. Script: `experiments/h1o_contour_parts_openwhistle.py`, which imports round one's token, scoring and null code unchanged. Verdict is `failed` rather than `reproduction`: round one failed with real values inside or barely past the null, here real is far on the wrong side on both scores. Open choices fixed before test was scored are printed by the script (including round one's rule that a wrong-side value counts against). The train split was run first as a generator check and showed the same pattern; nothing was changed after it. The tracker contours are rougher than the null (median absolute second difference 60 vs 34 to 37 Hz) and 28% of real parts are shorter than 40 ms vs 7 to 9% in the null, so the test mostly reads tracker jitter; see the T04 page.
