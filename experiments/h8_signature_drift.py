"""H8: does a dolphin's signature contour drift over months? (plan: h8-signature-drift-plan.md)

Needs numpy, scipy and pandas. Deterministic: every random draw uses a fixed seed.

    python3 -I experiments/h8_signature_drift.py "$D/S01/classification-unbalanced"

Reads `labels.csv` and `f0.csv` from an OpenWhistle classification export (S01).

1. Contour (as in the H7 plan, branch h7-copies): frames with f0 confidence at or
   above a threshold are kept; the kept frames are converted to semitones
   (12 log2 of Hz over 1 kHz, absolute pitch kept) and linearly interpolated onto
   32 points from the first to the last kept frame. Fewer than 8 kept frames
   abstain. The threshold is chosen from {0.1, 0.3, 0.5} on `train` only, by
   session-grouped 1-nearest-neighbour accuracy among the seven signature types
   (each train signature whistle is labelled by its nearest train signature
   whistle from another session).
2. Distance: DTW with a band of 3 points, steps (1,0), (0,1), (1,1), cost
   |a_i - b_j| in semitones; the path with the smallest total cost is taken and its
   total is divided by its number of steps (mean absolute difference along the path).
3. Unit: a session. For each signature type its dominant subtype (`whistle_type`
   with the most whistles), and in each session with at least 3 kept whistles of
   it, the point-wise median of their 32-point contours.
4. Statistic: Spearman correlation between the day gap and the DTW distance over
   all session pairs on different days.
5. Null: session dates permuted among the type's qualifying sessions, 2,000 times;
   one-sided p = share of permutations with a correlation at least as large.
6. Condition check: the same with |session median snr_db difference| in place of
   the contour distance. Secondary: the same with all subtypes of the type pooled.

Choices the plan leaves open, fixed here before any drift statistic was computed:

- Dominant subtype: counted over every clip of the type in labels.csv (all splits,
  before abstention); ties go to the smaller whistle_type number.
- The contour spans the first to the last kept frame; frames are kept when
  f0_conf >= threshold (f0_ok is not used separately). Clips are cut to the whistle.
- 1-NN on train: accuracy over the train signature whistles that do not abstain at
  that threshold; ties in accuracy go to the lower threshold; ties in distance go
  to the earlier clip (split, index order).
- DTW ties between predecessors: diagonal first, then (i-1, j), then (i, j-1).
- Dates: day only (`Exp_11_Dec_2019_1145am` is 2019-12-11; `13-11-19-1221` is
  2019-11-13). Day gap = absolute difference in days; pairs with gap 0 are left out.
- Permutation (primary): the vector of session dates is shuffled across the
  qualifying sessions and the statistic is recomputed exactly as observed, so pairs
  that share a date after the shuffle are left out. Sensitivity (labelled): whole
  days are permuted (each distinct day's sessions get another distinct day), which
  keeps the same set of pairs.
- A type is scored when it has at least 3 qualifying sessions on at least 2 days.
  An unscored type counts as not supporting. The median correlation for the
  refutation rule is over the scored types among the six.
- SNR: session median of snr_db over the same whistles as the contour median
  (NaN ignored). The check flags a type when the SNR correlation is positive with
  p below 0.05.
- Seeds: one generator per type and analysis from SEED and the type name.
- Added robustness check (not in the plan): leave-one-session-out range of each
  type's correlation, and median distance by day-gap band (descriptive).
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import zlib
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

THRESHOLDS = (0.1, 0.3, 0.5)
N_POINTS = 32
MIN_FRAMES = 8
BAND = 3
MIN_PER_SESSION = 3
N_PERM = 2000
SEED = 20261221
ALPHA = 0.05
TESTED = ["SW_Luna", "SW_Neo", "SW_Nikita", "SW_Nana", "SW_Yosefa", "SW_Dana"]
EXTRA = "SW_Shy"
EXTRA_MIN_SESSIONS = 5
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
GAP_BANDS = [(1, 7), (8, 30), (31, 60), (61, 200)]


# ---------- input ----------

def session_date(name: str) -> date:
    if name == "13-11-19-1221":
        return date(2019, 11, 13)
    m = re.match(r"Exp_(\d{2})_([A-Z][a-z]{2})_(\d{4})_", name)
    if not m:
        raise ValueError(f"cannot read a date from session name {name!r}")
    return date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))


def load(folder: Path):
    labels = pd.read_csv(folder / "labels.csv")
    labels = labels.sort_values(["split", "index"], kind="stable").reset_index(drop=True)
    f0 = pd.read_csv(folder / "f0.csv", dtype={"split": str, "index": np.int64, "frame": np.int64,
                                                 "f0_time": np.float64, "f0_hz": np.float64, "f0_conf": np.float64})
    f0 = f0.sort_values(["split", "index", "frame"], kind="stable")
    tracks = {}
    for (split, idx), g in f0.groupby(["split", "index"], sort=False):
        tracks[(split, int(idx))] = (g["f0_time"].to_numpy(), g["f0_hz"].to_numpy(), g["f0_conf"].to_numpy())
    return labels, tracks


def contour(track, thr):
    """32-point semitone contour from frames with confidence >= thr, or None (abstain)."""
    t, hz, conf = track
    keep = (conf >= thr) & np.isfinite(hz) & (hz > 0)
    if keep.sum() < MIN_FRAMES:
        return None
    tk = t[keep]
    st = 12.0 * np.log2(hz[keep] / 1000.0)
    grid = np.linspace(tk[0], tk[-1], N_POINTS)
    return np.interp(grid, tk, st)


def contours_for(labels, tracks, thr):
    out = np.full((len(labels), N_POINTS), np.nan)
    ok = np.zeros(len(labels), bool)
    for r, (split, idx) in enumerate(zip(labels["split"], labels["index"])):
        tr = tracks.get((split, int(idx)))
        c = None if tr is None else contour(tr, thr)
        if c is not None:
            out[r] = c
            ok[r] = True
    return out, ok


# ---------- DTW ----------

def dtw_band(a: np.ndarray, b: np.ndarray, band: int = BAND) -> np.ndarray:
    """Banded DTW between rows of a and b (pairs x n): minimum-cost path, cost / path steps."""
    p, n = a.shape
    inf = np.inf
    prev_d = np.full((n + 1, p), inf)
    prev_l = np.zeros((n + 1, p))
    prev_d[0] = 0.0
    for i in range(1, n + 1):
        cur_d = np.full((n + 1, p), inf)
        cur_l = np.zeros((n + 1, p))
        for j in range(max(1, i - band), min(n, i + band) + 1):
            c = np.abs(a[:, i - 1] - b[:, j - 1])
            best_d, best_l = prev_d[j - 1], prev_l[j - 1]          # diagonal first
            up = prev_d[j] < best_d                                  # (i-1, j)
            best_d = np.where(up, prev_d[j], best_d)
            best_l = np.where(up, prev_l[j], best_l)
            left = cur_d[j - 1] < best_d                             # (i, j-1)
            best_d = np.where(left, cur_d[j - 1], best_d)
            best_l = np.where(left, cur_l[j - 1], best_l)
            cur_d[j] = c + best_d
            cur_l[j] = best_l + 1
        prev_d, prev_l = cur_d, cur_l
    return prev_d[n] / prev_l[n]


def pair_matrix(x: np.ndarray, chunk: int = 400_000) -> np.ndarray:
    n = len(x)
    out = np.zeros((n, n), dtype=np.float64)
    iu, ju = np.triu_indices(n, k=1)
    for s in range(0, len(iu), chunk):
        i, j = iu[s:s + chunk], ju[s:s + chunk]
        d = dtw_band(x[i], x[j])
        out[i, j] = d
        out[j, i] = d
    return out


# ---------- threshold on train ----------

def choose_threshold(labels, tracks):
    sig = labels["label_name"].str.startswith("SW_") & (labels["split"] == "train")
    accs = {}
    for thr in THRESHOLDS:
        c, ok = contours_for(labels, tracks, thr)
        rows = np.where(sig.to_numpy() & ok)[0]
        x = c[rows]
        sess = labels["name"].to_numpy()[rows]
        lab = labels["label_name"].to_numpy()[rows]
        d = pair_matrix(x)
        d[sess[:, None] == sess[None, :]] = np.inf
        nn = np.argmin(d, axis=1)
        accs[thr] = (float(np.mean(lab[nn] == lab)), len(rows), int(sig.sum()))
    best = max(THRESHOLDS, key=lambda t: (accs[t][0], -t))
    return best, accs


# ---------- drift statistic ----------

def spearman(x, y):
    rx, ry = rankdata(x), rankdata(y)
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    den = np.sqrt((rx * rx).sum() * (ry * ry).sum())
    return float((rx * ry).sum() / den) if den > 0 else np.nan


def drift_test(days, dist, rng):
    """days: session day numbers; dist: session x session matrix. Returns dict."""
    n = len(days)
    iu, ju = np.triu_indices(n, k=1)
    dvals = dist[iu, ju]
    gap = np.abs(days[iu] - days[ju])
    keep = gap > 0
    rho = spearman(gap[keep], dvals[keep])
    null = np.empty(N_PERM)
    for k in range(N_PERM):
        pd_ = rng.permutation(days)
        g = np.abs(pd_[iu] - pd_[ju])
        m = g > 0
        null[k] = spearman(g[m], dvals[m])
    p = float(np.mean(null >= rho))
    # sensitivity: permute whole days (same pair set)
    ud = np.unique(days)
    null_day = np.empty(N_PERM)
    for k in range(N_PERM):
        mp = dict(zip(ud, rng.permutation(ud)))
        pd_ = np.array([mp[d] for d in days])
        null_day[k] = spearman(np.abs(pd_[iu] - pd_[ju])[keep], dvals[keep])
    p_day = float(np.mean(null_day >= rho))
    return dict(rho=rho, p=p, p_day=p_day, pairs=int(keep.sum()), same_day=int((~keep).sum()), gap=gap[keep], d=dvals[keep])


def loo_range(days, dist):
    rhos = []
    n = len(days)
    for s in range(n):
        idx = np.array([i for i in range(n) if i != s])
        dd, mm = days[idx], dist[np.ix_(idx, idx)]
        iu, ju = np.triu_indices(len(idx), k=1)
        g = np.abs(dd[iu] - dd[ju])
        k = g > 0
        if k.sum() >= 3:
            rhos.append(spearman(g[k], mm[iu, ju][k]))
    return (min(rhos), max(rhos)) if rhos else (np.nan, np.nan)


def gen(tag, name):
    return np.random.default_rng([SEED, zlib.crc32(f"{tag}:{name}".encode())])


def session_units(sub, c):
    """Per session: day number, median contour, median snr; sessions with >= 3 whistles."""
    units = []
    for name, g in sub.groupby("name", sort=True):
        if len(g) < MIN_PER_SESSION:
            continue
        rows = g.index.to_numpy()
        units.append((name, session_date(name).toordinal(), np.median(c[rows], axis=0), float(np.nanmedian(g["snr_db"]))))
    return units


def analyse(units, tag, name):
    days = np.array([u[1] for u in units], dtype=np.int64)
    if len(units) < 3 or len(np.unique(days)) < 2:
        return None
    med = np.array([u[2] for u in units])
    snr = np.array([u[3] for u in units])
    dist = pair_matrix(med, chunk=100_000)
    res = drift_test(days, dist, gen(tag, name))
    res["snr"] = drift_test(days, np.abs(snr[:, None] - snr[None, :]), gen(tag + ":snr", name))
    res["loo"] = loo_range(days, dist)
    res["n"] = len(units)
    res["n_days"] = len(np.unique(days))
    res["span"] = int(days.max() - days.min())
    res["first"] = date.fromordinal(int(days.min())).isoformat()
    res["last"] = date.fromordinal(int(days.max())).isoformat()
    return res


def fmt(x, p=3):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{p}f}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path, help="OpenWhistle classification-unbalanced export (labels.csv, f0.csv)")
    args = ap.parse_args(argv)
    t0 = time.time()
    labels, tracks = load(args.folder)
    print(f"clips {len(labels)}, f0 tracks {len(tracks)}, sessions {labels['name'].nunique()}")

    thr, accs = choose_threshold(labels, tracks)
    print("\n## Threshold chosen on train (session-grouped 1-NN among signature types)")
    print("| Threshold | Train signature whistles kept | 1-NN accuracy |")
    print("| ---: | ---: | ---: |")
    for t in THRESHOLDS:
        print(f"| {t} | {accs[t][1]} of {accs[t][2]} | {accs[t][0]:.4f} |")
    print(f"chosen threshold: {thr}")

    c, ok = contours_for(labels, tracks, thr)
    labels["ok"] = ok

    print("\n## Primary: dominant subtype, session medians, cross-day pairs")
    print("| Type | Dominant subtype | Whistles of it | Abstained | Qualifying sessions | Days | Span | Pairs (same-day dropped) | Spearman rho | p (date shuffle) | p (day shuffle, sensitivity) | Leave-one-session-out rho | SNR rho | SNR p |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |")
    primary, pooled_res = {}, {}
    for name in TESTED + [EXTRA]:
        typ = labels[labels["label_name"] == name]
        counts = typ["whistle_type"].value_counts()
        dom = int(min(counts.index[counts == counts.max()]))
        sub = typ[typ["whistle_type"] == dom]
        kept = sub[sub["ok"]]
        units = session_units(kept, c)
        if name == EXTRA and len(units) < EXTRA_MIN_SESSIONS:
            print(f"| {name} | {dom} | {len(sub)} | {len(sub) - len(kept)} | {len(units)} | | | | not reported (fewer than {EXTRA_MIN_SESSIONS} sessions) | | | | | |")
            continue
        r = analyse(units, "primary", name)
        primary[name] = r
        if r is None:
            print(f"| {name} | {dom} | {len(sub)} | {len(sub) - len(kept)} | {len(units)} | | | | not scored | | | | | |")
            continue
        print(f"| {name} | {dom} | {len(sub)} | {len(sub) - len(kept)} | {r['n']} | {r['n_days']} | {r['first']} to {r['last']} ({r['span']} d) "
              f"| {r['pairs']} ({r['same_day']}) | {r['rho']:.3f} | {r['p']:.4f} | {r['p_day']:.4f} | {fmt(r['loo'][0])} to {fmt(r['loo'][1])} "
              f"| {r['snr']['rho']:.3f} | {r['snr']['p']:.4f} |")
        pk = typ[typ["ok"]]
        pooled_res[name] = (len(typ), len(typ) - len(pk), analyse(session_units(pk, c), "pooled", name))

    print("\n## Descriptive: median session-pair distance (semitones) by day-gap band, primary")
    print("| Type | " + " | ".join(f"{a} to {b} d" for a, b in GAP_BANDS) + " |")
    print("| --- |" + " ---: |" * len(GAP_BANDS))
    for name, r in primary.items():
        if r is None:
            continue
        cells = []
        for a, b in GAP_BANDS:
            m = (r["gap"] >= a) & (r["gap"] <= b)
            cells.append(f"{np.median(r['d'][m]):.2f} (n={m.sum()})" if m.any() else "-")
        print(f"| {name} | " + " | ".join(cells) + " |")

    print("\n## Condition check (SNR difference against day gap)")
    for name, r in primary.items():
        if r is None:
            continue
        flag = r["snr"]["rho"] > 0 and r["snr"]["p"] < ALPHA
        print(f"{name}: SNR rho {r['snr']['rho']:.3f}, p {r['snr']['p']:.4f} -> "
              + ("SNR difference also grows with the day gap; drift in conditions could explain a contour result" if flag else "no growth in SNR difference detected"))

    print("\n## Secondary: all subtypes pooled")
    print("| Type | Whistles | Abstained | Qualifying sessions | Days | Pairs | Spearman rho | p (date shuffle) | p (day shuffle) | SNR rho | SNR p |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, (nw, nab, r) in pooled_res.items():
        if r is None:
            print(f"| {name} | {nw} | {nab} | not scored | | | | | | | |")
            continue
        print(f"| {name} | {nw} | {nab} | {r['n']} | {r['n_days']} | {r['pairs']} | {r['rho']:.3f} | {r['p']:.4f} | {r['p_day']:.4f} | {r['snr']['rho']:.3f} | {r['snr']['p']:.4f} |")

    scored = [primary[n] for n in TESTED if primary.get(n) is not None]
    sig = sum(1 for n in TESTED if primary.get(n) is not None and primary[n]["rho"] > 0 and primary[n]["p"] < ALPHA)
    med = float(np.median([r["rho"] for r in scored])) if scored else np.nan
    pos = sum(1 for r in scored if r["rho"] > 0)
    if sig >= 4:
        verdict = "supported"
    elif sig <= 1 and med <= 0.05:
        verdict = "refuted"
    else:
        verdict = "inconclusive"
    print("\nrho by type: " + ", ".join(f"{n} {primary[n]['rho']:.4f}" for n in TESTED if primary.get(n) is not None))
    print(f"scored types {len(scored)} of {len(TESTED)}; positive {pos}; positive with p < {ALPHA}: {sig}; "
          f"median rho {med:.4f} (refutation needs at most 0.05)")
    print(f"runtime {time.time() - t0:.0f} s")
    print(f"plan verdict: {verdict}")


if __name__ == "__main__":
    sys.exit(main())
