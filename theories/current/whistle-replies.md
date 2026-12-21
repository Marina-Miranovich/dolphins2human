---
id: T02
title: Whistle replies, does one dolphin's whistle predict the next dolphin to whistle?
needs: A reply forecast that beats each dolphin's own whistle rate and a within-session time-shift null, on sessions not used to choose the window.
---
# T02 · Whistle replies

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. This is the first listener question.

## The question

After dolphin A makes its signature whistle, is the next signature whistle within a short window more often from a particular dolphin B than you would expect from how often B whistles in that session anyway?

## Data

Labeled OpenWhistle whistles with their times within a session ([S01](../../SOURCES.md#s01)). Check first whether the exported metadata keeps session and onset times; if not, record that gap here.

## A test that could fail

- **Unit:** an opportunity is a signature whistle by A with complete annotation coverage for the following window.
- **Prediction:** for each A, name the most likely next caller and the lag, chosen on development sessions only.
- **Comparison:** (1) each dolphin's base rate in that same session, (2) shuffled caller labels within the session that keep the timing, (3) the whole sequence shifted against itself by a random offset.
- **Rival explanation:** two dolphins that whistle a lot at the same times of day will look like they reply to each other. The within-session nulls are there for this.
- **Coverage:** missing labels are not silence. Use only stretches where the annotators marked every whistle.
- **Would count against:** the forecast is no better than the base rate on held-out sessions.
