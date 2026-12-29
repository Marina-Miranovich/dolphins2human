# H61 plan (T02): bout slowdown transfer to DOLPHINFREE common dolphins

Date: 2026-12-26. Status: preregistered locally before scoring; no H61
exposure-outcome contrast inspected. Feasibility counts only were checked
before this plan: 275 one-minute annotation files, 4,637 contours,
151 non-empty files, 2020-2022, single-hydrophone subset.

H55 found S01 same-type bout slowdown RD +0.0972 for bout ending but
inconclusive (non-monotone dose, placebo/any-type vetoes). H61 asks whether
the analogue holds in an independent species/population with ready contours:
short-beaked common dolphins, Bay of Biscay (S21 DOLPHINFREE, CC BY 4.0,
Zenodo DOI 10.5281/zenodo.14637674; contours/metadata extracted by HTTP
range from the 39.9 GB zip, CRC-verified per file, audio not downloaded).

## Adaptation (disclosed)

S21 contours have no type/caller labels, so "same-type bout" becomes
all-whistle bout within an encounter, and H55's any-type control collapses
into the primary outcome. This tests group whistle-bout ending, not a
caller's own bout and not a reply. Encounter = maximal run of annotation
files with start-to-start gaps <= 180 s. Contour onset/offset = min/max
point times in its file, placed on encounter clock by file start time.

## Eligibility, exposure, outcome (frozen)

- Bout: maximal run of contour onsets in one encounter, IOIs <= 60 s.
  A eligible if >= 4th onset of bout, >= 120 s annotated coverage after
  A offset (encounter coverage end = last file start + 60 s), and no
  file-start gap > 120 s inside (A offset, A offset + 120 s].
- Slowdown ratio = last IOI / median earlier bout IOIs.
- Split by year: train 2020+2021 encounters fit tercile cuts + baseline;
  2022 encounters scored once. Exposed ratio > train upper tercile,
  comparison <= train lower tercile, middle = dose band.
- Outcome: <= 2 further contour onsets in (offset, offset + 120 s].
- Baseline ridge logistic (lambda 1.0): bout length so far, mean IOI,
  A duration, encounter progress, onset rate prior 60 s. No slowdown.
- Primary: within-encounter strata with both arms, harmonic-weighted
  residual RD; encounter-cluster bootstrap CI (10,000, seed 20261226),
  permutation p (20,000).
- Abstain if primary < 15 encounters, < 50 per arm, or < 20 outcomes.
- Supported: RD >= +0.03, CI > 0, dose monotone, controls pass.
  Failed: RD <= 0 and CI upper < +0.03. Else inconclusive.

## Controls (veto)

1. Elapsed-length-only baseline RD must also be >= +0.03.
2. Reversed ratio (speedup) must not predict ending (RD < +0.03).
3. Placebo: slowdown ratio taken from the previous eligible A in a
   different encounter (cyclic shift by encounter order) must not
   predict (RD < primary and < +0.03).
4. Dose, continuous slope/doubling, leave-one-encounter-out,
   equal-encounter RD, counterexample strata, planted +0.03.
5. Independent plain-loop recount of held-out eligibility/arms/outcome.

Strongest rivals: encounter/annotation ending (files stop when dolphins
leave or recording stops), elapsed bout length, regression to mean,
multiple unidentified callers pooling into one bout, DYOC contour
detection errors. Missing contour is not silence.

## Reproduction

```sh
python3 -I experiments/h61_dolphinfree_slowdown.py "$D/DOLPHINFREE"
```

Ends `plan verdict: supported|failed|inconclusive`.

## Post-review corrections (2026-12-28)

The original preregistered plan above (commit `73c9ac8`) is preserved with
two disclosed post-review fixes:

1. **Source ID reassignment.** Originally labeled `S13` (`73c9ac8`) and
   temporarily `S14` (`6335e56`); reassigned to `S21` after merging `main`
   because `S13` belongs to Terada et al. and `S14` belongs to Bouchard et
   al. Shark Bay.
2. **Continuous outcome-window coverage.** The original eligibility check
   (`offset + 120 <= cov_end` and no file-start gap `> 120 s` inside
   `(offset, offset + 120]`) allowed an unannotated minute inside an
   outcome window (for example, one-minute files at `0 s` and `120 s` with
   candidate `offset = 20.1 s`, or a `180 s` gap whose next start exceeds
   `offset + 120`) to pass as silence. `experiments/h61_dolphinfree_slowdown.py`
   now merges per-file annotated spans `[start, start + 60]` into maximal
   continuous intervals and requires `[offset, offset + 120]` to lie wholly
   within one continuous span, verified by synthetic regression tests in
   `tests/test_h61_dolphinfree_slowdown.py`. On S21, this removes 199
   training rows in 2020 encounter 13 (`2020-07-13T06:41:00`, including 3
   false bout-ending outcomes); all 2022 test encounters are contiguous.
   Both prior and corrected scores are kept in the record and theory entry.
