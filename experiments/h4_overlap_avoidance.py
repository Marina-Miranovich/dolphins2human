"""H4: do wild bottlenose whistles avoid starting inside another whistle?

Needs numpy (tested with numpy 2.5). Reads DCLDE 2011 `.ann` contours (S02)
with dclde_ann.py. Plan: experiments/h4-overlap-avoidance-plan.md, committed
before any timing statistic was computed.

    python3 -I experiments/h4_overlap_avoidance.py "$D/S02" --ann2025 "$D/S02-2025"

Steps, all fixed in the plan unless marked "implementation choice":

1. Clean-up per file. Harmonics: two contours that overlap in time are one
   whistle when, on a 5 ms grid over their overlap (implementation choice:
   at least 3 grid points), more than half of the points have a frequency
   ratio of 2 +- 0.1 or 3 +- 0.15. The merged whistle spans both contours and
   keeps the lowest contour (the fundamental) for its frequencies.
   Fragments: whistle B continues whistle A when B starts 0 to 30 ms after A
   ends and A's last frequency is within 1 kHz of B's first frequency (each
   whistle joins at most one other at each end, closest frequency first).
2. Statistic: the share of whistle onsets that fall inside another whistle's
   time span (start_other <= onset < end_other).
3. Null: every onset is moved uniformly within +-J s (J = 5; 2 and 20 as
   sensitivity), keeping its duration, and redrawn inside the file bounds.
   Implementation choice: the wav durations are not available, so the bounds
   are the first annotated onset and the last annotated end in the file.
   1,000 replicates per file, seeded from the file name.
4. Supported if, on evaluation bottlenose, the pooled observed share is below
   the 2.5th percentile of the pooled null and below the null median in at
   least two-thirds of files with 50 or more whistles. Refuted if the pooled
   observed share is at or above the pooled null median.
5. Annotation checks: whistles in the top quarter of local rate (other onsets
   within +-5 s, per file) against the rest; 2011 against 2025 annotations on
   the development files that have both.

Percentile below = share of null replicates whose overlap share is strictly
below the observed share, in percent (so 0.0 means no replicate was lower).
"""

from __future__ import annotations

import argparse
import sys
import time
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dclde_ann import read_ann  # noqa: E402

SEED = 20261221
GRID = 0.005
MIN_POINTS = 3
HARMONICS = ((2.0, 0.10), (3.0, 0.15))
FRAG_GAP = 0.030
FRAG_DF = 1000.0
MIN_WHISTLES = 50

BOTTLENOSE_DEV = ["development/bottlenose"]
BOTTLENOSE_EVAL = ["evaluation/tursiops_truncatus-palmyra", "evaluation/tursiops_truncatus-socal"]
COMMON_DEV = ["development/common"]
COMMON_EVAL = ["evaluation/delphinus_capensis", "evaluation/delphinus_delphis"]


# ---------------------------------------------------------------- clean-up

class Union:
    def __init__(self, n: int):
        self.p = list(range(n))

    def find(self, i: int) -> int:
        while self.p[i] != i:
            self.p[i] = self.p[self.p[i]]
            i = self.p[i]
        return i

    def join(self, i: int, j: int) -> None:
        self.p[self.find(i)] = self.find(j)

    def groups(self) -> list[list[int]]:
        out: dict[int, list[int]] = {}
        for i in range(len(self.p)):
            out.setdefault(self.find(i), []).append(i)
        return list(out.values())


def is_harmonic(a, b) -> bool:
    """True when one contour is the 2nd or 3rd harmonic of the other over most of their overlap."""
    lo, hi = max(a["s"], b["s"]), min(a["e"], b["e"])
    t = np.arange(lo, hi, GRID)
    if len(t) < MIN_POINTS:
        return False
    fa, fb = np.interp(t, a["t"], a["f"]), np.interp(t, b["t"], b["f"])
    low, high = (fa, fb) if a["fmed"] <= b["fmed"] else (fb, fa)
    r = high / np.maximum(low, 1.0)
    ok = np.zeros(len(t), bool)
    for k, tol in HARMONICS:
        ok |= np.abs(r - k) <= tol
    return ok.mean() > 0.5


