# H49 · Does an identified receiver respond after an identified sender whistles?

Track T02 (whistle replies), 2026-12-24. **Status: preregistered design;
test not yet runnable.** No ledgered source currently provides continuous
audio with caller localization/identification for both sender and receiver
(audit below), so this PR delivers the frozen protocol and a recalculated
power analysis, and abstains from any biological claim. Signature *types*
on one hydrophone (H6–H48) are explicitly **not** identified dolphins and
must not be substituted.

Data already looked at: H6/H10/H14/H16/H17/H21/H28/H29 plans and results,
SOURCES.md and sources/S01–S12, theories/current/whistle-replies.md.
No identified-receiver outcome data have been seen; no test set exists yet.

## 1. Recordings and detection validation

- Continuous (not clip-extracted) recordings, full sessions, sample rate
  ≥96 kHz, with a synchronized multi-hydrophone array (≥4 hydrophones,
  known geometry, clock sync ≤0.1 ms) **or** animal-borne acoustic tags /
  photo-ID + localization of equivalent caller-assignment accuracy.
  Overlapping whistles must be retained, never suppressed by
  non-maximum suppression across callers.
- Detector (any architecture) is developed/tuned **only** on development
  sessions (below). Before the test sessions are touched, validate on
  manually checked portions of development sessions: ≥2 h total,
  stratified to include ≥30 min with overlapping whistles, ≥30 min quiet
  (no whistles by manual scan), and the full SNR range. Two annotators,
  blind to detector output and to each other, mark onset/offset/caller;
  disagreements adjudicated by a third. Report inter-annotator agreement.
- Frozen acceptance targets on the manual portions: whistle recall ≥0.90
  overall and ≥0.80 for overlapping whistles; precision ≥0.90; onset
  timing median absolute error ≤50 ms; caller-assignment accuracy ≥0.90
  among detected whistles with a confident manual caller. If targets are
  missed, the test abstains (detector not adequate), it does not proceed
  with relaxed thresholds.
- Missed detections are reported per stratum (overlap/quiet/SNR/caller),
  and the primary analysis is repeated with recall-weighted sensitivity
  bounds (worst case: all missed receiver whistles in response windows
  vs all outside) to show whether conclusions could flip.

## 2. Eligible sender call, receiver, response

- **Sender call (eligible):** a whistle localized to identified dolphin S
  with assignment posterior ≥0.90, onset/offset marked, not flagged
  merged-contour or copy (below), with ≥10 s of continuous recording
  before onset and ≥10 s after offset in the same session, and no other
  eligible sender call by S in the prior 10 s (one event per sender bout
  onset; later calls are secondary/sensitivity only).
- **Receiver:** one identified dolphin R ≠ S, known present in the
  recording area for the whole [−10 s, +10 s] window (tag, photo-ID, or
  localization track), chosen by a frozen rule before outcomes are seen:
  the nearest identified non-sender at sender onset; ties broken by
  lowest animal ID. If no receiver is verifiably present, the event is
  ineligible (counted, not silently dropped). One receiver per event;
  all-pairs analysis is a labelled sensitivity.
- **Response window:** receiver whistle **onset in (offset+0.5 s,
  offset+2.0 s]**. Justification: H16 found the cross-type timing peak at
  0.5–1.0 s post-offset on labels; 0.5 s lower bound excludes most
  simultaneous/overlap continuation and merged-contour artefacts; 2.0 s
  upper bound matches H24–H48 windows, keeping results comparable.
  Latency bins [0,0.5), [0.5,1), [1,1.5), [1.5,2], (2,4], (4,8] are
  reported, but only the frozen window decides the verdict.
- **Response:** ≥1 whistle localized to R (posterior ≥0.90) with onset in
  the window, not flagged merged/copy/uncertain. Binary per event.
- **Flags (excluded from primary, counted and reported, sensitivity
  includes them):** uncertain identity (posterior <0.90 for S or R
  whistle), merged contour (two callers' contours inseparable in
  time–frequency), possible copy (R whistle matching S's signature type
  contour within frozen similarity threshold — copies are analysed
  separately, never counted as confirmed replies), overlapping sender
  call by a third dolphin in the window, recording dropout/clipping.
- Ambiguous/missing events are tabulated by reason at every stage
  (detected → localized → eligible → analysed); missing is never treated
  as silence or non-response.

