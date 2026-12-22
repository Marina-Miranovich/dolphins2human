"""H17 (T02): Do unanswered signature whistles elicit contact-call repeats or stops?

Tests the two-sided contact-call persistence (D < 0) vs conversation-quit (D > 0)
hypothesis on OpenWhistle (S01, classification unbalanced, revision 1026daf811)
using exact time-reversal control (D = F - R) and 200-world planted-reaction
calibration, adapted from whales2human T-1317 (S10).

Pre-registered plan: experiments/h17-unanswered-whistles-plan.md.
Reads labels.csv only (verifies SHA-256). Deterministic (seed 20261222).

Usage:
    python3 -I experiments/h17_unanswered_whistles.py --self-test
    python3 -I experiments/h17_unanswered_whistles.py "$D/S01/classification-unbalanced"
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

EXPECTED_SHA256 = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
PRIMARY_C = 10.0
PRIMARY_H = 10.0
PAST = 60.0
BURST_SPLIT = 60.0
RIDGE_LAMBDA = 1.0
SEED = 20261222
PERM_FLIPS = 20000
BOOT_DRAWS = 10000
PLANT_WORLDS = 200
PLANT_FLIPS = 999

SIG_TYPES = (
    "SW_Dana",
    "SW_Luna",
    "SW_Nana",
    "SW_Neo",
    "SW_Nikita",
    "SW_Shy",
    "SW_Yosefa",
)
COMMON_TYPES = (
    "SW_Dana",
    "SW_Luna",
    "SW_Nana",
    "SW_Neo",
    "SW_Nikita",
    "SW_Yosefa",
)
TYPE_TO_IDX = {t: k for k, t in enumerate(SIG_TYPES)}


def verify_sha256(csv_path: Path) -> str:
    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        sys.exit(
            f"SHA-256 mismatch for {csv_path.name}: got {digest}, "
            f"expected {EXPECTED_SHA256}"
        )
    return digest


def load_sessions(csv_path: Path):
    """Load signature-whistle sessions grouped by split."""
    df = pd.read_csv(csv_path)
    sw = df[df["label_name"].isin(SIG_TYPES)].copy()
    if sw.duplicated(subset=["name", "onset", "offset"]).any():
        sys.exit("Unexpected duplicate (name, onset, offset) in signature rows.")
    splits_seen = sw.groupby("name")["split"].nunique()
    if (splits_seen > 1).any():
        sys.exit("Session appears in multiple splits.")
    sw = sw.sort_values(["name", "onset", "offset", "index"], kind="mergesort")

    by_split: dict[str, list[tuple[str, str, float, np.ndarray, np.ndarray, np.ndarray]]] = {
        "train": [],
        "validation": [],
        "test": [],
    }
    for name, grp in sw.groupby("name", sort=True):
        sp = str(grp["split"].iloc[0])
        dur = float(grp["recording_duration"].iloc[0])
        s = grp["onset"].to_numpy(dtype=float)
        e = grp["offset"].to_numpy(dtype=float)
        lab = np.array([TYPE_TO_IDX[x] for x in grp["label_name"]], dtype=int)
        by_split[sp].append((str(name), sp, dur, s, e, lab))

    train_sw = sw[sw["split"] == "train"]
    med_dur = np.zeros(len(SIG_TYPES), dtype=float)
    for k, tp in enumerate(SIG_TYPES):
        sub = train_sw[train_sw["label_name"] == tp]
        med_dur[k] = float(np.median(sub["offset"] - sub["onset"]))
    return by_split, med_dur


def mirror_session(sess):
    """Exact time reversal t -> recording_duration - t."""
    name, sp, dur, s0, e0, lab0 = sess
    s = dur - e0
    e = dur - s0
    order = np.lexsort((e, s))
    return (name, sp, dur, s[order], e[order], lab0[order])


def extract_decisions(
    sessions,
    cue: float = PRIMARY_C,
    horizon: float = PRIMARY_H,
    past: float = PAST,
    rev: bool = False,
) -> np.ndarray:
    """Extract active-exchange opportunities and strictly causal history features.

    Columns:
      0: session_idx
      1: type_idx
      2: rev_flag (0=forward, 1=backward)
      3: stop (1 if no own-type whistle starts in (e_i, e_i + horizon])
      4: unanswered (1 if no other-type whistle starts in (e_i - cue, e_i])
      5: log_own_gap
      6: has_own_prev
      7: log_own_count
      8: log_other_count (in [cue, past) before e_i)
      9: log_burst_elapsed
     10: session_progress (s_i / recording_duration)
    """
    edge = max(past, horizon)
    blocks = []
    for s_idx, sess in enumerate(sessions):
        _, _, dur, s, e, lab = mirror_session(sess) if rev else sess
        n = len(s)
        if n < 2:
            continue
        reach = np.maximum.accumulate(e)
        b_id = np.r_[0, np.cumsum(s[1:] - reach[:-1] > BURST_SPLIT)]
        first_idx = np.r_[0, np.flatnonzero(b_id[1:] != b_id[:-1]) + 1]
        b_starts = s[first_idx][b_id]

        diff_type = lab[:, None] != lab[None, :]
        same_type = ~diff_type
        np.fill_diagonal(same_type, False)

        lag = e[:, None] - s[None, :]
        other_prev_cnt = np.sum(diff_type & (lag >= cue) & (lag < past), axis=1)
        valid = (s >= edge) & (e <= dur - edge) & (other_prev_cnt > 0)
        if not np.any(valid):
            continue
        idx = np.flatnonzero(valid)

        has_cue = np.any(diff_type[idx] & (lag[idx] >= 0.0) & (lag[idx] < cue), axis=1)
        unans = (~has_cue).astype(float)

        fut_gap = s[None, :] - e[idx, None]
        has_fut = np.any(same_type[idx] & (fut_gap > 0.0) & (fut_gap <= horizon), axis=1)
        stops = (~has_fut).astype(float)

        prev_gap = s[idx, None] - e[None, :]
        prev_mask = same_type[idx] & (prev_gap > 0.0) & (prev_gap <= past)
        n_own_prev = prev_mask.sum(axis=1)
        has_prev = (n_own_prev > 0).astype(float)
        min_gap = np.where(prev_mask, prev_gap, np.inf).min(axis=1)
        gap = np.where(n_own_prev > 0, np.maximum(min_gap, 0.1), past)

        burst_el = np.maximum(s[idx] - b_starts[idx], 0.0)
        sess_prog = s[idx] / dur

        blocks.append(
            np.column_stack(
                [
                    np.full(len(idx), float(s_idx)),
                    lab[idx].astype(float),
                    np.full(len(idx), float(int(rev))),
                    stops,
                    unans,
                    np.log(gap),
                    has_prev,
                    np.log1p(n_own_prev),
                    np.log1p(other_prev_cnt[idx]),
                    np.log1p(burst_el),
                    sess_prog,
                ]
            )
        )
    if not blocks:
        return np.zeros((0, 11), dtype=float)
    return np.vstack(blocks)


def build_features(tab: np.ndarray, include_type: bool = True, include_cue: bool = False) -> np.ndarray:
    cols = [tab[:, 5:11]]
    if include_type:
        tp = tab[:, 1].astype(int)
        oh = np.eye(len(SIG_TYPES), dtype=float)[tp][:, 1:]
        cols.append(oh)
    if include_cue:
        cols.append(tab[:, 4:5])
    return np.hstack(cols)


def fit_ridge_logit(X: np.ndarray, y: np.ndarray, lam: float = RIDGE_LAMBDA):
    """Newton-Raphson L2-penalized logistic regression on z-scored features."""
    mean = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd == 0.0] = 1.0
    Z = np.column_stack([np.ones(len(X), dtype=float), (X - mean) / sd])
    pen = np.r_[0.0, np.full(X.shape[1], lam, dtype=float)]
    beta = np.zeros(Z.shape[1], dtype=float)
    eye = 1e-9 * np.eye(len(beta), dtype=float)
    for _ in range(60):
        eta = np.clip(Z @ beta, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-eta))
        H = (Z * (p * (1.0 - p))[:, None]).T @ Z + np.diag(pen) + eye
        g = Z.T @ (y - p) - pen * beta
        step = np.linalg.solve(H, g)
        beta += step
        if np.abs(step).max() < 1e-11:
            break

    def predict(Q: np.ndarray) -> np.ndarray:
        Zq = np.column_stack([np.ones(len(Q), dtype=float), (Q - mean) / sd])
        return 1.0 / (1.0 + np.exp(-np.clip(Zq @ beta, -30.0, 30.0)))

    return predict, beta, mean, sd


def session_summaries(tab: np.ndarray, values: np.ndarray, n_sess: int):
    """Per-session, per-direction (n1, sum1, n0, sum0) and harmonic weights/diffs."""
    acc = np.zeros((n_sess, 2, 4), dtype=float)
    si = tab[:, 0].astype(int)
    bk = tab[:, 2].astype(int)
    un = tab[:, 4].astype(int)
    for k in range(len(tab)):
        if un[k] == 1:
            acc[si[k], bk[k], 0] += 1.0
            acc[si[k], bk[k], 1] += values[k]
        else:
            acc[si[k], bk[k], 2] += 1.0
            acc[si[k], bk[k], 3] += values[k]

    n1 = acc[:, :, 0]
    r1 = acc[:, :, 1]
    n0 = acc[:, :, 2]
    r0 = acc[:, :, 3]
    ok = (n1 > 0) & (n0 > 0)
    h = np.where(ok, n1 * n0 / np.maximum(n1 + n0, 1.0), 0.0)
    d = np.where(ok, r1 / np.maximum(n1, 1.0) - r0 / np.maximum(n0, 1.0), 0.0)
    return acc, ok, h, d


def compute_effects_and_inference(
    tab: np.ndarray,
    values: np.ndarray,
    n_sess: int,
    flips: int = PERM_FLIPS,
    boot: int = BOOT_DRAWS,
    seed: int = SEED,
):
    """Compute F, R, D = F - R, permutation p_F & p_D, and session-bootstrap 95% CIs."""
    _, ok, h, d = session_summaries(tab, values, n_sess)
    h_f, d_f = h[:, 0], d[:, 0]
    h_r, d_r = h[:, 1], d[:, 1]
    ok_f, ok_r = ok[:, 0], ok[:, 1]

    sum_hf = float(h_f.sum())
    sum_hr = float(h_r.sum())
    F = float((h_f * d_f).sum() / sum_hf) if sum_hf > 0 else float("nan")
    R = float((h_r * d_r).sum() / sum_hr) if sum_hr > 0 else float("nan")
    D = F - R

    F_eq = float(d_f[ok_f].mean()) if ok_f.any() else float("nan")
    R_eq = float(d_r[ok_r].mean()) if ok_r.any() else float("nan")
    D_eq = F_eq - R_eq

    rng = np.random.default_rng(seed)

    # Permutation p_D: independently flip direction of whole sessions
    turn = rng.integers(0, 2, size=(flips, n_sess))
    hf_p = np.where(turn == 0, h_f, h_r)
    df_p = np.where(turn == 0, d_f, d_r)
    hr_p = np.where(turn == 0, h_r, h_f)
    dr_p = np.where(turn == 0, d_r, d_f)
    F_null = (hf_p * df_p).sum(axis=1) / np.maximum(hf_p.sum(axis=1), 1e-12)
    R_null = (hr_p * dr_p).sum(axis=1) / np.maximum(hr_p.sum(axis=1), 1e-12)
    D_null = F_null - R_null
    p_D = float((1.0 + np.sum(np.abs(D_null) >= abs(D) - 1e-12)) / (1.0 + flips))

    # Permutation p_F: flip signs of whole sessions' contributions to F
    g_f = (h_f * d_f) / max(sum_hf, 1e-12)
    signs = rng.integers(0, 2, size=(flips, n_sess)) * 2 - 1
    F_sign_null = signs @ g_f
    p_F = float((1.0 + np.sum(np.abs(F_sign_null) >= abs(F) - 1e-12)) / (1.0 + flips))

    # Session-cluster bootstrap 95% CIs
    ci_F = ci_R = ci_D = (float("nan"), float("nan"))
    if boot > 0:
        w = rng.multinomial(n_sess, np.full(n_sess, 1.0 / n_sess), size=boot)
        F_b = (w @ (h_f * d_f)) / np.maximum(w @ h_f, 1e-12)
        R_b = (w @ (h_r * d_r)) / np.maximum(w @ h_r, 1e-12)
        D_b = F_b - R_b
        ci_F = tuple(float(x) for x in np.percentile(F_b, [2.5, 97.5]))
        ci_R = tuple(float(x) for x in np.percentile(R_b, [2.5, 97.5]))
        ci_D = tuple(float(x) for x in np.percentile(D_b, [2.5, 97.5]))

    return dict(
        F=F,
        R=R,
        D=D,
        p_F=p_F,
        p_D=p_D,
        ci_F=ci_F,
        ci_R=ci_R,
        ci_D=ci_D,
        F_eq=F_eq,
        R_eq=R_eq,
        D_eq=D_eq,
        n_qual_f=int(ok_f.sum()),
        n_qual_r=int(ok_r.sum()),
        pos_f=int((d_f[ok_f] > 0).sum()),
        neg_f=int((d_f[ok_f] < 0).sum()),
        pos_r=int((d_r[ok_r] > 0).sum()),
        neg_r=int((d_r[ok_r] < 0).sum()),
        h_f=h_f,
        d_f=d_f,
        h_r=h_r,
        d_r=d_r,
        ok_f=ok_f,
        ok_r=ok_r,
    )


def within_session_type_effects(tab: np.ndarray, res: np.ndarray, n_sess: int, seed: int = SEED):
    """Sensitivity: harmonic-weighted within-(session x type) F, R, D with session flips."""
    n_t = len(SIG_TYPES)
    # Accumulate per (session, type, direction)
    acc = np.zeros((n_sess, n_t, 2, 4), dtype=float)
    si = tab[:, 0].astype(int)
    tp = tab[:, 1].astype(int)
    bk = tab[:, 2].astype(int)
    un = tab[:, 4].astype(int)
    for k in range(len(tab)):
        if un[k] == 1:
            acc[si[k], tp[k], bk[k], 0] += 1.0
            acc[si[k], tp[k], bk[k], 1] += res[k]
        else:
            acc[si[k], tp[k], bk[k], 2] += 1.0
            acc[si[k], tp[k], bk[k], 3] += res[k]
    n1, r1, n0, r0 = acc[..., 0], acc[..., 1], acc[..., 2], acc[..., 3]
    ok = (n1 > 0) & (n0 > 0)
    h = np.where(ok, n1 * n0 / np.maximum(n1 + n0, 1.0), 0.0)
    d = np.where(ok, r1 / np.maximum(n1, 1.0) - r0 / np.maximum(n0, 1.0), 0.0)
    # Collapse to per-session total numerator and denominator in each direction
    num_f = (h[:, :, 0] * d[:, :, 0]).sum(axis=1)
    den_f = h[:, :, 0].sum(axis=1)
    num_r = (h[:, :, 1] * d[:, :, 1]).sum(axis=1)
    den_r = h[:, :, 1].sum(axis=1)
    F = float(num_f.sum() / max(den_f.sum(), 1e-12))
    R = float(num_r.sum() / max(den_r.sum(), 1e-12))
    D = F - R
    rng = np.random.default_rng(seed + 17)
    turn = rng.integers(0, 2, size=(PERM_FLIPS, n_sess))
    nf_p = np.where(turn == 0, num_f, num_r)
    df_p = np.where(turn == 0, den_f, den_r)
    nr_p = np.where(turn == 0, num_r, num_f)
    dr_p = np.where(turn == 0, den_r, den_f)
    D_null = nf_p.sum(axis=1) / np.maximum(df_p.sum(axis=1), 1e-12) - nr_p.sum(axis=1) / np.maximum(
        dr_p.sum(axis=1), 1e-12
    )
    p_D = float((1.0 + np.sum(np.abs(D_null) >= abs(D) - 1e-12)) / (1.0 + PERM_FLIPS))
    return F, R, D, p_D, int(ok[:, :, 0].sum()), int(ok[:, :, 1].sum())


def plant_world(
    sessions,
    med_dur: np.ndarray,
    rng: np.random.Generator,
    cue: float = PRIMARY_C,
    horizon: float = PRIMARY_H,
    past: float = PAST,
    effect: float = 0.0,
):
    """Randomly flip each session's timeline; plant quit (>0) or contact-call repeat (<0)."""
    edge = max(past, horizon)
    out = []
    for name, sp, dur, s0, e0, lab0 in sessions:
        if rng.random() < 0.5:
            s = dur - e0
            e = dur - s0
            order = np.lexsort((e, s))
            s, e, lab = s[order].copy(), e[order].copy(), lab0[order].copy()
        else:
            s, e, lab = s0.copy(), e0.copy(), lab0.copy()

        if effect > 0.0:
            keep = np.ones(len(s), dtype=bool)
            for tp in np.unique(lab):
                own_idx = np.flatnonzero(lab == tp)
                other_s = s[lab != tp]
                if len(other_s) == 0:
                    continue
                for i in own_idx:
                    if not keep[i] or s[i] < edge or e[i] > dur - edge:
                        continue
                    lag = e[i] - other_s
                    if np.any((lag >= cue) & (lag < past)) and not np.any(
                        (lag >= 0.0) & (lag < cue)
                    ):
                        if rng.random() < effect:
                            drop = own_idx[(s[own_idx] > e[i]) & (s[own_idx] <= e[i] + horizon)]
                            keep[drop] = False
            s, e, lab = s[keep], e[keep], lab[keep]
        elif effect < 0.0:
            q = -effect
            add_s, add_e, add_l = [], [], []
            for tp in np.unique(lab):
                own_idx = np.flatnonzero(lab == tp)
                other_s = s[lab != tp]
                if len(other_s) == 0:
                    continue
                d_tp = float(med_dur[tp])
                hi_u = min(horizon - d_tp - 0.1, 10.0)
                lo_u = min(1.0, hi_u * 0.5)
                for i in own_idx:
                    if s[i] < edge or e[i] > dur - edge:
                        continue
                    lag = e[i] - other_s
                    if np.any((lag >= cue) & (lag < past)) and not np.any(
                        (lag >= 0.0) & (lag < cue)
                    ):
                        has_rep = np.any((s[own_idx] > e[i]) & (s[own_idx] <= e[i] + horizon))
                        if not has_rep and rng.random() < q:
                            u = rng.uniform(lo_u, hi_u)
                            ns = e[i] + u
                            ne = ns + d_tp
                            if ne < dur - 1.0:
                                add_s.append(ns)
                                add_e.append(ne)
                                add_l.append(tp)
            if add_s:
                s = np.concatenate([s, add_s])
                e = np.concatenate([e, add_e])
                lab = np.concatenate([lab, add_l])
                order = np.lexsort((e, s))
                s, e, lab = s[order], e[order], lab[order]
        out.append((name, sp, dur, s, e, lab))
    return out


