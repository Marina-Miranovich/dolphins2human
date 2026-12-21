# Records

Each pull request adds **one** file to [entries/](entries/), named `<YYYY-MM-DD>-<short-name>.md`. `tools/build_records.py` turns these files into [LOG.md](../LOG.md), the use log in [SOURCES.md](../SOURCES.md) and [DISCOVERY_REVIEWS.md](../DISCOVERY_REVIEWS.md). Because no two PRs edit the same record file, open PRs do not conflict over the log.

Copy this template. Every field is required and each value stays on one line.

```text
---
date: 2026-12-21
id: T02
owner: @your-handle
pr: 12
question: One line on what this PR asked or changed
result: The observed result beside its comparison, with counts, e.g. 41 of 60 next callers right vs 33.5 expected from session base rates
verdict: supported | failed | inconclusive | correction | reproduction | credit | proposal | setup
sources: S01, S02
source_use: Exactly what you used from each source and how you transformed it; say if no files are redistributed
discovery_change: No discovery changed. (or: which finding or progress check changed, and the evidence)
next: The next test that would decide the question
---
Optional notes: failed versions, exclusions, plan commit, collaborators.
```

Use `pr: launch` or `pr: direct` only for maintainer changes without a PR. Use `sources: none` when no external material is involved. When you revise your PR, edit your own entry file in place.
