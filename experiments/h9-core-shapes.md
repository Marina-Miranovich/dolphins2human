# H9 core shapes, fixed by eye

Plan: [h9-signature-anatomy-plan.md](h9-signature-anatomy-plan.md). Reader: one agent (Claude), 2026-12-22. Data: OpenWhistle ([S01](../sources/S01-openwhistle.md)), CC BY 4.0.

For each type the reader looked at an unlabeled sheet of sample positions 1 to 10 (spectrograms only, 3 to 22 kHz, 0 to 2.1 s, each panel captioned with its position and duration and nothing else: no session, no subtype, no contour), wrote the description below, and only then opened the sheet of positions 11 to 30 and coded those 20 against it. Types were read in this order: Dana, Luna, Nana, Neo, Nikita, Yosefa, Shy. No automatic contour or feature was looked at until all 210 rows of [h9-reading.csv](h9-reading.csv) were written.

Codes: **yes** = the core shape is there, in order; **partly** = a recognisable piece of the core only (a fragment, or the core with one part missing or distorted); **no** = a traceable whistle that is not the core; **unreadable** = no contour can be traced. **Loop count** = how many times the core repeats inside one clip (left empty for no and unreadable).

| Type | Core shape (fixed after positions 1 to 10) |
| --- | --- |
| SW_Dana | One long, smooth downsweep from about 14 to 18 kHz down to 7 to 10 kHz, slightly concave, lasting most of a second. Often a short level or slightly humped top at the start, sometimes a fast rising onset before it. No upturn at the end. |
| SW_Luna | Three parts in order: a short steep up-stroke (about 7 to 12 kHz), a high arch (rises to 17 to 18 kHz and falls to about 14 to 15), then, after a break, a lower downsweep from about 11 kHz that ends in a steeper drop to 5 to 8 kHz. |
| SW_Nana | One long rising sweep from about 5 to 7 kHz up to 9 to 13 kHz that steepens toward the end (concave up). Some renditions end with a flat cap at 15 to 17 kHz and a sharp drop. |
| SW_Neo | A low arch near 10 to 11 kHz (often a quick rise into it) that falls slowly to about 9 kHz, then a step down to a short flat tone near 7 to 7.5 kHz. |
| SW_Nikita | Short (0.3 to 0.7 s): a high level or slightly humped tone at 16.5 to 18 kHz that bends into a steep downsweep ending between 6 and 13 kHz. |
| SW_Yosefa | One rising sweep from a low start (5 to 10 kHz), straight or concave up, with no cap or drop at the end. Slope varies from slow (about 3 kHz per second, often with a short flat start near 5 to 6 kHz) to fast (8 to 17 kHz in half a second). |
| SW_Shy | A rounded dome: rises from about 5 to 8 kHz to a rounded top at 10 to 13 kHz, then falls steeply at the end to 5 to 7 kHz. |

## Rules refined while coding positions 11 to 30 (stated, not hidden)

- **Luna.** While coding the B sheet the reader fixed where yes ends and partly begins: **yes** needs at least the high arch and the low downsweep in order (the up-stroke is often faint because the clip starts on it); one part alone is **partly**. Positions 1 to 10 were re-coded under this rule (4 and 8 had been borderline). The core description itself did not change.
- **Nikita loops.** The core description has no repeat in it; positions 12 and 23 show the high tone falling into a deep V and coming back up to the high tone again. A loop was then defined as one high top (15 kHz or more) separated from the next by a deep drop. A second top cut off by the clip end counts (positions 20 and 26).
- **Shy loops.** Same definition with "dome" for "high top". Position 13's second rise could be another dolphin's whistle; it is coded 2 with that note.
