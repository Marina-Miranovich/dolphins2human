# H9 plan (NEW): what each signature whistle looks like, read by eye

Written 2026-12-22, round three ("read the data directly, no trained models"), before any spectrogram of this round was drawn or looked at.

Data already looked at before this plan: everything rounds one and two used from S01 OpenWhistle classification, revision 1026daf811 (labels.csv timing and counts, the dataset's own f0 tracks summarised by scripts, scores from H1o, H5 to H8). No spectrogram image of any clip has been looked at by eye in this repository. This round does not use `f0.csv`, because its pitch tracker and its jitter (H1o) are not ours to inspect; contours here come from our own spectrograms.

**Method rule for the round.** No classifier, embedding, clustering model or trained pitch tracker. Allowed: short-time Fourier spectrograms, a spectral-peak contour with a continuity rule, plots, counts, hand-coded categories written to a CSV, and simple statistics against shuffles.

**Hypothesis.** Each of the six common signature types (Dana, Luna, Nana, Neo, Nikita, Yosefa) has one core shape that a person can recognise by eye in most renditions, and most of the variation between renditions of a type is in how many times the core loop is repeated, how long it is held and where its pitch sits, not in the shape of the loop itself (the multi-loop pattern described for wild bottlenose signatures, S04). Shy is described if it has enough clips.

**Rival.** A label covers several different shapes (the label is a coarse category, or the dataset's `whistle_type` subtypes are really different whistles), or renditions vary in shape as much as in loop count.

- **Unit:** one labeled whistle clip; report counts per type and per session.
- **Sample:** from the unbalanced export, all splits, 30 clips per type drawn with a fixed seed (20261222), at most 3 per session, spread across the four months; Shy all clips up to 30.
- **Reading:** contact sheets of spectrograms (3 to 22 kHz, same scale for every panel). The reader writes one CSV row per clip before computing anything automatic: core shape seen (one short description fixed per type after looking at the first 10 clips of that type, then applied to the other 20), whether it matches the core (yes / partly / no / unreadable), loop count, and notes.
- **Automatic check of the reading:** from our own spectral-peak contour, duration, minimum and maximum frequency, and number of inflection points, compared within and between types.
- **Supported if:** in at least 5 of the 6 types, at least 80% of readable clips match the core shape (yes or partly), and in at least 3 types loop count takes at least two values each held by at least 10% of readable clips.
- **Refuted if:** in at least 3 types fewer than 60% of readable clips match one core shape.
- **Otherwise:** inconclusive.
- **Also reported, not in the verdict:** whether Neo and Dana, and Nana and Yosefa (the two pairs behind H6's reply gain), look alike by eye; which `whistle_type` subtypes look different from their type's core.
- **Limits stated up front:** one reader (an agent) fixes the core description, so this is exploratory; clips are cut exactly to the whistle; a label is a signature type, not a verified caller.
