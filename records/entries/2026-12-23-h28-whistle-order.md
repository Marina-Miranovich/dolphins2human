---
date: 2026-12-23
id: T02
owner: @kirylsol
pr: pending
question: Does whistle order improve next-label prediction beyond each candidate's recent activity and unordered pair preferences (H28)?
result: 71/111 correct with direction vs 73/111 without, −0.00034 bits per pair (95% day interval −0.03455 to +0.03703, 40 days). H6's 39/117 pairs touching the absent Dana or Shy contributed +24.65 of +32.71 total bits.
verdict: failed
sources: S01
source_use: S01 Mustun et al., OpenWhistle Figures 1B and 5B for group membership and unbalanced classification revision 1026daf811 for labels, session times and splits. Reproduced H6 and refit conditional models excluding each scoring date. No data redistributed.
discovery_change: Qualified the README's signature and reply findings. Seven types cannot identify seven callers. No progress check changed.
next: Compare type switches and independently localized caller switches in continuous overlap-capable recordings.
---
Plan 312a39c. Exploratory reanalysis of previously scored sessions. See
[H28](../../theories/failed/F28-whistle-order.md) for exclusions, controls
and independent verification.
