---
date: 2026-12-23
id: T02
owner: @Marina-Miranovich
pr: 31
question: Does a signature whistle in its type's upper median-f0 tercile predict a different signature type starting 0.5-2.0 s after offset more often than a lower-tercile whistle?
result: Held-out primary strata 1,039 opportunities (472 high, 567 low, 69 outcomes); adjusted RD -0.0051, session 95% CI [-0.0367,+0.0258], permutation p=0.7636 two-sided; dose reversed, same-type +0.0390, cross-minus-same -0.0441
verdict: failed
sources: S01
source_use: S01 OpenWhistle classification unbalanced revision 1026daf811 labels.csv + f0.csv only (SHA-256 verified in script); median f0 over f0_conf>=0.2 frames; no audio read, no files redistributed
discovery_change: No discovery changed.
next: Same frozen median-f0 tercile exposure on exhaustively detected continuous audio with localized callers and independently tracked contours, powered >=80% at +0.03, same-type contrast pre-registered
---
Plan: experiments/h34-pitch-height-plan.md. Pushed commits: plan `0aa30e2`, script+result `65db3ff`, record entry this commit. Snapshot-pushed: the branch
is snapshot-pushed, so plan-before-scoring order can't be verified from
the snapshot-pushed history. Script experiments/h34_pitch_height.py;
independent plain-loop recount PASS; two runs identical apart from
runtime. Shy used overall tercile fallback. Day-bootstrap CI
[-0.0369,+0.0300] just reaches +0.03; refutation rests on the
preregistered session interval. Suggested PR title:
[T02] H34: pitch height does not predict next-type timing
