"""H58 (T02): frozen H32 duration rule transferred to wild S02 contours.

Plan: experiments/h58-duration-transfer-plan.md (committed before S02
was downloaded). Outcome is ANY other contour onset 0.5-2.0 s after
A offset -- S02 has no type labels, so this is not a reply test.

    python3 -I experiments/h58_duration_transfer.py \
        "$D/S01/classification-unbalanced" "$D/S02"

Needs numpy/pandas. Deterministic (seed 20261226).
"""

from __future__ import annotations

import csv
import hashlib
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dclde_ann import read_ann  # noqa: E402

SEED = 20261226
S01_SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
SIG = {"SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita",
       "SW_Shy", "SW_Yosefa"}
README_COUNTS = {("development", "palmyra"): 1542,
                 ("development", "socal"): 1666,
                 ("evaluation", "palmyra"): 2170,
                 ("evaluation", "socal"): 1805}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- S01 cuts
def frozen_cuts(s01: Path) -> tuple[float, float, int]:
    labels = s01 / "labels.csv"
    assert sha256(labels) == S01_SHA, "S01 labels.csv SHA mismatch"
    df = pd.read_csv(labels)
    tr = df[(df.split == "train") & (df.label_name.isin(SIG))].copy()
    tr = tr[(tr.onset >= 10) & (tr.offset + 2 <= tr.recording_duration)
             & np.isfinite(tr.snr_db) & (tr.offset > tr.onset)]
    # H32 overlap exclusion: another signature box overlapping >=50%
    # of the shorter box, same session (all splits' signature rows in
    # that session; sessions are split-whole).
    sig_all = df[df.label_name.isin(SIG)]
    by_sess = {n: g.sort_values("onset")[["onset", "offset"]].to_numpy(float)
               for n, g in sig_all.groupby("name")}
    keep = []
    for _, r in tr.iterrows():
        boxes = by_sess[r["name"]]
        dur = r.offset - r.onset
        bad = False
        for on, off in boxes:
            if on > r.offset:
                break
            if on == r.onset and off == r.offset:
                continue
            ov = min(off, r.offset) - max(on, r.onset)
            if ov >= 0.5 * min(dur, off - on) and ov > 0:
                bad = True
                break
        keep.append(not bad)
    elig = tr[np.array(keep)]
    lo, hi = (float(elig.duration.quantile(1 / 3)),
              float(elig.duration.quantile(2 / 3)))
    return lo, hi, len(elig)


# ---------------------------------------------------------------- S02 load
def load_s02(root: Path):
    manifest = root / "manifest-2011.csv"
    expected = {}
    with manifest.open(newline="") as f:
        for row in csv.DictReader(f):
            expected[row["path"]] = row["sha256"]
    files = []  # dicts: split, site, name, contours[(on,off)]
    matched = 0
    for rel, want in sorted(expected.items()):
        p = root / rel
        assert p.exists() and sha256(p) == want, f"manifest mismatch {rel}"
        matched += 1
        parts = Path(rel).parts
        if parts[0] == "development":
            split = "development"
            site = "palmyra" if "palmyra" in parts[-1].lower() else "socal"
        else:
            split = "evaluation"
            site = "palmyra" if "palmyra" in parts[1] else "socal"
        _, contours = read_ann(p)
        spans = []
        for c in contours:
            if len(c.times) >= 2:
                spans.append((float(min(c.times)), float(max(c.times))))
            elif len(c.times) == 1:
                spans.append((float(c.times[0]), float(c.times[0])))
        files.append(dict(split=split, site=site, name=parts[-1],
                          rel=rel, spans=spans))
    return files, matched, sha256(manifest)


def eligible_rows(files, lo, hi, min_span=0.05, any_overlap=False):
    """One row per eligible contour A with arm and window outcomes."""
    rows = []
    for fi, f in enumerate(files):
        spans = sorted(f["spans"])
        if not spans:
            continue
        bound = max(off for _, off in spans)
        onsets = np.array([on for on, _ in spans])
        for i, (on, off) in enumerate(spans):
            dur = off - on
            if dur < min_span or on < 10 or off + 2.0 > bound:
                continue
            bad = False
            for j, (on2, off2) in enumerate(spans):
                if on2 > off:
                    break
                if j == i:
                    continue
                ov = min(off, off2) - max(on, on2)
                if ov > 0 and (any_overlap
                               or ov >= 0.5 * min(dur, off2 - on2)):
                    bad = True
                    break
            if bad:
                continue
            others = np.delete(onsets, i)
            def hit(a, b, left_closed=True):
                if left_closed:
                    return bool(np.any((others >= a) & (others <= b)))
                return bool(np.any((others > a) & (others <= b)))
            prior60 = int(np.sum((others >= on - 60) & (others < on)))
            rows.append(dict(
                file=fi, site=f["site"], split=f["split"],
                name=f["name"], onset=on, offset=off, dur=dur,
                arm=("long" if dur > hi else
                     "short" if dur <= lo else "middle"),
                y=hit(off + 0.5, off + 2.0),
                pre=hit(off - 10, off - 5),
                placebo=hit(off + 5, off + 10, left_closed=False),
                lat05=hit(off + 0.5, off + 1.0),
                lat10=bool(np.any((others >= off + 1.0)
                                  & (others < off + 1.5))),
                lat15=bool(np.any((others >= off + 1.5)
                                  & (others <= off + 2.0))),
                lat24=hit(off + 2.0, off + 4.0, left_closed=False),
                lat48=hit(off + 4.0, off + 8.0, left_closed=False),
                prior60=prior60))
    return pd.DataFrame(rows)


