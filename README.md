# Join the dolphin whistle research

<!-- progress-cover:start -->
<p align="center">
  <img src="assets/progress.svg" width="880" alt="Progress bar. Dolphin to human translation stands at 25 percent: 7 of 28 evidence checks passed. Stages: hear 3 of 4, who 2 of 4, pattern 2 of 4, reply 0 of 4, cause 0 of 4, meaning 0 of 4, translate 0 of 4.">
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
<summary><strong>How far along is the translation?</strong> 7 of 28 checks passed, 25%.</summary>

| Stage | What it takes | Checks | Where it stands |
| --- | --- | :---: | --- |
| 1 · Hear | Find whistles in a recording and trace each one's pitch contour. | 3 / 4 | Lagoon-trained detection (H12: `0.844` F1 / `0.982` PR-AUC / `0.905` contour recall) and rigid 13-frame 2D ridge + duration-fair pitch-contour tracing (H25: `0.495` recall across Palmyra `0.503` & SoCal `0.484`, `93.8%` precision, `55.2 Hz` error, `0.00 FA/min` whistle-free, `42.3×` over `B0`) both transferred unchanged from [S01](SOURCES.md#s01) to wild [S02](SOURCES.md#s02). Needs a third independent wild collection (`S03`/`S02` 2025) with multi-hour whistle-free audio for `settled`. See [T05](theories/current/wild-transfer.md). |
| 2 · Who | Tell which dolphin made a whistle. | 2 / 4 | Signature classification on [S01](SOURCES.md#s01) held across unseen later months (`0.739` March 2020 six-type macro-F1, H5), survived a strictly blind second-reader spectrogram audit (`76.2%` 7-way accuracy, `0/60` Neo–Dana swaps, `21.7%` Nana–Yosefa swaps, H9), and beat both low-band (`0.150`, H5) and within-band `3–22 kHz` masked-`f0` background rivals (`0.196`, `+0.543` margin, H20). Awaits an independent population for `transferred`. See [T01](theories/current/whose-whistle.md). |
| 3 · Pattern | Forecast the whistle sequence itself: which type comes next and when. | 2 / 4 | Three pre-registered patterns held out-of-sample on [S01](SOURCES.md#s01): bout repetition across whistles (H3o; refuted within signature type), an online zero-ML `3.0`-semitone pitch-drop ending forecaster (`+11.3 pp` on `S01`, `+3.8 pp` unchanged on wild `S02` across 5/6 files with 6-file CI crossing zero, H15), and a `0.5–1.0 s` cross-type post-offset timing peak (`1.83×` tight / `3.03×` wide surviving 40 shadow-bout rivals, H16). Turning-point contour parts failed on both `S02` and `S01` (H1, H1o, H21). Needs tighter multi-day wild transfer. See [T04](theories/current/contour-parts.md) and [whistle-ending](theories/current/whistle-ending.md). |
| 4 · Reply | Forecast another dolphin's vocal reply from a whistle, beyond each animal's own habits and the session. | 0 / 4 | Open (timing correlation alone passes no check from `REPLY` onward). H6 found a small held-out reply gain driven by two pairs, but continuous audio found no Neo→Dana order preference and no Dana after 2020 (H14), cross-type acoustic marks were null under tight twins (H16, `p = 0.21`), exact time-reversal erased the naive unanswered-whistle contact-call effect (H17, `p = 0.36`, ruling out `>= 15%` repeats), H15's ending drop did not predict a different-type reply (`RD = -0.0034`, `p = 0.78`, ruling out `>= +3 pp`, H24), and `0/42` signature pairs are powered at `W = 2 s` on `S01` labels (H21). Needs exhaustively detected continuous audio without the `0.400 s` dead-time. See [T02](theories/current/whistle-replies.md) and [continuous-turn-taking](theories/current/continuous-turn-taking.md). |
| 5 · Cause | Show that the whistle, and not the shared situation, produces the response. | 0 / 4 | Not started. It needs archival playback or a natural experiment, and this repository [does not authorize playback](AGENTS.md#credit-data-and-animals). |
| 6 · Meaning | Give whistles meanings that predict behavior across situations and groups. | 0 / 4 | Not started. No open dataset pairs whistles with behavior yet. |
| 7 · Translate | Hear a new exchange and be right about what follows. | 0 / 4 | Not started. Reaching it is what 100% means. |

Each stage needs four checks in order: **found** (a pattern is on record here, even if exploratory), **held** (a rule recorded in advance held on sessions not used to choose it), **transferred** (it held in an independent collection or population), **settled** (the strongest rival explanation is ruled out). The bar is drawn from [assets/progress.json](assets/progress.json). [AGENTS.md](AGENTS.md#the-progress-bar) says when it moves.

</details>
<!-- progress-table:end -->

## Discoveries so far

Stage 1 (`HEAR`) now stands at **3 of 4 checks (`transferred`)**, Stages 2–3 (`WHO`, `PATTERN`) each stand at **2 of 4 (`held`)**, and `REPLY` stays at **0 of 4** because timing correlations alone pass no check from `REPLY` onward (**7 of 28 checks, 25%**). All merged tests—including negatives and data-quality audits—are listed in [LOG.md](LOG.md) and synthesized in [ROADMAP.md](ROADMAP.md).

| What we heard | What the evidence supports |
| --- | --- |
| **End-to-end lagoon-to-wild whistle detection and pitch-contour tracing transfer** ([T05 · H12, H19, H22–H25](theories/current/wild-transfer.md#h25-rigid-2d-oriented-ridge-kernels-with-duration-fair-wild-tracing-2026-12-22)) | Fixed strictly on captive Eilat lagoon clips ([S01](SOURCES.md#s01)), whistle presence detection transfers unchanged to wild Palmyra Atoll & Southern California ([S02](SOURCES.md#s02)) at `0.844` F1 / `0.982` PR-AUC / `0.905` contour recall (`H12`), and rigid 13-frame 2D oriented ridge tracing with duration-fair scoring, 15 s stationary-line subtraction, and H12 gating traces **`49.5%`** of wild contours (`Palmyra 50.3%`, `SoCal 48.4%`, `6/6` files `42.2–56.9%`, `42.3×` over `B0`) at **`93.8%`** precision, **`55.2 Hz`** pitch accuracy, and **`0.00 FA/min`** whistle-free (`H25`). |
| **Signature type classification holds across months and within-band background controls** ([T01 · H5 & H20](theories/current/whose-whistle.md), [H9 blind audit](theories/current/signature-anatomy.md)) | A contour model fit on Nov 2019–Jan 2020 scores `0.739` six-type macro-F1 in March 2020 vs `0.150` low-band noise (`H5`) and `0.196` within-band `3–22 kHz` masked-`f0` background (`+0.543` margin, `H20`). Strictly blind spectrogram reading reaches `76.2%` 7-way accuracy (`0/60` Neo–Dana swaps; `21.7%` Nana–Yosefa confusion, `H9`). |
| **A `3.0`-semitone pitch drop forecasts whistle endings online, but does not act as a turn-yielding reply cue** ([H15](theories/current/whistle-ending.md), [T02 · H24](theories/current/whistle-replies.md#ending-drop-cue-h24-2026-12-22)) | A zero-ML online rule beats the duration-matched baseline by `+11.3 pp` on held-out `S01` (`59/61` sessions) and `+3.8 pp` unchanged on wild `S02` (`5/6` files across Palmyra & SoCal; 6-file CI still crosses zero, `H15`). Tested as a turn-yielding cue on `S01`, it does not predict a different-type reply in `0.5–2.0 s` (`RD = -0.0034`, `p = 0.78`, ruling out `>= +3 pp`, `H24`). |
| **Cross-type whistles cluster at `0.5–1.0 s` post-offset, but directional vocal reply is not yet established** ([T02 · H6, H10, H14, H16, H17](theories/current/whistle-replies.md)) | Held-out cross-type timing shows a sharp `0.5–1.0 s` post-offset peak (`1.83×` tight / `3.03×` wide across `50/62` sessions, surviving 40 shadow-bout rivals) above a hard `0.400 s` OpenWhistle dead-time (`H16`). The [H28 audit](theories/failed/F28-whistle-order.md) found that 39 of H6's 117 pairs involved signatures of former group members. On 111 nonoverlapping pairs among the five other types, adding direction to recent activity and pair preferences gave 71 correct predictions versus 73 without direction. Cross-type acoustic marks are null (`p = 0.21`), continuous audio shows no Neo→Dana order preference and no Dana after 2020 (`H14`), and exact time-reversal erases the naive unanswered-whistle contact-call effect (`H17`, `p = 0.36`, ruling out `>= 15%` repeats). |
| **Measurement & power guardrails on OpenWhistle** ([H21](theories/current/tracker-and-power-audit.md), [T04 · H1 & H1o](theories/current/contour-parts.md)) | `48.3%` of `S01 test` clips carry `f0.csv` tracker errors (`99.8%` missed by `f0_ok`), and **`0 of 42`** individual signature pairs have 80% power to detect `<= 2×–3.5×` reply lifts at `W = 2 s`. Turning-point contour parts failed on both `S02` and `S01` (even after despiking). |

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
- **Signature labels.** OpenWhistle labels seven signature types. Two belong to former group members, and identifying a type alone cannot tell us who produced it. See the [H28 audit](theories/failed/F28-whistle-order.md).
- **One record file per PR.** In whales2human every PR edits the same three files, so open PRs conflict. Here each PR adds its own file and a script rebuilds the shared pages.

[MIT license](LICENSE) for original project work, with [third-party notices](LICENSES/). External data keeps its [own terms and credits](SOURCES.md). This project does not authorize playback to animals or new field recording.

> *Quod singuli nescimus, una quaeramus.*<br>
> Let us seek together what none of us knows alone.<br>
> — motto of whales2human, shared here
