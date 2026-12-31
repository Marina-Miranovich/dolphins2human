# T02 · H49 redesign, calibration plan

2026-12-26. Independent synthetic study inspired by @Marina-Miranovich's
[H49 proposal](https://github.com/kirylsol/dolphins2human/pull/46) at
`01e9e51` and [its review](https://github.com/kirylsol/dolphins2human/pull/46#issuecomment-8104240283).
Already seen are H16, H21, H24, H28–30, the later T02 summaries, H49's
reported power and the archival timing audit. No identified-receiver
outcomes or synthetic scores have been examined for this study.
No downloaded data or new animal interaction.

**Question.** At 35 independent dates with 20 candidate calls each,
does a true +5 percentage point increase in a known receiver's onset
risk yield 80% support under the redesigned rule? I expect it to fall
short. Compare 140 and 280 days as sensitivity analyses, with no
recruitment recommendation unless the rule is calibrated. Keep the
original +5 point threshold. Reject the claim of 80% power if the
upper 95% Monte Carlo bound is below 80%.

**Prediction.** At an identified sender's whistle onset, select its
nearest independently identified present partner on a preassigned roster.
Score any new partner onset before the sender finishes (overlap), and
separately in (0.5, 2] seconds after offset (delayed). The first is a
time-at-risk comparison, using the observed duration only to end follow-up.
The second starts a new clock at offset. Compare with an equal-duration
shifted anchor matched on prior activity for that receiver on that date.
Shared activity could raise both even without a reply. Pre-anchor
differences and a later placebo each have a 2 point absolute limit.
Include both directions, grouping them within the same pair. A genuine
reciprocal signal must be allowed.

**Scoring.** Use paired differences in detected onset risk. Either
endpoint can pass. Require a positive simultaneous lower bound
(Bonferroni across the two two-sided comparisons, crossed date and
pair variance), estimate ≥5 points, sign stable omitting each date or
pair, both placebo checks, and positive excess even discounting onsets
that follow a competing caller. Keep the matched control unchanged in
this last check. Report significant results separately. Abstain for
insufficient coverage, inadequate detection or unstable evidence. For
future observations, hold out whole later days after validating detection
on development days. No detector fitting or real data in this simulation.

**Stress tests.** Use 2,000 independent worlds per scenario and design
size. Reuse the same ten distinct disjoint pairs each day with both
directions represented. Include date and pair heterogeneity, attrition,
unmatched anchors and imperfect detection. Compare a null, isolated
overlap and delayed effects at +5 and +8 points, reciprocal effects,
persistent activity confounding visible in placebo windows, and a
short common shock invisible there. Report false support, Monte Carlo
uncertainty and opportunity counts. An acute shared shock producing
the same observed distribution should defeat any causal interpretation.
Check key counts independently against a slow implementation on a
fixed subset. Use fixed seeds, no search over cutoffs or splits.

## Exploratory diagnostic after the first simulation

The two-way score sum deliberately counts independent noise twice.
After seeing the simulation, isolate the probability of reaching five
points with the estimate alone, dropping *all* other gates. This gives
an upper bound on passing any method with the same estimator and bar in
these same worlds. Retain the calibrated decision and report both.

## Reconciliation with merged H49, 2026-12-31

**Exploratory sensitivity check.** The first plan referred to H49 at
`01e9e51`. The [merged design](h49-identified-receiver-plan.md) keeps
a five-point true increase but now requires a three-point estimate.
We saw both the original two-window results and the revised one-window
summary before this addition.

Keep the original five-point run. Repeat all 30 cells with the same
seeds, worlds and checks, changing only the minimum estimate to three
points. Compare either-window support at 35 dates for the isolated
five-point overlap and delayed effects, with Wilson 95% Monte Carlo
intervals. Expect more passes but an upper bound below 80% for each.
Report null, ideal and acute-shock results and larger designs too.
Check that lowering this one cutoff never loses a previous pass.
The two-window model remains different from the single-window H49
power calculation. This comparison cannot revise its sample target.
