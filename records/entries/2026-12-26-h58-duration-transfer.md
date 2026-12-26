---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 56
question: Does H32's frozen duration exposure predict any-whistle onset 0.5-2.0 s later in wild S02 contours (outcome relabeled, no type labels in S02)?
result: Evaluation eligible 364 contours (6 files) but only 1 long (palmyra 1/197, socal 0/167) and 6 middle vs 357 short under frozen S01 cuts lo 0.7104/hi 0.9451 s; abstention triggered. Single long contour followed by onset (within-file RD +0.1224 on 1 file, permutation p=0.8960; pooled short 314/357=88.0%). Exploratory S02-relative terciles RD +0.0427, no verdict.
verdict: inconclusive
sources: S01, S02
source_use: S01 OpenWhistle classification-unbalanced labels.csv only (revision 1026daf811, SHA-256 verified) to freeze overall duration tercile cuts on H32-eligible train; S02 DCLDE 2011 bottlenose .ann contours (2011 annotations, manifest-2011.csv sha256 0cc292fa..., 17/17 verified) downloaded outside repo via fetch_dclde.py, development for pipeline counts only, evaluation scored once; no files redistributed.
discovery_change: No discovery changed.
next: Duration rule designed on S02 development contours at relative scale (harmonic/fragment merging) frozen before evaluation, or H32 exposure on localized continuous audio (H49).
---
Plan: experiments/h58-duration-transfer-plan.md, committed locally before S02 download. Pushed commits: plan `b670978`, script+result `b2a6162`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Script experiments/h58_duration_transfer.py ends `plan verdict: inconclusive`. Recount PASS; deterministic apart from runtime and a disclosed leave-one-file-out label fix between runs. Scale mismatch is the finding: S02 traced contours (median 0.140 s) vs S01 signature boxes.
