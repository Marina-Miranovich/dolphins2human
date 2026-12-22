"""H12 (T02): Neo then Dana in continuous OpenWhistle audio from later years.

Plan: experiments/h12-neo-dana-later-years-plan.md. Detector: h12_detector.py.
Needs numpy, scipy, soundfile, pyarrow (and fsspec, aiohttp for `early`). CLS and PRE are folders of the original
parquet shards (commands and revisions in experiments/README.md), WORK is a
folder outside the repository.

    python3 -P h12_neo_dana_later_years.py labeled CLS WORK     # ridge maps of labeled clips
    python3 -P h12_neo_dana_later_years.py segments PRE WORK    # ridge maps of continuous segments
    python3 -P h12_neo_dana_later_years.py early WORK           # stream the 2019-2020 train-split segments (about 41 GB)
    python3 -P h12_neo_dana_later_years.py check WORK [validation|test]   # detector on labeled clips
    python3 -P h12_neo_dana_later_years.py score WORK count     # 2021 onward: number of Dana only
    python3 -P h12_neo_dana_later_years.py score WORK dev|early|test  # 2019-2020 validation | 2019-2020 train | 2021 onward
    python3 -P h12_neo_dana_later_years.py repertoire WORK      # type rates and contour direction by year (after dev and count)
    python3 -P h12_neo_dana_later_years.py sheet WORK early OUT.png   # every counted pair, for reading (needs matplotlib)
"""
from __future__ import annotations

import csv
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h12_detector as H  # noqa: E402

SEED, N_TEMPLATES, THR, W, N_DRAW, CORES = 20261222, 150, 0.55, 2.0, 2000, 6
LABELS = ["NSW_3", "NSW_2", "NSW_1", "SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Shy", "SW_Yosefa"]
PRETRAIN = ("https://huggingface.co/datasets/dolphinteam/OpenWhistle-Pretraining/resolve/"
            "54c553f64910e23a8d4d65365d9bb87248b5ccf6/data/train-{:05d}-of-00142.parquet")
NEO, DANA = H.TYPES.index("SW_Neo"), H.TYPES.index("SW_Dana")


# ---------------------------------------------------------------- ridge maps
def _labeled(job):
    import pyarrow.parquet as pq
    path, group = job
    out = []
    for r in pq.ParquetFile(path).read_row_group(group, columns=["audio", "label", "name", "onset"]).to_pylist():
        m = H.ridge_map(r["audio"]["bytes"])
        out.append((path.name.split("-")[0], LABELS[r["label"]], r["name"], r["onset"], m, *H.trace(m)))
    return out


def _early(job):
    """2019-2020 rows of one row group of the train split, read over HTTP; other rows are dropped."""
    import fsspec
    import pyarrow.parquet as pq
    url, group, rows, work = job
    cols = ["start_time", "end_time", "year", "hydrophone"]
    stem = url.rsplit("/", 1)[1][:-8]
    for attempt in range(5):
        try:
            with fsspec.open(url, block_size=2**24, cache_type="readahead").open() as f:
                t = pq.ParquetFile(f).read_row_group(group, columns=["audio", *cols]).take(rows).to_pylist()
            break
        except Exception:  # network error: try again, fail on the fifth
            if attempt == 4:
                raise
    out = [dict({c: r[c] for c in cols}, shard=stem + ".parquet", group=group, row=i, map=H.ridge_map(r["audio"]["bytes"]))
           for i, r in zip(rows, t)]
    assert all(r["year"] in (2019, 2020) for r in out)
    with open(work / "early" / f"{stem}-{group:03d}.pkl", "wb") as f:
        pickle.dump(out, f)
    return len(out)


def _early_index(url):
    import fsspec
    import pyarrow.parquet as pq
    with fsspec.open(url, block_size=2**16, cache_type="readahead").open() as f:
        q = pq.ParquetFile(f)
        years = [q.read_row_group(g, columns=["year"]).column(0).to_pylist() for g in range(q.num_row_groups)]
    return [(url, g, [i for i, y in enumerate(ys) if y < 2021]) for g, ys in enumerate(years)]


