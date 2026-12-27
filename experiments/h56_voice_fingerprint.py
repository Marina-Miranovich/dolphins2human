"""H56 (T01): non-contour voice features add identity beyond contour.

Plan: experiments/h56-voice-fingerprint-plan.md (committed before scoring).
H5 split (fit Nov-Jan, Feb secondary, March primary), contour vs voice vs
combined, H20 masked/mask controls rerun, within-session voice shuffle,
SNR-stratified gain, session bootstrap, session-label permutation sanity
check of the March predictions (planned; added 2026-12-26 after review).

    python3 -I experiments/h56_voice_fingerprint.py "$D/S01/classification-unbalanced"
"""
from __future__ import annotations
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
import argparse, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import soundfile as sf
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h20_within_band_identity as h20  # noqa: E402

TYPES = h20.TYPES
SCORED = ["SW_Dana", "SW_Luna", "SW_Neo", "SW_Nikita", "SW_Yosefa"]  # Nana 26 March <30 abstains (packet); Shy excluded as H5
def macro(y, pred):
    from sklearn.metrics import f1_score
    present = [t for t in SCORED if np.any(y == t)]
    return float(f1_score(y, pred, labels=present, average="macro", zero_division=0))
h20.macro6 = macro  # CV/bootstrap use packet type set

def voice_features(root, labels, tracks):
    """Frozen voice features per plan; NaN where undefined."""
    n = len(labels); hann = np.hanning(h20.N_FFT); out = np.full((n, 15), np.nan)
    out[:, 8] = 1.0  # missing-voice indicator: 1 = no spectral voice features, 0 = voice present
    for idx, row in enumerate(labels.itertuples(index=False)):
        x, sr = sf.read(root / row.file, dtype="float64", always_2d=True)
        x = x.mean(axis=1)
        # envelope (10 bins)
        bins = np.array_split(x, 10)
        rms = np.array([np.sqrt(np.mean(b**2)) if len(b) else 0.0 for b in bins])
        if rms.max() > 0:
            r = rms / rms.max(); pk = int(np.argmax(r))
            slope = np.polyfit(np.arange(pk, 10), r[pk:], 1)[0] if pk < 9 else 0.0
            out[idx, 9:15] = [pk / 9, slope, r[2], r[5], r[7], r[9]]
        if len(x) < h20.N_FFT:
            x = np.pad(x, (0, h20.N_FFT - len(x)))
        nf = 1 + (len(x) - h20.N_FFT) // h20.HOP
        frames = np.stack([x[i*h20.HOP:i*h20.HOP+h20.N_FFT] for i in range(nf)]) * hann
        power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
        freqs = np.fft.rfftfreq(h20.N_FFT, 1.0 / sr)
        tr = tracks.get((row.split, int(row.index)))
        if tr is None:
            continue
        t, hz, conf = tr
        keep = (conf >= 0.1) & (hz > 0)
        if keep.sum() == 0:
            continue
        tk, hk = t[keep], hz[keep]
        t0 = np.arange(nf) * h20.HOP / sr; t1 = t0 + h20.N_FFT / sr
        cols = {k: [] for k in range(4)}
        wb = (freqs >= 3000) & (freqs < 22000)
        csum = np.hstack([np.zeros((nf, 1)), np.cumsum(power, axis=1)])
        df = freqs[1] - freqs[0]
        def band_mean(i, c):
            lo = max(int(np.ceil((c - 250) / df)), 0); hi = min(int(np.floor((c + 250) / df)) + 1, power.shape[1])
            return (csum[i, hi] - csum[i, lo]) / max(hi - lo, 1) if hi > lo else np.nan
        for i in range(nf):
            sel = (tk >= t0[i]) & (tk <= t1[i])
            if not sel.any():
                continue
            f0 = float(np.median(hk[sel])); p = power[i]
            base = band_mean(i, f0)
            for k, mult in ((0, 2), (1, 3)):
                if mult * f0 <= 21000 and base > 0:
                    cols[k].append(np.log10(band_mean(i, mult * f0) / base + 1e-20))
            lo = max(int((f0 - 2000) / df), 0); hi = min(int((f0 + 2000) / df) + 1, power.shape[1])
            pn = p[lo:hi]
            if len(pn):
                above = freqs[lo:hi][pn >= pn.max() / 10.0]
                if len(above):
                    cols[2].append(np.log10(max(above.max() - above.min(), df)))
            if p[wb].sum() > 0:
                cols[3].append((freqs[wb] * p[wb]).sum() / p[wb].sum() / 1000 - f0 / 1000)
        for k in range(4):
            if cols[k]:
                v = np.array(cols[k])
                out[idx, 2*k] = np.median(v)
                out[idx, 2*k+1] = np.percentile(v, 75) - np.percentile(v, 25)
        out[idx, 8] = 0.0 if any(cols[k] for k in range(4)) else 1.0
    return out