def run_planted_calibration(
    held_sessions,
    med_dur: np.ndarray,
    pred_fn,
    obs_D: float,
    worlds: int = PLANT_WORLDS,
):
    """200-world planted-reaction calibration on the real held-out session timelines."""
    effects = [0.0, 0.05, 0.10, 0.15, 0.20, -0.05, -0.10, -0.15, -0.20]
    n_sess = len(held_sessions)
    rows = []
    for idx_e, eff in enumerate(effects):
        rng = np.random.default_rng(SEED + 5000 + idx_e * 97)
        res_list = []
        for w in range(worlds):
            pw = plant_world(
                held_sessions,
                med_dur,
                rng,
                cue=PRIMARY_C,
                horizon=PRIMARY_H,
                past=PAST,
                effect=eff,
            )
            tf = extract_decisions(pw, PRIMARY_C, PRIMARY_H, PAST, rev=False)
            tr = extract_decisions(pw, PRIMARY_C, PRIMARY_H, PAST, rev=True)
            tab = np.vstack([tf, tr])
            p_hat = pred_fn(build_features(tab, include_type=True))
            resid = tab[:, 3] - p_hat
            sc = compute_effects_and_inference(
                tab, resid, n_sess, flips=PLANT_FLIPS, boot=0, seed=SEED + 10000 + idx_e * 1000 + w
            )
            if eff == 0.0:
                det = sc["p_D"] <= 0.05
                as_small = abs(sc["D"]) >= abs(obs_D)
            elif eff > 0.0:
                det = (sc["p_D"] <= 0.05) and (sc["D"] > 0.0)
                as_small = sc["D"] <= obs_D
            else:
                det = (sc["p_D"] <= 0.05) and (sc["D"] < 0.0)
                as_small = sc["D"] >= obs_D
            res_list.append((sc["F"], sc["R"], sc["D"], float(det), float(as_small)))
        arr = np.array(res_list, dtype=float)
        rows.append(
            dict(
                effect=eff,
                mean_F=float(arr[:, 0].mean()),
                mean_R=float(arr[:, 1].mean()),
                mean_D=float(arr[:, 2].mean()),
                sd_D=float(arr[:, 2].std()),
                power=float(arr[:, 3].mean()),
                tail_vs_obs=float(arr[:, 4].mean()),
            )
        )
    return rows