def _segments(job):
    import pyarrow.parquet as pq
    path, group, work = job
    cols = ["start_time", "end_time", "year", "hydrophone"]
    rows = pq.ParquetFile(path).read_row_group(group, columns=["audio", *cols]).to_pylist()
    out = [dict({c: r[c] for c in cols}, shard=path.name, group=group, row=i, map=H.ridge_map(r["audio"]["bytes"]))
           for i, r in enumerate(rows)]
    with open(work / "seg" / f"{path.stem}-{group:03d}.pkl", "wb") as f:
        pickle.dump(out, f)
    return len(out)


def jobs(folder):
    import pyarrow.parquet as pq
    return [(p, g) for p in sorted(folder.glob("*.parquet")) for g in range(pq.ParquetFile(p).num_row_groups)]


# ---------------------------------------------------------------- detector
def templates(clips):
    """Up to N_TEMPLATES clear, not short, training-split paths per type."""
    rng, out = np.random.default_rng(SEED), []
    for k, t in enumerate(H.TYPES):
        c = [x for x in clips if x[0] == "train" and x[1] == t and x[6] > 0]
        q = np.median([x[6] for x in c])
        lo, hi = np.percentile([len(x[5]) for x in c], [25, 95])
        c = [x[5] for x in c if x[6] >= q and lo <= len(x[5]) <= hi]
        out += [(k, c[i]) for i in rng.permutation(len(c))[:N_TEMPLATES]]
    return out


