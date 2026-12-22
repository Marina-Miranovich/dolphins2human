"""H1o (T04, replication on OpenWhistle): do whistles reuse contour parts more than smooth random curves?

Needs numpy and pandas. Plan, written before scoring:
experiments/h1o-contour-parts-openwhistle-plan.md. Round one: h1-contour-parts-plan.md.

    python3 -I experiments/h1o_contour_parts_openwhistle.py "$D/S01/classification-unbalanced"               # score test
    python3 -I experiments/h1o_contour_parts_openwhistle.py "$D/S01/classification-unbalanced" --split train # generator check

Reads `labels.csv` and `f0.csv` written by openwhistle_export.py (OpenWhistle
unbalanced classification task, S01). Steps, as the plan says:

* Contour: frames with f0 confidence >= 0.1, linearly filled and resampled
  every 10 ms in Hz from the first to the last kept frame (round one's
  contour_summary.resample). Abstain under 50 ms or fewer than 5 points.
* Parts, tokens, both scores and the matched smooth random null are imported
  unchanged from round one's h1_contour_parts.py (turning_points, parts,
  tercile_edges, tokens, top_coverage, cond_entropy, smoothness, synthetic,
  verdict_cell, fmt_range and its constants). Bin edges are terciles of the
  real parts of the published train split; 20 null replicates.
* Supported: on test, real beats every replicate on both scores (higher
  coverage, lower entropy) and still does with each test session left out.
  Refuted: real inside the null range (or, round one's added rule, on the
  wrong side) on either score on the whole test set. Otherwise inconclusive.
* Secondary, deciding nothing: (a) non-signature whistles only (NSW_1 to
  NSW_3); (b) signature whistles, entropy taken within each signature type and
  averaged over types.

Choices the plan left open, fixed before test was scored, are in OPEN_CHOICES
and printed.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contour_summary import inflections, resample  # noqa: E402
from h1_contour_parts import (  # noqa: E402  (round one, unchanged)
    DEADBAND, MIN_DURATION, MIN_POINTS, REPLICATES, SEED, STEP, TOP_K,
    cond_entropy, fmt_range, parts, smoothness, synthetic, tercile_edges, tokens,
    top_coverage, turning_points, verdict_cell,
)

CONF = 0.1
SPLIT_CODE = {"train": 0, "validation": 1, "test": 2}
EXPECTED_SHA = {
    "labels.csv": "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa",
    "f0.csv": "0b4cf15fe25432582b505ef7a6386d3f6d9af58f02cf4a48f48bc64ca643b3cb",
}

OPEN_CHOICES = [
    "Round one's code is imported, not copied: parts, tokens, scores, smoothness check and null generator run unchanged.",
    "Kept frames: f0_conf >= 0.1 and f0_hz > 0; f0_ok / f0_bad_reason are ignored (as in H7). Duration = last minus first kept frame time.",
    "Linear fill and 10 ms resampling use contour_summary.resample on the kept (time, Hz) frames, as round one did on annotated points.",
    "A clip with fewer than 2 kept frames abstains together with the plan's < 50 ms or < 5 points rule.",
    "Bin edges: terciles of all real parts of all non-abstaining train whistles, every type pooled.",
    "Null seed: round one's SEED 20261221; each whistle's generator is default_rng([SEED, split code, clip index]).",
    "A real value outside the null range on the wrong side (less reuse, less predictable order) also counts against, as round one added before its evaluation run.",
    "Sessions are the `name` column; leave-one-session-out drops each test session with a kept whistle in turn and rescores real and all 20 replicates.",
    "Secondary (b): coverage over all signature whistles pooled; entropy computed within each of the 7 signature types and averaged with equal weight per type, for real and for each replicate alike. Pooled signature entropy is printed for reference.",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------- data
def load(folder: Path, split: str):
    """Rows of (clip index, session, label, resampled Hz series or None) for one split, sorted by index."""
    labels = pd.read_csv(folder / "labels.csv")
    labels = labels[labels["split"] == split].sort_values("index", kind="stable")
    f0 = pd.read_csv(folder / "f0.csv", dtype={"split": str})
    f0 = f0[f0["split"] == split].sort_values(["index", "frame"], kind="stable")
    tracks = {i: g for i, g in f0.groupby("index", sort=True)}
    out = []
    for i, sess, lab in zip(labels["index"], labels["name"], labels["label_name"]):
        g = tracks.get(i)
        series = None
        if g is not None:
            keep = (g["f0_conf"].to_numpy() >= CONF) & (g["f0_hz"].to_numpy() > 0)
            t = g["f0_time"].to_numpy(float)[keep]
            hz = g["f0_hz"].to_numpy(float)[keep]
            if len(t) >= 2:
                s = resample(list(t), list(hz), STEP)
                if t[-1] - t[0] >= MIN_DURATION and len(s) >= MIN_POINTS:
                    series = np.asarray(s, dtype=float)
        out.append((int(i), sess, lab, series))
    return out


def train_edges(folder: Path):
    ps = [q for _, _, _, f in load(folder, "train") if f is not None for q in parts(f)]
    return tercile_edges([q[1] for q in ps]), tercile_edges([q[2] for q in ps]), len(ps)


# ---------------------------------------------------------------- scoring
def score(sub, reps):
    real = [r["real"] for r in sub]
    ent, nb = cond_entropy(real)
    nent = [cond_entropy([r["syn"][k] for r in sub]) for k in range(reps)]
    return (top_coverage(real), [top_coverage([r["syn"][k] for r in sub]) for k in range(reps)],
            ent, [x[0] for x in nent], nb, [x[1] for x in nent])


def cells(cov, ncov, ent, nent):
    return verdict_cell(cov, ncov, True), verdict_cell(ent, nent, False)


def table(title, groups, reps):
    print(f"\n{title}")
    print("| Group | Whistles | Parts | Top-10 coverage real | null range | | Cond. entropy real (bits) | null range | | Bigrams real / null median |")
    print("| --- | ---: | ---: | ---: | --- | --- | ---: | --- | --- | --- |")
    out = {}
    for label, sub in groups:
        cov, ncov, ent, nent, nb, nnb = score(sub, reps)
        out[label] = cells(cov, ncov, ent, nent)
        print(f"| {label} | {len(sub)} | {sum(len(r['real']) for r in sub)} | {cov:.3f} | {fmt_range(ncov)} | {out[label][0]} "
              f"| {ent:.3f} | {fmt_range(nent)} | {out[label][1]} | {nb} / {int(np.median(nnb))} |")
    return out


def within_type_entropy(sub, reps):
    """Equal-weight mean over types of the within-type conditional entropy, real and per replicate."""
    types = sorted({r["label"] for r in sub})
    real, null = [], np.zeros((len(types), reps))
    for ti, t in enumerate(types):
        s = [r for r in sub if r["label"] == t]
        real.append(cond_entropy([r["real"] for r in s])[0])
        for k in range(reps):
            null[ti, k] = cond_entropy([r["syn"][k] for r in s])[0]
    return types, real, null


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path, help="folder written by openwhistle_export.py (S01 classification-unbalanced)")
    p.add_argument("--split", choices=("train", "validation", "test"), default="test")
    p.add_argument("--replicates", type=int, default=REPLICATES)
    p.add_argument("--seed", type=int, default=SEED)
    a = p.parse_args(argv)
    t0 = time.time()

    for name, want in EXPECTED_SHA.items():
        got = sha256(a.folder / name)
        print(f"{name} sha256 {got[:12]}... {'matches' if got == want else 'DIFFERS from'} the exported revision")
    print("\nOpen choices fixed before test was scored:")
    for c in OPEN_CHOICES:
        print(f"- {c}")

    dur_edges, span_edges, n_train_parts = train_edges(a.folder)
    print(f"\nbin edges from {n_train_parts} real train parts: duration {dur_edges[0]:.3f}, {dur_edges[1]:.3f} s; "
          f"span {span_edges[0]:.0f}, {span_edges[1]:.0f} Hz")

    data = load(a.folder, a.split)
    rows, errs = [], []
    for i, sess, lab, f in data:
        if f is None:
            continue
        assert len(turning_points(f)[0]) == inflections(list(f), DEADBAND)
        rng = np.random.default_rng([a.seed, SPLIT_CODE[a.split], i])
        syn, err = synthetic(f, rng, a.replicates)
        errs.append(err)
        rows.append({"index": i, "session": sess, "label": lab, "f": f, "synf": syn,
                     "real": tokens(parts(f), dur_edges, span_edges),
                     "syn": [tokens(parts(s), dur_edges, span_edges) for s in syn]})

    # counts at whistle, part and session level
    sessions = sorted({s for _, s, _, _ in data})
    kept_sessions = sorted({r["session"] for r in rows})
    n_parts = sum(len(r["real"]) for r in rows)
    one_part = sum(1 for r in rows if len(r["real"]) < 2)
    print(f"\n{a.split}: {len(data)} clips in {len(sessions)} sessions; {len(data) - len(rows)} clips abstained "
          f"(< 2 kept frames, < {MIN_DURATION * 1000:.0f} ms or < {MIN_POINTS} points); {len(rows)} whistles scored")
    print(f"parts: {n_parts} real parts; {one_part} whistles have a single part and give no bigram; "
          f"{len(rows) - one_part} whistles enter the entropy score")
    print(f"sessions: {len(kept_sessions)} with a kept whistle, {len(sessions) - len(kept_sessions)} with none; "
          f"whistles per kept session median {int(np.median(list(Counter(r['session'] for r in rows).values())))}, "
          f"max {max(Counter(r['session'] for r in rows).values())}")
    by_type = Counter(lab for _, _, lab, _ in data)
    kept_type = Counter(r["label"] for r in rows)
    print("by type (clips / scored): " + ", ".join(f"{t} {by_type[t]}/{kept_type[t]}" for t in sorted(by_type)))
    print(f"null matching: median relative error in mean |slope| {np.median(errs):.3f} "
          f"(90th percentile {np.quantile(errs, 0.9):.3f}); start, end, duration exact; range to grid precision")

    print("\nSmoothness check (real vs synthetic replicates)")
    print("| Set | Mean turns | Share 1 turn | Share 2+ turns | Median abs 2nd difference (Hz) |")
    print("| --- | ---: | ---: | ---: | ---: |")
    m = smoothness([r["f"] for r in rows])
    print(f"| real | {m[0]:.3f} | {m[1]:.3f} | {m[2]:.3f} | {m[3]:.1f} |")
    sm = [smoothness([r["synf"][k] for r in rows]) for k in range(a.replicates)]
    print(f"| synthetic | {fmt_range([x[0] for x in sm])} | {fmt_range([x[1] for x in sm])} "
          f"| {fmt_range([x[2] for x in sm])} | {fmt_range([x[3] for x in sm])} |")

    reps = a.replicates
    main_res = table(f"Primary: all {a.split} whistles", [("all", rows)], reps)["all"]

    lofo = table("Leave one session out", [(f"without {s}", [r for r in rows if r["session"] != s]) for s in kept_sessions], reps)
    lofo_ok = all(v == ("beats all", "beats all") for v in lofo.values())
    n_ok = sum(v == ("beats all", "beats all") for v in lofo.values())
    print(f"\nleave-one-session-out: {n_ok} of {len(lofo)} folds beat all replicates on both scores; "
          f"coverage beats all in {sum(v[0] == 'beats all' for v in lofo.values())}, "
          f"entropy beats all in {sum(v[1] == 'beats all' for v in lofo.values())}; wrong side on coverage in "
          f"{sum(v[0] == 'wrong side' for v in lofo.values())}, on entropy in {sum(v[1] == 'wrong side' for v in lofo.values())}")

    print("\nDiagnostic, exploratory (decides nothing): share of parts in each tercile bin, real vs null range")
    print("| Bin | Real | Null range |")
    print("| --- | ---: | --- |")
    for name, pos in (("duration", 1), ("span", 2)):
        for b in range(3):
            real_share = np.mean([t[pos] == b for r in rows for t in r["real"]])
            null_share = [np.mean([t[pos] == b for r in rows for t in r["syn"][k]]) for k in range(reps)]
            print(f"| {name} bin {b} | {real_share:.3f} | {fmt_range(null_share)} |")

    print("\nSecondary (decides nothing alone)")
    nsw = [r for r in rows if r["label"].startswith("NSW_")]
    sw = [r for r in rows if r["label"].startswith("SW_")]
    table("(a) non-signature whistles only (NSW_1 to NSW_3)", [("NSW", nsw)], reps)
    table("(b) signature whistles, pooled (reference)", [("SW pooled", sw)], reps)
    types, real_t, null_t = within_type_entropy(sw, reps)
    print("\n(b) signature whistles, entropy within each type")
    print("| Type | Whistles | Cond. entropy real (bits) | null range | |")
    print("| --- | ---: | ---: | --- | --- |")
    for ti, t in enumerate(types):
        print(f"| {t} | {sum(r['label'] == t for r in sw)} | {real_t[ti]:.3f} | {fmt_range(null_t[ti])} | "
              f"{verdict_cell(real_t[ti], list(null_t[ti]), False)} |")
    real_mean, null_mean = float(np.mean(real_t)), list(null_t.mean(0))
    print(f"| mean over {len(types)} types | {len(sw)} | {real_mean:.3f} | {fmt_range(null_mean)} | "
          f"{verdict_cell(real_mean, null_mean, False)} |")

    beats = main_res == ("beats all", "beats all")
    against = "inside" in main_res or "wrong side" in main_res
    verdict = "supported" if beats and lofo_ok else "refuted" if against else "inconclusive"
    print(f"\nruntime {time.time() - t0:.0f} s")
    print(f"coverage {main_res[0]}, entropy {main_res[1]}; every leave-one-session-out fold beats all: {lofo_ok}")
    print(f"plan verdict on {a.split}: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