## 3. Directional prediction and meaningful effect

Prediction (directional, frozen): the receiver's response probability in
the window after an eligible sender call is **higher** than the same
receiver's baseline probability in matched control windows (below), by a
true **risk difference +0.05** (e.g. 0.08 → 0.13), with a supported bar
of estimate **≥ +0.03** (the H24–H48 label-level meaningful bar) plus CI
excluding 0. The bar is deliberately below the assumed true effect:
powering for estimate ≥ +0.05 at a true +0.05 succeeds only ~55% of the
time at any size, so the earlier draft's 80% figure was power for
significance alone, not for its own success rule (maintainer review,
2026-12-26). Power in §6 simulates only the reduced-form primary effect
rule (estimate ≥ +0.03 AND 95% CI excludes 0), omitting the adjustment
model, control-window matching, and the gated §4 controls.

Baseline model (fitted on development sessions only, frozen): receiver's
own whistle rate in session, time since receiver's last whistle, receiver
bout state, total group whistle rate in prior 60 s, session phase,
sender–receiver distance band, and context/activity code if available.
Primary estimand: adjusted risk difference (response minus control),
clustered by session and sender–receiver pair.

Verdict rules (frozen): **supported** if all of the following hold:
(a) detection targets (§1) are met; (b) primary-window adjusted RD
≥ +0.03 and its 95% CI (session+pair cluster bootstrap) excludes 0;
and (c) all gated §4 controls pass — mandatory pre-window control
`(onset−2.0 s, onset−0.5 s]` has adjusted RD strictly below the
primary-window adjusted RD (`pre-window RD < primary RD`), circular
time-shift passes (observed RD > 97.5th percentile of 999 shifts),
placebo window `(5, 10] s` passes, and pair/session heterogeneity
passes (all leave-one-pair-out and leave-one-session-out RDs remain
positive). Role-swap is reported, not gated: a genuine two-way
exchange makes both directions positive, and a near-zero gate would
fail it; under no effect the old |RD| < 0.02 gate also false-misses
~18% at headline size (simulated). **Failed** if detection targets
(§1) are met and primary-window adjusted RD ≤ 0 with 95% CI upper
bound < +0.03. Otherwise **inconclusive** (including when the primary
RD passes but any gated §4 control fails). This PR's own verdict is
**proposal**: design ready, test not yet runnable. Any threshold
change after seeing test outcomes relabels the work exploratory.

## 4. Controls preserving rates and bout structure

1. **Matched control windows (primary baseline):** for each event,
   control windows for the same receiver in the same session, ≥60 s from
   any eligible sender call, matched on session phase (±10 min) and
   prior-60 s group rate (nearest neighbour, frozen caliper); response
   scored identically.
2. **Pre-window control (gated, mandatory for supported):** score
   receiver whistle onset in `(onset−2.0 s, onset−0.5 s]` relative to
   sender onset with the identical matched-control and adjustment
   pipeline. For a **supported** verdict (§3), the pre-window adjusted
   RD must be strictly below the primary-window adjusted RD
   (`pre-window RD < primary RD`); otherwise the test cannot be
   supported. Report pre-window RD and its 95% CI alongside the primary
   window.
3. **Direction reversal (reported, not gated):** swap sender/receiver
   roles and rerun the identical pipeline; report the swapped RD and
   the asymmetry (`primary − swapped`). Both directions positive is
   evidence of two-way exchange, not a failure.
4. **Circular time-shift (gated):** shift the receiver's whole whistle
   train within the session by a random offset in ±[30, 300] s
   (wrap-around), preserving receiver rate, bout structure and
   inter-onset intervals; 999 shifts, frozen seed; sender events fixed.
   Observed RD must exceed the 97.5th percentile of shift RDs for
   support (§3).
5. **Placebo windows (gated):** `(5, 10] s` post-offset scored
   identically; elevation there comparable to the primary window counts
   against a reply interpretation (shared activity) and withholds
   support (§3).
6. **Pair/session heterogeneity (gated):** leave-one-pair-out and
   leave-one-session-out RD ranges reported; no single pair/session may
   be solely responsible for a supported verdict (all leave-one-pair-out
   and leave-one-session-out RDs must remain positive, §3).

## 5. Holdout discipline

