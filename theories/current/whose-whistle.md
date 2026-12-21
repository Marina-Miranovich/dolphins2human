---
id: T01
title: Whose whistle? Signature identity across sessions and years
needs: A whistle-type rule fixed on early sessions that holds on later sessions and a later year, beside a same-session baseline that shows how much of the score is recording conditions.
---
# T01 · Whose whistle?

**Stage:** [WHO](../../README.md#what-can-one-dolphin-tell-another). **Status:** open, nothing scored here yet.

Bottlenose dolphins each develop a **signature whistle**, a contour shape that works much like a name ([S04](../../SOURCES.md#s04)). OpenWhistle labels seven signature and three non-signature types for one pod of five ([S01](../../SOURCES.md#s01)).

## The question

Does a rule that tells the five Eilat dolphins apart from their whistles keep working on sessions recorded later, or is it partly learning the day, the noise or the hydrophone?

## Why the obvious result is not enough

OpenWhistle's splits already separate sessions, and published probes reach about 62 to 65 macro-F1. A session split still lets nearby days share weather, boats and equipment. A rule can also learn which dolphin tends to whistle on which days.

## A test that could fail

- **Unit:** one labeled whistle; report counts per session and per month too.
- **Prediction:** fix features and model on the earliest sessions, then score once on the latest month that has labels.
- **Comparison:** the same model scored on held-out whistles from the training sessions, and a model that sees only background noise from each clip (no whistle frames). If the noise-only model scores well above chance, recording conditions carry identity.
- **Would count against:** the later-month score falls to the noise-only score, or one session drives most of the hits.
- **Abstain:** clips with two overlapping whistles.

Start with [openwhistle_baseline.py](../../experiments/openwhistle_baseline.py) and record its score as the floor.
