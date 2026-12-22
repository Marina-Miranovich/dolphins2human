"""H9 blind second-reader audit (plan: h9-blind-audit-plan.md).

Evaluates the frozen blind second-reader codes (`experiments/h9-blind-reading.csv`)
against OpenWhistle's true signature labels (S01) and Reader 1's unblinded codes
(`experiments/h9-reading.csv`). Reconstructs the B001..B210 blind shuffle
deterministically from `labels.csv` using `h9_signature_anatomy.load_labels`,
`h9_signature_anatomy.draw_sample` (seed 20261222), and permutation seed 20261223.
No trained model and no `f0.csv`.

    python3 -I experiments/h9_blind_audit.py "$D/S01/classification-unbalanced"
    # options: --blind-codes FILE    default experiments/h9-blind-reading.csv
    #          --reader1-codes FILE  default experiments/h9-reading.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h9_signature_anatomy as h9  # noqa: E402

BLIND_SEED = 20261223
BOOT_REPS = 10_000
REPO = Path(__file__).resolve().parents[1]
PRED_LABELS = h9.TYPES + ["unreadable"]


def cohen_kappa(y1: list[str], y2: list[str], labels: list[str]) -> float:
    n = len(y1)
    if n == 0:
        return float("nan")
    idx = {lab: i for i, lab in enumerate(labels)}
    cm = np.zeros((len(labels), len(labels)), dtype=np.float64)
    for a, b in zip(y1, y2):
        cm[idx[a], idx[b]] += 1.0
    po = float(np.trace(cm) / n)
    pe = float(np.sum(cm.sum(axis=1) * cm.sum(axis=0)) / (n * n))
    if pe >= 1.0 - 1e-12:
        return float("nan")
    return (po - pe) / (1.0 - pe)


def bootstrap_clip_ci(correct: np.ndarray, seed: int, reps: int = BOOT_REPS) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(correct)
    idx = rng.integers(0, n, size=(reps, n))
    means = correct[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def bootstrap_session_ci(df: pd.DataFrame, col: str, seed: int, reps: int = BOOT_REPS) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    groups = df.groupby("session", sort=True)[col].agg(["sum", "count"])
    sums = groups["sum"].to_numpy(dtype=np.float64)
    counts = groups["count"].to_numpy(dtype=np.float64)
    m = len(sums)
    idx = rng.integers(0, m, size=(reps, m))
    rates = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    lo, hi = np.percentile(rates, [2.5, 97.5])
    return float(lo), float(hi)


def per_type_metrics(y_true: pd.Series, y_pred: pd.Series, types: list[str]) -> pd.DataFrame:
    rows = []
    for t in types:
        tp = int(((y_true == t) & (y_pred == t)).sum())
        fp = int(((y_true != t) & (y_pred == t)).sum())
        fn = int(((y_true == t) & (y_pred != t)).sum())
        n_true = tp + fn
        n_pred = tp + fp
        prec = tp / n_pred if n_pred else 0.0
        rec = tp / n_true if n_true else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        rows.append(dict(type=t, true_n=n_true, pred_n=n_pred, tp=tp,
                         precision=prec, recall=rec, f1=f1))
    return pd.DataFrame(rows)


def duration_only_baseline(m: pd.DataFrame) -> dict[str, float]:
    """Leave-one-session-out baselines using ONLY clip duration (no contour shape)."""
    med_preds = []
    gauss_preds = []
    for r in m.itertuples():
        tr = m[m["session"] != r.session]
        # Nearest class median duration
        meds = tr.groupby("label_name")["duration"].median()
        med_preds.append((meds - r.duration).abs().idxmin())
        # 1D Gaussian log-likelihood on log(duration), equal class priors
        log_d = np.log(r.duration)
        best_t, best_ll = None, -np.inf
        for t in h9.TYPES:
            vals = np.log(tr.loc[tr["label_name"] == t, "duration"].to_numpy())
            mu = float(vals.mean())
            sd = float(vals.std(ddof=1))
            ll = -np.log(sd) - 0.5 * ((log_d - mu) / sd) ** 2
            if ll > best_ll:
                best_t, best_ll = t, ll
        gauss_preds.append(best_t)
    med_acc = float((np.array(med_preds) == m["label_name"].to_numpy()).mean())
    gauss_acc = float((np.array(gauss_preds) == m["label_name"].to_numpy()).mean())
    med_f1 = float(per_type_metrics(m["label_name"], pd.Series(med_preds), h9.TYPES)["f1"].mean())
    gauss_f1 = float(per_type_metrics(m["label_name"], pd.Series(gauss_preds), h9.TYPES)["f1"].mean())
    return dict(
        nearest_median_acc=med_acc,
        nearest_median_macro_f1=med_f1,
        log_gaussian_acc=gauss_acc,
        log_gaussian_macro_f1=gauss_f1,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("--blind-codes", type=Path, default=REPO / "experiments" / "h9-blind-reading.csv")
    ap.add_argument("--reader1-codes", type=Path, default=REPO / "experiments" / "h9-reading.csv")
    a = ap.parse_args()
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)

    df = h9.load_labels(a.data)
    samp = h9.draw_sample(df)
    perm = np.random.default_rng(BLIND_SEED).permutation(len(samp))
    blind_map = samp.iloc[perm].reset_index(drop=True)
    blind_map["blind_id"] = [f"B{i:03d}" for i in range(1, len(blind_map) + 1)]
    blind_map = blind_map.rename(columns={"name": "session"})

    r1 = pd.read_csv(a.reader1_codes)
    r2 = pd.read_csv(a.blind_codes)

    if len(r2) != len(blind_map) or set(r2["blind_id"]) != set(blind_map["blind_id"]):
        sys.exit("h9-blind-reading.csv blind_id values do not match B001..B210")

    m = blind_map.merge(r2, on="blind_id", validate="one_to_one")
    m = m.merge(
        r1[["split", "index", "label_name", "position", "session", "whistle_type",
            "core_match", "loop_count", "notes"]],
        on=["split", "index"],
        suffixes=("", "_r1"),
        validate="one_to_one",
    )
    for col in ["label_name", "position", "session", "whistle_type"]:
        if not (m[col] == m[f"{col}_r1"]).all():
            sys.exit(f"Mismatch between reconstructed sample and h9-reading.csv on {col}")
    m = m.drop(columns=[f"{c}_r1" for c in ["label_name", "position", "session", "whistle_type"]])

    m["correct"] = (m["pred_type"] == m["label_name"]).astype(int)
    # Reader 2's blind match evaluated against the TRUE type:
    # if pred_type == true type, keep Reader 2's match; if unreadable, unreadable; else 'no'.
    m["r2_true_match"] = np.where(
        m["pred_type"] == "unreadable",
        "unreadable",
        np.where(m["pred_type"] == m["label_name"], m["match"], "no"),
    )

    print(f"labels.csv: {len(df)} clips, sha256 ok. Sample: {len(m)} clips across {m['session'].nunique()} sessions.")
    print(f"Blind permutation seed: {BLIND_SEED}; bootstrap replicates: {BOOT_REPS}.")

    # 1. Headline 7-way & 6-main-type accuracy and macro-F1
    acc_all = float(m["correct"].mean())
    ci_clip = bootstrap_clip_ci(m["correct"].to_numpy(), BLIND_SEED)
    ci_sess = bootstrap_session_ci(m, "correct", BLIND_SEED + 1)

    r2_readable = m[m["pred_type"] != "unreadable"]
    r1_readable = m[m["core_match"] != "unreadable"]
    both_readable = m[(m["pred_type"] != "unreadable") & (m["core_match"] != "unreadable")]

    pt7 = per_type_metrics(m["label_name"], m["pred_type"], h9.TYPES)
    macro_f1_7 = float(pt7["f1"].mean())

    m6 = m[m["label_name"].isin(h9.VERDICT_TYPES)]
    acc_6 = float(m6["correct"].mean())
    ci_clip_6 = bootstrap_clip_ci(m6["correct"].to_numpy(), BLIND_SEED + 2)
    pt6 = per_type_metrics(m6["label_name"], m6["pred_type"], h9.VERDICT_TYPES)
    macro_f1_6 = float(pt6["f1"].mean())

    pos_1_10 = m[m["position"] <= h9.N_FIX]
    pos_11_30 = m[m["position"] > h9.N_FIX]

    print("\n=== Headline blind 7-way classification ===")
    print(f"All 210 clips (chance 1/7 = 14.3%): {m['correct'].sum()}/{len(m)} = {acc_all:.3f} "
          f"(clip 95% CI {ci_clip[0]:.3f} to {ci_clip[1]:.3f}; "
          f"session 95% CI {ci_sess[0]:.3f} to {ci_sess[1]:.3f}); macro-F1 = {macro_f1_7:.3f}")
    print(f"Reader-2 readable ({len(r2_readable)} clips): "
          f"{r2_readable['correct'].sum()}/{len(r2_readable)} = {r2_readable['correct'].mean():.3f}")
    print(f"Reader-1 readable ({len(r1_readable)} clips): "
          f"{r1_readable['correct'].sum()}/{len(r1_readable)} = {r1_readable['correct'].mean():.3f}")
    print(f"Both readable ({len(both_readable)} clips): "
          f"{both_readable['correct'].sum()}/{len(both_readable)} = {both_readable['correct'].mean():.3f}")
    print(f"Six main types only ({len(m6)} clips, chance 1/6 = 16.7%): "
          f"{m6['correct'].sum()}/{len(m6)} = {acc_6:.3f} "
          f"(clip 95% CI {ci_clip_6[0]:.3f} to {ci_clip_6[1]:.3f}); 6-type macro-F1 = {macro_f1_6:.3f}")
    print(f"Split by H9 position: pos 1-10 (prose-fixing set): "
          f"{pos_1_10['correct'].sum()}/{len(pos_1_10)} = {pos_1_10['correct'].mean():.3f}; "
          f"pos 11-30 (Reader 1 held-out): "
          f"{pos_11_30['correct'].sum()}/{len(pos_11_30)} = {pos_11_30['correct'].mean():.3f}")

    # 2. Duration-only baseline
    dur_base = duration_only_baseline(m)
    print("\n=== Duration-only baseline (leave-one-session-out, no contour shape) ===")
    print(f"Nearest median duration: acc = {dur_base['nearest_median_acc']:.3f}, "
          f"macro-F1 = {dur_base['nearest_median_macro_f1']:.3f}")
    print(f"1D Gaussian on log(duration): acc = {dur_base['log_gaussian_acc']:.3f}, "
          f"macro-F1 = {dur_base['log_gaussian_macro_f1']:.3f}")

    # 3. Per-type metrics (with pos 1-10 vs 11-30 recall)
    rec_1_10 = pos_1_10.groupby("label_name")["correct"].mean()
    rec_11_30 = pos_11_30.groupby("label_name")["correct"].mean()
    pt7["rec_pos1_10"] = pt7["type"].map(rec_1_10)
    pt7["rec_pos11_30"] = pt7["type"].map(rec_11_30)
    print("\n=== Per-type blind precision, recall, F1 ===")
    print(pt7.round(3).to_string(index=False))

    # 4. Full 7x8 confusion matrix
    cm = pd.crosstab(m["label_name"], m["pred_type"]).reindex(
        index=h9.TYPES, columns=PRED_LABELS, fill_value=0
    )
    print("\n=== Confusion matrix (rows = true OpenWhistle type, cols = blind prediction) ===")
    print(cm.to_string())

    # 5. Pair spotlights: Nana vs Yosefa & Neo vs Dana
    nana_as_yos = int(cm.loc["SW_Nana", "SW_Yosefa"])
    yos_as_nana = int(cm.loc["SW_Yosefa", "SW_Nana"])
    ny_total = int((m["label_name"].isin(["SW_Nana", "SW_Yosefa"])).sum())
    ny_correct = int(cm.loc["SW_Nana", "SW_Nana"] + cm.loc["SW_Yosefa", "SW_Yosefa"])
    ny_swap = nana_as_yos + yos_as_nana

    neo_as_dana = int(cm.loc["SW_Neo", "SW_Dana"])
    dana_as_neo = int(cm.loc["SW_Dana", "SW_Neo"])
    nd_total = int((m["label_name"].isin(["SW_Neo", "SW_Dana"])).sum())
    nd_correct = int(cm.loc["SW_Neo", "SW_Neo"] + cm.loc["SW_Dana", "SW_Dana"])

    non_ny = m[~m["label_name"].isin(["SW_Nana", "SW_Yosefa"])]
    print("\n=== Pair spotlights ===")
    print(f"Nana vs Yosefa ({ny_total} clips): correct {ny_correct}/{ny_total} ({ny_correct/ny_total:.3f}); "
          f"mutual swaps {ny_swap}/{ny_total} ({ny_swap/ny_total:.3f}: "
          f"Nana->Yosefa {nana_as_yos}/30, Yosefa->Nana {yos_as_nana}/30)")
    print(f"Remaining 5 types excluding Nana/Yosefa ({len(non_ny)} clips): "
          f"{non_ny['correct'].sum()}/{len(non_ny)} = {non_ny['correct'].mean():.3f}")
    print(f"Neo vs Dana ({nd_total} clips): correct {nd_correct}/{nd_total} ({nd_correct/nd_total:.3f}); "
          f"mutual swaps {neo_as_dana + dana_as_neo}/{nd_total} "
          f"(Neo->Dana {neo_as_dana}/30, Dana->Neo {dana_as_neo}/30)")

    # 6. Breakdowns by confidence, Reader 1 core_match, and Reader 2 match
    print("\n=== Accuracy by Reader 2 blind confidence ===")
    by_conf = m.groupby("confidence").agg(n=("correct", "size"), correct=("correct", "sum"),
                                          acc=("correct", "mean")).reindex(["high", "medium", "low"])
    print(by_conf.round(3).to_string())

    print("\n=== Accuracy by Reader 1 core_match ===")
    by_r1 = m.groupby("core_match").agg(n=("correct", "size"), correct=("correct", "sum"),
                                        acc=("correct", "mean")).reindex(
        ["yes", "partly", "no", "unreadable"]
    )
    print(by_r1.round(3).to_string())

    print("\n=== Accuracy by Reader 2 blind match (to chosen pred_type) ===")
    by_r2 = m.groupby("match").agg(n=("correct", "size"), correct=("correct", "sum"),
                                   acc=("correct", "mean")).reindex(
        ["yes", "partly", "no", "unreadable"]
    )
    print(by_r2.round(3).to_string())

    # 7. Inter-rater agreement between Reader 1 and Reader 2
    print("\n=== Inter-rater agreement (Reader 1 unblinded vs Reader 2 blind) ===")
    r1_read = np.where(m["core_match"] == "unreadable", "unreadable", "readable")
    r2_read = np.where(m["pred_type"] == "unreadable", "unreadable", "readable")
    read_agree = float((r1_read == r2_read).mean())
    read_kappa = cohen_kappa(list(r1_read), list(r2_read), ["readable", "unreadable"])
    print(f"Readability (readable vs unreadable, N=210): "
          f"agree {(r1_read == r2_read).sum()}/210 = {read_agree:.3f}, kappa = {read_kappa:.3f} "
          f"(R1 unreadable: {(r1_read=='unreadable').sum()}, R2 unreadable: {(r2_read=='unreadable').sum()}, "
          f"both: {((r1_read=='unreadable') & (r2_read=='unreadable')).sum()})")

    # True-type match agreement across all 210 clips
    m4_agree = float((m["core_match"] == m["r2_true_match"]).mean())
    m4_kappa = cohen_kappa(list(m["core_match"]), list(m["r2_true_match"]),
                           ["yes", "partly", "no", "unreadable"])
    r1_bin = np.where(m["core_match"].isin(["yes", "partly"]), "match", "non_match")
    r2_bin = np.where(m["r2_true_match"].isin(["yes", "partly"]), "match", "non_match")
    bin_agree = float((r1_bin == r2_bin).mean())
    bin_kappa = cohen_kappa(list(r1_bin), list(r2_bin), ["match", "non_match"])

    r1_yes = np.where(m["core_match"] == "yes", "yes", "other")
    r2_yes = np.where(m["r2_true_match"] == "yes", "yes", "other")
    yes_agree = float((r1_yes == r2_yes).mean())
    yes_kappa = cohen_kappa(list(r1_yes), list(r2_yes), ["yes", "other"])

    print(f"True-type 4-way match (yes/partly/no/unreadable, N=210): "
          f"agree {(m['core_match']==m['r2_true_match']).sum()}/210 = {m4_agree:.3f}, kappa = {m4_kappa:.3f}")
    print(f"True-type binary match (yes+partly vs no+unreadable, N=210): "
          f"agree {(r1_bin==r2_bin).sum()}/210 = {bin_agree:.3f}, kappa = {bin_kappa:.3f}")
    print(f"True-type strict yes (yes vs non-yes, N=210): "
          f"agree {(r1_yes==r2_yes).sum()}/210 = {yes_agree:.3f}, kappa = {yes_kappa:.3f}")

    # Conditional match agreement on clips where Reader 2 predicted the true type
    mc = m[m["pred_type"] == m["label_name"]]
    mc_4_agree = float((mc["core_match"] == mc["match"]).mean())
    mc_4_kappa = cohen_kappa(list(mc["core_match"]), list(mc["match"]),
                             ["yes", "partly", "no", "unreadable"])
    mc_yes_agree = float(((mc["core_match"] == "yes") == (mc["match"] == "yes")).mean())
    mc_yes_kappa = cohen_kappa(
        ["yes" if x == "yes" else "other" for x in mc["core_match"]],
        ["yes" if x == "yes" else "other" for x in mc["match"]],
        ["yes", "other"],
    )
    print(f"Conditional on correct blind type (N={len(mc)}): "
          f"exact match agree {(mc['core_match']==mc['match']).sum()}/{len(mc)} = {mc_4_agree:.3f} "
          f"(kappa = {mc_4_kappa:.3f}); "
          f"yes vs non-yes agree {((mc['core_match']=='yes')==(mc['match']=='yes')).sum()}/{len(mc)} = "
          f"{mc_yes_agree:.3f} (kappa = {mc_yes_kappa:.3f})")

    # Loop-count agreement
    ml = m[m["core_match"].isin(["yes", "partly"]) & m["r2_true_match"].isin(["yes", "partly"])].copy()
    ml = ml.dropna(subset=["loop_count", "loops"])
    ml["l1"] = ml["loop_count"].astype(int)
    ml["l2"] = ml["loops"].astype(int)
    loop_exact = float((ml["l1"] == ml["l2"]).mean())
    l1_multi = np.where(ml["l1"] >= 2, "multi", "one")
    l2_multi = np.where(ml["l2"] >= 2, "multi", "one")
    loop_multi_agree = float((l1_multi == l2_multi).mean())
    loop_multi_kappa = cohen_kappa(list(l1_multi), list(l2_multi), ["one", "multi"])
    print(f"Loop count (both match true core, N={len(ml)}): "
          f"exact agree {(ml['l1']==ml['l2']).sum()}/{len(ml)} = {loop_exact:.3f}; "
          f"1 vs >=2 agree {(l1_multi==l2_multi).sum()}/{len(ml)} = {loop_multi_agree:.3f}, "
          f"kappa = {loop_multi_kappa:.3f}")

    # Multi-loop side-by-side table
    multi_any = m[(m["loop_count"].fillna(0) >= 2) | (m["loops"].fillna(0) >= 2)].sort_values("blind_id")
    print(f"\n=== All clips coded >=2 loops by either reader (N={len(multi_any)}) ===")
    cols_ml = ["blind_id", "label_name", "position", "duration", "core_match", "loop_count",
               "pred_type", "match", "loops"]
    print(multi_any[cols_ml].to_string(index=False))

    # 8. Pre-registered plan verdict
    c1_acc = acc_all >= 0.60
    c1_ci = ci_clip[0] > 0.50 and ci_sess[0] > 0.50
    v6_rec = pt7[pt7["type"].isin(h9.VERDICT_TYPES)]["recall"]
    n_ge50 = int((v6_rec >= 0.50).sum())
    c2_types = n_ge50 >= 5
    c3_read = read_agree >= 0.85
    c3_loop = loop_exact >= 0.80

    if c1_acc and c1_ci and c2_types and c3_read and c3_loop:
        verdict = "supported"
    elif acc_all < 0.40 or n_ge50 < 3:
        verdict = "refuted"
    else:
        verdict = "inconclusive"

    print("\n=== Pre-registered verdict (experiments/h9-blind-audit-plan.md) ===")
    print(f"  [1] Overall 7-way acc >= 0.60 and 95% CI lower > 0.50: "
          f"acc={acc_all:.3f}, clip_lo={ci_clip[0]:.3f}, sess_lo={ci_sess[0]:.3f} -> {'PASS' if (c1_acc and c1_ci) else 'FAIL'}")
    print(f"  [2] >= 5 of 6 main types with recall >= 0.50: {n_ge50} of 6 -> {'PASS' if c2_types else 'FAIL'}")
    print(f"  [3a] Readability agreement >= 0.85: {read_agree:.3f} -> {'PASS' if c3_read else 'FAIL'}")
    print(f"  [3b] Loop-count exact agreement >= 0.80: {loop_exact:.3f} -> {'PASS' if c3_loop else 'FAIL'}")
    print(f"plan verdict: {verdict}")

    # 9. Complete list of blind misclassifications for transparent counterexample audit
    err = m[m["correct"] == 0].sort_values(["label_name", "blind_id"])
    print(f"\n=== All blind misclassifications / abstentions (N={len(err)}) ===")
    for r in err.itertuples():
        n1 = "" if pd.isna(r.notes) else str(r.notes)
        l1 = "" if pd.isna(r.loop_count) else str(int(r.loop_count))
        l2 = "" if pd.isna(r.loops) else str(int(r.loops))
        print(f"  {r.blind_id} | true={r.label_name} #{r.position} t{r.whistle_type} ({r.duration:.2f}s) | "
              f"R1={r.core_match}(L{l1}) [{n1}] | "
              f"R2={r.pred_type}/{r.match}(L{l2},{r.confidence}) [{r.note}]")


if __name__ == "__main__":
    main()
