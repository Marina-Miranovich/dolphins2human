# H17 plan (T02): unanswered signature whistles with time-reversal control and planted-world calibration

Written 2026-12-22 before any `validation` or `test` whistle sequence or outcome was inspected. Methodology adapted from `whales2human` T-1317 (`unanswered.md`, [S10](../SOURCES.md#s10)) and applied to OpenWhistle ([S01](../SOURCES.md#s01)).

## Data already looked at before this plan

Strictly the `train` split of OpenWhistle classification (unbalanced, revision `1026daf811`, `labels.csv` SHA-256 `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`; 145 sessions, 5,338 labeled signature whistles):

- Schema, `recording_duration` distribution (median 3,300 s, range 2,195 to 3,600 s), same-type box overlap rate (538 of 4,659 consecutive same-type pairs, 11.5%), and active-burst structure (927 bursts separated by >60 s gaps; median 3 whistles and 6.5 s span; inner burst relative position mean 0.4852 vs 0.5000 symmetric).
- Active-exchange opportunity counts and raw stop rates on `train` across `C in {5, 10, 15, 20}` s and `H in {10, 30, 60}` s, showing strong symmetric negative raw differences in both forward and backward time (e.g., at `C = 10 s, H = 10 s`: forward raw −0.134, backward raw −0.097) driven by monologue clustering and type mix (`SW_Luna` ~20% stop rate vs `SW_Dana` ~70%).
- 5-fold session-grouped cross-validation of the history baseline on `train` (including signature-type indicators improved held-out log-likelihood by +0.012 to +0.021 bits/decision across all `(C, H)` settings; at `C = 10 s, H = 10 s`, within-session adjusted `F = −0.0333`, `R = −0.0331`, `D = −0.0002`).
- 200-world synthetic planted-reaction calibration on `train` (145 sessions) at `C = 10 s` for `H in {10, 30, 60}` s to choose the primary horizon `H = 10 s` before scoring held-out sessions: at `H = 10 s`, 0% planted gave `Mean D = +0.0002`, `SD(D) = 0.0304`, exact false-alarm rate 5.0% (10/200), +20% quit power 93.5%, and −20% contact-call repeat power 55.5% (versus only 33.5% at `H = 30 s` and 24.0% at `H = 60 s`, where 70–75% of unanswered whistles already repeat within the window).

No `validation` or `test` whistle times, sequences, or outcomes were inspected (only the already-published row and session counts from `experiments/README.md` and `theories/current/whistle-replies.md`: 54 validation sessions / 1,143 signature whistles and 62 test sessions / 1,143 signature whistles).

## Biological question (two-sided test)

Signature type `A` whistles inside an active multi-type stretch where at least one other signature type `B != A` whistled earlier in the past minute. Compare whistles where **no** other signature type appeared in the recent cue window `C` ("unanswered") against whistles where another signature type **did** appear ("answered").

Two opposite biological hypotheses make opposite directional predictions for whether `A` stops whistling (produces no own-type whistle in the next `H` seconds):

- **Contact-call persistence (`D < 0`):** If signature whistles act as contact calls seeking vocal confirmation, an unanswered whistle should cause dolphin `A` to repeat its own signature sooner and fall silent **less** often than after an answered whistle (`F < 0` and net causal-direction contrast `D = F − R < 0`).
- **Conversation quit (`D > 0`):** As tested in `whales2human` T-1317, if vocal exchanges shut down when partners go silent, an unanswered whistle should cause dolphin `A` to fall silent **more** often (`F > 0` and `D = F − R > 0`).

### Strongest competing explanation

**Shared bouts, monologue clustering, and type mix.** On a single hydrophone, one dolphin often repeats its own whistle rapidly in a solo stretch (`SW_Luna`, `SW_Neo`) while rare or paired types (`SW_Dana`) whistle singly right next to another type. Without controlling for own history and reversing time, an "unanswered" whistle preferentially lands in the middle of a rapid solo monologue (low stop rate) and an "answered" whistle lands near a type switch or rare-type interjection (high stop rate), producing a large spurious negative contrast in **both** forward and backward time. Conversely, shared bout starts and stops produce a large spurious positive contrast in **both** directions of time. A stationary or time-reversible process produces `E[F − R] = 0`, whereas a causal reaction to being unanswered acts forward in time only.

## Exact units, symmetry, and rules

- **Data:** OpenWhistle classification, unbalanced export ([S01](../SOURCES.md#s01), revision `1026daf811`), `labels.csv` only (SHA-256 verified at runtime: `55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa`). Keep the seven signature types (`SW_*`); drop non-signature whistles (`NSW_*`). No audio or `f0.csv` read.
- **Splits:** Fit the history baseline strictly on `train` (145 sessions). Score once on held-out `validation + test` pooled (116 sessions, zero session overlap with `train`).
- **Prediction moment:** `t = offset_i` (end `e_i` of labeled signature whistle `i` with interval `[s_i, e_i]` and type `A` in a recording of duration `T = recording_duration`).
- **Active-exchange qualification (100% symmetric under `t' = T − t`):**
  1. **Edge guard:** `s_i >= M` and `e_i <= T − M` with `M = max(P, H) = 60 s` (`P = 60 s` past context, `H <= 60 s` outcome horizon). Every qualifying whistle has full recording coverage for both `P` s before and `H` s after, identically in forward and reversed time.
  2. **Active multi-type stretch:** At least one whistle `j` of another signature type `B != A` in the same session satisfies `C <= e_i − s_j < P` (started between `P = 60 s` and `C` s before `i` ended).
- **Cue (unanswered):** `unanswered = 1` if **no** whistle `j` of any other signature type `B != A` satisfies `0 <= e_i − s_j < C`; otherwise `unanswered = 0` ("answered").
  - Primary cue window: **`C = 10 s`**.
- **Outcome (stop):** `stop = 1` if **no** other whistle `j != i` of the same signature type `A` starts strictly after `i` ends within `H` s (`e_i < s_j <= e_i + H`); `stop = 0` ("repeat") otherwise. Requiring `s_j > e_i` prevents overlapping same-type boxes (already begun before prediction time `e_i`) from leaking into the future outcome.
  - Primary outcome horizon: **`H = 10 s`** (chosen on `train` calibration above).
- **Exact Time-Reversal Control (`t -> T − t`):**
  - Replace every whistle `[s_i, e_i]` in a session with `[s'_i, e'_i] = [T − e_i, T − s_i]` and sort stably by onset, then run the **exact same scorer**.
  - Algebraic check: `lag' = e'_i − s'_j = e_j − s_i = −(m_i − m_j) + (d_i + d_j)/2` has the same duration offset `(d_i + d_j)/2` as `lag = e_i − s_j = (m_i − m_j) + (d_i + d_j)/2`, even when signature types differ in mean duration. Future `0 < s'_j − e'_i <= H` maps symmetrically to `0 < s_i − e_j <= H`. Active bursts (connected components of signature whistles separated by >60 s gaps) are invariant under `t -> T − t`. Verified numerically as an exact involution (`max |Fwd(mirror) − Rev(orig)| = 0`).

## History baseline (fit strictly on `S01` `train`)

Ridge logistic regression (L2 penalty `lambda = 1.0` on z-scored predictors, unpenalized intercept) fitted on `train` forward and backward decisions pooled, blind to time direction and without the cue indicator, predicting `stop` from:

1. `log_own_gap`: `log(max(s_i − max(e_j), 0.1))` over own-type whistles `j != i` with `0 < s_i − e_j <= 60 s` (`log(60)` if none);
2. `has_own_prev`: `1` if at least one such preceding own-type whistle exists, else `0`;
3. `log_own_count`: `log1p(# own-type whistles j != i with 0 < s_i − e_j <= 60 s)`;
4. `log_other_count`: `log1p(# other-type whistles j with C <= e_i − s_j < 60 s)` (strictly outside `[0, C)` so the cue never leaks into the baseline);
5. `log_burst_elapsed`: `log1p(s_i − burst_start)`, where bursts are connected components of signature whistles separated by >60 s gaps;
6. `session_progress`: `s_i / T`;
7. Six signature-type indicator columns (adjusting for each type's baseline repetition habit on the shared hydrophone; the no-type-indicator baseline is also reported as a sensitivity check).

For each `(C, H)` pair in the sensitivity grid, the corresponding history model is fitted strictly on `train` (forward + backward pooled).

## Primary estimator, uncertainty, and verdict rules

On held-out `validation + test` pooled (116 sessions, scored once):

- **Residual:** `r_i = stop_i − p_hat_i`.
- **Within-session harmonic-weighted effect:** For each session `s` with `n1 > 0` unanswered and `n0 > 0` answered opportunities in direction `d in {Fwd, Rev}`:
  - `Delta_{s,d} = mean(r | unans = 1) − mean(r | unans = 0)`, weight `w_{s,d} = n1 * n0 / (n1 + n0)`.
  - `F = sum(w_{s,Fwd} * Delta_{s,Fwd}) / sum(w_{s,Fwd})`, `R = sum(w_{s,Rev} * Delta_{s,Rev}) / sum(w_{s,Rev})`, **`D = F − R`**.
  - Raw (unadjusted) `F_raw`, `R_raw`, `D_raw` are computed by the same formula with `stop_i` in place of `r_i`.
- **Inference (session as the unit of clustering, seed `20261222`):**
  - `p_D`: two-sided permutation p-value from `20,000` independent random direction flips of whole sessions (`Fwd <-> Rev` per session).
  - `p_F`: two-sided permutation p-value from `20,000` independent random sign flips of whole sessions' contributions to `F`.
  - 95% CIs for `F`, `R`, and `D`: percentile intervals from `10,000` session-cluster bootstrap draws (resampling the 116 held-out sessions with replacement).
- **Pre-registered verdict at primary `(C = 10 s, H = 10 s)`:**
  - **`supported (contact-call)`:** `F < 0` with `p_F <= 0.05`, AND `D < 0` with `p_D <= 0.05` and bootstrap 95% CI for `D` strictly below `0`, AND all 116 leave-one-session-out values of `D` remain `< 0`.
  - **`supported (conversation-quit)`:** `F > 0` with `p_F <= 0.05`, AND `D > 0` with `p_D <= 0.05` and bootstrap 95% CI for `D` strictly above `0`, AND all 116 leave-one-session-out values of `D` remain `> 0`.
  - **`refuted`:** Neither support condition holds, AND `p_D > 0.05`, AND bootstrap 95% CI for `D` includes `0`, AND `|D| < 0.05` (with the 200-world planted-reaction table quantifying the exact effect sizes ruled out).
  - **`inconclusive`:** Anything else (e.g., `p_D <= 0.05` without consistent `F` or leave-one-session-out survival, or `p_D > 0.05` with `|D| >= 0.05`).

## Mandatory 200-world planted-reaction calibration

Using the 116 held-out session timelines (so session lengths, burst density, and type mix match the real test exactly), generate 200 synthetic worlds for each planted effect in `{0%, +5%, +10%, +15%, +20%, −5%, −10%, −15%, −20%}` at primary `(C = 10 s, H = 10 s)`:

1. Independently flip each session's timeline with probability 0.5 (`t -> T − t`), so true `E[D] = 0` at `0%`.
2. **Quit planting (`+q > 0`):** Scanning each signature type `A` chronologically, after an active unanswered whistle `i`, with probability `q` delete all subsequent whistles of type `A` starting in `(e_i, e_i + H]`.
3. **Contact-call repeat planting (`−q < 0`):** Scanning each signature type `A`, after an active unanswered whistle `i` that has no own-type whistle starting in `(e_i, e_i + H]`, with probability `|q|` insert a repeat whistle of type `A` with `train` median duration for `A` at onset `e_i + Uniform(1.0, min(H − dur − 0.1, 10.0))`.
4. Score every world through the full forward + backward pipeline (using the frozen `train` history model and 999 session direction-flips) and report exact false-alarm rate at `0%`, `Mean D`, `SD(D)`, detection power (`p_D <= 0.05` in the planted direction), and the minimum planted effect ruled out at 95% confidence / achieving >=80% detection power.

## Required sensitivity, diagnostics, and verification

1. **Per-dolphin breakdown:** `F`, `R`, `D`, opportunity counts, and raw stop rates separately for each of the 6 common signature types (`SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Yosefa`; plus `SW_Shy` counts).
2. **Weighting & stratification checks:** Equal-session-weighted `F`, `R`, `D`; fraction of qualifying sessions positive/negative; within-`(session × type)` harmonic-weighted `F`, `R`, `D`; history baseline without type indicators; validation vs test split breakdown; held-out log-likelihood gain (bits/opportunity) from adding `unanswered` to the history model.
3. **Leave-one-session-out:** Min and max `D` across all 116 folds, naming the most influential sessions in each direction.
4. **Window sensitivity:** Full 4 × 3 grid `C in {5, 10, 15, 20}` s × `H in {10, 30, 60}` s (`F_raw`, `R_raw`, `F`, `R`, `D`, `p_D`).
5. **Independent zero-shared-code recount:** A plain-loop implementation inside the script (sharing no helper functions or vectorized code with the primary pipeline) verifying exact opportunity counts, unanswered counts, stop counts, `F`, `R`, and `D` to `< 1e-9`.
6. **Determinism & checksums:** Verify `labels.csv` SHA-256 and confirm byte-identical output across two independent runs.

## Limits stated up front

- **Non-exhaustive annotation coverage is the strongest limit.** OpenWhistle labels come in clusters (median 14 labeled whistles per ~55 min test session), so an unlabeled whistle between `A` and `B` is invisible. A missed reply turns an answered whistle into "unanswered", and a missed repeat turns a continuation into a "stop", attenuating any real reaction toward zero.
- **Unverified caller and unobserved hearing.** A signature type is an annotator label on one shared hydrophone, not a localized animal, and cannot show which dolphin heard another whistle.
- **Asymmetric confound masking.** Time reversal removes time-symmetric shared-session and bout-clustering confounds, but a genuine reaction could still be masked or mimicked by an asymmetric non-reactive process (for example, if other types are systematically slower to join when `A` starts a bout than to leave when `A` ends one).
