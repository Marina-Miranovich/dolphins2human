---
id: T05
title: From a lagoon to open water, do whistle tools transfer to wild recordings?
needs: A whistle detector or contour descriptor fixed on OpenWhistle that is scored once on DCLDE 2011 bottlenose recordings from two sites, with recall and precision against the DCLDE contours.
---
# T05 · From a lagoon to open water

**Stage:** [HEAR](../../README.md#what-can-one-dolphin-tell-another). **Status:** open.

## The question

A tool trained on one pod in Eilat ([S01](../../SOURCES.md#s01)) may only work there. Does it find and trace whistles in wild recordings from Palmyra Atoll and Southern California ([S02](../../SOURCES.md#s02))?

## Why it matters

Every later stage needs whistles found and traced in new recordings. A tool that only works in one place cannot test anything across populations.

## A test that could fail

- **Ground truth:** DCLDE 2011 contours. The development set holds 1,542 Palmyra and 1,666 Southern California bottlenose contours, and the evaluation set 2,170 and 1,805 (counted by contour_summary.py on 2026-12-21).
- **Score:** recall and precision of detected whistles, matched by time and frequency overlap; report by site and by file.
- **Rival explanation:** equipment. DCLDE warns that sites used different recorders. Compare sites only with that caveat, and never treat a site difference as a population difference without a same-equipment check.
- **Would count against:** recall on wild files below what a simple energy detector reaches.
