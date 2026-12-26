# H51 plan: same-type doublet and next-whistle timing (2026-12-25)

Preregistered before inspecting any H51 exposure–outcome relationship.
Data already looked at: H26/H37/H43 results and design (same S01 splits);
no H51 exposure counts or outcomes inspected before this plan.

## Question and prediction

Does signature whistle A that is the second of a clean same-type doublet
predict a different signature type B starting 0.5–2.0 s after A offset
more often than an isolated A? A two-call solicitation/emphasis account
predicts a positive lift; own-bout continuation predicts same-type
continuation instead and no cross-type lift; dense-stretch annotation
predicts any-label/placebo/pre-window rises too.

Distinct from H26 (≥2 same-type onsets in prior 10 s, i.e. A at least
third in a run, vs none) and H43 (regularity of two same-type IOIs
ending at A): H51 isolates exactly one recent same-type predecessor at
doublet spacing.

## Exposure, eligibility, outcome

- Caller/listener: labeled signature types on one hydrophone, not
  verified individuals; B is a different labeled type, not a verified
  receiver.
- Eligible A: signature type, finite onset/offset/SNR, offset>onset,
  onset ≥10 s into recording (prior window observed), offset+2.0 ≤
  recording duration, max overlap fraction with any other signature
  whistle <0.5 (all earlier boxes scanned).
- Exposed (doublet second): exactly one same-type onset in prior 10 s
  (onset−10, onset), and it lies 0.5–2.0 s before A onset; equivalently
  no same-type onset 2–10 s before A.
- Comparison (isolated): no same-type onset in prior 10 s.
- Dose bands (not in primary): single same-type predecessor 2–10 s
  before A; ≥2 same-type onsets in prior 10 s (H26-like run).
- Outcome: first different-type onset in [offset+0.5, offset+2.0] s.
- Prediction moment: A offset; only pre-offset information defines arms.

## Estimator, split, verdict

- Published splits: train fits no-exposure ridge-logistic baseline
  (A type, duration, SNR, session progress, other-type counts prior
  60/10 s, log time since cross-type, NSW prior 60 s); validation+test
  scored once as held-out.
- Primary: within session × A-type strata, harmonic-weight mean of
  (y−p) residual difference, exposed minus comparison (adjusted RD);
  raw within-stratum RD beside it. Meaningful lift RD ≥ +0.03.
- Uncertainty: session and day cluster bootstrap 95% CIs (10,000),
  within-stratum permutation p (20,000, two- and one-sided),
  equal-session/day RDs, leave-one-session/day/type-out.
- Abstain (inconclusive) if primary strata <30 sessions, <100 exposed,
  <100 comparison, or <20 outcomes.
- Supported: adjusted RD ≥+0.03, session CI lower >0, one-sided
  permutation p<0.05, and robustness bundle passes (both splits >0,
  LOO session/day >0, placebo and pre-window below primary, doublet
  dose residual above both other bands, density/phase baselines >0,
  any-label placebo below primary, cross-minus-same >0, pair
  exclusions >0).
- Failed: adjusted RD ≤0 and session CI upper <+0.03.
- Otherwise inconclusive.

## Controls to try to disprove it

Dose bands; continuous prior-same-count slope; latency bins
[0.5,1),[1,1.5),[1.5,2],(2,4],(4,8] s; placebo (5,10] s; pre-window
[−10,−5) s; same-type outcome and cross-minus-same; any-label
placebo/pre; B-pool circular shifts +30/+60 s; Nana–Yosefa and
Neo–Dana pair exclusions; no-overlap and clean-turn subsets;
duration/SNR-matched strata; density/session-phase/subtype/quadratic
baselines; first-B identity gain; planted-effect calibration;
exploratory doublet windows (0.5–1.0 s, 0.5–3.0 s) and outcome windows,
labelled exploratory and unable to rescue. Independent plain-loop
recount scanning all boxes for overlap. Two deterministic runs.

## Strongest limitation / next test

Selective annotation can manufacture or erase a doublet and a B;
types are not callers/listeners; missing label ≠ silence. Next:
frozen doublet exposure on exhaustively detected continuous audio
with localized callers, powered ≥80% at +0.03.

Source: S01 OpenWhistle classification-unbalanced, revision
1026daf811, labels.csv only, SHA-256 verified in script; no audio,
no redistribution. No discovery/progress change expected from timing
alone.
