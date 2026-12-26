---
date: 2026-12-25
id: T02
owner: @Marina-Miranovich
pr: 52
question: Does A in a high labeled-density stretch (signature onsets in prior 600 s > train upper tercile 2.4/min) predict a different type 0.5-2.0 s after offset vs low-density A (<=0.8/min), beyond A type and session phase?
result: Held-out eligible 1269 (211 high, 438 middle, 620 low, 91 outcomes, 105 sessions/60 days); primary strata 244 (159/85, 16 outcomes, 11 sessions) so abstention triggered. Pooled 18/211=8.53% vs 40/620=6.45%; raw RD +0.0651; adjusted RD +0.0606, session CI [-0.0002,+0.1283], permutation p=0.0683/0.0328. Annotation probes exceed primary: pre-window +0.0898, any-label placebo +0.0837, any-label pre +0.3872, +30 s B-pool shift raw +0.0834 vs real +0.0651.
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels.csv only (revision 1026daf811, SHA-256 verified in script), read outside the repository; no audio or data redistributed. Train split froze density terciles and baseline; validation+test scored once.
discovery_change: No discovery changed.
next: Same frozen density exposure on exhaustively detected continuous audio with localized callers, >=30 primary sessions, any-label pre-window preregistered as the rival contrast.
---
Plan: experiments/h54-session-density-plan.md. Pushed commits: plan `4f90e02`, script+result `13e1348`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Script: experiments/h54_session_density.py,
expected final line `plan verdict: inconclusive`. Recount PASS, two
runs deterministic apart from runtime. Density is mostly
session-level (11 primary sessions); labeled density mixes vocal
activity with annotator coverage, and the placebo/pre/any-label/
shift probes show the dense-stretch rival dominating.
