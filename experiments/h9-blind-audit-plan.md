# H9 blind second-reader audit plan (NEW-signature-anatomy)

Written 2026-12-22 before opening any blind spectrogram contact sheet, before viewing `experiments/h9-reading.csv`, and before receiving the unblinding key.

## Data already looked at before this plan

Only `AGENTS.md`, `experiments/h9-core-shapes.md`, `experiments/h9-signature-anatomy-plan.md`, and `records/README.md`. Zero spectrogram panels, zero rows of `experiments/h9-reading.csv`, zero figures in `assets/figures/h9/`, and no unblinding key have been viewed.

## Question

Using **only** the frozen prose descriptions in [h9-core-shapes.md](h9-core-shapes.md) and blind shuffled spectrogram panels (`B001` through `B210`, shuffled with seed `20261223`, axes 0 to 2.1 s and 3 to 22 kHz, exact same STFT rendering as H9, captioned only with `blind_id` and clip duration):

1. What is an independent second reader's **7-way blind classification accuracy** (and macro-F1) across all 210 clips, compared against uniform chance (`1/7 = 14.3%`)?
2. What is the **Nana-vs-Yosefa confusion rate** (both described as rising sweeps) and the **Neo-vs-Dana separation** (the two pairs implicated in H6's reply gain)?
3. What is the **inter-rater agreement** (raw agreement and Cohen's kappa) between Reader 2's frozen blind judgments and Reader 1's unblinded `experiments/h9-reading.csv` on readability, match (`yes+partly` vs `no+unreadable` and exact 4-way codes), and loop count?

## Rival explanation

Reader 1 in H9 saw the true signature-type label while coding positions 11–30. High match rates in H9 could therefore reflect label-guided confirmation bias, elastic interpretation of vague prose descriptions, or generic features (like duration) rather than genuinely distinct visual shapes. Under this rival, an independent blind reader working strictly from the prose descriptions should frequently confuse types (especially Nana vs Yosefa, Dana vs Nikita/Neo, or partial contours), yielding low 7-way accuracy or weak agreement with Reader 1.

## Protocol, unit, and blinding discipline

- **Unit:** one labeled OpenWhistle clip (`N = 210` clips: 30 per each of the 7 signature types `SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Yosefa`, `SW_Shy`, drawn in H9 with seed `20261222` and shuffled blindly with seed `20261223` into `B001`..`B210`). Session-level breakdowns and session-clustered uncertainty will be reported after unblinding.
- **Acoustic feature:** visual contour shape in the 3–22 kHz, 0–2.1 s spectrogram panel (no classifier, no automatic contour extractor, no `f0.csv`).
- **Coding rules (`experiments/h9-blind-reading.csv`):** columns `blind_id,pred_type,match,loops,confidence,note`.
  - `pred_type`: one of `SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Yosefa`, `SW_Shy`, `unreadable`.
  - **Abstention:** if no whistle contour can be traced reliably, set `pred_type = unreadable`, `match = unreadable`, and `loops` empty.
  - Otherwise choose the single best-matching signature type from the frozen table in [h9-core-shapes.md](h9-core-shapes.md), code `match` (`yes`, `partly`, `no`) relative to that chosen type using the H9 rubric, record integer `loops` (`>= 1`, following the Nikita and Shy loop rules in `h9-core-shapes.md`), assign `confidence` (`high`, `medium`, `low`), and write a brief factual visual description in `note`.
- **Strict freeze:** `experiments/h9-blind-reading.csv` (all 210 rows, `B001`..`B210`) must be committed to git **before** the unblinding key is revealed, and must never be edited after unblinding.

## Pre-registered decision criteria

- **Supported** (the frozen prose descriptions are operationally recognizable blind to type) if all of the following hold:
  1. Overall 7-way blind accuracy over all 210 clips (treating `unreadable` as incorrect in the 210-clip denominator, while also reporting accuracy on readable clips) is **`>= 60.0%`** with a 95% bootstrap CI lower bound **`> 50.0%`** (well above `1/7 = 14.3%` chance).
  2. At least **5 of the 6 main types** (`SW_Dana`, `SW_Luna`, `SW_Nana`, `SW_Neo`, `SW_Nikita`, `SW_Yosefa`) achieve blind recall **`>= 50.0%`**.
  3. Inter-rater readability agreement (`readable` vs `unreadable`) with Reader 1 is **`>= 85.0%`**, and exact loop-count agreement on clips both readers code as matching the true core (`yes` or `partly`) is **`>= 80.0%`**.
- **Refuted** if overall 7-way blind accuracy is **`< 40.0%`**, OR fewer than **3 of the 6 main types** achieve blind recall `>= 50.0%`.
- **Inconclusive / Partial** otherwise (for example, accuracy between 40% and 60%, or strong recognition of most types paired with failure on specific lookalike pairs or low loop-count agreement).

## Additional planned analyses (reported alongside the verdict)

- Full 7×7 (+ `unreadable`) confusion matrix, per-type precision, recall, F1, and macro-F1.
- Specific pairwise error breakdown for **Nana vs Yosefa** and **Neo vs Dana**.
- Split check: blind accuracy on H9 positions 1–10 (used by Reader 1 to draft the prose descriptions) vs positions 11–30 (Reader 1's held-out 20 clips per type) to test whether the prose descriptions overfit positions 1–10.
- Comparison against a simple clip-duration-only baseline (since clip duration is printed on every panel, matching H9) to separate contour-shape information from duration cues.
- Full inter-rater agreement with Reader 1 (`experiments/h9-reading.csv`): exact match agreement, binary (`yes+partly` vs `no+unreadable`) agreement, Cohen's kappa (on true-type match status and on readability), loop-count agreement, and concrete counterexamples / disagreements.

## Limits stated up front

- This audit tests inter-rater operationalizability and eliminates label-sight confirmation bias on the exact same 210 OpenWhistle clips; it does not test biological generalization to new recordings or wild populations.
- Clip duration appears in each blind panel title (matching H9), so duration is visible alongside spectrogram shape; the duration-only baseline quantifies how much of the blind score duration alone could explain.
