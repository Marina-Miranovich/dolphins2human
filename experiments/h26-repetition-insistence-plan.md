# H26 plan (T02): does repeating a signature whistle predict another type next?

Written 2026-12-22 before inspecting any relationship between the H26
repetition exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Question and competing explanations

When signature type A has already whistled at least twice in the previous
10 s — so the current A is at least the third same-type whistle in a short
run — does a different signature type B start 0.5–2.0 s after A ends more
often than after an A with no same-type whistle in the previous 10 s,
beyond session, A type, local activity, and each type's own habits?

- **Solicitation / contact-call insistence** predicts a positive lift:
  repeating one's signature is how a dolphin keeps calling until another
  answers, so a cross-type onset should follow the repeated whistle sooner
  and more often, with a dose pattern (0 < 1 < 2+ prior repeats).
- **Own-bout continuation** (strongest rival) predicts the opposite sign
  for cross-type onsets: a run of A whistles is A talking to itself or
  holding the floor, so the next whistle should be A again and a different
  type should start less often, or no sooner, after a repeated A.
- Other rivals: local co-activity (everyone whistles more in the same
  minutes), selective labeling / cluster annotation (annotators label
  dense stretches more completely), the 0.400 s inter-onset dead-time in
  the labels, confusable or double-labeled pairs (Nana/Yosefa, Neo/Dana),
  time since the last cross-type whistle, and A duration/SNR differences
  between repeated and isolated whistles.

The two named explanations predict different signs on the same statistic,
which is what makes the test decisive at the stated effect size.

## Data already looked at (disclosure)

