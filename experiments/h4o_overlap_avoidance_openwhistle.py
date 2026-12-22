"""H4o: do OpenWhistle whistles avoid starting inside another labeled whistle?

Needs numpy. Reads labels.csv written by openwhistle_export.py from the
OpenWhistle classification, unbalanced config (S01). Plan:
experiments/h4o-overlap-avoidance-openwhistle-plan.md, committed before any
overlap share was computed on OpenWhistle.

    python3 -I experiments/h4o_overlap_avoidance_openwhistle.py "$D/S01/classification-unbalanced"

Steps, all fixed in the plan unless marked "choice" (choices were written
here before the first run, so before test was scored):

1. One row of labels.csv is one whistle. Session = `name`; span = onset to
   offset (seconds in the session recording). All labeled whistles count,
   signature (label_name SW_*) and non-signature (NSW_*). No clean-up.
2. Statistic: share of onsets that fall strictly inside another whistle's
   span in the same session (onset_other < onset < offset_other). Choice: a
   whistle with exactly the same onset does not count as covering (strict),
   unlike round one, which counted start_other <= onset.
3. Null: each onset is redrawn uniformly within +-J s of its own onset
   (J = 5; 2 and 20 as sensitivity), keeping its duration, restricted to
   [0, recording_duration - duration]. 1,000 replicates, seeded from SEED,
   the session name and J. Choice: every statistic (primary, secondary,
   density strata) is read off the same replicates.
4. Pooled share = all inside-onsets of a split over all its onsets; the
   pooled null sums counts across sessions replicate by replicate. Choice:
   every session counts in the pooled share, including sessions with one
   whistle (they add 0 to the observed and to the null count).
5. Supported if, on test at +-5 s, the pooled observed share is below the
   pooled null 2.5th percentile AND the observed share is strictly below the
   session's own null median in at least two-thirds of test sessions with 20
   or more labeled whistles. Refuted if the pooled observed share is at or
   above the pooled null median. Otherwise inconclusive.
6. Secondary (no verdict rule in the plan): share of signature-whistle onsets
   strictly inside a signature whistle of a different type (non-signature
   whistles ignored on both sides). Choice: "type" is label_name.
   Exploratory, beside it: the same share for same-type signature whistles
   (rival 2, one dolphin cannot overlap itself).
7. Density check, as round one: local rate = other onsets within +-5 s;
   "dense" = rate at or above the session's own 75th percentile. Choice:
   avoidance "shows" in a stratum when its pooled observed share is below
   its pooled null 2.5th percentile; if the support rule is met but
   avoidance shows only in the dense stratum, the verdict is inconclusive.
8. Train gets the same numbers as a check; it chooses nothing. Validation is
   counted only.

Reused from round one (h4_overlap_avoidance.py): the jitter bounds
(lo = max(lower, s - J), hi = min(upper - d, s + J)), the seeding pattern,
summary() (shares, median, 2.5th percentile, percentile below) and
local_rate(). The overlap test is new because round one was not strict.

Percentile below = share of null replicates whose overlap share is strictly
below the observed share, in percent (0.0 means no replicate was lower).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import time
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h4_overlap_avoidance import local_rate, summary  # noqa: E402

SEED = 20261222
REPS = 1000
JITTERS = (5.0, 2.0, 20.0)
MIN_WHISTLES = 20
EXPECTED_SHA256 = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
STATS = ("all", "between", "same", "dense", "rest")


def covered(q: np.ndarray, rs: np.ndarray, re: np.ndarray) -> np.ndarray:
    """For each onset in q (last axis): is there a reference span with rs < q < re?

    Works on 1-D arrays or on (replicates, n) arrays row by row. Strict on both
    ends, so a whistle never covers itself."""
    q2, rs2, re2 = np.atleast_2d(q), np.atleast_2d(rs), np.atleast_2d(re)
    rows = q2.shape[0]
    if rs2.shape[1] == 0:
        return np.zeros(q.shape, bool)
    o = np.argsort(rs2, axis=1, kind="stable")
    ss = np.take_along_axis(rs2, o, 1)
    run = np.maximum.accumulate(np.take_along_axis(re2, o, 1), axis=1)
    # rows are separated by a large offset so one flat searchsorted serves all rows
    off = (np.arange(rows) * 1e5)[:, None]
    idx = np.searchsorted((ss + off).ravel(), (q2 + off).ravel(), side="left").reshape(q2.shape)
    idx -= (np.arange(rows) * ss.shape[1])[:, None]  # count of reference onsets strictly below q
    prev = np.where(idx > 0, np.take_along_axis(run, np.maximum(idx - 1, 0), 1), -np.inf)
    out = prev > q2
    return out.reshape(q.shape)


def load(root: Path) -> tuple[dict, str]:
    path = root / "labels.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    sessions: dict = {}
    with path.open(newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row["split"], row["name"])
            sessions.setdefault(key, []).append(
                (float(row["onset"]), float(row["offset"]), float(row["recording_duration"]), row["label_name"]))
    return sessions, digest


def analyse(name: str, rows: list, jitter: float, reps: int) -> dict:
    rows = sorted(rows)
    s = np.array([r[0] for r in rows])
    d = np.array([r[1] - r[0] for r in rows])
    upper = rows[0][2]
    typ = np.array([r[3] for r in rows])
    sig = np.char.startswith(typ, "SW_")
    rng = np.random.default_rng([SEED, zlib.crc32(name.encode()), int(round(jitter * 1000))])
    lo = np.maximum(0.0, s - jitter)
    hi = np.minimum(upper - d, s + jitter)
    sn = lo + rng.random((reps, len(s))) * (hi - lo)

    def stats(x: np.ndarray) -> dict:
        e = x + d
        out = {"all": covered(x, x, e)}
        between = np.zeros(x.shape, bool)
        same = np.zeros(x.shape, bool)
        for t in np.unique(typ[sig]):
            me, other = typ == t, sig & (typ != t)
            between[..., me] = covered(x[..., me], x[..., other], e[..., other])
            same[..., me] = covered(x[..., me], x[..., me], e[..., me])
        out["between"], out["same"] = between, same
        return out

    rate = local_rate(s)
    dense = rate >= np.percentile(rate, 75)
    masks = {"all": np.ones(len(s), bool), "between": sig, "same": sig, "dense": dense, "rest": ~dense}
    ob, nu = stats(s), stats(sn)
    ob["dense"] = ob["rest"] = ob["all"]
    nu["dense"] = nu["rest"] = nu["all"]
    res = {"name": name, "n": len(s), "n_sig": int(sig.sum())}
    for k in STATS:
        m = masks[k]
        res[k] = (int(ob[k][m].sum()), int(m.sum()), nu[k][:, m].sum(axis=1))
    return res


def pooled(results: list[dict], key: str = "all") -> dict:
    k = sum(r[key][0] for r in results)
    n = sum(r[key][1] for r in results)
    null = np.sum([r[key][2] for r in results], axis=0)
    return summary(k, n, null) if n else {"n": 0, "obs": 0.0, "med": 0.0, "p025": 0.0, "pct": 0.0}


def one(r: dict, key: str = "all") -> dict:
    return summary(*r[key])


def fmt(x: dict) -> str:
    return f"{x['n']} | {100 * x['obs']:.2f} | {100 * x['med']:.2f} | {100 * x['p025']:.2f} | {x['pct']:.1f}"


HEAD = ("| {} | Onsets | Observed % | Null median % | Null 2.5th % | Percentile below |\n"
        "| --- | ---: | ---: | ---: | ---: | ---: |")


def below_count(results: list[dict]) -> tuple[int, int]:
    q = [r for r in results if r["n"] >= MIN_WHISTLES]
    return sum(one(r)["obs"] < one(r)["med"] for r in q), len(q)


def verdict(res5: list[dict]) -> str:
    p = pooled(res5)
    below, nq = below_count(res5)
    if p["obs"] >= p["med"]:
        return "refuted"
    if p["obs"] < p["p025"] and 3 * below >= 2 * nq:
        hi, lo = pooled(res5, "dense"), pooled(res5, "rest")
        if hi["obs"] < hi["p025"] and not lo["obs"] < lo["p025"]:
            return "inconclusive"  # avoidance only in dense stretches
        return "supported"
    return "inconclusive"


def report(split: str, sessions: dict, reps: int) -> list[dict]:
    names = sorted(n for sp, n in sessions if sp == split)
    out = {}
    for j in JITTERS:
        out[j] = [analyse(n, sessions[(split, n)], j, reps) for n in names]
    r5 = out[5.0]
    print(f"\n## {split}\n")
    print(HEAD.format("Set, jitter"))
    for j in JITTERS:
        print(f"| all whistles, pooled, +-{j:g} s | {fmt(pooled(out[j]))} |")
    for j in JITTERS:
        print(f"| between signature types (secondary), +-{j:g} s | {fmt(pooled(out[j], 'between'))} |")
    print(f"| same signature type (exploratory), +-5 s | {fmt(pooled(r5, 'same'))} |")
    print(f"| dense quarter (density check), +-5 s | {fmt(pooled(r5, 'dense'))} |")
    print(f"| rest (density check), +-5 s | {fmt(pooled(r5, 'rest'))} |")
    for j in JITTERS:
        b, nq = below_count(out[j])
        print(f"\nSessions with >= {MIN_WHISTLES} whistles below their null median, +-{j:g} s: {b} of {nq}")
    q = [r for r in r5 if r["n"] >= MIN_WHISTLES]
    ties = sum(one(r)["obs"] == one(r)["med"] for r in q)
    print(f"Exploratory, added after the first run (not the planned rule): {ties} of {len(q)} sessions sit exactly "
          f"on their null median at +-5 s; counting ties as below gives {below_count(r5)[0] + ties} of {len(q)}")
    print(f"\nPer session with >= {MIN_WHISTLES} whistles, +-5 s:\n")
    print(HEAD.format("Session"))
    for r in q:
        print(f"| {r['name']} | {fmt(one(r))} |")
    if len(q) > 1:
        pcts = []
        for r in q:
            pcts.append(pooled([x for x in r5 if x is not r])["pct"])
        print(f"\nExploratory, leave one qualifying session out: pooled percentile below from "
              f"{min(pcts):.1f} to {max(pcts):.1f}")
    print(f"\nRule applied to {split} at +-5 s: {verdict(r5)}")
    return r5


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path, help="folder holding labels.csv (OpenWhistle classification, unbalanced)")
    p.add_argument("--replicates", type=int, default=REPS)
    a = p.parse_args(argv)
    t0 = time.time()
    sessions, digest = load(a.root)
    print("# H4o overlap avoidance on OpenWhistle\n")
    print(f"labels.csv sha256 {digest} ({'matches' if digest == EXPECTED_SHA256 else 'DIFFERS FROM'} the pinned export)")
    print("\n| Split | Whistles | Signature whistles | Sessions | Sessions with >= 20 whistles |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for sp in ("train", "validation", "test"):
        ss = [v for (s, _), v in sessions.items() if s == sp]
        w = sum(len(v) for v in ss)
        sw = sum(r[3].startswith("SW_") for v in ss for r in v)
        print(f"| {sp} | {w} | {sw} | {len(ss)} | {sum(len(v) >= MIN_WHISTLES for v in ss)} |")
    report("train", sessions, a.replicates)  # check only, chooses nothing
    test = report("test", sessions, a.replicates)
    pt = pooled(test)
    print(f"\nTest pooled exactly: observed {100 * pt['obs']:.3f}%, null median {100 * pt['med']:.3f}%, "
          f"null 2.5th {100 * pt['p025']:.3f}%")
    print(f"Runtime {time.time() - t0:.0f} s")
    print(f"plan verdict on test: {verdict(test)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
