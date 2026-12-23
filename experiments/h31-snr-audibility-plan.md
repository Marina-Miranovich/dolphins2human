# H31 plan (T02): does a louder (higher-SNR) signature whistle predict another type next?

Written 2026-12-23 before inspecting any relationship between the H31 SNR
exposure defined below and a following whistle. Track:
[T02 whistle replies](../theories/current/whistle-replies.md). This plan is
the first commit on the research branch.

## Question and competing explanations

Does a high-SNR signature whistle A predict a different signature type B
starting 0.5–2.0 s after A ends more often than a low-SNR A, beyond
session, A type, local activity, A duration, and each type's own habits?

- **Audibility / proximity-to-group** predicts a positive lift: a whistle
  that arrives at the hydrophone with high SNR is plausibly louder or
  closer to the group, so more likely to be heard and answered, with a
  dose pattern (low < middle < high SNR tercile) and a short-lag peak.
- **Annotation / detection bias** (strongest rival) predicts the same
  positive sign for a different reason: clear, high-SNR clips and their
  neighbours are preferentially labeled, so a labeled B is more likely to
  exist near a high-SNR A even if no dolphin answered. This rival also
  predicts elevated any-label rates in placebo and pre-windows and higher
  SNR among the B labels that follow.
- Other rivals: slow SNR drift / shared recording conditions within a
  session (good minutes label everything), A closer to the hydrophone but
  not necessarily closer to other dolphins, local co-activity, the
  0.400 s inter-onset dead-time in the labels, confusable or
  double-labeled pairs (Nana/Yosefa, Neo/Dana), and A duration or
  repetition differences between loud and quiet whistles.

Because the strongest rival predicts the same sign, a positive primary
contrast alone cannot support audibility; the verdict rules below require
the annotation-bias probes to fail to explain it.

## Data already looked at (disclosure)

- Repository summaries and results through H27 were read before choosing
  H31, including H6/H10/H14/H16/H17/H21 (reply timing and power), H24
  (ending-drop cue, failed), H26 (repetition insistence, inconclusive),
  and H27 (wild whistle-ending expansion, inconclusive). Open PRs claim
  H28 (whistle order), H29 (continuous-audio turn-taking peak), and H30
  (Oltremare training context); their titles/summaries were seen, and H31
  does not duplicate them. No prior test scored A's SNR as the exposure
  for a following cross-type onset; SNR entered H24/H26 only as a
  baseline covariate.