def independent_recount(csv_path: Path):
    """Zero-shared-code plain-loop recount of counts, F_raw, R_raw, D_raw, F, R, D.

    Uses only Python csv.DictReader and plain loops (no pandas, no shared functions,
    no vectorized pairwise matrices).
    """
    sig_set = {"SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy", "SW_Yosefa"}
    type_order = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy", "SW_Yosefa"]
    t_map = {t: i for i, t in enumerate(type_order)}

    raw_by_sess = defaultdict(list)
    sess_split = {}
    sess_dur = {}
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            tp = row["label_name"]
            if tp not in sig_set:
                continue
            nm = row["name"]
            sess_split[nm] = row["split"]
            sess_dur[nm] = float(row["recording_duration"])
            raw_by_sess[nm].append((float(row["onset"]), float(row["offset"]), t_map[tp]))

    train_names = sorted(nm for nm, sp in sess_split.items() if sp == "train")
    held_names = sorted(nm for nm, sp in sess_split.items() if sp in ("validation", "test"))

    def plain_extract(names, rev_flag):
        records = []
        for s_idx, nm in enumerate(names):
            T = sess_dur[nm]
            items = []
            for s0, e0, tp in raw_by_sess[nm]:
                if rev_flag:
                    items.append((T - e0, T - s0, tp))
                else:
                    items.append((s0, e0, tp))
            items.sort(key=lambda x: (x[0], x[1]))
            if len(items) < 2:
                continue
            # Burst starts (gap > 60s)
            b_starts = []
            cur_start = items[0][0]
            cur_reach = items[0][1]
            for s_i, e_i, _ in items:
                if s_i - cur_reach > 60.0:
                    cur_start = s_i
                if e_i > cur_reach:
                    cur_reach = e_i
                b_starts.append(cur_start)

            n = len(items)
            for i in range(n):
                s_i, e_i, tp_i = items[i]
                if s_i < 60.0 or e_i > T - 60.0:
                    continue
                other_prev = 0
                has_cue = False
                for j in range(n):
                    if items[j][2] == tp_i:
                        continue
                    lag = e_i - items[j][0]
                    if 10.0 <= lag < 60.0:
                        other_prev += 1
                    if 0.0 <= lag < 10.0:
                        has_cue = True
                if other_prev == 0:
                    continue
                unans = 0 if has_cue else 1
                has_fut = False
                n_own_prev = 0
                best_prev_gap = None
                for j in range(n):
                    if j == i or items[j][2] != tp_i:
                        continue
                    s_j, e_j, _ = items[j]
                    if s_j > e_i and s_j <= e_i + 10.0:
                        has_fut = True
                    if e_j < s_i and s_i - e_j <= 60.0:
                        n_own_prev += 1
                        g = s_i - e_j
                        if best_prev_gap is None or g < best_prev_gap:
                            best_prev_gap = g
                stop = 0 if has_fut else 1
                if n_own_prev > 0:
                    gap_val = best_prev_gap if best_prev_gap > 0.1 else 0.1
                    has_prev = 1.0
                else:
                    gap_val = 60.0
                    has_prev = 0.0
                b_el = s_i - b_starts[i]
                if b_el < 0.0:
                    b_el = 0.0
                feats = [
                    math.log(gap_val),
                    has_prev,
                    math.log1p(n_own_prev),
                    math.log1p(other_prev),
                    math.log1p(b_el),
                    s_i / T,
                ]
                for k in range(1, 7):
                    feats.append(1.0 if tp_i == k else 0.0)
                records.append((s_idx, tp_i, rev_flag, stop, unans, feats))
        return records

    tr_rec = plain_extract(train_names, 0) + plain_extract(train_names, 1)
    he_f = plain_extract(held_names, 0)
    he_r = plain_extract(held_names, 1)

    # Fit ridge logistic regression independently
    X_tr = np.array([r[5] for r in tr_rec], dtype=float)
    y_tr = np.array([r[3] for r in tr_rec], dtype=float)
    mu = np.mean(X_tr, axis=0)
    sd = np.std(X_tr, axis=0)
    sd = np.where(sd == 0.0, 1.0, sd)
    Z_tr = np.hstack([np.ones((len(X_tr), 1)), (X_tr - mu) / sd])
    dim = Z_tr.shape[1]
    pen = np.array([0.0] + [1.0] * (dim - 1), dtype=float)
    w = np.zeros(dim, dtype=float)
    for _ in range(60):
        z = np.clip(Z_tr @ w, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-z))
        hess = (Z_tr * (p * (1.0 - p))[:, None]).T @ Z_tr + np.diag(pen) + 1e-9 * np.eye(dim)
        grad = Z_tr.T @ (y_tr - p) - pen * w
        delta = np.linalg.solve(hess, grad)
        w = w + delta
        if float(np.max(np.abs(delta))) < 1e-11:
            break

    def agg_plain(recs):
        by_s = defaultdict(lambda: [[], [], [], []])  # raw1, raw0, res1, res0
        for s_idx, _, _, stop, unans, feats in recs:
            zf = np.array([1.0] + [(feats[k] - mu[k]) / sd[k] for k in range(len(feats))], dtype=float)
            phat = 1.0 / (1.0 + math.exp(-float(np.clip(np.dot(zf, w), -30.0, 30.0))))
            rv = float(stop) - phat
            if unans == 1:
                by_s[s_idx][0].append(float(stop))
                by_s[s_idx][2].append(rv)
            else:
                by_s[s_idx][1].append(float(stop))
                by_s[s_idx][3].append(rv)
        num_raw = den_raw = num_adj = den_adj = 0.0
        for s_idx, (y1, y0, r1, r0) in by_s.items():
            if len(y1) > 0 and len(y0) > 0:
                hw = (len(y1) * len(y0)) / float(len(y1) + len(y0))
                num_raw += hw * (sum(y1) / len(y1) - sum(y0) / len(y0))
                den_raw += hw
                num_adj += hw * (sum(r1) / len(r1) - sum(r0) / len(r0))
                den_adj += hw
        return (
            len(recs),
            sum(r[4] for r in recs),
            sum(r[3] for r in recs),
            num_raw / den_raw,
            num_adj / den_adj,
        )

    nf, unf, stf, F_raw, F_adj = agg_plain(he_f)
    nr, unr, str_, R_raw, R_adj = agg_plain(he_r)
    return dict(
        n_fwd=nf,
        unans_fwd=unf,
        stops_fwd=stf,
        n_rev=nr,
        unans_rev=unr,
        stops_rev=str_,
        F_raw=F_raw,
        R_raw=R_raw,
        D_raw=F_raw - R_raw,
        F=F_adj,
        R=R_adj,
        D=F_adj - R_adj,
    )


