"""H10 (T02): are Neo then Dana and Nana then Yosefa exchanges, two-part whistles, or shared bouts?

No classifier, embedding or trained model, and no f0.csv. Reads `labels.csv`
of the OpenWhistle classification (unbalanced) export (S01) and, for the
spectrogram sheets, the wav clips next to it. Plan, committed before any of
this was looked at: experiments/h10-pair-timing-plan.md.

    python3 -I experiments/h10_pair_timing.py "$D/S01/classification-unbalanced"

Numbers need only numpy and pandas (`--no-figures` prints every table and
verdict). Figures also need matplotlib, scipy and soundfile; they go to
assets/figures/h10/ (or --figures DIR).

Steps (fixed by the plan unless marked "choice"):

1. All 261 sessions, all splits. Session = `name`, length = recording_duration.
2. Pair "A then B": an A whistle whose first B whistle starting after A's
   onset (choice: strictly after) starts no later than A's offset + 2 s.
   Choice: each A whistle counts at most once, matched to that first B.
   Gap = B onset - A offset (negative = overlap).
3. Null: per session, one common circular shift of all B onsets, uniform on
   [0, recording_duration), A fixed; 2,000 draws; counts summed over
   sessions. Percentile = share of draws strictly below the observed count.
4. Reverse pair (B then A, A's whistles shifted) and one control pair per main
   pair (choice of reading): A' then B', A' = the other signature type with
   the closest whistle count to A, B' = the remaining type closest to B.
5. Rules (plan): exchange = count > null 97.5th, gap IQR >= 0.2 s, overlap
   share <= 0.25 and the reverse count > its own null median. Two-part =
   median |gap| < 0.15 s and IQR < 0.1 s, A-then-B share of joint
   occurrences >= 0.9, and median |SNR_A - SNR_B| within pairs below the
   median over all A x B whistle combinations in the same sessions (choice:
   sessions with at least one pair). Shared bouts = count <= null 97.5th.
   Anything else inconclusive. Several can hold at once; all are printed.
6. Direct reading: up to 25 pairs per main pair, drawn at random (seed),
   spectrograms (scipy STFT, 1024-sample Hann, 87.5% overlap) of A's and
   B's clips drawn on one time axis at their real onsets. Notes are written
   by hand into experiments/h10-pair-reading.csv.

Descriptive additions, not in the verdict: every ordered pair of signature
types against the same null and against a sensitivity null that shifts B by
5 to 60 s either way; gap bins; overlap sharing; chains; repeat or switch;
rasters (two sessions with most labels plus the median one).
"""

from __future__ import annotations

import argparse
import hashlib
import time
from pathlib import Path

import numpy as np
import pandas as pd

plt = sf = signal = None  # loaded only when figures are drawn (see load_plotting)


def load_plotting() -> None:
    global plt, sf, signal
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as _plt
    import soundfile as _sf
    from scipy import signal as _signal

    plt, sf, signal = _plt, _sf, _signal

SEED = 20261222
W = 2.0
N_NULL = 2000
N_READ = 25
LOCAL = (5.0, 60.0)  # sensitivity null (not in the plan): common shift of 5 to 60 s, either direction
SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
CREDIT = "Data: OpenWhistle (Mustun et al. 2026), CC BY 4.0"
MAIN = [("Neo", "Dana"), ("Nana", "Yosefa")]
SIG = ["Luna", "Neo", "Nikita", "Yosefa", "Nana", "Dana", "Shy"]


# ------------------------------------------------------------------ data

def load(folder: Path) -> pd.DataFrame:
    h = hashlib.sha256((folder / "labels.csv").read_bytes()).hexdigest()
    assert h == SHA, f"labels.csv sha256 {h} is not the pinned {SHA}"
    d = pd.read_csv(folder / "labels.csv")
    d["type"] = d["label_name"].str.replace(r"^SW_", "", regex=True)
    return d.sort_values(["name", "onset", "offset", "index"], kind="stable").reset_index(drop=True)


def by_session(d: pd.DataFrame) -> list[dict]:
    out = []
    for name, g in d.groupby("name", sort=True):
        s = {"name": name, "R": float(g["recording_duration"].iloc[0]), "rows": {}}
        for t, gt in g.groupby("type"):
            s["rows"][t] = gt
        out.append(s)
    return out


