"""H11: when and where do OpenWhistle's non-signature whistles happen?

Needs numpy; matplotlib only for --figures. Spectrograms and the sign test
are written out in numpy, so no scipy is needed.
Reads labels.csv and the wav clips of the OpenWhistle classification,
unbalanced config (S01). Plan: experiments/h11-non-signature-context-plan.md,
committed before any session table, neighbor table or spectrogram was made.
No classifier, embedding or trained model; f0.csv is not read.

    python3 -I experiments/h11_non_signature_context.py "$D" --figures assets/figures/h11

where $D is the folder holding labels.csv and train/ validation/ test/.

Steps, fixed in the plan unless marked "choice" (choices written here before
the first run of the statistics):

1. One row of labels.csv is one labeled whistle. Session = `name`. NSW =
   label_name NSW_1, NSW_2 or NSW_3; SW = the seven SW_* types. All 8,354
   whistles and all 261 sessions, all three published splits together
   (nothing is fitted, so there is nothing to split).
2. Concentration. T1 = share of all NSWs that fall in the top 20% of sessions
   ranked by NSW count. Choice: top 20% = the round(0.2 * sessions) sessions
   with the most NSWs (52 of 261); ties at the cut do not change the sum.
   T2 = variance (population, ddof 0) of the per-session NSW share (NSW /
   labeled whistles in that session). Null: keep every session's total of
   labeled whistles and permute the NSW/SW indicator across all whistles of
   the dataset, 2,000 times. Concentrated if both T1 and T2 are above the
   null 97.5th percentile.
3. Local density. For each whistle, n10 = other labeled whistles of the same
   session whose onset is within +-10 s of its onset (inclusive), and k10 =
   distinct label_name values among them. Per qualifying session (at least
   one NSW and one SW), median n10 of its NSWs vs median n10 of its SWs.
   Choice: the verdict uses n10; k10 is reported with the same rule beside it.
   Choice: "higher in at least 65%" counts ties as not higher and divides by
   all qualifying sessions; the sign test drops ties and is an exact
   two-sided binomial test at 0.5.
4. Coverage check (rival a). Rate = labeled whistles per minute of recording
   (total / recording_duration * 60). Sessions with and without NSW are
   compared by median rate, with a permutation p for the difference of
   medians (2,000 shuffles of the with/without flag; choice). Then step 2 is
   repeated inside each quartile of sessions by rate. Choice: inside a
   quartile the null permutes the NSW indicator among that quartile's
   whistles only (keeps the quartile's NSW total); top 20% = round(0.2 * n)
   sessions of the quartile. A quartile "holds" if both statistics are above
   its null 97.5th percentile. Choice: quartile edges from numpy percentiles
   of the 261 session rates; a session on an edge goes to the lower quartile.
5. Verdict. Supported if (2) and (3) both hold and (2) holds in at least 3 of
   4 quartiles. Refuted if neither (2) nor (3) holds. Otherwise inconclusive.
6. Described, not in the verdict:
   - time of day (session start hour from the name) and month tables;
   - nearest labeled neighbor of each NSW (choice: smallest |onset
     difference| to any other labeled whistle in the session, either side,
     any type; ties go to the earlier one), tallied by neighbor type, beside a
     null that keeps the focal NSW type's whistles fixed and permutes the
     label_name of every other whistle within its session (1,000 times);
   - the same concentration test (step 2) for every label type, so the NSW
     result can be read against the signature types (exploratory);
   - figures: per-session NSW counts vs the null, time of day, one dense
     session timeline, and spectrogram contact sheets.
7. Spectrograms (for reading by eye; hand codes are in
   experiments/h11-nsw-reading.csv). Choice: a numpy STFT, periodic Hann window
   512 samples (11.6 ms), hop 128 (2.9 ms), dB relative to each clip's
   maximum, shown from -60 to 0 dB, 0 to 22.05 kHz, 0 to 2.3 s
   [revised after looking at the first sheets, before any hand code: each
   frame minus its median over frequency (flattens click columns), dB re the
   clip maximum above 3 kHz, shown from -35 to 0 dB, 16 tiles per sheet in 4
   columns; the first version was too noisy and small to read] (the longest
   clip is 2.21 s), the same axes on every tile. Choice: sheets show all
   NSW_2 (27) and all NSW_3 (45) clips, 48 NSW_1 clips drawn at random with
   the seed, and 6 random clips of each signature type.

Percentile = share of null replicates strictly below the observed value, in
percent.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import re
import sys
from collections import Counter, defaultdict

import numpy as np

SEED = 20261222
SHA256 = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
N_NULL = 2000
N_NEIGHBOR_NULL = 1000
WINDOW = 10.0
NSW = ("NSW_1", "NSW_2", "NSW_3")
SW = ("SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy", "SW_Yosefa")
MONTHS = {"Nov": 11, "Dec": 12, "Jan": 1, "Feb": 2, "Mar": 3}
CREDIT = "Data: OpenWhistle (Mustun et al. 2026), CC BY 4.0"


def session_start(name: str) -> tuple[int, int, int]:
    """(month, day, hour) from a session name; hour is the recording start."""
    m = re.fullmatch(r"Exp_(\d\d)_([A-Z][a-z]{2})_(\d{4})_(\d\d)(\d\d)(am|pm)", name)
    if m:
        return MONTHS[m.group(2)], int(m.group(1)), int(m.group(4))
    m = re.fullmatch(r"(\d\d)-(\d\d)-(\d\d)-(\d\d)(\d\d)", name)  # 13-11-19-1221
    if m:
        return int(m.group(2)), int(m.group(1)), int(m.group(4))
    raise ValueError(name)


def load(data_dir: str) -> list[dict]:
    path = os.path.join(data_dir, "labels.csv")
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    if digest != SHA256:
        sys.exit(f"labels.csv sha256 {digest} does not match {SHA256}")
    rows = list(csv.DictReader(open(path, newline="")))
    for r in rows:
        r["onset"] = float(r["onset"])
        r["recording_duration"] = float(r["recording_duration"])
        r["is_nsw"] = r["label_name"] in NSW
    return rows


def pct(obs: float, null: np.ndarray) -> float:
    return 100.0 * float(np.mean(null < obs))


def concentration(sess_idx: np.ndarray, flag: np.ndarray, n_sess: int):
    """T1 (top-20% share) and T2 (variance of per-session share)."""
    totals = np.bincount(sess_idx, minlength=n_sess)
    counts = np.bincount(sess_idx, weights=flag, minlength=n_sess)
    k = int(round(0.2 * n_sess))
    t1 = np.sort(counts)[::-1][:k].sum() / max(counts.sum(), 1)
    t2 = np.var(counts / totals)
    return t1, t2, counts


def concentration_test(sess_idx, flag, n_sess, rng, n_null=N_NULL):
    t1, t2, counts = concentration(sess_idx, flag, n_sess)
    null1 = np.empty(n_null)
    null2 = np.empty(n_null)
    null_counts = np.empty((n_null, n_sess))
    for i in range(n_null):
        a, b, c = concentration(sess_idx, rng.permutation(flag), n_sess)
        null1[i], null2[i], null_counts[i] = a, b, c
    return dict(t1=t1, t2=t2, null1=null1, null2=null2, counts=counts,
                null_counts=null_counts,
                holds=t1 > np.percentile(null1, 97.5) and t2 > np.percentile(null2, 97.5))


def show_conc(label: str, res: dict) -> None:
    n1, n2 = res["null1"], res["null2"]
    print(f"  {label}: T1 top-20% share {res['t1']:.3f} (null median {np.median(n1):.3f}, "
          f"97.5th {np.percentile(n1, 97.5):.3f}, percentile {pct(res['t1'], n1):.1f}); "
          f"T2 share variance {res['t2']:.5f} (null median {np.median(n2):.5f}, "
          f"97.5th {np.percentile(n2, 97.5):.5f}, percentile {pct(res['t2'], n2):.1f}); "
          f"holds: {'yes' if res['holds'] else 'no'}")


def local_density(by_sess: dict) -> None:
    for rs in by_sess.values():
        on = np.array([r["onset"] for r in rs])
        for i, r in enumerate(rs):
            near = np.flatnonzero(np.abs(on - on[i]) <= WINDOW)
            near = near[near != i]
            r["n10"] = len(near)
            r["k10"] = len({rs[j]["label_name"] for j in near})


def binom_two_sided(k: int, n: int) -> float:
    """Exact two-sided binomial test at 0.5 (sum of outcomes no more likely than k)."""
    from math import comb
    probs = [comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(q for q in probs if q <= probs[k] * (1 + 1e-9)))


def sign_rule(by_sess: dict, key: str):
    higher = lower = tie = 0
    per = []
    for name, rs in sorted(by_sess.items()):
        a = [r[key] for r in rs if r["is_nsw"]]
        b = [r[key] for r in rs if not r["is_nsw"]]
        if not a or not b:
            continue
        ma, mb = float(np.median(a)), float(np.median(b))
        per.append((name, len(a), len(b), ma, mb))
        higher += ma > mb
        lower += ma < mb
        tie += ma == mb
    n = higher + lower + tie
    p = binom_two_sided(higher, higher + lower) if higher + lower else 1.0
    share = higher / n if n else 0.0
    return dict(higher=higher, lower=lower, tie=tie, n=n, share=share, p=p,
                holds=share >= 0.65 and p < 0.05, per=per)


def nearest_neighbors(by_sess, focal, labels_of):
    """Counter of the nearest other whistle's label, for whistles whose label is focal."""
    out = Counter()
    for name, rs in by_sess.items():
        on = np.array([r["onset"] for r in rs])
        if len(rs) < 2:
            continue
        lab = labels_of[name]
        for i in np.flatnonzero(lab == focal):
            d = np.abs(on - on[i])
            d[i] = np.inf
            j = int(np.flatnonzero(d == d.min())[0])  # rs sorted by onset: earlier wins
            out[lab[j]] += 1
    return out