def weighted_rd(df, outcome="y", strata="file"):
    """Within-stratum weighted RD long-short; returns (rd, n_strata)."""
    num = den = 0.0
    used = 0
    for _, g in df.groupby(strata):
        a = g[g.arm == "long"][outcome]
        b = g[g.arm == "short"][outcome]
        if len(a) and len(b):
            w = len(a) * len(b) / (len(a) + len(b))
            num += w * (a.mean() - b.mean())
            den += w
            used += 1
    return (num / den if den else float("nan")), used


def file_bootstrap(df, rng, reps=10000):
    stats = []
    for _, g in df.groupby("file"):
        a = g[g.arm == "long"].y
        b = g[g.arm == "short"].y
        if len(a) and len(b):
            w = len(a) * len(b) / (len(a) + len(b))
            stats.append((w, a.mean() - b.mean()))
    if not stats:
        return (float("nan"), float("nan")), 0
    w = np.array([s[0] for s in stats]); d = np.array([s[1] for s in stats])
    pick = rng.integers(0, len(stats), size=(reps, len(stats)))
    rds = (w[pick] * d[pick]).sum(1) / w[pick].sum(1)
    return np.percentile(rds, [2.5, 97.5]), reps


def _rd_from_arms(files_arr, arms_arr, y_arr):
    num = den = 0.0
    for f in np.unique(files_arr):
        m = files_arr == f
        a = y_arr[m & (arms_arr == "long")]
        b = y_arr[m & (arms_arr == "short")]
        if len(a) and len(b):
            w = len(a) * len(b) / (len(a) + len(b))
            num += w * (a.mean() - b.mean())
            den += w
    return num / den if den else float("nan")


def permutation(df, rng, reps=20000):
    files_arr = df.file.to_numpy()
    arms = df.arm.to_numpy().copy()
    y = df.y.to_numpy(float)
    obs = _rd_from_arms(files_arr, arms, y)
    idx_by = [np.where(files_arr == f)[0] for f in np.unique(files_arr)]
    cnt2 = cnt1 = 0
    for _ in range(reps):
        perm = arms.copy()
        for idx in idx_by:
            perm[idx] = rng.permutation(perm[idx])
        rd = _rd_from_arms(files_arr, perm, y)
        if abs(rd) >= abs(obs):
            cnt2 += 1
        if rd >= obs:
            cnt1 += 1
    return (cnt2 + 1) / (reps + 1), (cnt1 + 1) / (reps + 1)


def recount(files, lo, hi):
    """Plain-loop recount of eval eligible/arms/outcomes/weighted RD."""
    counts = {"long": [0, 0], "middle": [0, 0], "short": [0, 0]}
    per_file = []
    for f in files:
        if f["split"] != "evaluation":
            continue
        spans = sorted(f["spans"])
        bound = max(off for _, off in spans)
        fl = {"long": [0, 0], "short": [0, 0]}
        for i, (on, off) in enumerate(spans):
            dur = off - on
            if dur < 0.05 or on < 10 or off + 2.0 > bound:
                continue
            bad = False
            for j, (on2, off2) in enumerate(spans):
                if on2 > off:
                    break
                if j != i:
                    ov = min(off, off2) - max(on, on2)
                    if ov > 0 and ov >= 0.5 * min(dur, off2 - on2):
                        bad = True
                        break
            if bad:
                continue
            arm = "long" if dur > hi else "short" if dur <= lo else "middle"
            y = any(j != i and off + 0.5 <= on2 <= off + 2.0
                    for j, (on2, _) in enumerate(spans))
            counts[arm][0] += 1
            counts[arm][1] += int(y)
            if arm in fl:
                fl[arm][0] += 1
                fl[arm][1] += int(y)
        per_file.append(fl)
    num = den = 0.0
    for fl in per_file:
        (n1, y1), (n0, y0) = fl["long"], fl["short"]
        if n1 and n0:
            w = n1 * n0 / (n1 + n0)
            num += w * (y1 / n1 - y0 / n0)
            den += w
    return counts, (num / den if den else float("nan"))


