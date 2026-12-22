# H13 plan (NEW-non-signature-context): do `NSW_1` bouts start right after `SW_Dana`?

Written 2026-12-22 before `validation` or `test` outcomes, counts, or timing sequences were inspected for this question.

## Data already looked at before this plan

- **H11 (round three, all 261 sessions pooled):** tabulated nearest labeled neighbors of `NSW_1` across all splits and noted that `SW_Dana` was the nearest non-self neighbor of 16 of 185 non-self `NSW_1` transitions against 7.0 under a within-session label shuffle ([theories/current/non-signature-context.md](../theories/current/non-signature-context.md)). Because that table pooled all splits and counted individual whistles rather than bouts, it motivated this hypothesis and cannot confirm itself.
- **H7 (round two):** compared `NSW_1`–`NSW_3` contours (`f0.csv`) against signature contours and found `NSW_1` closest to `SW_Dana` on `train`.
- **H13 train-only exploration (this branch):** we inspected **only** the published `train` split of `labels.csv` from S01 OpenWhistle classification, unbalanced config, revision `1026daf811` (SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`; 145 sessions, 5,848 whistles, 460 `NSW_1`, 235 `SW_Dana`, 46 sessions with both `NSW_1` and `SW_Dana`) to measure consecutive `NSW_1` inter-whistle gaps and freeze the bout gap `G` and trigger window `W`. **No `validation` or `test` row was read or tabulated.**

## Hypothesis and competing explanations

- **Question:** Do `NSW_1` bouts start right after an `SW_Dana` whistle more often than after other signature whistles of the same session, beyond a within-session time-shift null that keeps each type's own bout timing?
- **Acoustic feature & method rule:** Whistle type labels (`NSW_1` and the seven `SW_*` signature types) and `(onset, offset, recording_duration)` from `labels.csv` only. No classifier, embedding, trained model, audio, or `f0.csv`.
- **Caller and listener:** OpenWhistle labels identify whistle *type*, not verified callers or listeners. `SW_Dana` is named for an animal outside the five-dolphin pod described in the source notes, and who produced `NSW_1` is unknown. A single hydrophone cannot establish who heard whom.
- **Moment of prediction and what is predicted:** At each signature whistle's trigger window `(sw_on, sw_off + W]`, does an `NSW_1` bout onset `b_on` fall inside that window? Equivalently, at each `NSW_1` bout onset `b_on`, is it preceded by at least one whistle of trigger set `T` with `sw_on < b_on <= sw_off + W`?
- **Expected direction:** On held-out sessions (`validation + test` pooled), `SW_Dana` precedes `NSW_1` bout onsets above both the circular and local within-session time-shift nulls, and with a higher circular-null-normalized excess ratio and higher excess bout-trigger rate per 100 whistles than the other six signature types in the same sessions.
- **Strongest competing explanations (rivals):**
  1. **Minute-scale co-activity / annotation bursts:** `SW_Dana` and `NSW_1` co-occur in the same active minutes or annotated stretches without second-scale triggering. Tested by the ±5 to ±60 s local time-shift null and by comparing `SW_Dana` against the other six signature types in the same sessions.
  2. **Symmetric co-occurrence, same-animal production, or downsweep label confusion:** Both `SW_Dana` and `NSW_1` are falling contours (H7, H11). One animal alternating variants, or annotators splitting borderline downsweeps across both labels within a stretch, would make `SW_Dana -> NSW_1` and `NSW_1 -> SW_Dana` roughly symmetric rather than directional triggering. Checked by the directionality/asymmetry diagnostic.
  3. **Overlapping or double-labeled boxes:** An `SW_Dana` box and an `NSW_1` box overlapping in time (`gap = b_on - sw_off < 0`). Checked by the overlap diagnostic and guarded in the supported rule.
  4. **Repeat-bout inflation:** Without grouping consecutive `NSW_1` whistles into bouts, a single `SW_Dana` before a rapid `NSW_1` run would inflate raw neighbor counts. Controlled by collapsing `NSW_1` runs into single bout onsets.

## Frozen definitions (fixed on `train` before inspecting `validation + test`)

- **Data and ordering:** `labels.csv` from S01 (`55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`), stably sorted by `(name, onset, offset, index)`. Session duration `R = recording_duration`.
- **Split:** `G` and `W` fixed on `train` (145 sessions). Scored **once** on `validation + test` pooled (116 held-out sessions: 54 `validation` + 62 `test`), as specified in [theories/current/non-signature-context.md](../theories/current/non-signature-context.md).
- **`NSW_1` bout definition (`G = 5.0 s`):** Within each session, sort `NSW_1` whistles by `(onset, offset, index)`. Start a new bout at whistle `i` if `i == 0` or `onset[i] - max_offset_so_far > G`, where `max_offset_so_far` is the running maximum offset of the current bout (so nested overlapping whistles cannot prematurely split a bout). Record each bout's start `b_on = onset[first]`, end `b_off = max_offset`, and last-whistle onset `b_last_on = onset[last]`.
  - *Why `G = 5.0 s` (from `train` only):* On `train`, the 384 consecutive `NSW_1` pairs have median offset-to-onset gap 1.98 s (IQR 0.33 to 28.19 s); density drops steeply past 2–5 s (192 pairs `<= 2 s`, 28 in `(2, 5]` s, 25 in `(5, 10]` s). `G = 5.0 s` groups 460 train `NSW_1` whistles into 240 bouts (mean 1.92 whistles/bout; 101 multi-whistle bouts), stays well below the 5–60 s local-shift window, and on `train` yields identical `SW_Dana` trigger counts (`obs = 4`) for every `G` in `{2, 5, 10, 15, 30}` s at `W = 2.0 s`.
- **Trigger window (`W = 2.0 s`):** An `NSW_1` bout onset `b_on` is counted as preceded by trigger set `T` if at least one whistle of `T` in the same session satisfies `sw_on < b_on <= sw_off + W` (consistent with H6 and H10). Each bout onset counts at most once per trigger set `T` (0 or 1). Gap for a matched bout is `b_on - sw_off` using the closest preceding trigger whistle (smallest `b_on - sw_off`, ties broken by largest `sw_on`, then row index); negative gap means overlapping boxes.
  - *Why `W = 2.0 s` (from `train` only):* Comparing `W in {2, 5, 10}` s on the 46 qualifying `train` sessions at `G = 5.0 s`, `W = 2.0 s` maximizes `SW_Dana`'s smoothed circular excess ratio (`5.75` vs `5.04` at 5 s and `4.87` at 10 s), its smoothed local excess ratio (`3.12` vs `2.34` and `1.91`), and its local-shift percentile (`98.9th` vs `96.9th` and `96.9th`), and matches the 2 s window established in H6 and H10.
- **Unit of comparison:** One `NSW_1` bout onset for counts; one session for time-shift nulls, bootstrap CIs, and leave-one-session-out sensitivity.
- **Qualifying sessions and abstention:**
  - Primary `SW_Dana` and same-session `Other6_pooled` (`SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Shy`, `SW_Yosefa`) comparison: held-out (`validation + test`) sessions with at least one `NSW_1` whistle and at least one `SW_Dana` whistle.
  - Individual 7-type table: reported both on all held-out sessions containing `NSW_1` and that signature type, and restricted to the `SW_Dana`-qualifying held-out sessions.
  - **Abstain (`inconclusive`)** if fewer than 10 held-out sessions qualify for `SW_Dana`.

## Statistical tests, comparisons, and verdict rules

All random draws use deterministic NumPy `default_rng` seeded from `20261222`.

1. **Primary circular time-shift null (2,000 replicates):** In each qualifying session, keep trigger set `T`'s merged trigger intervals `(sw_on, min(sw_off + W, R)]` fixed and shift all `NSW_1` bout onsets together by one uniform circular shift `s ~ Uniform[0, R)` (`b_on' = (b_on + s) mod R`). Sum preceded bout onsets over qualifying sessions. Report observed count `obs`, null mean, null median, null 97.5th percentile (`circ_p975`), and percentile strictly below observed (`100 * mean(null < obs)`). Also compute the exact analytical circular expectation per session `E_circ(s, T) = n_bouts(s) * merged_window_length(s, T) / R(s)`.
2. **Local co-activity time-shift null (2,000 replicates):** Identical to (1), except each session's common shift `s` is drawn uniformly from `[-60, -5] U [+5, +60]` s (applied mod `R`). Report local null mean, `loc_p975`, and percentile below observed.
3. **Same-session specificity (`SW_Dana` vs other signature types):** On the held-out sessions containing both `NSW_1` and `SW_Dana`, compare `SW_Dana` against `Other6_pooled` using:
   - **Smoothed circular excess ratio:** `R_circ(T) = (obs(T) + 0.5) / (E_circ(T) + 0.5)` (add-0.5 smoothing stabilizes rare types; raw `obs / circ_mean` and smoothed local ratio `R_loc(T)` are also reported).
   - **Excess bout-trigger rate per 100 whistles:** `exc_rate(T) = 100 * (obs(T) - E_circ(T)) / n_SW(T)` and difference `delta_exc_rate = exc_rate(SW_Dana) - exc_rate(Other6_pooled)`, with a 95% percentile session-bootstrap CI (2,000 resamples of the qualifying held-out sessions with replacement).
   - Rank of `SW_Dana` among all 7 individual signature types on `R_circ`, `R_loc`, and `exc_rate`.

**Pre-registered verdict on `validation + test` pooled (scored once at `G = 5.0 s, W = 2.0 s`):**

- **(C1)** `obs(SW_Dana) > circ_p975` (beats within-session circular time-shift null).
- **(C2)** `obs(SW_Dana) > loc_p975` (beats within-session ±5 to ±60 s local co-activity shift null).
- **(C3)** On the same `SW_Dana`-qualifying held-out sessions, `R_circ(SW_Dana) > R_circ(Other6_pooled)` AND `delta_exc_rate > 0` with its 95% session-bootstrap CI strictly above 0.
- **Supported if:** at least 10 held-out sessions qualify, **(C1), (C2), and (C3) all hold**, AND the overlap share among matched `SW_Dana -> NSW_1` bouts (`gap < 0`) is `<= 0.50`.
- **Refuted if:** at least 10 held-out sessions qualify AND either **(C1) fails** (`obs(SW_Dana) <= circ_p975`) OR (`R_circ(SW_Dana) <= R_circ(Other6_pooled)` AND `delta_exc_rate <= 0`).
- **Inconclusive otherwise** (for example: `< 10` qualifying sessions; or (C1) holds while (C2) fails [minute-scale co-activity]; or (C1) and (C2) hold without (C3)'s specificity CI excluding 0; or overlap share `> 0.50`).

## Mandatory rival diagnostics and sensitivity checks (reported, not in the verdict rule)

- **Directionality / asymmetry:** Compare forward `SW_Dana -> NSW_1 bout onset` (`sw_on < b_on <= sw_off + W`) against two reverse definitions on the same held-out sessions: (i) `NSW_1 bout end -> SW_Dana onset` (`b_last_on < sw_on <= b_off + W`, symmetric to bout-start triggering) and (ii) `NSW_1 bout start -> SW_Dana onset` (`b_on < sw_on <= first_off + W`), each with its own circular and local shift nulls, plus forward share `fwd / (fwd + rev)`. Symmetric forward/reverse counts favor shared bouts, mutual exchange, or label confusion over one-way triggering.
- **Overlap / box-sharing check:** Fraction of matched `SW_Dana -> NSW_1` bout pairs with `gap < 0` (overlapping label boxes), median and IQR of gaps, and number of pairs sharing >= 50% of the shorter box.
- **Session-level uncertainty & counterexamples:** 95% session-bootstrap CIs for `obs`, `exc_rate`, `R_circ`, and `delta_exc_rate`; breakdown by `validation` vs `test`; leave-one-session-out sensitivity (dropping each session that contributes at least one `SW_Dana -> NSW_1` bout); explicit counterexamples (qualifying sessions with high `SW_Dana` and `NSW_1` activity but zero triggers, or bouts preceded by other signature types).
- **Parameter sensitivity (labelled exploratory/sensitivity):** Repeat core table for `W in {5, 10}` s and `G in {2, 10, 30}` s, and report all 7 signature types across all held-out `NSW_1` sessions.

## Limits stated up front

- Annotation is not exhaustive (median 25 labeled whistles per ~55-minute session), so a missing label is not silence and an `NSW_1` bout onset is only the first *labeled* whistle of a run.
- OpenWhistle's published splits separate sessions, not calendar days (57 of 71 days appear in more than one split).
- Whistle type labels do not establish physical caller identity or acoustic reception, so even a supported timing pattern cannot by itself distinguish reply/copying from single-animal sequence production or annotator labeling habits.
