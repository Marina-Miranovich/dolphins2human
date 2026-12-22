"""H3: do wild dolphin whistles repeat in bouts? (plan: h3-bout-repetition-plan.md)

Needs numpy (and the standard library). Deterministic: every random draw uses a
fixed seed.

    python3 -I experiments/h3_bout_repetition.py "$D/S02" [--cache DIR_OUTSIDE_REPO]

For every DCLDE 2011 `.ann` file (S02) in the bottlenose and common dolphin
folders it:

1. keeps contours of at least 50 ms, resamples each to 30 points over its
   duration as natural-log frequency;
2. computes a DTW distance between every pair of whistles in the file:
   pitch-free shape (each contour minus its own mean) plus W times the absolute
   log duration ratio. W is fixed on development bottlenose files only, as the
   ratio of the median shape distance to the median log duration ratio over all
   within-file pairs (a scale match that does not look at near or far pairs).
   A second distance keeps absolute pitch (no mean subtraction);
3. pairs each whistle with the next whistle that starts 0.1 to 10 s after it
   ends (near) and with one whistle drawn at random (fixed seed) from those
   that start 60 to 300 s after it ends (far). The per-whistle score is near
   minus far, negative when the near whistle is closer. Also printed: far as
   the median over every candidate (no draw), and the failed first version,
   far as the mean over every candidate, which is biased towards "near closer"
   because distances are right-skewed;
4. the file statistic is the median of that score over whistles that have both
   partners; files are the unit of uncertainty;
5. within-file null: the sequence of shapes is shifted circularly by k
   positions against the fixed start and end times, 1,000 draws of k, using only
   shifts that move every shape at least 60 s on the file's circular timeline;
6. pools the file statistics (median over files), with a bootstrap over files
   and a pooled shift null (median over files of each draw).

Abstention as planned: files with fewer than 50 whistles or less than 10 minutes
of span. Two clearly labelled deviations are also printed because no evaluation
file is 10 minutes long: (A) the span rule dropped, everything else as planned;
(B) the span rule dropped and far = 30 to 120 s with shifts of at least 30 s.
An exploratory lag profile shows how distance changes with the gap.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dclde_ann import read_ann  # noqa: E402

N_POINTS = 30
MIN_DUR = 0.05
NEAR = (0.1, 10.0)
FAR = (60.0, 300.0)
MIN_WHISTLES = 50
MIN_SPAN = 600.0
N_SHIFTS = 1000
N_BOOT = 10000
SEED = 20261221

GROUPS = [
    ("bottlenose", "development", ["development/bottlenose"]),
    ("bottlenose", "evaluation", ["evaluation/tursiops_truncatus-palmyra", "evaluation/tursiops_truncatus-socal"]),
    ("common", "development", ["development/common"]),
    ("common", "evaluation", ["evaluation/delphinus_capensis", "evaluation/delphinus_delphis"]),
]


# ---------- features ----------

def load_file(path: Path):
    """Return start, end, log-duration, 30-point log-frequency for contours >= 50 ms."""
    _, contours = read_ann(path)
    rows = []
    for c in contours:
        if len(c.times) < 2:
            continue
        t = np.asarray(c.times, float)
        f = np.asarray(c.freqs, float)
        order = np.argsort(t, kind="stable")
        t, f = t[order], f[order]
        t, idx = np.unique(t, return_index=True)
        f = f[idx]
        if len(t) < 2 or t[-1] - t[0] < MIN_DUR or np.any(f <= 0):
            continue
        grid = np.linspace(t[0], t[-1], N_POINTS)
        rows.append((t[0], t[-1], np.log(np.interp(grid, t, f))))
    rows.sort(key=lambda r: (r[0], r[1]))
    start = np.array([r[0] for r in rows])
    end = np.array([r[1] for r in rows])
    logf = np.array([r[2] for r in rows]).reshape(-1, N_POINTS)
    return start, end, np.log(end - start) if len(rows) else np.array([]), logf


def dtw_batch(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """DTW with |a_i - b_j| cost and steps (1,0), (0,1), (1,1); divided by N_POINTS."""
    n = a.shape[1]
    cost = np.abs(a.T[:, None, :] - b.T[None, :, :])  # (n, n, pairs), each cell contiguous
    D = np.full((n + 1, n + 1, a.shape[0]), np.inf)
    D[0, 0] = 0.0
    for i in range(1, n + 1):
        for j in range(1, n + 1):
            D[i, j] = cost[i - 1, j - 1] + np.minimum(np.minimum(D[i - 1, j], D[i, j - 1]), D[i - 1, j - 1])
    return D[n, n] / n


def pair_matrix(x: np.ndarray, chunk: int = 20000) -> np.ndarray:
    """Symmetric matrix of DTW distances between all rows of x."""
    n = len(x)
    out = np.zeros((n, n), dtype=np.float32)
    iu, ju = np.triu_indices(n, k=1)
    for s in range(0, len(iu), chunk):
        i, j = iu[s : s + chunk], ju[s : s + chunk]
        d = dtw_batch(x[i], x[j])
        out[i, j] = d
        out[j, i] = d
    return out


# ---------- pairs and statistics ----------

def make_pairs(start, end, far):
    """Near partner index (or -1) and far partner index lists for each whistle (slot)."""
    n = len(start)
    near = np.full(n, -1)
    fars = []
    for i in range(n):
        gap = start - end[i]
        later = np.where(gap >= NEAR[0])[0]
        if len(later):
            j = later[np.argmin(start[later])]
            if gap[j] <= NEAR[1]:
                near[i] = j
        fars.append(np.where((gap >= far[0]) & (gap <= far[1]))[0])
    return near, fars


def choose_pairs(near, fars, rng):
    """Whistles with both partners, each one's near partner and one far partner drawn at random."""
    valid = np.array([i for i in range(len(near)) if near[i] >= 0 and len(fars[i])], dtype=int)
    far_one = np.array([rng.choice(fars[i]) for i in valid], dtype=int)
    return valid, near[valid], far_one


