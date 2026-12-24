# H42 · Does the most recent other type before A predict who answers A?

[T02](../theories/current/whistle-replies.md), 2026-12-24. Before this plan
I read H6 (transition identity gain resting on Neo→Dana and Nana→Yosefa),
H28 (direction adds nothing beyond unordered pair preferences, past activity
and each candidate's own recency), and H31–H33 results on
upstream/main `ac529c0`. No H42 outcomes inspected. The recordings and
held-out sessions have been used for earlier questions; no independent
replication is claimed. Plan-before-scoring order cannot be verified from
snapshot-pushed history (see record entry at submission).

## Distinctness from H6/H28

H6 forecast B from A alone (transition lifts vs session base rates). H28's
history model already contains each candidate's own recent activity and
recency, and its primary contrast was ordered vs unordered pair preference.
H42 asks a triadic question neither isolated: given A, does B tend to be
**P, the most recent other signature type heard before A started** — a
return to the previous partner — beyond A→candidate transition habits,
session-so-far candidate shares, and each candidate's own recent
activity/recency (the H28 history features, included in the baseline so
candidate recency alone cannot explain a partner effect)?

## Prediction

- **Unit / eligibility:** a labeled signature whistle A (seven `SW_*`
  types, S01 OpenWhistle classification-unbalanced revision `1026daf811`,
  `labels.csv` only) such that (i) a partner P exists: the most recent
  signature onset strictly before A's onset in the same session has type
  ≠ A and age ≤ 60 s; and (ii) a different-type B starts in
  [A offset + 0.5, A offset + 2.0] s; B is the first such onset. This is
  conditional on a B occurring; it forecasts B's identity among the six
  types ≠ A, not whether anyone whistles. Missing labels are not silence;
  types are not verified callers/listeners.
- **Prediction moment:** A offset. Predictors use only labels with onset
  before A onset (partner, session-so-far shares) or offset ≤ A offset
  (candidate activity), plus train-fitted quantities.
- **Baseline (train-fit conditional softmax over six candidates):**
  candidate intercept; A→candidate train transition log-rate (smoothed,
  from partner-eligible train opportunities); session-so-far candidate
  log-share; candidate log1p counts completed in prior 60 s and 10 s;
  candidate recency exp(−age of last completed candidate whistle / 2);
  candidate log1p session-so-far count. Ridge penalty 2·Σw² on all
  coefficients (as H28), L-BFGS-B.
- **Partner model:** baseline features plus one feature,
  1[candidate = P] · exp(−partner age / 10 s), refit on train with the
  same penalty. Frozen τ = 10 s; τ = 2 s, τ = 30 s and a plain
  1[candidate = P] indicator are labelled sensitivities.
- **Split:** fit on published train sessions only; score validation + test
  pooled once (primary), each split reported. Sessions whole.
- **Score:** mean log2 P_partner(B)/P_baseline(B) bits per held-out
  opportunity. Meaningful gain pre-registered at **≥ +0.05 bits**
  (≈3.5% geometric probability gain, H28's bar).
- **Support:** gain ≥ +0.05, session-bootstrap 95% CI lower bound > 0,
  and observed gain above the 97.5th percentile of the shuffled-partner
  control. **Fail:** session CI upper bound < +0.05. Otherwise
  inconclusive. Abstain (inconclusive) if held-out opportunities < 80 or
  sessions < 25.

## Controls to disprove it

- **Shuffled partner:** permute partner identity among held-out
  opportunities within the same session (fallback: within A type across
  sessions where a session has <2 opportunities), 1,000 draws, frozen
  coefficients; the partner feature must beat its own shuffle.
- **Placebo window:** first different-type onset in (A offset + 5,
  A offset + 10] s, same frozen models/features; a partner effect as
  large there as in [0.5, 2.0] s counts against a reply reading.
- **Pair exclusions:** drop opportunities with {A,B} = {Nana,Yosefa},
  {Neo,Dana}, and both (H6's carriers / confusable pair).
- **Clean-turn sensitivity:** no intervening signature onset between A
  offset and B onset.
- **Partner-age bands:** gain by partner age ≤2 s, 2–10 s, 10–60 s;
  observed B = P rate vs mean predicted P(B = P) (calibration), top-1
  accuracy baseline vs partner model, mean predicted probability of the
  actual B, multiclass Brier score.
- **Uncertainty:** session and day bootstrap (10,000 resamples, seed
  20261224) on frozen predictions; leave-one-session-out range;
  validation vs test separately.
- **Independent recount:** plain-loop recount of eligible opportunities,
  partner identity/age and B = P counts, separate code path.

## Strongest rival

Candidate activity/recency and annotation density: P was heard recently,
so P is simply an active type in a busy stretch, and busy stretches are
labelled more completely. The baseline's candidate recency/count features
and the shuffled-partner and placebo controls are aimed at this; they
cannot rule out selective annotation of the partner or of B, nor show
that any dolphin heard A. Dana/Shy are past individuals (H28), so their
labels cannot identify callers; pair exclusions only partly address this.

## Reproduce

```sh
python3 -I experiments/h42_partner_recency.py "$D/S01/classification-unbalanced"
```

Needs numpy/pandas/scipy. Verifies `labels.csv` SHA-256. Deterministic
apart from runtime. Ends with `plan verdict: supported|failed|inconclusive`.

Next decisive test: same frozen partner feature on exhaustively detected
continuous audio with localized callers, powered ≥80% at +0.05 bits, or an
independent population.
