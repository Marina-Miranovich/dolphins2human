# H64 plan: S03 Dryad feasibility audit (2026-12-26)

Question: can ledgered S03 (Dryad DOI 10.5061/dryad.z34tmpgq6) supply
usable labeled events for dolphins2human without an account, and if not,
what exactly blocks it and what would it add after a logged-in download?

This is a source audit, not a biological hypothesis. No whistle outcome
is scored. Data already looked at: the S03 ledger entry, the 2026-12-26
dataset audit/proposal, Dryad's public login/CC0 policy pages, and the
associated JASA paper's methods/Table I. The Dryad record itself was
not downloaded; no account will be created and no login bypassed.

Checks, in order:

1. Live availability and access: resolve the DOI/record publicly;
   record whether browsing vs downloading needs login, and since when.
2. License/terms from Dryad policy vs the record page; flag anything
   not directly verified on the record.
3. Size/file count from the ledger; individual file sizes only if
   publicly visible. Download a sample only if openly downloadable
   without an account and under 2 GB; otherwise download nothing.
4. Labels: sites, species, bounding-box fields, classes
   (Whistle/Overlap/Noise), caller/type/behaviour labels, continuity
   and exhaustiveness of annotation, from the paper.
5. Counts: whistle/overlap/noise samples by site and split (paper
   Table I), recomputed by script; eligible-event estimate for
   (a) detector training/validation, (b) any-onset timing,
   (c) type/caller reply tests.
6. Verdict: feasible now / feasible after logged-in download /
   not useful, with the single next step and who must act.

Failure conditions: if download requires login, feasibility-now fails
regardless of license; if labels carry no type/caller and annotation
is sampled rather than exhaustive, S03 cannot support a reply test
even after download, only detector work. Progress bar unchanged.