def arr(s: dict, t: str, col: str) -> np.ndarray:
    g = s["rows"].get(t)
    return np.zeros(0) if g is None else g[col].to_numpy(float)


# ------------------------------------------------------------------ counting

def n_prime(on_b: np.ndarray, t: np.ndarray, s: np.ndarray, R: float) -> np.ndarray:
    """Number of shifted B onsets ((on_b + s) mod R) at or before t. s and t broadcast."""
    nb = len(on_b)
    t = np.minimum(t, R)
    N = lambda x: np.searchsorted(on_b, x, side="right")  # noqa: E731
    after = N(t - s) + nb - N(R - s)
    before = N(t - s + R) - N(R - s)
    return np.where(t >= s, after, before)


def count_pairs(on_a, off_a, on_b, R, s) -> np.ndarray:
    """A whistles with at least one (shifted) B onset in (on_a, off_a + W], one count per shift."""
    if len(on_a) == 0 or len(on_b) == 0:
        return np.zeros(len(s), int)
    S = s[:, None]
    k = n_prime(on_b, off_a[None, :] + W, S, R) - n_prime(on_b, on_a[None, :], S, R)
    return (k > 0).sum(1)


def null_counts(ss: list[dict], a: str, b: str, seed_key: int, local: bool = False) -> tuple[int, np.ndarray]:
    """Observed count and its null. local=True is the sensitivity null: shift of 5 to 60 s either way."""
    rng = np.random.default_rng([SEED, seed_key, int(local)])
    obs, null = 0, np.zeros(N_NULL, int)
    for s in ss:
        on_a, off_a, on_b = arr(s, a, "onset"), arr(s, a, "offset"), np.sort(arr(s, b, "onset"))
        if local:
            shifts = (rng.uniform(LOCAL[0], LOCAL[1], N_NULL) * rng.choice([-1, 1], N_NULL)) % s["R"]
        else:
            shifts = rng.uniform(0, s["R"], N_NULL)
        obs += int(count_pairs(on_a, off_a, on_b, s["R"], np.zeros(1))[0])
        null += count_pairs(on_a, off_a, on_b, s["R"], shifts)
    return obs, null


def matched(ss: list[dict], a: str, b: str) -> pd.DataFrame:
    """Observed pairs: each A with its first B starting after A's onset, within W of A's offset."""
    rows = []
    for s in ss:
        ga, gb = s["rows"].get(a), s["rows"].get(b)
        if ga is None or gb is None:
            continue
        gb = gb.sort_values("onset", kind="stable")
        on_b = gb["onset"].to_numpy(float)
        for _, ra in ga.iterrows():
            j = np.searchsorted(on_b, ra["onset"], side="right")
            if j < len(on_b) and on_b[j] <= ra["offset"] + W:
                rb = gb.iloc[j]
                rows.append({"session": s["name"], "a_split": ra["split"], "a_index": int(ra["index"]),
                             "a_file": ra["file"], "a_on": ra["onset"], "a_off": ra["offset"],
                             "a_snr": ra["snr_db"], "b_index": int(rb["index"]), "b_file": rb["file"],
                             "b_on": rb["onset"], "b_off": rb["offset"], "b_snr": rb["snr_db"],
                             "gap": rb["onset"] - ra["offset"]})
    return pd.DataFrame(rows)


def b_preceded_share(ss: list[dict], a: str, b: str) -> tuple[int, int]:
    """B whistles with an A whose onset is before B's onset and whose offset + W is at or after it."""
    k = n = 0
    for s in ss:
        on_a, off_a, on_b = arr(s, a, "onset"), arr(s, a, "offset"), arr(s, b, "onset")
        n += len(on_b)
        if len(on_a) and len(on_b):
            hit = (on_a[None, :] < on_b[:, None]) & (on_b[:, None] <= off_a[None, :] + W)
            k += int(hit.any(1).sum())
    return k, n


def random_snr_diff(ss: list[dict], a: str, b: str, sessions: set) -> float:
    diffs = []
    for s in ss:
        if s["name"] in sessions:
            sa, sb = arr(s, a, "snr_db"), arr(s, b, "snr_db")
            diffs.append(np.abs(sa[:, None] - sb[None, :]).ravel())
    x = np.concatenate(diffs)
    return float(np.nanmedian(x))


