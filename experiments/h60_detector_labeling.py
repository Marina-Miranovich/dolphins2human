"""H60 bounded validation: clip-level contour classifier proxy + feasibility arithmetic.

Exploratory revision of commit 0e6e402 (held-out outcomes from the original run
were already observed before changing the threshold and verdict rules).

Changes from commit 0e6e402:
- Margin abstention threshold and SNR tercile cuts are fit strictly on training
  data (no held-out quantile leakage). The primary margin threshold maximizes
  training selective macro recall subject to training abstention <= 30%
  (breaking ties toward lower abstention), and a training-only quantile
  sensitivity grid is reported alongside it.
- Every held-out signature clip stays in the coverage/abstention denominator,
  including clips whose contour cannot be extracted (<4 frames or <1024 samples)
  and nearest-centroid ties.
- Nearest-centroid ties (top-2 RMSE within ``TIE_ATOL``) explicitly abstain
  instead of silently picking the alphabetically first class. Exact threshold
  ties (``margin == threshold > TIE_ATOL``) are kept and counted explicitly.
- Missing training classes, insufficient trained classes (<2), missing held-out
  classes, and present held-out classes with zero kept predictions after
  abstention are tracked explicitly (zero-kept present classes contribute 0.0 to
  selective macro recall rather than being skipped).
- Verdict evaluates the intended gate on held-out data: ``feasible`` only if all
  target classes are present in train and held-out, held-out abstention is at
  most 30% (coverage >= 70%), and post-abstention selective macro recall is at
  least 70%; otherwise ``inconclusive``.
- The previously reported 0.540 expert-f0 centroid score was never computed in
  this script and is withdrawn as unverified.

Usage (requires NumPy for WAV FFT contour extraction):
    python3 -I experiments/h60_detector_labeling.py "$D/S01/classification-unbalanced"
"""

from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import math
import statistics
import wave
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from typing import Callable, Mapping, Sequence

TYPES: tuple[str, ...] = (
    "SW_Dana",
    "SW_Luna",
    "SW_Nana",
    "SW_Neo",
    "SW_Nikita",
    "SW_Shy",
    "SW_Yosefa",
)
S01_LABELS_SHA256 = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
MIN_MACRO_RECALL = 0.70
MAX_ABSTENTION = 0.30
TRAIN_CENTROID_CAP = 300
TIE_ATOL = 1e-12
SENSITIVITY_ABSTENTIONS: tuple[float, ...] = (0.0, 0.15, 0.30, 0.50)


@dataclass(frozen=True)
class Example:
    label: str
    contour: tuple[float, ...] | None
    snr_db: float | None = None


@dataclass(frozen=True)
class ScoredExample:
    true_label: str
    pred_label: str | None
    margin: float | None
    is_unextractable: bool
    is_tie: bool
    snr_db: float | None = None


@dataclass(frozen=True)
class ThresholdFit:
    threshold: float
    max_abstention: float
    train_total: int
    train_kept: int
    train_abstained: int
    train_abstention: float
    train_macro_recall_kept: float | None
    train_unextractable: int
    train_centroid_ties: int
    train_margin_abstained: int
    train_threshold_ties: int
    feasible_on_train: bool


@dataclass(frozen=True)
class ClassMetrics:
    label: str
    total: int
    extractable: int
    kept: int
    abstained: int
    tp: int
    fp: int
    kept_recall: float | None
    overall_recall: float | None
    kept_precision: float | None


@dataclass(frozen=True)
class EvaluationReport:
    types: tuple[str, ...]
    threshold: float
    held_total: int
    held_extractable: int
    held_unextractable: int
    held_centroid_ties: int
    held_margin_abstained: int
    held_threshold_ties: int
    held_kept: int
    held_abstained: int
    coverage: float
    abstention: float
    kept_accuracy: float | None
    overall_accuracy: float | None
    macro_recall_kept: float | None
    macro_recall_overall: float | None
    present_held_types: tuple[str, ...]
    missing_train_types: tuple[str, ...]
    missing_held_types: tuple[str, ...]
    zero_kept_types: tuple[str, ...]
    per_class: dict[str, ClassMetrics]
    verdict: str
    failed_gates: tuple[str, ...]