def neighbor_table(by_sess, rng):
    base = {n: np.array([r["label_name"] for r in rs]) for n, rs in by_sess.items()}
    types = NSW + SW
    print("\nNearest labeled neighbor of each NSW (observed vs null mean, percentile; "
          "null keeps the focal type fixed and permutes all other labels within session):")
    print("  focal  | " + " | ".join(t.replace("SW_", "") for t in types))
    tables = {}
    for focal in NSW:
        obs = nearest_neighbors(by_sess, focal, base)
        nulls = np.zeros((N_NEIGHBOR_NULL, len(types)))
        for k in range(N_NEIGHBOR_NULL):
            perm = {}
            for n, lab in base.items():
                lab2 = lab.copy()
                other = np.flatnonzero(lab != focal)
                lab2[other] = rng.permutation(lab[other])
                perm[n] = lab2
            c = nearest_neighbors(by_sess, focal, perm)
            nulls[k] = [c[t] for t in types]
        cells = []
        for j, t in enumerate(types):
            cells.append(f"{obs[t]} vs {nulls[:, j].mean():.1f} ({pct(obs[t], nulls[:, j]):.0f})")
        tables[focal] = (obs, nulls)
        print(f"  {focal}  | " + " | ".join(cells))
    return tables


def self_neighbors(by_sess, rng) -> None:
    """Exploratory: share of whistles whose nearest labeled neighbor has the same label,
    against a null that permutes all labels within each session (1,000 times)."""
    base = {n: np.array([r["label_name"] for r in rs]) for n, rs in by_sess.items()}
    types = NSW + SW

    def same(labels_of):
        out = Counter()
        for name, rs in by_sess.items():
            if len(rs) < 2:
                continue
            on = np.array([r["onset"] for r in rs])
            lab = labels_of[name]
            d = np.abs(on[:, None] - on[None, :])
            np.fill_diagonal(d, np.inf)
            j = d.argmin(1)  # first minimum = earlier onset
            for t, u in zip(lab, lab[j]):
                out[t, t == u] += 1
        return out

    obs = same(base)
    nulls = np.zeros((N_NEIGHBOR_NULL, len(types)))
    for k in range(N_NEIGHBOR_NULL):
        c = same({n: rng.permutation(lab) for n, lab in base.items()})
        nulls[k] = [c[t, True] for t in types]
    print("\nExploratory: whistles whose nearest labeled neighbor has the same label "
          "(null: all labels permuted within session, 1,000 times)")
    for j, t in enumerate(types):
        n = obs[t, True] + obs[t, False]
        print(f"  {t}: {obs[t, True]} of {n} ({obs[t, True] / n:.3f}); null mean "
              f"{nulls[:, j].mean():.1f} ({nulls[:, j].mean() / n:.3f}), 97.5th "
              f"{np.percentile(nulls[:, j], 97.5):.0f}, percentile {pct(obs[t, True], nulls[:, j]):.1f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--figures", help="folder for PNG figures")
    ap.add_argument("--peaks", action="store_true",
                    help="exploratory spectral-peak start/end summary (reads about 1,430 wavs)")
    args = ap.parse_args()
    rng = np.random.default_rng(SEED)

    rows = load(args.data_dir)
    rows.sort(key=lambda r: (r["name"], r["onset"]))
    by_sess = defaultdict(list)
    for r in rows:
        by_sess[r["name"]].append(r)
    names = sorted(by_sess)
    sidx = {n: i for i, n in enumerate(names)}
    sess_idx = np.array([sidx[r["name"]] for r in rows])
    flag = np.array([r["is_nsw"] for r in rows], dtype=float)
    n_sess = len(names)
    lab_counts = Counter(r["label_name"] for r in rows)
    print(f"labels.csv sha256 ok; {len(rows)} labeled whistles in {n_sess} sessions; "
          f"NSW {int(flag.sum())} (" + ", ".join(f"{t} {lab_counts[t]}" for t in NSW) + ")")

    # (1) concentration
    print("\n(1) Concentration across sessions (null: NSW/SW labels permuted across all "
          f"whistles, session totals kept, {N_NULL} replicates)")
    conc = concentration_test(sess_idx, flag, n_sess, rng)
    show_conc("all NSW", conc)
    counts = conc["counts"]
    k = int(round(0.2 * n_sess))
    print(f"  sessions with at least one NSW: {int((counts > 0).sum())} of {n_sess} "
          f"(null median {np.median((conc['null_counts'] > 0).sum(1)):.0f}); "
          f"top {k} sessions hold {int(np.sort(counts)[::-1][:k].sum())} of {int(counts.sum())} NSWs")
    top = sorted(((int(counts[sidx[n]]), len(by_sess[n]), n) for n in names), reverse=True)[:8]
    print("  top sessions (NSW / labeled):", "; ".join(f"{n} {a}/{b}" for a, b, n in top))

    print("\n  Same test per label type (exploratory, for comparison):")
    per_type = {}
    for t in NSW + SW:
        f = np.array([r["label_name"] == t for r in rows], dtype=float)
        per_type[t] = concentration_test(sess_idx, f, n_sess, rng, n_null=1000)
        show_conc(f"{t} (n={lab_counts[t]})", per_type[t])

    # (2) local density
    local_density(by_sess)
    print(f"\n(2) Local density: other labeled whistles starting within +-{WINDOW:.0f} s")
    nsw_n = [r["n10"] for r in rows if r["is_nsw"]]
    sw_n = [r["n10"] for r in rows if not r["is_nsw"]]
    print(f"  pooled medians: NSW n10 {np.median(nsw_n):.1f}, SW n10 {np.median(sw_n):.1f}; "
          f"NSW k10 {np.median([r['k10'] for r in rows if r['is_nsw']]):.1f}, "
          f"SW k10 {np.median([r['k10'] for r in rows if not r['is_nsw']]):.1f}")
    dens = {}
    for key in ("n10", "k10"):
        s = sign_rule(by_sess, key)
        dens[key] = s
        print(f"  {key} per-session medians, {s['n']} sessions with NSW and SW: NSW higher in "
              f"{s['higher']}, lower in {s['lower']}, tied in {s['tie']} "
              f"(share higher {s['share']:.3f}, need 0.65); sign test two-sided p = {s['p']:.4f}; "
              f"{'holds' if s['holds'] else 'does not hold'}{' (verdict measure)' if key == 'n10' else ''}")
    for t in NSW:
        a = [r["n10"] for r in rows if r["label_name"] == t]
        print(f"  {t}: median n10 {np.median(a):.1f}, mean {np.mean(a):.2f}, n {len(a)}")

    # coverage
    print("\nCoverage check (rival a): labeled whistles per minute of recording")
    rate = np.array([len(by_sess[n]) / by_sess[n][0]["recording_duration"] * 60 for n in names])
    has = counts > 0
    diff = np.median(rate[has]) - np.median(rate[~has])
    null_d = np.empty(N_NULL)
    for i in range(N_NULL):
        h = rng.permutation(has)
        null_d[i] = np.median(rate[h]) - np.median(rate[~h])
    p_cov = float(np.mean(np.abs(null_d) >= abs(diff)))
    print(f"  sessions with NSW: {int(has.sum())}, median {np.median(rate[has]):.3f}/min "
          f"(IQR {np.percentile(rate[has], 25):.3f} to {np.percentile(rate[has], 75):.3f}); "
          f"without: {int((~has).sum())}, median {np.median(rate[~has]):.3f}/min "
          f"(IQR {np.percentile(rate[~has], 25):.3f} to {np.percentile(rate[~has], 75):.3f}); "
          f"difference {diff:.3f}, permutation two-sided p = {p_cov:.4f}")
    rho = np.corrcoef(np.argsort(np.argsort(rate)), np.argsort(np.argsort(counts / [len(by_sess[n]) for n in names])))[0, 1]
    print(f"  Spearman correlation of session rate with session NSW share: {rho:.3f}")
    span = np.array([max(r["onset"] for r in by_sess[n]) / by_sess[n][0]["recording_duration"] for n in names])
    print(f"  exploratory: last labeled onset as a share of the recording, median {np.median(span[has]):.2f} "
          f"in sessions with NSW, {np.median(span[~has]):.2f} without; sessions whose labels stop "
          f"before half the recording: {int((span < 0.5).sum())} of {n_sess}")
    edges = np.percentile(rate, [25, 50, 75])
    quart = np.searchsorted(edges, rate, side="left")  # on an edge -> lower quartile
    q_hold = 0
    quart_res = []
    for q in range(4):
        sess_q = np.flatnonzero(quart == q)
        keep = np.isin(sess_idx, sess_q)
        remap = {s: i for i, s in enumerate(sess_q)}
        si = np.array([remap[s] for s in sess_idx[keep]])
        res = concentration_test(si, flag[keep], len(sess_q), rng)
        quart_res.append(res)
        q_hold += res["holds"]
        lo = rate[sess_q].min()
        hi = rate[sess_q].max()
        show_conc(f"quartile {q + 1} ({len(sess_q)} sessions, {lo:.3f} to {hi:.3f}/min, "
                  f"{int(flag[keep].sum())} NSW of {int(keep.sum())})", res)
    print(f"  concentration holds in {q_hold} of 4 quartiles (need 3)")

    # time of day and month
    print("\nNSW share by session start hour (recording start, from the session name)")
    print("  hour | sessions | sessions with NSW | labeled | NSW | NSW share | NSW_1 | NSW_2 | NSW_3")
    starts = {n: session_start(n) for n in names}
    hour_rows = []
    for h in sorted({s[2] for s in starts.values()}):
        ss = [n for n in names if starts[n][2] == h]
        rs = [r for n in ss for r in by_sess[n]]
        c = Counter(r["label_name"] for r in rs)
        nn = sum(c[t] for t in NSW)
        hour_rows.append((h, len(ss), sum(any(r["is_nsw"] for r in by_sess[n]) for n in ss), len(rs), nn))
        print(f"  {h:02d} | {len(ss)} | {hour_rows[-1][2]} | {len(rs)} | {nn} | {nn / len(rs):.3f} | "
              f"{c['NSW_1']} | {c['NSW_2']} | {c['NSW_3']}")
    h15 = [n for n in names if starts[n][2] == 15]
    print(f"  exploratory, not planned: sessions starting at 15 h have NSW in "
          f"{sum(counts[sidx[n]] > 0 for n in h15)} of {len(h15)}, other sessions in "
          f"{sum(counts[sidx[n]] > 0 for n in names if n not in h15)} of {n_sess - len(h15)}")
    print("\nNSW share by month")
    print("  month | sessions | sessions with NSW | labeled | NSW | NSW share | NSW_1 | NSW_2 | NSW_3")
    for m in (11, 12, 1, 2, 3):
        ss = [n for n in names if starts[n][0] == m]
        rs = [r for n in ss for r in by_sess[n]]
        c = Counter(r["label_name"] for r in rs)
        nn = sum(c[t] for t in NSW)
        print(f"  {m:02d} | {len(ss)} | {sum(any(r['is_nsw'] for r in by_sess[n]) for n in ss)} | "
              f"{len(rs)} | {nn} | {nn / len(rs):.3f} | {c['NSW_1']} | {c['NSW_2']} | {c['NSW_3']}")
    print("\nSessions and days per NSW type")
    for t in NSW:
        ss = sorted({r["name"] for r in rows if r["label_name"] == t})
        days = sorted({starts[n][:2] for n in ss})
        print(f"  {t}: {lab_counts[t]} whistles in {len(ss)} sessions on {len(days)} days; "
              f"largest session share {max(sum(r['label_name'] == t for r in by_sess[n]) for n in ss) / lab_counts[t]:.2f}")

    tables = neighbor_table(by_sess, rng)
    print("  (cells for the focal type itself are fixed by this null, so their percentile is not informative)")
    self_neighbors(by_sess, rng)

    print("\nVerdict by the plan's rules")
    c1, c2 = conc["holds"], dens["n10"]["holds"]
    print(f"  (1) concentration: {'holds' if c1 else 'does not hold'}; (2) density: "
          f"{'holds' if c2 else 'does not hold'}; quartiles holding: {q_hold} of 4")
    if c1 and c2 and q_hold >= 3:
        verdict = "supported"
    elif not c1 and not c2:
        verdict = "refuted"
    else:
        verdict = "inconclusive"
    print(f"  VERDICT: {verdict}")

    if args.peaks:
        peak_summary(args.data_dir, rows)
    if args.figures:
        figures(args, rows, by_sess, names, conc, quart_res, hour_rows, starts)


