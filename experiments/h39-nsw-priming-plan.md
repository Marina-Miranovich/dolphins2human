# H39 plan (T02): does a non-signature whistle prime a reply?

Written 2026-12-24 before inspecting any relationship between the H39
non-signature-priming exposure defined below and a following whistle.
Track: [T02 whistle replies](../theories/current/whistle-replies.md).
This plan is the first commit on the research branch.

## Question and competing explanations

Does a signature whistle A preceded by at least one non-signature
whistle (NSW_1/2/3) onset in the prior 5 s predict a different
signature type B starting 0.5–2.0 s after A ends more often than an A
with no NSW onset in the prior 60 s, beyond session, A type, local
signature activity, A duration, A SNR, longer-run history, and habits?

- **NSW priming / social arousal** predicts a positive lift: a recent
  non-signature whistle marks an engaged exchange, so another type
  should start soon after A, with dose rising in prior-5 s NSW count,
  recency gradient (5 s > 5–60 s > none), and a short-lag peak.
- **Annotation density / dense-stretch labeling** (strongest rival):
  NSW labels are concentrated in well-annotated stretches (H11:
  coverage 0.667 vs 0.285 labeled/min in sessions with vs without NSW;
  NSW_1 self-neighbors 0.719). A recent NSW may simply mark a stretch
  where annotators labeled everything, including B. It predicts
  any-label placebo and pre-window elevation, same-type elevation
  matching cross-type, and neighbour SNR clustering.
- **Total local activity**: NSW onsets cluster with signature activity;
  the baseline adjusts for prior signature counts, and an
  activity-matched sensitivity is required for support.
- Other rivals: NSW as copy/double-label of a signature contour
  (H7/H10; NSW_1 nearest Dana), session phase, A duration/SNR/subtype
  mix (H32 duration RD +0.0259), repetition (H26), bout structure
  (H33/H38), 0.400 s label dead-time, confusable pairs
  (Nana/Yosefa, Neo/Dana).

Distinctness: H11 described when/where NSW happen; H13 tested NSW_1
bout onsets after SW_Dana. Neither tested a recent NSW as exposure for
a following cross-type signature onset. H39 duplicates none of
H24/H26/H31–H38.

## Data already looked at (disclosure)

- Repository summaries through H33 on upstream `main` (`ac529c0`),
  plus H34–H38 results from parallel local branches (pitch height
  failed; FM extent, net sweep, same-type re-entry, chorus diversity
  inconclusive). No NSW-priming exposure test exists.
- S01 OpenWhistle classification unbalanced revision `1026daf811`
  export already downloaded outside repo: `labels.csv` SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`.
  H39 needs `labels.csv` only; no audio, no redistribution.
- No H39 exposure–outcome table/count/model inspected. Validation/test
  were used by earlier experiments for other questions; held out from
  H39 fitting/choices, not a fresh population.

## Source

S01 OpenWhistle (Mustun et al., Dolphin Reef, Eilat), classification
unbalanced, revision `1026daf811`, CC BY 4.0; see
[sources/S01-openwhistle.md](../sources/S01-openwhistle.md).

## Unit, caller, listener, prediction moment

- Unit: one eligible labeled signature whistle A. Sessions primary
  unit of uncertainty; days checked.
- Caller: labeled signature type A, not a verified individual.
- Listener: any other labeled signature type B ≠ A same session. One
  hydrophone cannot show hearing; a labeled gap is not silence, and
  NSW caller identity is unknown.
- Prediction moment: A offset. Prior NSW, duration, SNR, history known.
- Predicted: any B onset in window; secondarily first B type.

## Exposure, outcome, eligibility, abstention

- Exposed (NSW-primed): ≥1 NSW_1/2/3 onset in `[A_onset−5, A_onset)` s.
- Comparison (no recent NSW): no NSW onset in `[A_onset−60, A_onset)` s.
- Middle/dose bands: NSW in [−60,−5) only (recency control); prior-5 s
  NSW count 0 / 1 / ≥2 dose; continuous log time since last NSW onset.
- Outcome: 1 if any B ≠ A onset in `[A_offset+0.5, A_offset+2.0]` s.
- Eligible A: seven signature types; finite onset/offset, offset>onset;
  onset ≥60 s (full comparison window observed); offset+2 ≤ recording
  duration; known split/session/day; finite duration and SNR.
- Overlap primary: exclude A if another signature whistle overlaps A's
  box by ≥50% of shorter box; sensitivities remove lesser overlaps.
- Abstain/inconclusive if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes. Missing B/NSW label ≠ silence.

## Split and baseline

Published splits, sessions whole: train fits baseline; validation+test
scored once pooled; each separately as consistency. Baseline ridge
logistic (λ=1.0 standardized, intercept unpenalized) on train eligible
all arms, NSW-recency terms excluded, predicting outcome from A type,
A duration, A SNR, session progress, prior-60 s other-type count,
same-type count, and longer-run history in [−300,−60) s: other-type,
same-type, and NSW counts. Primary contrast within session × A-type
strata: adjusted RD = weighted mean of (outcome − baseline) difference
between arms; raw within-stratum RD beside it.

## Verdict rules (frozen)

- **Supported**: adjusted RD ≥ +0.03, session-bootstrap 95% CI above 0,
  dose/recency ordered, cross-minus-same > 0, activity-matched and
  pair-exclusion sensitivities positive, placebo/pre-window/any-label
  probes failing to explain it.
- **Failed**: adjusted RD ≤ 0 and session CI upper bound < +0.03.
- **Inconclusive**: otherwise, including abstention minima unmet.
- Permutation p (within-stratum label shuffles), session and day
  bootstrap CIs, validation/test split, leave-one-session/day/type.

## Controls intended to disprove

Dose by prior-5 s NSW count; recency band [−60,−5); continuous
log-time-since-NSW slope; NSW-type split (NSW_1 only vs NSW_2/3);
latency windows [0.5,1), [1,1.5), [1.5,2], (2,4], (4,8]; placebo
(5,10] s; pre-window before A; same-type outcome and cross-minus-same;
any-label placebo; B-pool time shifts +30/+60 s; pair exclusions
(Nana/Yosefa, Neo/Dana, both, as A-or-B); no-overlap and clean-turn;
density/session-phase/subtype sensitivities; activity-matched strata;
duration/SNR matching; first-B duration/SNR clustering; identity gain
(first B type log-loss vs baseline); planted +0.03 calibration;
independent plain-loop recount scanning all earlier boxes for overlap;
two deterministic runs.

## Strongest limitation and next decisive test

NSW labels mix unknown callers, possible copies/double-labels, and
annotator coverage; types on one hydrophone, missing labels are not
silence. Next: same frozen exposure on exhaustively detected
continuous audio with localized callers, powered ≥80% at +0.03,
any-label placebo preregistered.