def clean(path: Path, min_gap: float = 0.0) -> tuple[list[dict], dict]:
    """Return whistles (s, e, f0, f1, fmed) and counts of what the clean-up removed."""
    _, contours = read_ann(path)
    cs = []
    for c in contours:
        if len(c.times) < 2:
            continue
        t, f = np.asarray(c.times), np.asarray(c.freqs)
        o = np.argsort(t, kind="stable")
        t, f = t[o], f[o]
        if t[-1] <= t[0]:
            continue
        cs.append({"t": t, "f": f, "s": t[0], "e": t[-1], "fmed": float(np.median(f))})
    counts = {"contours": len(cs), "harmonic_removed": 0, "fragment_removed": 0}
    if not cs:
        return [], counts

    # harmonics
    cs.sort(key=lambda c: c["s"])
    u = Union(len(cs))
    for i, a in enumerate(cs):
        for j in range(i + 1, len(cs)):
            b = cs[j]
            if b["s"] >= a["e"]:
                break
            if is_harmonic(a, b):
                u.join(i, j)
    ws = []
    for g in u.groups():
        fund = min((cs[i] for i in g), key=lambda c: c["fmed"])
        ws.append({"s": min(cs[i]["s"] for i in g), "e": max(cs[i]["e"] for i in g),
                   "f0": fund["f"][0], "f1": fund["f"][-1], "fmed": fund["fmed"]})
    counts["harmonic_removed"] = len(cs) - len(ws)

    # fragments: B starts min_gap..30 ms after A ends, end/start frequencies within 1 kHz
    ws.sort(key=lambda w: w["s"])
    starts = np.array([w["s"] for w in ws])
    cand = []
    for i, a in enumerate(ws):
        j0 = np.searchsorted(starts, a["e"] + min_gap, side="left")
        j1 = np.searchsorted(starts, a["e"] + FRAG_GAP, side="left")
        for j in range(j0, j1):
            if j == i:
                continue
            df = abs(a["f1"] - ws[j]["f0"])
            if df <= FRAG_DF:
                cand.append((df, i, j))
    cand.sort()
    nxt, prv = {}, {}
    u = Union(len(ws))
    for df, i, j in cand:
        if i in nxt or j in prv or u.find(i) == u.find(j):
            continue
        nxt[i], prv[j] = j, i
        u.join(i, j)
    out = []
    for g in u.groups():
        first = min(g, key=lambda i: ws[i]["s"])
        last = max(g, key=lambda i: ws[i]["e"])
        out.append({"s": min(ws[i]["s"] for i in g), "e": max(ws[i]["e"] for i in g),
                    "f0": ws[first]["f0"], "f1": ws[last]["f1"], "fmed": ws[first]["fmed"]})
    counts["fragment_removed"] = len(ws) - len(out)
    out.sort(key=lambda w: w["s"])
    return out, counts


# ---------------------------------------------------------------- statistic

def inside(s: np.ndarray, e: np.ndarray) -> np.ndarray:
    """Per whistle (last axis): does its onset fall inside another whistle's span?"""
    o = np.argsort(s, axis=-1, kind="stable")
    ss, es = np.take_along_axis(s, o, -1), np.take_along_axis(e, o, -1)
    run = np.maximum.accumulate(es, axis=-1)
    prev = np.concatenate([np.full(ss.shape[:-1] + (1,), -np.inf), run[..., :-1]], axis=-1)
    flag = prev > ss
    tie = np.zeros_like(flag)
    tie[..., :-1] = ss[..., 1:] == ss[..., :-1]  # a later whistle with the same onset also covers it
    flag |= tie
    out = np.empty_like(flag)
    np.put_along_axis(out, o, flag, -1)
    return out


