# Autoresearch loop for one dolphin question

Adapted from the Autoresearch v2.2.2 Classic loop by Udit Goenka, by way of whales2human. See the [license](../../LICENSE). Apply the [project evidence rules](../../../../../AGENTS.md#evidence-we-can-review) at every step.

## Set the baseline

Work out the following from the question and the data. Fill gaps from the source documentation. Record any assumption you cannot settle and what it would change.

| Setting | Decide before scoring |
| --- | --- |
| Goal | Which two explanations predict different outcomes, and when? |
| Scope | Which dolphins, sessions, days and whistles qualify? What could each animal have heard by prediction time? |
| Metric and direction | The primary score, what improvement matters, what would disprove the claim, an uncertainty rule and what counts as inconclusive. |
| Verify | A repeatable command with input versions. The numerator, denominator and the table of misses it must print. |
| Guard | Caller assignment you can defend, enough annotation coverage, a fair baseline, sessions kept together, and a check for recording conditions. |

Commit this plan on the research branch before looking at outcomes. Mark data you have already looked at as exploratory. Read code and data terms before running anything. Keep raw inputs and working files outside the repository.

Use the [existing experiments](../../../../../experiments/README.md) to find the closest baseline. For example, `openwhistle_baseline.py` gives a simple whistle-type score that any identity model has to beat, and `contour_summary.py` gives the contour counts any wild-transfer test starts from.

## Iterate

1. **Review.** Read the last result and its strongest rival. Pick one observation that separates them. If a null result already settles the stated test, keep it.
2. **Change one thing.** Change one assumption or comparison on development data. Commit the change and why before scoring. Keep the previous version and score.
3. **Score both.** Score both explanations on the same eligible opportunities. For a reply forecast, compare each listener's own rate and the session with that same information plus the caller's whistle. Include a control that breaks the proposed link while keeping ordinary rhythm, such as a time shift within the session.
4. **Guard.** Keep all clips of one session together. Split by day at least when sessions share conditions. Fit on training sessions only. Check for overlapping whistles, uncertain callers, missing coverage and equipment differences. Missing labels cannot show silence.
5. **Decide.** Keep an improvement as a candidate only if it survives the guards. Retire a failed prediction with its counterexample. Call weak or underpowered evidence inconclusive. A failed command is a bug to fix, not evidence.
6. **Log.** Keep a short record of each attempt: plan commit, data IDs, change, score, baseline, uncertainty, exclusions, verdict and reason. Keep rejected attempts in the report. Never optimize for the number of trials, files or positive findings.
7. **Repeat** while a materially different test could still settle the question with the available time and data. A new prediction made after seeing the outcome needs a new plan and untouched data. Do not cycle through thresholds to rescue a failed idea.

## Independent check and stopping rule

Before making a claim, recount the decisive cases directly from the source files or with a second implementation. Check the estimate by session and the influence of the largest session. Document disagreements and correct the original analysis openly.

Freeze the final rule before scoring any held-out sessions. Score once, report every miss and mark those sessions as used. If no independent recordings exist, state the exploratory limit exactly. Keep "same data, second calculation" separate from "new recordings, replication".

Stop with one defensible answer, a demonstrated counterexample, or a specific evidence gap that rules out further useful tests with the resources at hand. Then return to the [submission steps](../../SKILL.md#run-and-submit). A reproducible failure is a valid result.