def file_stat(dist, pairs, perm=None):
    """Median over whistles of near minus far distance; also the per-whistle arrays.

    perm[i] is the index of the shape placed at time slot i (identity when None).
    """
    valid, near_j, far_j = pairs
    if len(valid) == 0:
        return np.nan, np.array([]), np.array([])
    p = np.arange(dist.shape[0]) if perm is None else perm
    dn = dist[p[valid], p[near_j]].astype(float)
    df = dist[p[valid], p[far_j]].astype(float)
    return float(np.median(dn - df)), dn, df


def allowed_shifts(start, min_offset):
    """Shifts k that move every shape at least min_offset s on the circular timeline."""
    n = len(start)
    if n < 2:
        return []
    L = start[-1] - start[0] + (start[-1] - start[0]) / (n - 1)
    ok = []
    for k in range(1, n):
        d = (start[(np.arange(n) + k) % n] - start) % L
        if np.min(np.minimum(d, L - d)) >= min_offset:
            ok.append(k)
    return ok


def analyse_file(f, far, min_offset, rng):
    dist_shape = f["shape"]
    near, fars = make_pairs(f["start"], f["end"], far)
    pairs = choose_pairs(near, fars, rng)
    obs, dn, df = file_stat(dist_shape, pairs)
    _, dn_abs, df_abs = file_stat(f["abs"], pairs)
    valid = pairs[0]
    all_far = np.concatenate([dist_shape[i, fars[i]] for i in valid] or [np.array([])])
    thr = np.percentile(all_far, 5) if len(all_far) else np.nan
    repeats = int(np.sum(dn < thr)) if len(dn) else 0
    # Failed first version, kept for the record: far = mean over every candidate.
    # Distances are right-skewed, so a single near draw minus a mean is biased negative.
    mean_far = np.array([dist_shape[i, fars[i]].mean() for i in valid])
    stat_mean = float(np.median(dn - mean_far)) if len(dn) else np.nan
    # Sensitivity: far = median over every candidate (no random draw).
    med_far = np.array([np.median(dist_shape[i, fars[i]]) for i in valid])
    stat_med = float(np.median(dn - med_far)) if len(dn) else np.nan
    ks = allowed_shifts(f["start"], min_offset)
    null = np.full(N_SHIFTS, np.nan)
    if ks:
        n = len(near)
        for s, k in enumerate(rng.choice(ks, size=N_SHIFTS, replace=True)):
            null[s] = file_stat(dist_shape, pairs, perm=(np.arange(n) + k) % n)[0]
    return dict(
        stat=obs, stat_mean=stat_mean, stat_med=stat_med, n_pairs=len(dn), n_near=int(np.sum(near >= 0)), n_far=int(sum(len(x) for x in fars)),
        near_med=np.median(dn) if len(dn) else np.nan, far_med=np.median(df) if len(df) else np.nan,
        near_abs=np.median(dn_abs) if len(dn_abs) else np.nan, far_abs=np.median(df_abs) if len(df_abs) else np.nan,
        repeats=repeats, n_shifts=len(ks), null=null,
        pct=float(np.mean(null[~np.isnan(null)] <= obs)) if ks and not np.isnan(obs) else np.nan,
    )


