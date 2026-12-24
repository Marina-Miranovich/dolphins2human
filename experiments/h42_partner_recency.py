"""H42 (T02): partner recency and next-type identity.

See h42-partner-recency-plan.md. Conditional on a different-type B starting
0.5-2.0 s after A offset and a partner P (most recent other type before A,
age <= 60 s), does a recency-weighted partner feature improve B identity
log-loss beyond transition habits, session-so-far shares and candidate
activity/recency? Train-fit, held-out scored once.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import log_softmax

SIG = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy",
       "SW_Yosefa"]
SHORT = [t[3:] for t in SIG]
SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
DAY_RE = re.compile(r"(\d{1,2})_([A-Za-z]{3})_(\d{4})")
SEED = 20261224
BAR = 0.05


def parse_day(session: str) -> str:
    m = DAY_RE.search(str(session))
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else str(session)


def build(labels: pd.DataFrame, lo: float, hi: float) -> pd.DataFrame:
    """Opportunities: partner P before A, first different-type B in window."""
    sig = labels[labels.label_name.isin(SIG)].sort_values(
        ["name", "onset", "offset", "label_name"]).reset_index(drop=True)
    rows, attr = [], Counter()
    for session, g in sig.groupby("name", sort=True):
        g = g.reset_index(drop=True)
        on, off, ty = (g.onset.to_numpy(float), g.offset.to_numpy(float),
                       g.label_name.to_numpy())
        split, day = g.split.iloc[0], parse_day(session)
        for i in range(len(g)):
            a = ty[i]
            attr[split, "a"] += 1
            # partner: most recent onset strictly before A onset, type != A
            partner, page = None, None
            for j in range(i - 1, -1, -1):
                if on[j] >= on[i]:
                    continue
                if ty[j] != a:
                    partner, page = ty[j], on[i] - on[j]
                    break
            if partner is None or page > 60:
                attr[split, "no_partner"] += 1
                continue
            b = None
            for j in range(len(g)):
                if ty[j] != a and off[i] + lo <= on[j] <= off[i] + hi:
                    if b is None or on[j] < on[b]:
                        b = j
            if b is None:
                attr[split, "no_b"] += 1
                continue
            intervening = int(((on > off[i]) & (on < on[b])).sum())
            rows.append(dict(split=split, session=session, day=day, a=a,
                             b=ty[b], partner=partner, partner_age=page,
                             a_on=on[i], a_off=off[i], b_on=on[b],
                             intervening=intervening, idx=i,
                             on=on, off=off, ty=ty))
            attr[split, "eligible"] += 1
    df = pd.DataFrame(rows)
    df.attrs["attrition"] = attr
    return df


def features(df: pd.DataFrame, trans: dict, tau: float | None) -> np.ndarray:
    """(n, 6, k) candidate features; tau None = baseline, else +partner."""
    out = []
    for r in df.itertuples():
        cands = [c for c in SIG if c != r.a]
        on, off, ty = r.on, r.off, r.ty
        prior = on < r.a_on
        total_prior = int(prior.sum())
        rows = []
        for c in cands:
            onehot = [1.0 if c == t else 0.0 for t in SIG]
            sess_count = int((prior & (ty == c)).sum())
            share = np.log((sess_count + 1) / (total_prior + 7))
            done = (ty == c) & (off <= r.a_off)
            age = r.a_off - off[done]
            cnt60 = int((age <= 60).sum())
            cnt10 = int((age <= 10).sum())
            rec = float(np.exp(-age.min() / 2)) if len(age) else 0.0
            row = [*onehot, trans[r.a, c], share, np.log1p(cnt60),
                   np.log1p(cnt10), rec, np.log1p(sess_count)]
            if tau is not None:
                w = 1.0 if tau == 0 else float(np.exp(-r.partner_age / tau))
                row.append(w if c == r.partner else 0.0)
            rows.append(row)
        out.append(rows)
    return np.asarray(out, dtype=float)


def fit(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    rows = np.arange(len(y))

    def objective(w):
        logp = log_softmax(x @ w, axis=1)
        resid = np.exp(logp)
        resid[rows, y] -= 1
        return (-logp[rows, y].sum() + 2 * (w @ w),
                np.einsum("ij,ijk->k", resid, x) + 4 * w)

    res = minimize(objective, np.zeros(x.shape[-1]), jac=True,
                   method="L-BFGS-B", options={"ftol": 1e-13, "gtol": 1e-8})
    if not res.success or np.max(np.abs(res.jac)) > 1e-4:
        raise RuntimeError(res.message)
    return res.x


def logp(x, w):
    return log_softmax(x @ w, axis=1)


def gains(df, xb, wb, xm, wm):
    y = np.array([[c for c in SIG if c != a].index(b)
                  for a, b in zip(df.a, df.b)])
    rows = np.arange(len(df))
    return (logp(xm, wm)[rows, y] - logp(xb, wb)[rows, y]) / np.log(2), y


def boot_ci(values, groups, rng, n=10000):
    df = pd.DataFrame({"v": values, "g": groups})
    agg = df.groupby("g").v.agg(["sum", "count"])
    sums, counts = agg["sum"].to_numpy(), agg["count"].to_numpy()
    idx = rng.integers(0, len(agg), size=(n, len(agg)))
    means = sums[idx].sum(1) / counts[idx].sum(1)
    return np.percentile(means, [2.5, 97.5])


def recount(labels: pd.DataFrame) -> dict:
    """Independent plain-loop recount of held-out eligibility/partner hits."""
    sig = labels[labels.label_name.isin(SIG)]
    n = hits = sessions = 0
    seen = set()
    for _, g in sig.groupby("name"):
        rows = sorted(g.itertuples(), key=lambda r: (r.onset, r.offset))
        for i, r in enumerate(rows):
            if r.split == "train":
                continue
            partner = None
            for q in reversed(rows[:i]):
                if q.onset < r.onset and q.label_name != r.label_name:
                    partner = q
                    break
            if partner is None or r.onset - partner.onset > 60:
                continue
            cand = [q for q in rows if q.label_name != r.label_name
                    and r.offset + 0.5 <= q.onset <= r.offset + 2.0]
            if not cand:
                continue
            b = min(cand, key=lambda q: q.onset)
            n += 1
            hits += int(b.label_name == partner.label_name)
            seen.add(r.name)
    return dict(n=n, hits=hits, sessions=len(seen))


def main() -> None:
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    args = ap.parse_args()
    path = Path(args.export) / "labels.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == SHA, digest
    labels = pd.read_csv(path)
    print(f"labels.csv sha256 OK; rows {len(labels)}")

    df = build(labels, 0.5, 2.0)
    print("attrition:", dict(sorted(df.attrs["attrition"].items())))
    train = df[df.split == "train"].reset_index(drop=True)
    held = df[df.split != "train"].reset_index(drop=True)
    print(f"train eligible {len(train)} ({train.session.nunique()} sessions); "
          f"held-out {len(held)} ({held.session.nunique()} sessions, "
          f"{held.day.nunique()} days; val {(held.split=='validation').sum()}, "
          f"test {(held.split=='test').sum()})")
    print("held-out B==partner:", int((held.b == held.partner).sum()),
          f"({(held.b == held.partner).mean():.3f}); partner age median "
          f"{held.partner_age.median():.2f}s")

    counts = Counter(zip(train.a, train.b))
    totals = Counter(train.a)
    trans = {(a, c): float(np.log((counts[a, c] + 1) / (totals[a] + 6)))
             for a in SIG for c in SIG if c != a}
    ytr = np.array([[c for c in SIG if c != a].index(b)
                    for a, b in zip(train.a, train.b)])
    xb_tr, xm_tr = features(train, trans, None), features(train, trans, 10.0)
    wb, wm = fit(xb_tr, ytr), fit(xm_tr, ytr)
    print(f"partner coefficient (train fit): {wm[-1]:+.4f}")

    xb, xm = features(held, trans, None), features(held, trans, 10.0)
    g, y = gains(held, xb, wb, xm, wm)
    rng = np.random.default_rng(SEED)
    ci_s = boot_ci(g, held.session.to_numpy(), rng)
    ci_d = boot_ci(g, held.day.to_numpy(), rng)
    print(f"PRIMARY gain {g.mean():+.4f} bits/opp; session CI "
          f"[{ci_s[0]:+.4f},{ci_s[1]:+.4f}]; day CI [{ci_d[0]:+.4f},"
          f"{ci_d[1]:+.4f}]; total {g.sum():+.2f} bits")
    for split in ["validation", "test"]:
        m = (held.split == split).to_numpy()
        print(f"  {split}: n={m.sum()} gain {g[m].mean():+.4f}")
    # leave-one-session-out
    loo = [g[held.session.to_numpy() != s].mean()
           for s in held.session.unique()]
    print(f"  leave-one-session-out gain range [{min(loo):+.4f},{max(loo):+.4f}]")

    # shuffled partner control (within session, fallback within A type)
    base_lp = logp(xb, wb)[np.arange(len(held)), y]
    shuffled = []
    partner_arr = held.partner.to_numpy().copy()
    for _ in range(1000):
        perm = partner_arr.copy()
        for s, idx in held.groupby("session").groups.items():
            idx = np.asarray(idx)
            if len(idx) > 1:
                perm[idx] = rng.permutation(perm[idx])
        # sessions with one opp: shuffle within A type globally
        single = held.groupby("session").size()
        singles = held[held.session.isin(single[single == 1].index)]
        for a, idx in singles.groupby("a").groups.items():
            idx = np.asarray(idx)
            if len(idx) > 1:
                perm[idx] = rng.permutation(perm[idx])
        fake = held.copy()
        fake["partner"] = perm
        xf = features(fake, trans, 10.0)
        gf = (logp(xf, wm)[np.arange(len(held)), y] - base_lp) / np.log(2)
        shuffled.append(gf.mean())
    shuffled = np.asarray(shuffled)
    pct = float((shuffled < g.mean()).mean() * 100)
    print(f"shuffled-partner gain: median {np.median(shuffled):+.4f}, "
          f"97.5th {np.percentile(shuffled, 97.5):+.4f}; observed at "
          f"{pct:.1f}th percentile")

    # placebo window (5,10] s
    pdf = build(labels, 5.0 + 1e-9, 10.0)
    pheld = pdf[pdf.split != "train"].reset_index(drop=True)
    pg, _ = gains(pheld, features(pheld, trans, None), wb,
                  features(pheld, trans, 10.0), wm)
    print(f"placebo (5,10]s: n={len(pheld)} gain {pg.mean():+.4f} bits/opp; "
          f"B==partner {(pheld.b == pheld.partner).mean():.3f}")

    # sensitivities: tau variants refit on train
    for tau, name in [(2.0, "tau=2"), (30.0, "tau=30"), (0, "indicator")]:
        w_t = fit(features(train, trans, tau), ytr)
        g_t, _ = gains(held, xb, wb, features(held, trans, tau), w_t)
        print(f"sensitivity {name}: coef {w_t[-1]:+.4f}, gain {g_t.mean():+.4f}")

    # pair exclusions + clean turn (frozen predictions, subsets)
    def subset(mask, name):
        m = mask.to_numpy()
        print(f"{name}: n={m.sum()} gain {g[m].mean():+.4f}" if m.sum()
              else f"{name}: n=0")
    pair = [frozenset((a, b)) for a, b in zip(held.a, held.b)]
    subset(pd.Series([p != frozenset(("SW_Nana", "SW_Yosefa")) for p in pair]),
           "exclude Nana/Yosefa")
    subset(pd.Series([p != frozenset(("SW_Neo", "SW_Dana")) for p in pair]),
           "exclude Neo/Dana")
    subset(pd.Series([p not in (frozenset(("SW_Nana", "SW_Yosefa")),
                                frozenset(("SW_Neo", "SW_Dana")))
                      for p in pair]), "exclude both pairs")
    subset(held.intervening == 0, "clean turn (no intervening signature)")
    for lo, hi in [(0, 2), (2, 10), (10, 60)]:
        subset((held.partner_age > lo) & (held.partner_age <= hi)
               if lo else held.partner_age <= hi,
               f"partner age ({lo},{hi}]s")

    # accuracy / calibration
    pb, pm = np.exp(logp(xb, wb)), np.exp(logp(xm, wm))
    rows = np.arange(len(held))
    print(f"top-1 accuracy baseline {(pb.argmax(1) == y).mean():.3f} vs "
          f"partner {(pm.argmax(1) == y).mean():.3f}; mean P(actual B) "
          f"{pb[rows, y].mean():.3f} vs {pm[rows, y].mean():.3f}")
    onehot = np.zeros_like(pb); onehot[rows, y] = 1
    print(f"Brier baseline {((pb-onehot)**2).sum(1).mean():.4f} vs partner "
          f"{((pm-onehot)**2).sum(1).mean():.4f}")
    p_idx = np.array([[c for c in SIG if c != a].index(p)
                      for a, p in zip(held.a, held.partner)])
    print(f"observed B==partner {(held.b == held.partner).mean():.3f}; mean "
          f"predicted P(B=partner) baseline {pb[rows, p_idx].mean():.3f} vs "
          f"partner model {pm[rows, p_idx].mean():.3f}")
    conf = pm.max(1); correct = (pm.argmax(1) == y).astype(float)
    for lo, hi in [(0, .25), (.25, .4), (.4, .6), (.6, 1.01)]:
        m = (conf >= lo) & (conf < hi)
        if m.sum():
            print(f"  calibration max-prob [{lo},{hi}): n={m.sum()} "
                  f"mean conf {conf[m].mean():.3f} accuracy {correct[m].mean():.3f}")
    by_a = held.assign(g=g).groupby("a").g.agg(["count", "mean"])
    print("gain by A type:\n", by_a.round(4).to_string())
    worst = held.assign(g=g).nsmallest(5, "g")[["session", "a", "partner", "b", "g"]]
    print("counterexamples (largest losses):\n", worst.round(3).to_string(index=False))

    rc = recount(labels)
    ok = (rc["n"] == len(held)
          and rc["hits"] == int((held.b == held.partner).sum())
          and rc["sessions"] == held.session.nunique())
    print(f"independent recount: {rc} -> {'PASS' if ok else 'FAIL'}")
    assert ok

    if len(held) < 80 or held.session.nunique() < 25:
        verdict = "inconclusive"
        print("abstention: too few held-out opportunities/sessions")
    elif g.mean() >= BAR and ci_s[0] > 0 and pct > 97.5:
        verdict = "supported"
    elif ci_s[1] < BAR:
        verdict = "failed"
    else:
        verdict = "inconclusive"
    print(f"runtime_s {time.time() - t0:.1f}")
    print(f"plan verdict: {verdict}")


if __name__ == "__main__":
    main()