def self_test():
    """Unit tests for symmetry, edge guards, causality, and estimator math."""
    # Synthetic session: T = 500s
    # Type 0 at 100-101, 108-109, 140-141; Type 1 at 70-71, 95-96, 120-121
    s = np.array([70.0, 95.0, 100.0, 108.0, 120.0, 140.0])
    e = s + 1.0
    lab = np.array([1, 1, 0, 0, 1, 0])
    sess = [("syn", "train", 500.0, s, e, lab)]

    # Forward C=10, H=10, PAST=60:
    # - 100-101 (type 0): other starts at 70 (lag=31 in [10,60)), 95 (lag=6 in [0,10)) -> answered (0), next own at 108 in (101,111] -> stop=0
    # - 108-109 (type 0): other starts at 70 (lag=39), 95 (lag=14 in [10,60)); none in [0,10) -> unanswered (1), next own at 140 > 119 -> stop=1
    # - 120-121 (type 1): other starts at 100 (lag=21), 108 (lag=13) -> unanswered (1), no next type 1 -> stop=1
    # - 140-141 (type 0): other starts at 120 (lag=21) -> unanswered (1), no next type 0 -> stop=1
    fwd = extract_decisions(sess, cue=10.0, horizon=10.0, past=60.0, rev=False)
    assert len(fwd) == 4, fwd
    assert fwd[:, 4].tolist() == [0.0, 1.0, 1.0, 1.0], fwd[:, 4]
    assert fwd[:, 3].tolist() == [0.0, 1.0, 1.0, 1.0], fwd[:, 3]

    # Exact involution check: mirror(mirror(sess)) == sess, and Fwd(mirror) == Rev(orig)
    mir = [mirror_session(sess[0])]
    rev = extract_decisions(sess, cue=10.0, horizon=10.0, past=60.0, rev=True)
    fwd_mir = extract_decisions(mir, cue=10.0, horizon=10.0, past=60.0, rev=False)
    rev_mir = extract_decisions(mir, cue=10.0, horizon=10.0, past=60.0, rev=True)
    assert np.allclose(np.delete(fwd_mir, 2, 1), np.delete(rev, 2, 1), atol=1e-12)
    assert np.allclose(np.delete(rev_mir, 2, 1), np.delete(fwd, 2, 1), atol=1e-12)

    # Check overlapping same-type whistle does not leak into future outcome:
    # Type 0 at 100-102 and 101-101.5 (starts before 102 ends); Type 1 at 70-71.
    s2 = np.array([70.0, 100.0, 101.0])
    e2 = np.array([71.0, 102.0, 101.5])
    l2 = np.array([1, 0, 0])
    f2 = extract_decisions([("ov", "train", 500.0, s2, e2, l2)], cue=10.0, horizon=10.0, past=60.0, rev=False)
    assert f2[0, 3] == 1.0, "Overlapping whistle starting before e_i leaked into outcome!"

    # Check direction-flip symmetry of D
    rng = np.random.default_rng(1)
    n_s = 30
    tab = []
    for si in range(n_s):
        for bk in (0, 1):
            for _ in range(12):
                tab.append([si, rng.integers(0, 7), bk, rng.integers(0, 2), rng.integers(0, 2), 0, 0, 0, 0, 0, 0.5])
    tab = np.array(tab, float)
    sc = compute_effects_and_inference(tab, tab[:, 3] - 0.5, n_s, flips=999, boot=500, seed=42)
    tab_sw = tab.copy()
    tab_sw[:, 2] = 1.0 - tab_sw[:, 2]
    sc_sw = compute_effects_and_inference(tab_sw, tab_sw[:, 3] - 0.5, n_s, flips=999, boot=500, seed=42)
    assert abs(sc["D"] + sc_sw["D"]) < 1e-12
    print("self-test passed")