def pct_below(obs: int, null: np.ndarray) -> float:
    return 100.0 * float(np.mean(null < obs))


# ------------------------------------------------------------------ verdict

def verdict(r: dict) -> tuple[str, dict]:
    ex = {"count > null 97.5th": r["obs"] > r["p975"], "gap IQR >= 0.2 s": r["iqr"] >= 0.2,
          "overlap share <= 0.25": r["overlap"] <= 0.25, "reverse > its null median": r["rev_obs"] > r["rev_med"]}
    tp = {"median |gap| < 0.15 s": r["med_abs_gap"] < 0.15, "gap IQR < 0.1 s": r["iqr"] < 0.1,
          "A-then-B share >= 0.9": r["order"] >= 0.9, "pair SNR diff < random": r["snr_pair"] < r["snr_rand"]}
    sb = {"count <= null 97.5th": r["obs"] <= r["p975"]}
    held = [name for name, c in (("exchange", ex), ("two-part whistle", tp), ("shared bouts", sb)) if all(c.values())]
    v = " and ".join(held) if held else "inconclusive"
    return v, {"exchange": ex, "two-part whistle": tp, "shared bouts": sb}


def closest(counts: dict, target: str, exclude: set) -> str:
    cand = [t for t in SIG if t not in exclude]
    return min(cand, key=lambda t: (abs(counts[t] - counts[target]), t))


# ------------------------------------------------------------------ figures

def fig_gaps(pairs: dict, out: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.5), sharex=True)
    bins = np.arange(-2.3, 2.05, 0.05)
    for ax, key in zip(axes.ravel(), pairs):
        g = pairs[key]["gap"].to_numpy()
        ax.hist(g, bins=bins, color="#3b6ea8", edgecolor="white", linewidth=0.3)
        ax.axvline(0, color="#999", lw=0.8, ls="--")
        ax.set_title(f"{key[0]} then {key[1]} (n = {len(g)})", fontsize=10)
        ax.set_ylabel("pairs")
    for ax in axes[1]:
        ax.set_xlabel("gap = B onset - A offset (s); negative = overlap")
    fig.suptitle("H10: gaps between paired labeled whistles, all 261 sessions, W = 2 s", fontsize=11)
    fig.text(0.99, 0.005, CREDIT, ha="right", va="bottom", fontsize=7, color="#666")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out, dpi=110)
    plt.close(fig)


def fig_nulls(res: list[dict], out: Path) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(11, 5.5))
    for ax, r in zip(axes.ravel(), res):
        ax.hist(r["null"], bins=40, color="#bbb", edgecolor="white", linewidth=0.3)
        ax.axvline(r["obs"], color="#c0392b", lw=2)
        ax.axvline(r["p975"], color="#555", lw=1, ls=":")
        ax.set_title(f"{r['label']}: {r['a']} then {r['b']}\nobserved {r['obs']}, null median {np.median(r['null']):.0f}, "
                     f"{r['pct']:.1f}th pct", fontsize=9)
        ax.set_xlabel("pairs within 2 s")
    fig.suptitle("H10: observed count (red) vs circular time-shift null of B (2,000 draws); dotted = 97.5th", fontsize=11)
    fig.text(0.99, 0.005, CREDIT, ha="right", va="bottom", fontsize=7, color="#666")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out, dpi=100)
    plt.close(fig)


def fig_all_pairs(mat: np.ndarray, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    m = np.ma.masked_invalid(mat)
    im = ax.imshow(m, cmap="RdBu_r", vmin=0, vmax=100)
    for i in range(len(SIG)):
        for j in range(len(SIG)):
            if not np.isnan(mat[i, j]):
                ax.text(j, i, f"{mat[i, j]:.0f}", ha="center", va="center", fontsize=8)
    ax.set_xticks(range(len(SIG)), SIG)
    ax.set_yticks(range(len(SIG)), SIG)
    ax.set_xlabel("B (follows within 2 s)")
    ax.set_ylabel("A")
    fig.colorbar(im, ax=ax, label="percentile of observed count in shift null")
    ax.set_title("H10, descriptive: every ordered pair of signature types", fontsize=10)
    fig.text(0.99, 0.005, CREDIT, ha="right", va="bottom", fontsize=7, color="#666")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out, dpi=100)
    plt.close(fig)


