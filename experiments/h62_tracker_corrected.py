"""H62 (T02): tracker-corrected rerun of H52 initial slope

Plan: experiments/h62-tracker-corrected-plan.md (committed before scoring).

    python3 -I experiments/h62_tracker_corrected.py "$D/S01/classification-unbalanced"

Reads labels.csv and f0.csv from the OpenWhistle classification
(unbalanced) export, revision 1026daf811 (S01, CC BY 4.0), kept outside
the repository. Needs numpy, pandas and scipy. Wav clips read in memory for
the H21 whitened-STFT correction (as H59). Deterministic (seed 20261225).

Primary test: among eligible signature whistles A in held-out
validation+test sessions, compare A whistles whose initial slope
(rise from first tenth to first quarter of H15-cleaned 20 ms contour,
f0_conf >= 0.2, semitones per 100 ms) is above their type's train
upper tercile cut (exposed/steep) against A whistles at or below the
lower cut (comparison/flat), within session x A-type strata, for a
different labeled signature type starting 0.5-2.0 s after A offset.
Residuals come from a no-slope ridge logistic baseline (incl.
duration/SNR/FM extent/activity) fitted on train. Only change from
H52: H21 frozen tracker correction (spike removal, octave-lock
fix, noise-floor drop) on kept f0 frames before the contour, as
H59 did for H47. Raw replication, arm flips and shuffled-track
control reported; conf sensitivities stay raw-track.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import median_filter

SEED = 20261225
SIG_TYPES = [
    "SW_Dana",
    "SW_Luna",
    "SW_Nana",
    "SW_Neo",
    "SW_Nikita",
    "SW_Shy",
    "SW_Yosefa",
]
EXPECTED_SHA = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
EXPECTED_F0_SHA = "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb"
STEP = 0.020
BOOT_REPS = 10000
PERM_REPS = 20000
CALIB_WORLDS = 200
MEANINGFUL_RD = 0.03
RIDGE = 1.0
DAY_RE = re.compile(r"Exp_(\d{2})_([A-Za-z]{3})_(\d{4})_")
NUM_FEATURES = [
    "duration",
    "snr_db",
    "progress",
    "other60",
    "prior_same_10",
    "same_60_10",
    "log_since_cross",
    "no_cross_yet",
    "cross10",
    "fm_extent",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def parse_day(session: str) -> str:
    m = DAY_RE.search(str(session))
    if not m:
        return str(session)
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"


# ---------------------------------------------------------------------------
# Opportunity construction
# ---------------------------------------------------------------------------

def count_in(sorted_onsets: np.ndarray, lo: float, hi: float,
             lo_open: bool = False, hi_open: bool = False) -> int:
    left = np.searchsorted(sorted_onsets, lo, side="right" if lo_open else "left")
    right = np.searchsorted(sorted_onsets, hi, side="left" if hi_open else "right")
    return int(max(0, right - left))


def build_opportunities(labels: pd.DataFrame) -> pd.DataFrame:
    sig = labels[labels["label_name"].isin(SIG_TYPES)].copy()
    all_by_session = {s: np.sort(g["onset"].to_numpy(float))
                      for s, g in labels.groupby("name")}
    sig = sig.sort_values(["name", "onset", "offset", "label_name"]).reset_index(drop=True)
    rows = []
    for session, g in sig.groupby("name", sort=True):
        g = g.reset_index(drop=True)
        onsets = g["onset"].to_numpy(float)
        offsets = g["offset"].to_numpy(float)
        types = g["label_name"].to_numpy()
        type_onsets = {t: np.sort(onsets[types == t]) for t in SIG_TYPES}
        rec_dur = float(g["recording_duration"].iloc[0])
        all_onsets = all_by_session[session]
        snrs = g["snr_db"].to_numpy(float)
        session_median_snr = float(np.nanmedian(snrs)) if np.isfinite(snrs).any() else math.nan
        durs_all = offsets - onsets
        session_median_duration = float(np.nanmedian(durs_all))
        for i in range(len(g)):
            a_type = types[i]
            onset, offset = float(onsets[i]), float(offsets[i])
            dur = offset - onset
            same = type_onsets[a_type]

            def other_count(lo, hi, lo_open=False, hi_open=False):
                return (count_in(onsets, lo, hi, lo_open, hi_open)
                        - count_in(same, lo, hi, lo_open, hi_open))

            def other_any_excluding(lo, hi, excluded_types):
                # any onset in [lo, hi] whose type is not A and not excluded
                lo_i = np.searchsorted(onsets, lo, side="left")
                hi_i = np.searchsorted(onsets, hi, side="right")
                for j in range(lo_i, hi_i):
                    if types[j] != a_type and types[j] not in excluded_types:
                        return 1
                return 0

            # max overlap fraction with any other signature whistle
            max_overlap = 0.0
            # scan all earlier boxes: a long earlier box can overlap A even
            # when the immediately preceding box ends before A starts
            for j in range(i):
                if offsets[j] > onset:
                    ov = min(offset, offsets[j]) - max(onset, onsets[j])
                    if ov > 0:
                        max_overlap = max(max_overlap, ov / min(dur, offsets[j] - onsets[j]))
            j = i + 1
            while j < len(g) and onsets[j] < offset:
                ov = min(offset, offsets[j]) - max(onset, onsets[j])
                if ov > 0:
                    max_overlap = max(max_overlap, ov / min(dur, offsets[j] - onsets[j]))
                j += 1

            # first cross-type onset in primary window
            lo_i = np.searchsorted(onsets, offset + 0.5, side="left")
            hi_i = np.searchsorted(onsets, offset + 2.0, side="right")
            first_b, first_b_onset, first_b_snr, first_b_duration = None, math.inf, math.nan, math.nan
            for j in range(lo_i, hi_i):
                if types[j] != a_type and onsets[j] < first_b_onset:
                    first_b, first_b_onset = types[j], float(onsets[j])
                    first_b_snr = float(snrs[j])
                    first_b_duration = float(offsets[j] - onsets[j])
            # first cross-type label SNR in placebo window (annotation probe)
            placebo_b_snr = math.nan
            placebo_b_duration = math.nan
            plo = np.searchsorted(onsets, offset + 5.0, side="right")
            phi = np.searchsorted(onsets, offset + 10.0, side="right")
            for j in range(plo, phi):
                if types[j] != a_type:
                    placebo_b_snr = float(snrs[j])
                    placebo_b_duration = float(offsets[j] - onsets[j])
                    break

            cross_before = onsets[(onsets < onset) & (types != a_type)]
            if len(cross_before):
                since_cross = onset - float(cross_before.max())
                no_cross = 0.0
            else:
                since_cross, no_cross = 300.0, 1.0

            pair_ny = {"SW_Yosefa"} if a_type == "SW_Nana" else (
                {"SW_Nana"} if a_type == "SW_Yosefa" else set())
            pair_nd = {"SW_Dana"} if a_type == "SW_Neo" else (
                {"SW_Neo"} if a_type == "SW_Dana" else set())

            rows.append({
                "split": g["split"].iloc[i],
                "index": int(g["index"].iloc[i]),
                "f0_ok": bool(g["f0_ok"].iloc[i]) if "f0_ok" in g else False,
                "session": session,
                "day": parse_day(session),
                "a_type": a_type,
                "onset": onset,
                "offset": offset,
                "duration": dur,
                "snr_db": float(g["snr_db"].iloc[i]),
                "rec_dur": rec_dur,
                "progress": onset / rec_dur if rec_dur > 0 else math.nan,
                "prior_same_5": count_in(same, onset - 5.0, onset, lo_open=True, hi_open=True),
                "prior_same_10": count_in(same, onset - 10.0, onset, lo_open=True, hi_open=True),
                "prior_same_20": count_in(same, onset - 20.0, onset, lo_open=True, hi_open=True),
                "other60": other_count(onset - 60.0, onset, hi_open=True),
                "same_60_10": count_in(same, onset - 60.0, onset - 10.0, hi_open=True),
                "log_since_cross": math.log1p(min(since_cross, 300.0)),
                "no_cross_yet": no_cross,
                "cross10": other_count(onset - 10.0, onset, hi_open=True),
                "max_overlap": max_overlap,
                "y": int(first_b is not None),
                "first_b": first_b,
                "first_b_snr": first_b_snr,
                "first_b_duration": first_b_duration,
                "placebo_b_snr": placebo_b_snr,
                "placebo_b_duration": placebo_b_duration,
                "all60": count_in(all_onsets, onset - 60.0, onset, hi_open=True),
                "all10": count_in(all_onsets, onset - 10.0, onset, hi_open=True),
                "session_median_snr": session_median_snr,
                "session_median_duration": session_median_duration,
                "whistle_type": str(g["whistle_type"].iloc[i]) if "whistle_type" in g else "",
                "y_any_placebo": int(count_in(onsets, offset + 5.0, offset + 10.0, lo_open=True) > 0),
                "y_any_pre": int(count_in(onsets, offset - 10.0, offset - 5.0, hi_open=True) > 0),
                "y_bin_05_10": int(other_count(offset + 0.5, offset + 1.0, hi_open=True) > 0),
                "y_bin_10_15": int(other_count(offset + 1.0, offset + 1.5, hi_open=True) > 0),
                "y_bin_15_20": int(other_count(offset + 1.5, offset + 2.0) > 0),
                "y_bin_2_4": int(other_count(offset + 2.0, offset + 4.0, lo_open=True) > 0),
                "y_bin_4_8": int(other_count(offset + 4.0, offset + 8.0, lo_open=True) > 0),
                "y_placebo": int(other_count(offset + 5.0, offset + 10.0, lo_open=True) > 0),
                "y_pre": int(other_count(offset - 10.0, offset - 5.0, hi_open=True) > 0),
                "y_same": int(count_in(same, offset + 0.5, offset + 2.0) > 0),
                "y_excl_ny": other_any_excluding(offset + 0.5, offset + 2.0, pair_ny),
                "y_excl_nd": other_any_excluding(offset + 0.5, offset + 2.0, pair_nd),
                "y_excl_both": other_any_excluding(offset + 0.5, offset + 2.0, pair_ny | pair_nd),
                "y_excl_ny_types": other_any_excluding(
                    offset + 0.5, offset + 2.0, {"SW_Nana", "SW_Yosefa"}),
                "other_during": int(other_count(onset, offset + 0.5, hi_open=True) > 0),
                "same_before_b": int(
                    first_b is not None
                    and count_in(same, offset, first_b_onset, hi_open=True) > 0),
            })
    return pd.DataFrame(rows)


def eligible(df: pd.DataFrame, window: float = 60.0,
             extent_col: str = "extent") -> pd.DataFrame:
    ok = (
        np.isfinite(df["onset"]) & np.isfinite(df["offset"])
        & (df["offset"] > df["onset"])
        & (df["onset"] >= window)
        & (df["offset"] + 2.0 <= df["rec_dur"])
        & np.isfinite(df["duration"]) & np.isfinite(df["snr_db"])
        & np.isfinite(df[extent_col])
        & (df["max_overlap"] < 0.5)
    )
    return df[ok].copy()


# ---------------------------------------------------------------------------
# Contour slope from f0.csv (H15 causal despiking + 20 ms median contour)
# ---------------------------------------------------------------------------

def causal_clean_20ms(times: np.ndarray, freqs: np.ndarray):
    if len(times) < 5 or (times[-1] - times[0]) < 0.200 - 1e-12:
        return None
    st_raw = 12.0 * np.log2(freqs / 1000.0)
    clean_t, clean_st, pending = [float(times[0])], [float(st_raw[0])], None
    for i in range(1, len(times)):
        val = float(st_raw[i])
        if abs(val - clean_st[-1]) <= 4.0:
            clean_t.append(float(times[i])); clean_st.append(val); pending = None
        elif pending is not None and abs(val - pending) <= 2.0:
            clean_t.append(float(times[i])); clean_st.append(val); pending = None
        else:
            pending = val
    if len(clean_t) < 5:
        return None
    t0, dur = clean_t[0], clean_t[-1] - clean_t[0]
    if dur < 0.200 - 1e-12:
        return None
    n_bins = int(math.floor((dur + 1e-12) / STEP)) + 1
    if n_bins < 11:
        return None
    out = np.empty(n_bins, dtype=float)
    idx, last = 0, clean_st[0]
    for b in range(n_bins):
        hi = t0 + b * STEP + 1e-9
        lo = t0 + (b - 1) * STEP + 1e-9 if b > 0 else t0 - 1e-9
        vals = []
        while idx < len(clean_t) and clean_t[idx] <= hi:
            if clean_t[idx] > lo:
                vals.append(clean_st[idx])
            idx += 1
        if vals:
            last = float(np.median(vals))
        out[b] = last
    return out


def initial_slope(st, lo_frac=0.0, hi_lo=0.15, hi_hi=0.25):
    """Rise first tenth -> first quarter, semitones per 100 ms."""
    n = len(st)
    span = (n - 1) * STEP
    if span <= 0:
        return math.nan
    centres = np.arange(n) * STEP
    early = st[centres < 0.10 * span]
    quarter = st[(centres >= hi_lo * span) & (centres <= hi_hi * span)]
    if len(early) == 0 or len(quarter) == 0:
        return math.nan
    gap_100ms = ((hi_lo + hi_hi) / 2 - 0.05) * span / 0.1
    return float((np.median(quarter) - np.median(early)) / gap_100ms)


def lsq_slope(st):
    """Least-squares slope over first quarter, semitones per 100 ms."""
    n = len(st)
    span = (n - 1) * STEP
    centres = np.arange(n) * STEP
    mask = centres <= 0.25 * span
    if mask.sum() < 2:
        return math.nan
    x = centres[mask] / 0.1
    return float(np.polyfit(x, st[mask], 1)[0])


def extent_map(f0: pd.DataFrame, conf_th: float) -> dict:
    """(split,index) -> dict of extent variants, or absent if abstaining."""
    feats = {}
    f0 = f0.sort_values(["split", "index", "frame"], kind="stable")
    for (split, index), g in f0.groupby(["split", "index"], sort=False):
        conf = g["f0_conf"].to_numpy(float)
        hz = g["f0_hz"].to_numpy(float)
        tt = g["f0_time"].to_numpy(float)
        keep = (conf >= conf_th) & (hz > 0) & np.isfinite(tt) & np.isfinite(hz)
        if int(keep.sum()) < 5:
            continue
        st = causal_clean_20ms(tt[keep], hz[keep])
        if st is None:
            continue
        feats[(str(split), int(index))] = {
            "extent": initial_slope(st),
            "extent_90_10": initial_slope(st, hi_lo=0.25, hi_hi=0.35),
            "extent_raw": lsq_slope(st),
            "fm_extent": float(np.percentile(st, 95) - np.percentile(st, 5)),
        }
    return feats


# H21 frozen correction
F_LO,F_HI,NPERSEG,HOP,MED_BINS=3000.0,22000.0,1024,220,47
def spike_mask(hz):
    n=len(hz); iso=np.zeros(n,bool)
    for k in range(1,n-1):
        if abs(12*math.log2(hz[k]/hz[k-1]))>5.0 and abs(12*math.log2(hz[k+1]/hz[k-1]))<=3.0: iso[k]=True
    for k in range(1,n-2):
        if iso[k] or iso[k+1]: continue
        if abs(12*math.log2(hz[k]/hz[k-1]))>5.0 and abs(12*math.log2(hz[k+1]/hz[k-1]))>5.0 and abs(12*math.log2(hz[k+2]/hz[k-1]))<=3.0:
            iso[k]=iso[k+1]=True
    return iso
def whitened(wav):
    sr,x=wavfile.read(wav)
    x=x.astype(float)
    if x.ndim>1: x=x.mean(axis=1)
    if len(x)<NPERSEG: x=np.pad(x,(0,NPERSEG-len(x)))
    f,t,z=signal.stft(x,fs=sr,window="hann",nperseg=NPERSEG,noverlap=NPERSEG-HOP,boundary="zeros",padded=True)
    band=(f>=F_LO)&(f<=F_HI); fb=f[band]
    praw=10*np.log10(np.abs(z[band])**2+1e-12)
    med=median_filter(praw,size=(MED_BINS,1),mode="nearest")
    pw=praw-med; sw=pw-np.median(pw,axis=0,keepdims=True)
    return fb,t,sw
def peak_at(fb,sw,targets,tidx):
    out=np.full(len(targets),np.nan)
    for k,(ft,ti) in enumerate(zip(targets,tidx)):
        if ft<F_LO or ft>F_HI or not np.isfinite(ft): continue
        tol=max(150.0,0.03*ft); lo=np.searchsorted(fb,ft-tol); hi=np.searchsorted(fb,ft+tol,side="right")
        out[k]=sw[lo:hi,ti].max() if hi>lo else sw[min(max(lo,0),len(fb)-1),ti]
    return out
CORR_STATS={"clips":0,"frames":0,"spike":0,"harm2x":0,"sub05x":0,"noise":0}
def corrected_frames(wav,tt,hz,shuffle=False,rng=None,white=None):
    hz=hz.copy()
    if shuffle: hz=rng.permutation(hz)
    keep=np.ones(len(hz),bool)
    sp=spike_mask(hz); keep&=~sp
    fb,tst,sw=white if white is not None else whitened(wav)
    tidx=np.abs(tst[None,:]-tt[:,None]).argmin(axis=1)
    sf0=peak_at(fb,sw,hz,tidx); shalf=peak_at(fb,sw,hz/2,tidx); sdbl=peak_at(fb,sw,hz*2,tidx)
    harm=(hz/2>=F_LO)&np.isfinite(shalf)&(shalf>=6.0)&np.where(np.isfinite(sf0),shalf>=sf0+3.0,True)
    sub=(2*hz<=F_HI)&(hz>=F_LO)&np.isfinite(sdbl)&(sdbl>=6.0)&np.isfinite(sf0)&(sdbl>=sf0+3.0)
    hz=np.where(harm,hz/2,hz); hz=np.where(sub&~harm,hz*2,hz)
    # Noise-floor step runs after octave correction, so measure peak
    # strength at the corrected frequency, not the original sf0.
    sf_corr=peak_at(fb,sw,hz,tidx)
    besthi=sw[fb>5500][:,tidx].max(axis=0)
    lowsnr=(~np.isfinite(sf_corr))|(sf_corr<6.0)
    lowband=(hz<=5000)&(besthi>=8.0)&np.where(np.isfinite(sf_corr),besthi>=sf_corr+3.0,True)
    noise=lowsnr|lowband; keep&=~noise
    octave=harm|(sub&~harm)
    stats={"frames":len(hz),"spike":int(sp.sum()),"harm2x":int(harm.sum()),
           "sub05x":int((sub&~harm).sum()),"octave":int(octave.sum()),
           "noise":int(noise.sum()),"noise_octave":int((noise&octave).sum())}
    if not shuffle:
        CORR_STATS["clips"]+=1; CORR_STATS["frames"]+=len(hz); CORR_STATS["spike"]+=int(sp.sum())
        CORR_STATS["harm2x"]+=int(harm.sum()); CORR_STATS["sub05x"]+=int(sub.sum()); CORR_STATS["noise"]+=int(noise.sum())
    return tt[keep],hz[keep],stats


def _feats(st):
    return {"extent": initial_slope(st),
            "extent_90_10": initial_slope(st, hi_lo=0.25, hi_hi=0.35),
            "extent_raw": lsq_slope(st),
            "fm_extent": float(np.percentile(st, 95) - np.percentile(st, 5))}

def _clip_feats(task):
    split,index,tt,hz,wav = task
    out={}
    st=causal_clean_20ms(tt,hz)
    if st is not None:
        out["raw"]=_feats(st)
    white=whitened(Path(wav))
    for mode in ("corrected","shuffled"):
        rng=np.random.default_rng(SEED+index) if mode=="shuffled" else None
        t2,h2,stats=corrected_frames(Path(wav),tt,hz,shuffle=(mode=="shuffled"),rng=rng,white=white)
        if mode=="corrected": out["corr_stats"]=stats
        if len(t2)>=5:
            st2=causal_clean_20ms(t2,h2)
            if st2 is not None:
                out[mode]=_feats(st2)
    return (split,index),out

def all_maps(f0, keys, export_dir, file_map):
    from multiprocessing import Pool
    tasks=[]
    f0s=f0.sort_values(["split","index","frame"],kind="stable")
    for (split,index),g in f0s.groupby(["split","index"],sort=False):
        key=(str(split),int(index))
        if key not in keys: continue
        conf=g["f0_conf"].to_numpy(float); hz=g["f0_hz"].to_numpy(float); tt=g["f0_time"].to_numpy(float)
        keep=(conf>=0.2)&(hz>0)&np.isfinite(tt)&np.isfinite(hz)
        if keep.sum()<5: continue
        tasks.append((key[0],key[1],tt[keep],hz[keep],str(Path(export_dir)/file_map[key])))
    print(f"correction clips {len(tasks)}")
    with Pool(4) as pool:
        results=pool.map(_clip_feats,tasks,chunksize=16)
    maps={"raw":{},"corrected":{},"shuffled":{}}
    tot={}
    for key,out in results:
        for k,v in out.get("corr_stats",{}).items(): tot[k]=tot.get(k,0)+v
        for mode in maps:
            if mode in out: maps[mode][key]=out[mode]
    print(f"correction frames {tot.get('frames',0)} spike {tot.get('spike',0)} "
          f"octave-corrected {tot.get('octave',0)} (2x {tot.get('harm2x',0)}, 0.5x {tot.get('sub05x',0)}) "
          f"noise-dropped {tot.get('noise',0)} of which octave-corrected {tot.get('noise_octave',0)}")
    return maps

RAW_H52_PUBLISHED = {
    "eligible": 1786,
    "primary": 904,
    "adj": 0.0002,
    "ci_lo": -0.0328,
    "ci_hi": 0.0301,
}

def raw_replication_ok(held_n: int, primary_n: int, adj_rd: float, ci,
                       recount_ok: bool = True, tol: float = 1e-4) -> bool:
    return (
        bool(recount_ok)
        and held_n == RAW_H52_PUBLISHED["eligible"]
        and primary_n == RAW_H52_PUBLISHED["primary"]
        and math.isfinite(adj_rd)
        and math.isfinite(ci[0])
        and math.isfinite(ci[1])
        and abs(adj_rd - RAW_H52_PUBLISHED["adj"]) <= tol
        and abs(ci[0] - RAW_H52_PUBLISHED["ci_lo"]) <= tol
        and abs(ci[1] - RAW_H52_PUBLISHED["ci_hi"]) <= tol
    )

def pipeline_primary(opp, extent_col, fm_col):
    o = opp.copy(); o["extent"] = o[extent_col]; o["fm_extent"] = o[fm_col]
    e = eligible(o); assign_arms(e)
    tr = e[e["split"] == "train"].copy(); he = e[e["split"] != "train"].copy()
    hp = he[he["exposed"] | he["comparison"]].copy()
    hp["p"] = baseline_predict(tr, hp, "y")
    res = contrast(hp)
    rng2 = np.random.default_rng(SEED)
    ci = bootstrap_ci(res["st"], "session", rng2)
    return e, he, hp, res, ci

# ---------------------------------------------------------------------------
# Baseline: ridge logistic regression, train only
# ---------------------------------------------------------------------------

def design(df: pd.DataFrame, means=None, sds=None, features=None, subtypes=None):
    num = df[features or NUM_FEATURES].to_numpy(float)
    if means is None:
        means, sds = num.mean(axis=0), num.std(axis=0)
        sds = np.where(sds > 0, sds, 1.0)
    num = (num - means) / sds
    onehot = np.zeros((len(df), len(SIG_TYPES)))
    type_idx = {t: k for k, t in enumerate(SIG_TYPES)}
    for i, t in enumerate(df["a_type"]):
        onehot[i, type_idx[t]] = 1.0
    parts = [np.ones(len(df)), onehot, num]
    if subtypes:
        sub_onehot = np.zeros((len(df), len(subtypes)))
        sub_idx = {t: k for k, t in enumerate(subtypes)}
        for i, t in enumerate(df["whistle_type"]):
            if t in sub_idx:
                sub_onehot[i, sub_idx[t]] = 1.0
        parts.append(sub_onehot)
    X = np.column_stack(parts)
    return X, means, sds


def fit_ridge_logistic(X: np.ndarray, y: np.ndarray, lam: float = RIDGE) -> np.ndarray:
    beta = np.zeros(X.shape[1])
    pen = np.eye(X.shape[1]) * lam
    pen[0, 0] = 0.0
    for _ in range(100):
        eta = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-eta))
        grad = X.T @ (y - p) - pen @ beta
        w = np.maximum(p * (1 - p), 1e-9)
        hess = (X.T * w) @ X + pen
        step = np.linalg.solve(hess, grad)
        beta = beta + step
        if np.max(np.abs(step)) < 1e-10:
            break
    return beta


def baseline_predict(train: pd.DataFrame, target: pd.DataFrame, ycol: str,
                     features=None, subtypes=False) -> np.ndarray:
    cats = sorted(train["whistle_type"].unique()) if subtypes else None
    Xtr, means, sds = design(train, features=features, subtypes=cats)
    beta = fit_ridge_logistic(Xtr, train[ycol].to_numpy(float))
    Xte, _, _ = design(target, means, sds, features=features, subtypes=cats)
    eta = np.clip(Xte @ beta, -30, 30)
    return 1.0 / (1.0 + np.exp(-eta))


# ---------------------------------------------------------------------------
# Stratified contrast estimator
# ---------------------------------------------------------------------------

def strata_table(df: pd.DataFrame, ycol: str, pcol: str = "p") -> pd.DataFrame:
    recs = []
    for (session, a_type), g in df.groupby(["session", "a_type"], sort=True):
        e, c = g[g["exposed"]], g[~g["exposed"]]
        if len(e) == 0 or len(c) == 0:
            continue
        recs.append({
            "session": session, "day": g["day"].iloc[0], "a_type": a_type,
            "n1": len(e), "n0": len(c),
            "w": len(e) * len(c) / (len(e) + len(c)),
            "diff_adj": (e[ycol] - e[pcol]).mean() - (c[ycol] - c[pcol]).mean(),
            "diff_raw": e[ycol].mean() - c[ycol].mean(),
            "y1": int(e[ycol].sum()), "y0": int(c[ycol].sum()),
            "resid1": (e[ycol] - e[pcol]).to_numpy(),
            "resid0": (c[ycol] - c[pcol]).to_numpy(),
        })
    return pd.DataFrame(recs)


def weighted_rd(st: pd.DataFrame, col: str = "diff_adj") -> float:
    if len(st) == 0:
        return math.nan
    return float(np.sum(st["w"] * st[col]) / np.sum(st["w"]))


def bootstrap_ci(st: pd.DataFrame, group_col: str, rng: np.random.Generator,
                 reps: int = BOOT_REPS):
    groups = st[group_col].unique()
    gidx = {g: k for k, g in enumerate(groups)}
    stratum_group = np.array([gidx[g] for g in st[group_col]])
    w, diff = st["w"].to_numpy(float), st["diff_adj"].to_numpy(float)
    vals = np.empty(reps)
    for r in range(reps):
        mult = np.bincount(rng.integers(0, len(groups), len(groups)),
                           minlength=len(groups)).astype(float)
        sw = mult[stratum_group] * w
        vals[r] = np.sum(sw * diff) / np.sum(sw)
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)), vals


def permutation_p(st: pd.DataFrame, rng: np.random.Generator,
                  reps: int = PERM_REPS):
    observed = weighted_rd(st)
    numer = np.zeros(reps)
    denom = float(np.sum(st["w"]))
    for _, s in st.iterrows():
        resid = np.concatenate([s["resid1"], s["resid0"]])
        n1, n = int(s["n1"]), len(resid)
        keys = rng.random((reps, n))
        chosen = np.argpartition(keys, n1 - 1, axis=1)[:, :n1]
        sum1 = resid[chosen].sum(axis=1)
        diff = sum1 / n1 - (resid.sum() - sum1) / (n - n1)
        numer += float(s["w"]) * diff
    null = numer / denom
    p_two = (1 + np.sum(np.abs(null) >= abs(observed))) / (reps + 1)
    p_one = (1 + np.sum(null >= observed)) / (reps + 1)
    return float(p_two), float(p_one), null


def contrast(df: pd.DataFrame, ycol: str = "y", pcol: str = "p") -> dict:
    st = strata_table(df, ycol, pcol)
    return {
        "n": int(len(df)), "n1": int(df["exposed"].sum()),
        "n0": int((~df["exposed"]).sum()), "outcomes": int(df[ycol].sum()),
        "strata": int(len(st)),
        "sn": int(st["n1"].sum() + st["n0"].sum()) if len(st) else 0,
        "sn1": int(st["n1"].sum()) if len(st) else 0,
        "sn0": int(st["n0"].sum()) if len(st) else 0,
        "soutcomes": int(st["y1"].sum() + st["y0"].sum()) if len(st) else 0,
        "sessions": int(st["session"].nunique()) if len(st) else 0,
        "days": int(st["day"].nunique()) if len(st) else 0,
        "raw": weighted_rd(st, "diff_raw"), "adj": weighted_rd(st),
        "st": st,
    }


def fmt(x, nd=4):
    return "nan" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:+.{nd}f}"


# ---------------------------------------------------------------------------
# Initial slope exposure
# ---------------------------------------------------------------------------

def assign_arms(elig: pd.DataFrame, col: str = "extent",
                mode: str = "within_type_tercile"):
    """Set exposed/comparison/dose1(=middle) from train-only cuts on col.

    Returns (cuts dict, fallback types). Modes: within_type_tercile
    (primary), overall_tercile, median, quartile (exploratory).
    """
    train = elig[elig["split"] == "train"]
    qs = {"within_type_tercile": (1/3, 2/3), "overall_tercile": (1/3, 2/3),
          "median": (0.5, 0.5), "quartile": (0.25, 0.75)}[mode]
    # round cuts: discrete counts + float quantile interpolation can give
    # 0.9999999999999432 for an exact 1.0 tercile (caught by recount)
    overall = (round(float(train[col].quantile(qs[0])), 9),
               round(float(train[col].quantile(qs[1])), 9))
    cuts, fallback = {}, []
    for t in SIG_TYPES:
        sub = train[train["a_type"] == t][col]
        if mode == "overall_tercile" or len(sub) < 30:
            cuts[t] = overall
            if mode != "overall_tercile":
                fallback.append(t)
            continue
        lo, hi = round(float(sub.quantile(qs[0])), 9), round(float(sub.quantile(qs[1])), 9)
        if mode != "median" and not lo < hi:
            cuts[t] = overall
            fallback.append(t)
        else:
            cuts[t] = (lo, hi)
    lo_arr = elig["a_type"].map(lambda t: cuts[t][0]).to_numpy(float)
    hi_arr = elig["a_type"].map(lambda t: cuts[t][1]).to_numpy(float)
    dur = elig[col].to_numpy(float)
    elig["exposed"] = dur > hi_arr
    elig["comparison"] = dur <= lo_arr
    elig["dose1"] = ~(elig["exposed"] | elig["comparison"])
    return cuts, fallback


# ---------------------------------------------------------------------------
# Independent plain-loop recount (no shared code with the pipeline above)
# ---------------------------------------------------------------------------

def plain_recount(labels_path: Path, f0_path: Path) -> dict:
    """Independent recount: plain loops, own slope, all earlier boxes."""
    # --- slope per clip from f0.csv, plain loop ---
    def pct(sorted_vals, q):
        if not sorted_vals:
            return math.nan
        pos = q * (len(sorted_vals) - 1)
        lo_i, hi_i = int(math.floor(pos)), int(math.ceil(pos))
        if lo_i == hi_i:
            return sorted_vals[lo_i]
        return sorted_vals[lo_i] + (sorted_vals[hi_i] - sorted_vals[lo_i]) * (pos - lo_i)

    def extent_of(frames):
        frames = sorted(frames)
        if len(frames) < 5 or frames[-1][0] - frames[0][0] < 0.200 - 1e-12:
            return None
        clean = [(frames[0][0], 12.0 * math.log2(frames[0][1] / 1000.0))]
        pending = None
        for tt, hz in frames[1:]:
            val = 12.0 * math.log2(hz / 1000.0)
            if abs(val - clean[-1][1]) <= 4.0:
                clean.append((tt, val)); pending = None
            elif pending is not None and abs(val - pending) <= 2.0:
                clean.append((tt, val)); pending = None
            else:
                pending = val
        if len(clean) < 5 or clean[-1][0] - clean[0][0] < 0.200 - 1e-12:
            return None
        t0 = clean[0][0]
        n_bins = int(math.floor((clean[-1][0] - t0 + 1e-12) / 0.020)) + 1
        if n_bins < 11:
            return None
        bins, idx, last = [], 0, clean[0][1]
        for b in range(n_bins):
            hi = t0 + b * 0.020 + 1e-9
            lo = t0 + (b - 1) * 0.020 + 1e-9 if b > 0 else t0 - 1e-9
            vals = []
            while idx < len(clean) and clean[idx][0] <= hi:
                if clean[idx][0] > lo:
                    vals.append(clean[idx][1])
                idx += 1
            if vals:
                vals.sort()
                last = pct(vals, 0.5)
            bins.append(last)
        span = (len(bins) - 1) * 0.020
        early = sorted(v for i, v in enumerate(bins) if i * 0.020 < 0.10 * span)
        quarter = sorted(v for i, v in enumerate(bins)
                         if 0.15 * span <= i * 0.020 <= 0.25 * span)
        if not early or not quarter:
            return None
        return (pct(quarter, 0.5) - pct(early, 0.5)) / (0.15 * span / 0.1)

    extents = {}
    cur_key, cur_frames = None, []
    with f0_path.open(newline="") as f:
        for row in csv.DictReader(f):
            key = (row["split"], int(row["index"]))
            if key != cur_key:
                if cur_key is not None:
                    e = extent_of(cur_frames)
                    if e is not None:
                        extents[cur_key] = e
                cur_key, cur_frames = key, []
            conf, hz, tt = float(row["f0_conf"]), float(row["f0_hz"]), float(row["f0_time"])
            if conf >= 0.2 and hz > 0 and math.isfinite(tt) and math.isfinite(hz):
                cur_frames.append((tt, hz))
    if cur_key is not None:
        e = extent_of(cur_frames)
        if e is not None:
            extents[cur_key] = e

    sig = set(SIG_TYPES)
    by_session = defaultdict(list)
    with labels_path.open(newline="") as f:
        for row in csv.DictReader(f):
            if row["label_name"] in sig:
                by_session[row["name"]].append(row)

    def elig_row(onset, offset, rec_dur, snr, a_type, extent, parsed):
        if not (offset > onset and onset >= 60.0 and offset + 2.0 <= rec_dur
                and math.isfinite(snr) and extent is not None):
            return False
        for t2, on2, off2 in parsed:
            if on2 == onset and off2 == offset and t2 == a_type:
                continue
            ov = min(offset, off2) - max(onset, on2)
            if ov > 0 and ov / min(offset - onset, off2 - on2) >= 0.5:
                return False
        return True

    train_ext = defaultdict(list)
    all_train_ext = []
    parsed_by_session = {}
    for session, rows in by_session.items():
        parsed = [(r["label_name"], float(r["onset"]), float(r["offset"])) for r in rows]
        parsed_by_session[session] = parsed
        for r in rows:
            if r["split"] != "train":
                continue
            onset, offset = float(r["onset"]), float(r["offset"])
            snr = float(r["snr_db"]) if r["snr_db"] else math.nan
            ext = extents.get((r["split"], int(r["index"])))
            if elig_row(onset, offset, float(r["recording_duration"]), snr,
                        r["label_name"], ext, parsed):
                train_ext[r["label_name"]].append(ext)
                all_train_ext.append(ext)
    all_train_ext.sort()
    overall = (pct(all_train_ext, 1/3), pct(all_train_ext, 2/3))
    cuts = {}
    for t in SIG_TYPES:
        vals = sorted(train_ext[t])
        if len(vals) < 30:
            cuts[t] = overall
        else:
            lo, hi = pct(vals, 1/3), pct(vals, 2/3)
            cuts[t] = (lo, hi) if lo < hi else overall
    n_elig = n_exp = n_comp = n_dose1 = n_out = 0
    strata = {}
    for session, rows in by_session.items():
        parsed = parsed_by_session[session]
        for r in rows:
            if r["split"] == "train":
                continue
            onset, offset = float(r["onset"]), float(r["offset"])
            snr = float(r["snr_db"]) if r["snr_db"] else math.nan
            ext = extents.get((r["split"], int(r["index"])))
            if not elig_row(onset, offset, float(r["recording_duration"]), snr,
                            r["label_name"], ext, parsed):
                continue
            y = int(any(t2 != r["label_name"] and offset + 0.5 <= on2 <= offset + 2.0
                        for t2, on2, _ in parsed))
            n_elig += 1
            n_out += y
            lo_cut, hi_cut = cuts[r["label_name"]]
            if ext > hi_cut:
                n_exp += 1
                arm = 1
            elif ext <= lo_cut:
                n_comp += 1
                arm = 0
            else:
                n_dose1 += 1
                continue
            s = strata.setdefault((session, r["label_name"]), [0, 0, 0, 0])
            if arm == 1:
                s[0] += 1; s[1] += y
            else:
                s[2] += 1; s[3] += y
    num = den = 0.0
    n_strata = 0
    for n1, y1, n0, y0 in strata.values():
        if n1 and n0:
            w = n1 * n0 / (n1 + n0)
            num += w * (y1 / n1 - y0 / n0)
            den += w
            n_strata += 1
    return {"eligible": n_elig, "exposed": n_exp, "comparison": n_comp,
            "dose1": n_dose1, "outcomes": n_out, "strata": n_strata,
            "raw_rd": num / den if den else math.nan}


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("export_dir", help="OpenWhistle classification-unbalanced export dir")
    args = ap.parse_args()
    t_start = time.time()
    rng = np.random.default_rng(SEED)

    labels_path = Path(args.export_dir) / "labels.csv"
    digest = sha256(labels_path)
    print(f"labels.csv sha256 {digest}")
    if digest != EXPECTED_SHA:
        print("CHECKSUM MISMATCH: refusing to score", file=sys.stderr)
        return 2
    f0_path = Path(args.export_dir) / "f0.csv"
    f0_digest = sha256(f0_path)
    print(f"f0.csv sha256 {f0_digest}")
    if f0_digest != EXPECTED_F0_SHA:
        print("F0 CHECKSUM MISMATCH: refusing to score", file=sys.stderr)
        return 2
    labels = pd.read_csv(labels_path)
    f0 = pd.read_csv(f0_path, dtype={"split": str})
    print(f"labels rows {len(labels)} splits "
          + ", ".join(f"{k}={v}" for k, v in labels['split'].value_counts().sort_index().items()))

    opp = build_opportunities(labels)
    file_map = {(str(r.split), int(r.index)): str(r.file) for r in labels.itertuples()}
    keys = {(str(r.split), int(r.index)) for r in opp.itertuples()}
    maps = all_maps(f0, keys, args.export_dir, file_map)
    feats = maps["corrected"]
    for variant in ["extent", "extent_90_10", "extent_raw", "fm_extent"]:
        opp[variant] = [feats.get((str(r.split), int(r.index)), {}).get(variant, math.nan) for r in opp.itertuples()]
    print(f"corrected contours for {len(feats)} clips")
    for mode, suffix in [("raw", "_rawpipe"), ("shuffled", "_shuf")]:
        feats = maps[mode]
        opp["extent" + suffix] = [feats.get((str(r.split), int(r.index)), {}).get("extent", math.nan) for r in opp.itertuples()]
        opp["fm" + suffix] = [feats.get((str(r.split), int(r.index)), {}).get("fm_extent", math.nan) for r in opp.itertuples()]
        print(f"{mode} contours for {len(feats)} clips")
    for conf_th, suffix in [(0.1, "_c01"), (0.3, "_c03")]:
        feats = extent_map(f0, conf_th)
        for variant in ["extent", "extent_90_10", "extent_raw", "fm_extent"]:
            col = variant + suffix
            opp[col] = [feats.get((str(r.split), int(r.index)), {}).get(variant, math.nan)
                        for r in opp.itertuples()]
        print(f"f0 conf>={conf_th} (raw sensitivity): contours for {len(feats)} clips")
    opp["duration_sq"] = opp["duration"] ** 2
    opp["snr_sq"] = opp["snr_db"] ** 2

    # Plan control 1: verify raw H52 replication and plain-loop recount
    # before reading corrected results or verdict.
    print("\n== Raw replication (H52 published: eligible 1786, primary 904, RD +0.0002 CI [-0.0328,+0.0301]) ==")
    elig_raw, held_raw, hp_raw, res_raw, ci_raw = pipeline_primary(opp, "extent_rawpipe", "fm_rawpipe")
    print(f"raw eligible held-out {len(held_raw)} primary {res_raw['sn']} exposed {res_raw['sn1']} comparison {res_raw['sn0']} outcomes {res_raw['soutcomes']}")
    print(f"raw adjusted RD {fmt(res_raw['adj'])} session CI [{fmt(ci_raw[0])}, {fmt(ci_raw[1])}] raw RD {fmt(res_raw['raw'])}")
    print("\n== Independent plain-loop recount ==")
    rec = plain_recount(labels_path, f0_path)
    print(f"eligible {rec['eligible']}, steep {rec['exposed']}, middle {rec['dose1']}, "
          f"comparison {rec['comparison']}, outcomes {rec['outcomes']}, "
          f"strata {rec['strata']}, raw RD {fmt(rec['raw_rd'], 6)}")
    ok = (rec["eligible"] == len(held_raw) and rec["exposed"] == int(held_raw["exposed"].sum())
          and rec["dose1"] == int(held_raw["dose1"].sum())
          and rec["comparison"] == int(held_raw["comparison"].sum())
          and rec["outcomes"] == int(held_raw["y"].sum())
          and rec["strata"] == res_raw["strata"]
          and abs(rec["raw_rd"] - res_raw["raw"]) < 1e-9)
    print(f"raw recount {'PASS' if ok else 'FAIL'}")
    if not raw_replication_ok(len(held_raw), res_raw["sn"], res_raw["adj"], ci_raw, recount_ok=ok):
        print("RAW REPLICATION MISMATCH: stopping before corrected verdict", file=sys.stderr)
        return 3

    elig = eligible(opp)
    cuts, fallback = assign_arms(elig)
    print("\n== corrected slope tercile cuts (train only, within type, st/100ms) ==")
    for t in SIG_TYPES:
        print(f"  {t}: flat <=  {cuts[t][0]:.3f} , steep >  {cuts[t][1]:.3f}"
              + (" (overall fallback)" if t in fallback else ""))

    print("\n== Attrition ==")
    for split in ["train", "validation", "test"]:
        lab = labels[labels["split"] == split]
        sig_n = int(lab["label_name"].isin(SIG_TYPES).sum())
        e = elig[elig["split"] == split]
        print(f"{split}: labeled {len(lab)}, signature {sig_n}, eligible {len(e)} "
              f"(steep {int(e['exposed'].sum())}, middle {int(e['dose1'].sum())}, "
              f"comparison {int(e['comparison'].sum())}), sessions {e['session'].nunique()}")

    train = elig[elig["split"] == "train"].copy()
    held = elig[elig["split"] != "train"].copy()
    held_primary = held[held["exposed"] | held["comparison"]].copy()
    held_primary["p"] = baseline_predict(train, held_primary, "y")
    held["p"] = baseline_predict(train, held, "y")

    # baseline quality
    y = held_primary["y"].to_numpy(float)
    p = np.clip(held_primary["p"].to_numpy(float), 1e-9, 1 - 1e-9)
    ll = -np.mean(y * np.log2(p) + (1 - y) * np.log2(1 - p))
    brier = np.mean((y - p) ** 2)
    p_int = np.full(len(y), train["y"].mean())
    ll_int = -np.mean(y * np.log2(p_int) + (1 - y) * np.log2(1 - p_int))
    type_rate = train.groupby("a_type")["y"].mean()
    p_type = np.clip(held_primary["a_type"].map(type_rate).to_numpy(float), 1e-9, 1 - 1e-9)
    ll_type = -np.mean(y * np.log2(p_type) + (1 - y) * np.log2(1 - p_type))
    print(f"\nbaseline held-out: log-loss {ll:.4f} bits (intercept {ll_int:.4f}, "
          f"A-type {ll_type:.4f}), Brier {brier:.4f}, mean predicted {p.mean():.4f} "
          f"vs observed {y.mean():.4f}")

    primary = contrast(held_primary)
    st = primary["st"]
    ci_s = bootstrap_ci(st, "session", rng)
    ci_d = bootstrap_ci(st, "day", rng)
    p_two, p_one, _ = permutation_p(st, rng)
    print("\n== Primary (held-out validation+test, within session x A-type) ==")
    print(f"eligible held-out {len(held)} (steep {int(held['exposed'].sum())}, "
          f"middle {int(held['dose1'].sum())}, flat {int(held['comparison'].sum())}, "
          f"outcomes {int(held['y'].sum())}) in {held['session'].nunique()} sessions / "
          f"{held['day'].nunique()} days")
    print(f"primary strata opportunities {primary['sn']} (exposed {primary['sn1']}, "
          f"comparison {primary['sn0']}, outcomes {primary['soutcomes']}) in "
          f"{primary['strata']} strata, {primary['sessions']} sessions, {primary['days']} days")
    e, c = held_primary[held_primary["exposed"]], held_primary[held_primary["comparison"]]
    print(f"pooled rates: exposed {int(e['y'].sum())}/{len(e)} = {e['y'].mean():.4f}, "
          f"comparison {int(c['y'].sum())}/{len(c)} = {c['y'].mean():.4f}")
    print(f"raw RD {fmt(primary['raw'])}")
    print(f"adjusted RD {fmt(primary['adj'])}  session 95% CI [{fmt(ci_s[0])}, {fmt(ci_s[1])}]  "
          f"day 95% CI [{fmt(ci_d[0])}, {fmt(ci_d[1])}]")
    print(f"permutation p two-sided {p_two:.4f}, one-sided {p_one:.4f}")

    # equal-session / equal-day weighting
    for col in ["session", "day"]:
        per = st.groupby(col).apply(
            lambda g: np.sum(g["w"] * g["diff_adj"]) / np.sum(g["w"]))
        print(f"equal-{col} RD {fmt(float(per.mean()))} over {len(per)} {col}s")

    abstain = (primary["sessions"] < 30 or primary["sn1"] < 100
               or primary["sn0"] < 100 or primary["soutcomes"] < 20)
    print(f"abstention rule triggered: {abstain}")

    print("\n== Arm flips under correction (held-out, own train cuts) ==")
    def arm_label(df):
        return np.where(df["exposed"], "exposed", np.where(df["comparison"], "comparison", "middle"))
    m = held[["split", "index"]].copy(); m["arm_corr"] = arm_label(held)
    mr = held_raw[["split", "index"]].copy(); mr["arm_raw"] = arm_label(held_raw)
    mm = m.merge(mr, on=["split", "index"], how="inner")
    flips = int((mm["arm_corr"] != mm["arm_raw"]).sum())
    flip_share = flips / len(mm) if len(mm) else math.nan
    print(f"both-eligible held-out {len(mm)}, arm flips {flips} ({flip_share:.4f}); corrected-only {len(held)-len(mm)}, raw-only {len(held_raw)-len(mm)}")
    print(pd.crosstab(mm["arm_raw"], mm["arm_corr"]).to_string())
    print("\n== Shuffled-track control ==")
    _, held_sh, hp_sh, res_sh, ci_sh = pipeline_primary(opp, "extent_shuf", "fm_shuf")
    print(f"shuffled eligible held-out {len(held_sh)} primary {res_sh['sn']} adjusted RD {fmt(res_sh['adj'])} session CI [{fmt(ci_sh[0])}, {fmt(ci_sh[1])}]")

    # dose
    print("\n== Dose ==")
    dose_means = {}
    for name, mask in [("flat", held["comparison"]), ("middle", held["dose1"]), ("steep", held["exposed"])]:
        sub = held[mask]
        dose_means[name] = float((sub["y"] - sub["p"]).mean())
        print(f"slope tercile {name}: n {len(sub)}, outcomes {int(sub['y'].sum())} "
              f"({sub['y'].mean():.4f}), mean residual {fmt(dose_means[name])}")
    dose1_df = held[held["dose1"] | held["comparison"]].copy()
    dose1_df["exposed"] = dose1_df["dose1"]
    d1 = contrast(dose1_df)
    print(f"middle vs flat adjusted RD {fmt(d1['adj'])} (raw {fmt(d1['raw'])}, "
          f"strata {d1['strata']}, sessions {d1['sessions']})")

    # control outcomes, each with its own train-fit baseline
    print("\n== Latency / placebo / pre-window / same-type ==")
    controls = {}
    for ycol, label, subset in [
        ("y_bin_05_10", "latency [0.5,1.0)s", None),
        ("y_bin_10_15", "latency [1.0,1.5)s", None),
        ("y_bin_15_20", "latency [1.5,2.0]s", None),
        ("y_bin_2_4", "latency (2,4]s", None),
        ("y_bin_4_8", "latency (4,8]s", None),
        ("y_placebo", "placebo (5,10]s", "placebo"),
        ("y_pre", "pre-window [-10,-5)s", None),
        ("y_same", "same-type [0.5,2.0]s", None),
    ]:
        tr, he = train, held_primary
        if subset == "placebo":
            tr = train[train["offset"] + 10.0 <= train["rec_dur"]]
            he = held_primary[held_primary["offset"] + 10.0 <= held_primary["rec_dur"]].copy()
        he = he.copy()
        he["p"] = baseline_predict(tr, he, ycol)
        res = contrast(he, ycol)
        controls[ycol] = res
        print(f"{label}: n {res['n']} (strata opps {res['sn']}), outcomes {res['outcomes']}, "
              f"raw RD {fmt(res['raw'])}, adjusted RD {fmt(res['adj'])}")
    cross_minus_same = primary["adj"] - controls["y_same"]["adj"]
    print(f"cross-minus-same adjusted RD {fmt(cross_minus_same)}")

    # B-pool circular shifts (raw RD)
    print("\n== Local B-pool circular shifts (raw RD) ==")
    sig = labels[labels["label_name"].isin(SIG_TYPES)]
    session_rows = {s: g for s, g in sig.groupby("name")}
    for shift in [30.0, 60.0]:
        ys = []
        for _, r in held_primary.iterrows():
            g = session_rows[r["session"]]
            other = g[g["label_name"] != r["a_type"]]
            shifted = (other["onset"].to_numpy(float) + shift) % r["rec_dur"]
            ys.append(int(np.any((shifted >= r["offset"] + 0.5)
                                 & (shifted <= r["offset"] + 2.0))))
        tmp = held_primary.copy()
        tmp["y_shift"] = ys
        res = contrast(tmp, "y_shift")
        print(f"shift +{shift:.0f}s: raw RD {fmt(res['raw'])} "
              f"(real raw RD {fmt(primary['raw'])})")

    # pair exclusions and overlap sensitivities
    print("\n== Pair exclusions / overlap sensitivities ==")
    pair_results = {}
    for ycol, label in [("y_excl_ny", "exclude Nana-Yosefa outcomes"),
                        ("y_excl_nd", "exclude Neo-Dana outcomes"),
                        ("y_excl_both", "exclude both pairs")]:
        tmp = held_primary.copy()
        tmp["p"] = baseline_predict(train, tmp, ycol)
        res = contrast(tmp, ycol)
        pair_results[ycol] = res
        print(f"{label}: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary[~held_primary["a_type"].isin(["SW_Nana", "SW_Yosefa"])].copy()
    tmp["p"] = baseline_predict(train, tmp, "y_excl_ny_types")
    res = contrast(tmp, "y_excl_ny_types")
    pair_results["y_excl_ny_types"] = res
    print(f"exclude Nana/Yosefa as A or B: n {res['n']}, adjusted RD {fmt(res['adj'])}")

    tmp = held_primary[held_primary["max_overlap"] == 0].copy()
    res = contrast(tmp)
    print(f"no-overlap A only: n {res['n']}, adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary[(held_primary["other_during"] == 0)
                       & (held_primary["same_before_b"] == 0)].copy()
    res_clean = contrast(tmp)
    print(f"clean-turn only: n {res_clean['n']}, adjusted RD {fmt(res_clean['adj'])} "
          f"(raw {fmt(res_clean['raw'])})")

    # influence and split consistency
    print("\n== Influence / split consistency ==")
    split_adj = {}
    for split in ["validation", "test"]:
        res = contrast(held_primary[held_primary["split"] == split])
        split_adj[split] = res["adj"]
        print(f"{split}-only: n {res['n']}, adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    loo = {}
    for col in ["session", "day", "a_type"]:
        vals = []
        for val in sorted(st[col].unique()):
            sub = st[st[col] != val]
            if len(sub):
                vals.append((weighted_rd(sub), val))
        loo[col] = vals
        lo, hi = min(vals), max(vals)
        print(f"leave-one-{col}-out adjusted RD range [{fmt(lo[0])} without {lo[1]}, "
              f"{fmt(hi[0])} without {hi[1]}]")

    print("\nper-type primary counts:")
    for a_type in SIG_TYPES:
        sub = held_primary[held_primary["a_type"] == a_type]
        st_t = st[st["a_type"] == a_type]
        print(f"  {a_type}: n {len(sub)} (exposed {int(sub['exposed'].sum())}, "
              f"comparison {int(sub['comparison'].sum())}, outcomes {int(sub['y'].sum())}), "
              f"strata {len(st_t)}, stratum-weighted adj RD "
              f"{fmt(weighted_rd(st_t)) if len(st_t) else 'nan'}")

    print("\ncounterexample strata (most negative / positive contributions):")
    st_sorted = st.assign(contrib=st["w"] * st["diff_adj"]).sort_values("contrib")
    for _, s in pd.concat([st_sorted.head(3), st_sorted.tail(3)]).iterrows():
        print(f"  {s['session']} {s['a_type']}: n1 {int(s['n1'])}, n0 {int(s['n0'])}, "
              f"diff_adj {fmt(s['diff_adj'])}, contribution {fmt(s['contrib'])}")

    # exploratory f0 variants / windows (cannot rescue a failure)
    print("\n== Exploratory sensitivities (cannot rescue a failure) ==")
    sens = {}
    for col, label in [("extent_c01", "f0 conf >= 0.1 slope terciles"),
                       ("extent_c03", "f0 conf >= 0.3 slope terciles"),
                       ("extent_raw", "least-squares first-quarter slope terciles"),
                       ("extent_90_10", "[0.25,0.35] quarter-window slope terciles")]:
        e_all = eligible(opp, extent_col=col)
        assign_arms(e_all, col=col)
        tr = e_all[e_all["split"] == "train"]
        he = e_all[(e_all["split"] != "train")
                   & (e_all["exposed"] | e_all["comparison"])].copy()
        he["p"] = baseline_predict(tr, he, "y")
        res = contrast(he)
        sens[col] = res
        print(f"{label}: n {res['n']} (exposed {res['n1']}, comparison {res['n0']}), "
              f"adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary[held_primary["f0_ok"]].copy()
    tmp["p"] = baseline_predict(train[train["f0_ok"]], tmp, "y")
    res_f0ok = contrast(tmp)
    sens["f0_ok"] = res_f0ok
    print(f"f0_ok only: n {res_f0ok['n']} (exposed {res_f0ok['n1']}, "
          f"comparison {res_f0ok['n0']}), adjusted RD {fmt(res_f0ok['adj'])} "
          f"(raw {fmt(res_f0ok['raw'])})")
    for mode, label in [("overall_tercile", "overall train terciles, steep vs flat"),
                        ("median", "within-type median split"),
                        ("quartile", "within-type top vs bottom quartile")]:
        e_all = eligible(opp)
        assign_arms(e_all, mode=mode)
        tr = e_all[e_all["split"] == "train"]
        he = e_all[(e_all["split"] != "train")
                   & (e_all["exposed"] | e_all["comparison"])].copy()
        he["p"] = baseline_predict(tr, he, "y")
        res = contrast(he)
        print(f"{label}: n {res['n']} (exposed {res['n1']}, comparison {res['n0']}), "
              f"adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y_bin_05_10")
    res = contrast(tmp, "y_bin_05_10")
    print(f"outcome window [0.5,1.0)s only: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")
    tmp = held_primary.copy()
    tmp["y_05_4"] = ((tmp["y"] == 1) | (tmp["y_bin_2_4"] == 1)).astype(int)
    tr = train.copy()
    tr["y_05_4"] = ((tr["y"] == 1) | (tr["y_bin_2_4"] == 1)).astype(int)
    tmp["p"] = baseline_predict(tr, tmp, "y_05_4")
    res = contrast(tmp, "y_05_4")
    print(f"outcome window [0.5,4.0]s: adjusted RD {fmt(res['adj'])} (raw {fmt(res['raw'])})")

    # continuous extent secondary: stratum-demeaned residual slope per +3 st
    print("\n== Continuous slope secondary ==")
    hp_all = held.copy()
    num = den = 0.0
    for _, g in hp_all.groupby(["session", "a_type"]):
        if len(g) < 2:
            continue
        x = g["extent"].to_numpy(float)
        r = (g["y"] - g["p"]).to_numpy(float)
        num += float(np.sum((x - x.mean()) * (r - r.mean())))
        den += float(np.sum((x - x.mean()) ** 2))
    print(f"within-stratum residual slope per +1 st/100ms: {fmt(num / den if den else math.nan)}")

    # annotation-bias probes
    print("\n== Measurement/annotation-bias probes ==")
    probe = {}
    for ycol, label, subset in [("y_any_placebo", "any-label placebo (5,10]s", "placebo"),
                                ("y_any_pre", "any-label pre-window [-10,-5)s", None)]:
        tr, he = train, held_primary
        if subset == "placebo":
            tr = train[train["offset"] + 10.0 <= train["rec_dur"]]
            he = held_primary[held_primary["offset"] + 10.0 <= held_primary["rec_dur"]]
        he = he.copy()
        he["p"] = baseline_predict(tr, he, ycol)
        res = contrast(he, ycol)
        probe[ycol] = res
        print(f"{label}: n {res['n']}, outcomes {res['outcomes']}, "
              f"raw RD {fmt(res['raw'])}, adjusted RD {fmt(res['adj'])}")
    for col, label, unit in [("first_b_duration", "first B duration in [0.5,2.0]s", "s"),
                             ("placebo_b_duration", "first cross-type duration in (5,10]s", "s"),
                             ("first_b_snr", "first B SNR in [0.5,2.0]s", "dB"),
                             ("placebo_b_snr", "first cross-type SNR in (5,10]s", "dB")]:
        e_b = held_primary[held_primary["exposed"]][col].dropna()
        c_b = held_primary[held_primary["comparison"]][col].dropna()
        print(f"{label}: after steep A mean {e_b.mean():.2f} {unit} (n {len(e_b)}), "
              f"after flat A mean {c_b.mean():.2f} {unit} (n {len(c_b)}), "
              f"diff {fmt(float(e_b.mean() - c_b.mean()), 2)} {unit}")
    density_features = NUM_FEATURES + ["all60", "all10"]
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y", features=density_features)
    res_density = contrast(tmp)
    print(f"primary + local labeled-density baseline: adjusted RD {fmt(res_density['adj'])} "
          f"(raw {fmt(res_density['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y",
                                features=NUM_FEATURES + ["session_median_duration", "session_median_snr"])
    res_sessmed = contrast(tmp)
    print(f"primary + session-median-duration/SNR baseline: adjusted RD {fmt(res_sessmed['adj'])} "
          f"(raw {fmt(res_sessmed['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y", subtypes=True)
    res_subtype = contrast(tmp)
    print(f"primary + subtype-adjusted baseline: adjusted RD {fmt(res_subtype['adj'])} "
          f"(raw {fmt(res_subtype['raw'])})")
    tmp = held_primary.copy()
    tmp["p"] = baseline_predict(train, tmp, "y",
                                features=NUM_FEATURES + ["duration_sq", "snr_sq"])
    res_sq = contrast(tmp)
    print(f"primary + duration^2/SNR^2 baseline: adjusted RD {fmt(res_sq['adj'])} "
          f"(raw {fmt(res_sq['raw'])})")
    # duration/SNR-tercile matching: session x type x dur-tercile x snr-tercile
    dur_cuts = train["duration"].quantile([1/3, 2/3]).to_numpy(float)
    snr_cuts = train["snr_db"].quantile([1/3, 2/3]).to_numpy(float)
    fm_cuts = train["fm_extent"].quantile([1/3, 2/3]).to_numpy(float)
    tmp = held_primary.copy()
    tmp["session"] = (tmp["session"] + "|d" + np.digitize(tmp["duration"], dur_cuts).astype(str)
                      + "|s" + np.digitize(tmp["snr_db"], snr_cuts).astype(str)
                      + "|f" + np.digitize(tmp["fm_extent"], fm_cuts).astype(str))
    res_match = contrast(tmp)
    print(f"duration/SNR/FM-extent-tercile matched strata: n {res_match['n']} "
          f"(strata opps {res_match['sn']}), adjusted RD {fmt(res_match['adj'])} "
          f"(raw {fmt(res_match['raw'])})")

    # B identity secondary
    print("\n== B identity secondary ==")
    train_b = train[train["y"] == 1]
    held_b = held_primary[held_primary["y"] == 1].copy()
    # restrict to primary-strata opportunities
    strata_keys = set(zip(st["session"], st["a_type"]))
    in_strata_mask = np.array(
        [k in strata_keys for k in zip(held_b["session"], held_b["a_type"])])
    held_b = held_b[in_strata_mask]
    alpha = 1.0
    gains, top_base, top_exp = [], 0, 0
    gain_by_session = defaultdict(list)
    for _, r in held_b.iterrows():
        others = [t for t in SIG_TYPES if t != r["a_type"]]
        base_counts = np.array([np.sum((train_b["a_type"] == r["a_type"])
                                       & (train_b["first_b"] == t)) for t in others], float)
        exp_mask = train_b["exposed"] if r["exposed"] else train_b["comparison"]
        exp_counts = np.array([np.sum((train_b["a_type"] == r["a_type"]) & exp_mask
                                      & (train_b["first_b"] == t)) for t in others], float)
        p_base = (base_counts + alpha) / (base_counts.sum() + alpha * len(others))
        p_exp = (exp_counts + alpha) / (exp_counts.sum() + alpha * len(others))
        k = others.index(r["first_b"])
        gain = math.log2(p_exp[k]) - math.log2(p_base[k])
        gains.append(gain)
        gain_by_session[r["session"]].append(gain)
        top_base += int(others[int(np.argmax(p_base))] == r["first_b"])
        top_exp += int(others[int(np.argmax(p_exp))] == r["first_b"])
    gains = np.array(gains)
    sessions_b = list(gain_by_session)
    boot = []
    for _ in range(BOOT_REPS):
        pick = rng.integers(0, len(sessions_b), len(sessions_b))
        vals = [g for i in pick for g in gain_by_session[sessions_b[i]]]
        boot.append(np.mean(vals))
    print(f"B opportunities {len(gains)} in {len(sessions_b)} sessions; identity gain "
          f"{fmt(float(gains.mean()))} bits/B opportunity, session 95% CI "
          f"[{fmt(float(np.percentile(boot, 2.5)))}, {fmt(float(np.percentile(boot, 97.5)))}]; "
          f"top-1 P(B|A) {top_base}/{len(gains)}, P(B|A,exposed) {top_exp}/{len(gains)}")

    # planted calibration
    print("\n== Planted calibration ==")
    strata_keys_arr = list(zip(held_primary["session"], held_primary["a_type"]))
    in_strata = np.array([k in strata_keys for k in strata_keys_arr])
    hp = held_primary[in_strata].copy()
    for delta in [0.0, 0.03, 0.05]:
        estimates = []
        for _ in range(CALIB_WORLDS):
            prob = np.clip(hp["p"].to_numpy(float)
                           + delta * hp["exposed"].to_numpy(float), 0.0, 1.0)
            hp["y_sim"] = (rng.random(len(hp)) < prob).astype(int)
            estimates.append(contrast(hp, "y_sim")["adj"])
        estimates = np.array(estimates)
        print(f"planted RD {delta:+.2f}: mean estimate {fmt(float(estimates.mean()))}, "
              f"SD {estimates.std():.4f}, share >= +0.03 {np.mean(estimates >= 0.03):.3f}, "
              f"share > 0 {np.mean(estimates > 0):.3f}")

    # verdict
    robust = (
        split_adj["validation"] > 0 and split_adj["test"] > 0
        and all(v > 0 for v, _ in loo["session"])
        and all(v > 0 for v, _ in loo["day"])
        and controls["y_placebo"]["adj"] < primary["adj"]
        and controls["y_pre"]["adj"] < primary["adj"]
        and dose_means["flat"] <= dose_means["middle"] <= dose_means["steep"]
        and res_subtype["adj"] > 0
        and sens["f0_ok"]["adj"] > 0
        and sens["extent_c03"]["adj"] > 0
        and cross_minus_same > 0
        and all(r["adj"] > 0 for r in pair_results.values())
    )
    if abstain:
        verdict = "inconclusive"
    elif (primary["adj"] >= MEANINGFUL_RD and ci_s[0] > 0 and p_one < 0.05 and robust):
        verdict = "supported"
    elif primary["adj"] <= 0 and ci_s[1] < MEANINGFUL_RD:
        verdict = "failed"
    else:
        verdict = "inconclusive"
    print(f"\nrobustness bundle pass: {robust}")
    if flip_share < 0.02:
        audit = "audit insensitive (<2% arm flips)"
    elif verdict == "inconclusive":
        audit = "H52 verdict survives tracker correction"
    elif verdict == "supported":
        audit = "AUDIT FLIPS H52 to supported"
    else:
        audit = "H52 inconclusive verdict strengthened to failed under correction (not supported)"
    print(f"audit conclusion: {audit}; arm-flip share {flip_share:.4f}; corrected RD {fmt(primary['adj'])} vs raw RD {fmt(res_raw['adj'])}")
    print(f"runtime_s {time.time() - t_start:.1f}")
    print(f"plan verdict: {verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
