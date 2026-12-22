"""H7 (T03): is a non-signature type a copy of one dolphin's signature? (plan: h7-copies-plan.md)

Needs numpy and pandas. Deterministic: every random draw uses a fixed seed.

    python3 -I experiments/h7_copies.py "$D/S01/classification-unbalanced"

Reads `labels.csv` and `f0.csv` written by openwhistle_export.py from the
OpenWhistle unbalanced classification task (S01). Steps, as the plan says:

1. Contour: frames with f0 confidence >= T, f0 in semitones (12 log2 Hz),
   linearly interpolated between kept frames and resampled to 32 points from
   the first to the last kept frame. Fewer than 8 kept frames abstain.
   T in {0.1, 0.3, 0.5} is chosen on train only: the best session-grouped
   1-nearest-neighbour accuracy among the seven signature types (a whistle's
   neighbour must come from another session).
2. Distance: DTW with a Sakoe-Chiba band of 3 points; the path is the one with
   the smallest summed |semitone difference|, and the distance is that sum
   divided by the number of cells on the path (mean along the path).
   Secondary: the same after removing each contour's own mean (shape only).
3. For each non-signature type N, S* = the signature type with the smallest
   median train distance to N (all train N x train S pairs).
4. Held-out = validation + test pooled. d_NS (all N x S* pairs), d_within
   (S* x S* pairs from different sessions), d_between (S* x other signature
   pairs). Copy index = (d_between - d_NS) / (d_between - d_within), with a
   95% interval from 2,000 bootstrap draws of held-out sessions.
5. A 1-nearest-neighbour classifier over train signature whistles assigns each
   held-out N whistle; the share assigned to S* is reported.
6. Verdict rules from the plan; timing secondary (onsets within 10 s against
   1,000 circular time shifts within each session).

Choices the plan left open, fixed before held-out data were scored, are listed
in OPEN_CHOICES and printed.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

THRESHOLDS = (0.1, 0.3, 0.5)
N_POINTS = 32
MIN_FRAMES = 8
BAND = 3
N_BOOT = 2000
N_SHIFTS = 1000
TIMING_WINDOW = 10.0
SEED = 20261221
BATCH = 20000
NSW = ("NSW_1", "NSW_2", "NSW_3")

EXPECTED_SHA = {
    "labels.csv": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "f0.csv": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
}

OPEN_CHOICES = [
    "f0_ok / f0_bad_reason is ignored; only the plan's 8-frame rule abstains (frames with f0_hz <= 0 are also dropped).",
    "Semitones are 12*log2(Hz) with no reference shift (absolute pitch kept); filling is linear in semitones over time.",
    "The 32 points span the first to the last kept frame; frames outside that span are not extrapolated.",
    "DTW distance = summed cost of the minimum-sum path / its number of cells (diagonal preferred on ties).",
    "Threshold accuracy is plain (not balanced) 1-NN accuracy over non-abstaining train signature whistles; ties go to the lowest threshold.",
    "S* uses all train N x train S pairs; d_NS and d_between use all held-out pairs, d_within only pairs from different sessions, as the plan words it.",
    "No pair sampling: every pair is computed (the largest set, train signatures, is 14.2 million pairs).",
    "Session bootstrap: held-out sessions drawn with replacement; a pair's weight is the product of its two sessions' counts; same-session S* pairs stay excluded from d_within; draws with no N or no cross-session S* pair are dropped and counted.",
    "If d_between <= d_within the copy index is undefined and N counts as inconclusive.",
    "Shape-only secondary: same threshold, S* re-chosen on train with the shape distance; it does not enter the verdict.",
    "Timing: all labelled held-out N whistles (no contour needed) against all S* whistles of the same session, |onset difference| <= 10 s; N onsets shifted circularly by a uniform offset within each session's recording_duration. Printed for every N; exploratory where N is not supported.",
    "Sensitivity (labelled, not in the verdict): d_NS and d_between from different-session pairs only; leave-one-session-out range of the copy index.",
]


# ---------- data ----------

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load(folder: Path):
    labels = pd.read_csv(folder / "labels.csv")
    labels = labels.sort_values(["split", "index"], kind="stable").reset_index(drop=True)
    labels["heldout"] = labels["split"].isin(["validation", "test"])
    labels["signature"] = labels["label_name"].str.startswith("SW_")
    f0 = pd.read_csv(folder / "f0.csv", dtype={"split": str, "index": np.int64, "frame": np.int64})
    f0 = f0.sort_values(["split", "index", "frame"], kind="stable")
    key = list(zip(f0["split"].to_numpy(), f0["index"].to_numpy()))
    bounds = {}
    start = 0
    for k in range(1, len(key) + 1):
        if k == len(key) or key[k] != key[start]:
            bounds[key[start]] = (start, k)
            start = k
    t, hz, conf = (f0[c].to_numpy(float) for c in ("f0_time", "f0_hz", "f0_conf"))
    tracks = []
    for s, i in zip(labels["split"], labels["index"]):
        a, b = bounds.get((s, i), (0, 0))
        tracks.append((t[a:b], hz[a:b], conf[a:b]))
    return labels, tracks


def contour(track, thr):
    t, hz, conf = track
    keep = (conf >= thr) & (hz > 0)
    if keep.sum() < MIN_FRAMES:
        return None
    tk = t[keep]
    st = 12.0 * np.log2(hz[keep])
    grid = np.linspace(tk[0], tk[-1], N_POINTS)
    return np.interp(grid, tk, st)


def contours(tracks, thr):
    X = np.full((len(tracks), N_POINTS), np.nan)
    for k, tr in enumerate(tracks):
        c = contour(tr, thr)
        if c is not None:
            X[k] = c
    return X, ~np.isnan(X[:, 0])


# ---------- distance ----------

def dtw_band(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Banded DTW for row pairs (a[k], b[k]): min-sum path cost / path length."""
    P, n = a.shape
    A = np.ascontiguousarray(a.T)
    B = np.ascontiguousarray(b.T)
    inf = np.full(P, np.inf)
    zero = np.zeros(P)
    prevD = [inf] * (n + 1)
    prevD[0] = zero
    prevL = [zero] * (n + 1)
    for i in range(1, n + 1):
        curD = [inf] * (n + 1)
        curL = [zero] * (n + 1)
        for j in range(max(1, i - BAND), min(n, i + BAND) + 1):
            best, L = prevD[j - 1], prevL[j - 1]  # diagonal first, so it wins ties
            m = prevD[j] < best
            best, L = np.where(m, prevD[j], best), np.where(m, prevL[j], L)
            m = curD[j - 1] < best
            best, L = np.where(m, curD[j - 1], best), np.where(m, curL[j - 1], L)
            curD[j] = np.abs(A[i - 1] - B[j - 1]) + best
            curL[j] = L + 1.0
        prevD, prevL = curD, curL
    return prevD[n] / prevL[n]


