"""H3o: bout repetition replicated on OpenWhistle (plan: h3o-bout-repetition-openwhistle-plan.md)

Needs numpy and pandas. Deterministic: every random draw uses a fixed seed.

    python3 -I experiments/h3o_bout_repetition_openwhistle.py "$D/S01/classification-unbalanced"

Reads `labels.csv` and `f0.csv` written by openwhistle_export.py (OpenWhistle
unbalanced classification task, S01) and scores the published test split only.

1. Contour: f0 frames with confidence >= 0.1, linearly filled in natural-log
   frequency, 30 points over the whistle. Abstain under 50 ms or with fewer
   than 5 kept frames.
2. Distance: DTW between pitch-free contours (each minus its own mean) plus
   0.15 times the absolute log duration ratio. `dtw_batch` and
   `allowed_shifts` are imported unchanged from round one
   (h3_bout_repetition.py); the weight 0.15 is round one's, fixed on DCLDE
   development, not refitted here.
3. Near partner: the next labelled whistle starting 0.1 to 10 s after the
   whistle ends. Far partners: labelled whistles starting 60 to 300 s after
   it ends; the far distance is their mean. (B) uses the same rules among
   whistles of the same signature type only.
4. Per session: median over whistles of near minus far. A session qualifies
   with >= 10 whistles that have both partners and >= 10 min between its first
   and last labelled onset.
5. Pooled: median of session medians, 10,000-draw session bootstrap, and a
   1,000-draw circular shift null (contours against times, >= 60 s; B within
   each type's own sequence).

Choices the plan left open, fixed before any near-versus-far number was
computed, are in OPEN_CHOICES and printed. Sensitivity versions are labelled
and never enter the verdict.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h3_bout_repetition import allowed_shifts, dtw_batch  # noqa: E402  (round one, unchanged)

CONF = 0.1
N_POINTS = 30
MIN_DUR = 0.05
MIN_FRAMES = 5
W_DUR = 0.15
NEAR = (0.1, 10.0)
FAR = (60.0, 300.0)
MIN_PAIRED = 10
MIN_SPAN = 600.0
MIN_SHIFT = 60.0
N_SHIFTS = 1000
N_BOOT = 10000
SEED = 20261222

EXPECTED_SHA = {
    "labels.csv": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "f0.csv": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
}

OPEN_CHOICES = [
    "Frames kept: f0_conf >= 0.1 and f0_hz > 0; f0_ok / f0_bad_reason ignored. The 30 points span the first to the last kept frame (as in H7); filling is linear in ln Hz over time.",
    "Whistle duration for the 50 ms rule and the log duration ratio is the label's offset - onset (clips are cut exactly to the whistle).",
    "DTW is round one's dtw_batch unchanged: no band, |difference| cost, steps (1,0), (0,1), (1,1), summed cost / 30.",
    "Abstaining whistles are dropped before pairing, as round one dropped short contours: 'next labelled whistle' means the next non-abstaining one.",
    "Gaps are measured from the whistle's offset to the partner's onset; a partner must start at least 0.1 s after the offset, so overlapping whistles are never partners. Near = earliest such onset, kept only if within 10 s.",
    "(B) uses signature types only (label_name starting SW_); NSW_* whistles are left out of B entirely. Sessions stay the unit; a whistle's near and far partners must have its own label.",
    "The 10-minute span uses every labelled test onset in the session (abstaining whistles and NSW types included), the same for A and B.",
    "Near closer in a session means its median is strictly below zero.",
    "Shift null: round one's rule. Shapes are rotated by k positions against fixed slots; k is drawn uniformly from the shifts that move every shape at least 60 s on the circular timeline (span plus one mean gap). In B every type is rotated in its own sequence with its own k. A session (in B: any type with scored whistles) with no allowed shift is left out of the null and counted; the observed value compared with the null is the median over the sessions in it.",
    "Null criterion: observed < the 2.5th percentile of the pooled null (the printed percentile is the share of null draws <= observed).",
    "Bootstrap: 10,000 resamples of qualifying sessions with replacement, percentile 95% interval.",
    "Candidate repeats: near distance below the 5th percentile of all far-candidate distances of the session's scored whistles (round one's rule), pooled over qualifying sessions.",
    "Counterexamples: the two qualifying sessions with the largest positive session medians (near farther than far); if fewer than two are positive, the largest medians.",
    "Labelled sensitivity, not in the verdict: far = median over candidates, and far = one candidate drawn at random (round one's primary rule), because a mean of right-skewed distances favours 'near closer' (round one's failed first version).",
]


# ---------- data ----------

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_test(folder: Path):
    labels = pd.read_csv(folder / "labels.csv")
    labels = labels[labels["split"] == "test"].sort_values("index", kind="stable").reset_index(drop=True)
    f0 = pd.read_csv(folder / "f0.csv", usecols=["split", "index", "frame", "f0_time", "f0_hz", "f0_conf"])
    f0 = f0[f0["split"] == "test"].sort_values(["index", "frame"], kind="stable")
    groups = {i: g for i, g in f0.groupby("index", sort=True)}
    feats = np.full((len(labels), N_POINTS), np.nan)
    for k, idx in enumerate(labels["index"].to_numpy()):
        if labels.at[k, "duration"] < MIN_DUR or idx not in groups:
            continue
        g = groups[idx]
        keep = (g["f0_conf"].to_numpy() >= CONF) & (g["f0_hz"].to_numpy() > 0)
        if keep.sum() < MIN_FRAMES:
            continue
        t = g["f0_time"].to_numpy(float)[keep]
        lf = np.log(g["f0_hz"].to_numpy(float)[keep])
        feats[k] = np.interp(np.linspace(t[0], t[-1], N_POINTS), t, lf)
    labels["ok"] = ~np.isnan(feats[:, 0])
    return labels, feats


def distance_matrix(x: np.ndarray, logd: np.ndarray) -> np.ndarray:
    """Pitch-free DTW plus W_DUR * |log duration ratio| for every pair of rows."""
    n = len(x)
    c = x - x.mean(axis=1, keepdims=True)
    out = np.zeros((n, n))
    if n > 1:
        i, j = np.triu_indices(n, k=1)
        d = dtw_batch(c[i], c[j])
        out[i, j] = d
        out[j, i] = d
    return out + W_DUR * np.abs(logd[:, None] - logd[None, :])


# ---------- pairs ----------

def make_pairs(onset, offset, group):
    """Near partner (or -1) and far partner list per whistle, within the same group value."""
    n = len(onset)
    near = np.full(n, -1)
    fars = []
    for i in range(n):
        gap = onset - offset[i]
        same = group == group[i]
        later = np.where(same & (gap >= NEAR[0]))[0]
        if len(later):
            j = later[np.argmin(onset[later])]
            if gap[j] <= NEAR[1]:
                near[i] = j
        fars.append(np.where(same & (gap >= FAR[0]) & (gap <= FAR[1]))[0])
    valid = np.array([i for i in range(n) if near[i] >= 0 and len(fars[i])], dtype=int)
    return valid, near, fars


def session_stat(dist, valid, near, fars, perm, how="mean", rng=None):
    """Median over scored whistles of near minus far; perm[slot] = shape placed at that slot."""
    p = perm
    dn = dist[p[valid], p[near[valid]]]
    if how == "mean":
        df = np.array([dist[p[i], p[fars[i]]].mean() for i in valid])
    elif how == "median":
        df = np.array([np.median(dist[p[i], p[fars[i]]]) for i in valid])
    else:  # one random far candidate
        df = np.array([dist[p[i], p[rng.choice(fars[i])]] for i in valid])
    return float(np.median(dn - df)), dn, df


def rotation_options(onset, group, used_groups):
    """Per group: (slot indices in time order, allowed shifts). None if a used group has none."""
    out = {}
    for g in np.unique(group):
        slots = np.where(group == g)[0]
        slots = slots[np.argsort(onset[slots], kind="stable")]
        ks = allowed_shifts(onset[slots], MIN_SHIFT) if len(slots) > 1 else []
        if not ks and g in used_groups:
            return None
        out[g] = (slots, ks)
    return out


def draw_perm(n, options, rng):
    perm = np.arange(n)
    for slots, ks in options.values():
        if ks:
            k = ks[rng.integers(len(ks))]
            perm[slots] = slots[(np.arange(len(slots)) + k) % len(slots)]
    return perm


# ---------- analysis ----------

def analyse(sessions, label, use_type, seed):
    """Separate seeded streams, so labelled extras never move the planned numbers."""
    rng_null, rng_boot, rng_extra = (np.random.default_rng([seed, k]) for k in range(3))
    print(f"\n## ({label})")
    rows = []
    for name, s in sessions.items():
        m = s["ok"] & (s["sig"] if use_type else True)
        idx = np.where(m)[0]
        onset, offset = s["onset"][idx], s["offset"][idx]
        group = s["type"][idx] if use_type else np.zeros(len(idx), dtype=object)
        dist = s["dist"][np.ix_(idx, idx)]
        valid, near, fars = make_pairs(onset, offset, group)
        r = dict(name=name, n_lab=s["n_lab"], n_ok=int(s["ok"].sum()), n_used=len(idx), span=s["span"],
                 n_near=int(np.sum(near >= 0)), n_pair=len(valid))
        r["qual"] = r["n_pair"] >= MIN_PAIRED and s["span"] >= MIN_SPAN
        if r["qual"]:
            ident = np.arange(len(idx))
            r["stat"], dn, df = session_stat(dist, valid, near, fars, ident)
            r["near_med"], r["far_med"] = float(np.median(dn)), float(np.median(df))
            r["stat_median"] = session_stat(dist, valid, near, fars, ident, "median")[0]
            r["stat_draw"] = session_stat(dist, valid, near, fars, ident, "draw", rng_extra)[0]
            allfar = np.concatenate([dist[i, fars[i]] for i in valid])
            types = s["type"][idx]
            r["same_near"] = int(np.sum(types[valid] == types[near[valid]]))
            r["same_far"] = float(np.sum([np.mean(types[fars[i]] == types[i]) for i in valid]))
            r["repeats"] = int(np.sum(dn < np.percentile(allfar, 5)))
            used = set(group[valid]) | set(group[near[valid]]) | {g for i in valid for g in group[fars[i]]}
            opts = rotation_options(onset, group, used)
            r["null"] = None
            if opts is not None:
                r["null"] = np.array([session_stat(dist, valid, near, fars, draw_perm(len(idx), opts, rng_null))[0]
                                      for _ in range(N_SHIFTS)])
        rows.append(r)

    print("| Session | Labelled | Kept | Used | Span (min) | With near | With both | Qualifies | Near median | Far mean median | Session median (near - far) | Near closer | Candidate repeats |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- | ---: |")
    for r in rows:
        if r["qual"]:
            tail = f"| yes | {r['near_med']:.3f} | {r['far_med']:.3f} | {r['stat']:+.3f} | {'yes' if r['stat'] < 0 else 'no'} | {r['repeats']} |"
        else:
            tail = "| no | | | | | |"
        print(f"| {r['name']} | {r['n_lab']} | {r['n_ok']} | {r['n_used']} | {r['span'] / 60:.1f} | {r['n_near']} | {r['n_pair']} {tail}")

    q = [r for r in rows if r["qual"]]
    print(f"\ncounts ({label}): {sum(r['n_lab'] for r in rows)} labelled test whistles, {sum(r['n_used'] for r in rows)} used, "
          f"{sum(r['n_pair'] for r in rows)} with both near and far in any session, {len(rows)} sessions, "
          f"{sum(r['span'] >= MIN_SPAN for r in rows)} with >= 10 min span, {len(q)} qualifying")
    if not q:
        print(f"plan verdict ({label}): inconclusive (no qualifying session)")
        return None
    stats = np.array([r["stat"] for r in q])
    med = float(np.median(stats))
    boot = np.median(rng_boot.choice(stats, size=(N_BOOT, len(stats)), replace=True), axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    closer = int(np.sum(stats < 0))
    withnull = [r for r in q if r["null"] is not None]
    pct = p25 = obs_null = np.nan
    if withnull:
        null = np.median(np.array([r["null"] for r in withnull]), axis=0)
        obs_null = float(np.median([r["stat"] for r in withnull]))
        pct = float(np.mean(null <= obs_null))
        p25 = float(np.percentile(null, 2.5))
    paired = sum(r["n_pair"] for r in q)
    reps = sum(r["repeats"] for r in q)
    print(f"near closer in {closer} of {len(q)} qualifying sessions ({100 * closer / len(q):.0f}%; plan needs 70%)")
    print(f"median of session medians {med:+.4f} (session bootstrap 95% {lo:+.4f} to {hi:+.4f})")
    if withnull:
        print(f"shift null over {len(withnull)} of {len(q)} sessions: observed {obs_null:+.4f}, null median {np.median(null):+.4f}, "
              f"null 2.5th percentile {p25:+.4f}, share of null <= observed {pct:.3f}")
    else:
        print("shift null: no qualifying session allows a 60 s shift")
    print(f"candidate repeats: {reps} of {paired} near pairs ({100 * reps / paired:.1f}%; 5% expected if near = far)")
    for key, what in (("stat_median", "far = median over candidates"), ("stat_draw", "far = one random candidate")):
        v = np.array([r[key] for r in q])
        b = np.percentile(np.median(rng_extra.choice(v, size=(N_BOOT, len(v)), replace=True), axis=1), [2.5, 97.5])
        print(f"SENSITIVITY, not in the verdict: {what}: near closer in {int(np.sum(v < 0))} of {len(q)}, "
              f"median of session medians {np.median(v):+.4f} (bootstrap 95% {b[0]:+.4f} to {b[1]:+.4f})")
    if not use_type:
        print(f"EXPLORATORY, added after the first run: same label as the whistle: near partner {sum(r['same_near'] for r in q)} of {paired} "
              f"({100 * sum(r['same_near'] for r in q) / paired:.0f}%), far candidates on average {100 * sum(r['same_far'] for r in q) / paired:.0f}%")
    order = sorted(q, key=lambda r: -r["stat"])[:2]
    for r in order:
        print(f"counterexample: {r['name']}: {r['n_pair']} whistles with both, near {r['near_med']:.3f} vs far {r['far_med']:.3f}, "
              f"session median {r['stat']:+.4f}")
    checks = [closer / len(q) >= 0.7, hi < 0, bool(withnull) and obs_null < p25]
    if all(checks):
        verdict = "supported"
    elif lo <= 0 <= hi:
        verdict = "refuted"
    else:
        verdict = "inconclusive"
    print(f"criteria ({label}): >=70% sessions {checks[0]}, interval below zero {checks[1]}, below null 2.5th percentile {checks[2]}")
    print(f"plan verdict ({label}): {verdict}")
    return verdict


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, help="folder with labels.csv and f0.csv from openwhistle_export.py")
    ap.add_argument("--skip-sha", action="store_true", help="do not check the input checksums")
    a = ap.parse_args(argv)
    t0 = time.time()
    if not a.skip_sha:
        for fname, want in EXPECTED_SHA.items():
            got = sha256(a.folder / fname)
            print(f"{fname} sha256 {got} {'ok' if got == want else 'DIFFERS from ' + want}")
    print("\nOpen choices (fixed before scoring):")
    for k, c in enumerate(OPEN_CHOICES, 1):
        print(f"  {k}. {c}")

    labels, feats = load_test(a.folder)
    print(f"\ntest split: {len(labels)} labelled whistles in {labels['name'].nunique()} sessions; "
          f"{int((~labels['ok']).sum())} abstain (under 50 ms or fewer than 5 frames at confidence >= 0.1)")
    sessions = {}
    for name, g in labels.groupby("name", sort=True):
        g = g.sort_values(["onset", "index"], kind="stable")
        ii = g.index.to_numpy()
        ok = g["ok"].to_numpy()
        x = np.where(ok[:, None], feats[ii], 0.0)
        logd = np.log(g["duration"].to_numpy(float))
        dist = np.full((len(ii), len(ii)), np.nan)
        k = np.where(ok)[0]
        dist[np.ix_(k, k)] = distance_matrix(x[k], logd[k])
        lab = g["label_name"].to_numpy(dtype=object)
        sessions[name] = dict(onset=g["onset"].to_numpy(float), offset=g["offset"].to_numpy(float), ok=ok, dist=dist,
                              type=lab, sig=np.array([str(v).startswith("SW_") for v in lab]), n_lab=len(ii),
                              span=float(g["onset"].max() - g["onset"].min()))
    va = analyse(sessions, "A", use_type=False, seed=SEED)
    vb = analyse(sessions, "B", use_type=True, seed=SEED + 1)
    print(f"\nruntime {time.time() - t0:.1f} s")
    print(f"plan verdict (A): {va or 'inconclusive'}")
    print(f"plan verdict (B): {vb or 'inconclusive'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
