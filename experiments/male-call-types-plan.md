# Does the kind of male signal predict the female response?

Exploratory follow-up to [T-63](../theories/current/two-second-turns.md).
No independent day with call categories was found in the Sarasota data.
Freeze the following comparisons before joining categories to outcomes.
No tuning, fitted model, random split or population inference.

## Primary · Sarasota calls and the next two seconds

Use [Casoli et al.](https://doi.org/10.1007/s00265-022-03154-0)
Fig. 3 (S16) and [S15](../SOURCES.md#s15), encounter 2 alone.
T-62 and T-63 already used the movement outcomes. We saw the published
same-time results, figure, call mix, time axis and coverage. The authors
reported a negative quack coefficient for same-interval pointing change.
We predict **fewer next-interval turns after quacks**. This extrapolation
to a later interval is ours.

- Extract plotted male-group marks by row (burst, quack, indeterminate,
  whistle, click series). Round vector centres to the nearest tenth of a
  second. Allow the workbook's two-second grid to use the plotted time
  as the start or centre. Keep a bin only if all five presence flags
  agree for every tick offset from −1 to +10 inclusive before integer
  division by 20. This includes both edge conventions at zero.
- At the end of each interval except the last, compare **quack alone**
  with **one or more named types without quack**. Exclude ambiguous bins,
  indeterminate marks, mixed quack bins and unmarked bins. Unknown
  coverage never implies silence. Report separate counts by combination
  and repeat with burst alone as comparator. Check offsets 0 and +10
  separately without the stability filter and with a full intervening
  interval on the stable grid. No switching among these analyses.
- A turn means ≥30° absolute change in body pointing angle in the next
  bin. Compare moments with the same current turn status. Use every
  cross-category pair in each stratum and count wins (only the other
  turns), losses (only quack turns) and ties. Score (wins − losses) / all
  matched pairs, a weighted difference in turn rates. A current-status-only
  rule ties each pair. These reused pairs are not independent observations.
  Report counts, unadjusted rates and a descriptive activity check (mean
  next VeDBA minus current VeDBA by group).
- Rotate the entire stable label sequence across the 103 predictor slots
  against fixed motion. Count equally good or better scores including the
  original. Require ≥5 distinct eligible intervals per arm with matches,
  a ≥10 percentage point advantage, top 5% of scorable rotations and
  positive scores on both edge conventions and the gap check for a lead.
  A nonpositive primary score with adequate coverage misses the prediction.
  Otherwise inconclusive. One encounter cannot validate a forecast. Call
  bouts, posture, shared events, sound quality and uncertain filtering
  remain rivals. No individual caller or direction toward a male is known.

## Separate timing check · Shark Bay

[Sørensen, 2023](https://research-information.bris.ac.uk/en/studentTheses/social-complexity-and-communication-in-bottlenose-dolphins/)
Table 5.8.1 (S17). We know the thesis conclusion, design, group counts
and caller codes. The search agent inspected the table. This is a different
species and contrast, not a replication. Compare the same two males' pops
played synchronously vs asynchronously to the same female or female group.
Exclude male-coded and mixed groups. Require complete matched stimulus
pairs. At playback onset predict more avoidance for synchrony. Use signed
approach distance from response to return to baseline per the authors.
Negative means away. Report mean T minus C in metres, signs, zero ties,
leave-one-pair-out range, individual-only sensitivity and all paired sign
flips (two-sided absolute mean, ties included). Counterbalancing does not
establish randomization. Order, group composition and context may matter.
Five pairs cannot meet a two-sided 5% rule. Report descriptive results only.

Verify both calculations separately. Run with Python 3.13, pypdf 7.4.2,
NumPy 2.2.6 and openpyxl 3.1.5 on the source PDFs and S15 workbook.
A stronger test needs verified callers and continuous behavior from
multiple receivers and untouched days.
