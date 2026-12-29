---
date: 2026-12-27
id: T02
owner: @Marina-Miranovich
pr: 74
question: Is the H60 continuous gold gate ready to run (sample, blind tool, proposals, scorer)?
result: Frozen seed-67 sample 639 segments 7255.6s, overlap-proxy 1924.8s quiet-proxy 1967.6s; blind annotation tool + adjudication diff; scorer validated synthetic (recall 0.95, gate pass/fail correct); proposals separate. No annotation, no gate verdict.
verdict: proposal
sources: S01
source_use: S01 pretraining rev 54c553f649 shards 00000/00001/00070/00141 CC BY 4.0, audio outside repo; H66 weights safetensors; weights/proposals/tools to fork release assets, audio not redistributed
discovery_change: No discovery changed.
next: Two blind annotators (~6-11 person-hours), adjudicate, run H60 gate before pseudo-label scoring
---
Plan experiments/h67-gold-gate-prep-plan.md, toolkit experiments/h67-labeling-toolkit.md. Pushed commits: plan `10c234a`, tools `faebb0e`, record entry this commit (snapshot-pushed; original local commits not in pushed history). Release: fork labeling-toolkit-v1.
