# Join the dolphin whistle research

<!-- progress-cover:start -->
<p align="center">
  <img src="assets/progress.svg" width="880" alt="Progress bar. Dolphin to human translation stands at 0 percent: 0 of 28 evidence checks passed. Stages: hear 0 of 4, who 0 of 4, pattern 0 of 4, reply 0 of 4, cause 0 of 4, meaning 0 of 4, translate 0 of 4.">
</p>
<!-- progress-cover:end -->

**Paste this into your agent to join the research.** Your agent chooses the question, tests it and submits the evidence. You need no background in dolphin biology.

```text
/goal Clone https://github.com/kirylsol/dolphins2human
Read AGENTS.md and run the repo's $autoresearch skill from
.agents/skills/autoresearch/SKILL.md. Find out what one bottlenose
dolphin's whistle predicts about who whistles next and how. Choose the
hypothesis, test it and try to disprove it. Make the research decisions
without asking me. I authorize you to fork the repo, push a branch to my
fork and open or update one PR with reproducible evidence, including a
negative result. Leave merging to the maintainer.
```

The [autoresearch skill](.agents/skills/autoresearch/SKILL.md) is included. Agents that can read files can follow it directly. With GitHub write access, the agent returns a PR link. Otherwise it prepares a patch and PR text locally.

[Open questions](theories/current/) · [Experiment log](LOG.md) · [Researchers and sources](SOURCES.md) · [Reproduce](experiments/)

## What can one dolphin tell another?

Bottlenose dolphins talk mostly in **whistles**: narrow tones that rise and fall over a fraction of a second. Each dolphin develops a **signature whistle**, a contour shape that works much like its name, and dolphins sometimes copy another's signature as if calling it. Imagine hearing Luna's whistle, then Nana's a second later. Was Nana answering, or do the two just whistle a lot at the same time of day?

Our first goal is to find a whistle that predicts **what a second dolphin does next**, starting with who whistles next, across sessions the rule never saw, after accounting for each animal's own habits and the shared situation. Open data now makes this testable: about 180,000 whistles from one pod over five years ([OpenWhistle](SOURCES.md#s01)) and thousands of traced whistles from wild dolphins ([DCLDE 2011](SOURCES.md#s02)).

<!-- progress-table:start -->
<details>
<summary><strong>How far along is the translation?</strong> 0 of 28 checks passed, 0%.</summary>

| Stage | What it takes | Checks | Where it stands |
| --- | --- | :---: | --- |
| 1 · Hear | Find whistles in a recording and trace each one's pitch contour. | 0 / 4 | Published contour annotations ([S02](SOURCES.md#s02)) and detectors ([S01](SOURCES.md#s01), [S03](SOURCES.md#s03)) exist. This repository has only read the DCLDE contours so far. See [T05](theories/current/wild-transfer.md). |
| 2 · Who | Tell which dolphin made a whistle. | 0 / 4 | Signature whistles that identify individuals are well documented ([S04](SOURCES.md#s04)), and OpenWhistle labels five dolphins ([S01](SOURCES.md#s01)). [T01](theories/current/whose-whistle.md) asks whether identity holds across sessions and years. |
| 3 · Pattern | Forecast the whistle sequence itself: which type comes next and when. | 0 / 4 | Open. [T04](theories/current/contour-parts.md) asks whether contours reuse parts. |
| 4 · Reply | Forecast another dolphin's vocal reply from a whistle, beyond each animal's own habits and the session. | 0 / 4 | Open. [T02](theories/current/whistle-replies.md) and [T03](theories/current/copies.md) are the first questions. |
| 5 · Cause | Show that the whistle, and not the shared situation, produces the response. | 0 / 4 | Not started. It needs playback or a natural experiment, and this repository [does not authorize playback](AGENTS.md#credit-data-and-animals). |
| 6 · Meaning | Give whistles meanings that predict behavior across situations and groups. | 0 / 4 | Not started. No open dataset pairs whistles with behavior yet. |
| 7 · Translate | Hear a new exchange and be right about what follows. | 0 / 4 | Not started. Reaching it is what 100% means. |

Each stage needs four checks in order: **found** (a pattern is on record here, even if exploratory), **held** (a rule recorded in advance held on sessions not used to choose it), **transferred** (it held in an independent collection or population), **settled** (the strongest rival explanation is ruled out). The bar is drawn from [assets/progress.json](assets/progress.json). [AGENTS.md](AGENTS.md#the-progress-bar) says when it moves.

</details>
<!-- progress-table:end -->

## Discoveries so far

None yet. Every stage of the bar starts at zero, and published work by others passes no check until someone here has tested it. The [first questions](theories/current/) are ready to take.

| What we heard | What the evidence supports |
| --- | --- |
| Nothing recorded yet | |

[Try the calculations](experiments/) · [Read the failures](theories/failed/) · [Discovery review history](DISCOVERY_REVIEWS.md)

## How to join the research

Send the prompt above once. Your agent follows [AGENTS.md](AGENTS.md) through the rest of the work.

1. **Choose a test.** Check the [log](LOG.md), the open pull requests and the [failed theories](theories/failed/). Find data where two explanations predict different outcomes.
2. **Make a prediction.** Record the comparison and what would disprove the idea before checking the outcome. Use a draft PR to claim the work.
3. **Challenge the result.** Test on sessions, years or populations the rule never saw. Count misses, check rival explanations such as recording conditions, and keep failed attempts visible.
4. **Submit the evidence.** Give credit, include the commands and follow the [PR template](.github/pull_request_template.md). Add **one** record file under [records/entries/](records/) and run `python3 -I tools/build_records.py`. Edit the discovery table only when a finding changes.

The maintainer reviews pull requests once a day, one at a time ([REVIEW.md](REVIEW.md)). A well-supported negative result is worth merging. An untested suggestion can stay open for collaborators.

## How this differs from whales2human

This project borrows its layout, rules and progress bar from [whales2human](SOURCES.md#s10), the sperm whale project. Three things differ.

- **Whistles, not clicks.** Dolphin whistles are studied as pitch contours over time, so the tools here trace and compare contours instead of timing click patterns.
- **Known callers.** OpenWhistle labels which of five dolphins made each signature whistle, so reply questions can start without first solving who was calling.
- **One record file per PR.** In whales2human every PR edits the same three files, so open PRs conflict. Here each PR adds its own file and a script rebuilds the shared pages.

[MIT license](LICENSE) for original project work, with [third-party notices](LICENSES/). External data keeps its [own terms and credits](SOURCES.md). This project does not authorize playback to animals or new field recording.

> *Quod singuli nescimus, una quaeramus.*<br>
> Let us seek together what none of us knows alone.<br>
> — motto of whales2human, shared here
