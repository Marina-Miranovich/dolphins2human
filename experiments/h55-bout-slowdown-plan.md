# H55 plan (T02): bout slowdown forecasts bout ending

Date: 2026-12-26. Status: preregistered locally before scoring; no H55
outcome contrast has been inspected. Design follows the H55 section of
the whales-transfer packet (prepared 2026-12-25, before scoring):
the bout-level analogue of whales2human's click-slowdown ending
forecast. Nearest prior work: H15 (within-whistle ending, supported),
H3/H3o (bout repetition resemblance), H26 (repetition -> other type),
H33 (bout opening -> other type), H51 (doublet -> other type). None
forecasts same-type bout continuation/termination.

## Question and prediction

Feature: slowdown of a same-type bout at whistle A. Prediction moment:
A offset. Caller: the labeled signature type of A (labels are types on
one hydrophone, not verified individual callers; no listener is
claimed — this forecasts the caller's own bout, not a reply).
Predicted outcome: the bout effectively ends — at most 2 further
same-type onsets in (A offset, A offset + 120 s].

Directional prediction: A whose last inter-onset interval is long
relative to the bout's earlier intervals (slowdown) is followed by
bout ending more often than A whose last interval is short (speeding
up), adjusted risk difference (RD) >= +0.03, beyond bout length so
far, mean interval, A type/duration/SNR, session progress and
other-type activity.

Strongest competing explanations: (1) elapsed bout length alone —
long bouts end soon regardless of pacing (counting rival, as in
whales W01); (2) session ending / annotation coverage ending — all
types stop, not just A's type; (3) regression to the mean in
intervals; (4) selective annotation in dense stretches manufacturing
or erasing bout members.

## Eligibility and exposure (frozen)

- Data: S01 OpenWhistle classification-unbalanced `labels.csv` only
  (revision 1026daf811, CC BY 4.0, SHA-256 verified in script), read
  outside the repository. Signature types only (SW_Dana, SW_Luna,
  SW_Nana, SW_Neo, SW_Nikita, SW_Shy, SW_Yosefa).
- A bout is a maximal run of same-type onsets in one session with
  consecutive inter-onset intervals <= 60 s. A is eligible if it is at
  least the 4th onset of its bout (>= 3 prior same-type onsets, all
  bout intervals <= 60 s) and at least 120 s of recording remains
  after A offset (offset + 120 <= recording_duration).
- Slowdown ratio = last interval (previous same-type onset to A) /
  median of the earlier bout intervals (all bout intervals before the
  last; at least 2 by eligibility).
- Exposed: ratio > train upper tercile. Comparison: ratio <= train
  lower tercile. Middle tercile is the dose band. Cuts frozen on
  train eligible A only.
- Outcome: <= 2 further same-type onsets in (offset, offset + 120 s].
- Unit of comparison: one eligible A. Overlapping A from one bout are
  not independent; uncertainty is session- (and day-) clustered.

## Baseline, score, split

- Published splits: train fits tercile cuts and baseline only;
  validation + test pooled, scored once.
- Baseline: ridge logistic (lambda 1.0, standardized numerics) fit on
  train eligible A, features: A type (one-hot), bout length so far
  (onsets incl. A), mean bout interval, A duration, SNR, session
  progress (onset / recording_duration), other-type signature onset
  rate in prior 60 s. No slowdown feature.
- Primary score: within session x A-type strata containing both arms,
  harmonic-weighted difference of mean outcome residuals
  (outcome - baseline prediction), exposed minus comparison.
  Session-cluster bootstrap 95% CI (10,000 reps, seed 20261226),
  day-cluster CI likewise, within-stratum permutation p (20,000).
- Abstain (inconclusive) if primary strata have < 30 sessions,
  < 100 exposed, < 100 comparison, or < 20 outcomes.
- Supported: RD >= +0.03, session CI > 0, dose residuals monotone
  across terciles (comparison <= middle <= exposed), controls pass.
  Failed: RD <= 0 with session CI upper < +0.03. Otherwise
  inconclusive. No progress-bar change either way (timing/continuation
  alone passes no Reply-or-later check).

## Controls (veto power)

1. Elapsed-length baseline: baseline refit with bout length so far
   (+ A type) only; slowdown RD over that baseline must also be
   >= +0.03 for support (counting rival).
2. Placebo type: slowdown ratio of a different type's bout in the same
   session (other type with an eligible bout whose latest onset is
   before A onset, chosen by latest such onset; same tercile cuts)
   must not predict A's bout ending (RD < primary and < +0.03).
3. Time-reversed intervals: reversed ratio = median earlier / last
   (speedup relabeled), arms by its train terciles; must not predict
   ending (RD < +0.03).
4. Any-type continuation: outcome recomputed as <= 2 further
   signature onsets of any type in 120 s; if any-type RD >= same-type
   RD, session/annotation ending cannot be separated and support is
   withheld.
5. Dose, continuous slope (per doubling of ratio), validation vs test,
   leave-one-session/day/type-out, equal-session/equal-day RDs,
   counterexample strata, planted +0.03 calibration.
6. Independent plain-loop recount of eligibility, exposure arms and
   outcome for held-out A, scanning all same-session boxes.

## Data already looked at

S01 labels have been used for H1-H54 questions; no H55 exposure-outcome
contrast, bout-ending rate by slowdown, or tercile outcome has been
inspected. The packet design (2026-12-25) fixed this test before
scoring. Splits are reused across questions, so a supported result is
a held-out-session result within S01, not biological replication.

## Reproduction

```sh
python3 -I experiments/h55_bout_slowdown.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas. Ends with `plan verdict: supported|failed|inconclusive`.