def peak_track(path: str):
    """Our own spectral-peak contour: per frame, the strongest bin from 3 to 22 kHz,
    kept where it is within 15 dB of the clip maximum. Second version: each frequency
    row minus its median over time first (the first version, without it, followed
    steady 3 to 6 kHz noise bands: SW_Nana came out flat). Returns kHz values or None."""
    f, t, db, sr = spectrogram(path)
    band = f >= 3000
    sub = db[band]
    sub = sub - np.median(sub, axis=1, keepdims=True)  # second version: remove steady noise bands
    sub -= sub.max()
    keep = sub.max(0) >= -15
    if keep.sum() < 5:
        return None
    return f[band][sub.argmax(0)][keep] / 1000


def peak_summary(data_dir: str, rows) -> None:
    """Exploratory, written after the hand codes: start and end of the peak track
    (median of its first and last three kept frames), by type: every NSW clip and
    100 seeded random clips of each signature type (reading all 8,354 clips from
    the network folder took too long)."""
    rng = np.random.default_rng(SEED + 1)
    print("\nExploratory peak tracks (all NSW clips, 100 random clips per signature type; "
          "done after the hand codes; "
          "falls / rises = end below / above start by more than 2 kHz)")
    print("  type | clips | tracked | median start kHz | median end kHz | falls | rises | median duration s")
    for t in NSW + SW:
        rs = [r for r in rows if r["label_name"] == t]
        if t in SW:
            rs = [rs[i] for i in sorted(rng.choice(len(rs), min(100, len(rs)), replace=False))]
        st, en = [], []
        for r in rs:
            tr = peak_track(os.path.join(data_dir, r["split"], f"{int(r['index']):06d}.wav"))
            if tr is not None:
                st.append(np.median(tr[:3]))
                en.append(np.median(tr[-3:]))
        st, en = np.array(st), np.array(en)
        dur = np.median([float(r["duration"]) for r in rs])
        print(f"  {t} | {len(rs)} | {len(st)} | {np.median(st):.1f} | {np.median(en):.1f} | "
              f"{np.mean(en < st - 2):.2f} | {np.mean(en > st + 2):.2f} | {dur:.2f}")