def local_rate(s: np.ndarray, half: float = 5.0) -> np.ndarray:
    srt = np.sort(s)
    return np.searchsorted(srt, s + half, "right") - np.searchsorted(srt, s - half, "left") - 1


def analyse(name: str, ws: list[dict], jitter: float, reps: int) -> dict:
    s = np.array([w["s"] for w in ws])
    d = np.array([w["e"] - w["s"] for w in ws])
    lo_b, hi_b = s.min(), (s + d).max()
    obs = inside(s, s + d)
    rng = np.random.default_rng([SEED, zlib.crc32(name.encode()), int(round(jitter * 1000))])
    lo = np.maximum(lo_b, s - jitter)
    hi = np.minimum(hi_b - d, s + jitter)
    sn = lo + rng.random((reps, len(s))) * (hi - lo)
    null = inside(sn, sn + d)
    rate = local_rate(s)
    high = rate >= np.percentile(rate, 75)
    edge = ((s - lo_b < jitter) | (hi_b - (s + d) < jitter)).mean()
    return {"name": name, "n": len(s), "obs": obs, "null": null, "high": high,
            "span": hi_b - lo_b, "edge": edge, "dur": float(np.median(d))}


def summary(obs_k: int, n: int, null_k: np.ndarray) -> dict:
    share = obs_k / n
    ns = null_k / n
    return {"n": n, "obs": share, "med": float(np.median(ns)), "p025": float(np.percentile(ns, 2.5)),
            "pct": 100.0 * float((ns < share).mean())}


def pooled(results: list[dict], mask_key: str | None = None, want: bool = True) -> dict:
    ok, nk, n = 0, 0, 0
    for r in results:
        m = np.ones(r["n"], bool) if mask_key is None else (r[mask_key] == want)
        ok += int(r["obs"][m].sum())
        nk = nk + r["null"][:, m].sum(axis=1)
        n += int(m.sum())
    return summary(ok, n, np.asarray(nk))


def per_file(r: dict, mask: np.ndarray | None = None) -> dict:
    m = np.ones(r["n"], bool) if mask is None else mask
    return summary(int(r["obs"][m].sum()), int(m.sum()), r["null"][:, m].sum(axis=1))


# ---------------------------------------------------------------- reporting

def load(root: Path, folders: list[str], min_gap: float = 0.0) -> list[tuple[str, list[dict], dict]]:
    out = []
    for folder in folders:
        for p in sorted((root / folder).glob("*.ann")):
            ws, counts = clean(p, min_gap)
            out.append((f"{folder.split('/')[-1]}/{p.name}", ws, counts))
    return out


def fmt(x: dict) -> str:
    return f"{x['n']} | {100 * x['obs']:.1f} | {100 * x['med']:.1f} | {100 * x['p025']:.1f} | {x['pct']:.1f}"


HEAD = "| {} | Whistles | Observed % | Null median % | Null 2.5th % | Percentile below |\n| --- | ---: | ---: | ---: | ---: | ---: |"


def run_set(title: str, files, jitter: float, reps: int, verbose: bool = True) -> list[dict]:
    res = [analyse(name, ws, jitter, reps) for name, ws, _ in files if len(ws) >= 2]
    if verbose:
        print(f"\n### {title}, jitter +-{jitter:g} s, {reps} replicates\n")
        print(HEAD.format("File"))
        for r in res:
            print(f"| {r['name']} | {fmt(per_file(r))} |")
        print(f"| **pooled** | {fmt(pooled(res))} |")
        big = [r for r in res if r["n"] >= MIN_WHISTLES]
        below = sum(per_file(r)["obs"] < per_file(r)["med"] for r in big)
        print(f"\nFiles with >= {MIN_WHISTLES} whistles below their null median: {below} of {len(big)}")
    return res


