# Can sound improve forecasts of relative position?

Exploratory. We screened published studies, headers, sample rows,
coverage and joins. We know the reported concurrent noise effects and
pop association, the overall published change counts, and the selected
localizations. Freeze these lagged comparisons before fitting. No tuning.
The two questions below probe the same prediction in different settings.
They have different outcomes and time units and will never be pooled.

## Primary · Identified animals in a synchronized task (S18)

[Sørensen et al., Dryad v7](https://doi.org/10.5061/dryad.g1jwstqv3).
Join the video behavior row to each animal's tag click percentage by
day, session, trial and noise treatment. Require both Reese and Delta,
unique rows and valid measurements. Whistle IDs lack a verified
within-session trial crosswalk. Do not infer missing whistles or use them.

At the end of trial k, predict whether the pair swims within one body
length with matching orientation during trial k+1. Require consecutive
trial numbers, same session, day and noise treatment (179 expected).
Hold out whole days. The baseline uses current co-swimming, trial number
and assigned treatment (five indicators). Add both dolphins' current
click percentages. Compare separately with adding their mean only.
Exclude measured whole-trial noise energy and success. Check concurrent
classification of all 200 trials with and without clicks using just
treatment and trial number as baseline. It cannot establish sequence.
Shared noise, trial order, unobserved release delays and task strategy
could explain a pattern. No claim of deliberate signaling or sex transfer.

## Complementary · Wild Shark Bay follows (S19)

[King et al. (2019)](https://doi.org/10.1007/s10071-019-01290-1).
Join supplements 2 and 3 on follow and observation number. Require
agreement on group size, pop count, pop rate and whistle rate. The
isolated localized examples give no individual IDs for the full series.
Treat consecutive IDs within a follow as adjacent five-minute records
(142 pairs expected). No bridging gaps. Actual timestamps are missing,
so this is conditional on the ordering assumption. Hold out each follow
in turn. Dates, repeated animals and alliances cannot be separated.

Predict a change of nearest male to the female in the next record,
including a male joining the current guard. Baseline uses current change
flag, group size, activity and spread (one indicator per category,
including very tight and missing separately) and whistle rate. Add
current pop rate. Repeat for complete switches with the conservative
flag as both current indicator and target. Neither result can identify
who moved. Common social activity and ongoing bouts are rivals.

## Scoring both

Use T-63 logistic regression (training-only scaling, summed log loss
plus twice squared slope norm, free intercept). Compare with the training
event rate. One-class training or invalid joins preclude a verdict.
Average Brier errors within held-out unit then equally over units, lower
is better. Print every fold and misclassification counts at 0.5. Check
the range of gains dropping each scored unit without refitting.
Rotate added acoustic rows together within each contiguous predictor
run in each session or follow, refitting 199 times (NumPy default_rng
seed 71 per analysis, uniform offsets including zero). Count shuffled
errors no higher within 1e-12 plus the original out of 200. This checks
timing descriptively. Dependence and short runs limit interpretation.

Expect ≥5% lower error vs baseline, better than the training rate,
improvements on a majority of units and rank ≤5%. A gain ≤0 misses the
prediction. Otherwise inconclusive unless all lead criteria hold.
Require at least 10 events and 10 non-events and 5 held-out units
or report insufficient coverage. Only the primary comparison sets the
track verdict. Check estimates independently. Run with Python 3.13,
NumPy 2.2.6 and openpyxl 3.1.5. A decisive test needs event times,
verified callers and synchronized individual tracks on new days.