def spec(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x, sr = sf.read(path, dtype="float64")
    if x.ndim > 1:
        x = x.mean(1)
    f, t, z = signal.stft(x, fs=sr, window="hann", nperseg=1024, noverlap=896, boundary=None, padded=False)
    db = 20 * np.log10(np.abs(z) + 1e-10)
    keep = (f >= 2000) & (f <= 22000)
    return f[keep] / 1000, t, db[keep]


def draw(ax, folder: Path, file: str, t0: float, t_ref: float, lim: tuple[float, float]):
    f, t, db = spec(folder / file)
    lo, hi = np.percentile(db, 75), np.percentile(db, 99.8)
    ax.pcolormesh(t + t0 - t_ref, f, db, shading="auto", cmap="magma", vmin=lo, vmax=hi, rasterized=True)
    ax.set_xlim(*lim)
    ax.set_ylim(2, 22)


def fig_pair_sheets(folder: Path, sample: pd.DataFrame, a: str, b: str, outdir: Path) -> list[str]:
    names = []
    per = 5
    for k in range(0, len(sample), per):
        chunk = sample.iloc[k:k + per]
        fig, axes = plt.subplots(2 * len(chunk), 1, figsize=(9, 2.1 * len(chunk) + 0.6),
                                 gridspec_kw={"hspace": 0.08})
        axes = np.atleast_1d(axes)
        # one time axis for the whole sheet, so the bottom axis applies to every row
        lim = (-0.15, float((np.maximum(chunk["a_off"], chunk["b_off"]) - chunk["a_on"]).max()) + 0.15)
        for i, (_, r) in enumerate(chunk.iterrows()):
            for j, (who, f0, on, off) in enumerate(((a, r["a_file"], r["a_on"], r["a_off"]),
                                                    (b, r["b_file"], r["b_on"], r["b_off"]))):
                ax = axes[2 * i + j]
                draw(ax, folder, f0, on, r["a_on"], lim)
                for x in (r["a_on"] - r["a_on"], r["a_off"] - r["a_on"]):
                    ax.axvline(x, color="#4fc3f7", lw=0.8, ls="--")
                for x in (r["b_on"] - r["a_on"], r["b_off"] - r["a_on"]):
                    ax.axvline(x, color="#aed581", lw=0.8, ls=":")
                box = {"facecolor": "black", "alpha": 0.6, "pad": 1.5, "edgecolor": "none"}
                ax.text(0.995, 0.92, f"{r['pair_id']} {who}, idx {r['a_index'] if j == 0 else r['b_index']}, "
                        f"SNR {r['a_snr'] if j == 0 else r['b_snr']:.1f} dB" + (f", gap {r['gap']:+.3f} s" if j else ""),
                        transform=ax.transAxes, color="white", fontsize=7.5, va="top", ha="right", bbox=box)
                ax.set_ylabel("kHz", fontsize=7)
                ax.tick_params(labelsize=7, labelbottom=(j == 1))
        axes[-1].set_xlabel("seconds from A onset (blue dashed = A on/off, green dotted = B on/off)", fontsize=8)
        fig.suptitle(f"H10 direct reading: {a} then {b}, pairs {chunk['pair_id'].iloc[0]} to {chunk['pair_id'].iloc[-1]}",
                     fontsize=10)
        fig.text(0.99, 0.003, CREDIT, ha="right", va="bottom", fontsize=7, color="#666")
        fig.subplots_adjust(top=0.95, bottom=0.07, left=0.08, right=0.98)
        name = f"pairs-{a.lower()}-{b.lower()}-{k // per + 1}.png"
        fig.savefig(outdir / name, dpi=84)
        plt.close(fig)
        names.append(name)
    return names


TYPE_ORDER = SIG + ["NSW_1", "NSW_2", "NSW_3"]
COLORS = dict(zip(TYPE_ORDER, ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#e377c2", "#8c564b",
                               "#7f7f7f", "#bcbd22", "#17becf"]))


