# H27 plan (NEW-whistle-ending · Stage 3 PATTERN): Multi-ocean wild bottlenose expansion & cross-species generalization

Written 2026-12-22 before inspecting any `S02-2025` revised `.ann` contour, any `S05` Fremantle `.wav` pitch contour, or any `S02-2011` non-bottlenose `.ann` contour. This tests the exact next decisive question recorded in [theories/current/whistle-ending.md](../theories/current/whistle-ending.md): whether H15's frozen zero-ML `3.0`-semitone online whistle-ending rule holds across an independent **3rd ocean basin** (Indian Ocean wild *Tursiops aduncus* in Fremantle Inner Harbour, [S05](../SOURCES.md#s05), extracted automatically with our frozen H25 `T5` pitch-contour tracer), survives **DCLDE 2025 revised bottlenose re-annotations** (`S02-2025`), and tightens the multi-region wild bottlenose cluster-bootstrap **95% CI cleanly above zero**, plus a secondary cross-species generalization test across `48` untouched wild delphinid files (`common`, `spinner`, `melon-headed`, and `Atlantic spotted` dolphins).

## Data already looked at before this plan

- **Previously scored in H15 (PR #11):**
  - `S01` OpenWhistle (`train` design, `validation`, `test` primary: `+11.3 pp`, 95% CI `+5.8 to +16.5 pp`).
  - `S02-2011` bottlenose `development` (`11` files, `9` non-empty: `+5.0 pp`, 95% CI `+0.1 to +9.5 pp`; Palmyra `+9.0 pp`, SoCal `-0.2 pp`) and `evaluation` (`6` files: `+3.8 pp`, 95% file-cluster CI `-3.6 to +8.6 pp`; Palmyra `+4.2 pp`, SoCal `+3.2 pp`). Zero H15 rule parameters were ever tuned on any `S02` file (all parameters were fixed strictly on `S01 train`).
- **Metadata-only inspection before this commit (zero contours extracted or scored):**
  - `S05` Fremantle spreadsheet (`Marley et al - Fremantle Dolphin Whistles.xlsx`, SHA-256 `1219646327c9ad2552ed9667e3585c10fdd56ba504d4b9cded0418802cc2e4cb` — note exact verified SHA-256 below): `336` rows across `10` recording dates (`9` dates with `>= 200 ms` whistles; `5` major dates with `35–75` `>= 200 ms` whistles), `301/336` (`89.6%`) hand-measured durations `>= 200 ms` (median `0.370 s`), `172` Grade 1 (faint) / `120` Grade 2 (clear) / `44` Grade 3 (prominent), and `21/336` (`6.2%`) with hand-measured minimum frequency `< 3.0 kHz`. Checked audio header of first 5 `.wav` files (`96,000 Hz`, mono, `PCM_16`, `2.4–4.1 s`).
  - Input manifest SHA-256 digests pinned before scoring:
    - `S02/manifest-2011.csv` (all 65 files across 5 species): `35e2b59f4f9cfa0e4fa08b2da09c6f77e7ded0faf847db20fa73bbde7747f11d`
    - `S02-2025/manifest-2025.csv` (10 revised bottlenose dev files): `158a86fadd70da22e684c748a7739c5f87c4c63562e5eac43efe88df8332d797`
    - `S05/manifest-fremantle.csv` (336 `.wav` + 1 `.xlsx`): `b02194ae2ca01b2c4eadbe05f6ae36ea55ab44b44da8c8b4955b7800e0943ae0`
    - `S05/Marley et al - Fremantle Dolphin Whistles.xlsx`: `1219646327c9ad2552ed9667e3585c10fdd56ba504d4b9cded0418802cc2e4cb`
- **Never inspected or scored before this commit:**
  - All `10` `S02-2025` revised bottlenose `.ann` files (`annotations2025/development/bottlenose/`).
  - All `336` `S05` Fremantle `.wav` pitch contours.
  - All `48` `S02-2011` non-bottlenose `.ann` files (`common` 22, `spinner` 12, `melon-headed` 12, `Atlantic spotted` 2).

## Hypothesis and competing explanations

- **Acoustic feature & online cue (100% frozen from H15):** Causally cleaned `20 ms` semitone contour (`12 * log2(f / 1000 Hz)`), opening reference `f_open = median(st[0:6])`, `s_open = (st[5] - st[0]) / 0.100`, firing at the first bin `k* >= 6` (`t* >= 120 ms`) with `f_open - st[k*] >= 3.0 st`, predicting termination within `Delta = 120 ms` (`<= 6` bins remaining). Zero thresholds, windows, or peer-matching constants are changed from `experiments/h15_whistle_ending.py`.
- **Caller / listener / unit:** Single-whistle internal contour structure (Stage 3 · PATTERN). As shown in H24 ([T02](../theories/current/whistle-replies.md#ending-drop-cue-h24-2026-12-22)), this cue has not been shown to trigger listener turn-taking on `S01`; H27 tests strictly whether the **production-side ending forecast** generalizes across oceans, wild populations, independent re-annotation, automated `T5` extraction, and delphinid species with a wild 95% cluster CI clearly above zero.
- **Unit of independence:** Recording file (`S02-2011`, `S02-2025`) or recording day (`S05` Fremantle). Every matched peer is drawn strictly from the **same file** (`S02`) or **same recording day** (`S05`).

**Strongest competing explanations:**
1. *Small-sample chance on 6 `S02-2011 eval` files:* H15's wild `S02 eval` lift (`+3.8 pp`) had a 6-file cluster bootstrap 95% CI of `-3.6 to +8.6 pp` spanning zero. Expanding to `~20+` non-overlapping wild bottlenose files/days across 3 ocean basins (Palmyra Atoll, Southern California Bight, Fremantle Western Australia) tests whether the wild effect clears zero under file/day cluster resampling.
2. *2011 annotation bias or endpoint artifacts:* Re-scoring on independently revised `S02-2025` hand annotations tests whether the DCLDE wild lift was an artifact of 2011 annotation conventions.
3. *Single-extractor or single-species quirk:* Extracting `S05` Indian Ocean *Tursiops aduncus* contours with our frozen `H25` `T5` acoustic ridge tracer (no human `.ann` tracing, different *Tursiops* species, 3rd ocean basin) and checking `48` untouched wild files across 4 other delphinid species tests whether the cue is a robust acoustic production regularity rather than an `S01`/`S02` dataset artifact.
4. *Elapsed-time duration hazard & duration ceiling:* Controlled identically to H15 via within-group matched peers (`|df| <= 4.0 st`, `|ds| <= 20.0 st/s`, top `k = 3`), leave-one-out elapsed-time hazard baseline, and non-ceiling check (`t* + Delta < P90_duration`).

## Frozen extraction & scoring rules

1. **H15 rule (imported verbatim from `experiments/h15_whistle_ending.py`):**
   - `causal_clean_20ms`, `make_whistle`, `match_and_score`, `summarize_rows`, `cluster_bootstrap_ci` (`2,000` reps, seed `20261222`), `leave_one_group_out`, and `t1374_analysis` are used without modifying any constant or matching rule.
2. **`S02-2025` and `S02-2011` `.ann` loading:**
   - Exact same loader as H15: read `.ann` via `dclde_ann.read_ann`, keep positive-frequency nodes sorted by time (`>= 2` nodes, span `>= 0.200 s`), resample onto `5 ms` grid via `contour_summary.resample`, pass to `causal_clean_20ms` and `make_whistle` with `group = path.name`.
3. **`S05` Fremantle contour extraction (100% frozen H25 `T5`, zero spreadsheet peeking):**
   - For each of the `336` `.wav` files in `S05`, load & resample to `48 kHz` (`h19.load_resampled`), compute STFT (`h19.compute_stft`, `3.0–22.0 kHz`, `nperseg=512`, `hop=128`), whiten with `h19.preprocess_t2(p_stft, t, use_temp_detrend=True)`, compute rigid 13-frame 9-slope 2D ridge `h25.rigid_oriented_ridge_map(s2)`, and trace with `h25.trace_path_integrated(fb, t, z_2d, T5_Z_SEED=5.0, T5_Z_CONT=3.5, T5_MEAN_Z_MIN=4.2, T5_PATH_SCORE_TH=7.5, T5_REF_DUR_S=0.050, stitch=True, gate_mask=None)` (no H12 presence gate because every `S05` clip is an already-curated single-whistle clip, matching H25's exact `S01` single-whistle protocol).
   - **Purely acoustic single-target selection (zero spreadsheet duration/frequency used):**
     1. Suppress 2nd-harmonic duplicates: if contour `B` overlaps `>= 50%` of its duration with contour `A` and the median frequency ratio `f_B(t) / f_A(t)` over overlapping interpolated timestamps lies in `[1.84, 2.16]` (`|ratio - 2.0| <= 0.08`, matching `h19`), drop `B`.
     2. Among remaining contours in the clip, select the single contour maximizing `rank_score = c.score * sqrt(max(c.dur / 0.050, 1.0))` (deterministic tie-break: longest duration, then earliest `t0`). If no contour is traced, abstain on that clip.
   - Pass the selected contour's `(times, freqs)` directly to `h15.causal_clean_20ms` and `h15.make_whistle`, setting `group = recording_date` (ISO `YYYY-MM-DD` from the spreadsheet `Date` column) and `site = "fremantle"`.
4. **Pooled non-overlapping wild bottlenose collections:**
   - **Untouched-only wild bottlenose:** `S02-2025 dev` (`10` files, `8` non-empty) + `S05` Fremantle (recording days). Zero files/days ever scored before this commit.
   - **Full 3-ocean non-overlapping wild bottlenose:** `S02-2011 eval` (`6` files: 3 Palmyra, 3 SoCal) + `S02-2025 dev` (`8` non-empty files: 5 Palmyra, 3 SoCal) + `S05` Fremantle (recording days, Western Australia). Every file/day is audio-disjoint (no 2011 dev file is included alongside its 2025 revision), and every whistle is matched strictly to peers in its own file (`S02`) or recording day (`S05`).

## Pre-registered verdict criteria

- **Minimum `S05` extraction power gate:** `S05` must yield at least `100` eligible (`>= 200 ms`) `T5`-traced contours and at least `30` within-day matched forecasts. If this gate is not met, the plan verdict is **`inconclusive`** (insufficient automated extraction power on `S05` to decide transfer).
- **Supported** (ledger verdict: `supported`) if the `S05` extraction gate passes AND ALL SEVEN hold:
  1. **`S05` Fremantle (Indian Ocean, within-day peers):** pooled matched-peer lift `> 0.0 pp` AND observed hit rate exceeds elapsed-time hazard baseline.
  2. **`S02-2025` revised bottlenose dev (within-file peers):** pooled matched-peer lift `> 0.0 pp` AND non-ceiling (`t* + Delta < P90_duration`) pooled lift `> 0.0 pp`.
  3. **Untouched-only wild bottlenose (`S02-2025 dev` + `S05`):** pooled matched-peer lift `> +2.0 pp`, equal-group (files/days) lift `> 0.0 pp`, AND observed hit rate exceeds elapsed-time hazard baseline.
  4. **3-ocean non-overlapping wild bottlenose (`S02-2011 eval` + `S02-2025 dev` + `S05`):** pooled matched-peer lift **`> +3.0 pp`** AND cluster-bootstrap (resampling files/days, `2,000` reps, seed `20261222`) **95% CI lower bound `> 0.0 pp`**.
  5. **3-ocean equal-group & hazard check:** equal-group (files/days) lift `> 0.0 pp` AND observed hit rate exceeds elapsed-time hazard baseline.
  6. **3-ocean non-ceiling check:** non-ceiling (`t* + Delta < P90_duration`) pooled lift `> 0.0 pp`.
  7. **3-ocean stability:** positive pooled lift in **every** leave-one-group-out fold AND positive pooled lift in **all 3 wild regions** separately (Palmyra Atoll, Southern California Bight, Fremantle Western Australia).
- **Refuted** (ledger verdict: `failed`) if the `S05` extraction gate passes AND ANY of:
  - 3-ocean wild bottlenose pooled lift `<= 0.0 pp` OR observed hit rate `<=` elapsed-time hazard; OR
  - Untouched-only wild bottlenose (`S02-2025 dev` + `S05`) pooled lift `<= 0.0 pp`; OR
  - Both untouched wild sites (`S02-2025 dev` AND `S05`) have pooled lift `<= 0.0 pp`.
- **Inconclusive** (ledger verdict: `inconclusive`): any intermediate outcome.

## Secondary checks (explicitly deciding nothing for the primary wild-bottlenose verdict)

1. **Cross-species wild delphinid generalization (`S02-2011`, 48 untouched `.ann` files across 4 additional species & 3 oceans):**
   - `common` (`Delphinus delphis` / `D. capensis`, 16 dev + 6 eval = 22 files, Eastern Pacific),
   - `spinner` (`Stenella longirostris`, 9 dev + 3 eval = 12 files, Central Pacific),
   - `melon-headed` (`Peponocephala electra`, 8 dev + 4 eval = 12 files, Central Pacific),
   - `Atlantic spotted` (`Stenella frontalis`, 2 eval files, Western Atlantic),
   - plus pooled non-bottlenose wild delphinids (48 files, file-cluster 95% CI, equal-file lift, hazard, non-ceiling, LOFO).
2. **`T-1374` 60 ms slope-segment autocorrelation (`D = rho1 - rho2`)** on `S02-2025`, `S05`, 3-ocean wild bottlenose, and all 4 non-bottlenose species.
3. **`S05` transparent extraction & sensitivity audit:**
   - `T5`-vs-spreadsheet extraction accuracy (recovery rate on `>= 200 ms` clips; median absolute error and Spearman `rho` for duration, `f_min`, `f_max`, `f_start`, `f_end`).
   - Within-collection matched peers (matching across all `S05` days), Grade 2–3 high-SNR vs Grade 1 faint subset, `fmin >= 3.0 kHz` subset, strict advance-warning (`rem > 0 ms`), and `Delta = 160 / 200 ms`.
4. **`S02-2025` vs `S02-2011` dev file-by-file comparison** on the 8 shared non-empty bottlenose files.
5. **Independent zero-shared-code plain-Python recount** verifying eligible counts, matched counts, hits, and peer expectations to `< 1e-12` on `S02-2025`, `S05`, untouched-only wild bottlenose, 3-ocean wild bottlenose, and pooled non-bottlenose wild delphinids.

## Limits stated up front

- `S05` contains `336` single-whistle clips across `10` recording days (only `5` days have `>= 35` whistles), so `S05` alone has moderate sample size and relies on automated `T5` contour tracing (`3.0–22.0 kHz`, which clips the lower tail of the `21/336` whistles dipping below `3.0 kHz`).
- `S02-2025` contains revised annotations only for the `development` split (`10` files, `8` non-empty); no 2025 revision exists for `evaluation`. In the 3-ocean pool, `S02-2011 eval` (`6` files) was previously scored in H15 (without any parameter tuning), which is why the strictly untouched subset (`S02-2025 dev` + `S05`) is also pre-registered and reported separately.
- As established in H24, a positive production-side ending forecast does not imply that listening dolphins attend to the `3.0`-semitone drop as a turn-yielding cue; `PATTERN` progress tracks robust cross-ocean structural regularity of the signal itself, not receiver uptake (`REPLY` / `MEANING`).
- `assets/progress.json` is left unchanged in this experiment PR; any promotion of `PATTERN` from `2/4` (`held`) to `3/4` (`transferred`) is left to maintainer review.