def verdict(res: list[dict]) -> str:
    p = pooled(res)
    big = [r for r in res if r["n"] >= MIN_WHISTLES]
    below = sum(per_file(r)["obs"] < per_file(r)["med"] for r in big)
    if p["obs"] >= p["med"]:
        return "refuted (pooled observed share at or above pooled null median)"
    if p["obs"] < p["p025"] and 3 * below >= 2 * len(big):
        return f"meets the support rule (pooled below 2.5th percentile; {below} of {len(big)} files below median)"
    return f"neither rule met (pooled percentile {p['pct']:.1f}; {below} of {len(big)} files below median)"


def leave_one_out(res: list[dict]) -> None:
    print("\nLeave one file out (pooled over the rest):\n")
    print(HEAD.format("Left out"))
    for i, r in enumerate(res):
        print(f"| {r['name']} | {fmt(pooled(res[:i] + res[i + 1:]))} |")


def counts_table(title: str, files) -> None:
    print(f"\n### Clean-up counts: {title}\n")
    print("| File | Contours | Harmonic merges removed | Fragment merges removed | Whistles kept |")
    print("| --- | ---: | ---: | ---: | ---: |")
    tot = [0, 0, 0, 0]
    for name, ws, c in files:
        row = [c["contours"], c["harmonic_removed"], c["fragment_removed"], len(ws)]
        tot = [a + b for a, b in zip(tot, row)]
        print(f"| {name} | " + " | ".join(map(str, row)) + " |")
    print("| **total** | " + " | ".join(map(str, tot)) + " |")


def density_table(res: list[dict]) -> None:
    print("\nDensity split (top quarter of local rate per file = hardest to trace):\n")
    print(HEAD.format("Stretch"))
    print(f"| high density, pooled | {fmt(pooled(res, 'high', True))} |")
    print(f"| rest, pooled | {fmt(pooled(res, 'high', False))} |")
    for r in res:
        if r["n"] >= MIN_WHISTLES:
            print(f"| high, {r['name']} | {fmt(per_file(r, r['high']))} |")
            print(f"| rest, {r['name']} | {fmt(per_file(r, ~r['high']))} |")


def matched(a: list[dict], b: list[dict]) -> np.ndarray:
    """For each whistle in a: is there a whistle in b covering >= half of the shorter one within 1 kHz median?"""
    bs = np.array([w["s"] for w in b])
    be = np.array([w["e"] for w in b])
    bf = np.array([w["fmed"] for w in b])
    out = np.zeros(len(a), bool)
    for i, w in enumerate(a):
        ov = np.minimum(be, w["e"]) - np.maximum(bs, w["s"])
        short = np.minimum(be - bs, w["e"] - w["s"])
        out[i] = bool(np.any((ov >= 0.5 * short) & (np.abs(bf - w["fmed"]) <= 1000)))
    return out