def detect(m, temps, thr=THR):
    """(type, start s, end s, score) after removing the weaker of candidates sharing over half their time."""
    (d, con), cand = H.prepare(m), []
    for k, p in temps:
        s = H.score(con, p)
        while len(s) and s.max() >= thr:
            i = int(s.argmax())
            if H.longest_gap(d, p, i) <= H.MAX_GAP:
                cand.append((float(s[i]) * len(p) ** 0.5, k, i, i + len(p), float(s[i])))
            s[max(0, i - len(p) // 2):i + len(p) // 2] = 0
    keep = []
    for c in sorted(cand, reverse=True):
        if all(min(c[3], o[3]) - max(c[2], o[2]) <= 0.5 * min(c[3] - c[2], o[3] - o[2]) for o in keep):
            keep.append(c)
    return sorted((c[2] * H.HOP, c[3] * H.HOP, c[1], c[4]) for c in keep)


_T = None


def _init(t):
    global _T
    _T = t


def _det_clip(m):
    return detect(np.pad(m, ((0, 0), (40, 40))), _T)


def _det_file(job):
    path, years = job
    with open(path, "rb") as f:
        rows = pickle.load(f)
    return [dict({k: r[k] for k in r if k != "map"}, frames=r["map"].shape[1], det=detect(r["map"], _T))
            for r in rows if r["year"] in years]


# ---------------------------------------------------------------- statistics
def pairs(a, b, w=W):
    """B intervals starting 0..w after an A ends; and ending 0..w before an A starts. (n x 2 arrays)"""
    if not len(a) or not len(b):
        return np.zeros(len(b), bool), np.zeros(len(b), bool)
    f = b[:, None, 0] - a[None, :, 1]
    g = a[None, :, 0] - b[:, None, 1]
    return ((f >= 0) & (f <= w)).any(1), ((g >= 0) & (g <= w)).any(1)


def of(s, k):
    return np.array([(d[0], d[1]) for d in s["det"] if d[2] == k]).reshape(-1, 2)


def overlap(a, b):
    return bool(((b[:, None, 0] < a[None, :, 1]) & (b[:, None, 1] > a[None, :, 0])).any())


def shift_null(segs, ka, kb, rng, n=N_DRAW):
    """Circular shift of B inside each segment. Shifts that make B overlap A are redrawn if the data had none."""
    fw, bw, stuck = np.zeros(n), np.zeros(n), 0
    for s in segs:
        a, b = of(s, ka), of(s, kb)
        if not len(a) or not len(b):
            continue
        dur, free = s["frames"] * H.HOP, not overlap(a, b)
        opts = []
        for u in np.arange(0, dur, 0.05):  # every shift on a 50 ms grid
            on = (b[:, 0] + u) % dur
            c = np.c_[on, on + b[:, 1] - b[:, 0]]
            if (c[:, 1] > dur).any() or (free and overlap(a, c)):
                continue
            f, g = pairs(a, c)
            opts.append((f.sum(), g.sum()))
        if not opts:
            stuck += 1
            f, g = pairs(a, b)
            opts = [(f.sum(), g.sum())]
        o = np.array(opts)[rng.integers(len(opts), size=n)]
        fw += o[:, 0]
        bw += o[:, 1]
    return fw, bw, stuck


def label_null(segs, ka, kb, group, rng, n=N_DRAW):
    """Amended P1. All times fixed; the types of the non-B whistles are shuffled within each group (block or segment)."""
    typ, hit, grp = [], [], []
    for s, g in zip(segs, group):
        b = of(s, kb)
        for d in s["det"]:
            if d[2] == kb:
                continue
            gap = b[:, 0] - d[1]
            typ.append(d[2] == ka)
            hit.append(bool(((gap >= 0) & (gap <= W)).any()))
            grp.append(g)
    typ, hit, grp = np.array(typ, bool), np.array(hit, bool), np.array(grp)
    obs, null = int((typ & hit).sum()), np.zeros(n)
    for g in np.unique(grp[hit]):  # hypergeometric = shuffling types within the group
        ix = grp == g
        null += rng.hypergeometric(typ[ix].sum(), (~typ[ix]).sum(), hit[ix].sum(), n)
    return dict(obs=obs, n_a=int(typ.sum()), other=int((~typ & hit).sum()), n_other=int((~typ).sum()),
                med=float(np.median(null)), hi=float(np.percentile(null, 97.5)), pct=float((null < obs).mean() * 100))


def show_label(name, r):
    print(f"{name:26s} followed by B within {W:g} s: {r['obs']} of {r['n_a']} A whistles, {r['other']} of {r['n_other']} other whistles; "
          f"null {r['med']:.0f}, 97.5th {r['hi']:.0f}, pct {r['pct']:.1f}")


def blocks(segs):
    out, prev, b = [], None, -1
    for s in segs:
        if prev is None or (s["year"], s["hydrophone"]) != (prev["year"], prev["hydrophone"]) \
                or s["start_time"] < prev["start_time"]:
            b += 1
        out.append(b)
        prev = s
    return np.array(out)


def analyse(segs, ka, kb, seed, blk, full=False):
    rng = np.random.default_rng([SEED, seed])
    c = np.array([[x.sum() for x in pairs(of(s, ka), of(s, kb))] for s in segs])
    fw, bw = c.sum(0)
    nf, nb, stuck = shift_null(segs, ka, kb, rng)
    per = np.zeros((blk.max() + 1, 2))
    np.add.at(per, blk, c)
    per = per[per.sum(1) > 0]
    r = dict(fw=int(fw), bw=int(bw), null_med=float(np.median(nf)), null_hi=float(np.percentile(nf, 97.5)),
             pct=float((nf < fw).mean() * 100), bnull_med=float(np.median(nb)), bnull_hi=float(np.percentile(nb, 97.5)),
             stuck=stuck, blocks=len(per))
    if len(per):
        z = per[rng.integers(len(per), size=(N_DRAW, len(per)))].sum(1)
        lr = np.log((z[:, 0] + 0.5) / (z[:, 1] + 0.5))
        r.update(lr=float(np.log((fw + 0.5) / (bw + 0.5))), lo=float(np.percentile(lr, 2.5)), hi=float(np.percentile(lr, 97.5)),
                 top=per[per.sum(1).argmax()].astype(int).tolist())
    return r


def show(name, r):
    if "lr" in r:
        print(f"{name:16s} forward {r['fw']:4d} (null {r['null_med']:.0f}, 97.5th {r['null_hi']:.0f}, pct {r['pct']:.1f})  "
              f"backward {r['bw']:4d} (null {r['bnull_med']:.0f}, 97.5th {r['bnull_hi']:.0f})  "
              f"log ratio {r['lr']:+.2f} [{r['lo']:+.2f}, {r['hi']:+.2f}]  blocks {r['blocks']}  largest block {r['top']}")


# ---------------------------------------------------------------- repertoire by year, reading sheets
def _slopes(path):
    """No templates: net rise (kHz) of each clear contour traced in consecutive 1.2 s windows."""
    with open(path, "rb") as f:
        rows = pickle.load(f)
    out = []
    for r in rows:
        if r["year"] > 2020 and r["row"] % 8:  # one in eight later segments, for time
            continue
        for t in range(0, r["map"].shape[1] - 119, 120):
            p, q = H.trace(r["map"][:, t:t + 120])
            if q >= 0.7 and len(p) >= 40:
                out.append((r["year"], (p[-5:].mean() - p[:5].mean()) / 10))
    return out


def repertoire(work, files, ex):
    segs = []
    for name in ("dev", "count"):
        with open(work / f"det-{name}.pkl", "rb") as f:
            segs += pickle.load(f)
    sl = np.array([x for o in ex.map(_slopes, files) for x in o])
    print("year  segments  hours  detections per hour: " + " ".join(t[-6:] for t in H.TYPES) + "   clear contours, share rising / falling over 1 kHz")
    for y in sorted({s["year"] for s in segs}):
        q, z = [s for s in segs if s["year"] == y], sl[sl[:, 0] == y, 1]
        h = sum(s["frames"] for s in q) * H.HOP / 3600
        rate = " ".join(f"{sum(d[2] == k for s in q for d in s['det']) / h:6.1f}" for k in range(len(H.TYPES)))
        print(f"{y}  {len(q):8d}  {h:5.2f}  {rate}   {len(z)}  {np.mean(z > 1):.2f} / {np.mean(z < -1):.2f}")


def sheet(work, name, out):
    """Every Dana whistle within W of a Neo whistle, numbered, for reading by eye."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.ndimage import maximum_filter
    with open(work / f"det-{name}.pkl", "rb") as f:
        segs = pickle.load(f)
    items = []
    for s in segs:
        b = of(s, DANA)
        f, g = pairs(of(s, NEO), b)
        items += [(s, b[i], "F" * bool(f[i]) + "B" * bool(g[i])) for i in range(len(b)) if f[i] or g[i]]
    folder, colours = work / ("early" if name == "early" else "seg"), {NEO: "#c0392b", DANA: "#1f5fbf"}
    n = -(-len(items) // 5)
    fig, axes = plt.subplots(n, 5, figsize=(20, 2.4 * n), squeeze=False)
    for ax in axes.ravel()[len(items):]:
        ax.axis("off")
    for i, (ax, (s, d, tag)) in enumerate(zip(axes.ravel(), items), 1):
        with open(folder / f"{s['shard'][:-8]}-{s['group']:03d}.pkl", "rb") as f:
            m = next(r["map"] for r in pickle.load(f) if r["row"] == s["row"])
        ax.imshow(maximum_filter(m, (2, 2)), origin="lower", aspect="auto", extent=[0, m.shape[1] * H.HOP, 4, 20], cmap="gray_r")
        for e in s["det"]:
            ax.plot(e[:2], [19.6] * 2, c=colours.get(e[2], "#999999"), lw=4)
        ax.set(xlim=(d[0] - 3.2, d[1] + 3.2), ylim=(4, 20.2))
        ax.set_title(f"{i}  {s['year']}  {tag}", fontsize=10)
    fig.text(0.99, 0.001, "Red = Neo, blue = Dana, grey = other. Data: OpenWhistle (Mustun et al. 2026), CC BY 4.0", ha="right", fontsize=9)
    fig.tight_layout(rect=(0, 0.01, 1, 1))
    fig.savefig(out, dpi=60)
    print(len(items), "pairs drawn")


def main(argv):
    cmd = argv[0]
    if cmd == "early":
        work = Path(argv[1])
        (work / "early").mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(CORES) as ex:
            J = [(*j, work) for o in ex.map(_early_index, [PRETRAIN.format(i) for i in range(142)]) for j in o if j[2]]
            print(sum(len(j[2]) for j in J), "segments from 2019 and 2020 in", len(J), "row groups", flush=True)
            J = [j for j in J if not (work / "early" / f"{j[0].rsplit('/', 1)[1][:-8]}-{j[1]:03d}.pkl").exists()]
            print(sum(ex.map(_early, J)), "segments written")
        return
    if cmd in ("labeled", "segments"):
        src, work = Path(argv[1]), Path(argv[2])
        (work / "seg").mkdir(parents=True, exist_ok=True)
        J = jobs(src)
        with ProcessPoolExecutor(CORES) as ex:
            if cmd == "labeled":
                rows = [x for o in ex.map(_labeled, J) for x in o]
                with open(work / "labeled.pkl", "wb") as f:
                    pickle.dump(rows, f)
                print(len(rows), "labeled clips")
            else:
                J = [(*j, work) for j in J if not (work / "seg" / f"{j[0].stem}-{j[1]:03d}.pkl").exists()]
                print(sum(ex.map(_segments, J)), "segments")
        return
    work = Path(argv[1])
    if cmd == "repertoire":
        with ProcessPoolExecutor(CORES) as ex:
            repertoire(work, sorted((work / "seg").glob("*.pkl")), ex)
        return
    if cmd == "sheet":
        sheet(work, argv[2], argv[3])
        return
    with open(work / "labeled.pkl", "rb") as f:
        clips = pickle.load(f)
    temps = templates(clips)
    if cmd == "check":
        V = [x for x in clips if x[0] == argv[2] and x[1] in H.TYPES]
        with ProcessPoolExecutor(CORES, initializer=_init, initargs=(temps,)) as ex:
            D = list(ex.map(_det_clip, [x[4] for x in V], chunksize=20))
        print(f"{len(temps)} templates, threshold {THR}. Share of {argv[2]} clips (row) with a detection of each type (column)")
        print(" " * 14 + " ".join(f"{t[-6:]:>7s}" for t in H.TYPES))
        for t in H.TYPES:
            d = [x for x, v in zip(D, V) if v[1] == t]
            print(f"{t:10s}{len(d):4d}" + " ".join(f"{np.mean([any(e[2] == k for e in x) for x in d]):7.2f}" for k in range(len(H.TYPES))))
        return
    years = (2019, 2020) if argv[2] in ("dev", "early") else (2021, 2022, 2023, 2024)
    files = sorted((work / ("early" if argv[2] == "early" else "seg")).glob("*.pkl"))
    with ProcessPoolExecutor(CORES, initializer=_init, initargs=(temps,)) as ex:
        segs = [s for o in ex.map(_det_file, [(f, years) for f in files]) for s in o]
    with open(work / f"det-{argv[2]}.pkl", "wb") as f:
        pickle.dump(segs, f)
    if argv[2] == "count":
        for y in years:
            q = [s for s in segs if s["year"] == y]
            print(y, len(q), "segments,", sum(d[2] == DANA for s in q for d in s["det"]), "Dana detections")
        return
    report(segs)


def report(segs):
    blk = blocks(segs)
    n = np.array([sum(d[2] == k for s in segs for d in s["det"]) for k in range(len(H.TYPES))])
    print(f"{len(segs)} segments, {sum(s['frames'] for s in segs) * H.HOP / 3600:.2f} h, {blk.max() + 1} blocks; detections:",
          ", ".join(f"{t} {c}" for t, c in zip(H.TYPES, n)))
    r = analyse(segs, NEO, DANA, 0, blk)
    show("Neo, Dana", r)
    for name, g in (("P1 shuffle within block", blk), ("   shuffle within segment", np.arange(len(segs)))):
        show_label(name, label_null(segs, NEO, DANA, g, np.random.default_rng([SEED, 1])))
    gaps = []
    for s in segs:
        a, b = of(s, NEO), of(s, DANA)
        if len(a) and len(b):
            f = b[:, None, 0] - a[None, :, 1]
            f[f < 0] = np.inf
            gaps += [x for x in f.min(1) if x <= W]
    if gaps:
        print("P3 forward gap quartiles (s):", np.percentile(gaps, [25, 50, 75]).round(2), "share under 0.5 s:", round(float(np.mean(np.array(gaps) < 0.5)), 2))
    print("\nBy year and hydrophone")
    keys = sorted({(s["year"], s["hydrophone"]) for s in segs})
    for i, key in enumerate(keys):
        ix = [j for j, s in enumerate(segs) if (s["year"], s["hydrophone"]) == key]
        show(f"{key[0]} {key[1][-1]}", analyse([segs[j] for j in ix], NEO, DANA, 10 + i, blk[ix]))
    print("\nEvery ordered pair with 40 or more detections of both types (B after A)")
    for a in range(len(H.TYPES)):
        for b in range(len(H.TYPES)):
            if a != b and n[a] >= 40 and n[b] >= 40:
                show(f"{H.TYPES[a][-6:]}>{H.TYPES[b][-6:]}", analyse(segs, a, b, 100 + 10 * a + b, blk))


if __name__ == "__main__":
    main(sys.argv[1:])