def pooled(results, rng):
    stats = np.array([r["stat"] for r in results if not np.isnan(r["stat"])])
    if len(stats) == 0:
        return None
    boot = np.median(rng.choice(stats, size=(N_BOOT, len(stats)), replace=True), axis=1)
    with_null = [r for r in results if not np.isnan(r["stat"]) and r["n_shifts"]]
    pct = np.nan
    if with_null:
        null = np.median(np.array([r["null"] for r in with_null]), axis=0)
        obs = np.median([r["stat"] for r in with_null])
        pct = float(np.mean(null <= obs))
    return dict(
        n=len(stats), closer=int(np.sum(stats < 0)), median=float(np.median(stats)),
        lo=float(np.percentile(boot, 2.5)), hi=float(np.percentile(boot, 97.5)), pct=pct, n_null=len(with_null),
        pairs=sum(r["n_pairs"] for r in results), repeats=sum(r["repeats"] for r in results),
        med_version=float(np.median([r["stat_med"] for r in results if not np.isnan(r["stat_med"])])),
        med_closer=int(sum(r["stat_med"] < 0 for r in results if not np.isnan(r["stat_med"]))),
        mean_version=float(np.median([r["stat_mean"] for r in results if not np.isnan(r["stat_mean"])])),
        mean_closer=int(sum(r["stat_mean"] < 0 for r in results if not np.isnan(r["stat_mean"]))),
    )


def lag_profile(f, bins):
    """Median shape distance to every later whistle, by end-to-start gap bin."""
    gap = f["start"][None, :] - f["end"][:, None]
    out = []
    for lo, hi in bins:
        m = (gap >= lo) & (gap < hi)
        out.append(float(np.median(f["shape"][m])) if m.any() else np.nan)
    return out


# ---------- main ----------

def fmt(x, p=3):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{p}f}"