def fig_rasters(d: pd.DataFrame, names: list[str], out: Path, zoom: bool = False, focus: list | None = None) -> None:
    fig, axes = plt.subplots(len(names), 1, figsize=(11, 2.4 * len(names)))
    for k, (ax, n) in enumerate(zip(np.atleast_1d(axes), names)):
        g = d[d["name"] == n]
        if zoom:
            # the densest 60 s: the window starting at a labeled onset with most onsets (of the focus types if given)
            gf = g if focus is None else g[g["type"].isin(focus[k])]
            on = np.sort(gf["onset"].to_numpy())
            c = np.searchsorted(on, on + 60) - np.arange(len(on))
            t0 = on[int(np.argmax(c))] - 2
            g = g[(g["onset"] >= t0) & (g["onset"] <= t0 + 62)]
        for y, t in enumerate(TYPE_ORDER):
            gt = g[g["type"] == t]
            ax.broken_barh(list(zip(gt["onset"], gt["duration"])), (y - 0.35, 0.7), color=COLORS[t])
        ax.set_yticks(range(len(TYPE_ORDER)), TYPE_ORDER, fontsize=7)
        ax.invert_yaxis()
        if not zoom:
            ax.set_xlim(0, g["recording_duration"].iloc[0])
        what = "" if not zoom else (" in its densest minute" if focus is None else
                                    f" in its densest minute of {focus[k][0]} and {focus[k][1]}")
        ax.set_title(f"{n} ({g['split'].iloc[0]}): {len(g)} labeled whistles" + what,
                     fontsize=9)
        ax.set_xlabel("seconds into session", fontsize=8)
        ax.tick_params(axis="x", labelsize=7)
    fig.text(0.99, 0.003, CREDIT, ha="right", va="bottom", fontsize=7, color="#666")
    fig.tight_layout(rect=(0, 0.015, 1, 1))
    fig.savefig(out, dpi=90)
    plt.close(fig)


