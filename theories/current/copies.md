---
id: T03
title: Copies, are non-signature whistles copies of another dolphin's signature?
needs: Contour similarity between each non-signature type and each signature type, compared with similarity between signature types, on whistles not used to define the types.
---
# T03 · Copies

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open.

Wild bottlenose dolphins sometimes copy another animal's signature whistle, which may work like calling it by name ([S04](../../SOURCES.md#s04)). OpenWhistle has three non-signature types (NSW_1 to NSW_3) beside seven signature types ([S01](../../SOURCES.md#s01)).

## The question

Is any non-signature type a close copy of one dolphin's signature, and if so, does it appear near that dolphin's own whistles more than chance?

## A test that could fail

- **Similarity:** extract a pitch contour per whistle, normalize duration, and compare with dynamic time warping. Fix the method on a development subset first.
- **Comparison:** the similarity distribution between different signature types, and between whistles of the same type.
- **Rival explanation:** the label definitions. If annotators defined NSW types partly by resemblance to a signature, similarity is built in. Check the OpenWhistle annotation notes before claiming anything.
- **Would count against:** no NSW type is closer to one signature than signature types are to each other.