def run_setting(label, files, keep, far, min_offset, seed):
    rng = np.random.default_rng(seed)
    print(f"\n### {label}")
    for species, split in [(g[0], g[1]) for g in GROUPS]:
        group = [f for f in files if f["species"] == species and f["split"] == split]
        sel = [f for f in group if keep(f)]
        print(f"\n{species} {split}: {len(sel)} of {len(group)} files qualify")
        if not sel:
            continue
        print("| File | Whistles | Span (min) | Paired whistles | Near median | Far median | File median (near - far) | Near closer | Candidate repeats | Allowed shifts | Shift-null percentile |")
        print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |")
        res = []
        for f in sel:
            r = analyse_file(f, far, min_offset, rng)
            res.append(r)
            closer = "-" if np.isnan(r["stat"]) else ("yes" if r["stat"] < 0 else "no")
            print(f"| {f['name']} | {f['n']} | {f['span'] / 60:.1f} | {r['n_pairs']} | {fmt(r['near_med'])} | {fmt(r['far_med'])} "
                  f"| {fmt(r['stat'])} | {closer} | {r['repeats']} | {r['n_shifts']} | {fmt(r['pct'], 2)} |")
        p = pooled(res, rng)
        if p is None:
            print("no file has both near and far pairs")
            continue
        print(f"pooled: near closer in {p['closer']} of {p['n']} files; median of file medians {p['median']:.3f} "
              f"(bootstrap 95% {p['lo']:.3f} to {p['hi']:.3f}); pooled shift-null percentile {fmt(p['pct'], 3)} "
              f"over {p['n_null']} files with allowed shifts; paired whistles {p['pairs']}; candidate repeats {p['repeats']} "
              f"({100 * p['repeats'] / max(p['pairs'], 1):.1f}% of near pairs, 5% expected if near = far)")
        abs_near = np.median([r["near_abs"] for r in res if not np.isnan(r["near_abs"])] or [np.nan])
        abs_far = np.median([r["far_abs"] for r in res if not np.isnan(r["far_abs"])] or [np.nan])
        print(f"sensitivity (far = median over all candidates, no random draw): near closer in {p['med_closer']} of {p['n']} files, "
              f"median of file medians {p['med_version']:.3f}")
        print(f"failed first version (far = mean over all candidates, biased): near closer in {p['mean_closer']} of {p['n']} files, "
              f"median of file medians {p['mean_version']:.3f}")
        print(f"absolute-pitch distance, median of file medians: near {fmt(abs_near)} vs far {fmt(abs_far)}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path, help="S02 folder written by fetch_dclde.py")
    ap.add_argument("--cache", type=Path, help="optional folder outside the repository for the distance matrices")
    a = ap.parse_args(argv)

    files = []
    for species, split, folders in GROUPS:
        for folder in folders:
            for path in sorted((a.root / folder).glob("*.ann")):
                start, end, logd, logf = load_file(path)
                files.append(dict(species=species, split=split, name=path.stem, start=start, end=end, logd=logd, logf=logf,
                                  n=len(start), span=float(end.max() - start.min()) if len(start) else 0.0))
    if not files:
        print(f"no .ann files under {a.root}", file=sys.stderr)
        return 1

    print("## Files: whistles of at least 50 ms and time span (first start to last end)")
    print("| Species | Split | File | Whistles | Span (min) | Meets plan rule (>= 50 whistles, >= 10 min) |")
    print("| --- | --- | --- | ---: | ---: | --- |")
    for f in files:
        ok = "yes" if f["n"] >= MIN_WHISTLES and f["span"] >= MIN_SPAN else "no"
        print(f"| {f['species']} | {f['split']} | {f['name']} | {f['n']} | {f['span'] / 60:.2f} | {ok} |")

    work = [f for f in files if f["n"] >= MIN_WHISTLES]
    for f in work:
        centred = f["logf"] - f["logf"].mean(axis=1, keepdims=True)
        cached = a.cache / f"{f['split']}-{f['species']}-{f['name']}.npz" if a.cache else None
        if cached and cached.exists():
            with np.load(cached) as z:
                f["dtw_shape"], f["dtw_abs"] = z["shape"], z["abs"]
        else:
            f["dtw_shape"] = pair_matrix(centred)
            f["dtw_abs"] = pair_matrix(f["logf"])
            if cached:
                cached.parent.mkdir(parents=True, exist_ok=True)
                np.savez(cached, shape=f["dtw_shape"], abs=f["dtw_abs"])
        f["dlogd"] = np.abs(f["logd"][:, None] - f["logd"][None, :]).astype(np.float32)

    dev = [f for f in work if f["species"] == "bottlenose" and f["split"] == "development"]
    iu = [np.triu_indices(f["n"], k=1) for f in dev]
    shape_all = np.concatenate([f["dtw_shape"][i] for f, i in zip(dev, iu)])
    dur_all = np.concatenate([f["dlogd"][i] for f, i in zip(dev, iu)])
    weight = float(f"{np.median(shape_all) / np.median(dur_all):.2g}")
    print(f"\nDuration weight W fixed on development bottlenose ({len(dev)} files, {len(shape_all)} pairs): "
          f"median shape DTW {np.median(shape_all):.4f} / median |log duration ratio| {np.median(dur_all):.4f} = W {weight}")
    for f in work:
        f["shape"] = f["dtw_shape"] + weight * f["dlogd"]
        f["abs"] = f["dtw_abs"] + weight * f["dlogd"]

    run_setting("Planned analysis (>= 50 whistles, >= 10 min span, far 60-300 s, shifts >= 60 s)",
                work, lambda f: f["span"] >= MIN_SPAN, FAR, 60.0, SEED)
    run_setting("DEVIATION A: span rule dropped (>= 50 whistles), far 60-300 s, shifts >= 60 s",
                work, lambda f: True, FAR, 60.0, SEED + 1)
    run_setting("DEVIATION B: span rule dropped (>= 50 whistles), far 30-120 s, shifts >= 30 s",
                work, lambda f: True, (30.0, 120.0), 30.0, SEED + 2)

    bins = [(0.1, 10), (10, 30), (30, 60), (60, 120), (120, 300)]
    print("\n### Exploratory lag profile: median over files of the median distance to later whistles, by end-to-start gap (s)")
    print("| Species | Split | Files | " + " | ".join(f"{lo:g}-{hi:g}" for lo, hi in bins) + " |")
    print("| --- | --- | ---: | " + " | ".join("---:" for _ in bins) + " |")
    for species, split, _ in GROUPS:
        prof = np.array([lag_profile(f, bins) for f in work if f["species"] == species and f["split"] == split])
        if len(prof):
            meds = [np.nanmedian(prof[:, b]) if np.any(~np.isnan(prof[:, b])) else np.nan for b in range(len(bins))]
            print(f"| {species} | {split} | {len(prof)} | " + " | ".join(fmt(m) for m in meds) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