def cross_matrix(XA, XB):
    ia, ib = np.meshgrid(np.arange(len(XA)), np.arange(len(XB)), indexing="ij")
    ia, ib = ia.ravel(), ib.ravel()
    out = np.empty(len(ia))
    for s in range(0, len(ia), BATCH):
        out[s : s + BATCH] = dtw_band(XA[ia[s : s + BATCH]], XB[ib[s : s + BATCH]])
    return out.reshape(len(XA), len(XB))


def self_matrix(X):
    n = len(X)
    iu, ju = np.triu_indices(n, k=1)
    out = np.zeros((n, n))
    for s in range(0, len(iu), BATCH):
        i, j = iu[s : s + BATCH], ju[s : s + BATCH]
        d = dtw_band(X[i], X[j])
        out[i, j] = d
        out[j, i] = d
    return out


def shape(X):
    return X - X.mean(axis=1, keepdims=True)


# ---------- statistics ----------

class WMedian:
    """Median of a pair set under session-count weights, equal to np.median when all counts are 1."""

    def __init__(self, d, si, sj):
        o = np.argsort(d, kind="stable")
        self.d, self.si, self.sj = d[o], si[o], sj[o]

    def __call__(self, c):
        if len(self.d) == 0:
            return np.nan
        cum = np.cumsum(c[self.si] * c[self.sj])
        W = cum[-1]
        if W == 0:
            return np.nan
        lo = self.d[np.searchsorted(cum, (W - 1) // 2, side="right")]
        hi = self.d[np.searchsorted(cum, W // 2, side="right")]
        return 0.5 * (lo + hi)


def pair_sets(D, sess, lab, n_type, s_type, sig_types, cross_only=False):
    """Pair distances and session ids for d_NS, d_within and d_between in held-out matrix D."""
    N = np.where(lab == n_type)[0]
    S = np.where(lab == s_type)[0]
    O = np.where(np.isin(lab, [t for t in sig_types if t != s_type]))[0]

    def block(A, B, triangle=False, diff_session=False):
        ia, ib = np.meshgrid(A, B, indexing="ij")
        ia, ib = ia.ravel(), ib.ravel()
        m = np.ones(len(ia), bool)
        if triangle:
            m &= ia < ib
        if diff_session:
            m &= sess[ia] != sess[ib]
        ia, ib = ia[m], ib[m]
        return WMedian(D[ia, ib], sess[ia], sess[ib])

    return (block(N, S, diff_session=cross_only), block(S, S, triangle=True, diff_session=True),
            block(S, O, diff_session=cross_only))


def copy_index(sets, c):
    ns, wi, be = (f(c) for f in sets)
    ci = (be - ns) / (be - wi) if be - wi > 0 else np.nan
    return ns, wi, be, ci


def boot_draws(n_sessions):
    rng = np.random.default_rng(SEED)
    return [np.bincount(rng.integers(0, n_sessions, n_sessions), minlength=n_sessions) for _ in range(N_BOOT)]


def nn_accuracy_grouped(M, lab, sess):
    M = M.copy()
    M[sess[:, None] == sess[None, :]] = np.inf
    nn = np.argmin(M, axis=1)
    pred = lab[nn]
    acc = float(np.mean(pred == lab))
    bal = float(np.mean([np.mean(pred[lab == t] == t) for t in np.unique(lab)]))
    return acc, bal


def verdict(ci, lo, share):
    if np.isnan(ci):
        return "inconclusive"
    if ci >= 0.5 and lo > 0.2 and share >= 0.5:
        return "supported"
    if ci <= 0.1:
        return "refuted"
    return "inconclusive"


def timing(labels, n_type, s_type, rng):
    """Share of held-out N whistles with an S* onset within 10 s, and a circular-shift null."""
    h = labels[labels["heldout"]]
    sessions = []
    for name, g in h.groupby("name", sort=True):
        n_on = g.loc[g["label_name"] == n_type, "onset"].to_numpy(float)
        if len(n_on) == 0:
            continue
        s_on = np.sort(g.loc[g["label_name"] == s_type, "onset"].to_numpy(float))
        sessions.append((n_on, s_on, float(g["recording_duration"].iloc[0])))

    def hits(n_on, s_on):
        if len(s_on) == 0:
            return np.zeros(len(n_on), bool)
        k = np.searchsorted(s_on, n_on)
        near = np.full(len(n_on), np.inf)
        for kk in (k - 1, k):
            ok = (kk >= 0) & (kk < len(s_on))
            near[ok] = np.minimum(near[ok], np.abs(s_on[kk[ok]] - n_on[ok]))
        return near <= TIMING_WINDOW

    total = sum(len(s[0]) for s in sessions)
    obs = sum(hits(n, s).sum() for n, s, _ in sessions) / total
    null = np.empty(N_SHIFTS)
    for r in range(N_SHIFTS):
        k = 0
        for n_on, s_on, dur in sessions:
            k += hits((n_on + rng.uniform(0, dur)) % dur, s_on).sum()
        null[r] = k / total
    return total, len(sessions), obs, float(np.median(null)), float(np.mean(null >= obs))


# ---------- main ----------

def fmt(x, p=3):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{p}f}"


def heldout_analysis(title, Xh, ok_h, lab_h, sess_h, sig_types, s_star, boot, nn_share, labels_out):
    """Copy index table for one distance; returns {N: (ci, lo, hi)}."""
    print(f"\n### {title}")
    Xk, lk, sk = Xh[ok_h], lab_h[ok_h], sess_h[ok_h]
    D = (self_matrix(Xk))
    out = {}
    print("| N | S* | d_NS | d_within | d_between | copy index | 95% session bootstrap | draws used | 1-NN share to S* |")
    print("| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |")
    sens = {}
    for n_type in NSW:
        sets = pair_sets(D, sk, lk, n_type, s_star[n_type], sig_types)
        ns, wi, be, ci = copy_index(sets, np.ones(sk.max() + 1, np.int64))
        vals = np.array([copy_index(sets, c)[3] for c in boot])
        good = vals[~np.isnan(vals)]
        lo, hi = (np.percentile(good, [2.5, 97.5]) if len(good) else (np.nan, np.nan))
        out[n_type] = (ci, float(lo), float(hi), ns, wi, be)
        print(f"| {n_type} | {s_star[n_type]} | {fmt(ns)} | {fmt(wi)} | {fmt(be)} | {fmt(ci)} | {fmt(lo)} to {fmt(hi)} | {len(good)} of {N_BOOT} | {fmt(nn_share[n_type])} |")
        # Sensitivity: different-session pairs only; leave one session out.
        cross = pair_sets(D, sk, lk, n_type, s_star[n_type], sig_types, cross_only=True)
        _, _, _, ci_x = copy_index(cross, np.ones(sk.max() + 1, np.int64))
        n_sess = np.unique(sk[lk == n_type])
        loso = []
        for s in n_sess:
            c = np.ones(sk.max() + 1, np.int64)
            c[s] = 0
            loso.append((copy_index(sets, c)[3], s))
        loso = [x for x in loso if not np.isnan(x[0])]
        sens[n_type] = (ci_x, len(n_sess), min(loso) if loso else None, max(loso) if loso else None)
    print("\nSensitivity (not in the verdict): different-session pairs only, and leave-one-session-out over the sessions holding held-out N whistles")
    print("| N | copy index, cross-session pairs only | sessions with N | LOSO min (session dropped) | LOSO max (session dropped) |")
    print("| --- | ---: | ---: | --- | --- |")
    for n_type, (ci_x, ns_, mn, mx) in sens.items():
        f = lambda x: "-" if x is None else f"{x[0]:.3f} ({labels_out[x[1]]})"
        print(f"| {n_type} | {fmt(ci_x)} | {ns_} | {f(mn)} | {f(mx)} |")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("data", type=Path, help="folder with labels.csv and f0.csv (OpenWhistle unbalanced)")
    args = ap.parse_args()
    t0 = time.time()

    print("# H7 (T03): copies")
    for f, want in EXPECTED_SHA.items():
        got = sha256(args.data / f)
        print(f"{f} sha256 {got} {'(matches the plan)' if got == want else '(DIFFERS from the expected revision)'}")
    print("\nChoices the plan left open (fixed before held-out data were scored):")
    for k, c in enumerate(OPEN_CHOICES, 1):
        print(f"{k}. {c}")

    labels, tracks = load(args.data)
    lab = labels["label_name"].to_numpy()
    sig_types = sorted(t for t in labels["label_name"].unique() if t.startswith("SW_"))
    held = labels["heldout"].to_numpy()
    sig = labels["signature"].to_numpy()
    sess_names = np.array(sorted(labels["name"].unique()))
    sess = np.searchsorted(sess_names, labels["name"].to_numpy())
    overlap = set(labels.loc[~labels["heldout"], "name"]) & set(labels.loc[labels["heldout"], "name"])
    print(f"\nWhistles {len(labels)}; sessions train {labels.loc[~labels['heldout'], 'name'].nunique()}, "
          f"held-out {labels.loc[labels['heldout'], 'name'].nunique()}; sessions in both: {len(overlap)}")

    # 1. threshold on train signatures
    print("\n## Threshold chosen on train (session-grouped 1-NN among signature types)")
    print("| Threshold | Train signature whistles kept | Abstained | 1-NN accuracy | balanced accuracy |")
    print("| ---: | ---: | ---: | ---: | ---: |")
    best = None
    for thr in THRESHOLDS:
        X, ok = contours(tracks, thr)
        m = ~held & sig & ok
        acc, bal = nn_accuracy_grouped(self_matrix(X[m]), lab[m], sess[m])
        print(f"| {thr} | {m.sum()} | {(~held & sig & ~ok).sum()} | {acc:.4f} | {bal:.4f} |")
        if best is None or acc > best[1]:
            best = (thr, acc)
    thr = best[0]
    print(f"Chosen threshold: {thr}  ({time.time() - t0:.0f} s)")

    X, ok = contours(tracks, thr)
    print("\n## Counts at the chosen threshold")
    print("| Type | Train | Train abstained | Held-out | Held-out abstained | Held-out sessions |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for t in sorted(labels["label_name"].unique()):
        m = lab == t
        print(f"| {t} | {(m & ~held).sum()} | {(m & ~held & ~ok).sum()} | {(m & held).sum()} | {(m & held & ~ok).sum()} | {labels.loc[m & held, 'name'].nunique()} |")
    bad = ~labels["f0_ok"].to_numpy(bool)
    print(f"f0_ok False: {bad.sum()} whistles, {(bad & ok).sum()} of them pass the 8-frame rule and are kept")

    # 3. S* on train
    tr_sig = ~held & sig & ok
    tr_n = ~held & np.isin(lab, NSW) & ok

    def choose_s_star(Xd, title):
        M = cross_matrix(Xd[tr_n], Xd[tr_sig])
        ln, ls = lab[tr_n], lab[tr_sig]
        print(f"\n## {title}: median train distance from each N to each signature type (semitones)")
        print("| N | " + " | ".join(sig_types) + " | S* |")
        print("| --- | " + " | ".join("---:" for _ in sig_types) + " | --- |")
        s_star = {}
        for n_type in NSW:
            meds = [float(np.median(M[ln == n_type][:, ls == s])) for s in sig_types]
            s_star[n_type] = sig_types[int(np.argmin(meds))]
            print(f"| {n_type} | " + " | ".join(f"{v:.3f}" for v in meds) + f" | {s_star[n_type]} |")
        return s_star

    def nn_shares(Xd, s_star, title):
        h_n = held & np.isin(lab, NSW) & ok
        M = cross_matrix(Xd[h_n], Xd[tr_sig])
        pred = lab[tr_sig][np.argmin(M, axis=1)]
        ln = lab[h_n]
        print(f"\n## {title}: 1-NN assignment of held-out N whistles to train signature types")
        print("| N | whistles | " + " | ".join(sig_types) + " |")
        print("| --- | ---: | " + " | ".join("---:" for _ in sig_types) + " |")
        shares = {}
        for n_type in NSW:
            p = pred[ln == n_type]
            shares[n_type] = float(np.mean(p == s_star[n_type])) if len(p) else np.nan
            print(f"| {n_type} | {len(p)} | " + " | ".join(f"{np.mean(p == s):.2f}" for s in sig_types) + " |")
        return shares

    s_star = choose_s_star(X, "Primary (absolute pitch)")
    print(f"({time.time() - t0:.0f} s)")
    shares = nn_shares(X, s_star, "Primary")

    # Context: does the train 1-NN classifier recognise held-out signature whistles?
    h_sig = held & sig & ok
    pred = lab[tr_sig][np.argmin(cross_matrix(X[h_sig], X[tr_sig]), axis=1)]
    print(f"Context: the same classifier labels held-out signature whistles correctly in {np.mean(pred == lab[h_sig]):.3f} of {h_sig.sum()} "
          f"(balanced {np.mean([np.mean(pred[lab[h_sig] == t] == t) for t in sig_types]):.3f})  ({time.time() - t0:.0f} s)")
    print("Per signature type, share of its held-out whistles assigned to it: " + ", ".join(
        f"{t} {np.mean(pred[lab[h_sig] == t] == t):.2f}" for t in sig_types))

    hmask = held & (sig | np.isin(lab, NSW))
    boot_sessions = np.unique(sess[hmask])
    print(f"\nBootstrap: {N_BOOT} draws over {len(boot_sessions)} held-out sessions, seed {SEED}")
    draws = boot_draws(len(boot_sessions))
    boot = []
    for c in draws:  # map draws over held-out sessions onto the global session index
        full = np.zeros(len(sess_names), np.int64)
        full[boot_sessions] = c
        boot.append(full)

    res = heldout_analysis("Held-out copy index, primary (absolute pitch)", X[hmask], ok[hmask], lab[hmask], sess[hmask],
                           sig_types, s_star, boot, shares, sess_names)
    print(f"({time.time() - t0:.0f} s)")

    # Shape-only secondary
    Xs = shape(np.nan_to_num(X))
    Xs[~ok] = np.nan
    s_star_s = choose_s_star(Xs, "Secondary (shape only, mean removed)")
    shares_s = nn_shares(Xs, s_star_s, "Secondary (shape only)")
    res_s = heldout_analysis("Held-out copy index, secondary (shape only)", Xs[hmask], ok[hmask], lab[hmask], sess[hmask],
                             sig_types, s_star_s, boot, shares_s, sess_names)
    print("Shape-only rule check (not part of the verdict): " + "; ".join(
        f"{n}: {verdict(res_s[n][0], res_s[n][1], shares_s[n])}" for n in NSW))
    print(f"({time.time() - t0:.0f} s)")

    # Verdict
    verdicts = {n: verdict(res[n][0], res[n][1], shares[n]) for n in NSW}

    # Timing secondary
    rng = np.random.default_rng(SEED + 1)
    print("\n## Timing secondary: held-out N whistles with an S* onset within 10 s, against 1,000 circular shifts")
    print("| N | S* | status | N whistles | sessions | observed share | null median | share of null >= observed |")
    print("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for n_type in NSW:
        tot, ns_, obs, med, p = timing(labels, n_type, s_star[n_type], rng)
        status = "planned" if verdicts[n_type] == "supported" else "exploratory (N not supported)"
        print(f"| {n_type} | {s_star[n_type]} | {status} | {tot} | {ns_} | {obs:.3f} | {med:.3f} | {p:.3f} |")

    print()
    for n_type in NSW:
        ci, lo, hi = res[n_type][:3]
        print(f"{n_type} -> {s_star[n_type]}: copy index {fmt(ci)} ({fmt(lo)} to {fmt(hi)}), 1-NN share {fmt(shares[n_type], 2)}: {verdicts[n_type]}")
    v = list(verdicts.values())
    overall = "supported" if "supported" in v else ("refuted" if all(x == "refuted" for x in v) else "inconclusive")
    print(f"Runtime {time.time() - t0:.0f} s")
    print(f"plan verdict: {overall}")
    for n_type in NSW:
        print(f"plan verdict {n_type}: {verdicts[n_type]}")


if __name__ == "__main__":
    main()
