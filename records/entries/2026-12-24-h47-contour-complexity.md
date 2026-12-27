---
date: 2026-12-24
id: T02
owner: @Marina-Miranovich
pr: 44
question: Does a signature whistle with many f0 direction changes (train within-type upper tercile) predict a different type starting 0.5-2.0 s after offset more often than one with few, beyond session/type/activity/duration/SNR/FM extent (H47)?
result: Held-out primary strata 1,301 opportunities (327 complex, 974 simple, 91 outcomes, 72 sessions); pooled 36/355 vs 98/1376; raw RD +0.0136, adjusted RD -0.0119, session 95% CI [-0.0416,+0.0249], permutation p 0.4907 two-sided; dose non-monotone, placebo +0.0179, any-label placebo +0.0282, same-type +0.0170, cross-minus-same -0.0289, validation +0.0327 vs test -0.0540
verdict: failed
sources: S01
source_use: OpenWhistle classification unbalanced revision 1026daf811 labels.csv+f0.csv (SHA-256 verified by script), read outside the repo; train fits tercile cuts and no-complexity baseline, validation+test scored once; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen zigzag direction-change exposure on exhaustively detected continuous audio with localized callers, powered >=80% at +0.03, any-label placebo preregistered
---
Plan: experiments/h47-contour-complexity-plan.md. Complexity = zigzag
reversal count, 0.5-semitone hysteresis, H15-cleaned 20 ms contour,
f0_conf>=0.2; FM extent in baseline. Discrete counts: middle tercile
n=55 held-out; Luna/Neo/Nikita overall fallback cuts (1,1). Departure from plan, disclosed after review: the plan allows the overall-cut fallback only for types with fewer than 30 eligible training whistles, but the script also used it when a type's own tercile cuts did not increase (Luna, Neo, Nikita), leaving those types no middle group (complex >=2 reversals vs simple <=1). The verdict is therefore failed under the departed fallback, not under the plan as written. Recount
caught float-quantile cut bug (Yosefa hi 0.9999999999999432, 18 clips
mis-armed); cuts rounded, RD -0.0157 -> -0.0119, verdict unchanged,
recount then PASS; two runs deterministic apart from runtime.
Pushed commits: plan `a470710`, script+result `0b55aa9`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order can't be verified from it).