- The S01 OpenWhistle classification (unbalanced) export, revision
  `1026daf811`, was already downloaded outside the repository for
  H24/H26: `labels.csv` SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`.
  H31 needs `labels.csv` only.
- No H31 exposure–outcome table, count, model, or plot has been inspected.
  The SNR tercile exposure, the 0.5–2.0 s outcome window, the estimator,
  and the verdict rules below are fixed by this plan, not chosen from H31
  outcomes. The outcome window matches H6/H16/H24/H26.
- Validation and test sessions were used by earlier experiments for other
  questions. They are held out from fitting H31's baseline and SNR
  thresholds and from choosing the H31 exposure, window, estimator, and
  verdict rules, but this is not a fresh population and not biological
  replication.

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
  session. One hydrophone cannot show that a particular dolphin heard A,
  and A's SNR at the hydrophone is not A's loudness at any dolphin.
- **Prediction moment:** A's labeled offset. SNR, duration, and history
  features are known by then; nothing after offset is used as a predictor.
- **What is predicted:** whether at least one B ≠ A onset falls in the
  outcome window, and secondarily which B starts first.

## Exposure, outcome, eligibility, abstention

- **Exposure (SNR audibility):** SNR terciles are frozen from **train
  sessions only, within A type**: for each signature type, the 1/3 and
  2/3 quantiles of SNR among eligible train opportunities of that type.
  **Exposed:** A SNR above its type's upper tercile cut. **Comparison:**
  A SNR at or below its type's lower tercile cut. The middle tercile is
  excluded from the primary contrast and used only in the dose secondary.
  Within-type cuts prevent the exposure from merely naming loud types.
  **Fallback, fixed now:** if a type has fewer than 90 eligible train
  opportunities or its two cuts are not strictly increasing, that type
  uses the overall (all-type) train tercile cuts instead; the script
  reports which types, if any, used the fallback. No cut is chosen from
  validation/test data or from outcomes.
- **Primary outcome:** 1 if any labeled signature type B ≠ A has an onset
  in `[A_offset + 0.5 s, A_offset + 2.0 s]`, else 0. The 0.5 s lower
  bound avoids the 0.400 s label dead-time and most double-label overlap;
  the 2.0 s upper bound matches H6's reply window and H16's post-offset
  peak.
- **Eligible A:** one of the seven signature types (`SW_Dana`, `SW_Luna`,
  `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Shy`, `SW_Yosefa`); finite onset
  and offset with offset > onset; `A_onset ≥ 10 s` so the history windows
  are inside the recording; `A_offset + 2.0 s ≤ recording_duration` so
  the full outcome window is inside the recording; known split, session,
  and day; finite duration and finite SNR.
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
  onset in window", never "a dolphin answered". This caveat is the
  strongest rival here, not a footnote.

## Split and baseline

- Published OpenWhistle splits, sessions kept whole: **train** sessions
  fit the SNR tercile cuts and the baseline only; **validation + test**
  sessions are scored once, pooled, under this plan. Validation-only and
  test-only estimates are reported as a consistency check, never used to
  re-choose anything.
- **Baseline:** ridge logistic regression fit on train eligible
  opportunities (all SNR terciles, SNR itself not a feature) predicting
  the primary outcome from information available by A offset: A-type
  indicators, A duration, session progress
  (`A_onset / recording_duration`), other-type onset count in the prior
  60 s, same-type onset count in the prior 10 s (repetition), same-type
  onset count in `[A_onset − 60 s, A_onset − 10 s)`, log time since the
  last cross-type onset capped at 300 s with a none-yet indicator, and
  cross-type onset count in the prior 10 s. Features are standardized
  with train means/SDs; ridge penalty fixed at λ = 1.0 on standardized
  features (intercept unpenalized). No threshold or feature is tuned on
  validation/test.
- The same feature set and fitting rule are refit on train for each
  control outcome (latency bins, placebo, pre-window, same-type,
  any-label), so every adjusted contrast is beside its own no-exposure
  baseline.
- Baseline quality on held-out data (log-loss, Brier, mean predicted vs
  observed) is reported beside intercept-only and A-type-only baselines.

## Primary estimator and uncertainty

- **Primary strata:** held-out `session × A-type` strata containing at
  least one exposed and one comparison opportunity. Opportunities in
  strata without both arms are counted and reported but do not enter the
  primary contrast. Within-session strata also absorb slow session-level
  SNR drift and shared recording conditions.
- For opportunity i, residual `r_i = y_i − p_i` with `p_i` the train-fit
  baseline. In stratum s with n1 exposed and n0 comparison opportunities,
  weight `w_s = n1·n0/(n1+n0)`. **Adjusted RD** =
  `Σ_s w_s (mean r exposed − mean r comparison) / Σ_s w_s`. **Raw RD**
  is the same formula with `y_i` in place of `r_i`.
- **Uncertainty:** session bootstrap (resample sessions with replacement,
  recompute over their strata, 10,000 replicates, seed `20261223`),
  percentile 95% CI. Day bootstrap the same way over days.
- **Permutation:** shuffle exposure labels within each primary stratum
  20,000 times (same seed), recompute adjusted RD; report the two-sided
  p and the one-sided p for RD ≥ observed.
- Equal-session and equal-day weighted RDs are reported beside the
  primary weighting.

## Verdict rules (fixed in advance)

Meaningful positive effect: adjusted RD ≥ **+0.03** (3 percentage points
more cross-type onsets after a high-SNR A).

- **Supported** only if all hold: adjusted RD ≥ +0.03; session-bootstrap
  95% CI entirely above 0; one-sided permutation p < 0.05; validation-only
  and test-only adjusted RDs both > 0; every leave-one-session-out and
  leave-one-day-out adjusted RD > 0; placebo (5,10] s adjusted RD <
  primary adjusted RD; pre-window adjusted RD < primary adjusted RD;
  cross-minus-same adjusted RD > 0; the pair-exclusion estimates (below)
  all remain > 0; dose residual means are ordered low ≤ middle ≤ high;
  and the local-labeled-density-adjusted estimate (control 13) remains
  > 0. Even then the claim is "high SNR predicts a following labeled
  cross-type onset beyond the stated rivals", not proof that a dolphin
  heard or answered A.
- **Failed / refuted** (for the meaningful audibility effect) if
  adjusted RD ≤ 0 and the session-bootstrap 95% CI upper bound < +0.03.
  This rules out a ≥ +0.03 lift on these labels; it does not rule out
  smaller effects or effects in exhaustively annotated audio.
- **Inconclusive** otherwise, including abstention above. A null with a
  CI covering +0.03 is inconclusive, not a refutation. A positive primary
  contrast that the annotation-bias probes plausibly explain is also
  inconclusive for audibility, however large it is.

## Controls and attempts to disprove

All reported regardless of sign; none re-chooses the primary test.

1. **Dose:** adjusted RD for middle vs low and high vs low (primary),
   plus the ordering of the three residual means. Audibility predicts
   monotone increase; annotation bias can also produce a gradient, so
   dose alone decides nothing.
2. **Continuous SNR secondary:** within-stratum contrast per +10 dB of A
   SNR (residual-on-SNR slope, stratum-demeaned), reported beside the
   tercile contrast.
3. **Latency profile:** adjusted RDs for B onsets in [0.5,1.0),
   [1.0,1.5), [1.5,2.0], (2,4], (4,8] s after offset. A reply-like
   effect should concentrate at short lag; annotation bias should spread
   more evenly.
4. **Placebo future:** B onset in (5,10] s after offset (subset with
   `A_offset + 10 s ≤ recording_duration`; n reported).
5. **Pre-window:** B onset in [A_offset − 10 s, A_offset − 5 s). A
   positive pre-window contrast of similar size indicts local
   co-activity or cluster annotation, not audibility.
6. **Same-type outcome:** A-type onset in [0.5,2.0] s after offset, and
   cross-minus-same adjusted RD.
7. **Exposure permutation** within strata (above).
8. **Local B-pool circular shifts:** shift every non-A signature onset in
   the session by +30 s and by +60 s modulo recording duration, exposure
   unchanged, recompute raw RD. Real raw RD should stand out from its
   shifted twins if timing, not session composition, carries it.
9. **Pair exclusions:** drop outcomes whose first B forms Nana–Yosefa
   with A; Neo–Dana with A; both; and drop Nana/Yosefa as A or B.
   Recompute adjusted RD each time.
10. **Overlap / clean-turn sensitivities:** (a) exclude A with any overlap
    from another signature whistle; (b) clean-turn only — no other
    signature onset during A or in [A_offset, A_offset + 0.5 s), and no
    same-type onset in [A_offset, first B onset) when B occurs.
11. **Influence:** leave-one-session-out, leave-one-day-out, and
    leave-one-type-out adjusted RD ranges; validation vs test separately;
    per-type counts and stratum contributions; counterexample sessions
    and types with the most negative contributions.
12. **Exploratory sensitivities (labelled exploratory, cannot rescue a
    failure):** overall (not within-type) train terciles; median split;
    top vs bottom quartile; outcome windows [0.5,1.0] s and [0.5,4.0] s.
13. **Annotation-bias probes (the strongest rival):**
    (a) any-signature-label onset rate (same or different type) in the
    placebo (5,10] s and pre-window [−10,−5) s windows, high vs low SNR;
    (b) mean SNR of the first B label in the primary window after high-
    vs low-SNR A, and of labels in the placebo window;
    (c) refit the baseline adding local labeled density (all labeled
    onsets, any type including non-signature, in the prior 60 s and
    prior 10 s) and recompute the primary adjusted RD;
    (d) session-median SNR of labeled whistles as a session-quality
    covariate in the baseline, recompute. If the primary contrast is
    matched by placebo/pre-window any-label contrasts or collapses under
    (c)/(d), annotation bias remains a live explanation and audibility
    is not supported.
14. **B identity secondary:** among primary opportunities with a B in
    window, first B type. Train-fit `P(B|A)` vs `P(B|A, exposed)` with
    Laplace α = 1 over the six other types; held-out log-loss gain in
    bits per B opportunity with session-bootstrap CI, and top-1 accuracy
    for both. Audibility to a specific addressee predicts a gain;
    generic clarity does not.
15. **Planted-effect calibration:** simulate outcomes on the held-out
    primary strata with planted RDs 0, +0.03, +0.05 added to baseline
    probabilities for exposed opportunities; report recovered mean
    estimates, SDs, and how often a true +0.03 clears the +0.03 estimate
    bar.
16. **Independent recount:** a plain-loop recount of eligible, exposed,
    middle, comparison, outcome, strata, and raw RD counts, written
    separately from the vectorized path; must match exactly.
17. **Determinism:** two full runs identical apart from runtime.

## Reproduction

Export S01 classification-unbalanced outside the repository (see
experiments/README.md OpenWhistle section), then:

```sh
python3 -I experiments/h31_snr_audibility.py "$D/S01/classification-unbalanced"
```

Needs numpy and pandas. The script verifies the `labels.csv` SHA-256,
prints attrition, thresholds, primary and control contrasts, calibration,
and the recount, and ends with `plan verdict: supported|failed|inconclusive`.

## Progress bar

No progress change is expected: a timing association alone passes no
REPLY check, and an inconclusive or failed result changes nothing.
`assets/progress.json` is not edited for H31.
