# H6 plan (T02): the next signature whistle comes from a predictable other dolphin

Written 2026-12-21 before any whistle sequence was looked at.

Data already looked at before this plan (all from S01 OpenWhistle classification, revision 1026daf811, exported 2026-12-21): clip counts by type, split and month; session counts; the table of whistle_type subtypes nested in each type; a dozen metadata rows; that clips are cut exactly to the whistle; the overall f0 confidence distribution. No contour shapes, whistle timing sequences or model scores had been looked at, except that `openwhistle_baseline.py` was run on the published split at the same time (its features and question differ).

**Hypothesis.** When one dolphin's signature whistle is followed within a few seconds by another dolphin's signature whistle, which other dolphin it is can be predicted from the first one, better than from how often each dolphin whistles in that session. The rival says that next-whistle patterns only reflect who is active in the session (or in that minute), plus each dolphin repeating its own whistle.

- **Data:** OpenWhistle classification, unbalanced ([S01](../SOURCES.md#s01)), the seven signature types, with `name` (session) and `onset`, `offset` (seconds in the session recording). Non-signature whistles are dropped from the sequence. Published splits: fit on `train`, choose the window on `validation`, score once on `test`. No session is in two splits.
- **Opportunity:** a labeled signature whistle A whose next labeled signature whistle B in the same session (smallest onset after A's onset; ties broken by offset) starts no later than A's offset plus W seconds. W is chosen on validation from {2, 5, 10} by the reply gain below.
- **Base-rate model M0:** p(B) is B's share among the other labeled signature whistles of the same session, leaving out A and B themselves, with add-0.5 smoothing over the seven types.
- **Transition model M1:** p(B | A) ∝ M0(B) × lift(A, B), where lift is the fit-split rate of A→B transitions divided by what fit-split session base rates predict for those opportunities, with add-1 smoothing.
- **Score:** mean log2-likelihood gain per opportunity of M1 over M0 on test, with a 95% interval from 2,000 session-bootstrap draws.
  - (a) all opportunities, which includes self-repeats (B = A);
  - (b) the reply part: only opportunities where B ≠ A, with both models renormalized over the six types other than A. This is the hypothesis.
- **Null:** shuffle type labels among the labeled signature whistles within each test session, keeping every time, 1,000 times; recompute (b) with the fitted lifts. Report the observed percentile.
- **Stricter secondary:** M0′ uses the type shares among labeled signature whistles within ±60 s of A's onset (excluding A and B), smoothed toward the session share. Report (b) against M0′.
- **Supported if:** (b) gain on test is above 0 with its interval above 0 and above the 97.5th percentile of the shuffle null.
- **Refuted if:** (b) gain on test is at or below 0.
- **Otherwise:** inconclusive. Report (a) and the strongest lifts learned on train for context.
- **Limits stated up front:** labels are probably not exhaustive (a median 25 labeled whistles in a session of about 55 minutes), so "next labeled" is not "next whistle", and annotators may have labeled selectively. A signature type is not a verified caller. One hydrophone cannot show who heard what.