@dataclass(frozen=True)
class StratumReport:
    name: str
    total: int
    kept: int
    abstention: float
    kept_accuracy: float | None
    overall_accuracy: float | None
    macro_recall_kept: float | None
    macro_recall_overall: float | None


def contour(path: str | Path) -> tuple[float, ...] | None:
    """Extract a 32-point 3-20 kHz peak-frequency contour in semitones above 1 kHz."""
    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError(
            "NumPy is required to extract peak-frequency contours from WAV files"
        ) from exc

    with wave.open(str(path), "rb") as w:
        n = w.getnframes()
        sr = w.getframerate()
        nch = w.getnchannels()
        sampwidth = w.getsampwidth()
        raw = w.readframes(n)

    if sampwidth != 2:
        raise ValueError(f"{path}: expected 16-bit PCM WAV, got {sampwidth * 8}-bit")
    x = np.frombuffer(raw, dtype=np.int16).astype(float)
    if nch > 1:
        x = x.reshape(-1, nch)[:, 0]

    win, hop = 1024, 512
    if len(x) < win:
        return None
    x = x / (np.abs(x).max() + 1e-9)
    starts = np.arange(0, len(x) - win + 1, hop)
    if len(starts) < 4:
        return None
    segs = np.lib.stride_tricks.sliding_window_view(x, win)[starts] * np.hanning(win)
    mag = np.abs(np.fft.rfft(segs, 4096, axis=1))
    freqs = np.fft.rfftfreq(4096, 1.0 / sr)
    band = (freqs >= 3000.0) & (freqs <= 20000.0)
    if not np.any(band):
        return None
    mag[:, ~band] = 0.0
    frames = freqs[mag.argmax(axis=1)]
    if len(frames) < 4:
        return None
    f = np.array(frames, dtype=float)
    # 3-frame median smooth
    f = np.array([np.median(f[max(0, i - 1) : i + 2]) for i in range(len(f))])
    idx = np.linspace(0, len(f) - 1, 32)
    # Absolute pitch retained: median-centering failed in 0e6e402 (macro recall 0.220).
    c = np.interp(idx, np.arange(len(f)), 12.0 * np.log2(np.maximum(f, 1.0) / 1000.0))
    return tuple(float(v) for v in c)


def parse_snr(raw: str | None) -> float | None:
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    try:
        val = float(text)
    except ValueError:
        return None
    return val if math.isfinite(val) else None


def rmse(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError(f"contour length mismatch: {len(a)} vs {len(b)}")
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / len(a))


