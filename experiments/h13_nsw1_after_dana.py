"""H13 (NEW-non-signature-context): do NSW_1 bouts start right after an SW_Dana whistle?

Pre-registered plan (committed before validation/test were inspected):
    experiments/h13-nsw1-after-dana-plan.md

No classifier, embedding, trained model, audio, or f0.csv. Reads only `labels.csv`
from the OpenWhistle classification (unbalanced) export (S01, revision 1026daf811).

    python3 -I experiments/h13_nsw1_after_dana.py "$D/S01/classification-unbalanced"

Needs only numpy and pandas. Deterministic (seeded from 20261222).

Frozen rules from the plan (fixed on `train`, scored once on `validation + test` pooled):
- Bout grouping: within each session, consecutive NSW_1 whistles (stably sorted by
  onset, offset, index) join the current bout if onset[i] - running_max_offset <= G,
  with G = 5.0 s.
- Trigger event: an NSW_1 bout onset b_on is preceded by trigger set T within W = 2.0 s
  if at least one whistle of T in the same session has sw_on < b_on <= sw_off + W.
  Each bout onset counts at most once per trigger set T.
- Circular time-shift null: 2,000 draws; per qualifying session, shift all NSW_1 bout
  onsets together by one uniform circular shift s ~ Uniform[0, R), keeping T's merged
  trigger windows (sw_on, min(sw_off + W, R)] fixed.
- Local co-activity shift null: 2,000 draws; same, with s uniform on [-60, -5] U [5, 60]
  seconds (mod R).
- Same-session specificity: on held-out sessions containing both NSW_1 and SW_Dana,
  compare SW_Dana against Other6_pooled (the other 6 signature types) on smoothed
  circular excess ratio R_circ = (obs + 0.5) / (E_circ + 0.5) and excess trigger rate
  per 100 whistles exc_rate = 100 * (obs - E_circ) / n_SW, with 2,000-draw session
  bootstrap 95% percentile CIs.
- Verdict criteria on validation + test pooled (abstain -> inconclusive if < 10
  qualifying sessions):
    (C1) obs(SW_Dana) > circ_p975
    (C2) obs(SW_Dana) > loc_p975
    (C3) R_circ(SW_Dana) > R_circ(Other6_pooled) AND delta_exc_rate > 0 with
         95% session-bootstrap CI strictly > 0
    Supported: >= 10 sessions, (C1), (C2), (C3), and overlap share (gap < 0) <= 0.50.
    Refuted: >= 10 sessions and (not C1 OR (R_circ(SW_Dana) <= R_circ(Other6_pooled)
             and delta_exc_rate <= 0)).
    Inconclusive: otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import time
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261222
G_FIXED = 5.0
W_FIXED = 2.0
N_NULL = 2000
N_BOOT = 2000
LOCAL = (5.0, 60.0)
MIN_SESSIONS = 10
SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"

SIG = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy", "SW_Yosefa"]
OTHER6 = [t for t in SIG if t != "SW_Dana"]


# ------------------------------------------------------------------ data loading


def load_labels(folder: Path) -> pd.DataFrame:
    path = folder / "labels.csv"
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    assert h == SHA, f"labels.csv sha256 {h} does not match pinned {SHA}"
    d = pd.read_csv(path)
    return d.sort_values(["name", "onset", "offset", "index"], kind="stable").reset_index(drop=True)


def by_session(d: pd.DataFrame) -> list[dict]:
    out = []
    for name, g in d.groupby("name", sort=True):
        rows = {t: gt.reset_index(drop=True) for t, gt in g.groupby("label_name", sort=False)}
        out.append({
            "name": name,
            "split": str(g["split"].iloc[0]),
            "R": float(g["recording_duration"].iloc[0]),
            "n_all": len(g),
            "rows": rows,
        })
    return out


# ------------------------------------------------------------------ bouts & intervals


def build_bouts(s: dict, G: float) -> dict[str, np.ndarray]:
    g = s["rows"].get("NSW_1")
    if g is None or len(g) == 0:
        empty_f = np.zeros(0, dtype=float)
        empty_i = np.zeros(0, dtype=int)
        return {
            "on": empty_f,
            "first_off": empty_f,
            "last_on": empty_f,
            "off": empty_f,
            "size": empty_i,
            "first_index": empty_i,
            "first_snr": empty_f,
        }
    on = g["onset"].to_numpy(float)
    off = g["offset"].to_numpy(float)
    idx = g["index"].to_numpy(int)
    snr = g["snr_db"].to_numpy(float)

    b_on = [on[0]]
    b_first_off = [off[0]]
    b_first_idx = [idx[0]]
    b_first_snr = [snr[0]]
    b_last_on = []
    b_off = []
    b_size = []
    cur_max_off = off[0]
    cnt = 1
    for i in range(1, len(on)):
        if on[i] - cur_max_off > G:
            b_last_on.append(on[i - 1])
            b_off.append(cur_max_off)
            b_size.append(cnt)
            b_on.append(on[i])
            b_first_off.append(off[i])
            b_first_idx.append(idx[i])
            b_first_snr.append(snr[i])
            cur_max_off = off[i]
            cnt = 1
        else:
            cur_max_off = max(cur_max_off, off[i])
            cnt += 1
    b_last_on.append(on[-1])
    b_off.append(cur_max_off)
    b_size.append(cnt)
    return {
        "on": np.asarray(b_on, dtype=float),
        "first_off": np.asarray(b_first_off, dtype=float),
        "last_on": np.asarray(b_last_on, dtype=float),
        "off": np.asarray(b_off, dtype=float),
        "size": np.asarray(b_size, dtype=int),
        "first_index": np.asarray(b_first_idx, dtype=int),
        "first_snr": np.asarray(b_first_snr, dtype=float),
    }


def trigger_df(s: dict, types: list[str]) -> pd.DataFrame | None:
    dfs = [s["rows"][t] for t in types if t in s["rows"]]
    if not dfs:
        return None
    if len(dfs) == 1:
        return dfs[0]
    return pd.concat(dfs, ignore_index=True).sort_values(["onset", "offset", "index"], kind="stable").reset_index(drop=True)


def merged_intervals(lo_raw: np.ndarray, hi_raw: np.ndarray, R: float) -> tuple[np.ndarray, np.ndarray]:
    """Merge half-open intervals (lo, min(hi, R)] into strictly disjoint sorted intervals."""
    if len(lo_raw) == 0:
        return np.zeros(0, dtype=float), np.zeros(0, dtype=float)
    hi_c = np.minimum(hi_raw, R)
    keep = hi_c > lo_raw
    if not np.any(keep):
        return np.zeros(0, dtype=float), np.zeros(0, dtype=float)
    lo = lo_raw[keep]
    hi = hi_c[keep]
    order = np.argsort(lo, kind="stable")
    lo, hi = lo[order], hi[order]
    m_lo = [lo[0]]
    m_hi = [hi[0]]
    for a, b in zip(lo[1:], hi[1:]):
        if a <= m_hi[-1]:
            if b > m_hi[-1]:
                m_hi[-1] = b
        else:
            m_lo.append(a)
            m_hi.append(b)
    return np.asarray(m_lo, dtype=float), np.asarray(m_hi, dtype=float)


def count_points_in_union(m_lo: np.ndarray, m_hi: np.ndarray, pts: np.ndarray, R: float, shifts: np.ndarray) -> np.ndarray:
    """Count how many shifted points ((pts + s) mod R) fall in union of (m_lo, m_hi], per shift."""
    if len(m_lo) == 0 or len(pts) == 0:
        return np.zeros(len(shifts), dtype=int)
    shifted = (pts[None, :] + shifts[:, None]) % R
    idx = np.searchsorted(m_lo, shifted, side="left") - 1
    valid = idx >= 0
    hit = np.zeros_like(valid)
    hit[valid] = shifted[valid] <= m_hi[idx[valid]]
    return hit.sum(axis=1)


def count_intervals_hit_by_shifted_points(
    lo: np.ndarray, hi: np.ndarray, pts: np.ndarray, R: float, shifts: np.ndarray
) -> np.ndarray:
    """For each shift s, count how many intervals (lo[k], min(hi[k], R)] contain >= 1 shifted point ((pts + s) mod R).

    Uses H10's exact wrapped CDF n_prime so bout intervals stay fixed while SW onsets shift by -s mod R.
    """
    if len(lo) == 0 or len(pts) == 0:
        return np.zeros(len(shifts), dtype=int)
    pts_sorted = np.sort(pts)
    nb = len(pts_sorted)
    hi_c = np.minimum(hi, R)

    def n_prime(t: np.ndarray, s_col: np.ndarray) -> np.ndarray:
        t_c = np.minimum(t, R)
        n_before = np.searchsorted(pts_sorted, t_c - s_col + R, side="right") - np.searchsorted(
            pts_sorted, R - s_col, side="right"
        )
        n_after = (
            np.searchsorted(pts_sorted, t_c - s_col, side="right")
            + nb
            - np.searchsorted(pts_sorted, R - s_col, side="right")
        )
        return np.where(t_c >= s_col, n_after, n_before)

    s_col = shifts[:, None] % R
    k = n_prime(hi_c[None, :], s_col) - n_prime(lo[None, :], s_col)
    return (k > 0).sum(axis=1)


# ------------------------------------------------------------------ evaluation helpers


def pct_below(obs: int | float, null: np.ndarray) -> float:
    return 100.0 * float(np.mean(null < obs))


def eval_trigger_set(
    sessions: list[dict],
    types: list[str],
    G: float,
    W: float,
    seed_key: int,
    n_null: int = N_NULL,
) -> dict:
    """Evaluate trigger set `types` -> NSW_1 bout onsets over `sessions`."""
    rng_c = np.random.default_rng([SEED, seed_key, 0])
    rng_l = np.random.default_rng([SEED, seed_key, 1])

    obs_total = 0
    e_circ_total = 0.0
    n_sw_total = 0
    n_bouts_total = 0
    n_qual_sessions = 0
    null_c = np.zeros(n_null, dtype=int)
    null_l = np.zeros(n_null, dtype=int)
    per_sess = []

    for s in sessions:
        bouts = build_bouts(s, G)
        b_on = bouts["on"]
        if len(b_on) == 0:
            continue
        gsw = trigger_df(s, types)
        if gsw is None or len(gsw) == 0:
            per_sess.append({
                "name": s["name"],
                "split": s["split"],
                "R": s["R"],
                "n_bouts": len(b_on),
                "n_sw": 0,
                "obs": 0,
                "e_circ": 0.0,
            })
            continue
        n_qual_sessions += 1
        sw_on = gsw["onset"].to_numpy(float)
        sw_off = gsw["offset"].to_numpy(float)
        m_lo, m_hi = merged_intervals(sw_on, sw_off + W, s["R"])
        obs_s = int(count_points_in_union(m_lo, m_hi, b_on, s["R"], np.zeros(1))[0])
        cov = float(np.sum(m_hi - m_lo))
        e_circ_s = len(b_on) * cov / s["R"]

        sc = rng_c.uniform(0.0, s["R"], n_null)
        sl = (rng_l.uniform(LOCAL[0], LOCAL[1], n_null) * rng_l.choice([-1.0, 1.0], n_null)) % s["R"]
        null_c += count_points_in_union(m_lo, m_hi, b_on, s["R"], sc)
        null_l += count_points_in_union(m_lo, m_hi, b_on, s["R"], sl)

        obs_total += obs_s
        e_circ_total += e_circ_s
        n_sw_total += len(gsw)
        n_bouts_total += len(b_on)
        per_sess.append({
            "name": s["name"],
            "split": s["split"],
            "R": s["R"],
            "n_bouts": len(b_on),
            "n_sw": len(gsw),
            "obs": obs_s,
            "e_circ": e_circ_s,
        })

    circ_mean = float(null_c.mean())
    circ_med = float(np.median(null_c))
    circ_p975 = float(np.percentile(null_c, 97.5))
    circ_pct = pct_below(obs_total, null_c)

    loc_mean = float(null_l.mean())
    loc_med = float(np.median(null_l))
    loc_p975 = float(np.percentile(null_l, 97.5))
    loc_pct = pct_below(obs_total, null_l)

    r_circ = (obs_total + 0.5) / (e_circ_total + 0.5)
    raw_circ = obs_total / circ_mean if circ_mean > 0 else float("nan")
    r_loc = (obs_total + 0.5) / (loc_mean + 0.5)
    obs_rate = 100.0 * obs_total / n_sw_total if n_sw_total > 0 else float("nan")
    exc_rate = 100.0 * (obs_total - e_circ_total) / n_sw_total if n_sw_total > 0 else float("nan")

    return {
        "n_sess": n_qual_sessions,
        "n_sw": n_sw_total,
        "n_bouts": n_bouts_total,
        "obs": obs_total,
        "e_circ": e_circ_total,
        "circ_mean": circ_mean,
        "circ_med": circ_med,
        "circ_p975": circ_p975,
        "circ_pct": circ_pct,
        "r_circ": r_circ,
        "raw_circ": raw_circ,
        "loc_mean": loc_mean,
        "loc_med": loc_med,
        "loc_p975": loc_p975,
        "loc_pct": loc_pct,
        "r_loc": r_loc,
        "obs_rate": obs_rate,
        "exc_rate": exc_rate,
        "null_c": null_c,
        "null_l": null_l,
        "per_sess": pd.DataFrame(per_sess),
    }


def eval_reverse(
    sessions: list[dict],
    target_type: str,
    G: float,
    W: float,
    mode: str,
    seed_key: int,
    n_null: int = N_NULL,
) -> dict:
    """Reverse direction: NSW_1 bouts followed by target_type within W s.

    mode == 'end': b_last_on < sw_on <= b_off + W (symmetric to bout-start triggering)
    mode == 'start': b_on < sw_on <= b_first_off + W (first whistle of bout before SW)
    """
    rng_c = np.random.default_rng([SEED, seed_key, 10])
    rng_l = np.random.default_rng([SEED, seed_key, 11])
    obs_total = 0
    null_c = np.zeros(n_null, dtype=int)
    null_l = np.zeros(n_null, dtype=int)
    n_bouts_total = 0

    for s in sessions:
        bouts = build_bouts(s, G)
        gsw = s["rows"].get(target_type)
        if len(bouts["on"]) == 0 or gsw is None or len(gsw) == 0:
            continue
        n_bouts_total += len(bouts["on"])
        sw_on = gsw["onset"].to_numpy(float)
        if mode == "end":
            lo, hi = bouts["last_on"], bouts["off"] + W
        elif mode == "start":
            lo, hi = bouts["on"], bouts["first_off"] + W
        else:
            raise ValueError(mode)
        obs_total += int(count_intervals_hit_by_shifted_points(lo, hi, sw_on, s["R"], np.zeros(1))[0])
        sc = rng_c.uniform(0.0, s["R"], n_null)
        sl = (rng_l.uniform(LOCAL[0], LOCAL[1], n_null) * rng_l.choice([-1.0, 1.0], n_null)) % s["R"]
        null_c += count_intervals_hit_by_shifted_points(lo, hi, sw_on, s["R"], sc)
        null_l += count_intervals_hit_by_shifted_points(lo, hi, sw_on, s["R"], sl)

    return {
        "mode": mode,
        "n_bouts": n_bouts_total,
        "obs": obs_total,
        "circ_mean": float(null_c.mean()),
        "circ_p975": float(np.percentile(null_c, 97.5)),
        "circ_pct": pct_below(obs_total, null_c),
        "loc_mean": float(null_l.mean()),
        "loc_p975": float(np.percentile(null_l, 97.5)),
        "loc_pct": pct_below(obs_total, null_l),
    }


def matched_trigger_pairs(sessions: list[dict], target_type: str, G: float, W: float) -> pd.DataFrame:
    """List every NSW_1 bout onset preceded by target_type within W s, matched to closest preceding whistle."""
    rows = []
    for s in sessions:
        bouts = build_bouts(s, G)
        gsw = s["rows"].get(target_type)
        if len(bouts["on"]) == 0 or gsw is None or len(gsw) == 0:
            continue
        sw_on = gsw["onset"].to_numpy(float)
        sw_off = gsw["offset"].to_numpy(float)
        sw_idx = gsw["index"].to_numpy(int)
        sw_snr = gsw["snr_db"].to_numpy(float)
        for k in range(len(bouts["on"])):
            bon = bouts["on"][k]
            boff_first = bouts["first_off"][k]
            mask = (sw_on < bon) & (bon <= sw_off + W)
            if not np.any(mask):
                continue
            cands = np.where(mask)[0]
            # Closest preceding whistle: smallest gap (bon - sw_off), tie-break largest sw_on, then smallest index
            best = min(cands, key=lambda j: (bon - sw_off[j], -sw_on[j], int(sw_idx[j])))
            gap = float(bon - sw_off[best])
            overlap_dur = max(0.0, float(min(sw_off[best], boff_first) - bon)) if gap < 0 else 0.0
            shorter = float(min(sw_off[best] - sw_on[best], boff_first - bon))
            overlap_frac = overlap_dur / shorter if shorter > 0 else 0.0
            rows.append({
                "session": s["name"],
                "split": s["split"],
                "bout_k": k,
                "bout_size": int(bouts["size"][k]),
                "sw_index": int(sw_idx[best]),
                "sw_on": float(sw_on[best]),
                "sw_off": float(sw_off[best]),
                "sw_snr": float(sw_snr[best]),
                "bout_first_index": int(bouts["first_index"][k]),
                "bout_on": float(bon),
                "bout_first_off": float(boff_first),
                "bout_off": float(bouts["off"][k]),
                "bout_snr": float(bouts["first_snr"][k]),
                "gap": gap,
                "overlap_dur": overlap_dur,
                "overlap_frac_shorter": overlap_frac,
            })
    return pd.DataFrame(rows)


def session_bootstrap(df_dana: pd.DataFrame, df_other: pd.DataFrame, n_boot: int = N_BOOT) -> dict:
    """2,000-draw percentile bootstrap over Dana-qualifying sessions."""
    m = df_dana.merge(df_other, on=["name", "split", "R", "n_bouts"], suffixes=("_d", "_o"))
    n = len(m)
    rng = np.random.default_rng([SEED, 777])
    idx = rng.integers(0, n, size=(n_boot, n))

    d_obs = m["obs_d"].to_numpy(float)[idx].sum(1)
    d_exp = m["e_circ_d"].to_numpy(float)[idx].sum(1)
    d_n = m["n_sw_d"].to_numpy(float)[idx].sum(1)

    o_obs = m["obs_o"].to_numpy(float)[idx].sum(1)
    o_exp = m["e_circ_o"].to_numpy(float)[idx].sum(1)
    o_n = m["n_sw_o"].to_numpy(float)[idx].sum(1)

    exc_d = 100.0 * (d_obs - d_exp) / np.maximum(d_n, 1.0)
    exc_o = 100.0 * (o_obs - o_exp) / np.maximum(o_n, 1.0)
    delta_exc = exc_d - exc_o

    r_d = (d_obs + 0.5) / (d_exp + 0.5)
    r_o = (o_obs + 0.5) / (o_exp + 0.5)
    delta_r = r_d - r_o

    def ci(x: np.ndarray) -> tuple[float, float]:
        return float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))

    return {
        "n_sessions": n,
        "obs_d_ci": ci(d_obs),
        "exc_d_ci": ci(exc_d),
        "exc_o_ci": ci(exc_o),
        "delta_exc_ci": ci(delta_exc),
        "r_d_ci": ci(r_d),
        "r_o_ci": ci(r_o),
        "delta_r_ci": ci(delta_r),
    }


def brute_force_verify(sessions: list[dict], G: float, W: float) -> None:
    """Exact sanity check of interval-union counter against direct pairwise check on a sample."""
    for s in sessions:
        bouts = build_bouts(s, G)
        b_on = bouts["on"]
        gsw = s["rows"].get("SW_Dana")
        if len(b_on) == 0 or gsw is None:
            continue
        sw_on = gsw["onset"].to_numpy(float)
        sw_off = gsw["offset"].to_numpy(float)
        m_lo, m_hi = merged_intervals(sw_on, sw_off + W, s["R"])
        fast = int(count_points_in_union(m_lo, m_hi, b_on, s["R"], np.zeros(1))[0])
        slow = sum(1 for bon in b_on if np.any((sw_on < bon) & (bon <= sw_off + W)))
        assert fast == slow, f"Mismatch in {s['name']}: fast={fast} != slow={slow}"


# ------------------------------------------------------------------ printing helpers


def print_type_table(title: str, rows: list[tuple[str, dict]]) -> None:
    print(f"\n### {title}\n")
    print(
        "| Trigger | Sess | SW | Bouts | Obs | E_circ | Circ 97.5th | Circ pct | R_circ | "
        "Loc mean | Loc 97.5th | Loc pct | R_loc | Obs/100 SW | Exc/100 SW |"
    )
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, r in rows:
        print(
            f"| {label} | {r['n_sess']} | {r['n_sw']} | {r['n_bouts']} | {r['obs']} | "
            f"{r['e_circ']:.2f} | {r['circ_p975']:.1f} | {r['circ_pct']:.1f} | {r['r_circ']:.2f} | "
            f"{r['loc_mean']:.2f} | {r['loc_p975']:.1f} | {r['loc_pct']:.1f} | {r['r_loc']:.2f} | "
            f"{r['obs_rate']:.2f} | {r['exc_rate']:+.2f} |"
        )


def compute_verdict(
    n_qual: int,
    r_dana: dict,
    r_other: dict,
    boot: dict,
    overlap_share: float,
) -> tuple[str, dict[str, bool]]:
    if n_qual < MIN_SESSIONS:
        return "inconclusive", {"qualifying sessions >= 10": False}
    c1 = r_dana["obs"] > r_dana["circ_p975"]
    c2 = r_dana["obs"] > r_dana["loc_p975"]
    delta_exc = r_dana["exc_rate"] - r_other["exc_rate"]
    c3 = (r_dana["r_circ"] > r_other["r_circ"]) and (delta_exc > 0.0) and (boot["delta_exc_ci"][0] > 0.0)
    ov_ok = overlap_share <= 0.50

    conds = {
        "qualifying sessions >= 10": True,
        "(C1) obs > circ_p975": c1,
        "(C2) obs > loc_p975": c2,
        "(C3) R_circ(Dana) > R_circ(Other6) & delta_exc CI > 0": c3,
        "overlap share <= 0.50": ov_ok,
    }
    if c1 and c2 and c3 and ov_ok:
        return "supported", conds
    if (not c1) or ((r_dana["r_circ"] <= r_other["r_circ"]) and (delta_exc <= 0.0)):
        return "refuted", conds
    return "inconclusive", conds


# ------------------------------------------------------------------ main


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data", type=Path, help="folder with OpenWhistle labels.csv")
    p.add_argument("--train-only", action="store_true", help="run train selection tables only (do not score held-out)")
    args = p.parse_args(argv)
    t0 = time.time()

    d = load_labels(args.data)
    d_train = d[d["split"] == "train"].reset_index(drop=True)
    d_held = d[d["split"].isin(["validation", "test"])].reset_index(drop=True)

    ss_train = by_session(d_train)
    ss_held = by_session(d_held)
    brute_force_verify(ss_train, G_FIXED, W_FIXED)

    print("# H13 (NEW-non-signature-context): do NSW_1 bouts start right after SW_Dana?\n")
    print(
        f"labels.csv sha256 {SHA[:16]} ok; total {len(d)} whistles in {d['name'].nunique()} sessions; "
        f"train {len(d_train)} ({len(ss_train)} sessions); "
        f"held-out validation+test {len(d_held)} ({len(ss_held)} sessions); "
        f"frozen G = {G_FIXED:g} s, W = {W_FIXED:g} s; {N_NULL} null draws; {N_BOOT} bootstrap draws; seed {SEED}"
    )

    # ---------------- 1. Train selection summary (reproduces plan choices) ----------------
    print("\n## 1. Train split parameter freeze (145 sessions)\n")
    qual_train = [s for s in ss_train if "NSW_1" in s["rows"] and "SW_Dana" in s["rows"]]
    nsw1_train_sess = [s for s in ss_train if "NSW_1" in s["rows"]]
    n_nsw1_tr = int((d_train["label_name"] == "NSW_1").sum())
    n_bouts_tr = sum(len(build_bouts(s, G_FIXED)["on"]) for s in ss_train)
    print(
        f"Train NSW_1: {n_nsw1_tr} whistles in {len(nsw1_train_sess)} sessions -> {n_bouts_tr} bouts at G = {G_FIXED:g} s "
        f"(mean {n_nsw1_tr / n_bouts_tr:.2f} whistles/bout); "
        f"sessions with both NSW_1 and SW_Dana: {len(qual_train)}."
    )
    print("\nWindow choice on train Dana-qualifying sessions (G = 5.0 s):\n")
    print("| W (s) | SW_Dana obs | E_circ | Circ pct | R_circ | Loc mean | Loc pct | R_loc | Other6 R_circ | Delta exc/100 SW |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for idx_w, W in enumerate([2.0, 5.0, 10.0]):
        rd = eval_trigger_set(qual_train, ["SW_Dana"], G_FIXED, W, seed_key=100 + idx_w)
        ro = eval_trigger_set(qual_train, OTHER6, G_FIXED, W, seed_key=200 + idx_w)
        print(
            f"| {W:g} | {rd['obs']} | {rd['e_circ']:.2f} | {rd['circ_pct']:.1f} | {rd['r_circ']:.2f} | "
            f"{rd['loc_mean']:.2f} | {rd['loc_pct']:.1f} | {rd['r_loc']:.2f} | {ro['r_circ']:.2f} | "
            f"{rd['exc_rate'] - ro['exc_rate']:+.2f} |"
        )

    if args.train_only:
        print(f"\n(--train-only active; held-out splits not scored. Runtime {time.time() - t0:.2f} s)")
        return 0

    # ---------------- 2. Held-out primary evaluation (validation + test pooled, scored ONCE) ----------------
    brute_force_verify(ss_held, G_FIXED, W_FIXED)

    print("\n## 2. Held-out primary results (validation + test pooled, 116 sessions, G = 5.0 s, W = 2.0 s)\n")
    nsw1_held_sess = [s for s in ss_held if "NSW_1" in s["rows"]]
    qual_held = [s for s in ss_held if "NSW_1" in s["rows"] and "SW_Dana" in s["rows"]]
    n_nsw1_h = int((d_held["label_name"] == "NSW_1").sum())
    n_dana_h = int((d_held["label_name"] == "SW_Dana").sum())
    bouts_all_h = [build_bouts(s, G_FIXED) for s in nsw1_held_sess]
    n_bouts_h = sum(len(b["on"]) for b in bouts_all_h)
    bout_sizes_h = np.concatenate([b["size"] for b in bouts_all_h]) if bouts_all_h else np.zeros(0, dtype=int)
    n_bouts_qual_h = sum(len(build_bouts(s, G_FIXED)["on"]) for s in qual_held)
    n_val_q = sum(1 for s in qual_held if s["split"] == "validation")
    n_test_q = sum(1 for s in qual_held if s["split"] == "test")
    print(
        f"Held-out NSW_1: {n_nsw1_h} whistles in {len(nsw1_held_sess)} of {len(ss_held)} sessions -> "
        f"{n_bouts_h} bouts at G = {G_FIXED:g} s (median size {np.median(bout_sizes_h):.1f}, "
        f"mean {bout_sizes_h.mean():.2f}, multi-whistle {int((bout_sizes_h > 1).sum())}/{len(bout_sizes_h)})."
    )
    print(
        f"Held-out SW_Dana: {n_dana_h} whistles in {sum(1 for s in ss_held if 'SW_Dana' in s['rows'])} sessions. "
        f"Qualifying held-out sessions (both NSW_1 and SW_Dana): {len(qual_held)} "
        f"({n_val_q} validation, {n_test_q} test), holding {n_bouts_qual_h} NSW_1 bouts."
    )

    # Same-session comparison on Dana-qualifying held-out sessions (all 7 types + Other6 pooled)
    same_rows = []
    res_same_by_type = {}
    for i, t in enumerate(SIG):
        r = eval_trigger_set(qual_held, [t], G_FIXED, W_FIXED, seed_key=1000 + i)
        same_rows.append((t, r))
        res_same_by_type[t] = r
    r_other_same = eval_trigger_set(qual_held, OTHER6, G_FIXED, W_FIXED, seed_key=1099)
    same_rows.append(("Other6_pooled", r_other_same))
    print_type_table(
        f"Same-session comparison on Dana-qualifying held-out sessions (n = {len(qual_held)} sessions)",
        same_rows,
    )

    # All-NSW1-sessions comparison for all 7 signature types
    all_rows = []
    res_all_by_type = {}
    for i, t in enumerate(SIG):
        r = eval_trigger_set(nsw1_held_sess, [t], G_FIXED, W_FIXED, seed_key=2000 + i)
        all_rows.append((t, r))
        res_all_by_type[t] = r
    r_other_all = eval_trigger_set(nsw1_held_sess, OTHER6, G_FIXED, W_FIXED, seed_key=2099)
    all_rows.append(("Other6_pooled", r_other_all))
    print_type_table(
        f"All held-out NSW_1 sessions (n = {len(nsw1_held_sess)} sessions; each type on its own qualifying subset)",
        all_rows,
    )

    # Ranks of SW_Dana among the 7 signature types
    rank_r_circ_same = sorted(SIG, key=lambda t: (-res_same_by_type[t]["r_circ"], t)).index("SW_Dana") + 1
    rank_r_loc_same = sorted(SIG, key=lambda t: (-res_same_by_type[t]["r_loc"], t)).index("SW_Dana") + 1
    rank_exc_same = sorted(SIG, key=lambda t: (-res_same_by_type[t]["exc_rate"], t)).index("SW_Dana") + 1
    rank_r_circ_all = sorted(SIG, key=lambda t: (-res_all_by_type[t]["r_circ"], t)).index("SW_Dana") + 1
    rank_exc_all = sorted(SIG, key=lambda t: (-res_all_by_type[t]["exc_rate"], t)).index("SW_Dana") + 1
    print(
        f"\nSW_Dana rank among all 7 signature types (1 = highest): "
        f"same-session R_circ #{rank_r_circ_same}/7, R_loc #{rank_r_loc_same}/7, exc/100 SW #{rank_exc_same}/7; "
        f"all-NSW_1-sessions R_circ #{rank_r_circ_all}/7, exc/100 SW #{rank_exc_all}/7."
    )

    # Bootstrap CIs on Dana-qualifying held-out sessions
    r_dana = res_same_by_type["SW_Dana"]
    boot = session_bootstrap(r_dana["per_sess"], r_other_same["per_sess"])
    delta_exc = r_dana["exc_rate"] - r_other_same["exc_rate"]
    delta_r = r_dana["r_circ"] - r_other_same["r_circ"]

    print("\n### Session-bootstrap 95% CIs on Dana-qualifying held-out sessions (2,000 draws)\n")
    print("| Metric | Point estimate | 95% session bootstrap CI |")
    print("| --- | ---: | --- |")
    print(f"| SW_Dana observed triggered bouts | {r_dana['obs']} | {boot['obs_d_ci'][0]:.1f} to {boot['obs_d_ci'][1]:.1f} |")
    print(f"| SW_Dana exc_rate (per 100 whistles) | {r_dana['exc_rate']:+.2f} | {boot['exc_d_ci'][0]:+.2f} to {boot['exc_d_ci'][1]:+.2f} |")
    print(f"| Other6_pooled exc_rate (per 100 whistles) | {r_other_same['exc_rate']:+.2f} | {boot['exc_o_ci'][0]:+.2f} to {boot['exc_o_ci'][1]:+.2f} |")
    print(f"| Delta exc_rate (Dana - Other6, per 100) | {delta_exc:+.2f} | {boot['delta_exc_ci'][0]:+.2f} to {boot['delta_exc_ci'][1]:+.2f} |")
    print(f"| SW_Dana R_circ | {r_dana['r_circ']:.2f} | {boot['r_d_ci'][0]:.2f} to {boot['r_d_ci'][1]:.2f} |")
    print(f"| Other6_pooled R_circ | {r_other_same['r_circ']:.2f} | {boot['r_o_ci'][0]:.2f} to {boot['r_o_ci'][1]:.2f} |")
    print(f"| Delta R_circ (Dana - Other6) | {delta_r:+.2f} | {boot['delta_r_ci'][0]:+.2f} to {boot['delta_r_ci'][1]:+.2f} |")

    # ---------------- 3. Mandatory rival & diagnostic checks ----------------
    print("\n## 3. Mandatory rival & diagnostic checks (held-out)\n")

    # 3a. Matched pairs & overlap check
    pairs = matched_trigger_pairs(qual_held, "SW_Dana", G_FIXED, W_FIXED)
    n_pairs = len(pairs)
    assert n_pairs == r_dana["obs"], f"Matched pairs {n_pairs} != obs {r_dana['obs']}"
    if n_pairs > 0:
        gaps = pairs["gap"].to_numpy(float)
        n_overlap = int((gaps < 0).sum())
        overlap_share = float(np.mean(gaps < 0))
        n_half_ov = int((pairs["overlap_frac_shorter"] >= 0.5).sum())
        q25, q50, q75 = np.percentile(gaps, [25, 50, 75])
        print(
            f"### Overlap / box-sharing check\n\n"
            f"Matched SW_Dana -> NSW_1 bout onsets: {n_pairs} in {pairs['session'].nunique()} sessions; "
            f"overlapping (gap < 0): {n_overlap}/{n_pairs} ({overlap_share:.3f}); "
            f"overlap >= 50% of shorter box: {n_half_ov}; "
            f"gap median {q50:+.3f} s (IQR {q25:+.3f} to {q75:+.3f}, width {q75 - q25:.3f} s).\n"
        )
        print("| Session | Split | Bout # (size) | Dana idx | Dana on-off (s) | NSW_1 idx | Bout on-off (s) | Gap (s) | Overlap frac |")
        print("| --- | --- | --- | ---: | --- | ---: | --- | ---: | ---: |")
        for _, pr in pairs.iterrows():
            print(
                f"| {pr['session']} | {pr['split']} | {int(pr['bout_k'])} ({int(pr['bout_size'])}) | "
                f"{int(pr['sw_index'])} | {pr['sw_on']:.2f}-{pr['sw_off']:.2f} | "
                f"{int(pr['bout_first_index'])} | {pr['bout_on']:.2f}-{pr['bout_off']:.2f} | "
                f"{pr['gap']:+.3f} | {pr['overlap_frac_shorter']:.2f} |"
            )
    else:
        overlap_share = 0.0
        print("### Overlap / box-sharing check\n\nMatched SW_Dana -> NSW_1 bout onsets: 0 (overlap share 0.000).")

    # 3b. Directionality / asymmetry
    rev_end = eval_reverse(qual_held, "SW_Dana", G_FIXED, W_FIXED, mode="end", seed_key=3001)
    rev_start = eval_reverse(qual_held, "SW_Dana", G_FIXED, W_FIXED, mode="start", seed_key=3002)
    print("\n### Directionality / asymmetry (held-out Dana-qualifying sessions)\n")
    print("| Direction | Observed | Circ mean | Circ 97.5th | Circ pct | Loc mean | Loc 97.5th | Loc pct | Forward share |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    print(
        f"| Forward: SW_Dana -> NSW_1 bout start | {r_dana['obs']} | {r_dana['circ_mean']:.2f} | "
        f"{r_dana['circ_p975']:.1f} | {r_dana['circ_pct']:.1f} | {r_dana['loc_mean']:.2f} | "
        f"{r_dana['loc_p975']:.1f} | {r_dana['loc_pct']:.1f} | — |"
    )
    for label, rv in [
        ("Reverse (end): NSW_1 bout end -> SW_Dana", rev_end),
        ("Reverse (start): NSW_1 first whistle -> SW_Dana", rev_start),
    ]:
        denom = r_dana["obs"] + rv["obs"]
        fshare = f"{r_dana['obs'] / denom:.3f} ({r_dana['obs']}/{denom})" if denom > 0 else "n/a (0/0)"
        print(
            f"| {label} | {rv['obs']} | {rv['circ_mean']:.2f} | {rv['circ_p975']:.1f} | "
            f"{rv['circ_pct']:.1f} | {rv['loc_mean']:.2f} | {rv['loc_p975']:.1f} | {rv['loc_pct']:.1f} | {fshare} |"
        )

    # 3c. Validation vs test split breakdown
    print("\n### Held-out split breakdown (validation vs test, descriptive)\n")
    print("| Split | Qual sess | SW_Dana | Bouts | Dana obs | E_circ | Circ pct | Loc pct | Dana R_circ | Other6 R_circ | Delta exc/100 |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for idx_sp, sp in enumerate(["validation", "test"]):
        sub = [s for s in qual_held if s["split"] == sp]
        rd_sp = eval_trigger_set(sub, ["SW_Dana"], G_FIXED, W_FIXED, seed_key=4000 + idx_sp)
        ro_sp = eval_trigger_set(sub, OTHER6, G_FIXED, W_FIXED, seed_key=4100 + idx_sp)
        print(
            f"| {sp} | {len(sub)} | {rd_sp['n_sw']} | {rd_sp['n_bouts']} | {rd_sp['obs']} | "
            f"{rd_sp['e_circ']:.2f} | {rd_sp['circ_pct']:.1f} | {rd_sp['loc_pct']:.1f} | "
            f"{rd_sp['r_circ']:.2f} | {ro_sp['r_circ']:.2f} | {rd_sp['exc_rate'] - ro_sp['exc_rate']:+.2f} |"
        )

    # 3d. Leave-one-session-out sensitivity
    print("\n### Leave-one-session-out sensitivity (dropping each session with >= 1 Dana -> NSW_1 bout)\n")
    hit_sessions = sorted(pairs["session"].unique()) if n_pairs > 0 else []
    if hit_sessions:
        print("| Dropped session | Dana obs | Circ 97.5th | Circ pct | Loc 97.5th | Loc pct | Dana R_circ | Other6 R_circ | Delta exc/100 |")
        print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for k, drop_name in enumerate(hit_sessions):
            sub = [s for s in qual_held if s["name"] != drop_name]
            rd_l = eval_trigger_set(sub, ["SW_Dana"], G_FIXED, W_FIXED, seed_key=5000 + k)
            ro_l = eval_trigger_set(sub, OTHER6, G_FIXED, W_FIXED, seed_key=5500 + k)
            print(
                f"| without {drop_name} | {rd_l['obs']} | {rd_l['circ_p975']:.1f} | {rd_l['circ_pct']:.1f} | "
                f"{rd_l['loc_p975']:.1f} | {rd_l['loc_pct']:.1f} | {rd_l['r_circ']:.2f} | "
                f"{ro_l['r_circ']:.2f} | {rd_l['exc_rate'] - ro_l['exc_rate']:+.2f} |"
            )
    else:
        print("No held-out session has a SW_Dana -> NSW_1 bout trigger at G = 5.0 s, W = 2.0 s.")

    # 3e. Explicit counterexamples
    print("\n### Explicit counterexamples (qualifying held-out sessions with 0 Dana -> NSW_1 triggers)\n")
    ps_d = r_dana["per_sess"].merge(
        r_other_same["per_sess"][["name", "n_sw", "obs"]], on="name", suffixes=("_d", "_o")
    )
    zero_d = ps_d[ps_d["obs_d"] == 0].copy()
    zero_d["prod"] = zero_d["n_sw_d"] * zero_d["n_bouts"]
    zero_d = zero_d.sort_values(["prod", "n_bouts", "n_sw_d", "name"], ascending=[False, False, False, True])
    print(f"Qualifying held-out sessions with 0 SW_Dana -> NSW_1 triggers: {len(zero_d)} of {len(ps_d)}.")
    print("\nTop 8 qualifying held-out sessions by (SW_Dana whistles x NSW_1 bouts) with 0 Dana triggers:\n")
    print("| Session | Split | SW_Dana | NSW_1 bouts | Dana triggers | Other6 SW | Other6 triggers |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for _, row in zero_d.head(8).iterrows():
        print(
            f"| {row['name']} | {row['split']} | {int(row['n_sw_d'])} | {int(row['n_bouts'])} | "
            f"{int(row['obs_d'])} | {int(row['n_sw_o'])} | {int(row['obs_o'])} |"
        )

    # ---------------- 4. Parameter sensitivity (labelled sensitivity, not in verdict) ----------------
    print("\n## 4. Parameter sensitivity on held-out (descriptive, not in verdict)\n")
    print("| G (s) | W (s) | Bouts (qual) | Dana obs | E_circ | Circ 97.5th | Circ pct | Loc mean | Loc 97.5th | Loc pct | Dana R_circ | Other6 R_circ | Delta exc/100 |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    sens_grid = [(5.0, 2.0), (5.0, 5.0), (5.0, 10.0), (2.0, 2.0), (10.0, 2.0), (30.0, 2.0)]
    for idx_g, (Gv, Wv) in enumerate(sens_grid):
        rd_s = eval_trigger_set(qual_held, ["SW_Dana"], Gv, Wv, seed_key=6000 + idx_g)
        ro_s = eval_trigger_set(qual_held, OTHER6, Gv, Wv, seed_key=6100 + idx_g)
        print(
            f"| {Gv:g} | {Wv:g} | {rd_s['n_bouts']} | {rd_s['obs']} | {rd_s['e_circ']:.2f} | "
            f"{rd_s['circ_p975']:.1f} | {rd_s['circ_pct']:.1f} | {rd_s['loc_mean']:.2f} | "
            f"{rd_s['loc_p975']:.1f} | {rd_s['loc_pct']:.1f} | {rd_s['r_circ']:.2f} | "
            f"{ro_s['r_circ']:.2f} | {rd_s['exc_rate'] - ro_s['exc_rate']:+.2f} |"
        )

    # ---------------- 5. Verdict ----------------
    verdict, conds = compute_verdict(len(qual_held), r_dana, r_other_same, boot, overlap_share)
    print("\n## 5. Verdict by the plan's rules\n")
    for k, ok in conds.items():
        print(f"- {k}: {'yes' if ok else 'no'}")
    print(f"\nplan verdict: {verdict}")
    print(f"Runtime {time.time() - t0:.2f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
