---
date: 2026-12-22
id: Progress
owner: @kirylsol
pr: draft
question: Promote Stage 1 HEAR to 3/4 (transferred) and update README discoveries and roadmap after merging PRs #18 through #21
result: Progress bar moved from 6/28 (21%) to 7/28 (25%): Stage 1 HEAR promoted 2->3 (transferred) backed by merged H12 wild whistle detection (0.844 F1 / 0.982 PR-AUC / 0.905 contour recall) and merged H25 wild pitch-contour tracing (0.495 recall across Palmyra 0.503 & SoCal 0.484, 93.8% precision, 55.2 Hz error, 0.00 FA/min whistle-free, 6/6 pre-registered criteria); README updated with H24 (@Marina-Miranovich, ending-drop reply negative RD=-0.0034) and H25
verdict: setup
sources: S01, S02
source_use: Summary of merged S01 OpenWhistle and S02 DCLDE 2011 evidence from PRs #18 through #21; no new data runs or redistributed files
discovery_change: Progress bar updated from 6/28 (21%) to 7/28 (25%): Stage 1 HEAR promoted 2->3 (transferred) via merged H12 + H25; README discovery table and ROADMAP.md updated with H24 and H25
next: (1) Expand H15 ending-cue transfer to S02 2025 + S05 Fremantle (PATTERN 3/4); (2) test continuous-audio turn-taking without the 0.400 s dead-time (NEW-continuous-turn-taking); (3) score frozen T5 on S03 Dryad open-ocean sites (HEAR 4/4)
---
Maintainer rollup after reviewing and merging PRs `#20` (`@Marina-Miranovich`, `H24`), `#18` (`H22`), `#19` (`H23`), and `#21` (`H25`). Regenerated `assets/progress.svg`, `README.md` progress blocks, `LOG.md`, `SOURCES.md`, and `DISCOVERY_REVIEWS.md` via `python3 -I assets/progress_bar.py` and `python3 -I tools/build_records.py`.
