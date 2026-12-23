# H28 · Does the order of whistle types help predict the next label?

[T02](../theories/current/whistle-replies.md), 2026-12-23. Exploratory
reanalysis. Before this plan I read H5, H6 (including its test pair table),
H9–10, H14, H16–17, H21, H24 and H26 results and the [S01](../SOURCES.md#s01)
paper. No H28 outcomes inspected. The earlier window and recordings have
already been used. No independent replication is claimed.

## First audit the target

[Mustun et al., Figs. 1B and 5B](https://sumbre-lab.github.io/assets/papers/openwhistle-paper.pdf?v=20261113#page=15)
identify Dana and Shy as past individuals. Reproduce H6's seven-type,
2 s, train-fit, test-only score (including overlaps) unchanged. Partition
its total bits into pairs touching either past name, Nana–Yosefa in either
order (H9 confusion), and all others. Also show the latter without overlaps.
This attributes a known score, without refitting it or interpreting any
label as the caller. Verify independently from the source.

## New prediction

At signature A's offset, condition on the adjacent next labeled signature
being a different type starting 0 to 2 s later and both types belonging to
Luna, Nana, Neo, Nikita or Yosefa. Forecast which of the four alternatives B
occurs. Use the original seven-type onset order within session, ties by offset
then export row. Never join across a removed signature. Ignore non-signatures
as in H6. Abstain outside these conditions. This is a conditional distribution,
not a forecast that an event occurs. Missing labels cannot establish silence,
a listener, or who produced a sound.

Hypothesis: ordered associations improve prediction beyond stable undirected
pair preferences and each candidate's own recent activity. Shared activity or
an animal alternating between its own and another signature could produce
strong pair preferences without any directional benefit.

* Use S01 unbalanced classification revision 1026daf811, as in H6.
  Fit only on published train, excluding the entire calendar date being
  scored. Pool validation and test for the primary estimate, also show each.
  No tuning. Reset history at each session.
* Conditional softmax H uses candidate intercepts and shared coefficients on
  log(1 + count) of completed B labels so far this session, in the past 60 s
  and 10 s (by offset), and exp(−seconds since last completed B / 2), zero
  if unseen. Only offsets through A's end are available. S adds one intercept
  per unordered pair. D adds a signed contrast per pair (+1 alphabetical
  forward, −1 reverse). Minimize summed natural log loss plus twice the
  sum of squares of all coefficients for each model. Thus extra direction
  must help beyond candidate popularity and the symmetric association.
* Primary score is mean log2 P_D(B)/P_S(B) per opportunity. Also report
  S over H, top choices and misses, session and day counts, leave-one-day
  range and largest session deletion. Resample active calendar days 10,000
  times (seed 28) for percentile 95% intervals on frozen predictions.
* Control for order by scoring the forward fits on time-reflected intervals
  [−end, −start] with history rebuilt. Compare forward minus reverse gain on
  identical edges that remain adjacent under reversal. Separately refit
  merging Nana and Yosefa into one type throughout, dropping newly formed
  self pairs. Show forward gain by year as a recording-condition check.
  Metadata alone cannot control for noise, distance or selective annotation.
* Require at least +0.05 bits per edge (~3.5% geometric probability gain),
  lower bound above zero, positive after each day deletion, positive with
  pooling and positive paired forward minus reverse with lower bound above
  zero for support. Fail the practical prediction if the primary upper bound
  is below +0.05, otherwise inconclusive if any guard fails. No REPLY check.
* Run `python3 -I experiments/h28_whistle_order.py "$D/S01/classification-unbalanced"`
  on the pinned export. Recount edges separately and verify log scores.
  The next test requires continuous, independently attributed recordings.
