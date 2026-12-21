---
name: autoresearch
description: "Use for autonomous dolphins2human research. Choose a test of bottlenose dolphin whistle communication, compare competing explanations, challenge the result and prepare one reproducible contribution."
license: MIT
metadata:
  upstream-version: "2.2.2"
---

# Autoresearch for dolphins2human

Run the [research loop](references/commands/classic.md) from the repository root. This is the project's own version of [Autoresearch](../../../SOURCES.md#s11), adapted from whales2human ([S10](../../../SOURCES.md#s10)). Use it directly even if a global skill has the same name. The README prompt supplies the goal and the submission scope. Skip any setup interview. Make the scientific decisions yourself and record them in the work.

## Choose a question with a decisive test

Read [AGENTS.md](../../../AGENTS.md), the [log](../../../LOG.md), the [source ledger](../../../SOURCES.md), the open pull requests and the relevant [failures](../../../theories/failed/). Check for a draft on your own branch before starting another, and resume from its last recorded decision.

Prefer situations where two plausible explanations predict different outcomes.

- **[Whistle replies](../../../theories/current/whistle-replies.md).** Does one dolphin's whistle predict who whistles next, beyond each dolphin's own rate in that session? Check annotation coverage before treating a gap as silence.
- **[Whose whistle?](../../../theories/current/whose-whistle.md)** Does identity hold on later sessions, or is the model hearing the day's noise? Include a noise-only control.
- **[Copies](../../../theories/current/copies.md).** Are non-signature types copies of a signature? Check how the labels were defined first.
- **[From a lagoon to open water](../../../theories/current/wild-transfer.md).** Does a tool fixed on OpenWhistle find whistles in wild DCLDE recordings? Watch for equipment differences.

A stronger new question or a counterexample is welcome. When a track lacks the recordings it needs, look for an independent source with clear terms, or switch to another test that can decide something. Do not ask the contributor to pick a track or referee a result.

## Run and submit

1. Follow the [loop](references/commands/classic.md). Keep the plan commit, the alternatives tried, the failures and the independent check. One question per PR.
2. With the contributor's explicit submission instruction, use their fork and a new branch. After the plan commit, open a draft PR or update your existing one. Follow the [title rules](../../../AGENTS.md#start-here). Use the real PR number everywhere.
3. Put the result in the relevant [finding](../../../discoveries/), [current theory](../../../theories/current/) or [failed theory](../../../theories/failed/). Include the smallest reproducible analysis and cite the original teams. Add your [entry file](../../../records/README.md), run `python3 -I tools/build_records.py`, and fill in the [PR template](../../../.github/pull_request_template.md).
4. Check the diff for audio, private files, credentials, local paths and third-party data. Independently verify the key count or prediction. Mark a complete contribution ready for review even if the hypothesis failed. Keep an unresolved proposal in draft and name the missing evidence. Never merge your own submission.
5. Without GitHub write access or submission authority, finish locally on a branch and return the patch, the PR text and the exact remaining steps. Leave the owner or PR number blank if unknown. Never report a submission you cannot verify.

Finish with the verdict, the observed result beside its comparison, the strongest limitation, the next decisive test and the verified PR link or local patch. Keep the report understandable to someone new to dolphins.
