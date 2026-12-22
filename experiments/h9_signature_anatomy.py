"""H9: what each signature whistle looks like, read by eye (plan: h9-signature-anatomy-plan.md)

No trained model of any kind. Needs numpy, scipy, matplotlib, pandas and Pillow
(Pillow comes with matplotlib; it is used only to shrink the PNG files).

    python3 -I experiments/h9_signature_anatomy.py "$D/S01/classification-unbalanced"
    # options: --reading-dir DIR   also write the unlabeled sheets the reader looked at
    #          --figures DIR       where to write figures (default assets/figures/h9)
    #          --codes FILE        hand codes (default experiments/h9-reading.csv)

Reads `labels.csv` and the wav clips of an OpenWhistle classification export (S01).
`f0.csv` (the dataset's own pitch tracker) is not read.

1. Sample. For each of the seven signature types, in the order of TYPES, clips of
   all splits are put in a random order with one generator seeded SEED (draws are
   made type by type, so the order of TYPES matters). Clips are grouped by calendar
   month of their session (Nov 2019 to Mar 2020) and drawn round-robin over the
   months in date order, taking each month's next clip whose session has not yet
   given 3; a month that runs out is skipped. 30 clips per type (Shy: as many as
   the rule gives, up to 30). The draw order is the reading order: positions 1 to
   10 fixed the core description, 11 to 30 were coded with it.
2. Spectrogram. scipy.signal.stft, Hann window of 1024 samples (23 ms, 43 Hz bins),
   hop 256 (5.8 ms), power in dB. Shown 3 to 22 kHz, 0 to T_MAX seconds for every
   panel. Each panel's colour range is its own 99.5th percentile in band down 45 dB.
3. Contour (only for the automatic check, drawn after the hand codes were written).
   Each frequency bin first has its median over the clip subtracted (this removes
   steady noise bands such as the 3 to 5 kHz floor). In each frame, the strongest
   bin in 3 to 22 kHz. Start at the frame whose peak stands highest above its
   frame median; walk forward and backward, each step taking the
   strongest bin within MAX_JUMP_HZ of the last accepted frequency. A frame is
   accepted when that bin is at least PEAK_DB above the frame's median in band;
   otherwise it is a gap and the window widens by MAX_JUMP_HZ per gap frame. Kept
   frequencies are median filtered over 5 frames.
4. Features per clip: duration (labels.csv), 5th and 95th percentile of the
   contour, and turning points: local maxima and minima of the smoothed contour
   with a prominence of at least 0.5 kHz (scipy.signal.find_peaks).
5. Verdict from the hand codes, by the plan's rules (readable = core_match not
   "unreadable"; match = "yes" or "partly").
"""

from __future__ import annotations

import argparse
import hashlib
import io
import re
import sys
import warnings
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal
from scipy.io import wavfile

warnings.filterwarnings("ignore", category=wavfile.WavFileWarning)  # extra chunks in the wavs

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SEED = 20261222
LABELS_SHA256 = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
TYPES = ["SW_Dana", "SW_Luna", "SW_Nana", "SW_Neo", "SW_Nikita", "SW_Yosefa", "SW_Shy"]
VERDICT_TYPES = TYPES[:6]
N_PER_TYPE = 30
MAX_PER_SESSION = 3
N_FIX = 10
F_LO, F_HI = 3000.0, 22000.0
NPERSEG, HOP = 1024, 256
DYN_DB = 45.0
MAX_JUMP_HZ = 700.0
PEAK_DB = 8.0
PROMINENCE_HZ = 500.0
CREDIT = "Data: OpenWhistle (Mustun et al. 2026), CC BY 4.0"
MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
REPO = Path(__file__).resolve().parents[1]


def session_date(name: str) -> date:
    m = re.match(r"Exp_(\d{2})_([A-Za-z]{3})_(\d{4})_", name)
    if m:
        return date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
    m = re.match(r"(\d{2})-(\d{2})-(\d{2})-", name)  # 13-11-19-1221 is 2019-11-13
    if m:
        return date(2000 + int(m.group(3)), int(m.group(2)), int(m.group(1)))
    raise ValueError(name)


def load_labels(data: Path) -> pd.DataFrame:
    raw = (data / "labels.csv").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != LABELS_SHA256:
        sys.exit(f"labels.csv sha256 {digest} is not the expected {LABELS_SHA256}")
    df = pd.read_csv(io.BytesIO(raw))
    df["date"] = df["name"].map(session_date)
    df["month"] = df["date"].map(lambda d: d.year * 100 + d.month)
    return df