def fit_centroids(
    train_examples: Sequence[Example],
    types: Sequence[str] = TYPES,
    max_per_type: int | None = TRAIN_CENTROID_CAP,
) -> tuple[dict[str, tuple[float, ...]], tuple[str, ...], dict[str, int]]:
    """Fit per-class elementwise median centroids from training examples only."""
    centroids: dict[str, tuple[float, ...]] = {}
    missing_train: list[str] = []
    train_used: dict[str, int] = {}

    for t in types:
        rs = [ex for ex in train_examples if ex.label == t]
        if max_per_type is not None and max_per_type > 0 and len(rs) > max_per_type:
            stride = max(1, len(rs) // max_per_type)
            selected = rs[::stride][:max_per_type]
        else:
            selected = rs
        cs = [ex.contour for ex in selected if ex.contour is not None]
        train_used[t] = len(cs)
        if not cs:
            missing_train.append(t)
            continue
        dim = len(cs[0])
        if dim == 0 or any(len(c) != dim for c in cs):
            raise ValueError(f"inconsistent contour lengths for class {t}")
        centroids[t] = tuple(
            float(statistics.median(c[j] for c in cs)) for j in range(dim)
        )

    return centroids, tuple(missing_train), train_used


def classify_example(
    ex: Example,
    centroids: Mapping[str, Sequence[float]],
    types: Sequence[str] = TYPES,
    tie_atol: float = TIE_ATOL,
) -> ScoredExample:
    """Classify one example by nearest centroid; explicitly flag unextractable and ties."""
    if ex.contour is None:
        return ScoredExample(
            true_label=ex.label,
            pred_label=None,
            margin=None,
            is_unextractable=True,
            is_tie=False,
            snr_db=ex.snr_db,
        )

    dists = [(rmse(ex.contour, centroids[t]), t) for t in types if t in centroids]
    if len(dists) < 2:
        return ScoredExample(
            true_label=ex.label,
            pred_label=None,
            margin=None,
            is_unextractable=False,
            is_tie=True,
            snr_db=ex.snr_db,
        )

    dists.sort(key=lambda item: (item[0], item[1]))
    best_dist, best_label = dists[0]
    second_dist, _ = dists[1]
    margin = second_dist - best_dist
    if margin <= tie_atol:
        return ScoredExample(
            true_label=ex.label,
            pred_label=None,
            margin=0.0,
            is_unextractable=False,
            is_tie=True,
            snr_db=ex.snr_db,
        )

    return ScoredExample(
        true_label=ex.label,
        pred_label=best_label,
        margin=margin,
        is_unextractable=False,
        is_tie=False,
        snr_db=ex.snr_db,
    )


def is_kept(item: ScoredExample, threshold: float, tie_atol: float = TIE_ATOL) -> bool:
    """Return True iff the example emits a non-tied prediction meeting the margin threshold."""
    if item.is_unextractable or item.is_tie or item.margin is None:
        return False
    if math.isinf(threshold) and threshold > 0:
        return False
    if item.margin <= tie_atol:
        return False
    return item.margin >= threshold


def _summarize_train_threshold(
    train_scored: Sequence[ScoredExample],
    threshold: float,
    max_abstention: float,
    types: Sequence[str],
    tie_atol: float,
) -> ThresholdFit:
    n_total = len(train_scored)
    if n_total == 0:
        return ThresholdFit(
            threshold=math.inf,
            max_abstention=max_abstention,
            train_total=0,
            train_kept=0,
            train_abstained=0,
            train_abstention=1.0,
            train_macro_recall_kept=None,
            train_unextractable=0,
            train_centroid_ties=0,
            train_margin_abstained=0,
            train_threshold_ties=0,
            feasible_on_train=False,
        )

    rep = evaluate_predictions(
        train_scored,
        threshold=threshold,
        types=types,
        max_abstention=max_abstention,
        tie_atol=tie_atol,
    )
    return ThresholdFit(
        threshold=threshold,
        max_abstention=max_abstention,
        train_total=rep.held_total,
        train_kept=rep.held_kept,
        train_abstained=rep.held_abstained,
        train_abstention=rep.abstention,
        train_macro_recall_kept=rep.macro_recall_kept,
        train_unextractable=rep.held_unextractable,
        train_centroid_ties=rep.held_centroid_ties,
        train_margin_abstained=rep.held_margin_abstained,
        train_threshold_ties=rep.held_threshold_ties,
        feasible_on_train=(rep.abstention <= max_abstention + 1e-12),
    )


def fit_quantile_threshold(
    train_scored: Sequence[ScoredExample],
    max_abstention: float = MAX_ABSTENTION,
    types: Sequence[str] = TYPES,
    tie_atol: float = TIE_ATOL,
) -> ThresholdFit:
    """Fix the highest training margin threshold with training abstention <= max_abstention."""
    if not (0.0 <= max_abstention < 1.0):
        raise ValueError(f"max_abstention must be in [0, 1), got {max_abstention}")

    n_total = len(train_scored)
    if n_total == 0:
        return _summarize_train_threshold(train_scored, math.inf, max_abstention, types, tie_atol)

    pos_margins = sorted(
        item.margin
        for item in train_scored
        if not item.is_unextractable
        and not item.is_tie
        and item.margin is not None
        and item.margin > tie_atol
    )
    mandatory = n_total - len(pos_margins)
    max_abstain_n = math.floor(max_abstention * n_total + 1e-12)

    if not pos_margins:
        threshold = math.inf
    elif mandatory >= max_abstain_n:
        threshold = 0.0
    else:
        budget = max_abstain_n - mandatory
        if budget >= len(pos_margins):
            threshold = math.inf
        else:
            threshold = pos_margins[budget]
            assert bisect.bisect_left(pos_margins, threshold) <= budget

    return _summarize_train_threshold(train_scored, threshold, max_abstention, types, tie_atol)


def fit_margin_threshold(
    train_scored: Sequence[ScoredExample],
    max_abstention: float = MAX_ABSTENTION,
    types: Sequence[str] = TYPES,
    tie_atol: float = TIE_ATOL,
) -> ThresholdFit:
    """Select the frozen margin threshold using training data only.

    Among candidate thresholds achieving training abstention <= ``max_abstention``
    under the keep rule ``margin >= threshold`` (with unextractable clips and
    nearest-centroid ties always abstained), selects the threshold maximizing
    training selective macro recall across present training classes, breaking
    ties toward the smallest threshold (lowest abstention).
    """
    if not (0.0 <= max_abstention < 1.0):
        raise ValueError(f"max_abstention must be in [0, 1), got {max_abstention}")

    n_total = len(train_scored)
    if n_total == 0:
        return _summarize_train_threshold(train_scored, math.inf, max_abstention, types, tie_atol)

    type_tuple = tuple(types)
    type_set = set(type_tuple)
    for item in train_scored:
        if item.true_label not in type_set:
            raise ValueError(f"unexpected training label {item.true_label!r}")

    present_train = tuple(
        t for t in type_tuple if any(item.true_label == t for item in train_scored)
    )
    pos_items = [
        item
        for item in train_scored
        if not item.is_unextractable
        and not item.is_tie
        and item.margin is not None
        and item.margin > tie_atol
    ]
    if not pos_items:
        return _summarize_train_threshold(train_scored, math.inf, max_abstention, type_tuple, tie_atol)

    mandatory = n_total - len(pos_items)
    max_abstain_n = math.floor(max_abstention * n_total + 1e-12)
    if mandatory > max_abstain_n:
        # Even at threshold=0.0, mandatory unextractable/tie abstentions exceed cap.
        return _summarize_train_threshold(train_scored, 0.0, max_abstention, type_tuple, tie_atol)

    kept_by_class = {t: 0 for t in present_train}
    tp_by_class = {t: 0 for t in present_train}
    for item in pos_items:
        kept_by_class[item.true_label] += 1
        if item.pred_label == item.true_label:
            tp_by_class[item.true_label] += 1

    def current_macro_recall() -> float:
        return sum(
            (tp_by_class[t] / kept_by_class[t]) if kept_by_class[t] > 0 else 0.0
            for t in present_train
        ) / len(present_train)

    # Candidate 0.0 keeps all non-tied positive-margin items.
    best_threshold = 0.0
    best_recall = current_macro_recall()

    pos_items.sort(key=lambda item: item.margin if item.margin is not None else 0.0)
    abstained_n = mandatory
    groups = [
        (margin, list(grp))
        for margin, grp in groupby(pos_items, key=lambda item: item.margin)
    ]
    # Sweeping ascending distinct margins: after removing group i-1, all remaining
    # items satisfy margin >= groups[i][0].
    for idx in range(len(groups) - 1):
        _, drop_group = groups[idx]
        for item in drop_group:
            kept_by_class[item.true_label] -= 1
            if item.pred_label == item.true_label:
                tp_by_class[item.true_label] -= 1
            abstained_n += 1
        if abstained_n > max_abstain_n:
            break
        cand_threshold = groups[idx + 1][0]
        assert cand_threshold is not None
        cand_recall = current_macro_recall()
        if cand_recall > best_recall + 1e-12:
            best_recall = cand_recall
            best_threshold = float(cand_threshold)

    return _summarize_train_threshold(
        train_scored, best_threshold, max_abstention, type_tuple, tie_atol
    )


def evaluate_predictions(
    held_scored: Sequence[ScoredExample],
    threshold: float,
    types: Sequence[str] = TYPES,
    missing_train_types: Sequence[str] = (),
    max_abstention: float = MAX_ABSTENTION,
    min_macro_recall: float = MIN_MACRO_RECALL,
    tie_atol: float = TIE_ATOL,
) -> EvaluationReport:
    """Evaluate held-out predictions at a frozen margin threshold.

    Every held-out example remains in the coverage/abstention denominator.
    Missing classes in train or held-out are reported explicitly and prevent a
    ``feasible`` verdict. Present held-out classes with zero kept predictions
    after abstention contribute 0.0 to selective macro recall rather than being
    dropped.
    """
    type_tuple = tuple(types)
    type_set = set(type_tuple)
    missing_train_tuple = tuple(t for t in type_tuple if t in set(missing_train_types))

    for item in held_scored:
        if item.true_label not in type_set:
            raise ValueError(f"unexpected held-out label {item.true_label!r}")

    held_total = len(held_scored)
    held_unext = sum(1 for item in held_scored if item.is_unextractable)
    held_extractable = held_total - held_unext
    held_ties = sum(
        1 for item in held_scored if not item.is_unextractable and item.is_tie
    )
    kept_flags = [is_kept(item, threshold, tie_atol) for item in held_scored]
    held_kept = sum(kept_flags)
    held_abstained = held_total - held_kept
    held_margin_abstained = held_abstained - held_unext - held_ties
    held_thr_ties = sum(
        1
        for item, kept in zip(held_scored, kept_flags)
        if kept and item.margin is not None and item.margin == threshold
    )

    coverage = (held_kept / held_total) if held_total > 0 else 0.0
    abstention = (held_abstained / held_total) if held_total > 0 else 1.0

    correct_kept = sum(
        1
        for item, kept in zip(held_scored, kept_flags)
        if kept and item.pred_label == item.true_label
    )
    kept_accuracy = (correct_kept / held_kept) if held_kept > 0 else None
    overall_accuracy = (correct_kept / held_total) if held_total > 0 else None

    per_class: dict[str, ClassMetrics] = {}
    present_held: list[str] = []
    missing_held: list[str] = []
    zero_kept: list[str] = []

    for t in type_tuple:
        total_t = sum(1 for item in held_scored if item.true_label == t)
        ext_t = sum(
            1
            for item in held_scored
            if item.true_label == t and not item.is_unextractable
        )
        kept_t = sum(
            1
            for item, kept in zip(held_scored, kept_flags)
            if kept and item.true_label == t
        )
        tp_t = sum(
            1
            for item, kept in zip(held_scored, kept_flags)
            if kept and item.true_label == t and item.pred_label == t
        )
        fp_t = sum(
            1
            for item, kept in zip(held_scored, kept_flags)
            if kept and item.true_label != t and item.pred_label == t
        )
        if total_t == 0:
            missing_held.append(t)
            kept_rec = None
            overall_rec = None
        else:
            present_held.append(t)
            if kept_t == 0:
                zero_kept.append(t)
                kept_rec = 0.0
            else:
                kept_rec = tp_t / kept_t
            overall_rec = tp_t / total_t
        kept_prec = (tp_t / (tp_t + fp_t)) if (tp_t + fp_t) > 0 else None
        per_class[t] = ClassMetrics(
            label=t,
            total=total_t,
            extractable=ext_t,
            kept=kept_t,
            abstained=total_t - kept_t,
            tp=tp_t,
            fp=fp_t,
            kept_recall=kept_rec,
            overall_recall=overall_rec,
            kept_precision=kept_prec,
        )

    if present_held:
        macro_recall_kept = (
            sum(per_class[t].kept_recall or 0.0 for t in present_held)
            / len(present_held)
        )
        macro_recall_overall = (
            sum(per_class[t].overall_recall or 0.0 for t in present_held)
            / len(present_held)
        )
    else:
        macro_recall_kept = None
        macro_recall_overall = None

    failed_gates: list[str] = []
    if held_total == 0:
        failed_gates.append("no_held_examples")
    if missing_train_tuple:
        failed_gates.append("missing_train_classes")
    if len(type_tuple) - len(missing_train_tuple) < 2:
        failed_gates.append("insufficient_trained_classes")
    if missing_held:
        failed_gates.append("missing_held_classes")
    if abstention > max_abstention + 1e-12:
        failed_gates.append("abstention_above_cap")
    if macro_recall_kept is None or macro_recall_kept < min_macro_recall - 1e-12:
        failed_gates.append("macro_recall_below_target")

    verdict = "feasible" if not failed_gates else "inconclusive"
    return EvaluationReport(
        types=type_tuple,
        threshold=threshold,
        held_total=held_total,
        held_extractable=held_extractable,
        held_unextractable=held_unext,
        held_centroid_ties=held_ties,
        held_margin_abstained=held_margin_abstained,
        held_threshold_ties=held_thr_ties,
        held_kept=held_kept,
        held_abstained=held_abstained,
        coverage=coverage,
        abstention=abstention,
        kept_accuracy=kept_accuracy,
        overall_accuracy=overall_accuracy,
        macro_recall_kept=macro_recall_kept,
        macro_recall_overall=macro_recall_overall,
        present_held_types=tuple(present_held),
        missing_train_types=missing_train_tuple,
        missing_held_types=tuple(missing_held),
        zero_kept_types=tuple(zero_kept),
        per_class=per_class,
        verdict=verdict,
        failed_gates=tuple(failed_gates),
    )


def linear_quantile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated quantile matching NumPy's default method='linear'."""
    if not values:
        raise ValueError("cannot compute quantile of empty sequence")
    if not (0.0 <= q <= 1.0):
        raise ValueError(f"quantile q must be in [0, 1], got {q}")
    s = sorted(values)
    if len(s) == 1:
        return float(s[0])
    pos = q * (len(s) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    frac = pos - lo
    return float(s[lo] + frac * (s[hi] - s[lo]))


def fit_snr_terciles(train_examples: Sequence[Example]) -> tuple[float, float] | None:
    """Fit SNR tercile cuts strictly on finite training SNR values."""
    snrs = [
        ex.snr_db
        for ex in train_examples
        if ex.snr_db is not None and math.isfinite(ex.snr_db)
    ]
    if len(snrs) < 3:
        return None
    return (linear_quantile(snrs, 1.0 / 3.0), linear_quantile(snrs, 2.0 / 3.0))


def evaluate_snr_strata(
    held_scored: Sequence[ScoredExample],
    cuts: tuple[float, float] | None,
    threshold: float,
    types: Sequence[str] = TYPES,
    tie_atol: float = TIE_ATOL,
) -> tuple[list[StratumReport], int]:
    """Evaluate held-out performance in training-defined SNR terciles."""
    valid = [
        item
        for item in held_scored
        if item.snr_db is not None and math.isfinite(item.snr_db)
    ]
    missing_snr = len(held_scored) - len(valid)
    if cuts is None or not valid:
        return [], missing_snr

    lo, hi = cuts
    buckets = [
        (
            "low SNR",
            [item for item in valid if item.snr_db is not None and item.snr_db <= lo],
        ),
        (
            "mid SNR",
            [
                item
                for item in valid
                if item.snr_db is not None and lo < item.snr_db <= hi
            ],
        ),
        (
            "high SNR",
            [item for item in valid if item.snr_db is not None and item.snr_db > hi],
        ),
    ]
    reports: list[StratumReport] = []
    for name, sub in buckets:
        rep = evaluate_predictions(sub, threshold=threshold, types=types, tie_atol=tie_atol)
        reports.append(
            StratumReport(
                name=name,
                total=rep.held_total,
                kept=rep.held_kept,
                abstention=rep.abstention,
                kept_accuracy=rep.kept_accuracy,
                overall_accuracy=rep.overall_accuracy,
                macro_recall_kept=rep.macro_recall_kept,
                macro_recall_overall=rep.macro_recall_overall,
            )
        )
    return reports, missing_snr


def feasibility_scenarios(
    claimed_whistles: int = 180_000,
    signature_share: float = 0.91,
    recalls: Sequence[float] = (0.8, 0.9),
    usable_shares: Sequence[float] = (0.5, 0.7),
) -> list[tuple[float, float, float]]:
    return [
        (r, u, claimed_whistles * r * u * signature_share)
        for r in recalls
        for u in usable_shares
    ]


def audit_sample_size(p: float = 0.9, half_width: float = 0.03, z: float = 1.96) -> int:
    return math.ceil((z**2) * p * (1.0 - p) / (half_width**2))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def run_experiment(
    root: str | Path,
    types: Sequence[str] = TYPES,
    contour_fn: Callable[[Path], tuple[float, ...] | None] = contour,
    max_per_type: int = TRAIN_CENTROID_CAP,
    max_abstention: float = MAX_ABSTENTION,
    min_macro_recall: float = MIN_MACRO_RECALL,
    tie_atol: float = TIE_ATOL,
) -> tuple[EvaluationReport, ThresholdFit, list[str]]:
    """Run the H60 bounded contour proxy from a directory containing labels.csv."""
    root_path = Path(root)
    labels_path = root_path / "labels.csv"
    digest = sha256_file(labels_path)
    with labels_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    type_set = set(types)
    train_rows = [r for r in rows if r["split"] == "train" and r["label_name"] in type_set]
    held_rows = [
        r
        for r in rows
        if r["split"] in ("validation", "test") and r["label_name"] in type_set
    ]

    train_examples = [
        Example(
            label=r["label_name"],
            contour=contour_fn(root_path / r["file"]),
            snr_db=parse_snr(r.get("snr_db")),
        )
        for r in train_rows
    ]
    held_examples = [
        Example(
            label=r["label_name"],
            contour=contour_fn(root_path / r["file"]),
            snr_db=parse_snr(r.get("snr_db")),
        )
        for r in held_rows
    ]

    centroids, missing_train, train_used = fit_centroids(
        train_examples, types=types, max_per_type=max_per_type
    )
    train_scored = [
        classify_example(ex, centroids, types=types, tie_atol=tie_atol)
        for ex in train_examples
    ]
    held_scored = [
        classify_example(ex, centroids, types=types, tie_atol=tie_atol)
        for ex in held_examples
    ]

    primary_fit = fit_margin_threshold(
        train_scored, max_abstention=max_abstention, types=types, tie_atol=tie_atol
    )
    full_report = evaluate_predictions(
        held_scored,
        threshold=0.0,
        types=types,
        missing_train_types=missing_train,
        max_abstention=max_abstention,
        min_macro_recall=min_macro_recall,
        tie_atol=tie_atol,
    )
    primary_report = evaluate_predictions(
        held_scored,
        threshold=primary_fit.threshold,
        types=types,
        missing_train_types=missing_train,
        max_abstention=max_abstention,
        min_macro_recall=min_macro_recall,
        tie_atol=tie_atol,
    )

    lines: list[str] = []
    match_note = (
        "matches S01 rev 1026daf811"
        if digest == S01_LABELS_SHA256
        else "differs from S01 rev 1026daf811"
    )
    lines.append(f"labels.csv sha256: {digest} ({match_note})")
    lines.append(
        f"train signature {len(train_examples)} held-out signature {len(held_examples)}"
    )
    for t in types:
        status = (
            "MISSING" if t in missing_train else f"train centroid clips {train_used[t]}"
        )
        lines.append(f"{t}: {status}")

    lines.append(
        "full-set (no margin cutoff, ties/unextractable abstained): "
        f"total={full_report.held_total} kept={full_report.held_kept} "
        f"unextractable={full_report.held_unextractable} "
        f"centroid_ties={full_report.held_centroid_ties} "
        f"coverage={full_report.coverage:.3f} "
        f"kept_acc={_fmt(full_report.kept_accuracy)} "
        f"overall_acc={_fmt(full_report.overall_accuracy)} "
        f"macro_recall_kept={_fmt(full_report.macro_recall_kept)} "
        f"macro_recall_overall={_fmt(full_report.macro_recall_overall)}"
    )

    lines.append(
        f"train-fit margin threshold (max train macro recall, abstention <= {max_abstention:.2f}): "
        f"thr={primary_fit.threshold:.4f} train_kept={primary_fit.train_kept}/{primary_fit.train_total} "
        f"train_abstention={primary_fit.train_abstention:.3f} "
        f"train_macro_recall_kept={_fmt(primary_fit.train_macro_recall_kept)} "
        f"(unextractable={primary_fit.train_unextractable}, "
        f"centroid_ties={primary_fit.train_centroid_ties}, "
        f"margin_abstained={primary_fit.train_margin_abstained}, "
        f"threshold_ties={primary_fit.train_threshold_ties})"
    )
    lines.append(
        "held-out at train-fit margin: "
        f"kept={primary_report.held_kept}/{primary_report.held_total} "
        f"coverage={primary_report.coverage:.3f} abstention={primary_report.abstention:.3f} "
        f"(unextractable={primary_report.held_unextractable}, "
        f"centroid_ties={primary_report.held_centroid_ties}, "
        f"margin_abstained={primary_report.held_margin_abstained}, "
        f"threshold_ties={primary_report.held_threshold_ties}) "
        f"kept_acc={_fmt(primary_report.kept_accuracy)} "
        f"overall_acc={_fmt(primary_report.overall_accuracy)} "
        f"macro_recall_kept={_fmt(primary_report.macro_recall_kept)} "
        f"macro_recall_overall={_fmt(primary_report.macro_recall_overall)}"
    )
    for t in types:
        m = primary_report.per_class[t]
        lines.append(
            f"  {t}: total={m.total} kept={m.kept} abstained={m.abstained} "
            f"kept_recall={_fmt(m.kept_recall)} overall_recall={_fmt(m.overall_recall)} "
            f"kept_precision={_fmt(m.kept_precision)}"
        )
    if primary_report.missing_train_types:
        lines.append(f"missing train classes: {', '.join(primary_report.missing_train_types)}")
    if primary_report.missing_held_types:
        lines.append(f"missing held-out classes: {', '.join(primary_report.missing_held_types)}")
    if primary_report.zero_kept_types:
        lines.append(
            "present held-out classes with zero kept predictions (recall=0.0): "
            f"{', '.join(primary_report.zero_kept_types)}"
        )

    lines.append("\ntrain-fit quantile abstention sensitivity grid:")
    for target_abs in SENSITIVITY_ABSTENTIONS:
        fit = fit_quantile_threshold(
            train_scored, max_abstention=target_abs, types=types, tie_atol=tie_atol
        )
        rep = evaluate_predictions(
            held_scored,
            threshold=fit.threshold,
            types=types,
            missing_train_types=missing_train,
            max_abstention=target_abs,
            min_macro_recall=min_macro_recall,
            tie_atol=tie_atol,
        )
        lines.append(
            f"  target_train_abs={target_abs:.2f} thr={fit.threshold:.4f} "
            f"held_kept={rep.held_kept}/{rep.held_total} held_abs={rep.abstention:.3f} "
            f"kept_acc={_fmt(rep.kept_accuracy)} "
            f"macro_recall_kept={_fmt(rep.macro_recall_kept)} "
            f"macro_recall_overall={_fmt(rep.macro_recall_overall)}"
        )

    snr_cuts = fit_snr_terciles(train_examples)
    strata, missing_snr = evaluate_snr_strata(
        held_scored, snr_cuts, primary_fit.threshold, types=types, tie_atol=tie_atol
    )
    lines.append("\nSNR strata (tercile cuts fit on train only):")
    if snr_cuts is not None:
        lines.append(
            f"  train SNR terciles: lo={snr_cuts[0]:.3f} hi={snr_cuts[1]:.3f} "
            f"(held missing_snr={missing_snr})"
        )
        for s in strata:
            lines.append(
                f"  {s.name}: total={s.total} kept={s.kept} abstention={s.abstention:.3f} "
                f"kept_acc={_fmt(s.kept_accuracy)} overall_acc={_fmt(s.overall_accuracy)} "
                f"macro_recall_kept={_fmt(s.macro_recall_kept)}"
            )
    else:
        lines.append(f"  insufficient valid training SNR values (held missing_snr={missing_snr})")

    lines.append("\nfeasibility scenarios (114.3 h, claimed ~180k whistles):")
    for rec, usable, events in feasibility_scenarios():
        lines.append(
            f"  recall {rec} usable-after-confidence {usable}: signature events ~{events:,.0f}"
        )
    lines.append(
        f"audit n for +-3pp at p=0.9: {audit_sample_size(0.9, 0.03)} "
        f"+-2pp: {audit_sample_size(0.9, 0.02)}"
    )
    gate_note = (
        "all gates passed"
        if not primary_report.failed_gates
        else f"failed gates: {', '.join(primary_report.failed_gates)}"
    )
    lines.append(
        f"exploratory verdict (macro recall >= {min_macro_recall:.2f} with abstention <= {max_abstention:.2f}): "
        f"{primary_report.verdict} ({gate_note})"
    )
    return primary_report, primary_fit, lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="H60 exploratory clip-level contour proxy and feasibility arithmetic."
    )
    parser.add_argument(
        "root",
        type=Path,
        help="Path to OpenWhistle unbalanced export directory containing labels.csv and WAV clips.",
    )
    args = parser.parse_args(argv)
    _, _, lines = run_experiment(args.root)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
