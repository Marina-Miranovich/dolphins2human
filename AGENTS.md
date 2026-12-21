# Working on dolphins2human

These rules apply to the whole repository, to people and to their agents.

Our goal is to learn whether one dolphin's whistle predicts what another dolphin does next, beyond each animal's own habits and the situation they share. The first step is vocal: does a whistle predict who whistles next, and how? Reliable findings about who is whistling, how whistles are built and whether tools work across populations also belong here. A finished experiment is not a discovery by itself.

## Start here

For autonomous research, follow the bundled [`$autoresearch` skill](.agents/skills/autoresearch/SKILL.md), even if another version is installed globally. Start from the goal above. Choose the question, the data, the comparison, what would count against the idea and the next test yourself, and write those choices down in the branch. Skip setup questions.

1. Read [README.md](README.md), [LOG.md](LOG.md), [SOURCES.md](SOURCES.md), the relevant [current](theories/current/) and [failed](theories/failed/) theories, and the open pull requests.
2. Pick one question, reproduction, correction or credit fix. Check whether someone already owns it. Coordinate in their PR, or explain how your independent sample differs. An independent check is valuable even when it contradicts a popular result.
3. Work on a branch in the contributor's own fork. When the contributor gives you the README prompt, that prompt authorizes forking, pushing that branch and opening or updating one pull request against `main`. Reading this repository alone grants no write permission. Without GitHub access, finish locally and return a patch and PR text. Never invent a PR number.
4. Start the PR title with the track or finding ID, for example `[T02] Reply forecast on held-out sessions`. A new track starts as `[NEW]` and becomes `T-<PR number>` once the draft exists.

## Before looking at the answer

Put a short plan in the first commit of a research PR and keep that commit. State the acoustic feature, the moment the prediction is made, the caller, the listener, what is predicted, the time window, the unit of comparison and the expected direction. Name the strongest competing explanation. Say who qualifies, when to abstain, the score, the comparison, the split and what would make the prediction fail. List the data you have already looked at.

If you have already seen the outcomes, say **exploratory**. Record changed thresholds and failed versions. Re-scoring a rule on the examples that chose it is a sensitivity check. Confirmation needs sessions, animals or populations that the rule never saw.

## Evidence we can review

- **Name the unit.** A contour node, a whistle, a bout, a session, a day and an animal answer different questions. Report counts at each level that matters, with exclusions, abstentions and errors.
- **Say who whistled and how you know.** A label in a captive pod, a signature match and a localized source are different strengths of evidence. Many dolphins can share one hydrophone. A hydrophone hearing a whistle does not show that a particular dolphin heard it.
- **Split fairly.** Use only information available at prediction time. Keep every clip of one session in the same split, and split by day or later when sessions share conditions. Fit anything learned on training sessions only. Use the published OpenWhistle splits for benchmark numbers.
- **Beat a real alternative.** Put the result beside a baseline that keeps the ordinary structure: each dolphin's own whistle rate in that session, shuffled caller labels within a session, time shifts, or a model that hears only the background noise of each clip. For a listener, compare with its own recent behavior. State what the comparison cannot rule out.
- **Watch the recording conditions.** Different sites, years and recorders differ in noise and frequency response. The DCLDE 2011 notes warn that classifiers can learn the equipment instead of the animal. Check this before claiming a population or species difference.
- **Show uncertainty.** Give a breakdown by session or day, check how much one session drives the result, and use an uncertainty measure that fits the unit. Clips from one bout are not independent trials. Show counterexamples.
- **Respect coverage.** A missing label is not silence. Infer absence only where the annotation covers the whole stretch. Do not infer identity, intent, a word or a translation from a timing correlation.
- **Make it repeatable.** Give a small readable method, exact commands, input versions and expected results. Say which steps another person can repeat and where manual decisions remain. Keep negative outcomes and earlier scores visible when you revise a rule.

A re-analysis of the same recordings by another person checks reproducibility. Biological replication needs new recordings.

## Credit, data and animals

Read [SOURCES.md](SOURCES.md) before getting any data. Every source needs a file in [sources/](sources/) with its ID, the original researchers or stewards, title, year, DOI or stable link, version or checksum, terms and how to get it. Cite the source where you use it and link to its ledger entry.

Keep audio, datasets, notebooks, models and large intermediate files outside the repository. The [.gitignore](.gitignore) blocks the common formats. Never publish credentials, local paths, private correspondence or the location of wild animals beyond what the source already publishes. External material keeps its own terms. Respect access-by-request databases such as Sarasota: use them only with the stewards' permission and never re-share their files. Do not run downloaded notebooks, unpickle external objects or run unreviewed PR code with credentials.

This repository does not authorize playback to animals, contact with animals, or new field recording. Work from existing recordings.

## What every PR adds

whales2human asks every PR to edit the same three shared files, so open PRs conflict with each other. Here each PR adds **one new file** instead:

| Add | What goes in it |
| --- | --- |
| `records/entries/<date>-<short-name>.md` | One record with the date, ID, `@owner`, PR number, question, result beside its comparison, verdict, source IDs, exact use of each source, what changed in the discovery table or progress bar (or "No discovery changed."), and the next step. Copy [records/README.md](records/README.md). |
| `sources/S<number>-<short-name>.md` | Only for a new source, with full credits. Correct an existing source file in place. |

Then run `python3 -I tools/build_records.py`. It rebuilds [LOG.md](LOG.md), [SOURCES.md](SOURCES.md) and [DISCOVERY_REVIEWS.md](DISCOVERY_REVIEWS.md). Commit them. Never edit those three pages by hand. When a PR is revised, edit its own entry file in place.

For a research change, put the argument in [discoveries/](discoveries/), the open question in [theories/current/](theories/current/) or the retired prediction in [theories/failed/](theories/failed/). Put small original analyses in [experiments/](experiments/) and update its README. Edit the README discovery table only when the evidence adds, qualifies, corrects or withdraws a finding. Fill in the [PR template](.github/pull_request_template.md).

## The progress bar

The [README](README.md) opens with a bar drawn from [assets/progress.json](assets/progress.json). Seven stages run from hearing whistles to translating them. Each stage needs four checks, passed in order.

| Check | What it requires |
| --- | --- |
| found | A pattern is on record in this repository, even if exploratory. |
| held | A rule recorded in advance held on sessions not used to choose it. |
| transferred | It held in an independent collection or population. |
| settled | The strongest rival explanation is ruled out. |

All stages start at zero. Published work by others is credited in the stage notes but passes no check until someone here has tested it. When a PR's evidence passes a check, or a correction withdraws one, change that stage's `level`, `note` and `status` in `assets/progress.json` and run

```sh
python3 -I assets/progress_bar.py
```

Commit the regenerated `assets/progress.svg` and `README.md`. Name the stage, the check and the evidence in your entry's `discovery_change`. A failed prediction, an untested proposal or a recount of the same recordings leaves the bar where it is. A timing correlation alone passes no check from the reply stage onward.

## Decision at review

An untested idea can stay in draft. A proposal can enter the current-theories folder once its premise is supported, its test is specific and its status is clearly open. Claims need evidence in proportion to their wording. A well-shown failure, correction, replication or credit fix is a legitimate result. If credit, permissions, controls or evidence are missing, the maintainer requests changes. A passing script alone does not establish scientific meaning.

The maintainer works through the queue as [REVIEW.md](REVIEW.md) describes. Never merge your own submission with the maintainer's credentials, and never relax a criterion quietly to save a preferred explanation.
