---
id: T04
title: Contour parts, are whistles built from reusable pieces?
needs: A segmentation fixed in advance whose pieces recur across whistles and dolphins more than pieces cut from smooth random contours with the same frequency range and length.
---
# T04 · Contour parts

**Stage:** [PATTERN](../../README.md#what-can-one-dolphin-tell-another). **Status:** open.

## The question

Signature whistles often repeat a loop several times. Do whistles across dolphins and populations share a small set of parts, such as rises, falls and loops, that recombine?

## Data

DCLDE 2011 contours from wild bottlenose and common dolphins ([S02](../../SOURCES.md#s02)) and OpenWhistle contours once extracted ([S01](../../SOURCES.md#s01)). [contour_summary.py](../../experiments/contour_summary.py) gives the first counts.

## A test that could fail

- **Segmentation:** cut at inflection points with a deadband fixed before scoring (the summary script uses 200 Hz at 10 ms; record any change).
- **Comparison:** synthetic contours from a smooth random process with the same duration, range and slope statistics. Real whistles must reuse parts more than these, or the "parts" are just what cutting any curve produces.
- **Would count against:** part reuse in real whistles is within the range of the synthetic ones.
