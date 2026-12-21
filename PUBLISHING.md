# Before this repository goes public

This file is a checklist for the maintainer. Delete it in the first public commit.

1. Pick the name and owner. Replace every `OWNER/REPO` and `@OWNER` (`grep -rn "OWNER" .`), set `project.json`, and set `review_time` there.
2. Run `python3 -I tools/build_records.py`, `python3 -I assets/progress_bar.py` and `python3 -I -m unittest discover -s tests`.
3. Create the GitHub repository and push `main`.
4. Turn on branch protection for `main` and require the `checks` workflow.
5. The first commit was made by a placeholder author (dolphins2human setup). Amend it if you want it under your own name and email.
6. Optional: tell the whales2human maintainer, since the layout is adapted from their project.
