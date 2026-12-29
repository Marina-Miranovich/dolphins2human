# H58 plan (T02): frozen H32 duration rule on wild any-whistle onsets (S02)

Written 2026-12-26 before downloading S02 or inspecting any S02
duration–outcome relationship. Track:
[T02 whistle replies](../theories/current/whistle-replies.md).

**Outcome relabel, first:** S02 contours have no signature-type labels,
so the outcome is **any other contour onset**, not a different-type
reply. A supported result may claim only "long contours predict
near-term whistling in the wild", never "reply", "answer", or hearing.

## Question and competing explanations

H32 (S01, inconclusive): long signature whistles (above type's train
upper duration tercile) were followed by a different type 0.5–2.0 s
after offset at adjusted RD +0.0259, below the +0.03 bar, with
dense-stretch annotation live. H58 asks whether the frozen duration
exposure transfers to wild bottlenose contours (S02 DCLDE 2011,
Palmyra + SoCal evaluation files) with the outcome honestly relabeled
any-whistle onset — the whales2human frozen-rule/new-population
technique. H43 rhythm cannot transfer (no same-type identity in S02).

- **Effort/solicitation transfer** predicts long contours are followed
  by any onset 0.5–2.0 s later more often than short contours,
  RD ≥ +0.03, both sites positive, short-lag latency peak.
- **Scale/annotation mismatch** (strongest rival): S02 .ann contours
  are traced fragments/harmonics with README median durations
  0.12–0.14 s in evaluation, far below S01 signature boxes
  (~0.7–1.0 s terciles). The frozen absolute cuts may leave almost no
  "long" arm. That outcome is itself the transfer answer at S01
  scale and triggers abstention below; it must not be rescued by
  refitting cuts on S02 (relative-tercile sensitivity is exploratory
  only, labelled as such).
- **Dense-stretch co-activity**: long contours sit in busy stretches
  where any onset is likelier before and after. Predicts pre-window
  and placebo elevation matching the primary and collapse under
  local-density matching.
- **Bout ending** predicts the opposite sign.

## Data already looked at (disclosure)

- Packet design (2026-12-25), H32 plan/result, H15 S02 ending-rule
  transfer (+3.8 pp eval, CI covering zero), experiments/README S02
  contour counts and median durations by group. No S02 file has been
  downloaded for H58 and no S02 duration–outcome table inspected.
  S02 evaluation files were scored by H1/H2/H4/H15/H27 for other
  questions; they are untouched by this exposure, not a virgin
  population.
- S01 labels.csv already local (SHA-256
  `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`).

## Sources and terms

S01 OpenWhistle classification unbalanced revision `1026daf811`,
CC BY 4.0 (freeze cuts only). S02 DCLDE 2011 (Roch et al. 2025,
doi:10.25921/wsnc-js16), 2011 annotations, research/education use,
no redistribution; fetched with `experiments/fetch_dclde.py` into a
directory outside the repo, every .ann verified against the
downloaded `manifest-2011.csv` SHA-256s. Development files are used
only to verify the .ann pipeline parses (contour counts vs the
experiments/README table: dev palmyra 1542, dev socal 1666, eval
palmyra 2170, eval socal 1805), never to tune cuts or thresholds.

## Frozen exposure

H32's exact exposure is within-type train terciles; S02 has no types,
so the frozen adaptation fixed here is H32's overall-tercile form:
lower/upper cuts are the 1/3 and 2/3 quantiles of duration among
H32-eligible S01 **train** signature whistles (seven SW types,
onset ≥10 s, offset+2 ≤ recording duration, finite SNR, excluding A
overlapped ≥50% of the shorter box by another signature whistle).
The script computes and prints the cuts from S01 train only.
Long: duration > upper cut. Short: ≤ lower cut. Middle: dose only.

## Unit, eligibility, outcome (S02 evaluation)

- Unit: one eligible .ann contour A in an evaluation file
  (Palmyra/SoCal reported separately and pooled). Files are the
  uncertainty clusters (6 evaluation files expected); contours in a
  file are not independent.
- Caller/listener: unknown. Contours are not verified individuals,
  signature types, or even whole whistles (fragments/harmonics).
- Eligible A: ≥2 nodes, span (last−first node time) ≥0.05 s,
  onset ≥10 s, offset+2.0 ≤ file span bound (maximum contour offset
  in the file; wav durations not downloaded), and no other contour
  overlapping A by ≥50% of the shorter span (H32 analogue; removes
  most harmonic duplicates).
- Outcome: 1 if any other contour onset in
  `[A_offset+0.5, A_offset+2.0]` s, same file.
- Prediction moment: A offset.

## Estimator and uncertainty

Within-file strata: RD = weighted mean over files of
(long rate − short rate), weights n_long·n_short/(n_long+n_short),
files with both arms only; raw pooled rates beside it. File-cluster
bootstrap 10,000 (seed 20261226) percentile 95% CI, pooled and by
site (site CIs over ~3 files are crude and labelled so). Exposure
permutation within file 20,000, two-sided and one-sided p.
Equal-file RD and leave-one-file-out range reported.

## Verdict rules

Meaningful RD ≥ +0.03 (H32 bar, frozen).
- **Abstain → inconclusive** if <4 evaluation files parse, or
  <200 long or <200 short eligible contours in either site, or
  <20 primary outcomes pooled. Abstention from a tiny long arm is
  reported as "frozen S01-scale cuts do not transfer", not as
  evidence about relative duration.
- **Supported** only if not abstained, pooled RD ≥+0.03, file CI
  >0, both site RDs >0, pre-window RD < primary, density-matched
  RD >0, shuffled-duration null centred near zero.
- **Failed** if not abstained, RD ≤0 and CI upper <+0.03.
- Inconclusive otherwise.

## Controls and disproof attempts

All reported regardless of sign.
1. Dose: middle vs short, long vs short ordering.
2. Continuous slope per +0.5 s duration, within-file demeaned.
3. Latency [0.5,1),[1,1.5),[1.5,2],(2,4],(4,8] s.
4. Placebo future (5,10] s; pre-window [offset−10, offset−5) s.
5. Local-density matching: strata file × prior-60 s contour-rate
   band (0, (0,5], >5 onsets/min, fixed here), weighted RD.
6. Shuffled durations within file, 999 draws: null RD distribution.
7. Leave-one-file-out; per-file and per-site counts/rates;
   counterexample files.
8. Sensitivities (cannot rescue): no-overlap-at-all A; span ≥0.2 s
   (H15 eligibility); S02-relative duration terciles within site
   (exploratory, not the frozen rule); development files scored
   with the same frozen cuts (labelled, not primary).
9. Positive control that S02 contours carry signal: H15's frozen
   ending rule on S02 evaluation (+3.8 pp, README table), cited,
   not recomputed.
10. Independent plain-loop recount of eligible/long/middle/short/
    outcomes/weighted RD from raw .ann nodes; exact match required.
11. Determinism: two runs identical apart from runtime.

## Reproduction

```sh
python3 -I experiments/fetch_dclde.py --out "$D/S02"
python3 -I experiments/h58_duration_transfer.py \
  "$D/S01/classification-unbalanced" "$D/S02"
```

Needs numpy/pandas. Verifies S01 labels.csv SHA-256 and every S02
.ann against manifest-2011.csv. Ends
`plan verdict: supported|failed|inconclusive`.

## Progress bar

No change: any-onset timing in unlabelled wild contours passes no
REPLY check. `assets/progress.json` not edited for H58.
