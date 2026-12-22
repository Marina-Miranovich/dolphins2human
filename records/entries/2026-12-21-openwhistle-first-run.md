---
date: 2026-12-21
id: S01
owner: @kirylsol
pr: pending
question: Do the OpenWhistle export and baseline run on the real data, and do the clip counts match the authors?
result: Export fixed (image column) and run: 8,354 unbalanced and 3,000 balanced clips, every split and type count equal to the dataset card; baseline 33.1 ± 1.3 test macro-F1 beside the paper's 32.1 probe and 10.0 chance
verdict: setup
sources: S01
source_use: Classification-Finetuning revision 1026daf811 downloaded from Hugging Face outside the repository; clips, metadata and f0 tracks exported to wav and CSV locally; no files redistributed
discovery_change: No discovery changed.
next: Use these exports for the round-two tests (H5 to H8, H1o, H3o, H4o)
---
The labeled whistles cover Nov 2019 to Mar 2020 only; the S01 ledger entry now says so. The paper itself (arXiv) could not be reached from the session; counts were checked against the authors' dataset card.