- Repository summaries and results for H6, H10, H14, H16, H17, H21, and
  H24 (PR #20, ending-drop cue, failed) were read before choosing H26.
  H17 is the closest prior test: unanswered whistles and own-repeat
  persistence under time reversal, inconclusive. H26 asks the complementary
  forward question — whether repetition predicts a *cross-type* onset —
  which H17 did not score.
- The S01 OpenWhistle classification (unbalanced) export, revision
  `1026daf811`, was already downloaded outside the repository for H24:
  `labels.csv` SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa` and
  `f0.csv` SHA-256
  `0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb`.
  H26 needs `labels.csv` only.
- No H26 exposure–outcome table, count, model, or plot has been inspected.
  The 10 s run window, the ≥2 vs 0 contrast, the 0.5–2.0 s outcome window,
  the estimator, and the verdict rules below are fixed by this plan, not
  chosen from H26 outcomes. The outcome window matches H6/H16/H24; the
  run window matches H17's `C = 10 s`.
- Validation and test sessions were used by earlier experiments for other
  questions. They are held out from fitting H26's baseline and from
  choosing the H26 exposure, window, estimator, and verdict rules, but
  this is not a fresh population and not biological replication.

## Source

S01 OpenWhistle (Mustun et al., Dolphin Reef, Eilat), classification
unbalanced config, revision `1026daf811`, CC BY 4.0; see
[sources/S01-openwhistle.md](../sources/S01-openwhistle.md) and the
[S01 ledger entry](../SOURCES.md#s01). The export lives outside the
repository; no source files are redistributed and no audio is read.

## Unit, caller, listener, prediction moment

- **Unit of comparison:** one eligible labeled signature whistle A (an
  "opportunity"). Sessions are the primary unit of uncertainty; days are
  checked because sessions on one day share conditions. Clips from one
  bout are not independent trials.
- **Caller:** the labeled signature type A. A label is not a verified
  individual; Dana and Shy are types whose animal identity is unresolved,
  and a copy of A's signature by another dolphin would carry A's label.
- **Listener:** any other labeled signature type B ≠ A in the same
  session. One hydrophone cannot show that a particular dolphin heard A.
- **Prediction moment:** A's labeled offset. Everything in the exposure
  and baseline is known by then; nothing after offset is used as a
  predictor.
- **What is predicted:** whether at least one B ≠ A onset falls in the
  outcome window, and secondarily which B starts first.

## Exposure, outcome, eligibility, abstention

- **Exposure (repetition insistence):** count prior labeled whistles of
  the same type A with onsets in `(A_onset − 10 s, A_onset)` in the same
  session. **Exposed:** count ≥ 2 (current A is at least the third in
  10 s). **Comparison:** count = 0. Exactly 1 is excluded from the
  primary contrast and used only in the dose secondary.
- **Primary outcome:** 1 if any labeled signature type B ≠ A has an onset
  in `[A_offset + 0.5 s, A_offset + 2.0 s]`, else 0. The 0.5 s lower
  bound avoids the 0.400 s label dead-time and most double-label overlap;
  the 2.0 s upper bound matches H6's reply window and H16's post-offset
  peak.
- **Eligible A:** one of the seven signature types (`SW_Dana`, `SW_Luna`,
  `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Shy`, `SW_Yosefa`); finite onset
  and offset with offset > onset; `A_onset ≥ 10 s` so the full exposure
  window is inside the recording; `A_offset + 2.0 s ≤ recording_duration`
  so the full outcome window is inside the recording; known split,
  session, and day; finite duration and SNR.
- **Overlap handling (primary):** exclude A if any other labeled
  signature whistle overlaps A's box by ≥ 50% of the shorter box
  (likely double label of one contour). Lesser overlaps are kept in the
  primary and removed in sensitivities.
- **Abstention:** if the held-out primary strata contain fewer than
  30 sessions, 100 exposed opportunities, 100 comparison opportunities,
  or 20 outcomes, the verdict is inconclusive by abstention regardless of
  the point estimate. Counts and exclusions are reported either way.
- A missing B label is not proven silence: annotation is selective and
  probably not exhaustive, so the outcome is "next labeled cross-type
  onset in window", never "a dolphin answered".

## Split and baseline

- Published OpenWhistle splits, sessions kept whole: **train** sessions
  fit the baseline only; **validation + test** sessions are scored once,
  pooled, under this plan. Validation-only and test-only estimates are
  reported as a consistency check, never used to re-choose anything.
- **Baseline:** ridge logistic regression fit on train eligible
  opportunities (all exposure levels, exposure itself not a feature)
  predicting the primary outcome from information available by A offset:
  A-type indicators, A duration, SNR, session progress
  (`A_onset / recording_duration`), other-type onset count in the prior
  60 s, same-type onset count in `[A_onset − 60 s, A_onset − 10 s)`
  (bout history outside the exposure window), log time since the last
  cross-type onset capped at 300 s with a none-yet indicator, and
  cross-type onset count in the prior 10 s. Features are standardized
  with train means/SDs; ridge penalty fixed at λ = 1.0 on standardized
  features (intercept unpenalized). No threshold or feature is tuned on
  validation/test.
- The same feature set and fitting rule are refit on train for each
  control outcome (latency bins, placebo, pre-window, same-type), so
  every adjusted contrast is beside its own no-exposure baseline.
- Baseline quality on held-out data (log-loss, Brier, mean predicted vs
  observed) is reported beside intercept-only and A-type-only baselines.

## Primary estimator and uncertainty

- **Primary strata:** held-out `session × A-type` strata containing at
  least one exposed and one comparison opportunity. Opportunities in
  strata without both arms are counted and reported but do not enter the
  primary contrast.
- For opportunity i, residual `r_i = y_i − p_i` with `p_i` the train-fit
  baseline. In stratum s with n1 exposed and n0 comparison opportunities,
  weight `w_s = n1·n0/(n1+n0)`. **Adjusted RD** =
  `Σ_s w_s (mean r exposed − mean r comparison) / Σ_s w_s`. **Raw RD**
  is the same formula with `y_i` in place of `r_i`.
- **Uncertainty:** session bootstrap (resample sessions with replacement,
  recompute over their strata, 10,000 replicates, seed `20261222`),
  percentile 95% CI. Day bootstrap the same way over days.
- **Permutation:** shuffle exposure labels within each primary stratum
  20,000 times (same seed), recompute adjusted RD; report the two-sided
  p and the one-sided p for RD ≥ observed.
- Equal-session and equal-day weighted RDs are reported beside the
  primary weighting.

## Verdict rules (fixed in advance)

Meaningful positive effect: adjusted RD ≥ **+0.03** (3 percentage points
more cross-type onsets after a repeated A).

- **Supported** only if all hold: adjusted RD ≥ +0.03; session-bootstrap
  95% CI entirely above 0; one-sided permutation p < 0.05; validation-only
  and test-only adjusted RDs both > 0; every leave-one-session-out and
  leave-one-day-out adjusted RD > 0; placebo (5,10] s adjusted RD <
  primary adjusted RD; cross-minus-same adjusted RD > 0; and the
  pair-exclusion estimates (below) all remain > 0.
- **Failed / refuted** (for the meaningful solicitation effect) if
  adjusted RD ≤ 0 and the session-bootstrap 95% CI upper bound < +0.03.
  This rules out a ≥ +0.03 lift on these labels; it is not by itself
  proof of the own-bout rival unless the same-type contrast also goes
  the rival's way.
- **Inconclusive** otherwise, including abstention above. A null with a
  CI covering +0.03 is inconclusive, not a refutation.

## Controls and attempts to disprove

All reported regardless of sign; none re-chooses the primary test.

1. **Dose:** adjusted RD for exactly-1 vs 0 and for ≥2 vs 0 (primary),
   plus the ordering of the three residual means. Solicitation predicts
   monotone increase; own-bout predicts flat or decreasing cross-type
   rates with dose.
2. **Latency profile:** adjusted RDs for B onsets in [0.5,1.0),
   [1.0,1.5), [1.5,2.0], (2,4], (4,8] s after offset. A reply-like
   effect should concentrate at short lag, not spread evenly.
3. **Placebo future:** B onset in (5,10] s after offset (subset with
   `A_offset + 10 s ≤ recording_duration`; n reported).
4. **Pre-window:** B onset in [A_offset − 10 s, A_offset − 5 s). A
   positive pre-window contrast of similar size indicts local
   co-activity or cluster annotation, not solicitation.
5. **Same-type outcome:** A-type onset in [0.5,2.0] s after offset, and
   cross-minus-same adjusted RD. Own-bout continuation predicts
   same-type up and cross-minus-same down.
6. **Exposure permutation** within strata (above).
7. **Local B-pool circular shifts:** shift every non-A signature onset in
   the session by +30 s and by +60 s modulo recording duration, exposure
   unchanged, recompute raw RD. Real raw RD should stand out from its
   shifted twins if timing, not session composition, carries it.
8. **Pair exclusions:** drop outcomes whose first B forms Nana–Yosefa
   with A; Neo–Dana with A; both; and drop Nana/Yosefa as A or B.
   Recompute adjusted RD each time.
9. **Overlap / clean-turn sensitivities:** (a) exclude A with any overlap
   from another signature whistle; (b) clean-turn only — no other
   signature onset during A or in [A_offset, A_offset + 0.5 s), and no
   same-type onset in [A_offset, first B onset) when B occurs.
10. **Influence:** leave-one-session-out, leave-one-day-out, and
    leave-one-type-out adjusted RD ranges; validation vs test separately;
    per-type counts and stratum contributions; counterexample sessions
    and types with the most negative contributions.
11. **Exploratory sensitivities (labelled exploratory, cannot rescue a
    failure):** run windows 5 s and 20 s; exposure thresholds ≥1 vs 0
    and ≥3 vs 0 at the 10 s window.
12. **B identity secondary:** among primary opportunities with a B in
    window, first B type. Train-fit `P(B|A)` vs `P(B|A, exposed)` with
    Laplace α = 1 over the six other types; held-out log-loss gain in
    bits per B opportunity with session-bootstrap CI, and top-1 accuracy
    for both. Solicitation with a specific addressee predicts a gain;
    generic arousal does not.
13. **Planted calibration:** 200 simulated held-out outcome sets,
    `y ~ Bernoulli(clip(p_i + δ·exposed, 0, 1))` for δ ∈ {0, +0.03,
    +0.05}, same strata/weights/baseline; report mean estimate, SD, and
    share of estimates ≥ +0.03. This states what the design could and
    could not detect.
14. **Independent recount:** a plain-loop, no-shared-code recount of
    eligible/exposed/comparison/outcome counts, strata, and raw RD from
    `labels.csv`, printed as PASS/FAIL against the main pipeline.
15. **Determinism:** fixed seed `20261222`; two runs must agree apart
    from runtime.

## Script and reproduction

The analysis script will be `experiments/h26_repetition_insistence.py`.
It must: verify the `labels.csv` SHA-256 above and refuse to score on a
mismatch; read only `labels.csv` from the export directory passed as its
argument; print the attrition funnel by split, primary counts, raw and
adjusted RDs with CIs and permutation p, every control above,
counterexamples, calibration, recount, and end with
`plan verdict: supported|failed|inconclusive` by the rules above.

```sh
python3 -I experiments/h26_repetition_insistence.py "$D/S01/classification-unbalanced"
```

where `$D` is the directory holding the OpenWhistle export outside the
repository (see the OpenWhistle section of
[experiments/README.md](README.md)). Needs numpy and pandas.

## Limits stated in advance

One pod, one site, one hydrophone; labels are signature types, not
verified callers or listeners; annotation is selective, so absence of a
B label is not silence and dense stretches may be labeled more
completely; the 0.400 s dead-time hides the shortest lags; validation and
test sessions served earlier questions. Even a supported result would be
a timing association among labeled types, not proof of intent, address,
or meaning, and would pass no REPLY progress check by itself. The next
decisive test after H26, whatever the verdict, is the same frozen
exposure on exhaustively detected continuous audio with localized
callers or an independent population.