def main(argv):
    t0 = time.time()
    s01, s02 = Path(argv[1]), Path(argv[2])
    rng = np.random.default_rng(SEED)
    lo, hi, n_train = frozen_cuts(s01)
    print(f"S01 train eligible {n_train}; frozen overall tercile cuts "
          f"lo={lo:.4f}s hi={hi:.4f}s (long > hi, short <= lo)")
    files, matched, m_sha = load_s02(s02)
    print(f"S02 manifest-2011.csv sha256 {m_sha}; {matched} .ann verified")
    for (split, site), want in README_COUNTS.items():
        got = sum(len(f["spans"]) for f in files
                  if f["split"] == split and f["site"] == site)
        print(f"pipeline count {split}/{site}: {got} contours "
              f"(README {want}) {'OK' if got == want else 'MISMATCH'}")

    ev_files = [f for f in files if f["split"] == "evaluation"]
    df_all = eligible_rows(files, lo, hi)
    df = df_all[df_all.split == "evaluation"].copy()
    print(f"\nevaluation files parsed: {len(ev_files)} "
          f"({sum(f['site']=='palmyra' for f in ev_files)} palmyra, "
          f"{sum(f['site']=='socal' for f in ev_files)} socal)")
    for site in ("palmyra", "socal", "pooled"):
        g = df if site == "pooled" else df[df.site == site]
        c = g.arm.value_counts().to_dict()
        print(f"{site}: eligible {len(g)} long {c.get('long',0)} "
              f"middle {c.get('middle',0)} short {c.get('short',0)}; "
              f"dur median {g.dur.median():.3f}s p90 {g.dur.quantile(.9):.3f}s")
    for _, g in df.groupby("name"):
        c = g.arm.value_counts().to_dict()
        print(f"  {g.name.iloc[0]} [{g.site.iloc[0]}] elig {len(g)} "
              f"L{c.get('long',0)}/M{c.get('middle',0)}/S{c.get('short',0)} "
              f"outcomes L{int(g[g.arm=='long'].y.sum())}/"
              f"S{int(g[g.arm=='short'].y.sum())}")

    rd, nfiles_used = weighted_rd(df)
    pooled_long = df[df.arm == "long"].y
    pooled_short = df[df.arm == "short"].y
    print(f"\nprimary within-file RD {rd:+.4f} ({nfiles_used} files with "
          f"both arms); pooled long {int(pooled_long.sum())}/"
          f"{len(pooled_long)}={pooled_long.mean():.3f} vs short "
          f"{int(pooled_short.sum())}/{len(pooled_short)}="
          f"{pooled_short.mean():.3f}")
    site_rd = {}
    for site in ("palmyra", "socal"):
        g = df[df.site == site]
        r, nf = weighted_rd(g)
        site_rd[site] = r
        if len(g.file.unique()) >= 2 and nf:
            ci, nb = file_bootstrap(g, rng)
            print(f"{site} RD {r:+.4f} file-bootstrap CI "
                  f"[{ci[0]:+.4f},{ci[1]:+.4f}] ({nb} reps, crude: "
                  f"{len(g.file.unique())} files)")
        else:
            print(f"{site} RD {r:+.4f} (no bootstrap: strata/files)")
    ci, nb = file_bootstrap(df, rng)
    print(f"pooled file-bootstrap CI [{ci[0]:+.4f},{ci[1]:+.4f}] ({nb})")
    p2, p1 = permutation(df, rng)
    print(f"permutation within file p two-sided {p2:.4f} one-sided {p1:.4f}")
    eq = np.mean([g[g.arm == 'long'].y.mean() - g[g.arm == 'short'].y.mean()
                  for _, g in df.groupby('file')
                  if (g.arm == 'long').any() and (g.arm == 'short').any()])
    print(f"equal-file RD {eq:+.4f}")
    loo = []
    for f in df.file.unique():
        r, _ = weighted_rd(df[df.file != f])
        loo.append(r)
    loo=[r for r in loo if math.isfinite(r)]
    print(f"leave-one-file-out RD range [{min(loo):+.4f},{max(loo):+.4f}] ({len(loo)} finite of {len(df.file.unique())})")

    print("\ncontrols (within-file weighted RD long-short):")
    for col in ("pre", "placebo", "lat05", "lat10", "lat15", "lat24",
                "lat48"):
        r, _ = weighted_rd(df, outcome=col)
        print(f"  {col}: {r:+.4f}")
    mid = df[df.arm == "middle"].y
    print(f"  dose pooled rates short {pooled_short.mean():.3f} "
          f"middle {mid.mean() if len(mid) else float('nan'):.3f} "
          f"long {pooled_long.mean():.3f}")
    # continuous slope within file
    g = df.copy()
    g["dur_c"] = g.dur - g.groupby("file").dur.transform("mean")
    g["y_c"] = g.y.astype(float) - g.groupby("file").y.transform("mean")
    slope = float((g.dur_c * g.y_c).sum() / (g.dur_c ** 2).sum())
    print(f"  continuous slope {slope * 0.5:+.4f} per +0.5s")
    # density-matched strata
    df["dens_band"] = np.where(df.prior60 == 0, "0",
                               np.where(df.prior60 <= 5, "lo", "hi"))
    df["stratum"] = df.file.astype(str) + "|" + df.dens_band
    r_dens, ns = weighted_rd(df, strata="stratum")
    print(f"  density-matched RD {r_dens:+.4f} ({ns} strata)")
    # shuffled durations within file
    nulls = []
    work = df.copy()
    for _ in range(999):
        durs = work.dur.to_numpy().copy()
        for f in work.file.unique():
            idx = np.where(work.file.to_numpy() == f)[0]
            durs[idx] = rng.permutation(durs[idx])
        work["arm"] = np.where(durs > hi, "long",
                               np.where(durs <= lo, "short", "middle"))
        r, _ = weighted_rd(work)
        nulls.append(r)
    nulls = np.array(nulls)
    print(f"  shuffled-duration null RD mean {nulls.mean():+.4f} "
          f"sd {nulls.std():.4f} 95% [{np.percentile(nulls,2.5):+.4f},"
          f"{np.percentile(nulls,97.5):+.4f}]")

    print("\nsensitivities (cannot rescue):")
    df_no = eligible_rows(ev_files, lo, hi, any_overlap=True)
    r, _ = weighted_rd(df_no)
    print(f"  no-overlap-at-all: elig {len(df_no)} RD {r:+.4f}")
    df_02 = eligible_rows(ev_files, lo, hi, min_span=0.2)
    r, _ = weighted_rd(df_02)
    print(f"  span>=0.2s: elig {len(df_02)} RD {r:+.4f}")
    dev = df_all[df_all.split == "development"]
    r, _ = weighted_rd(dev)
    c = dev.arm.value_counts().to_dict()
    print(f"  development frozen cuts: elig {len(dev)} "
          f"L{c.get('long',0)}/S{c.get('short',0)} RD {r:+.4f}")
    # exploratory relative terciles within site (eval)
    rel = df.copy()
    rel["arm"] = "middle"
    for site, g in rel.groupby("site"):
        q1, q2 = g.dur.quantile(1 / 3), g.dur.quantile(2 / 3)
        rel.loc[g.index[g.dur > q2], "arm"] = "long"
        rel.loc[g.index[g.dur <= q1], "arm"] = "short"
        print(f"  exploratory relative terciles {site}: "
              f"cuts {q1:.3f}/{q2:.3f}s")
    r, _ = weighted_rd(rel)
    print(f"  exploratory S02-relative-tercile RD {r:+.4f} "
          f"(not the frozen rule)")
    print("  positive control (cited): H15 ending rule S02 eval "
          "+3.8pp [-3.6,+8.6], palmyra +4.2pp (experiments/README)")

    counts, rd_re = recount(files, lo, hi)
    ok = (abs(rd_re - rd) < 1e-12
          and counts["long"][0] == int((df.arm == "long").sum())
          and counts["short"][0] == int((df.arm == "short").sum())
          and counts["middle"][0] == int((df.arm == "middle").sum())
          and counts["long"][1] == int(pooled_long.sum())
          and counts["short"][1] == int(pooled_short.sum()))
    print(f"\nrecount {'PASS' if ok else 'FAIL'}: {counts} RD {rd_re:+.4f}")

    # verdict
    abstain = len(ev_files) < 4
    for site in ("palmyra", "socal"):
        g = df[df.site == site]
        if (g.arm == "long").sum() < 200 or (g.arm == "short").sum() < 200:
            abstain = True
    outcomes = int(df[df.arm.isin(["long", "short"])].y.sum())
    if outcomes < 20:
        abstain = True
    pre_rd, _ = weighted_rd(df, outcome="pre")
    if abstain:
        verdict = "inconclusive"
        print("abstention triggered (files/arm minima/outcomes)")
    elif (rd >= 0.03 and ci[0] > 0 and site_rd["palmyra"] > 0
          and site_rd["socal"] > 0 and pre_rd < rd and r_dens > 0):
        verdict = "supported"
    elif rd <= 0 and ci[1] < 0.03:
        verdict = "failed"
    else:
        verdict = "inconclusive"
    print(f"runtime_s {time.time() - t0:.1f}")
    print(f"plan verdict: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