# ------------------------------------------------------------------ main

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data", type=Path, help="folder with labels.csv and train/ validation/ test/ wav clips")
    p.add_argument("--figures", type=Path, default=Path(__file__).resolve().parent.parent / "assets/figures/h10")
    p.add_argument("--sample-csv", type=Path, default=None, help="write the sampled pairs for reading here")
    p.add_argument("--no-spectrograms", action="store_true", help="draw every figure except the pair spectrograms")
    p.add_argument("--no-figures", action="store_true", help="print the tables only (numpy and pandas only)")
    args = p.parse_args(argv)
    t_start = time.time()
    figs = not args.no_figures
    if figs:
        load_plotting()
        args.figures.mkdir(parents=True, exist_ok=True)

    d = load(args.data)
    ss = by_session(d)
    counts = d["type"].value_counts().to_dict()
    print("# H10 (T02) pair timing\n")
    print(f"labels.csv sha256 {SHA[:16]} ok; {len(d)} labeled whistles in {len(ss)} sessions; W = {W:g} s; "
          f"{N_NULL} shifts; seed {SEED}")
    print("Whistles per signature type: " + ", ".join(f"{t} {counts[t]}" for t in SIG))
    ties = int(d.duplicated(["name", "onset"], keep=False).sum())
    print(f"Rows sharing session and onset with another row: {ties}")

    # descriptive: every ordered pair of signature types
    mat = np.full((len(SIG), len(SIG)), np.nan)
    allp = {}
    for i, a in enumerate(SIG):
        for j, b in enumerate(SIG):
            if a != b:
                o, nl = null_counts(ss, a, b, 100 * i + j)
                mat[i, j] = pct_below(o, nl)
                allp[(a, b)] = (o, nl)

    res, verdict_rows, pair_tables = [], [], {}
    for a, b in MAIN:
        a2 = closest(counts, a, {a, b})
        b2 = closest(counts, b, {a, b, a2})
        for label, x, y in (("main", a, b), ("reverse", b, a), ("control", a2, b2)):
            o, nl = allp[(x, y)]
            res.append({"label": label, "a": x, "b": y, "obs": o, "null": nl, "p975": float(np.percentile(nl, 97.5)),
                        "pct": pct_below(o, nl), "main": (a, b)})

    print("\n## Counts against the circular shift null (B shifted, A fixed)\n")
    print("| For | Role | A then B | Observed | Null median | Null 2.5th to 97.5th | Percentile below | Obs / null median |")
    print("| --- | --- | --- | ---: | ---: | --- | ---: | ---: |")
    for r in res:
        med = float(np.median(r["null"]))
        print(f"| {r['main'][0]}-{r['main'][1]} | {r['label']} | {r['a']} then {r['b']} | {r['obs']} | {med:.0f} | "
              f"{np.percentile(r['null'], 2.5):.0f} to {r['p975']:.0f} | {r['pct']:.1f} | {r['obs'] / max(med, 1):.2f} |")

    print("\n## Gaps, order and SNR\n")
    print("| A then B | Pairs | Sessions | Gap median (s) | Gap IQR (q25 to q75) | Median abs gap | Overlap share | "
          "A-then-B share of joint | B with A just before | Pair abs SNR diff (median) | Random A x B (median) |")
    print("| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for a, b in MAIN + [(b, a) for a, b in MAIN]:
        m = matched(ss, a, b)
        pair_tables[(a, b)] = m
    for a, b in MAIN + [(b, a) for a, b in MAIN]:
        m = pair_tables[(a, b)]
        g = m["gap"].to_numpy()
        q25, q50, q75 = np.percentile(g, [25, 50, 75])
        rev = pair_tables[(b, a)]
        order = len(m) / (len(m) + len(rev))
        kb, nb = b_preceded_share(ss, a, b)
        snr_pair = float(np.nanmedian(np.abs(m["a_snr"] - m["b_snr"])))
        snr_rand = random_snr_diff(ss, a, b, set(m["session"]))
        print(f"| {a} then {b} | {len(m)} | {m['session'].nunique()} | {q50:+.3f} | {q25:+.3f} to {q75:+.3f} "
              f"(IQR {q75 - q25:.3f}) | {np.median(np.abs(g)):.3f} | {np.mean(g < 0):.3f} ({int((g < 0).sum())}) | "
              f"{order:.3f} ({len(m)} of {len(m) + len(rev)}) | {kb} of {nb} ({kb / nb:.3f}) | {snr_pair:.2f} dB | "
              f"{snr_rand:.2f} dB |")
        if (a, b) in MAIN:
            r = next(x for x in res if x["label"] == "main" and (x["a"], x["b"]) == (a, b))
            rv = next(x for x in res if x["label"] == "reverse" and (x["b"], x["a"]) == (a, b))
            r.update(iqr=q75 - q25, overlap=float(np.mean(g < 0)), med_abs_gap=float(np.median(np.abs(g))),
                     order=order, snr_pair=snr_pair, snr_rand=snr_rand, rev_obs=rv["obs"],
                     rev_med=float(np.median(rv["null"])))
            verdict_rows.append(r)

    print("\n## Gap spread by split and session (descriptive)\n")
    print("| A then B | Split | Pairs | Gap median (s) | Overlap share |")
    print("| --- | --- | ---: | ---: | ---: |")
    for a, b in MAIN:
        m = pair_tables[(a, b)]
        for sp, g in m.groupby("a_split"):
            print(f"| {a} then {b} | {sp} | {len(g)} | {g['gap'].median():+.3f} | {np.mean(g['gap'] < 0):.3f} |")
        top = m.groupby("session").size().reset_index(name="n").sort_values(["n", "session"], ascending=[False, True])
        top = top.set_index("session")["n"]  # most pairs first, ties by name
        print(f"| {a} then {b} | top sessions | {', '.join(f'{k} {v}' for k, v in top.head(3).items())} | | |")
        rest = m[m["session"] != top.index[0]]
        print(f"| {a} then {b} | without {top.index[0]} | {len(rest)} | {rest['gap'].median():+.3f} "
              f"(IQR {rest['gap'].quantile(0.75) - rest['gap'].quantile(0.25):.3f}) | {np.mean(rest['gap'] < 0):.3f} |")

    print("\n## Gap bins, and each type's gaps to its own next whistle (descriptive)\n")
    print("| Pairs | n | < 0 | 0 to 0.5 | 0.5 to 1 | 1 to 1.5 | 1.5 to 2 | Median gap (s) | IQR |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    edges = [-np.inf, 0, 0.5, 1, 1.5, np.inf]
    rows = [(f"{a} then {b}", pair_tables[(a, b)]["gap"].to_numpy()) for a, b in MAIN + [(b, a) for a, b in MAIN]]
    for t in ["Neo", "Dana", "Nana", "Yosefa"]:
        gs = []
        for sv in ss:
            on, off = arr(sv, t, "onset"), arr(sv, t, "offset")
            if len(on) > 1:
                x = on[1:] - off[:-1]  # rows are sorted by onset within a session
                gs.append(x[x <= W])
        rows.append((f"{t} then {t} (next {t})", np.concatenate(gs)))
    for lab, g in rows:
        h_ = np.histogram(g, bins=edges)[0]
        q25, q50, q75 = np.percentile(g, [25, 50, 75])
        print(f"| {lab} | {len(g)} | " + " | ".join(str(int(v)) for v in h_) + f" | {q50:+.3f} | {q75 - q25:.3f} |")

    print("\n## Overlapping pairs: how much of the shorter box is shared (descriptive)\n")
    print("| A then B | Overlapping pairs | Overlap >= 50% of shorter box | B box inside A box | Median overlap (s) |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for a, b in MAIN + [(b, a) for a, b in MAIN]:
        m = pair_tables[(a, b)]
        o = m[m["gap"] < 0]
        ov = np.minimum(o["a_off"], o["b_off"]) - o["b_on"]
        short = np.minimum(o["a_off"] - o["a_on"], o["b_off"] - o["b_on"])
        inside = int(((o["b_off"] <= o["a_off"])).sum())
        print(f"| {a} then {b} | {len(o)} | {int((ov >= 0.5 * short).sum())} | {inside} | "
              f"{np.median(ov) if len(o) else float('nan'):.3f} |")
    print("\nDataset-wide, labeled boxes of two different types that share at least half of the shorter box "
          "(same session; descriptive):\n")
    dbl = {}
    for name, g in d.groupby("name", sort=True):
        on, off, ty = g["onset"].to_numpy(), g["offset"].to_numpy(), g["type"].to_numpy()
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                if on[j] >= off[i]:
                    break
                ov = min(off[i], off[j]) - on[j]
                if ty[i] != ty[j] and ov >= 0.5 * min(off[i] - on[i], off[j] - on[j]):
                    key = tuple(sorted((ty[i], ty[j])))
                    dbl[key] = dbl.get(key, 0) + 1
    print("| Types | Box pairs |")
    print("| --- | ---: |")
    for k, v in sorted(dbl.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"| {k[0]} and {k[1]} | {v} |")
    print(f"| all | {sum(dbl.values())} |")

    print("\n## Chains (descriptive): an A then B pair whose B is followed by A again within 2 s\n")
    for a, b in MAIN:
        m = pair_tables[(a, b)]
        back = pair_tables[(b, a)]
        keys = set(zip(back["session"], back["a_index"]))
        k = sum((sv, bi) in keys for sv, bi in zip(m["session"], m["b_index"]))
        print(f"- {a} then {b} then {a}: {k} of {len(m)} pairs")

    print("\n## Verdict by the plan's rules\n")
    for r in verdict_rows:
        v, conds = verdict(r)
        print(f"**{r['a']} then {r['b']}: {v}.**")
        for k, c in conds.items():
            print(f"- {k}: " + "; ".join(f"{n} {'yes' if ok else 'no'}" for n, ok in c.items()))
        print()

    print("## Every ordered pair of signature types (descriptive, not part of the verdict)\n")
    print("Sorted by observed / null mean. Local null: one common shift of B of 5 to 60 s either way (sensitivity, "
          "not in the plan), which keeps minute-scale co-activity.\n")
    print("| A then B | Observed | Null mean | Null 97.5th | Percentile below | Obs / null mean | "
          "Local null mean | Local 97.5th | Local percentile below |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    loc = {k: null_counts(ss, k[0], k[1], 100 * SIG.index(k[0]) + SIG.index(k[1]), local=True)[1] for k in allp}
    order_keys = sorted(allp, key=lambda k: -(allp[k][0] + 0.5) / (allp[k][1].mean() + 0.5))
    for k in order_keys:
        o, nl = allp[k]
        print(f"| {k[0]} then {k[1]} | {o} | {nl.mean():.1f} | {np.percentile(nl, 97.5):.0f} | {pct_below(o, nl):.1f} | "
              f"{o / max(nl.mean(), 0.05):.1f} | {loc[k].mean():.1f} | {np.percentile(loc[k], 97.5):.0f} | "
              f"{pct_below(o, loc[k]):.1f} |")
    above = sum(1 for o, nl in allp.values() if o > np.percentile(nl, 97.5))
    above_l = sum(1 for k in allp if allp[k][0] > np.percentile(loc[k], 97.5))
    print(f"\nOrdered pairs above their null 97.5th: {above} of {len(allp)}; above the local null's 97.5th: "
          f"{above_l} of {len(allp)}")
    for a, b in MAIN + [(b, a) for a, b in MAIN]:
        print(f"Local null, {a} then {b}: observed {allp[(a, b)][0]}, local null mean {loc[(a, b)].mean():.1f}, "
              f"97.5th {np.percentile(loc[(a, b)], 97.5):.0f}, percentile below {pct_below(allp[(a, b)][0], loc[(a, b)]):.1f}")

    # repeats vs switches: next labeled whistle (any of the ten types) in the same session
    print("\n## Repeat or switch: the next labeled whistle in the same session (descriptive)\n")
    print("| Type | Whistles | Next within 2 s | Same type within 2 s | Expected same from session mix | "
          "Same type, any gap | Expected, any gap |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    rep = []
    for name, g in d.groupby("name", sort=True):
        t = g["type"].to_numpy()
        on, off = g["onset"].to_numpy(), g["offset"].to_numpy()
        n = len(t)
        for i in range(n - 1):
            share = ((t == t[i]).sum() - 1) / (n - 1)
            rep.append((t[i], on[i + 1] <= off[i] + W, t[i + 1] == t[i], share))
    rep = pd.DataFrame(rep, columns=["type", "within", "same", "exp"])
    for ty in TYPE_ORDER:
        r = rep[rep["type"] == ty]
        rw = r[r["within"]]
        print(f"| {ty} | {counts.get(ty, 0)} | {len(rw)} | {rw['same'].mean():.3f} | {rw['exp'].mean():.3f} | "
              f"{r['same'].mean():.3f} | {r['exp'].mean():.3f} |")
    rw = rep[rep["within"]]
    print(f"| all | {len(d)} | {len(rw)} | {rw['same'].mean():.3f} | {rw['exp'].mean():.3f} | {rep['same'].mean():.3f} | "
          f"{rep['exp'].mean():.3f} |")

    # rasters: the two sessions with most labeled whistles, plus the session at the median count
    per = d.groupby("name").size().sort_values(ascending=False, kind="stable")
    med_name = per.index[len(per) // 2]
    ras = list(per.index[:2]) + [med_name]
    tops = []
    for a, b in MAIN:
        vc = pair_tables[(a, b)].groupby("session").size()
        tops.append((sorted(vc[vc == vc.max()].index)[0], (a, b)))
    print(f"\nRaster sessions (two with most labeled whistles, then the median): "
          + ", ".join(f"{n} ({per[n]})" for n in ras) + "; session with most pairs (ties by name): "
          + ", ".join(f"{a} then {b}: {n}" for n, (a, b) in tops))
    if figs:
        fig_rasters(d, ras, args.figures / "raster-sessions.png")
        fig_rasters(d, ras, args.figures / "raster-densest-minute.png", zoom=True)
        fig_rasters(d, [n for n, _ in tops], args.figures / "raster-pair-sessions.png", zoom=True,
                    focus=[ab for _, ab in tops])
        fig_gaps({k: pair_tables[k] for k in MAIN + [(b, a) for a, b in MAIN]}, args.figures / "gap-histograms.png")
        fig_nulls(res, args.figures / "null-distributions.png")
        fig_all_pairs(mat, args.figures / "all-pairs-percentile.png")

    rng = np.random.default_rng(SEED)
    samples = []
    for a, b in MAIN:
        m = pair_tables[(a, b)]
        pick = np.sort(rng.choice(len(m), size=min(N_READ, len(m)), replace=False))
        s = m.iloc[pick].copy()
        s.insert(0, "pair_id", [f"{a[:2].upper()}{b[:2].upper()}{i + 1:02d}" for i in range(len(s))])
        s.insert(1, "pair", f"{a} then {b}")
        samples.append(s)
        if figs and not args.no_spectrograms:
            fig_pair_sheets(args.data, s, a, b, args.figures)
    sample = pd.concat(samples)
    if args.sample_csv:
        sample.to_csv(args.sample_csv, index=False, float_format="%.4f")
    print(f"\nPairs drawn for direct reading: {len(sample)} ({', '.join(sample['pair'].unique())})")
    print(f"Runtime {time.time() - t_start:.1f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
