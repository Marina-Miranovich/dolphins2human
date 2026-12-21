## One claim, suggestion or correction

- Track or finding ID and parent link
- Accountable GitHub owner and collaborators
- Agent or model used, what it did and how the evidence was independently checked
- Type of contribution and the decision you are asking for
- One sentence a reader should believe after this PR

## Evidence

For an idea, link the plan and list the missing evidence. For a credit or documentation fix, link the material being corrected. Mark items that do not apply.

- Prediction, when it becomes available and what would count against it
- Plan commit and any changes made after seeing outcomes
- Original researchers, source IDs, dataset versions, terms and affected files
- Sessions, days and dolphins in each split; safeguards against the same session on both sides
- How callers were assigned, the listener's own baseline and the strongest competing explanation
- Recording conditions checked (site, year, recorder, noise)
- Observed count over opportunities, comparison, uncertainty, exclusions and counterexamples
- Exact commands, required inputs, expected output and manual steps
- Limit of the claim, including any result that failed to replicate

## Before requesting review

- [ ] I added one file under `records/entries/` with this PR's number and ran `python3 -I tools/build_records.py`.
- [ ] I added or corrected a file in `sources/` for any new or changed source.
- [ ] I checked the README discovery table and edited it only if a finding changed.
- [ ] I changed `assets/progress.json` only for a check the evidence passes or withdraws, and reran `python3 -I assets/progress_bar.py`.
- [ ] I kept earlier results and linked any correction or failed theory.
- [ ] No audio, source data, private files, credentials or local paths are in the diff.