def compare_2025(root11: Path, root25: Path, reps: int) -> None:
    sub = root25 / "annotations2025" if (root25 / "annotations2025").is_dir() else root25
    print("\n## 2011 against 2025 annotations (development bottlenose, files present in both)\n")
    print("| File | Version | Contours | Whistles | Observed % | Null median % | Null 2.5th % | Percentile below |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    both = {"2011": [], "2025": []}
    new_in, new_n, old_in, old_n, dropped, n11 = 0, 0, 0, 0, 0, 0
    for p25 in sorted((sub / "development/bottlenose").glob("*.ann")):
        p11 = root11 / "development/bottlenose" / p25.name
        if not p11.exists():
            continue
        w11, c11 = clean(p11)
        w25, c25 = clean(p25)
        if len(w11) < 2 or len(w25) < 2:
            continue
        for ver, ws, c in (("2011", w11, c11), ("2025", w25, c25)):
            r = analyse(p25.name, ws, 5.0, reps)
            both[ver].append(r)
            x = per_file(r)
            print(f"| {p25.name} | {ver} | {c['contours']} | {fmt(x)} |")
        m25 = matched(w25, w11)
        ins25 = both["2025"][-1]["obs"]
        new_in += int(ins25[~m25].sum()); new_n += int((~m25).sum())
        old_in += int(ins25[m25].sum()); old_n += int(m25.sum())
        m11 = matched(w11, w25)
        dropped += int((~m11).sum()); n11 += len(w11)
    for ver in ("2011", "2025"):
        print(f"| **pooled** | {ver} |  | {fmt(pooled(both[ver]))} |")
    print(f"\n2025 whistles with a 2011 counterpart: {old_n}; onset inside another whistle: "
          f"{100 * old_in / max(old_n, 1):.1f}%")
    print(f"2025 whistles new in 2025: {new_n}; onset inside another whistle: {100 * new_in / max(new_n, 1):.1f}%")
    print(f"2011 whistles without a 2025 counterpart: {dropped} of {n11}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path, help="DCLDE 2011 folder written by fetch_dclde.py")
    p.add_argument("--ann2025", type=Path, help="folder with the 2025 revised annotations")
    p.add_argument("--replicates", type=int, default=1000)
    p.add_argument("--skip-common", action="store_true")
    a = p.parse_args(argv)
    t0 = time.time()
    R = a.replicates

    print("# H4 overlap avoidance\n\nAll whistles are after harmonic and fragment clean-up.")
    dev = load(a.root, BOTTLENOSE_DEV)
    ev = load(a.root, BOTTLENOSE_EVAL)
    counts_table("development bottlenose", dev)
    counts_table("evaluation bottlenose", ev)

    print("\n## Development bottlenose (dry run, settings were fixed in the plan)")
    run_set("development bottlenose", dev, 5.0, R)

    print("\n## Evaluation bottlenose (scored once)")
    res = run_set("evaluation bottlenose", ev, 5.0, R)
    p5 = pooled(res)
    print(f"\nVerdict rule at +-5 s: {verdict(res)}")
    print(f"Pooled exactly: observed {100 * p5['obs']:.2f}%, null median {100 * p5['med']:.2f}%, "
          f"null 2.5th {100 * p5['p025']:.2f}%")
    leave_one_out(res)
    edge = sum(r["edge"] * r["n"] for r in res) / sum(r["n"] for r in res)
    print(f"Whistles within 5 s of a file bound: {100 * edge:.1f}%")
    print("| File | Annotated span (s) | Median duration (s) |\n| --- | ---: | ---: |")
    for r in res:
        print(f"| {r['name']} | {r['span']:.1f} | {r['dur']:.3f} |")
    density_table(res)
    for j in (2.0, 20.0):
        rs = run_set("evaluation bottlenose, sensitivity", ev, j, R)
        print(f"\nVerdict rule at +-{j:g} s: {verdict(rs)}")

    print("\n## Sensitivity: fragments may overlap by up to 30 ms (not the planned rule)")
    ev_ov = load(a.root, BOTTLENOSE_EVAL, min_gap=-FRAG_GAP)
    counts_table("evaluation bottlenose, overlapping fragments allowed", ev_ov)
    rs = run_set("evaluation bottlenose, overlapping fragments merged", ev_ov, 5.0, R)
    print(f"\nVerdict rule: {verdict(rs)}")

    if a.ann2025:
        compare_2025(a.root, a.ann2025, R)

    if not a.skip_common:
        print("\n## Comparison: common dolphins (Delphinus), separate from the H4 verdict")
        cd = load(a.root, COMMON_DEV)
        ce = load(a.root, COMMON_EVAL)
        counts_table("development common", cd)
        counts_table("evaluation common", ce)
        run_set("development common", cd, 5.0, R)
        rc = run_set("evaluation common", ce, 5.0, R)
        print(f"\nRule applied to common dolphins (comparison only): {verdict(rc)}")
        density_table(rc)

    print(f"\nRuntime {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