def figures(args, rows, by_sess, names, conc, quart_res, hour_rows, starts) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(args.figures, exist_ok=True)

    # per-session NSW counts, sorted, vs null band
    counts = np.sort(conc["counts"])[::-1]
    nc = np.sort(conc["null_counts"], axis=1)[:, ::-1]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = np.arange(1, len(counts) + 1)
    ax.fill_between(x, np.percentile(nc, 2.5, 0), np.percentile(nc, 97.5, 0), color="0.8",
                    label="null 2.5th to 97.5th (labels permuted, session totals kept)")
    ax.plot(x, np.median(nc, 0), color="0.4", lw=1, label="null median")
    ax.plot(x, counts, color="C3", lw=1.6, label="observed")
    ax.axvline(round(0.2 * len(counts)) + 0.5, color="k", ls=":", lw=1)
    ax.set_xlim(0, 120)
    ax.set_xlabel("session rank by NSW count (first 120 of 261)")
    ax.set_ylabel("NSW whistles in session")
    ax.set_title("H11: non-signature whistles per session, sorted, vs null")
    ax.legend(frameon=False, fontsize=8)
    fig.text(0.99, 0.01, CREDIT, ha="right", fontsize=7, color="0.4")
    fig.tight_layout()
    fig.savefig(os.path.join(args.figures, "session-counts-vs-null.png"), dpi=90)
    plt.close(fig)

    # time of day
    fig, ax = plt.subplots(figsize=(8, 3.8))
    hrs = [h for h, *_ in hour_rows]
    share = [nn / lab for h, s, sw, lab, nn in hour_rows]
    ax.bar(range(len(hrs)), share, color="C0")
    for i, (h, s, sw, lab, nn) in enumerate(hour_rows):
        ax.text(i, share[i] + 0.004, f"{nn}/{lab}\n{s} sess", ha="center", fontsize=7)
    ax.set_xticks(range(len(hrs)), [f"{h:02d}" for h in hrs])
    ax.set_xlabel("session start hour (local clock in the session name)")
    ax.set_ylabel("NSW share of labeled whistles")
    ax.set_ylim(0, max(share) * 1.35)
    ax.set_title("H11: non-signature share by recording start hour")
    fig.text(0.99, 0.01, CREDIT, ha="right", fontsize=7, color="0.4")
    fig.tight_layout()
    fig.savefig(os.path.join(args.figures, "time-of-day.png"), dpi=90)
    plt.close(fig)

    # densest NSW session timeline
    best = max(names, key=lambda n: sum(r["is_nsw"] for r in by_sess[n]))
    rs = by_sess[best]
    types = NSW + SW
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for j, t in enumerate(types):
        on = [r["onset"] / 60 for r in rs if r["label_name"] == t]
        ax.scatter(on, [j] * len(on), s=12, marker="|" if t in SW else "o",
                   color="C3" if t in NSW else "C0", lw=1.2)
    ax.set_yticks(range(len(types)), [t.replace("SW_", "") for t in types])
    ax.set_xlabel("minutes into session")
    ax.set_title(f"H11: labeled whistles in the session with most NSWs ({best})")
    fig.text(0.99, 0.01, CREDIT, ha="right", fontsize=7, color="0.4")
    fig.tight_layout()
    fig.savefig(os.path.join(args.figures, "dense-session-timeline.png"), dpi=90)
    plt.close(fig)

    contact_sheets(args, rows, plt)


