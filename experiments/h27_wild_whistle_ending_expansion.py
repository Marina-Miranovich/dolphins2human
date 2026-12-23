"""H27 (NEW-whistle-ending · Stage 3 PATTERN): Multi-ocean wild bottlenose expansion & cross-species generalization.

Pre-registered plan (Commit 1, before scoring any S02-2025, S05, or non-bottlenose S02 contour):
    experiments/h27-wild-whistle-ending-expansion-plan.md

Usage:
    python3 -I experiments/h27_wild_whistle_ending_expansion.py "$D/S02" "$D/S02-2025" "$D/S05"

Needs numpy, scipy, and soundfile. Deterministic (seed 20261222).

Applies H15's exact frozen zero-ML 3.0-semitone online whistle-ending rule unchanged
(imported verbatim from experiments/h15_whistle_ending.py) and H25's exact frozen T5
pitch-contour tracer unchanged (imported verbatim from experiments/h25_rigid_durfair_contour_tracing.py)
to:
  1. S02-2025 revised bottlenose annotations (10 dev files, 8 non-empty; Palmyra & SoCal),
  2. S05 Fremantle Inner Harbour, Western Australia (336 single-whistle wav clips of wild
     Indo-Pacific bottlenose dolphins Tursiops aduncus across 10 recording days; Indian Ocean),
  3. Pooled non-overlapping 3-ocean wild bottlenose (S02-2011 eval + S02-2025 dev + S05)
     and strictly untouched wild bottlenose (S02-2025 dev + S05),
  4. Secondary cross-species wild delphinid generalization across 48 untouched S02-2011 files
     (common, spinner, melon-headed, and Atlantic spotted dolphins across 3 oceans).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import math
import statistics
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr


def _load_sibling(name: str):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load sibling module {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


contour_summary = _load_sibling("contour_summary")
dclde_ann = _load_sibling("dclde_ann")
h15 = _load_sibling("h15_whistle_ending")
h19 = _load_sibling("h19_adaptive_contour_tracing")
h25 = _load_sibling("h25_rigid_durfair_contour_tracing")

# Pinned manifest SHA-256 digests from pre-registered plan
EXPECTED_MANIFEST_SHA = {
    "s02_2011": "35e2b59f4f9cfa0e4fa08b2da09c6f77e7ded0faf847db20fa73bbde7747f11d",
    "s02_2025": "158a86fadd70da22e684c748a7739c5f87c4c63562e5eac43efe88df8332d797",
    "s05_manifest": "b02194ae2ca01b2c4eadbe05f6ae36ea55ab44b44da8c8b4955b7800e0943ae0",
    "s05_xlsx": "1219646327c9ad2552ed9667e3585c10fdd56ba504d4b9cded0418802cc2e4cb",
}

S05_XLSX_NAME = "Marley et al - Fremantle Dolphin Whistles.xlsx"
HARMONIC_OVERLAP_MIN = 0.50
HARMONIC_RATIO_LO = 1.84  # |ratio - 2.0| <= 0.08 (exact h19 harmonic tolerance)
HARMONIC_RATIO_HI = 2.16

# Pre-registered S05 extraction power gate
S05_MIN_ELIGIBLE = 100
S05_MIN_MATCHED = 30

# S02-2011 non-bottlenose species folders
NON_BOTTLENOSE_SPECIES = {
    "common": [
        ("development/common", "socal-dev"),
        ("evaluation/delphinus_capensis", "socal-eval-dc"),
        ("evaluation/delphinus_delphis", "socal-eval-dd"),
    ],
    "spinner": [
        ("development/spinner", "palmyra-dev"),
        ("evaluation/stenellalongirostrislongirostris", "palmyra-eval"),
    ],
    "melon-headed": [
        ("development/melon-headed", "palmyra-dev"),
        ("evaluation/peponocephala_electra", "palmyra-eval"),
    ],
    "spotted": [
        ("evaluation/sfrontalis", "atlantic-eval"),
    ],
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify_exact_sha(path: Path, expected: str, label: str) -> str:
    got = sha256(path)
    if got != expected:
        raise SystemExit(f"SHA-256 mismatch for {label} ({path.name}): got {got}, expected {expected}")
    return got


def load_manifest_map(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with path.open("r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["path"]] = row["sha256"]
    return out


def verify_files_against_manifest(root: Path, files: list[Path], m_map: dict[str, str], label: str) -> int:
    for p in files:
        rel = p.relative_to(root).as_posix()
        want = m_map.get(rel)
        if want is None:
            raise SystemExit(f"{label}: missing manifest entry for {rel}")
        got = sha256(p)
        if got != want:
            raise SystemExit(f"{label}: SHA-256 mismatch for {rel}: got {got}, expected {want}")
    return len(files)


# --------------------------------------------------------- ann contour loader
def load_ann_files(
    files: list[tuple[str, str, Path]],
    uid_start: int,
    group_prefix: str,
) -> tuple[list[h15.Whistle], int, int]:
    """Load DCLDE .ann files identically to H15's frozen loader.

    files: list of (site, label, path)
    Returns: (whistles, total_raw_contours, next_uid)
    """
    whistles: list[h15.Whistle] = []
    total_raw = 0
    uid = uid_start
    for site, label, path in files:
        _, contours = dclde_ann.read_ann(path)
        grp = f"{group_prefix}/{path.name}" if group_prefix else path.name
        for c in contours:
            total_raw += 1
            pairs = sorted((float(t), float(f)) for t, f in zip(c.times, c.freqs) if f > 0.0)
            if len(pairs) < 2:
                continue
            if pairs[-1][0] - pairs[0][0] < h15.MIN_DUR - 1e-12:
                continue
            t_raw = [p[0] for p in pairs]
            f_raw = [p[1] for p in pairs]
            hz_5ms = contour_summary.resample(t_raw, f_raw, h15.DCLDE_BASE_STEP)
            if len(hz_5ms) < h15.MIN_CLEAN_SAMPLES:
                continue
            t_5ms = np.array([t_raw[0] + j * h15.DCLDE_BASE_STEP for j in range(len(hz_5ms))], dtype=float)
            res = h15.causal_clean_20ms(t_5ms, np.asarray(hz_5ms, dtype=float), None)
            if res is None:
                continue
            t0, st, _ = res
            whistles.append(
                h15.make_whistle(
                    uid=uid,
                    group=grp,
                    site=site,
                    label=label,
                    t0=t0,
                    st=st,
                )
            )
            uid += 1
    return whistles, total_raw, uid


# --------------------------------------------------------- S05 xlsx + T5 extraction
def _col_idx(ref: str) -> int:
    idx = 0
    for ch in ref:
        if ch.isalpha():
            idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
    return idx - 1


def read_s05_spreadsheet(xlsx_path: Path) -> list[dict]:
    """Read Marley et al. Fremantle spreadsheet using stdlib zipfile + ElementTree."""
    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(xlsx_path) as z:
        ss: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            sroot = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sroot.findall("a:si", ns):
                ss.append(
                    "".join(
                        t.text or ""
                        for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                    )
                )
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        xml_rows = sheet.findall(".//a:sheetData/a:row", ns)

    parsed: list[dict[int, str]] = []
    for r in xml_rows:
        rd: dict[int, str] = {}
        for c in r.findall("a:c", ns):
            ci = _col_idx(c.attrib["r"])
            t = c.attrib.get("t")
            v = c.find("a:v", ns)
            if v is None:
                val = ""
            elif t == "s":
                val = ss[int(v.text)]
            else:
                val = v.text or ""
            rd[ci] = val
        parsed.append(rd)

    out: list[dict] = []
    for rd in parsed[1:]:
        wnum = rd.get(0, "").strip()
        if not wnum:
            continue
        serial_raw = rd.get(1, "").strip()
        rec_date = (date(1899, 12, 30) + timedelta(days=int(float(serial_raw)))).isoformat() if serial_raw else "UNKNOWN"
        out.append(
            {
                "whistle_id": wnum,
                "wav_name": f"{wnum}.wav",
                "date": rec_date,
                "grade": int(float(rd.get(4, "0") or 0)),
                "dur_gt": float(rd.get(5, "nan") or "nan"),
                "fmin_gt": float(rd.get(6, "nan") or "nan"),
                "fmax_gt": float(rd.get(7, "nan") or "nan"),
                "fstart_gt": float(rd.get(9, "nan") or "nan"),
                "fend_gt": float(rd.get(10, "nan") or "nan"),
            }
        )
    out.sort(key=lambda r: r["whistle_id"])
    return out


def select_s05_primary_contour(contours: list[h19.TracedContour]) -> h19.TracedContour | None:
    """Purely acoustic single-target selection: suppress 2nd harmonics, pick highest T5 rank score."""
    if not contours:
        return None
    n = len(contours)
    drop = [False] * n
    for i in range(n):
        ci = contours[i]
        for j in range(n):
            if i == j or drop[j]:
                continue
            cj = contours[j]
            if cj.dur <= 0.0:
                continue
            ov_lo = max(ci.t0, cj.t0)
            ov_hi = min(ci.t1, cj.t1)
            ov = ov_hi - ov_lo
            if ov < HARMONIC_OVERLAP_MIN * cj.dur:
                continue
            t_grid = np.linspace(ov_lo, ov_hi, 15)
            fi = np.interp(t_grid, ci.times, ci.freqs)
            fj = np.interp(t_grid, cj.times, cj.freqs)
            valid = fi > 0.0
            if not np.any(valid):
                continue
            ratio = float(np.median(fj[valid] / fi[valid]))
            if HARMONIC_RATIO_LO <= ratio <= HARMONIC_RATIO_HI:
                drop[j] = True

    kept = [c for idx, c in enumerate(contours) if not drop[idx]]
    if not kept:
        kept = list(contours)

    def rank_key(c: h19.TracedContour) -> tuple[float, float, float]:
        rank_score = float(c.med_score) * math.sqrt(max(c.dur / h25.T5_REF_DUR_S, 1.0))
        return (rank_score, c.dur, -c.t0)

    return max(kept, key=rank_key)


def load_s05_fremantle(
    s05_dir: Path,
    meta_rows: list[dict],
    uid_start: int,
    group_prefix: str = "s05",
) -> tuple[list[h15.Whistle], list[dict], int]:
    """Trace all 336 S05 wavs with frozen H25 T5 and convert to H15 Whistle objects."""
    whistles: list[h15.Whistle] = []
    audit_rows: list[dict] = []
    uid = uid_start

    for m in meta_rows:
        wav_path = s05_dir / m["wav_name"]
        y, _sr, _clip_dur = h19.load_resampled(wav_path)
        fb, t, p_stft = h19.compute_stft(y)
        s2, _z2 = h19.preprocess_t2(p_stft, t, use_temp_detrend=True)
        z_2d = h25.rigid_oriented_ridge_map(s2)
        traced = h25.trace_path_integrated(
            fb,
            t,
            z_2d,
            h25.T5_Z_SEED,
            h25.T5_Z_CONT,
            h25.T5_MEAN_Z_MIN,
            h25.T5_PATH_SCORE_TH,
            h25.T5_REF_DUR_S,
            stitch=True,
            gate_mask=None,
        )
        sel = select_s05_primary_contour(traced)

        tr_dur = float("nan")
        tr_fmin = float("nan")
        tr_fmax = float("nan")
        tr_fstart = float("nan")
        tr_fend = float("nan")
        eligible = False
        whistle_obj: h15.Whistle | None = None

        if sel is not None:
            tr_dur = float(sel.dur)
            tr_fmin = float(np.min(sel.freqs))
            tr_fmax = float(np.max(sel.freqs))
            tr_fstart = float(sel.freqs[0])
            tr_fend = float(sel.freqs[-1])
            res = h15.causal_clean_20ms(sel.times, sel.freqs, None)
            if res is not None:
                t0, st, _ = res
                grp = f"{group_prefix}/{m['date']}" if group_prefix else m["date"]
                whistle_obj = h15.make_whistle(
                    uid=uid,
                    group=grp,
                    site="fremantle",
                    label=f"grade{m['grade']}",
                    t0=t0,
                    st=st,
                )
                whistles.append(whistle_obj)
                eligible = True
                uid += 1

        audit_rows.append(
            {
                **m,
                "n_traced": len(traced),
                "has_sel": sel is not None,
                "eligible": eligible,
                "uid": whistle_obj.uid if whistle_obj is not None else None,
                "tr_dur": tr_dur,
                "tr_fmin": tr_fmin,
                "tr_fmax": tr_fmax,
                "tr_fstart": tr_fstart,
                "tr_fend": tr_fend,
            }
        )

    return whistles, audit_rows, uid


# --------------------------------------------------------- independent recount (zero shared code)
def independent_recount_plain(whistles: list[h15.Whistle]) -> tuple[int, int, int, float]:
    """Zero-shared-code plain-Python recount of eligible, matched, hits, and peer expected sum."""
    by_g: dict[str, list[tuple[int, list[float], float, float, int | None]]] = {}
    for w in whistles:
        st = [float(x) for x in w.st]
        if len(st) < 11:
            continue
        f_open = statistics.median(st[:6])
        s_open = (st[5] - st[0]) / 0.100
        tk = None
        for k in range(6, len(st)):
            if f_open - st[k] >= 3.0:
                tk = k
                break
        by_g.setdefault(w.group, []).append((w.uid, st, f_open, s_open, tk))

    elig = sum(len(v) for v in by_g.values())
    matched = 0
    hits = 0
    peer_sum = 0.0
    for grp in sorted(by_g):
        items = by_g[grp]
        for uid, st, fo, so, tk in items:
            if tk is None:
                continue
            cands = []
            for puid, pst, pfo, pso, ptk in items:
                if puid == uid:
                    continue
                if len(pst) - 1 < tk:
                    continue
                if ptk is not None and ptk <= tk:
                    continue
                df = abs(pfo - fo)
                ds = abs(pso - so)
                if df <= 4.0 + 1e-12 and ds <= 20.0 + 1e-12:
                    cands.append((df + 0.2 * ds, puid, 1 if (len(pst) - 1 - tk) <= 6 else 0))
            if cands:
                cands.sort(key=lambda x: (x[0], x[1]))
                top = cands[:3]
                matched += 1
                if (len(st) - 1 - tk) <= 6:
                    hits += 1
                peer_sum += sum(x[2] for x in top) / len(top)
    return elig, matched, hits, peer_sum


def verify_recount(name: str, whistles: list[h15.Whistle], res: dict) -> str:
    elig, matched, hits, peer_sum = independent_recount_plain(whistles)
    ok = (
        elig == res["eligible"]
        and matched == res["matched"]
        and hits == res["hits"]
        and abs(peer_sum - res["peer_sum"]) < 1e-12
    )
    if not ok:
        raise AssertionError(
            f"Independent recount mismatch on {name}: "
            f"got ({elig}, {matched}, {hits}, {peer_sum:.12f}) vs "
            f"({res['eligible']}, {res['matched']}, {res['hits']}, {res['peer_sum']:.12f})"
        )
    return f"  - {name}: PASS (elig={elig}, matched={matched}, hits={hits}, peer_sum={peer_sum:.6f}, max_diff={abs(peer_sum - res['peer_sum']):.2e})"


# --------------------------------------------------------- printing helpers
def print_t5_audit(audit_rows: list[dict]) -> None:
    print("## S05 Fremantle H25 T5 Extraction Audit (vs Marley et al. hand-measured spreadsheet)")
    print("| Subset | Clips | Hand >=200ms | Traced | Eligible (>=200ms) | Dur MAE (s) | Dur bias (s) | Dur rho | f_min MAE (Hz) | f_max MAE (Hz) | f_start MAE (Hz) | f_end MAE (Hz) |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    subsets = [
        ("All S05 clips", audit_rows),
        ("Grades 2-3 (clear/prominent)", [r for r in audit_rows if r["grade"] in (2, 3)]),
        ("Grade 1 (faint)", [r for r in audit_rows if r["grade"] == 1]),
        ("Hand f_min >= 3.0 kHz", [r for r in audit_rows if r["fmin_gt"] >= 3000.0]),
        ("Hand f_min < 3.0 kHz", [r for r in audit_rows if r["fmin_gt"] < 3000.0]),
    ]
    for name, sub in subsets:
        n_tot = len(sub)
        n_hand200 = sum(1 for r in sub if r["dur_gt"] >= 0.200)
        tr = [r for r in sub if r["has_sel"]]
        el = [r for r in sub if r["eligible"]]
        if len(tr) >= 3:
            d_err = np.array([r["tr_dur"] - r["dur_gt"] for r in tr], dtype=float)
            d_mae = float(np.median(np.abs(d_err)))
            d_bias = float(np.median(d_err))
            d_rho = float(spearmanr([r["tr_dur"] for r in tr], [r["dur_gt"] for r in tr]).statistic)
            fmin_mae = float(np.median([abs(r["tr_fmin"] - r["fmin_gt"]) for r in tr]))
            fmax_mae = float(np.median([abs(r["tr_fmax"] - r["fmax_gt"]) for r in tr]))
            fstart_mae = float(np.median([abs(r["tr_fstart"] - r["fstart_gt"]) for r in tr]))
            fend_mae = float(np.median([abs(r["tr_fend"] - r["fend_gt"]) for r in tr]))
            print(
                f"| {name} | {n_tot} | {n_hand200} | {len(tr)} ({100*len(tr)/n_tot:.1f}%) | {len(el)} "
                f"| {d_mae:.3f} | {d_bias:+.3f} | {d_rho:+.3f} | {fmin_mae:.0f} | {fmax_mae:.0f} | {fstart_mae:.0f} | {fend_mae:.0f} |"
            )
        else:
            print(f"| {name} | {n_tot} | {n_hand200} | {len(tr)} | {len(el)} | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
    print()


def print_t1374_row(name: str, t: dict) -> None:
    print(
        f"| {name} | {t['n_whistles']} "
        f"| {t['s_r1']:+.3f} ({t['p_r1']:+.3f}) | {t['s_r2']:+.3f} ({t['p_r2']:+.3f}) "
        f"| {t['s_D']:+.3f} ({t['p_D']:+.3f}) "
        f"| {t['g_D_s_mean']:+.3f} ({100*t['g_D_s_pos']:.0f}%, {t['g_n']}g) "
        f"| {t['s_int_adj']:+.3f} vs {t['s_fin_adj']:+.3f} ({t['s_adj_diff']:+.3f}) "
        f"| {t['s_open_1']:+.3f} / {t['s_open_pen']:+.3f} / {t['s_open_fin']:+.3f} |"
    )


def print_group_table(title: str, res: dict, whistles: list[h15.Whistle]) -> None:
    print(f"### {title}")
    print("| Group | Site | Eligible | Matched | Observed | Peer expected | Lift | Non-ceiling lift (n) |")
    print("| --- | --- | ---: | ---: | --- | --- | ---: | --- |")
    elig_by_g: dict[str, int] = defaultdict(int)
    site_by_g: dict[str, str] = {}
    for w in whistles:
        elig_by_g[w.group] += 1
        site_by_g[w.group] = w.site
    rows_by_g: dict[str, list[dict]] = defaultdict(list)
    for r in res["rows"]:
        rows_by_g[r["group"]].append(r)
    for g in sorted(elig_by_g):
        gr = rows_by_g.get(g, [])
        if not gr:
            print(f"| `{g}` | {site_by_g[g]} | {elig_by_g[g]} | 0 | n/a | n/a | n/a | n/a |")
            continue
        s = h15.summarize_rows(gr)
        nc_str = f"{s['nc_lift_pp']:+.1f} pp ({s['nc_n']})" if s["nc_n"] > 0 else "n/a (0)"
        print(
            f"| `{g}` | {site_by_g[g]} | {elig_by_g[g]} | {s['matched']} "
            f"| {100*s['obs_rate']:.1f}% ({s['hits']}/{s['matched']}) "
            f"| {100*s['peer_rate']:.1f}% ({s['peer_sum']:.2f}) "
            f"| {s['lift_pp']:+.1f} pp | {nc_str} |"
        )
    print()


def print_counterexamples(name: str, res: dict) -> None:
    rows = res["rows"]
    if not rows:
        return
    long_cont = sorted(rows, key=lambda r: (-r["rem_ms"], r["group"], r["uid"]))[:3]
    print(f"- **{name} longest post-trigger continuations:**")
    for r in long_cont:
        print(
            f"  - `{r['group']}` uid={r['uid']} (dur={1000*r['dur']:.0f} ms, t*={1000*r['t_star']:.0f} ms, "
            f"continued {r['rem_ms']} ms, peer_exp={r['peer_exp']:.2f})"
        )
    by_g: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_g[r["group"]].append(r)
    neg = []
    for g, gr in by_g.items():
        s = h15.summarize_rows(gr)
        if s["lift_pp"] < 0.0:
            neg.append((s["lift_pp"], g, s["hits"], s["matched"], s["peer_sum"]))
    neg.sort()
    if neg:
        print(f"- **{name} negative-lift groups ({len(neg)}/{len(by_g)}):**")
        for lift, g, h, m, pe in neg[:5]:
            print(f"  - `{g}`: {lift:+.1f} pp ({h}/{m} vs {pe:.2f} expected)")
    else:
        print(f"- **{name} negative-lift groups:** 0/{len(by_g)}")


def main(argv: list[str] | None = None) -> int:
    t_start = time.monotonic()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("s02_dir", type=Path, help="DCLDE 2011 directory containing manifest-2011.csv")
    p.add_argument("s02_2025_dir", type=Path, help="DCLDE 2025 revised directory containing manifest-2025.csv")
    p.add_argument("s05_dir", type=Path, help="Fremantle S05 directory containing manifest-fremantle.csv")
    a = p.parse_args(argv)

    # 1. Verify pinned manifests & every file read
    sha_2011 = verify_exact_sha(a.s02_dir / "manifest-2011.csv", EXPECTED_MANIFEST_SHA["s02_2011"], "S02 manifest-2011.csv")
    sha_2025 = verify_exact_sha(a.s02_2025_dir / "manifest-2025.csv", EXPECTED_MANIFEST_SHA["s02_2025"], "S02-2025 manifest-2025.csv")
    sha_s05_m = verify_exact_sha(a.s05_dir / "manifest-fremantle.csv", EXPECTED_MANIFEST_SHA["s05_manifest"], "S05 manifest-fremantle.csv")
    sha_s05_x = verify_exact_sha(a.s05_dir / S05_XLSX_NAME, EXPECTED_MANIFEST_SHA["s05_xlsx"], "S05 spreadsheet")

    m_2011 = load_manifest_map(a.s02_dir / "manifest-2011.csv")
    m_2025 = load_manifest_map(a.s02_2025_dir / "manifest-2025.csv")
    m_s05 = load_manifest_map(a.s05_dir / "manifest-fremantle.csv")

    # Collect S02-2011 bottlenose files
    s02_11_dev_files: list[tuple[str, str, Path]] = []
    for path in sorted((a.s02_dir / "development/bottlenose").glob("*.ann")):
        site = "palmyra" if path.name.lower().startswith("palmyra") else "socal"
        s02_11_dev_files.append((site, site, path))
    s02_11_eval_files: list[tuple[str, str, Path]] = []
    for sub, site in (("evaluation/tursiops_truncatus-palmyra", "palmyra"), ("evaluation/tursiops_truncatus-socal", "socal")):
        for path in sorted((a.s02_dir / sub).glob("*.ann")):
            s02_11_eval_files.append((site, site, path))

    # Collect S02-2025 revised bottlenose files
    s02_25_dev_files: list[tuple[str, str, Path]] = []
    for path in sorted((a.s02_2025_dir / "annotations2025/development/bottlenose").glob("*.ann")):
        site = "palmyra" if path.name.lower().startswith("palmyra") else "socal"
        s02_25_dev_files.append((site, site, path))

    # Collect S02-2011 non-bottlenose files
    non_bn_files: dict[str, list[tuple[str, str, Path]]] = {}
    all_2011_paths: list[Path] = [x[2] for x in s02_11_dev_files] + [x[2] for x in s02_11_eval_files]
    for sp, specs in NON_BOTTLENOSE_SPECIES.items():
        flist: list[tuple[str, str, Path]] = []
        for sub, site_tag in specs:
            for path in sorted((a.s02_dir / sub).glob("*.ann")):
                flist.append((site_tag, sp, path))
                all_2011_paths.append(path)
        non_bn_files[sp] = flist

    n_v_2011 = verify_files_against_manifest(a.s02_dir, all_2011_paths, m_2011, "S02-2011")
    n_v_2025 = verify_files_against_manifest(a.s02_2025_dir, [x[2] for x in s02_25_dev_files], m_2025, "S02-2025")

    s05_meta = read_s05_spreadsheet(a.s05_dir / S05_XLSX_NAME)
    s05_wavs = [a.s05_dir / m["wav_name"] for m in s05_meta]
    n_v_s05 = verify_files_against_manifest(a.s05_dir, s05_wavs + [a.s05_dir / S05_XLSX_NAME], m_s05, "S05")

    # 2. Load contours
    uid = 0
    w_s02_11_dev, raw_11_dev, uid = load_ann_files(s02_11_dev_files, uid, "s02-11-dev")
    w_s02_11_eval, raw_11_eval, uid = load_ann_files(s02_11_eval_files, uid, "s02-11-eval")
    w_s02_25_dev, raw_25_dev, uid = load_ann_files(s02_25_dev_files, uid, "s02-25-dev")
    w_s05, s05_audit, uid = load_s05_fremantle(a.s05_dir, s05_meta, uid, "s05")

    w_non_bn: dict[str, tuple[list[h15.Whistle], int]] = {}
    w_non_bn_all: list[h15.Whistle] = []
    raw_non_bn_all = 0
    for sp in ("common", "spinner", "melon-headed", "spotted"):
        ws, raw_n, uid = load_ann_files(non_bn_files[sp], uid, f"s02-{sp}")
        w_non_bn[sp] = (ws, raw_n)
        w_non_bn_all.extend(ws)
        raw_non_bn_all += raw_n

    # Combined wild bottlenose pools (audio-disjoint; group keys remain unique per file/day)
    w_untouched_bn = w_s02_25_dev + w_s05
    w_three_ocean_bn = w_s02_11_eval + w_s02_25_dev + w_s05

    w_palmyra_pool = [w for w in w_three_ocean_bn if w.site == "palmyra"]
    w_socal_pool = [w for w in w_three_ocean_bn if w.site == "socal"]
    w_s02_25_pal = [w for w in w_s02_25_dev if w.site == "palmyra"]
    w_s02_25_soc = [w for w in w_s02_25_dev if w.site == "socal"]

    # 3. Score primary wild bottlenose collections
    def score_with_boot(ws: list[h15.Whistle], seed_off: int, **kwargs) -> tuple[dict, dict]:
        res = h15.match_and_score(ws, **kwargs)
        boot = h15.cluster_bootstrap_ci(res["rows"], h15.SEED + seed_off, h15.BOOT_REPS)
        return res, boot

    res_11_dev, boot_11_dev = score_with_boot(w_s02_11_dev, 1)
    res_11_eval, boot_11_eval = score_with_boot(w_s02_11_eval, 2)
    res_25_dev, boot_25_dev = score_with_boot(w_s02_25_dev, 3)
    res_25_pal, boot_25_pal = score_with_boot(w_s02_25_pal, 4)
    res_25_soc, boot_25_soc = score_with_boot(w_s02_25_soc, 5)
    res_s05, boot_s05 = score_with_boot(w_s05, 6)
    res_untouched, boot_untouched = score_with_boot(w_untouched_bn, 7)
    res_3ocean, boot_3ocean = score_with_boot(w_three_ocean_bn, 8)
    res_pal_pool, boot_pal_pool = score_with_boot(w_palmyra_pool, 9)
    res_soc_pool, boot_soc_pool = score_with_boot(w_socal_pool, 10)

    # S05 diagnostics (labelled, deciding nothing)
    w_s05_pooled_grp = [
        h15.Whistle(
            uid=w.uid, group="s05-all", site=w.site, label=w.label,
            st=w.st, n=w.n, dur=w.dur, f_open=w.f_open, s_open=w.s_open, trig_k=w.trig_k,
        )
        for w in w_s05
    ]
    res_s05_allpeers = h15.match_and_score(w_s05_pooled_grp)
    # Attach real recording date back to rows for day-cluster CI on pooled-peer diagnostic
    uid_to_day = {w.uid: w.group for w in w_s05}
    s05_allpeers_dayrows = [{**r, "group": uid_to_day[r["uid"]]} for r in res_s05_allpeers["rows"]]
    boot_s05_allpeers = h15.cluster_bootstrap_ci(s05_allpeers_dayrows, h15.SEED + 11, h15.BOOT_REPS)

    w_s05_g23 = [w for w in w_s05 if w.label in ("grade2", "grade3")]
    w_s05_g1 = [w for w in w_s05 if w.label == "grade1"]
    fmin_ge3k_uids = {r["uid"] for r in s05_audit if r["uid"] is not None and r["fmin_gt"] >= 3000.0}
    w_s05_ge3k = [w for w in w_s05 if w.uid in fmin_ge3k_uids]

    res_s05_g23, boot_s05_g23 = score_with_boot(w_s05_g23, 12)
    res_s05_g1, boot_s05_g1 = score_with_boot(w_s05_g1, 13)
    res_s05_ge3k, boot_s05_ge3k = score_with_boot(w_s05_ge3k, 14)

    res_s05_adv, _ = score_with_boot(w_s05, 15, advance_only=True)
    res_25_adv, _ = score_with_boot(w_s02_25_dev, 16, advance_only=True)
    res_3ocean_adv, boot_3ocean_adv = score_with_boot(w_three_ocean_bn, 17, advance_only=True)
    res_3ocean_d160, boot_3ocean_d160 = score_with_boot(w_three_ocean_bn, 18, delta_bins=8)
    res_3ocean_d200, boot_3ocean_d200 = score_with_boot(w_three_ocean_bn, 19, delta_bins=10)

    # 4. Score secondary cross-species non-bottlenose collections
    res_nb: dict[str, tuple[dict, dict]] = {}
    for idx_sp, sp in enumerate(("common", "spinner", "melon-headed", "spotted"), start=20):
        res_nb[sp] = score_with_boot(w_non_bn[sp][0], idx_sp)
    res_nb_all, boot_nb_all = score_with_boot(w_non_bn_all, 30)

    # 5. LOFO/LODO checks
    logo_3ocean = h15.leave_one_group_out(res_3ocean["rows"])
    logo_untouched = h15.leave_one_group_out(res_untouched["rows"])
    logo_nb_all = h15.leave_one_group_out(res_nb_all["rows"])

    # 6. Pre-registered verdict logic (strictly from h27-wild-whistle-ending-expansion-plan.md)
    s05_gate_ok = (res_s05["eligible"] >= S05_MIN_ELIGIBLE) and (res_s05["matched"] >= S05_MIN_MATCHED)

    c1_s05 = (res_s05["lift_pp"] > 0.0) and (res_s05["obs_rate"] > res_s05["haz_rate"])
    c2_s02_25 = (res_25_dev["lift_pp"] > 0.0) and (res_25_dev["nc_lift_pp"] > 0.0)
    c3_untouched = (
        (res_untouched["lift_pp"] > 2.0)
        and (res_untouched["eq_lift_pp"] > 0.0)
        and (res_untouched["obs_rate"] > res_untouched["haz_rate"])
    )
    c4_3ocean_ci = (res_3ocean["lift_pp"] > 3.0) and (boot_3ocean["pooled_ci"][0] > 0.0)
    c5_3ocean_eq_haz = (res_3ocean["eq_lift_pp"] > 0.0) and (res_3ocean["obs_rate"] > res_3ocean["haz_rate"])
    c6_3ocean_nc = res_3ocean["nc_lift_pp"] > 0.0
    c7_3ocean_stab = (
        bool(logo_3ocean)
        and all(x[4] > 0.0 for x in logo_3ocean)
        and (res_pal_pool["lift_pp"] > 0.0)
        and (res_soc_pool["lift_pp"] > 0.0)
        and (res_s05["lift_pp"] > 0.0)
    )

    all_seven = c1_s05 and c2_s02_25 and c3_untouched and c4_3ocean_ci and c5_3ocean_eq_haz and c6_3ocean_nc and c7_3ocean_stab

    refuted = (
        s05_gate_ok
        and (
            (res_3ocean["lift_pp"] <= 0.0)
            or (res_3ocean["obs_rate"] <= res_3ocean["haz_rate"])
            or (res_untouched["lift_pp"] <= 0.0)
            or ((res_25_dev["lift_pp"] <= 0.0) and (res_s05["lift_pp"] <= 0.0))
        )
    )

    if not s05_gate_ok:
        plan_verdict = "inconclusive"
        ledger_verdict = "inconclusive"
    elif all_seven:
        plan_verdict = "supported"
        ledger_verdict = "supported"
    elif refuted:
        plan_verdict = "refuted"
        ledger_verdict = "failed"
    else:
        plan_verdict = "inconclusive"
        ledger_verdict = "inconclusive"

    # 7. Print full report
    print("# H27 (`NEW-whistle-ending` · Stage 3 PATTERN): Multi-Ocean Wild Bottlenose Expansion & Cross-Species Generalization")
    print(f"- Verified `S02/manifest-2011.csv` (`{sha_2011[:16]}...`, {n_v_2011} `.ann` files verified).")
    print(f"- Verified `S02-2025/manifest-2025.csv` (`{sha_2025[:16]}...`, {n_v_2025} `.ann` files verified).")
    print(f"- Verified `S05/manifest-fremantle.csv` (`{sha_s05_m[:16]}...`, {n_v_s05} files verified; xlsx `{sha_s05_x[:16]}...`).")
    print(
        f"- Frozen H15 rule unchanged: drop >= {h15.DROP_ST:.1f} st below 0..100 ms median at t* >= 120 ms -> "
        f"ends within {h15.DELTA_BINS * int(round(h15.STEP * 1000))} ms; up to k={h15.PEER_K} within-group peers "
        f"(|df|<={h15.PEER_MAX_DF:.1f} st, |ds|<={h15.PEER_MAX_DS:.1f} st/s); {h15.BOOT_REPS} cluster-bootstrap reps (seed {h15.SEED})."
    )
    print(
        f"- Frozen H25 T5 contour extractor unchanged on S05: 15 s rolling temporal median, rigid {h25.WIN_L}-frame 9-slope ridge, "
        f"z_seed={h25.T5_Z_SEED}, z_cont={h25.T5_Z_CONT}, mean_z>={h25.T5_MEAN_Z_MIN}, "
        f"path_score(ref={h25.T5_REF_DUR_S:.3f}s)>={h25.T5_PATH_SCORE_TH}, stitch=True, gate_mask=None.\n"
    )

    print_t5_audit(s05_audit)

    print("## Primary Wild Bottlenose Results (3 Ocean Regions: Palmyra Atoll, SoCal Bight, Fremantle WA)")
    print("| Collection | Eligible | Issued | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Hazard | Equal-group obs vs peer (lift) | Non-ceiling (<P90) lift (n) |")
    print("| --- | ---: | ---: | ---: | --- | --- | --- | ---: | --- | --- |")
    h15.print_summary_row("`S02-2011 dev` (ref, 11f)", res_11_dev, boot_11_dev)
    h15.print_summary_row("`S02-2011 eval` (ref, 6f)", res_11_eval, boot_11_eval)
    h15.print_summary_row("**`S02-2025 dev` (untouched, 10f)**", res_25_dev, boot_25_dev)
    h15.print_summary_row("`S02-2025 dev palmyra` (5f)", res_25_pal, boot_25_pal)
    h15.print_summary_row("`S02-2025 dev socal` (3f)", res_25_soc, boot_25_soc)
    h15.print_summary_row("**`S05 Fremantle` (untouched, WA)**", res_s05, boot_s05)
    h15.print_summary_row("**Untouched wild BN (`S02-2025 + S05`)**", res_untouched, boot_untouched)
    h15.print_summary_row("**3-ocean wild BN (`eval + 2025 + S05`)**", res_3ocean, boot_3ocean)
    h15.print_summary_row("3-ocean region: Palmyra (8f)", res_pal_pool, boot_pal_pool)
    h15.print_summary_row("3-ocean region: SoCal (6f)", res_soc_pool, boot_soc_pool)
    print()

    print("### Supplementary Bootstrap CIs & Leave-One-Group-Out Stability")
    for label, res, boot, logo in (
        ("S02-2025 dev", res_25_dev, boot_25_dev, h15.leave_one_group_out(res_25_dev["rows"])),
        ("S05 Fremantle (within-day)", res_s05, boot_s05, h15.leave_one_group_out(res_s05["rows"])),
        ("Untouched wild BN (S02-2025 + S05)", res_untouched, boot_untouched, logo_untouched),
        ("3-ocean wild BN (eval + 2025 + S05)", res_3ocean, boot_3ocean, logo_3ocean),
    ):
        pos_f = sum(1 for x in logo if x[4] > 0.0)
        lo_l = min(x[4] for x in logo) if logo else float("nan")
        hi_l = max(x[4] for x in logo) if logo else float("nan")
        print(
            f"- **{label}:** pooled lift `{res['lift_pp']:+.1f} pp` | cluster CI `{h15.fmt_ci(boot['pooled_ci'])}` | "
            f"equal-group CI `{h15.fmt_ci(boot['eq_ci'])}` | within-group whistle CI `{h15.fmt_ci(boot['whistle_ci'])}` | "
            f"groups win/tie/loss `{res['grp_win']}/{res['grp_tie']}/{res['grp_loss']}` | "
            f"LOGO `{pos_f}/{len(logo)}` positive (`{lo_l:+.1f} to {hi_l:+.1f} pp`)"
        )
    print()

    print_group_table("Per-File Breakdown: S02-2025 Revised Bottlenose (`development`)", res_25_dev, w_s02_25_dev)
    print_group_table("Per-Day Breakdown: S05 Fremantle Inner Harbour (Indian Ocean)", res_s05, w_s05)

    # S02-2025 vs S02-2011 dev file-by-file comparison
    print("### S02-2025 vs S02-2011 Development Shared-File Comparison")
    print("| File | Site | 2011 Elig | 2011 Matched | 2011 Lift | 2025 Elig | 2025 Matched | 2025 Lift | Delta (2025 - 2011) |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    el11 = defaultdict(int)
    for w in w_s02_11_dev:
        el11[w.group.split("/", 1)[1]] += 1
    el25 = defaultdict(int)
    site25 = {}
    for w in w_s02_25_dev:
        fn = w.group.split("/", 1)[1]
        el25[fn] += 1
        site25[fn] = w.site
    r11_by_f = defaultdict(list)
    for r in res_11_dev["rows"]:
        r11_by_f[r["group"].split("/", 1)[1]].append(r)
    r25_by_f = defaultdict(list)
    for r in res_25_dev["rows"]:
        r25_by_f[r["group"].split("/", 1)[1]].append(r)
    for fn in sorted(el25):
        s11 = h15.summarize_rows(r11_by_f[fn])
        s25 = h15.summarize_rows(r25_by_f[fn])
        diff = s25["lift_pp"] - s11["lift_pp"]
        print(
            f"| `{fn}` | {site25[fn]} | {el11[fn]} | {s11['matched']} | {s11['lift_pp']:+.1f} pp "
            f"| {el25[fn]} | {s25['matched']} | {s25['lift_pp']:+.1f} pp | {diff:+.1f} pp |"
        )
    print()

    # Diagnostics & sensitivity (labelled, deciding nothing)
    print("## Diagnostics & Sensitivity (labelled, deciding nothing)")
    print("| Check | Eligible | Issued | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Hazard | Equal-group obs vs peer (lift) | Non-ceiling (<P90) lift (n) |")
    print("| --- | ---: | ---: | ---: | --- | --- | --- | ---: | --- | --- |")
    h15.print_summary_row("S05 all-collection peers (day-cluster CI)", res_s05_allpeers, boot_s05_allpeers)
    h15.print_summary_row("S05 Grades 2-3 (clear/prominent)", res_s05_g23, boot_s05_g23)
    h15.print_summary_row("S05 Grade 1 (faint)", res_s05_g1, boot_s05_g1)
    h15.print_summary_row("S05 hand f_min >= 3.0 kHz", res_s05_ge3k, boot_s05_ge3k)
    h15.print_summary_row("3-ocean wild BN advance-only (rem > 0 ms)", res_3ocean_adv, boot_3ocean_adv)
    h15.print_summary_row("3-ocean wild BN Delta = 160 ms", res_3ocean_d160, boot_3ocean_d160)
    h15.print_summary_row("3-ocean wild BN Delta = 200 ms", res_3ocean_d200, boot_3ocean_d200)
    print(
        f"- Advance-only (`rem > 0 ms`) lifts: `S02-2025 dev` `{res_25_adv['lift_pp']:+.1f} pp` (`n={res_25_adv['matched']}`), "
        f"`S05 Fremantle` `{res_s05_adv['lift_pp']:+.1f} pp` (`n={res_s05_adv['matched']}`), "
        f"`3-ocean wild BN` `{res_3ocean_adv['lift_pp']:+.1f} pp` (`n={res_3ocean_adv['matched']}`, CI `{h15.fmt_ci(boot_3ocean_adv['pooled_ci'])}`).\n"
    )

    # Secondary: Cross-species wild delphinid generalization (48 untouched files)
    print("## Secondary: Cross-Species Wild Delphinid Generalization (`S02-2011`, 48 untouched files; deciding nothing)")
    print("| Species (files, region) | Eligible | Issued | Matched | Observed | Peer expected | Pooled lift (95% cluster CI) | Hazard | Equal-group obs vs peer (lift) | Non-ceiling (<P90) lift (n) |")
    print("| --- | ---: | ---: | ---: | --- | --- | --- | ---: | --- | --- |")
    sp_labels = {
        "common": "`common` (22f, SoCal/E. Pacific)",
        "spinner": "`spinner` (12f, Palmyra/C. Pacific)",
        "melon-headed": "`melon-headed` (12f, Palmyra/C. Pacific)",
        "spotted": "`spotted` (2f, AMAPPS/W. Atlantic)",
    }
    for sp in ("common", "spinner", "melon-headed", "spotted"):
        h15.print_summary_row(sp_labels[sp], res_nb[sp][0], res_nb[sp][1])
    h15.print_summary_row("**All non-bottlenose wild (48f, 4 spp)**", res_nb_all, boot_nb_all)
    nb_pos_f = sum(1 for x in logo_nb_all if x[4] > 0.0)
    print(
        f"- Non-bottlenose wild summary: raw contours `{raw_non_bn_all}`, eligible `{res_nb_all['eligible']}`, "
        f"matched `{res_nb_all['matched']}`, groups win/tie/loss `{res_nb_all['grp_win']}/{res_nb_all['grp_tie']}/{res_nb_all['grp_loss']}`, "
        f"LOFO `{nb_pos_f}/{len(logo_nb_all)}` positive, equal-file CI `{h15.fmt_ci(boot_nb_all['eq_ci'])}`, "
        f"within-file whistle CI `{h15.fmt_ci(boot_nb_all['whistle_ci'])}`.\n"
    )

    # Secondary: T-1374 60 ms slope-segment autocorrelation
    print("## Secondary: T-1374 60 ms Slope-Segment Autocorrelation (deciding nothing)")
    print("| Collection | Whistles (>=240 ms) | Lag-1 rho (r) | Lag-2 rho (r) | D = rho1 - rho2 (r1 - r2) | Group D_rho mean (>0 share) | Adj int vs fin rho (diff) | Open-to-seg1 / pen / fin rho |")
    print("| --- | ---: | --- | --- | --- | --- | --- | --- |")
    for cname, ws in (
        ("`S02-2025 dev`", w_s02_25_dev),
        ("`S05 Fremantle`", w_s05),
        ("`3-ocean wild BN`", w_three_ocean_bn),
        ("`common` (22f)", w_non_bn["common"][0]),
        ("`spinner` (12f)", w_non_bn["spinner"][0]),
        ("`melon-headed` (12f)", w_non_bn["melon-headed"][0]),
        ("`spotted` (2f)", w_non_bn["spotted"][0]),
        ("`All non-bottlenose` (48f)", w_non_bn_all),
    ):
        print_t1374_row(cname, h15.t1374_analysis(ws))
    print()

    # Counterexamples
    print("## Counterexamples")
    print_counterexamples("S02-2025 dev", res_25_dev)
    print_counterexamples("S05 Fremantle", res_s05)
    print_counterexamples("Non-bottlenose wild (48f)", res_nb_all)
    print()

    # Independent zero-shared-code recount
    print("## Independent Zero-Shared-Code Recount")
    for line in (
        verify_recount("S02-2025 dev", w_s02_25_dev, res_25_dev),
        verify_recount("S05 Fremantle", w_s05, res_s05),
        verify_recount("Untouched wild BN (S02-2025 + S05)", w_untouched_bn, res_untouched),
        verify_recount("3-ocean wild BN (eval + 2025 + S05)", w_three_ocean_bn, res_3ocean),
        verify_recount("All non-bottlenose wild (48f)", w_non_bn_all, res_nb_all),
    ):
        print(line)
    print()

    # Pre-registered criteria audit
    print("## Pre-Registered Verdict Checklist")
    print(f"- Extraction power gate (`S05` elig >= {S05_MIN_ELIGIBLE} & matched >= {S05_MIN_MATCHED}): {'PASS' if s05_gate_ok else 'FAIL'} (elig={res_s05['eligible']}, matched={res_s05['matched']})")
    print(f"- C1 (`S05` lift > 0 & obs > hazard): {'PASS' if c1_s05 else 'FAIL'} ({res_s05['lift_pp']:+.1f} pp, obs={100*res_s05['obs_rate']:.1f}% vs haz={100*res_s05['haz_rate']:.1f}%)")
    print(f"- C2 (`S02-2025` lift > 0 & non-ceiling > 0): {'PASS' if c2_s02_25 else 'FAIL'} ({res_25_dev['lift_pp']:+.1f} pp, nc={res_25_dev['nc_lift_pp']:+.1f} pp)")
    print(f"- C3 (Untouched wild BN lift > +2.0 & eq > 0 & obs > haz): {'PASS' if c3_untouched else 'FAIL'} ({res_untouched['lift_pp']:+.1f} pp, eq={res_untouched['eq_lift_pp']:+.1f} pp, obs={100*res_untouched['obs_rate']:.1f}% vs haz={100*res_untouched['haz_rate']:.1f}%)")
    print(f"- C4 (3-ocean wild BN lift > +3.0 & cluster 95% CI lo > 0): {'PASS' if c4_3ocean_ci else 'FAIL'} ({res_3ocean['lift_pp']:+.1f} pp, CI {h15.fmt_ci(boot_3ocean['pooled_ci'])})")
    print(f"- C5 (3-ocean equal-group > 0 & obs > hazard): {'PASS' if c5_3ocean_eq_haz else 'FAIL'} (eq={res_3ocean['eq_lift_pp']:+.1f} pp, obs={100*res_3ocean['obs_rate']:.1f}% vs haz={100*res_3ocean['haz_rate']:.1f}%)")
    print(f"- C6 (3-ocean non-ceiling > 0): {'PASS' if c6_3ocean_nc else 'FAIL'} (nc={res_3ocean['nc_lift_pp']:+.1f} pp, n={res_3ocean['nc_n']})")
    print(f"- C7 (3-ocean 100% LOGO > 0 & all 3 regions > 0): {'PASS' if c7_3ocean_stab else 'FAIL'} (Pal={res_pal_pool['lift_pp']:+.1f}, SoCal={res_soc_pool['lift_pp']:+.1f}, Frem={res_s05['lift_pp']:+.1f} pp)")
    print(f"\nplan verdict: {plan_verdict}")
    print(f"ledger verdict: {ledger_verdict}")
    print(f"runtime_s: {time.monotonic() - t_start:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