def select_and_fit(X, ok, y, fit, folds):
    best = None
    for name in h20.CANDIDATES:
        s = h20.cv_score(name, X[fit], ok[fit], y[fit], folds)
        if best is None or s > best[1]:
            best = (name, s)
    name, cv = best
    m = h20.fit_model(name, X[fit & ok], y[fit & ok])
    return name, cv, m

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("root", type=Path)
    args = ap.parse_args(); t_start = time.time()
    h20.verify_checksums(args.root)
    labels_all = pd.read_csv(args.root / "labels.csv").sort_values(["split", "index"], kind="stable").reset_index(drop=True)
    f0 = pd.read_csv(args.root / "f0.csv").sort_values(["split", "index", "frame"], kind="stable")
    tracks = {(s, int(i)): (g["f0_time"].to_numpy(), g["f0_hz"].to_numpy(), g["f0_conf"].to_numpy())
              for (s, i), g in f0.groupby(["split", "index"], sort=False)}
    lab = labels_all[labels_all["label_name"].isin(TYPES)].copy()
    lab["date"] = lab["name"].map(h20.session_timestamp)
    lab["period"] = lab["date"].map(h20.period_of)
    lab = lab[lab["period"] != "other"].sort_values(["split", "index"], kind="stable").reset_index(drop=True)
    y = lab["label_name"].to_numpy(); sessions = lab["name"].to_numpy(); period = lab["period"].to_numpy()
    fit, feb, mar = period == "fit", period == "february", period == "march"
    for p, m in (("fit", fit), ("february", feb), ("march", mar)):
        print(p, int(m.sum()), "whistles", len(np.unique(sessions[m])), "sessions",
              {t: int((y[m] == t).sum()) for t in TYPES})
    # contour: choose thr on fit CV (H5)
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(
        np.zeros(fit.sum()), y[fit], sessions[fit]))
    contour = {}
    for thr in h20.THRESHOLDS:
        feats = []
        for row in lab.itertuples(index=False):
            tr = tracks.get((row.split, int(row.index)))
            o = None if tr is None else h20.whistle_features(*tr, thr, row.duration)
            feats.append(None if o is None else o[0])
        contour[thr] = h20.matrix_from_list(feats)
    thr_scores = {}
    for thr, (X, ok) in contour.items():
        thr_scores[thr] = max(h20.cv_score(nm, X[fit], ok[fit], y[fit], folds) for nm in h20.CANDIDATES)
    thr = max(thr_scores, key=thr_scores.get)
    print("contour thr CV", thr_scores, "chosen", thr)
    Xc, okc = contour[thr]
    print("extracting voice + H20 control features...")
    Xv = voice_features(args.root, lab, tracks)
    miss = Xv[:, 8] == 1.0
    print(f"voice missing indicator: {int(miss.sum())}/{len(lab)} whistles "
          f"(fit {int(miss[fit].sum())}, february {int(miss[feb].sum())}, march {int(miss[mar].sum())})")
    okv = np.ones(len(lab), bool)
    spec, _, _ = h20.extract_spectral_features(args.root, lab, tracks)
    sets = {"contour": (Xc, okc), "voice": (Xv, okv),
            "combined": (np.hstack([Xc, Xv]), okc),
            "wb_masked_w1.0": (spec["wb_masked_w1.0"], okv),
            "mask_only_w1.0": (spec["mask_only_w1.0"], okv)}
    preds, models = {}, {}
    for name, (X, ok) in sets.items():
        mname, cv, model = select_and_fit(X, ok, y, fit, folds)
        models[name] = (mname, model)
        preds[name] = h20.predict_model(model, X, ok)
        print(f"{name}: model={mname} fitCV={cv:.3f} feb={h20.macro6(y[feb], preds[name][feb]):.3f} "
              f"march={h20.macro6(y[mar], preds[name][mar]):.3f}")
    gain = h20.macro6(y[mar], preds["combined"][mar]) - h20.macro6(y[mar], preds["contour"][mar])
    # session bootstrap gain
    rng = np.random.default_rng(0)
    names = np.unique(sessions[mar]); index = {s: np.flatnonzero(sessions[mar] == s) for s in names}
    ym, pc, pb = y[mar], preds["contour"][mar], preds["combined"][mar]
    boots = []
    for _ in range(2000):
        idx = np.concatenate([index[s] for s in rng.choice(names, len(names))])
        boots.append(h20.macro6(ym[idx], pb[idx]) - h20.macro6(ym[idx], pc[idx]))
    lo, hi = np.quantile(boots, [0.025, 0.975])
    print(f"march gain combined-contour = {gain:+.3f} CI [{lo:+.3f},{hi:+.3f}]")
    # within-session voice shuffle in March (combined model, contour fixed)
    mname, model = models["combined"]; Xcomb = sets["combined"][0]
    rng2 = np.random.default_rng(1); sh_gains = []
    mar_idx = np.flatnonzero(mar)
    for _ in range(20):
        Xs = Xcomb.copy()
        for s in names:
            ii = mar_idx[sessions[mar_idx] == s]
            Xs[ii, Xc.shape[1]:] = Xs[rng2.permutation(ii), Xc.shape[1]:]
        p = h20.predict_model(model, Xs, okc)
        sh_gains.append(h20.macro6(y[mar], p[mar]) - h20.macro6(y[mar], pc))
    sh = float(np.mean(sh_gains))
    print(f"shuffle gain mean {sh:+.3f} range [{min(sh_gains):+.3f},{max(sh_gains):+.3f}] "
          f"kill fraction {1 - sh/gain if gain > 0 else float('nan'):.2f}")
    # session-label permutation sanity check of March predictions (planned):
    # permute whole March sessions' true-label blocks (preserving each
    # session's label sequence and the overall label counts), reassign to
    # March whistles in fixed session order, and rescore the frozen March
    # predictions. Scores should collapse toward chance if the pipeline is
    # not leaking session identity.
    rng3 = np.random.default_rng(2)
    sess_order = sorted(names)
    blocks = [ym[index[s]] for s in sess_order]
    concat_idx = np.concatenate([index[s] for s in sess_order])
    perm = {k: [] for k in ("contour", "voice", "combined")}
    perm_gain = []
    for _ in range(200):
        y_perm = np.empty_like(ym)
        y_perm[concat_idx] = np.concatenate([blocks[i] for i in rng3.permutation(len(blocks))])
        for k in perm:
            perm[k].append(h20.macro6(y_perm, preds[k][mar]))
        perm_gain.append(perm["combined"][-1] - perm["contour"][-1])
    for k in ("contour", "voice", "combined"):
        v = np.array(perm[k])
        print(f"session-label permutation {k}: mean {v.mean():.3f} range [{v.min():.3f},{v.max():.3f}] "
              f"(observed {h20.macro6(ym, preds[k][mar]):.3f})")
    pg = np.array(perm_gain)
    print(f"session-label permutation gain: mean {pg.mean():+.3f} range [{pg.min():+.3f},{pg.max():+.3f}] "
          f"fraction >= observed gain {float(np.mean(pg >= gain)):.3f}")
    # SNR strata
    snr = lab["snr_db"].to_numpy(dtype=float)
    cuts = np.nanquantile(snr[fit], [1/3, 2/3])
    for lab_s, m in (("low", mar & (snr <= cuts[0])), ("mid", mar & (snr > cuts[0]) & (snr <= cuts[1])),
                     ("high", mar & (snr > cuts[1]))):
        if m.sum() > 20:
            print(f"SNR {lab_s} n={int(m.sum())} contour={h20.macro6(y[m], preds['contour'][m]):.3f} "
                  f"combined={h20.macro6(y[m], preds['combined'][m]):.3f}")
    # per-type March F1
    from sklearn.metrics import f1_score
    for name in ("contour", "voice", "combined"):
        f1s = f1_score(y[mar], preds[name][mar], labels=SCORED, average=None, zero_division=0)
        print(name, {t: round(float(v), 3) for t, v in zip(SCORED, f1s)})
    kill = (1 - sh / gain) if gain > 0 else 0.0
    if gain >= 0.03 and lo > 0 and kill >= 0.8:
        verdict = "supported"
    elif gain <= 0 and hi < 0.03:
        verdict = "failed"
    else:
        verdict = "inconclusive"
    print(f"runtime {time.time()-t_start:.0f}s")
    print(f"plan verdict: {verdict}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
