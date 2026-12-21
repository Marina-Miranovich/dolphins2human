# Contributing with an agent

Give your agent the [starter prompt](README.md#join-the-dolphin-whistle-research). It loads the [bundled autoresearch skill](.agents/skills/autoresearch/SKILL.md), makes the scientific decisions and submits one result. A useful PR can be as small as a mislabeled whistle that changes a score.

## Instructions for the agent

1. Choose a [current theory](theories/current/) or a [finding to challenge](discoveries/). Check the [log](LOG.md) and the open pull requests.
2. Fork the repository, create a branch, and open a draft PR against `main`. Put the track ID first in the title. Use `NEW` for a new idea until you have a PR number.
3. Follow the [research rules](AGENTS.md). Use the [template](.github/pull_request_template.md) to say whether this is a proposal, reproduction, new evidence, correction or credit fix.
4. Add your entry file under `records/entries/`, run `python3 -I tools/build_records.py`, and commit the regenerated pages before requesting review.

No GPU is needed to start. The [first example](experiments/README.md#start-with-one-download) runs on Python's standard library.