def read_wav(path: str):
    import wave
    with wave.open(path, "rb") as w:
        sr, nch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        sys.exit(f"{path}: expected 16-bit PCM, got {8 * width}-bit")
    x = np.frombuffer(raw, dtype="<i2").astype(float).reshape(-1, nch).mean(1)
    return sr, x


def spectrogram(path: str):
    """Magnitude STFT (Hann 512, hop 128, no padding) in dB; each frame minus its
    median over frequency, then re the clip maximum above 3 kHz."""
    sr, x = read_wav(path)
    n, hop = 512, 128
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::hop]
    z = np.fft.rfft(frames * np.hanning(n + 1)[:-1], axis=1).T
    f = np.fft.rfftfreq(n, 1 / sr)
    t = (np.arange(z.shape[1]) * hop + n / 2) / sr
    db = 20 * np.log10(np.abs(z) + 1e-12)
    db -= np.median(db, axis=0, keepdims=True)  # each frame re its own median: flattens clicks
    return f, t, db - db[f >= 3000].max(), sr


def contact_sheets(args, rows, plt) -> None:
    rng = np.random.default_rng(SEED)
    pick = {}
    for t in NSW + SW:
        rs = [r for r in rows if r["label_name"] == t]
        rs.sort(key=lambda r: (r["split"], int(r["index"])))
        if t == "NSW_1":
            rs = [rs[i] for i in sorted(rng.choice(len(rs), 48, replace=False))]
        elif t in SW:
            rs = [rs[i] for i in sorted(rng.choice(len(rs), 6, replace=False))]
        pick[t] = rs
    sheets = []
    for label, rs in (("NSW_1", pick["NSW_1"]), ("NSW_2", pick["NSW_2"]), ("NSW_3", pick["NSW_3"]),
                      ("signature", [r for t in SW for r in pick[t]])):
        for k in range(0, len(rs), 16):
            sheets.append((label, rs[k:k + 16], "abcd"[k // 16]))
    listing = []
    for label, rs, part in sheets:
        ncol = 4
        nrow = int(np.ceil(len(rs) / ncol))
        fig, axes = plt.subplots(nrow, ncol, figsize=(12, 2.6 * nrow + 0.5), squeeze=False)
        for ax in axes.flat:
            ax.axis("off")
        for i, r in enumerate(rs):
            ax = axes.flat[i]
            ax.axis("on")
            f, t, db, sr = spectrogram(os.path.join(args.data_dir, r["split"], f"{int(r['index']):06d}.wav"))
            ax.pcolormesh(t, f / 1000, db, vmin=-35, vmax=0, cmap="gray_r", shading="auto",
                          rasterized=True)
            ax.set_xlim(0, 2.3)
            ax.set_ylim(0, 22.05)
            ax.set_xticks([0, 1, 2])
            ax.set_yticks([0, 10, 20])
            ax.tick_params(labelsize=7, length=2)
            tag = f"{label}{part}-{i + 1:02d}"
            ax.set_title(f"{tag} {r['label_name'].replace('SW_', '')} wt{r['whistle_type']}"
                         f" {r['split'][:2]}{int(r['index'])}", fontsize=6.5)
            listing.append((tag, r["split"], r["index"], r["label_name"], r["whistle_type"],
                            r["name"], f"{float(r['duration']):.3f}"))
        fig.suptitle(f"H11 contact sheet: {label} {part} (x: 0 to 2.3 s, y: 0 to 22 kHz, "
                     f"-35 to 0 dB re clip max above 3 kHz). {CREDIT}", fontsize=9)
        fig.tight_layout(rect=(0, 0, 1, 0.97))
        out = f"sheet-{label.lower().replace('_', '')}{part}.png"
        fig.savefig(os.path.join(args.figures, out), dpi=62)
        plt.close(fig)
    with open(os.path.join(args.figures, "sheet-index.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["tile", "split", "index", "label_name", "whistle_type", "session", "duration_s"])
        w.writerows(listing)


if __name__ == "__main__":
    main()