Entire sessions (whole recordings/days) are split before any tuning:
development sessions for detector training, manual validation, baseline
fitting and threshold setting; test sessions sealed until protocol,
detector, code and thresholds are frozen and this plan is committed.
Test sessions are scored **once**. Session is the minimum split unit;
if sessions share a day/conditions, split by day. Animals may appear in
both splits only if pair-level clustering is modelled; a fully
animal-disjoint split is preferred and reported if achieved.
Report: effect + CI, counts at whistle/event/pair/session/animal level,
missed detections (§1), ambiguous/missing by reason (§2), control
results, and counterexamples (pairs/sessions with negative RD).

## 6. Power analysis (recalculated for this design)

`experiments/h49_power_analysis.py` simulates a **reduced form** of this
design — binary paired response/control windows, baseline rate, +RD
effect, random intercepts for session and sender–receiver pair (latent
ICC), session-cluster-robust SE. It evaluates **only the primary effect
rule** (estimate ≥ +0.03 AND 95% CI excludes 0) and **omits** the
adjustment model, control-window matching, and all gated §4 control
checks (pre-window `pre-window RD < primary RD`, circular time-shift,
placebo window, and leave-one-out heterogeneity). Session/pair
intercepts also largely cancel in paired response-minus-control
differences, so clustering barely moves the required size. Because the
full protocol additionally requires all gated §4 controls and detection
targets to pass, treat these reduced-form sample sizes as lower bounds
pending pilot data. Grid: baseline 0.05/0.08/0.12,
true effect 0.03/0.05/0.08 (0.03 rows are inestimable: success ≤ ~50%
when true effect equals the bar), ICC 0.02/0.05/0.10, events/session
20/40. Headline (baseline 0.08, true effect +0.05, ICC 0.05,
20 events/session): **80% reduced-form primary-rule power at 35
sessions / 700 eligible sender events; 90% at 45 sessions / 900
events** (1000-rep recheck at 35: 0.878). Role-swap null false-miss of
the old gate at 35 sessions: 0.178. Recruitment stops only
at the preregistered eligible-event count from this table; interim
outcome peeking is prohibited (attrition counts only).

## Feasibility audit of ledgered sources (2026-12-24)

| Source | Continuous audio | Caller ID / localization | Manual overlap+quiet annotation | Access | Verdict for H49 |
|---|---|---|---|---|---|
| S01 OpenWhistle | Mono segments (pretraining); labeled clips | Signature types, one hydrophone; Dana/Shy not emitters | Labels not exhaustive; 0.4 s dead-time | Open, CC BY 4.0 | **No** — no identified sender/receiver |
| S02 DCLDE 2011 | Wild annotated wavs | Species only, no individual ID | Contours, no caller | Open, research/education | No |
| S03 Dryad bounding-box | Aquarium + ocean audio | No caller ID stated | Bounding boxes | Open (terms to confirm) | No |
| S04 Sarasota | Sessions since 1984 | Known individuals (signature ID) | Rich, by stewards | **By request only** | Candidate if stewards grant access + localization/presence data |
| S05 Fremantle | Single-whistle clips | No ID | Spreadsheet measures | Open CC BY 4.0 | No |
| S06 Dolph2Vec | Same pod as S01 | Types | — | Method only | No |
| S07 DolphinGemma | WDP recordings not public | — | — | Weights only | No |
| S08 Watkins | Short clips | No ID | — | Web clips | No |
| S09 silbido | Software | — | Annotation tool | Reference | Tool, not data |
| S10/S11 | — | — | — | Open | Method only |
| S12 Oltremare | One hydrophone, 1 observation | Group activity codes, no caller | Labels | Open CC BY 4.0 | No |

**Conclusion:** the test is not runnable today without (a) Sarasota
steward permission plus evidence that receiver presence/localization can
be established per event, or (b) a new/existing multi-hydrophone or
tagged-animal dataset with identified callers released under usable
terms. Exact next access step: request S04 access from the Sarasota
Dolphin Research Program stating this protocol, asking specifically
whether per-event receiver presence and caller assignment (beyond
signature type) are available; in parallel, ask S01 stewards whether
multi-hydrophone raw recordings with animal positions exist behind the
mono release. No playback, animal contact, or new field recording is
proposed or authorized.