def draw_sample(df: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for t in TYPES:
        sub = df[df.label_name == t].sort_values(["split", "index"]).reset_index(drop=True)
        sub = sub.iloc[rng.permutation(len(sub))]
        queues = {m: list(g.index) for m, g in sub.groupby("month", sort=True)}
        per_session: dict[str, int] = {}
        picked: list[int] = []
        while len(picked) < N_PER_TYPE and any(queues.values()):
            for m in sorted(queues):
                q = queues[m]
                while q:
                    i = q.pop(0)
                    s = sub.loc[i, "name"]
                    if per_session.get(s, 0) < MAX_PER_SESSION:
                        per_session[s] = per_session.get(s, 0) + 1
                        picked.append(i)
                        break
                if len(picked) >= N_PER_TYPE:
                    break
        out = sub.loc[picked].copy()
        out["position"] = np.arange(1, len(out) + 1)
        rows.append(out)
    return pd.concat(rows, ignore_index=True)


def spectrogram(path: Path):
    sr, x = wavfile.read(path)
    x = x.astype(np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    f, t, z = signal.stft(x, fs=sr, window="hann", nperseg=NPERSEG, noverlap=NPERSEG - HOP,
                          boundary=None, padded=False)
    band = (f >= F_LO) & (f <= F_HI)
    p = 10 * np.log10(np.abs(z[band]) ** 2 + 1e-12)
    return f[band], t, p


def contour(f: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Spectral-peak contour with a continuity rule; NaN where no peak was accepted."""
    n = p.shape[1]
    out = np.full(n, np.nan)
    if n == 0:
        return out
    p = p - np.median(p, axis=1, keepdims=True)  # remove steady noise bands (per-bin median)
    med = np.median(p, axis=0)
    start = int(np.argmax(p.max(axis=0) - med))
    out[start] = f[np.argmax(p[:, start])]
    df = f[1] - f[0]
    for step in (1, -1):
        last, gap = out[start], 0
        j = start + step
        while 0 <= j < n:
            width = MAX_JUMP_HZ * (1 + gap)
            win = np.abs(f - last) <= width + df / 2
            k = np.flatnonzero(win)[np.argmax(p[win, j])]
            if p[k, j] - med[j] >= PEAK_DB:
                out[j], last, gap = f[k], f[k], 0
            else:
                gap += 1
            j += step
    keep = ~np.isnan(out)
    if keep.sum() >= 5:
        out[keep] = signal.medfilt(out[keep], 5)
    return out


def features(c: np.ndarray) -> dict:
    k = c[~np.isnan(c)]
    if len(k) < 5:
        return dict(f_low_khz=np.nan, f_high_khz=np.nan, f_start_khz=np.nan, f_end_khz=np.nan,
                    turning_points=np.nan, kept_share=0.0)
    hi = signal.find_peaks(k, prominence=PROMINENCE_HZ)[0]
    lo = signal.find_peaks(-k, prominence=PROMINENCE_HZ)[0]
    tenth = max(1, len(k) // 10)
    return dict(f_low_khz=np.percentile(k, 5) / 1000, f_high_khz=np.percentile(k, 95) / 1000,
                f_start_khz=np.median(k[:tenth]) / 1000, f_end_khz=np.median(k[-tenth:]) / 1000,
                turning_points=len(hi) + len(lo), kept_share=len(k) / len(c))


def shrink_png(path: Path, colors: int = 64) -> None:
    from PIL import Image
    im = Image.open(path).convert("RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    im.save(path, optimize=True)


def panel(ax, f, t, p, t_max, title=None, c=None, label_axes=False):
    vmax = np.percentile(p, 99.5)
    ax.imshow(p, origin="lower", aspect="auto", cmap="gray_r", vmin=vmax - DYN_DB, vmax=vmax,
              extent=[0, t[-1] + HOP / 44100 if len(t) else 0, f[0] / 1000, f[-1] / 1000],
              interpolation="nearest")
    if c is not None:
        ax.plot(t, c / 1000, color="tab:red", lw=0.8)
    ax.set_xlim(0, t_max)
    ax.set_ylim(F_LO / 1000, F_HI / 1000)
    ax.set_xticks(np.arange(0, t_max + 1e-9, 0.5))
    ax.set_yticks([5, 10, 15, 20])
    ax.tick_params(labelsize=6, length=2, pad=1)
    if not label_axes:
        ax.set_xticklabels([])
        ax.set_yticklabels([])
    if title:
        ax.set_title(title, fontsize=7, pad=2, loc="left")


def sheet(specs, items, t_max, path, ncols, title, dpi, with_contour=False, panel_w=2.2, panel_h=1.5):
    n = len(items)
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(panel_w * ncols, panel_h * nrows + 0.6),
                             squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for k, (key, label) in enumerate(items):
        ax = axes.flat[k]
        ax.axis("on")
        f, t, p, c = specs[key]
        panel(ax, f, t, p, t_max, label, c if with_contour else None,
              label_axes=(k % ncols == 0 and k // ncols == nrows - 1))
    fig.suptitle(title, fontsize=9, x=0.01, ha="left")
    fig.text(0.01, 0.005, f"Axes: 0 to {t_max:.1f} s, 3 to 22 kHz, same for every panel. {CREDIT}",
             fontsize=6)
    fig.tight_layout(rect=[0, 0.02, 1, 0.97], h_pad=0.4, w_pad=0.3)
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
    shrink_png(path)


def short_session(name: str) -> str:
    d = session_date(name)
    m = re.search(r"_(\d{4})(am|pm)$", name)
    return f"{d:%d%b}" + (f" {m.group(1)}" if m else "")


def verdict(codes: pd.DataFrame) -> tuple[str, pd.DataFrame]:
    rows = []
    for t in TYPES:
        c = codes[codes.label_name == t]
        r = c[c.core_match != "unreadable"]
        n_r = len(r)
        match = r.core_match.isin(["yes", "partly"]).sum()
        loops = r.loop_count.dropna().astype(int).value_counts().sort_index()
        common = [int(v) for v, k in loops.items() if n_r and k / n_r >= 0.10]
        rows.append(dict(type=t, sampled=len(c), sessions=c.session.nunique(), readable=n_r,
                         yes=(r.core_match == "yes").sum(), partly=(r.core_match == "partly").sum(),
                         no=(r.core_match == "no").sum(),
                         unreadable=(c.core_match == "unreadable").sum(),
                         match_share=match / n_r if n_r else np.nan,
                         yes_share=(r.core_match == "yes").sum() / n_r if n_r else np.nan,
                         loop_counts=" ".join(f"{int(v)}:{k}" for v, k in loops.items()),
                         loop_values_ge10pct=len(common)))
    tab = pd.DataFrame(rows)
    v6 = tab[tab.type.isin(VERDICT_TYPES)]
    n80 = int((v6.match_share >= 0.80).sum())
    n60 = int((v6.match_share < 0.60).sum())
    nloop = int((v6.loop_values_ge10pct >= 2).sum())
    if n80 >= 5 and nloop >= 3:
        v = "supported"
    elif n60 >= 3:
        v = "refuted"
    else:
        v = "inconclusive"
    msg = (f"types with >=80% match: {n80} of 6 (need 5); types with >=2 loop counts each >=10%: "
           f"{nloop} of 6 (need 3); types below 60% match: {n60} of 6 (refuted at 3). Verdict: {v}")
    return msg, tab


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("--reading-dir", type=Path)
    ap.add_argument("--figures", type=Path, default=REPO / "assets" / "figures" / "h9")
    ap.add_argument("--codes", type=Path, default=REPO / "experiments" / "h9-reading.csv")
    a = ap.parse_args()
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)

    df = load_labels(a.data)
    s = draw_sample(df)
    print(f"labels.csv: {len(df)} clips, sha256 ok. Sample: {len(s)} clips")
    t_max = float(np.ceil(s.duration.max() * 10) / 10)
    specs = {}
    for r in s.itertuples():
        f, t, p = spectrogram(a.data / r.file)
        specs[(r.split, r.index)] = (f, t, p, contour(f, p))

    count = s.groupby("label_name").agg(clips=("index", "size"), sessions=("name", "nunique"),
                                         months=("month", "nunique"),
                                         median_duration_s=("duration", "median"))
    per_month = s.pivot_table(index="label_name", columns="month", values="index", aggfunc="size",
                              fill_value=0)
    print("\nSample per type\n", count.round(3).to_string(), "\n\nClips per month\n",
          per_month.to_string(), sep="")

    if a.reading_dir:  # unlabeled sheets: position and duration only
        a.reading_dir.mkdir(parents=True, exist_ok=True)
        for tname in TYPES:
            st = s[s.label_name == tname]
            items = [((r.split, r.index), f"{r.position}  ({r.duration:.2f} s)")
                     for r in st.itertuples()]
            sheet(specs, items[:N_FIX], t_max, a.reading_dir / f"{tname}-A.png", 5,
                  f"{tname} positions 1 to {N_FIX}", 110, panel_w=3.2, panel_h=2.4)
            if len(items) > N_FIX:
                sheet(specs, items[N_FIX:], t_max, a.reading_dir / f"{tname}-B.png", 5,
                      f"{tname} positions {N_FIX + 1} to {len(items)}", 110, panel_w=3.2,
                      panel_h=2.4)
        s[["label_name", "position", "split", "index", "name", "whistle_type", "duration"]].to_csv(
            a.reading_dir / "sample.csv", index=False)
        for tname in TYPES:  # contour overlays, to check the automatic contour by eye
            st = s[s.label_name == tname]
            items = [((r.split, r.index), f"{r.position}") for r in st.itertuples()]
            sheet(specs, items, t_max, a.reading_dir / f"{tname}-contour.png", 6,
                  f"{tname}: automatic contour (red) over the spectrogram", 90, with_contour=True)
        print(f"\nReading sheets in {a.reading_dir}")

    if not a.codes.exists():
        print(f"\nNo hand codes at {a.codes}; stopping before the verdict.")
        return
    codes = pd.read_csv(a.codes)
    key = ["split", "index"]
    if set(map(tuple, codes[key].values)) != set(map(tuple, s[key].values)):
        sys.exit("hand-code rows do not match the sample")
    m = s.merge(codes[key + ["core_match", "loop_count", "notes"]], on=key)
    feats = pd.DataFrame([features(specs[(r.split, r.index)][3]) for r in m.itertuples()])
    m = pd.concat([m.reset_index(drop=True), feats], axis=1)

    msg, tab = verdict(codes)
    print("\nHand reading per type (readable = not 'unreadable'; match = yes or partly)\n",
          tab.round(3).to_string(index=False), "\n\n", msg, sep="")

    # Automatic check of the reading
    m["rising"] = (m.f_end_khz > m.f_start_khz).astype(float)
    r = m[m.core_match != "unreadable"]
    auto = r.groupby("label_name").agg(
        n=("index", "size"), dur_med=("duration", "median"),
        dur_iqr=("duration", lambda x: x.quantile(.75) - x.quantile(.25)),
        flow_med=("f_low_khz", "median"), fhigh_med=("f_high_khz", "median"),
        fstart_med=("f_start_khz", "median"), fend_med=("f_end_khz", "median"),
        rising_share=("rising", "mean"),
        turn_med=("turning_points", "median"), kept_med=("kept_share", "median"))
    print("\nAutomatic contour features, readable clips\n", auto.round(2).to_string(), sep="")
    rho = []
    for tname, g in r.groupby("label_name"):
        g = g.dropna(subset=["loop_count"])
        if g.loop_count.nunique() > 1:
            rd = g[["loop_count", "duration"]].rank().corr().iloc[0, 1]
            rt = g[["loop_count", "turning_points"]].rank().corr().iloc[0, 1]
        else:
            rd = rt = np.nan
        rho.append(dict(type=tname, n=len(g), rho_loops_duration=rd, rho_loops_turning=rt))
    print("\nSpearman rho of hand loop count with duration and with automatic turning points\n",
          pd.DataFrame(rho).round(2).to_string(index=False), sep="")
    by_loop = r.dropna(subset=["loop_count"]).groupby(["label_name", "loop_count"]).agg(
        n=("index", "size"), dur_med=("duration", "median"), turn_med=("turning_points", "median"),
        flow_med=("f_low_khz", "median"), fhigh_med=("f_high_khz", "median"))
    print("\nBy hand loop count\n", by_loop.round(2).to_string(), sep="")

    sub = m.groupby(["label_name", "whistle_type"]).agg(
        n=("index", "size"), yes=("core_match", lambda x: (x == "yes").sum()),
        partly=("core_match", lambda x: (x == "partly").sum()),
        no=("core_match", lambda x: (x == "no").sum()),
        unreadable=("core_match", lambda x: (x == "unreadable").sum()))
    print("\nHand match by whistle_type subtype\n", sub.to_string(), sep="")

    # Look-alike pairs (also reported, not in the verdict)
    print("\nLook-alike pairs, readable clips: median (IQR) of automatic features; "
          "Mann-Whitney two-sided p")
    from scipy.stats import mannwhitneyu
    for t1, t2 in [("SW_Neo", "SW_Dana"), ("SW_Nana", "SW_Yosefa")]:
        for col in ["duration", "f_start_khz", "f_end_khz", "f_low_khz", "f_high_khz",
                    "turning_points"]:
            x1 = r[r.label_name == t1][col].dropna()
            x2 = r[r.label_name == t2][col].dropna()
            q = lambda x: f"{x.median():.2f} ({x.quantile(.25):.2f} to {x.quantile(.75):.2f})"
            print(f"  {t1} vs {t2} {col}: {q(x1)} vs {q(x2)}; p {mannwhitneyu(x1, x2).pvalue:.3g}")
    capped = m.notes.fillna("").str.contains(r"\bcap", regex=True)
    print("\nClips whose note mentions a cap (top then sharp drop at the end), per type:")
    print(m.assign(capped=capped).groupby("label_name").capped.agg(["sum", "size"]).to_string())
    nana = m[m.label_name == "SW_Nana"].assign(capped=capped)
    print("SW_Nana, capped clips by whistle_type:\n",
          nana.groupby("whistle_type").capped.agg(["sum", "size"]).T.to_string(), sep="")

    # Figures
    out = a.figures
    out.mkdir(parents=True, exist_ok=True)
    for tname in TYPES:
        st = m[m.label_name == tname]
        items = [((x.split, x.index), f"{x.position} {short_session(x.name)} t{x.whistle_type} "
                  f"[{x.core_match[:3]} L{'' if pd.isna(x.loop_count) else int(x.loop_count)}]")
                 for x in st.itertuples()]
        sheet(specs, items, t_max, out / f"h9-sheet-{tname}.png", 6,
              f"{tname}: {len(items)} sampled clips (position, session, subtype, "
              f"[hand match, loop count])", 90)
    pair_figure(m, specs, t_max, out / "h9-lookalikes.png")
    loops_figure(m, specs, t_max, out / "h9-loops.png")
    contour_figure(m, specs, t_max, out / "h9-contours.png")
    total = sum(p.stat().st_size for p in out.glob("*.png"))
    for p in sorted(out.glob("*.png")):
        print(f"{p.name}: {p.stat().st_size / 1024:.0f} KB")
    print(f"figures total {total / 1024 / 1024:.2f} MB")


def _examples(m, tname, n, kinds=("yes",)):
    """The n clips read as core 'yes' with the highest snr_db (clearest to look at)."""
    st = m[(m.label_name == tname) & m.core_match.isin(kinds)]
    return st.sort_values(["snr_db", "position"], ascending=[False, True]).head(n)


def pair_figure(m, specs, t_max, path):
    pairs = [("SW_Neo", "SW_Dana"), ("SW_Nana", "SW_Yosefa")]
    colors = ("tab:blue", "tab:orange")
    fig = plt.figure(figsize=(12, 7.4))
    gs = fig.add_gridspec(4, 6)
    for pi, pair in enumerate(pairs):
        ov = fig.add_subplot(gs[pi * 2:pi * 2 + 2, 4:6])
        for ti, tname in enumerate(pair):
            ex = _examples(m, tname, 4)
            for k in range(4):
                ax = fig.add_subplot(gs[pi * 2 + ti, k])
                x = ex.iloc[k]
                f, t, p, _ = specs[(x["split"], x["index"])]
                panel(ax, f, t, p, t_max, f"{tname} #{x.position}", label_axes=(k == 0))
                for sp in ax.spines.values():
                    sp.set_edgecolor(colors[ti])
                    sp.set_linewidth(1.5)
            st = m[(m.label_name == tname) & (m.core_match != "unreadable")]
            for j, x in enumerate(st.itertuples()):
                c = specs[(x.split, x.index)][3]
                tt = np.arange(len(c)) * HOP / 44100 + NPERSEG / 2 / 44100
                ov.plot(tt, c / 1000, lw=0.6, alpha=0.45, color=colors[ti],
                        label=f"{tname} ({len(st)})" if j == 0 else None)
        ov.set_xlim(0, t_max)
        ov.set_ylim(F_LO / 1000, F_HI / 1000)
        ov.tick_params(labelsize=7)
        ov.set_xlabel("s", fontsize=7)
        ov.set_ylabel("kHz", fontsize=7)
        ov.legend(fontsize=7, loc="upper right")
        ov.set_title("our spectral-peak contours, every readable sampled clip", fontsize=7,
                     loc="left")
    fig.suptitle("Look-alike pairs from H6. Rows 1-2: Neo vs Dana. Rows 3-4: Nana vs Yosefa. "
                 "Left: the four clearest clips read as core 'yes'.", fontsize=9, x=0.01,
                 ha="left")
    fig.text(0.01, 0.005, f"Spectrogram axes 0 to {t_max:.1f} s, 3 to 22 kHz. {CREDIT}", fontsize=7)
    fig.tight_layout(rect=[0, 0.02, 1, 0.97])
    fig.savefig(path, dpi=90)
    plt.close(fig)
    shrink_png(path)


def loops_figure(m, specs, t_max, path):
    """Types with more than one hand loop count: the clearest one-loop clip, then every
    clip coded with more than one loop."""
    rows = []
    for tname in TYPES:
        st = m[(m.label_name == tname) & m.core_match.isin(["yes", "partly"])].dropna(
            subset=["loop_count"])
        if st.loop_count.nunique() < 2:
            continue
        one = _examples(st[st.loop_count == 1], tname, 1)
        multi = st[st.loop_count > 1].sort_values(["loop_count", "position"])
        rows.append((tname, pd.concat([one, multi])))
    ncols = max(len(x) for _, x in rows)
    fig, axes = plt.subplots(len(rows), ncols, figsize=(2.3 * ncols, 1.9 * len(rows) + 0.6),
                             squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ti, (tname, st) in enumerate(rows):
        for k, (_, x) in enumerate(st.iterrows()):
            ax = axes[ti, k]
            ax.axis("on")
            f, t, p, _ = specs[(x["split"], x["index"])]
            L = int(x.loop_count)
            panel(ax, f, t, p, t_max, f"{tname} #{x.position}: {L} loop{'s' if L != 1 else ''}",
                  label_axes=(k == 0))
    fig.suptitle("Repeats of the core: the only two types with clips coded as more than one loop",
                 fontsize=8, x=0.01, ha="left")
    fig.text(0.01, 0.005, f"Axes 0 to {t_max:.1f} s, 3 to 22 kHz. {CREDIT}", fontsize=6)
    fig.tight_layout(rect=[0, 0.02, 1, 0.95])
    fig.savefig(path, dpi=90)
    plt.close(fig)
    shrink_png(path)


def contour_figure(m, specs, t_max, path):
    fig, axes = plt.subplots(2, 4, figsize=(11, 5.2))
    for k, tname in enumerate(TYPES):
        ax = axes.flat[k]
        st = m[(m.label_name == tname) & (m.core_match != "unreadable")]
        for x in st.itertuples():
            c = specs[(x.split, x.index)][3]
            tt = np.arange(len(c)) * HOP / 44100 + NPERSEG / 2 / 44100
            col = {"yes": "tab:blue", "partly": "tab:green", "no": "tab:red"}[x.core_match]
            ax.plot(tt, c / 1000, lw=0.5, alpha=0.6, color=col)
        ax.set_xlim(0, t_max)
        ax.set_ylim(F_LO / 1000, F_HI / 1000)
        ax.tick_params(labelsize=6)
        ax.set_title(f"{tname} ({len(st)} readable)", fontsize=8, loc="left")
    axes.flat[-1].axis("off")
    axes.flat[-1].text(0, 0.5, "Automatic spectral-peak contours\nblue: core yes\ngreen: partly\n"
                       "red: no", fontsize=8)
    fig.suptitle("All readable sampled clips per type, our own contour (s, kHz)", fontsize=8,
                 x=0.01, ha="left")
    fig.text(0.01, 0.005, CREDIT, fontsize=6)
    fig.tight_layout(rect=[0, 0.02, 1, 0.97])
    fig.savefig(path, dpi=80)
    plt.close(fig)
    shrink_png(path)


if __name__ == "__main__":
    main()
