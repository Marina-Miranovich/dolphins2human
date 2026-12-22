"""H15 (NEW-whistle-ending): online within-whistle ending forecast and cross-ocean transfer.

Plan, committed before inspecting S01 validation, S01 test, or S02 DCLDE 2011:
experiments/h15-whistle-ending-plan.md.

    python3 -I experiments/h15_whistle_ending.py "$D/S01/classification-unbalanced" "$D/S02"

Needs numpy, pandas, and scipy. Deterministic (seed 20261222).

Frozen rule (designed strictly on S01 OpenWhistle train):
* Input contours:
  - S01 (f0.csv): frames with f0_conf >= 0.2 and f0_hz > 0.
  - S02 (.ann, 2011 annotations via dclde_ann.py): nodes with freq > 0 sorted
    by time (>= 2 nodes, span >= 0.200 s), sampled onto a 5 ms grid via
    contour_summary.resample so sparse traced vertices share S01's 5 ms base.
* Strictly causal cleaning & 20 ms grid (`causal_clean_20ms`):
  - Semitones re 1 kHz: st = 12 * log2(hz / 1000).
  - Causal despike: accept if within 4.0 st of last accepted sample; otherwise
    hold as pending and accept only if the next sample confirms within 2.0 st.
  - Abstain if < 5 cleaned samples, span < 0.200 s, or < 11 resampled bins.
  - At t_b = t_0 + b * 0.020 s, take the median of cleaned samples in
    (t_b - 0.020, t_b] (at t_0 for b = 0); forward-fill empty bins causally.
* Opening features (0..100 ms, bins 0..5):
  - f_open = median(st[0:6]), s_open = (st[5] - st[0]) / 0.100 (st/s).
* Online trigger (t_min = 120 ms, bin k >= 6):
  - Fire at the first bin k* >= 6 where f_open - st[k*] >= 3.0 semitones.
    If never reached, abstain (no forecast issued).
  - Forecast: whistle ends within Delta = 120 ms ((n_bins - 1) - k* <= 6 bins).
* Controls:
  - W01-style matched peers: up to k = 3 same-session (S01) or same-file (S02)
    eligible whistles ongoing at k*, not triggered at <= k*, within |df| <= 4.0 st
    and |ds| <= 20.0 st/s, ranked strictly by d = |df| + 0.2 * |ds| (tie-break by uid).
  - Leave-one-out elapsed-time duration hazard baseline at k*.
  - Non-ceiling scope check: triggers with t* + Delta < P90_duration.
* Secondary (deciding nothing): T-1374-style 60 ms slope-segment lag-1 vs lag-2
  autocorrelation and final-segment independence check.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contour_summary import resample  # noqa: E402
from dclde_ann import read_ann  # noqa: E402

# Frozen constants (fixed strictly on S01 train)
CONF_TH = 0.2
STEP = 0.020
DCLDE_BASE_STEP = 0.005
MIN_DUR = 0.200
MIN_CLEAN_SAMPLES = 5
MIN_BINS = 11
MAX_JUMP_ST = 4.0
CONFIRM_JUMP_ST = 2.0
OPEN_BINS = 6         # bins 0..5 -> 0..100 ms
K_MIN = 6             # 120 ms
DROP_ST = 3.0         # semitones below opening median
DELTA_BINS = 6        # 120 ms
PEER_MAX_DF = 4.0     # semitones
PEER_MAX_DS = 20.0    # semitones / s
PEER_DS_WEIGHT = 0.2
PEER_K = 3
SEG_BINS = 3          # 60 ms slope segments for T-1374 secondary
MIN_SEGS = 4          # >= 240 ms
SEED = 20261222
BOOT_REPS = 2000

EXPECTED_S01_SHA = {
    "labels.csv": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "f0.csv": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
}

S02_SITE_FOLDERS = {
    "development": {"bottlenose": None},
    "evaluation": {
        "tursiops_truncatus-palmyra": "palmyra",
        "tursiops_truncatus-socal": "socal",
    },
}


@dataclass
class Whistle:
    uid: int
    group: str        # session (S01) or file name (S02)
    site: str         # split/site label
    label: str        # whistle type (S01) or site (S02)
    st: np.ndarray    # 20 ms causally cleaned semitone contour
    n: int
    dur: float
    f_open: float
    s_open: float
    trig_k: int | None
    t0: float = 0.0
    clip_dur: float | None = None
    open_conf: float | None = None
    trig_conf: float | None = None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# --------------------------------------------------------- contour cleaning
def causal_clean_20ms(
    times: np.ndarray,
    freqs: np.ndarray,
    confs: np.ndarray | None = None,
) -> tuple[float, np.ndarray, np.ndarray | None] | None:
    """Strictly causal despiking and 20 ms backward-window median resampling."""
    if len(times) < MIN_CLEAN_SAMPLES or (times[-1] - times[0]) < MIN_DUR - 1e-12:
        return None
    st_raw = 12.0 * np.log2(freqs / 1000.0)
    clean_t = [float(times[0])]
    clean_st = [float(st_raw[0])]
    clean_c = [float(confs[0])] if confs is not None else None
    pending_st: float | None = None

    for i in range(1, len(times)):
        val = float(st_raw[i])
        if abs(val - clean_st[-1]) <= MAX_JUMP_ST:
            clean_t.append(float(times[i]))
            clean_st.append(val)
            if clean_c is not None:
                clean_c.append(float(confs[i]))
            pending_st = None
        else:
            if pending_st is not None and abs(val - pending_st) <= CONFIRM_JUMP_ST:
                clean_t.append(float(times[i]))
                clean_st.append(val)
                if clean_c is not None:
                    clean_c.append(float(confs[i]))
                pending_st = None
            else:
                pending_st = val

    if len(clean_t) < MIN_CLEAN_SAMPLES:
        return None
    t0 = clean_t[0]
    dur = clean_t[-1] - t0
    if dur < MIN_DUR - 1e-12:
        return None

    n_bins = int(math.floor((dur + 1e-12) / STEP)) + 1
    if n_bins < MIN_BINS:
        return None

    out = np.empty(n_bins, dtype=float)
    out_c = np.empty(n_bins, dtype=float) if clean_c is not None else None
    idx = 0
    n_pts = len(clean_t)
    last_val = clean_st[0]
    last_c = clean_c[0] if clean_c is not None else 0.0

    for b in range(n_bins):
        tk = t0 + b * STEP + 1e-9
        lo = t0 + (b - 1) * STEP + 1e-9 if b > 0 else t0 - 1e-9
        vals = []
        cvals = []
        while idx < n_pts and clean_t[idx] <= tk:
            if clean_t[idx] > lo:
                vals.append(clean_st[idx])
                if clean_c is not None:
                    cvals.append(clean_c[idx])
            idx += 1
        if vals:
            last_val = float(np.median(vals))
            if clean_c is not None:
                last_c = float(np.median(cvals))
        out[b] = last_val
        if out_c is not None:
            out_c[b] = last_c

    return t0, out, out_c


def make_whistle(
    uid: int,
    group: str,
    site: str,
    label: str,
    t0: float,
    st: np.ndarray,
    clip_dur: float | None = None,
    st_conf: np.ndarray | None = None,
) -> Whistle:
    f_open = float(np.median(st[:OPEN_BINS]))
    s_open = float((st[OPEN_BINS - 1] - st[0]) / ((OPEN_BINS - 1) * STEP))
    trig_k = None
    for k in range(K_MIN, len(st)):
        if f_open - float(st[k]) >= DROP_ST:
            trig_k = k
            break
    open_c = float(np.median(st_conf[:OPEN_BINS])) if st_conf is not None else None
    trig_c = float(st_conf[trig_k]) if (st_conf is not None and trig_k is not None) else None
    return Whistle(
        uid=uid,
        group=group,
        site=site,
        label=label,
        st=st,
        n=len(st),
        dur=(len(st) - 1) * STEP,
        f_open=f_open,
        s_open=s_open,
        trig_k=trig_k,
        t0=t0,
        clip_dur=clip_dur,
        open_conf=open_c,
        trig_conf=trig_c,
    )


# --------------------------------------------------------- data loading
def load_s01(folder: Path, conf_th: float = CONF_TH) -> dict[str, tuple[list[Whistle], int, int]]:
    """Return {split: (whistles, total_clips, total_sessions)} for train/validation/test."""
    labels = pd.read_csv(folder / "labels.csv")
    f0 = pd.read_csv(folder / "f0.csv", dtype={"split": str})
    out: dict[str, tuple[list[Whistle], int, int]] = {}
    for split in ("train", "validation", "test"):
        ls = labels[labels["split"] == split].sort_values("index", kind="stable")
        fs = f0[f0["split"] == split].sort_values(["index", "frame"], kind="stable")
        tracks = {int(i): g for i, g in fs.groupby("index", sort=True)}
        whistles: list[Whistle] = []
        for idx, sess, lab, clip_dur in zip(
            ls["index"], ls["name"], ls["label_name"], ls["duration"]
        ):
            idx_i = int(idx)
            g = tracks.get(idx_i)
            if g is None:
                continue
            conf_arr = g["f0_conf"].to_numpy(float)
            hz_arr = g["f0_hz"].to_numpy(float)
            t_arr = g["f0_time"].to_numpy(float)
            keep = (conf_arr >= conf_th) & (hz_arr > 0.0)
            if int(np.sum(keep)) < MIN_CLEAN_SAMPLES:
                continue
            res = causal_clean_20ms(t_arr[keep], hz_arr[keep], conf_arr[keep])
            if res is None:
                continue
            t0, st, st_c = res
            whistles.append(
                make_whistle(
                    uid=idx_i,
                    group=str(sess),
                    site=f"s01-{split}",
                    label=str(lab),
                    t0=t0,
                    st=st,
                    clip_dur=float(clip_dur),
                    st_conf=st_c,
                )
            )
        out[split] = (whistles, len(ls), int(ls["name"].nunique()))
    return out


def verify_s02_manifest(root: Path, files: list[Path]) -> tuple[str | None, int, int]:
    """Verify each loaded .ann file against manifest-2011.csv if present."""
    manifest = root / "manifest-2011.csv"
    if not manifest.exists():
        return None, 0, len(files)
    m_sha = sha256(manifest)
    expected: dict[str, str] = {}
    with manifest.open("r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            expected[row["path"]] = row["sha256"]
    matched = 0
    for p in files:
        rel = p.relative_to(root).as_posix()
        got = sha256(p)
        want = expected.get(rel)
        if want is None or got != want:
            raise SystemExit(f"S02 SHA-256 mismatch or missing manifest entry for {rel}")
        matched += 1
    return m_sha, matched, len(files)


def load_s02(root: Path) -> tuple[dict[str, tuple[list[Whistle], int, int]], str | None, int, int]:
    """Load DCLDE 2011 bottlenose development and evaluation contours."""
    all_files: list[Path] = []
    split_files: dict[str, list[tuple[str, Path]]] = {}
    for split, folders in S02_SITE_FOLDERS.items():
        flist = []
        for sub, site in folders.items():
            for path in sorted((root / split / sub).glob("*.ann")):
                s = site or ("palmyra" if path.name.lower().startswith("palmyra") else "socal")
                flist.append((s, path))
                all_files.append(path)
        split_files[split] = flist

    m_sha, n_ok, n_tot = verify_s02_manifest(root, all_files)

    out: dict[str, tuple[list[Whistle], int, int]] = {}
    uid = 0
    for split, flist in split_files.items():
        whistles: list[Whistle] = []
        total_contours = 0
        for site, path in flist:
            _, contours = read_ann(path)
            for c in contours:
                total_contours += 1
                pairs = sorted((float(t), float(f)) for t, f in zip(c.times, c.freqs) if f > 0.0)
                if len(pairs) < 2:
                    continue
                if pairs[-1][0] - pairs[0][0] < MIN_DUR - 1e-12:
                    continue
                t_raw = [p[0] for p in pairs]
                f_raw = [p[1] for p in pairs]
                hz_5ms = resample(t_raw, f_raw, DCLDE_BASE_STEP)
                if len(hz_5ms) < MIN_CLEAN_SAMPLES:
                    continue
                t_5ms = np.array([t_raw[0] + j * DCLDE_BASE_STEP for j in range(len(hz_5ms))], dtype=float)
                res = causal_clean_20ms(t_5ms, np.asarray(hz_5ms, dtype=float), None)
                if res is None:
                    continue
                t0, st, _ = res
                whistles.append(
                    make_whistle(
                        uid=uid,
                        group=path.name,
                        site=site,
                        label=site,
                        t0=t0,
                        st=st,
                    )
                )
                uid += 1
        out[split] = (whistles, total_contours, len(flist))
    return out, m_sha, n_ok, n_tot


# --------------------------------------------------------- scoring
def match_and_score(
    whistles: list[Whistle],
    delta_bins: int = DELTA_BINS,
    same_label_only: bool = False,
    advance_only: bool = False,
    use_clip_end: bool = False,
) -> dict:
    """Compute primary matched-peer forecast, elapsed-time hazard, and ceiling check."""
    by_group: dict[str, list[Whistle]] = defaultdict(list)
    for w in whistles:
        by_group[w.group].append(w)

    all_ns = np.array([w.n for w in whistles], dtype=int)
    durs = np.array([w.dur for w in whistles], dtype=float)
    p90_dur = float(np.quantile(durs, 0.90)) if len(durs) else float("nan")
    max_dur = float(np.max(durs)) if len(durs) else float("nan")
    delta_s = delta_bins * STEP

    issued = 0
    raw_hits = 0
    rems_ms: list[int] = []
    matched_rows: list[dict] = []
    unmatched_count = 0

    for grp_name in sorted(by_group):
        grp = by_group[grp_name]
        for w in grp:
            if w.trig_k is None:
                continue
            k = w.trig_k
            rem_bins = (w.n - 1) - k
            if use_clip_end and w.clip_dur is not None:
                rem_s = w.clip_dur - (w.t0 + k * STEP)
                hit = int(rem_s <= delta_s + 1e-9)
            else:
                hit = int(rem_bins <= delta_bins)
            issued += 1
            raw_hits += hit
            rems_ms.append(rem_bins * int(round(STEP * 1000)))

            peers = []
            for p in grp:
                if p.uid == w.uid:
                    continue
                if same_label_only and p.label != w.label:
                    continue
                if p.n - 1 < k:
                    continue
                if p.trig_k is not None and p.trig_k <= k:
                    continue
                if advance_only and ((p.n - 1) - k <= 0):
                    continue
                df = abs(p.f_open - w.f_open)
                ds = abs(p.s_open - w.s_open)
                if df <= PEER_MAX_DF + 1e-12 and ds <= PEER_MAX_DS + 1e-12:
                    dist = df + PEER_DS_WEIGHT * ds
                    if use_clip_end and p.clip_dur is not None:
                        p_hit = int((p.clip_dur - (p.t0 + k * STEP)) <= delta_s + 1e-9)
                    else:
                        p_hit = int(((p.n - 1) - k) <= delta_bins)
                    peers.append((dist, p.uid, p_hit))

            if advance_only and rem_bins <= 0:
                continue
            if not peers:
                unmatched_count += 1
                continue

            peers.sort(key=lambda x: (x[0], x[1]))
            near = peers[:PEER_K]
            peer_exp = float(np.mean([x[2] for x in near]))

            # Leave-one-out elapsed-time hazard among all eligible whistles surviving to k
            alive_mask = (all_ns - 1) >= k
            n_alive = int(np.sum(alive_mask)) - 1
            if n_alive > 0:
                n_end = int(np.sum((all_ns[alive_mask] - 1 - k) <= delta_bins)) - int(rem_bins <= delta_bins)
                haz_exp = n_end / n_alive
            else:
                haz_exp = float("nan")

            t_star = k * STEP
            matched_rows.append(
                {
                    "uid": w.uid,
                    "group": w.group,
                    "site": w.site,
                    "label": w.label,
                    "k": k,
                    "t_star": t_star,
                    "dur": w.dur,
                    "rem_ms": rem_bins * int(round(STEP * 1000)),
                    "hit": hit,
                    "peer_exp": peer_exp,
                    "haz_exp": haz_exp,
                    "n_peers": len(near),
                    "non_ceil": (t_star + delta_s < p90_dur - 1e-9),
                    "open_conf": w.open_conf,
                    "trig_conf": w.trig_conf,
                }
            )

    res = summarize_rows(matched_rows)
    res.update(
        {
            "eligible": len(whistles),
            "groups_total": len(by_group),
            "issued": issued,
            "raw_hits": raw_hits,
            "raw_rate": raw_hits / issued if issued else float("nan"),
            "unmatched": unmatched_count,
            "rem_zero_share": float(np.mean(np.array(rems_ms) == 0)) if rems_ms else float("nan"),
            "med_rem_ms": float(np.median(rems_ms)) if rems_ms else float("nan"),
            "p90_dur": p90_dur,
            "max_dur": max_dur,
            "rows": matched_rows,
        }
    )
    return res


def summarize_rows(rows: list[dict]) -> dict:
    n = len(rows)
    if n == 0:
        return {
            "matched": 0, "hits": 0, "peer_sum": 0.0, "haz_sum": 0.0,
            "obs_rate": float("nan"), "peer_rate": float("nan"), "haz_rate": float("nan"),
            "lift_pp": float("nan"), "lift_haz_pp": float("nan"),
            "eq_groups": 0, "eq_obs": float("nan"), "eq_peer": float("nan"), "eq_lift_pp": float("nan"),
            "grp_win": 0, "grp_tie": 0, "grp_loss": 0,
            "nc_n": 0, "nc_obs": float("nan"), "nc_peer": float("nan"), "nc_haz": float("nan"), "nc_lift_pp": float("nan"),
        }
    hits = sum(r["hit"] for r in rows)
    peer_sum = sum(r["peer_exp"] for r in rows)
    haz_vals = [r["haz_exp"] for r in rows if not math.isnan(r["haz_exp"])]
    haz_sum = sum(haz_vals)
    obs_rate = hits / n
    peer_rate = peer_sum / n
    haz_rate = haz_sum / len(haz_vals) if haz_vals else float("nan")

    by_g: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_g[r["group"]].append(r)
    g_obs, g_peer = [], []
    g_win = g_tie = g_loss = 0
    for g in sorted(by_g):
        gr = by_g[g]
        go = sum(r["hit"] for r in gr) / len(gr)
        gp = sum(r["peer_exp"] for r in gr) / len(gr)
        g_obs.append(go)
        g_peer.append(gp)
        if go > gp + 1e-12:
            g_win += 1
        elif gp > go + 1e-12:
            g_loss += 1
        else:
            g_tie += 1

    nc = [r for r in rows if r["non_ceil"]]
    if nc:
        nc_obs = sum(r["hit"] for r in nc) / len(nc)
        nc_peer = sum(r["peer_exp"] for r in nc) / len(nc)
        nc_hv = [r["haz_exp"] for r in nc if not math.isnan(r["haz_exp"])]
        nc_haz = sum(nc_hv) / len(nc_hv) if nc_hv else float("nan")
        nc_lift = 100.0 * (nc_obs - nc_peer)
    else:
        nc_obs = nc_peer = nc_haz = nc_lift = float("nan")

    return {
        "matched": n,
        "hits": hits,
        "peer_sum": peer_sum,
        "haz_sum": haz_sum,
        "obs_rate": obs_rate,
        "peer_rate": peer_rate,
        "haz_rate": haz_rate,
        "lift_pp": 100.0 * (obs_rate - peer_rate),
        "lift_haz_pp": 100.0 * (obs_rate - haz_rate) if not math.isnan(haz_rate) else float("nan"),
        "eq_groups": len(g_obs),
        "eq_obs": float(np.mean(g_obs)),
        "eq_peer": float(np.mean(g_peer)),
        "eq_lift_pp": 100.0 * (float(np.mean(g_obs)) - float(np.mean(g_peer))),
        "grp_win": g_win,
        "grp_tie": g_tie,
        "grp_loss": g_loss,
        "nc_n": len(nc),
        "nc_obs": nc_obs,
        "nc_peer": nc_peer,
        "nc_haz": nc_haz,
        "nc_lift_pp": nc_lift,
    }


def cluster_bootstrap_ci(rows: list[dict], seed: int, reps: int = BOOT_REPS) -> dict:
    """Cluster bootstrap over groups (sessions/files) plus within-group whistle bootstrap."""
    by_g: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_g[r["group"]].append(r)
    gnames = sorted(by_g)
    if not gnames:
        return {"pooled_ci": (float("nan"), float("nan")), "eq_ci": (float("nan"), float("nan")), "whistle_ci": (float("nan"), float("nan"))}

    g_n = np.array([len(by_g[g]) for g in gnames], dtype=float)
    g_h = np.array([sum(r["hit"] for r in by_g[g]) for g in gnames], dtype=float)
    g_p = np.array([sum(r["peer_exp"] for r in by_g[g]) for g in gnames], dtype=float)
    g_d = (g_h - g_p) / g_n

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(gnames), size=(reps, len(gnames)))
    pooled_lifts = 100.0 * (g_h[idx].sum(axis=1) - g_p[idx].sum(axis=1)) / g_n[idx].sum(axis=1)
    eq_lifts = 100.0 * g_d[idx].mean(axis=1)

    # Stratified within-group whistle bootstrap (supplementary for small group counts)
    diffs_by_g = [np.array([r["hit"] - r["peer_exp"] for r in by_g[g]], dtype=float) for g in gnames]
    total_n = len(rows)
    w_lifts = np.empty(reps, dtype=float)
    for b in range(reps):
        s = 0.0
        for arr in diffs_by_g:
            pick = rng.integers(0, len(arr), size=len(arr))
            s += float(arr[pick].sum())
        w_lifts[b] = 100.0 * s / total_n

    return {
        "pooled_ci": (float(np.quantile(pooled_lifts, 0.025)), float(np.quantile(pooled_lifts, 0.975))),
        "eq_ci": (float(np.quantile(eq_lifts, 0.025)), float(np.quantile(eq_lifts, 0.975))),
        "whistle_ci": (float(np.quantile(w_lifts, 0.025)), float(np.quantile(w_lifts, 0.975))),
    }


def leave_one_group_out(rows: list[dict]) -> list[tuple[str, int, float, float, float]]:
    groups = sorted({r["group"] for r in rows})
    out = []
    for g in groups:
        sub = [r for r in rows if r["group"] != g]
        s = summarize_rows(sub)
        out.append((g, s["matched"], 100.0 * s["obs_rate"], 100.0 * s["peer_rate"], s["lift_pp"]))
    return out


# --------------------------------------------------------- independent recount
def independent_recount(raw_items: list[tuple[int, str, list[float]]]) -> tuple[int, int, int, float]:
    """Zero-shared-code plain-Python recount of eligible, matched, hits, and peer expected sum."""
    # Recompute opening features, trigger bin, and matched peers from scratch with stdlib only
    by_g: dict[str, list[tuple[int, list[float], float, float, int | None]]] = {}
    for uid, grp, st in raw_items:
        if len(st) < 11:
            continue
        f_open = statistics.median(st[:6])
        s_open = (st[5] - st[0]) / 0.100
        tk = None
        for k in range(6, len(st)):
            if f_open - st[k] >= 3.0:
                tk = k
                break
        by_g.setdefault(grp, []).append((uid, st, f_open, s_open, tk))

    elig = sum(len(v) for v in by_g.values())
    matched = 0
    hits = 0
    peer_exp_sum = 0.0
    for grp in sorted(by_g):
        items = by_g[grp]
        for uid, st, fo, so, tk in items:
            if tk is None:
                continue
            cands = []
            for puid, pst, pfo, pso, ptk in items:
                if puid == uid:
                    continue
                if len(pst) - 1 < tk:
                    continue
                if ptk is not None and ptk <= tk:
                    continue
                df = abs(pfo - fo)
                ds = abs(pso - so)
                if df <= 4.0 + 1e-12 and ds <= 20.0 + 1e-12:
                    cands.append((df + 0.2 * ds, puid, 1 if (len(pst) - 1 - tk) <= 6 else 0))
            if cands:
                cands.sort(key=lambda x: (x[0], x[1]))
                top = cands[:3]
                matched += 1
                if (len(st) - 1 - tk) <= 6:
                    hits += 1
                peer_exp_sum += sum(x[2] for x in top) / len(top)
    return elig, matched, hits, peer_exp_sum


# --------------------------------------------------------- T-1374 secondary
def safe_corr(a: list[float], b: list[float]) -> tuple[float, float]:
    if len(a) < 3:
        return float("nan"), float("nan")
    aa = np.asarray(a, dtype=float)
    bb = np.asarray(b, dtype=float)
    if np.std(aa) == 0.0 or np.std(bb) == 0.0:
        return float("nan"), float("nan")
    p = float(np.corrcoef(aa, bb)[0, 1])
    s = float(spearmanr(aa, bb).statistic)
    return s, p


def t1374_analysis(whistles: list[Whistle]) -> dict:
    """Lag-1 vs lag-2 slope-segment correlation and final-segment independence (60 ms segments)."""
    by_g: dict[str, list[Whistle]] = defaultdict(list)
    for w in whistles:
        by_g[w.group].append(w)

    l1a, l1b, l2a, l2b = [], [], [], []
    iaa, iab, faa, fab = [], [], [], []
    o1a, o1b, oia, oib, ofa, ofb = [], [], [], [], [], []
    n_qual = 0

    g_D_s, g_D_p = [], []
    g_adj_s, g_adj_p = [], []
    g_open_s = []

    for g in sorted(by_g):
        sl1a, sl1b, sl2a, sl2b = [], [], [], []
        siaa, siab, sfaa, sfab = [], [], [], []
        soia, soib, sofa, sofb = [], [], [], []
        gn = 0
        for w in by_g[g]:
            n_seg = (w.n - 1) // SEG_BINS
            if n_seg < MIN_SEGS:
                continue
            gn += 1
            n_qual += 1
            slopes = [
                float((w.st[(j + 1) * SEG_BINS] - w.st[j * SEG_BINS]) / (SEG_BINS * STEP))
                for j in range(n_seg)
            ]
            for j in range(n_seg - 1):
                l1a.append(slopes[j]); l1b.append(slopes[j + 1])
                sl1a.append(slopes[j]); sl1b.append(slopes[j + 1])
                if j < n_seg - 2:
                    iaa.append(slopes[j]); iab.append(slopes[j + 1])
                    siaa.append(slopes[j]); siab.append(slopes[j + 1])
                else:
                    faa.append(slopes[j]); fab.append(slopes[j + 1])
                    sfaa.append(slopes[j]); sfab.append(slopes[j + 1])
            for j in range(n_seg - 2):
                l2a.append(slopes[j]); l2b.append(slopes[j + 2])
                sl2a.append(slopes[j]); sl2b.append(slopes[j + 2])
            o1a.append(slopes[0]); o1b.append(slopes[1])
            oia.append(slopes[0]); oib.append(slopes[-2])
            ofa.append(slopes[0]); ofb.append(slopes[-1])
            soia.append(slopes[0]); soib.append(slopes[-2])
            sofa.append(slopes[0]); sofb.append(slopes[-1])

        if gn >= 10:
            s1, p1 = safe_corr(sl1a, sl1b)
            s2, p2 = safe_corr(sl2a, sl2b)
            sia, pia = safe_corr(siaa, siab)
            sfa, pfa = safe_corr(sfaa, sfab)
            soi, _ = safe_corr(soia, soib)
            sof, _ = safe_corr(sofa, sofb)
            if not (math.isnan(s1) or math.isnan(s2)):
                g_D_s.append(s1 - s2)
            if not (math.isnan(p1) or math.isnan(p2)):
                g_D_p.append(p1 - p2)
            if not (math.isnan(sia) or math.isnan(sfa)):
                g_adj_s.append(sia - sfa)
            if not (math.isnan(pia) or math.isnan(pfa)):
                g_adj_p.append(pia - pfa)
            if not (math.isnan(soi) or math.isnan(sof)):
                g_open_s.append(soi - sof)

    s1, p1 = safe_corr(l1a, l1b)
    s2, p2 = safe_corr(l2a, l2b)
    sia, pia = safe_corr(iaa, iab)
    sfa, pfa = safe_corr(faa, fab)
    so1, po1 = safe_corr(o1a, o1b)
    soi, poi = safe_corr(oia, oib)
    sof, pof = safe_corr(ofa, ofb)

    return {
        "n_whistles": n_qual,
        "n_lag1": len(l1a),
        "n_lag2": len(l2a),
        "s_r1": s1, "s_r2": s2, "s_D": s1 - s2,
        "p_r1": p1, "p_r2": p2, "p_D": p1 - p2,
        "s_int_adj": sia, "s_fin_adj": sfa, "s_adj_diff": sia - sfa,
        "p_int_adj": pia, "p_fin_adj": pfa, "p_adj_diff": pia - pfa,
        "s_open_1": so1, "s_open_pen": soi, "s_open_fin": sof,
        "p_open_1": po1, "p_open_pen": poi, "p_open_fin": pof,
        "g_n": len(g_D_s),
        "g_D_s_mean": float(np.mean(g_D_s)) if g_D_s else float("nan"),
        "g_D_s_pos": float(np.mean(np.array(g_D_s) > 0)) if g_D_s else float("nan"),
        "g_adj_s_mean": float(np.mean(g_adj_s)) if g_adj_s else float("nan"),
        "g_adj_s_pos": float(np.mean(np.array(g_adj_s) > 0)) if g_adj_s else float("nan"),
        "g_open_s_mean": float(np.mean(g_open_s)) if g_open_s else float("nan"),
    }


# --------------------------------------------------------- printing helpers
def fmt_ci(ci: tuple[float, float]) -> str:
    return f"{ci[0]:+.1f} to {ci[1]:+.1f} pp"


def print_summary_row(name: str, res: dict, boot: dict) -> None:
    print(
        f"| {name} | {res['eligible']} | {res['issued']} | {res['matched']} "
        f"| {100*res['obs_rate']:.1f}% ({res['hits']}/{res['matched']}) "
        f"| {100*res['peer_rate']:.1f}% ({res['peer_sum']:.2f}) "
        f"| {res['lift_pp']:+.1f} pp ({fmt_ci(boot['pooled_ci'])}) "
        f"| {100*res['haz_rate']:.1f}% "
        f"| {100*res['eq_obs']:.1f}% vs {100*res['eq_peer']:.1f}% ({res['eq_lift_pp']:+.1f} pp, {res['eq_groups']}g) "
        f"| {res['nc_lift_pp']:+.1f} pp ({res['nc_n']}) |"
    )


def print_strata(title: str, rows: list[dict]) -> None:
    print(f"\n{title}")
    print("| t* stratum (s) | Matched | Observed | Peer expected | Lift | Hazard |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for lo, hi, lab in [
        (0.12, 0.24, "[0.12, 0.24)"),
        (0.24, 0.40, "[0.24, 0.40)"),
        (0.40, 0.60, "[0.40, 0.60)"),
        (0.60, 100.0, "[0.60, inf)"),
    ]:
        sub = [r for r in rows if lo - 1e-9 <= r["t_star"] < hi - 1e-9]
        if not sub:
            continue
        s = summarize_rows(sub)
        print(
            f"| {lab} | {s['matched']} | {100*s['obs_rate']:.1f}% | {100*s['peer_rate']:.1f}% "
            f"| {s['lift_pp']:+.1f} pp | {100*s['haz_rate']:.1f}% |"
        )


def print_counterexamples(title: str, rows: list[dict], whistles: list[Whistle]) -> None:
    print(f"\n{title}")
    wmap = {w.uid: w for w in whistles}
    # Longest post-trigger continuations
    longest = sorted(rows, key=lambda r: (-r["rem_ms"], r["uid"]))[:3]
    print("Longest post-trigger continuations (matched forecasts):")
    for r in longest:
        w = wmap[r["uid"]]
        print(
            f"  uid={w.uid} group={w.group} label={w.label} dur={w.dur*1000:.0f} ms "
            f"t*={r['t_star']*1000:.0f} ms remaining={r['rem_ms']} ms (peer_exp={r['peer_exp']:.2f})"
        )
    # Worst negative-lift groups (with >= 5 matched forecasts)
    by_g: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_g[r["group"]].append(r)
    gstats = []
    for g, gr in sorted(by_g.items()):
        if len(gr) >= 5:
            s = summarize_rows(gr)
            gstats.append((s["lift_pp"], g, s["matched"], s["hits"], s["peer_sum"]))
    gstats.sort()
    neg = [x for x in gstats if x[0] < 0][:3]
    print("Worst negative-lift groups (>= 5 matched forecasts):")
    if not neg:
        print("  none")
    else:
        for lift, g, m, h, pe in neg:
            print(f"  group={g}: {h}/{m} vs {pe:.2f} expected ({lift:+.1f} pp)")


# --------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("s01", type=Path, help="S01 OpenWhistle classification-unbalanced folder")
    p.add_argument("s02", type=Path, help="S02 DCLDE 2011 folder with manifest-2011.csv")
    a = p.parse_args(argv)

    print("H15 (NEW-whistle-ending): Online Within-Whistle Ending Forecast & Cross-Ocean Transfer")
    print("=" * 88)
    for name, want in EXPECTED_S01_SHA.items():
        got = sha256(a.s01 / name)
        status = "matches" if got == want else "MISMATCH"
        print(f"S01 {name} sha256 {got[:12]}... {status}")
        if got != want:
            raise SystemExit(f"S01 SHA-256 mismatch for {name}")

    s01_data = load_s01(a.s01, CONF_TH)
    s02_data, m_sha, n_ok, n_tot = load_s02(a.s02)
    print(f"S02 manifest-2011.csv sha256 {m_sha[:12] if m_sha else 'NONE'}... verified {n_ok}/{n_tot} .ann files")
    print(
        f"Frozen rule: conf>={CONF_TH} (S01), causal despike ({MAX_JUMP_ST} st / confirm {CONFIRM_JUMP_ST} st), "
        f"{int(STEP*1000)} ms grid, dur>={int(MIN_DUR*1000)} ms, open 0..100 ms, "
        f"trigger first k>={int(K_MIN*STEP*1000)} ms with f_open - f >= {DROP_ST:.1f} st, "
        f"forecast end <= {int(DELTA_BINS*STEP*1000)} ms; peers k<={PEER_K}, |df|<={PEER_MAX_DF} st, |ds|<={PEER_MAX_DS} st/s"
    )

    # Counts & abstentions table
    print("\nDataset counts and abstentions")
    print("| Collection | Raw clips/contours | Abstained | Eligible (>=200 ms) | Groups | Issued (triggered) | Abstain (no drop) | Matched | Unmatched | P90 dur (s) | Max dur (s) |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    results: dict[str, dict] = {}
    boots: dict[str, dict] = {}
    ordered_sets: list[tuple[str, list[Whistle], int, int]] = [
        ("S01 train (design)", *s01_data["train"]),
        ("S01 validation", *s01_data["validation"]),
        ("S01 test (primary)", *s01_data["test"]),
        ("S02 dev (bottlenose)", *s02_data["development"]),
        ("S02 eval (all 6 files)", *s02_data["evaluation"]),
    ]
    # Add site subsets of S02 dev and eval
    for split_key, label_prefix in (("development", "S02 dev"), ("evaluation", "S02 eval")):
        ws_all, _, _ = s02_data[split_key]
        for site in ("palmyra", "socal"):
            sub = [w for w in ws_all if w.site == site]
            n_files = len({w.group for w in sub})
            ordered_sets.append((f"{label_prefix} {site}", sub, len(sub), n_files))

    for i_set, (name, ws, raw_n, grp_n) in enumerate(ordered_sets):
        res = match_and_score(ws)
        boot = cluster_bootstrap_ci(res["rows"], SEED + i_set)
        results[name] = res
        boots[name] = boot
        abstained = raw_n - res["eligible"] if not name.endswith(("palmyra", "socal")) else 0
        no_drop = res["eligible"] - res["issued"]
        print(
            f"| {name} | {raw_n} | {abstained} | {res['eligible']} | {grp_n} | {res['issued']} | {no_drop} "
            f"| {res['matched']} | {res['unmatched']} | {res['p90_dur']:.3f} | {res['max_dur']:.3f} |"
        )

    # Primary table
    print("\nPrimary online ending forecast (Delta = 120 ms)")
    print("| Collection | Eligible | Issued | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Elapsed hazard | Equal-group obs vs peer (lift) | Non-ceiling (<P90) lift (n) |")
    print("| --- | ---: | ---: | ---: | --- | --- | --- | ---: | --- | --- |")
    for name, _, _, _ in ordered_sets:
        print_summary_row(name, results[name], boots[name])

    # Within-file whistle bootstrap for S02 evaluation (supplementary for 6-file cluster count)
    print("\nSupplementary within-file whistle bootstrap 95% CI (S02 evaluation):")
    for k in ("S02 eval (all 6 files)", "S02 eval palmyra", "S02 eval socal"):
        b = boots[k]
        r = results[k]
        print(
            f"  {k}: pooled lift {r['lift_pp']:+.1f} pp "
            f"(file-cluster CI {fmt_ci(b['pooled_ci'])}; within-file whistle CI {fmt_ci(b['whistle_ci'])}; "
            f"equal-file lift {r['eq_lift_pp']:+.1f} pp, CI {fmt_ci(b['eq_ci'])})"
        )

    # Independent zero-shared-code recount check
    print("\nIndependent zero-shared-code recount check:")
    for key, ws in (
        ("S01 test (primary)", s01_data["test"][0]),
        ("S02 eval (all 6 files)", s02_data["evaluation"][0]),
    ):
        raw_items = [(w.uid, w.group, [float(x) for x in w.st]) for w in ws]
        r_elig, r_mat, r_hits, r_peer = independent_recount(raw_items)
        r = results[key]
        ok = (
            r_elig == r["eligible"]
            and r_mat == r["matched"]
            and r_hits == r["hits"]
            and abs(r_peer - r["peer_sum"]) < 1e-9
        )
        print(
            f"  {key}: recount elig={r_elig} mat={r_mat} hits={r_hits} peer={r_peer:.6f} "
            f"vs primary elig={r['eligible']} mat={r['matched']} hits={r['hits']} peer={r['peer_sum']:.6f} -> {'EXACT MATCH' if ok else 'MISMATCH'}"
        )
        if not ok:
            raise SystemExit(f"Independent recount mismatch on {key}")

    # Per-file breakdown on S02 evaluation and development
    for split_key, title in (("evaluation", "S02 evaluation per-file breakdown"), ("development", "S02 development per-file breakdown")):
        ws = s02_data[split_key][0]
        res = results["S02 eval (all 6 files)" if split_key == "evaluation" else "S02 dev (bottlenose)"]
        by_f: dict[str, list[dict]] = defaultdict(list)
        for row in res["rows"]:
            by_f[row["group"]].append(row)
        elig_by_f: dict[str, int] = defaultdict(int)
        site_by_f: dict[str, str] = {}
        for w in ws:
            elig_by_f[w.group] += 1
            site_by_f[w.group] = w.site
        print(f"\n{title}")
        print("| Site | File | Eligible | Matched | Observed | Peer expected | Lift | Hazard | Non-ceiling lift (n) |")
        print("| --- | --- | ---: | ---: | --- | --- | ---: | ---: | --- |")
        for fname in sorted(elig_by_f):
            gr = by_f.get(fname, [])
            s = summarize_rows(gr)
            print(
                f"| {site_by_f[fname]} | {fname} | {elig_by_f[fname]} | {s['matched']} "
                f"| {100*s['obs_rate']:.1f}% ({s['hits']}/{s['matched']}) "
                f"| {100*s['peer_rate']:.1f}% ({s['peer_sum']:.2f}) "
                f"| {s['lift_pp']:+.1f} pp | {100*s['haz_rate']:.1f}% | {s['nc_lift_pp']:+.1f} pp ({s['nc_n']}) |"
            )

    # Leave-one-group-out checks
    s01_lofo = leave_one_group_out(results["S01 test (primary)"]["rows"])
    s01_lofo_lifts = [x[4] for x in s01_lofo]
    s01_lofo_pos = sum(x > 0 for x in s01_lofo_lifts)
    print(
        f"\nS01 test leave-one-session-out ({len(s01_lofo)} sessions with matched forecasts): "
        f"{s01_lofo_pos}/{len(s01_lofo)} positive; pooled lift range {min(s01_lofo_lifts):+.2f} to {max(s01_lofo_lifts):+.2f} pp"
    )
    print(
        f"  S01 test sessions favoring forecast: {results['S01 test (primary)']['grp_win']} win, "
        f"{results['S01 test (primary)']['grp_tie']} tie, {results['S01 test (primary)']['grp_loss']} loss"
    )

    s02_lofo = leave_one_group_out(results["S02 eval (all 6 files)"]["rows"])
    s02_lofo_pos = sum(x[4] > 0 for x in s02_lofo)
    print("\nS02 evaluation leave-one-file-out:")
    print("| Omitted file | Remaining matched | Observed | Peer expected | Lift |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for g, m, o, pe, lf in s02_lofo:
        print(f"| without {g} | {m} | {o:.1f}% | {pe:.1f}% | {lf:+.1f} pp |")
    print(f"  S02 evaluation LOFO positive: {s02_lofo_pos}/{len(s02_lofo)}")
    print(
        f"  S02 evaluation individual files favoring forecast: {results['S02 eval (all 6 files)']['grp_win']} win, "
        f"{results['S02 eval (all 6 files)']['grp_tie']} tie, {results['S02 eval (all 6 files)']['grp_loss']} loss"
    )

    # Trigger-time strata
    print_strata("S01 test trigger-time strata (Delta = 120 ms)", results["S01 test (primary)"]["rows"])
    print_strata("S02 evaluation trigger-time strata (Delta = 120 ms)", results["S02 eval (all 6 files)"]["rows"])

    # Per-type breakdown on S01 test
    print("\nS01 test per-whistle-type breakdown (Delta = 120 ms)")
    print("| Type | Matched | Observed | Peer expected | Lift | Hazard |")
    print("| --- | ---: | --- | --- | ---: | ---: |")
    by_t: dict[str, list[dict]] = defaultdict(list)
    for r in results["S01 test (primary)"]["rows"]:
        by_t[r["label"]].append(r)
    for lab in sorted(by_t):
        s = summarize_rows(by_t[lab])
        print(
            f"| {lab} | {s['matched']} | {100*s['obs_rate']:.1f}% ({s['hits']}/{s['matched']}) "
            f"| {100*s['peer_rate']:.1f}% ({s['peer_sum']:.2f}) | {s['lift_pp']:+.1f} pp | {100*s['haz_rate']:.1f}% |"
        )

    # Secondary diagnostics (deciding nothing)
    print("\nSecondary diagnostics (labelled, deciding nothing for primary verdict)")
    print("| Check | Matched | Observed | Peer expected | Lift | Hazard |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    s01_test_ws = s01_data["test"][0]
    s02_eval_ws = s02_data["evaluation"][0]
    s01_conf01 = load_s01(a.s01, 0.1)["test"][0]
    diag_specs = [
        ("S01 test, Delta = 160 ms", match_and_score(s01_test_ws, delta_bins=8)),
        ("S01 test, Delta = 200 ms", match_and_score(s01_test_ws, delta_bins=10)),
        ("S01 test, advance warning (rem > 0 ms)", match_and_score(s01_test_ws, delta_bins=6, advance_only=True)),
        ("S01 test, same-type matched peers", match_and_score(s01_test_ws, delta_bins=6, same_label_only=True)),
        ("S01 test, NSW_1..3 only", match_and_score([w for w in s01_test_ws if w.label.startswith("NSW_")], delta_bins=6)),
        ("S01 test, clip offset end (Delta = 120 ms)", match_and_score(s01_test_ws, delta_bins=6, use_clip_end=True)),
        ("S01 test, clip offset end (Delta = 200 ms)", match_and_score(s01_test_ws, delta_bins=10, use_clip_end=True)),
        ("S01 test, f0_conf >= 0.1 sensitivity", match_and_score(s01_conf01, delta_bins=6)),
        ("S02 eval, Delta = 160 ms", match_and_score(s02_eval_ws, delta_bins=8)),
        ("S02 eval, Delta = 200 ms", match_and_score(s02_eval_ws, delta_bins=10)),
        ("S02 eval, advance warning (rem > 0 ms)", match_and_score(s02_eval_ws, delta_bins=6, advance_only=True)),
    ]
    for dname, dres in diag_specs:
        print(
            f"| {dname} | {dres['matched']} | {100*dres['obs_rate']:.1f}% | {100*dres['peer_rate']:.1f}% "
            f"| {dres['lift_pp']:+.1f} pp | {100*dres['haz_rate']:.1f}% |"
        )
    s01_rows = results["S01 test (primary)"]["rows"]
    open_cs = [r["open_conf"] for r in s01_rows if r["open_conf"] is not None]
    trig_cs = [r["trig_conf"] for r in s01_rows if r["trig_conf"] is not None]
    print(
        f"  S01 test f0_conf median: opening {np.median(open_cs):.3f} vs trigger {np.median(trig_cs):.3f}; "
        f"rem==0 share: S01 test {100*results['S01 test (primary)']['rem_zero_share']:.1f}%, "
        f"S02 eval {100*results['S02 eval (all 6 files)']['rem_zero_share']:.1f}%"
    )

    # Secondary T-1374 check
    print("\nSecondary T-1374 check: 60 ms slope-segment autocorrelation & final-segment independence (>= 4 segments, >= 240 ms)")
    print("| Collection | Whistles | Lag-1 rho (r) | Lag-2 rho (r) | D = rho1-rho2 (r1-r2) | Group D_rho mean (>0 share) | Adj int vs fin rho (diff) | Group adj diff (>0 share) | Open-to-seg1 / pen / fin rho |")
    print("| --- | ---: | --- | --- | --- | --- | --- | --- | --- |")
    for name, ws, _, _ in ordered_sets:
        t = t1374_analysis(ws)
        print(
            f"| {name} | {t['n_whistles']} | {t['s_r1']:+.3f} ({t['p_r1']:+.3f}) "
            f"| {t['s_r2']:+.3f} ({t['p_r2']:+.3f}) | {t['s_D']:+.3f} ({t['p_D']:+.3f}) "
            f"| {t['g_D_s_mean']:+.3f} ({100*t['g_D_s_pos']:.0f}%, {t['g_n']}g) "
            f"| {t['s_int_adj']:+.3f} vs {t['s_fin_adj']:+.3f} ({t['s_adj_diff']:+.3f}) "
            f"| {t['g_adj_s_mean']:+.3f} ({100*t['g_adj_s_pos']:.0f}%) "
            f"| {t['s_open_1']:+.3f} / {t['s_open_pen']:+.3f} / {t['s_open_fin']:+.3f} |"
        )

    # Counterexamples
    print_counterexamples("Counterexamples: S01 test", results["S01 test (primary)"]["rows"], s01_test_ws)
    print_counterexamples("Counterexamples: S02 evaluation", results["S02 eval (all 6 files)"]["rows"], s02_eval_ws)

    # Pre-registered verdict evaluation
    r_s01 = results["S01 test (primary)"]
    b_s01 = boots["S01 test (primary)"]
    s01_checks = {
        "pooled lift > +3.0 pp & 95% cluster CI > 0": (r_s01["lift_pp"] > 3.0 and b_s01["pooled_ci"][0] > 0.0),
        "equal-session lift > 0": (r_s01["eq_lift_pp"] > 0.0),
        "observed > elapsed-time hazard": (r_s01["obs_rate"] > r_s01["haz_rate"]),
        "non-ceiling (<P90) lift > 0": (r_s01["nc_lift_pp"] > 0.0),
        "all leave-one-session-out folds > 0": (s01_lofo_pos == len(s01_lofo) and len(s01_lofo) > 0),
    }
    holds_s01 = all(s01_checks.values())

    r_s02 = results["S02 eval (all 6 files)"]
    r_pal = results["S02 eval palmyra"]
    r_soc = results["S02 eval socal"]
    s02_checks = {
        "pooled lift > +3.0 pp & equal-file lift > 0": (r_s02["lift_pp"] > 3.0 and r_s02["eq_lift_pp"] > 0.0),
        "both sites positive (Palmyra & SoCal)": (r_pal["lift_pp"] > 0.0 and r_soc["lift_pp"] > 0.0),
        "observed > elapsed-time hazard": (r_s02["obs_rate"] > r_s02["haz_rate"]),
        "non-ceiling (<P90) lift > 0": (r_s02["nc_lift_pp"] > 0.0),
        "all 6 LOFO folds > 0 & >= 4/6 files win": (s02_lofo_pos == len(s02_lofo) and len(s02_lofo) == 6 and r_s02["grp_win"] >= 4),
    }
    transfers_s02 = all(s02_checks.values())

    refuted_s01 = (
        r_s01["lift_pp"] <= 0.0
        or r_s01["obs_rate"] <= r_s01["haz_rate"]
        or (b_s01["pooled_ci"][0] <= 0.0 and r_s01["lift_pp"] < 1.0)
    )

    if holds_s01 and transfers_s02:
        verdict = "supported"
        ledger_verdict = "supported"
    elif holds_s01 and not transfers_s02:
        verdict = "held-only"
        ledger_verdict = "inconclusive"
    elif refuted_s01:
        verdict = "refuted"
        ledger_verdict = "failed"
    else:
        verdict = "inconclusive"
        ledger_verdict = "inconclusive"

    print("\nPre-registered verdict checklist:")
    print("  S01 test criteria:")
    for k, v in s01_checks.items():
        print(f"    [{'PASS' if v else 'FAIL'}] {k}")
    print("  S02 evaluation transfer criteria:")
    for k, v in s02_checks.items():
        print(f"    [{'PASS' if v else 'FAIL'}] {k}")
    print(f"plan verdict: {verdict} (ledger verdict: {ledger_verdict})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