def evaluate_all(data_dir: Path):
    csv_path = data_dir / "labels.csv"
    if not csv_path.exists():
        sys.exit(f"Missing {csv_path}")
    sha = verify_sha256(csv_path)
    print(f"labels.csv SHA-256: {sha} (verified)")

    by_split, med_dur = load_sessions(csv_path)
    train_sess = by_split["train"]
    val_sess = by_split["validation"]
    test_sess = by_split["test"]
    held_sess = sorted(val_sess + test_sess, key=lambda x: x[0])

    print(
        f"Sessions (signature whistles): train={len(train_sess)} "
        f"({sum(len(s[3]) for s in train_sess)}), "
        f"validation={len(val_sess)} ({sum(len(s[3]) for s in val_sess)}), "
        f"test={len(test_sess)} ({sum(len(s[3]) for s in test_sess)}), "
        f"held-out pooled={len(held_sess)} ({sum(len(s[3]) for s in held_sess)})"
    )

    # Exact involution check on train sessions
    tr_f = extract_decisions(train_sess, PRIMARY_C, PRIMARY_H, PAST, rev=False)
    tr_r = extract_decisions(train_sess, PRIMARY_C, PRIMARY_H, PAST, rev=True)
    tr_mir_f = extract_decisions([mirror_session(s) for s in train_sess], PRIMARY_C, PRIMARY_H, PAST, rev=False)
    inv_err = float(np.max(np.abs(np.delete(tr_mir_f, 2, 1) - np.delete(tr_r, 2, 1))))
    print(f"Exact involution check on train: max|Fwd(mirror) - Rev(orig)| = {inv_err:.2e}")
    assert inv_err < 1e-12

    # Fit primary history baseline strictly on train (forward + backward pooled, blind to direction)
    tr_tab = np.vstack([tr_f, tr_r])
    pred_primary, _, _, _ = fit_ridge_logit(build_features(tr_tab, include_type=True), tr_tab[:, 3])
    pred_notype, _, _, _ = fit_ridge_logit(build_features(tr_tab, include_type=False), tr_tab[:, 3])
    pred_with_cue, _, _, _ = fit_ridge_logit(
        build_features(tr_tab, include_type=True, include_cue=True), tr_tab[:, 3]
    )

    # Score held-out validation + test pooled ONCE
    he_f = extract_decisions(held_sess, PRIMARY_C, PRIMARY_H, PAST, rev=False)
    he_r = extract_decisions(held_sess, PRIMARY_C, PRIMARY_H, PAST, rev=True)
    he_tab = np.vstack([he_f, he_r])
    n_held = len(held_sess)

    p_hat = pred_primary(build_features(he_tab, include_type=True))
    res_primary = he_tab[:, 3] - p_hat

    # Counts summary
    print("\n=== PRIMARY OPPORTUNITY COUNTS (C=10 s, H=10 s, P=60 s, M=60 s) ===")
    print(
        f"{'Split/Dir':14s} {'Opps':>5s} {'Sess':>5s} {'Both':>5s} "
        f"{'Unans':>6s} {'StopUn':>7s} {'RateUn':>7s} "
        f"{'Ans':>6s} {'StopAn':>7s} {'RateAn':>7s}"
    )
    for label, sub_tab, n_s in [
        ("train Fwd", tr_f, len(train_sess)),
        ("train Rev", tr_r, len(train_sess)),
        ("held-out Fwd", he_f, n_held),
        ("held-out Rev", he_r, n_held),
    ]:
        u = sub_tab[sub_tab[:, 4] == 1]
        a = sub_tab[sub_tab[:, 4] == 0]
        sess_ids = np.unique(sub_tab[:, 0].astype(int))
        both = sum(
            1
            for si in sess_ids
            if np.any((sub_tab[:, 0] == si) & (sub_tab[:, 4] == 1))
            and np.any((sub_tab[:, 0] == si) & (sub_tab[:, 4] == 0))
        )
        print(
            f"{label:14s} {len(sub_tab):5d} {len(sess_ids):5d} {both:5d} "
            f"{len(u):6d} {int(u[:, 3].sum()):7d} {u[:, 3].mean():7.4f} "
            f"{len(a):6d} {int(a[:, 3].sum()):7d} {a[:, 3].mean():7.4f}"
        )

    # Primary scores (raw and history-adjusted)
    raw_sc = compute_effects_and_inference(he_tab, he_tab[:, 3], n_held, seed=SEED)
    adj_sc = compute_effects_and_inference(he_tab, res_primary, n_held, seed=SEED)

    print("\n=== PRIMARY HELD-OUT RESULTS (116 sessions, C=10 s, H=10 s) ===")
    print(
        f"{'Estimator':24s} {'F (95% CI)':>24s} {'p_F':>8s} "
        f"{'R (95% CI)':>24s} {'D = F - R (95% CI)':>24s} {'p_D':>8s}"
    )
    for nm, sc in [("Raw within-session", raw_sc), ("History-adjusted (main)", adj_sc)]:
        f_s = f"{sc['F']:+.4f} [{sc['ci_F'][0]:+.4f},{sc['ci_F'][1]:+.4f}]"
        r_s = f"{sc['R']:+.4f} [{sc['ci_R'][0]:+.4f},{sc['ci_R'][1]:+.4f}]"
        d_s = f"{sc['D']:+.4f} [{sc['ci_D'][0]:+.4f},{sc['ci_D'][1]:+.4f}]"
        print(f"{nm:24s} {f_s:>24s} {sc['p_F']:8.4f} {r_s:>24s} {d_s:>24s} {sc['p_D']:8.4f}")

    # Weighting, stratification, no-type baseline, split breakdown, log-loss
    print("\n=== WEIGHTING, STRATIFICATION & BASELINE DIAGNOSTICS (C=10 s, H=10 s) ===")
    print(
        f"Equal-session weighted : F={adj_sc['F_eq']:+.4f} (pos {adj_sc['pos_f']}/{adj_sc['n_qual_f']}, "
        f"neg {adj_sc['neg_f']}/{adj_sc['n_qual_f']}), "
        f"R={adj_sc['R_eq']:+.4f} (pos {adj_sc['pos_r']}/{adj_sc['n_qual_r']}, "
        f"neg {adj_sc['neg_r']}/{adj_sc['n_qual_r']}), D={adj_sc['D_eq']:+.4f}"
    )
    st_F, st_R, st_D, st_pD, st_nf, st_nr = within_session_type_effects(he_tab, res_primary, n_held)
    print(
        f"Within-(session x type): F={st_F:+.4f} ({st_nf} strata), "
        f"R={st_R:+.4f} ({st_nr} strata), D={st_D:+.4f}, p_D={st_pD:.4f}"
    )
    res_nt = he_tab[:, 3] - pred_notype(build_features(he_tab, include_type=False))
    nt_sc = compute_effects_and_inference(he_tab, res_nt, n_held, boot=2000, seed=SEED + 3)
    print(
        f"No-type history model  : F={nt_sc['F']:+.4f} (p_F={nt_sc['p_F']:.4f}), "
        f"R={nt_sc['R']:+.4f}, D={nt_sc['D']:+.4f} "
        f"[{nt_sc['ci_D'][0]:+.4f},{nt_sc['ci_D'][1]:+.4f}], p_D={nt_sc['p_D']:.4f}"
    )

    # Validation vs Test split breakdown (using the same train-fit model)
    for sp_name in ("validation", "test"):
        sp_idx = [i for i, s in enumerate(held_sess) if s[1] == sp_name]
        sp_map = {old: new for new, old in enumerate(sp_idx)}
        m = np.isin(he_tab[:, 0].astype(int), sp_idx)
        sub = he_tab[m].copy()
        sub[:, 0] = [sp_map[int(x)] for x in sub[:, 0]]
        sc_sp = compute_effects_and_inference(sub, res_primary[m], len(sp_idx), flips=5000, boot=2000, seed=SEED + 5)
        print(
            f"Split {sp_name:10s} ({len(sp_idx):2d} sess): "
            f"Fwd={int((sub[:,2]==0).sum()):4d}, Rev={int((sub[:,2]==1).sum()):4d}, "
            f"F={sc_sp['F']:+.4f} (p_F={sc_sp['p_F']:.4f}), R={sc_sp['R']:+.4f}, "
            f"D={sc_sp['D']:+.4f}, p_D={sc_sp['p_D']:.4f}"
        )

    # Held-out log-likelihood gain when adding cue to history model
    p_base = np.clip(p_hat, 1e-12, 1.0 - 1e-12)
    p_cue = np.clip(pred_with_cue(build_features(he_tab, include_type=True, include_cue=True)), 1e-12, 1.0 - 1e-12)
    for bk, lbl in ((0, "Fwd"), (1, "Rev")):
        m = he_tab[:, 2] == bk
        y = he_tab[m, 3]
        ll_base = float(np.mean(y * np.log2(p_base[m]) + (1 - y) * np.log2(1 - p_base[m])))
        ll_cue = float(np.mean(y * np.log2(p_cue[m]) + (1 - y) * np.log2(1 - p_cue[m])))
        print(f"Held-out log2-likelihood ({lbl}): base={ll_base:+.5f}, +cue={ll_cue:+.5f}, gain={ll_cue - ll_base:+.5f} bits")

    # Leave-one-session-out (LOSO) across all 116 held-out sessions
    h_f, d_f, h_r, d_r = adj_sc["h_f"], adj_sc["d_f"], adj_sc["h_r"], adj_sc["d_r"]
    tot_hf, tot_nf = float(h_f.sum()), float((h_f * d_f).sum())
    tot_hr, tot_nr = float(h_r.sum()), float((h_r * d_r).sum())
    loso_D = []
    for si in range(n_held):
        F_i = (tot_nf - h_f[si] * d_f[si]) / (tot_hf - h_f[si])
        R_i = (tot_nr - h_r[si] * d_r[si]) / (tot_hr - h_r[si])
        loso_D.append((F_i - R_i, held_sess[si][0], F_i, R_i))
    loso_vals = [x[0] for x in loso_D]
    min_loso = min(loso_D, key=lambda x: x[0])
    max_loso = max(loso_D, key=lambda x: x[0])
    print("\n=== LEAVE-ONE-SESSION-OUT (116 held-out sessions) ===")
    print(
        f"D range: [{min_loso[0]:+.4f} (without {min_loso[1]}), "
        f"{max_loso[0]:+.4f} (without {max_loso[1]})] | "
        f"folds < 0: {sum(x < 0 for x in loso_vals)}/{n_held}, "
        f"folds > 0: {sum(x > 0 for x in loso_vals)}/{n_held}"
    )

    # Per-dolphin breakdown (all 6 common signature types + SW_Shy)
    print("\n=== PER-SIGNATURE-TYPE BREAKDOWN (held-out, C=10 s, H=10 s) ===")
    print(
        f"{'Type':10s} {'FwdN':>5s} {'Un/An':>9s} {'RawStopU/A':>13s} "
        f"{'RevN':>5s} {'F_adj':>8s} {'R_adj':>8s} {'D_adj':>8s} {'p_D':>7s} {'QualF/R':>8s}"
    )
    for tp_name in (*COMMON_TYPES, "SW_Shy"):
        tid = TYPE_TO_IDX[tp_name]
        m = he_tab[:, 1].astype(int) == tid
        sub = he_tab[m]
        sub_res = res_primary[m]
        mf = sub[:, 2] == 0
        mr = sub[:, 2] == 1
        uf = sub[mf & (sub[:, 4] == 1)]
        af = sub[mf & (sub[:, 4] == 0)]
        ru = f"{uf[:,3].mean():.3f}" if len(uf) else "  nan"
        ra = f"{af[:,3].mean():.3f}" if len(af) else "  nan"
        sc_t = compute_effects_and_inference(sub, sub_res, n_held, flips=5000, boot=0, seed=SEED + 100 + tid)
        print(
            f"{tp_name:10s} {int(mf.sum()):5d} {len(uf):4d}/{len(af):<4d} {ru:>6s}/{ra:<6s} "
            f"{int(mr.sum()):5d} {sc_t['F']:+8.4f} {sc_t['R']:+8.4f} {sc_t['D']:+8.4f} "
            f"{sc_t['p_D']:7.4f} {sc_t['n_qual_f']:3d}/{sc_t['n_qual_r']:<4d}"
        )

    # Window sensitivity: C in {5, 10, 15, 20} s x H in {10, 30, 60} s
    print("\n=== WINDOW SENSITIVITY GRID (C in {5,10,15,20} s x H in {10,30,60} s) ===")
    print(
        f"{'C':>3s} {'H':>3s} {'FwdN':>5s} {'RevN':>5s} "
        f"{'F_raw':>8s} {'R_raw':>8s} {'D_raw':>8s} "
        f"{'F_adj':>8s} {'R_adj':>8s} {'D_adj':>8s} {'p_D':>7s}"
    )
    for c_val in (5.0, 10.0, 15.0, 20.0):
        for h_val in (10.0, 30.0, 60.0):
            tf_tr = extract_decisions(train_sess, c_val, h_val, PAST, rev=False)
            tr_tr = extract_decisions(train_sess, c_val, h_val, PAST, rev=True)
            t_tr = np.vstack([tf_tr, tr_tr])
            pf_ch, _, _, _ = fit_ridge_logit(build_features(t_tr, include_type=True), t_tr[:, 3])
            tf_he = extract_decisions(held_sess, c_val, h_val, PAST, rev=False)
            tr_he = extract_decisions(held_sess, c_val, h_val, PAST, rev=True)
            t_he = np.vstack([tf_he, tr_he])
            r_he = t_he[:, 3] - pf_ch(build_features(t_he, include_type=True))
            sc_raw = compute_effects_and_inference(t_he, t_he[:, 3], n_held, flips=2000, boot=0, seed=SEED + int(c_val * 10 + h_val))
            sc_adj = compute_effects_and_inference(t_he, r_he, n_held, flips=5000, boot=0, seed=SEED + int(c_val * 10 + h_val))
            tag = "*" if (c_val == PRIMARY_C and h_val == PRIMARY_H) else " "
            print(
                f"{c_val:3.0f} {h_val:3.0f}{tag}{len(tf_he):4d} {len(tr_he):5d} "
                f"{sc_raw['F']:+8.4f} {sc_raw['R']:+8.4f} {sc_raw['D']:+8.4f} "
                f"{sc_adj['F']:+8.4f} {sc_adj['R']:+8.4f} {sc_adj['D']:+8.4f} {sc_adj['p_D']:7.4f}"
            )

    # Counterexamples (opportunities & sessions)
    u_he = he_f[he_f[:, 4] == 1]
    a_he = he_f[he_f[:, 4] == 0]
    print("\n=== COUNTEREXAMPLES (held-out Forward, C=10 s, H=10 s) ===")
    print(
        f"Unanswered: {int((u_he[:,3]==0).sum())} repeated vs {int((u_he[:,3]==1).sum())} stopped "
        f"(total {len(u_he)})"
    )
    print(
        f"Answered  : {int((a_he[:,3]==0).sum())} repeated vs {int((a_he[:,3]==1).sum())} stopped "
        f"(total {len(a_he)})"
    )
    sess_rows = []
    for si in range(n_held):
        if adj_sc["ok_f"][si] and adj_sc["ok_r"][si]:
            sess_rows.append(
                (
                    adj_sc["d_f"][si] - adj_sc["d_r"][si],
                    adj_sc["d_f"][si],
                    adj_sc["d_r"][si],
                    adj_sc["h_f"][si],
                    held_sess[si][0],
                )
            )
    sess_rows.sort(key=lambda x: x[0])
    print("Strongest negative session D_s (contact-call direction):")
    for ds, df_s, dr_s, w_s, nm in sess_rows[:3]:
        print(f"  {nm:28s}: F_s={df_s:+.3f}, R_s={dr_s:+.3f}, D_s={ds:+.3f} (w_F={w_s:.2f})")
    print("Strongest positive session D_s (conversation-quit direction):")
    for ds, df_s, dr_s, w_s, nm in sess_rows[-3:][::-1]:
        print(f"  {nm:28s}: F_s={df_s:+.3f}, R_s={dr_s:+.3f}, D_s={ds:+.3f} (w_F={w_s:.2f})")

    # 200-World Planted-Reaction Calibration on the real held-out session timelines
    print(f"\n=== {PLANT_WORLDS}-WORLD PLANTED-REACTION CALIBRATION (116 held-out timelines, C=10 s, H=10 s) ===")
    cal_rows = run_planted_calibration(held_sess, med_dur, pred_primary, adj_sc["D"], worlds=PLANT_WORLDS)
    print(
        f"{'Planted':>9s} {'Mean F':>8s} {'Mean R':>8s} {'Mean D':>8s} "
        f"{'SD(D)':>7s} {'FA/Power':>9s} {'TailVsObs':>10s}"
    )
    for row in cal_rows:
        eff_str = f"{row['effect']:+.0%}" if row["effect"] != 0.0 else "0% (null)"
        print(
            f"{eff_str:>9s} {row['mean_F']:+8.4f} {row['mean_R']:+8.4f} {row['mean_D']:+8.4f} "
            f"{row['sd_D']:7.4f} {row['power']:9.3f} {row['tail_vs_obs']:10.3f}"
        )

    # Independent zero-shared-code recount
    print("\n=== INDEPENDENT ZERO-SHARED-CODE RECOUNT ===")
    rec = independent_recount(csv_path)
    diffs = {
        "n_fwd": abs(rec["n_fwd"] - len(he_f)),
        "unans_fwd": abs(rec["unans_fwd"] - int(he_f[:, 4].sum())),
        "stops_fwd": abs(rec["stops_fwd"] - int(he_f[:, 3].sum())),
        "n_rev": abs(rec["n_rev"] - len(he_r)),
        "unans_rev": abs(rec["unans_rev"] - int(he_r[:, 4].sum())),
        "stops_rev": abs(rec["stops_rev"] - int(he_r[:, 3].sum())),
        "F_raw": abs(rec["F_raw"] - raw_sc["F"]),
        "R_raw": abs(rec["R_raw"] - raw_sc["R"]),
        "D_raw": abs(rec["D_raw"] - raw_sc["D"]),
        "F": abs(rec["F"] - adj_sc["F"]),
        "R": abs(rec["R"] - adj_sc["R"]),
        "D": abs(rec["D"] - adj_sc["D"]),
    }
    max_diff = max(diffs.values())
    print(
        f"Recount Fwd: n={rec['n_fwd']}, unans={rec['unans_fwd']}, stops={rec['stops_fwd']} | "
        f"Rev: n={rec['n_rev']}, unans={rec['unans_rev']}, stops={rec['stops_rev']}"
    )
    print(
        f"Recount raw: F={rec['F_raw']:+.9f}, R={rec['R_raw']:+.9f}, D={rec['D_raw']:+.9f}"
    )
    print(
        f"Recount adj: F={rec['F']:+.9f}, R={rec['R']:+.9f}, D={rec['D']:+.9f}"
    )
    print(f"Max abs difference vs primary pipeline: {max_diff:.3e} (threshold < 1e-9)")
    assert max_diff < 1e-9, f"Recount mismatch: {diffs}"

    # Pre-registered verdict
    ci_lo, ci_hi = adj_sc["ci_D"]
    sup_contact = (
        adj_sc["F"] < 0.0
        and adj_sc["p_F"] <= 0.05
        and adj_sc["D"] < 0.0
        and adj_sc["p_D"] <= 0.05
        and ci_hi < 0.0
        and all(v < 0.0 for v in loso_vals)
    )
    sup_quit = (
        adj_sc["F"] > 0.0
        and adj_sc["p_F"] <= 0.05
        and adj_sc["D"] > 0.0
        and adj_sc["p_D"] <= 0.05
        and ci_lo > 0.0
        and all(v > 0.0 for v in loso_vals)
    )
    refuted = (
        (not sup_contact)
        and (not sup_quit)
        and (adj_sc["p_D"] > 0.05)
        and (ci_lo <= 0.0 <= ci_hi)
        and (abs(adj_sc["D"]) < 0.05)
    )
    if sup_contact:
        verdict = "supported (contact-call)"
    elif sup_quit:
        verdict = "supported (conversation-quit)"
    elif refuted:
        verdict = "refuted"
    else:
        verdict = "inconclusive"

    print(f"\nplan verdict: {verdict}")


def main():
    ap = argparse.ArgumentParser(description="H17 unanswered signature whistles with time-reversal control")
    ap.add_argument("data_dir", nargs="?", help="Path to S01 classification-unbalanced directory")
    ap.add_argument("--self-test", action="store_true", help="Run synthetic unit & symmetry tests only")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.data_dir:
        ap.error("Provide data_dir or --self-test")
    self_test()
    evaluate_all(Path(args.data_dir))


if __name__ == "__main__":
    main()
