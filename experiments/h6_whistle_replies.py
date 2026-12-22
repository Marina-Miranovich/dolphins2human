"""H6 (T02): does one dolphin's signature whistle predict whose signature whistle comes next?

Needs numpy and pandas. Reads only `labels.csv` from the OpenWhistle
classification (unbalanced) export (S01), written by openwhistle_export.py.
Plan: experiments/h6-whistle-replies-plan.md, committed before any whistle
sequence was looked at.

    python3 -I experiments/h6_whistle_replies.py "$D/S01/classification-unbalanced"

Steps, all fixed in the plan unless marked "implementation choice" (each of
those was decided before the test split was scored):

1. Keep the seven signature types (label names starting "SW_"). Session =
   `name`. Within a session sort whistles by (onset, offset, row order).
   Implementation choice: B is the next whistle in that order, so a whistle
   with the same onset and a later offset counts as "next" (ties by offset).
2. Opportunity: A and its next signature whistle B with B.onset <= A.offset + W.
   W is chosen on validation from {2, 5, 10} s by the reply gain (b), lifts fit
   on train. Implementation choice: ties in W go to the smaller W; the lifts
   used on test are fit on train only (validation only chooses W).
3. M0(k) = (n_k + 0.5) / (N + 3.5), counts n_k of the session's signature
   whistles with A's and B's rows left out.
4. lift(A, k) = (observed A->k on train + 1) / (expected A->k on train + 1),
   expected = sum of M0(k) over train opportunities with first whistle A.
   M1(k | A) = M0(k) lift(A, k), normalized over the seven types.
5. Gain = log2 M1(B | A) - log2 M0(B), mean per opportunity.
   (a) all opportunities; (b) B != A only, both models renormalized over the
   six types other than A (the hypothesis). Implementation choice: (b) uses
   the same lifts as (a), fit on all train opportunities.
6. 95% interval: 2,000 bootstrap draws of test sessions (implementation
   choice: drawn among sessions with at least one opportunity of that kind,
   percentile interval). Null: type labels shuffled among the signature
   whistles within each test session, times kept, 1,000 times; (b) recomputed
   with the fitted lifts. Percentile = share of null replicates strictly
   below the observed (b), in percent.
7. Stricter secondary M0': type shares among signature whistles with onset
   within +-60 s of A's onset (A and B left out), smoothed toward the session
   share: M0'(k) = (c_k + 3.5 M0(k)) / (C + 3.5). Implementation choice: the
   prior weight 3.5 matches the add-0.5 mass over seven types, and the lifts
   are refit on train against M0' expectations (same add-1 rule), so
   M1' = M0' lift' is compared with M0'. The session-lift M1 on the M0' base
   is printed as a second line.
8. Supported if test (b) > 0, its interval is above 0, and it is above the
   97.5th percentile of the shuffle null. Refuted if test (b) <= 0.
   Otherwise inconclusive.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261221
WINDOWS = (2.0, 5.0, 10.0)
LOCAL = 60.0
PRIOR = 3.5
N_BOOT = 2000
N_NULL = 1000
K = 7


# ------------------------------------------------------------------ data

def load(folder: Path) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    d = pd.read_csv(folder / "labels.csv")
    d["row"] = np.arange(len(d))
    sw = d[d["label_name"].str.startswith("SW_")].copy()
    types = sorted(sw["label_name"].unique())
    assert len(types) == K, types
    sw["k"] = sw["label_name"].map({t: i for i, t in enumerate(types)})
    sw = sw.sort_values(["split", "name", "onset", "offset", "row"], kind="stable")
    return d, sw, types


def sessions(sw: pd.DataFrame, split: str) -> list[dict]:
    out = []
    for name, g in sw[sw["split"] == split].groupby("name", sort=True):
        out.append({"name": name, "on": g["onset"].to_numpy(float), "off": g["offset"].to_numpy(float),
                    "k": g["k"].to_numpy(int)})
    return out


def opp_index(s: dict, w: float) -> np.ndarray:
    """Positions i such that whistle i+1 is an opportunity reply to whistle i."""
    if len(s["on"]) < 2:
        return np.zeros(0, int)
    return np.nonzero(s["on"][1:] <= s["off"][:-1] + w)[0]


# ------------------------------------------------------------------ models

def base_m0(k: np.ndarray, i: np.ndarray) -> np.ndarray:
    """M0 rows for opportunities (i, i+1) given session types k."""
    n = np.bincount(k, minlength=K).astype(float)
    m = np.tile(n, (len(i), 1))
    m[np.arange(len(i)), k[i]] -= 1
    m[np.arange(len(i)), k[i + 1]] -= 1
    return (m + 0.5) / (len(k) - 2 + 0.5 * K)


def base_local(s: dict, k: np.ndarray, i: np.ndarray, m0: np.ndarray) -> np.ndarray:
    """M0' rows: shares within +-60 s of A's onset, A and B left out, smoothed toward M0."""
    on = s["on"]
    lo = np.searchsorted(on, on[i] - LOCAL, side="left")
    hi = np.searchsorted(on, on[i] + LOCAL, side="right")
    cs = np.vstack([np.zeros(K), np.cumsum(np.eye(K)[k], axis=0)])
    c = cs[hi] - cs[lo]
    c[np.arange(len(i)), k[i]] -= 1
    c[np.arange(len(i)), k[i + 1]] -= 1
    return (c + PRIOR * m0) / (c.sum(1, keepdims=True) + PRIOR)


def opportunities(ss: list[dict], w: float, local: bool = False, ks: list | None = None) -> list[dict]:
    out = []
    for j, s in enumerate(ss):
        k = s["k"] if ks is None else ks[j]
        i = opp_index(s, w)
        m0 = base_m0(k, i)
        base = base_local(s, k, i, m0) if local else m0
        out.append({"name": s["name"], "a": k[i], "b": k[i + 1], "base": base})
    return out


def fit_lift(opps: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    obs, exp = np.zeros((K, K)), np.zeros((K, K))
    for o in opps:
        np.add.at(obs, (o["a"], o["b"]), 1)
        np.add.at(exp, o["a"], o["base"])
    return (obs + 1) / (exp + 1), obs, exp


def gains(o: dict, lift: np.ndarray, reply: bool) -> np.ndarray:
    a, b, m0 = o["a"], o["b"], o["base"]
    m1 = m0 * lift[a]
    if reply:
        keep = a != b
        a, b, m0, m1 = a[keep], b[keep], m0[keep].copy(), m1[keep].copy()
        m0[np.arange(len(a)), a] = 0
        m1[np.arange(len(a)), a] = 0
    m0 = m0 / m0.sum(1, keepdims=True)
    m1 = m1 / m1.sum(1, keepdims=True)
    r = np.arange(len(b))
    return np.log2(m1[r, b]) - np.log2(m0[r, b])


def per_session(opps: list[dict], lift: np.ndarray, reply: bool) -> list[np.ndarray]:
    return [gains(o, lift, reply) for o in opps]


def mean_gain(g: list[np.ndarray]) -> float:
    n = sum(len(x) for x in g)
    return float(sum(x.sum() for x in g) / n) if n else float("nan")


def bootstrap(g: list[np.ndarray], rng: np.random.Generator) -> tuple[float, float]:
    g = [x for x in g if len(x)]
    s = np.array([x.sum() for x in g])
    n = np.array([len(x) for x in g], float)
    idx = rng.integers(0, len(g), size=(N_BOOT, len(g)))
    m = s[idx].sum(1) / n[idx].sum(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


# ------------------------------------------------------------------ report

def fmt_ci(ci: tuple[float, float]) -> str:
    return f"{ci[0]:+.3f} to {ci[1]:+.3f}"


def gap_table(d: pd.DataFrame, sw: pd.DataFrame) -> None:
    print("\n## Annotation density (descriptive): onset-to-next-onset gaps within a session\n")
    print("| Split | Set | Gaps | Median gap (s) | 10th pct | 90th pct | <= 2 s | <= 5 s | <= 10 s | Whistles per session (median) |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, frame in (("all labeled", d.sort_values(["split", "name", "onset", "offset", "row"])), ("signature", sw)):
        for split in ("train", "validation", "test"):
            f = frame[frame["split"] == split]
            gaps = np.concatenate([np.diff(g["onset"].to_numpy()) for _, g in f.groupby("name")])
            per = f.groupby("name").size()
            print(f"| {split} | {label} | {len(gaps)} | {np.median(gaps):.1f} | {np.percentile(gaps, 10):.1f} | "
                  f"{np.percentile(gaps, 90):.0f} | {100 * np.mean(gaps <= 2):.1f}% | {100 * np.mean(gaps <= 5):.1f}% | "
                  f"{100 * np.mean(gaps <= 10):.1f}% | {per.median():.0f} |")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path, help="folder holding the OpenWhistle classification labels.csv")
    args = p.parse_args(argv)
    t0 = time.time()
    d, sw, types = load(args.folder)
    short = [t[3:] for t in types]
    split_s = {sp: sessions(sw, sp) for sp in ("train", "validation", "test")}

    print("# H6 (T02) whistle replies\n")
    print(f"Signature types (index order): {', '.join(short)}")
    dup = sw.duplicated(["name", "onset", "offset"]).sum()
    print(f"Signature rows with the same session, onset and offset as an earlier row: {dup}")
    print("\n## Counts\n")
    print("| Split | Sessions (all labels) | Sessions with a signature whistle | Signature whistles | " +
          " | ".join(f"Opps W={w:g} (self-repeats)" for w in WINDOWS) + " |")
    print("| --- | ---: | ---: | ---: | " + " | ".join("---:" for _ in WINDOWS) + " |")
    for sp, ss in split_s.items():
        cells = []
        for w in WINDOWS:
            o = opportunities(ss, w)
            n = sum(len(x["a"]) for x in o)
            selfr = sum(int((x["a"] == x["b"]).sum()) for x in o)
            cells.append(f"{n} ({selfr})")
        print(f"| {sp} | {d[d['split'] == sp]['name'].nunique()} | {len(ss)} | {sum(len(s['k']) for s in ss)} | "
              + " | ".join(cells) + " |")

    print("\n## Choosing W on validation (lifts fit on train)\n")
    print("| W (s) | Validation opps | Gain (a), bits | Validation reply opps | Gain (b), bits |")
    print("| ---: | ---: | ---: | ---: | ---: |")
    best = None
    for w in WINDOWS:
        lift, _, _ = fit_lift(opportunities(split_s["train"], w))
        vo = opportunities(split_s["validation"], w)
        ga, gb = per_session(vo, lift, False), per_session(vo, lift, True)
        mb = mean_gain(gb)
        print(f"| {w:g} | {sum(map(len, ga))} | {mean_gain(ga):+.4f} | {sum(map(len, gb))} | {mb:+.4f} |")
        if best is None or mb > best[1]:
            best = (w, mb)
    w = best[0]
    print(f"\nChosen W = {w:g} s (largest validation gain (b); ties would go to the smaller W)")

    train_o = opportunities(split_s["train"], w)
    lift, obs, exp = fit_lift(train_o)
    print("\n## Strongest train lifts at the chosen W (observed and expected counts)\n")
    print("| A | B | Observed | Expected from session base rates | Lift (add-1) |")
    print("| --- | --- | ---: | ---: | ---: |")
    pairs = [(lift[a, b], a, b) for a in range(K) for b in range(K)]
    top = sorted(pairs, reverse=True)[:8] + sorted(pairs)[:4]
    for lv, a, b in top:
        print(f"| {short[a]} | {short[b]} | {obs[a, b]:.0f} | {exp[a, b]:.1f} | {lv:.2f} |")
    off = [(lift[a, b], a, b) for a in range(K) for b in range(K) if a != b]
    print("\nStrongest off-diagonal (reply) lifts: " + "; ".join(
        f"{short[a]}->{short[b]} {lv:.2f} ({obs[a, b]:.0f} vs {exp[a, b]:.1f})" for lv, a, b in sorted(off, reverse=True)[:5]))
    print("Diagonal (self-repeat) lifts: " + "; ".join(f"{short[a]} {lift[a, a]:.2f}" for a in range(K)))

    rng = np.random.default_rng(SEED)
    test_s = split_s["test"]
    to = opportunities(test_s, w)
    ga, gb = per_session(to, lift, False), per_session(to, lift, True)
    obs_a, obs_b = mean_gain(ga), mean_gain(gb)
    ci_a, ci_b = bootstrap(ga, rng), bootstrap(gb, rng)

    null_rng = np.random.default_rng(SEED + 1)
    null = np.empty(N_NULL)
    for r in range(N_NULL):
        ks = [null_rng.permutation(s["k"]) for s in test_s]
        null[r] = mean_gain(per_session(opportunities(test_s, w, ks=ks), lift, True))
    pct = 100 * float(np.mean(null < obs_b))
    q975 = float(np.percentile(null, 97.5))

    lo_o = opportunities(test_s, w, local=True)
    lift_l, _, _ = fit_lift(opportunities(split_s["train"], w, local=True))
    gl = per_session(lo_o, lift_l, True)
    gl_sess = per_session(lo_o, lift, True)
    ci_l = bootstrap(gl, rng)

    print(f"\n## Test, scored once (W = {w:g} s, lifts from train)\n")
    print("| Score | Opportunities | Sessions | Mean gain, bits per opportunity | Session bootstrap 95% | Shuffle null median | Null 97.5th | Percentile below |")
    print("| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |")
    print(f"| (a) all, M1 vs M0 | {sum(map(len, ga))} | {sum(1 for x in ga if len(x))} | {obs_a:+.4f} | {fmt_ci(ci_a)} | | | |")
    print(f"| (b) replies, M1 vs M0 | {sum(map(len, gb))} | {sum(1 for x in gb if len(x))} | {obs_b:+.4f} | {fmt_ci(ci_b)} | "
          f"{np.median(null):+.4f} | {q975:+.4f} | {pct:.1f} |")
    print(f"| (b) replies, M0' x lift' vs M0' (stricter) | {sum(map(len, gl))} | {sum(1 for x in gl if len(x))} | "
          f"{mean_gain(gl):+.4f} | {fmt_ci(ci_l)} | | | |")
    print(f"| (b) replies, M0' x session lift vs M0' | {sum(map(len, gl_sess))} | | {mean_gain(gl_sess):+.4f} | | | | |")

    print("\n## Test reply pairs at the chosen W (B != A), with their summed gain (b)\n")
    print("| A | B | Test count | Expected under M0 (six other types) | Train lift | Sum gain (b) |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    cnt, sg, ex = np.zeros((K, K)), np.zeros((K, K)), np.zeros((K, K))
    for o, y in zip(to, gb):
        keep = o["a"] != o["b"]
        np.add.at(cnt, (o["a"][keep], o["b"][keep]), 1)
        np.add.at(sg, (o["a"][keep], o["b"][keep]), y)
        m = o["base"][keep].copy()
        m[np.arange(keep.sum()), o["a"][keep]] = 0
        np.add.at(ex, o["a"][keep], m / m.sum(1, keepdims=True))
    for a, b in sorted(((a, b) for a in range(K) for b in range(K) if cnt[a, b]), key=lambda t: -cnt[t]):
        print(f"| {short[a]} | {short[b]} | {cnt[a, b]:.0f} | {ex[a, b]:.1f} | {lift[a, b]:.2f} | {sg[a, b]:+.2f} |")
    ov = sum(int(((s["on"][opp_index(s, w) + 1] < s["off"][opp_index(s, w)]) & (s["k"][opp_index(s, w) + 1] != s["k"][opp_index(s, w)])).sum()) for s in test_s)
    print(f"\nTest reply opportunities where B starts before A ends: {ov} of {sum(map(len, gb))}")

    print("\n## Sensitivity, not part of the verdict: test (b) at the windows not chosen\n")
    print("| W (s) | Test reply opps | Gain (b), bits | Session bootstrap 95% |")
    print("| ---: | ---: | ---: | --- |")
    for w2 in WINDOWS:
        l2, _, _ = fit_lift(opportunities(split_s["train"], w2))
        g2 = per_session(opportunities(test_s, w2), l2, True)
        ci2 = ci_b if w2 == w else bootstrap(g2, np.random.default_rng(SEED + 2))
        print(f"| {w2:g}{' (chosen)' if w2 == w else ''} | {sum(map(len, g2))} | {mean_gain(g2):+.4f} | {fmt_ci(ci2)} |")

    print("\n## Per test session, (b) replies at the chosen W\n")
    print("| Session | Signature whistles | Opps | Reply opps | Mean gain (b) | Sum gain (b) |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    rows = [(s["name"], len(s["k"]), len(x), y) for s, x, y in zip(test_s, ga, gb) if len(x)]
    for name, n, na, y in sorted(rows, key=lambda r: -len(r[3])):
        mg = f"{y.mean():+.3f}" if len(y) else ""
        print(f"| {name} | {n} | {na} | {len(y)} | {mg} | {y.sum():+.2f} |")
    pos = sum(1 for r in rows if len(r[3]) and r[3].mean() > 0)
    nz = sum(1 for r in rows if len(r[3]))
    print(f"\nSessions with reply opportunities and mean gain (b) > 0: {pos} of {nz}")

    loo = []
    for i, s in enumerate(test_s):
        if len(gb[i]):
            loo.append((mean_gain(gb[:i] + gb[i + 1:]), s["name"]))
    loo.sort()
    print(f"Leave one test session out, gain (b): {loo[0][0]:+.4f} (without {loo[0][1]}) to "
          f"{loo[-1][0]:+.4f} (without {loo[-1][1]}); at or below 0 in {sum(1 for x, _ in loo if x <= 0)} of {len(loo)}")

    gap_table(d, sw)

    if obs_b > 0 and ci_b[0] > 0 and obs_b > q975:
        verdict = "supported"
    elif obs_b <= 0:
        verdict = "refuted"
    else:
        verdict = "inconclusive"
    print(f"\nRuntime {time.time() - t0:.1f} s")
    print(f"plan verdict: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
