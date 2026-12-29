#!/usr/bin/env python3
"""H65 pilot: frozen Wav2Vec2 backbone + logistic head (train only),
held-out expert clips; sliding window on one pretraining shard slice.

Exploratory revision of commit 37b416d (held-out outcomes from the original run
were already observed before fixing pooling, segment-boundary merging, caching,
safetensors enforcement, SNR cut leakage, and score terminology).

Key fixes over commit 37b416d:
- Computes exact encoder output frame lengths via
  ``model._get_feat_extract_output_lengths`` instead of ``mask.sum(1) // 960``,
  preventing padded tail frames from contaminating mean-pooled embeddings and
  rejecting inputs shorter than the convolutional receptive field.
- Preserves per-window ``segment_id`` and within-segment ``window_idx`` so
  sliding-window detections NEVER merge across audio segment boundaries.
- Enforces safetensors-only model loading (``use_safetensors=True``,
  ``local_files_only=True``, ``trust_remote_code=False``), validates
  safetensors binary headers and index paths, and forbids pickle/legacy
  weight files (``.pt``, ``.pth``, ``.bin``, ``.pkl``, ``.pickle``, ``.ckpt``,
  ``.joblib``, ``.dill``, ``.h5``, ``.msgpack``).
- Inspects ``.npz`` caches in pure Python before loading (never unpickling,
  forbidding object dtype / pickle payloads and ``allow_pickle=False``), keys
  caches by schema version, pooling method, model fingerprint, and input
  fingerprint, and automatically invalidates (unlinks) unsafe or stale caches.
- Fits SNR tercile cuts strictly on the training split (no held-out leakage),
  reports 10-class all-clip metrics, 7-class ``SW_*`` signature-only clip-proxy
  metrics, selective/overall macro recall under abstention, and an independent
  plain-loop recount.
- Separates score terminology clearly: H65's 10-class clip macro-recall rule
  (>= 0.85), H60's 7-class ``SW_*`` clip-proxy target (macro recall >= 0.70,
  abstention <= 30%), and H60's untested full continuous gold gate (>= 2 h
  manually annotated continuous audio, event recall >= 0.90, overlap >= 0.80,
  precision >= 0.90, matched signature type accuracy >= 0.85, onset MAE <= 50 ms).

Inputs outside repo via env vars or CLI flags:
    H65_MODEL (--model), H65_CLIPS (--clips), H65_SHARD (--shard),
    H65_DET (--det, optional), H65_CACHE (--cache).
"""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import math
import os
import re
import struct
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

SR = 44100
WIN_SAMPLES = SR
HOP_SAMPLES = SR // 4
MAX_MERGE_HOP_GAP = 4  # 4 hops * 0.25 s = 1.0 s window-start spacing within one segment
TARGET_SLICE_SECONDS = 900.0
EXTRAP_CORPUS_HOURS = 114.3

S01_LABELS_SHA256 = "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
H65_PLAN_MACRO_RECALL_TARGET = 0.85
H60_CLIP_PROXY_MACRO_RECALL_TARGET = 0.70
H60_CLIP_PROXY_MAX_ABSTENTION = 0.30
H60_GOLD_SIGNATURE_ACCURACY_TARGET = 0.85

CACHE_SCHEMA_VERSION = 2
POOLING_METHOD = "model._get_feat_extract_output_lengths"
ABSTENTION_THRESHOLDS: tuple[float, ...] = (0.5, 0.7, 0.9)

FORBIDDEN_WEIGHT_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".pt",
        ".pth",
        ".pkl",
        ".pickle",
        ".ckpt",
        ".joblib",
        ".dill",
        ".bin",
        ".h5",
        ".msgpack",
    }
)
FORBIDDEN_CACHE_EXTENSIONS: frozenset[str] = frozenset(
    {".pkl", ".pickle", ".pt", ".pth", ".joblib", ".dill"}
)
_SAFE_NPY_DTYPE_RE = re.compile(r"^[<>|=]?[biuf]\d+$")
_MAX_SAFETENSORS_HEADER_BYTES = 100_000_000


class UnsafeWeightError(ValueError):
    """Raised when a model directory or weight file violates safetensors-only policy."""


class UnsafeCacheError(ValueError):
    """Raised when a cache path or write payload violates no-pickle cache policy."""


@dataclass(frozen=True)
class CacheCheckResult:
    state: str  # "valid", "missing", "stale", "unsafe"
    reason: str
    valid: bool
    invalidated: bool = False
    meta: dict[str, Any] | None = None
    shapes: dict[str, tuple[int, ...]] | None = None


@dataclass(frozen=True)
class WindowSpec:
    segment_id: int
    window_idx: int
    start_sample: int
    end_sample: int


@dataclass(frozen=True)
class MergedDetection:
    segment_id: int
    start_window_idx: int
    end_window_idx: int
    window_count: int
    max_confidence: float


@dataclass(frozen=True)
class ClassScore:
    label: str
    support: int
    tp: int
    fp: int
    fn: int
    recall: float | None
    precision: float | None
    f1: float | None


@dataclass(frozen=True)
class ClassificationSummary:
    n: int
    accuracy: float | None
    macro_recall: float | None
    macro_f1: float | None
    classes: tuple[str, ...]
    present_classes: tuple[str, ...]
    missing_classes: tuple[str, ...]
    per_class: tuple[ClassScore, ...]
    confusion: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class SignatureProxySummary:
    n: int
    accuracy: float | None
    macro_recall: float | None
    macro_f1: float | None
    signature_classes: tuple[str, ...]
    present_signature_classes: tuple[str, ...]
    missing_signature_classes: tuple[str, ...]
    sw_predicted_as_nsw: int
    per_class: tuple[ClassScore, ...]


@dataclass(frozen=True)
class AbstentionSummary:
    threshold: float
    total_n: int
    kept_n: int
    abstained_n: int
    keep_rate: float
    abstain_rate: float
    acc_kept: float | None
    macro_recall_kept: float | None
    macro_recall_overall: float | None


@dataclass(frozen=True)
class SnrBandSummary:
    name: str
    n: int
    accuracy: float | None
    macro_recall: float | None


# ---------------------------------------------------------------------------
# Hashing and safetensors-only model validation (pure stdlib)
# ---------------------------------------------------------------------------


def sha256_file(path: Path | str, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _is_within_directory(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def validate_safetensors_file(path: Path | str) -> dict[str, Any]:
    """Validate that ``path`` is a real safetensors binary file (not pickle/ZIP)."""
    p = Path(path)
    if p.suffix.lower() != ".safetensors":
        raise UnsafeWeightError(f"Non-safetensors weight file forbidden: {p.name}")
    if not p.is_file():
        raise UnsafeWeightError(f"Safetensors weight file missing or not a file: {p}")

    size = p.stat().st_size
    if size < 10:
        raise UnsafeWeightError(f"Safetensors file too small ({size} bytes): {p.name}")

    with p.open("rb") as fh:
        prefix = fh.read(8)
        if len(prefix) != 8:
            raise UnsafeWeightError(f"Failed to read safetensors header length: {p.name}")
        if prefix[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
            raise UnsafeWeightError(
                f"ZIP/PyTorch archive disguised as safetensors forbidden: {p.name}"
            )
        if prefix[0] == 0x80 and prefix[1] in (2, 3, 4, 5):
            raise UnsafeWeightError(
                f"Pickle stream disguised as safetensors forbidden: {p.name}"
            )
        (header_len,) = struct.unpack("<Q", prefix)
        if header_len < 2 or header_len > _MAX_SAFETENSORS_HEADER_BYTES or header_len > size - 8:
            raise UnsafeWeightError(
                f"Invalid safetensors header length {header_len} (file size {size}): {p.name}"
            )
        header_bytes = fh.read(header_len)

    try:
        header = json.loads(header_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UnsafeWeightError(f"Invalid safetensors JSON header in {p.name}: {exc}") from exc

    if not isinstance(header, dict):
        raise UnsafeWeightError(f"Safetensors header must be a JSON object: {p.name}")

    data_region_len = size - 8 - header_len
    tensor_count = 0
    for key, info in header.items():
        if key == "__metadata__":
            if not isinstance(info, dict):
                raise UnsafeWeightError(f"Invalid __metadata__ in {p.name}")
            continue
        if not isinstance(info, dict):
            raise UnsafeWeightError(f"Invalid tensor metadata for {key!r} in {p.name}")
        dtype = info.get("dtype")
        shape = info.get("shape")
        offsets = info.get("data_offsets")
        if not isinstance(dtype, str) or not dtype:
            raise UnsafeWeightError(f"Invalid dtype for tensor {key!r} in {p.name}")
        if not isinstance(shape, list) or not all(isinstance(d, int) and d >= 0 for d in shape):
            raise UnsafeWeightError(f"Invalid shape for tensor {key!r} in {p.name}")
        if (
            not isinstance(offsets, list)
            or len(offsets) != 2
            or not all(isinstance(o, int) for o in offsets)
        ):
            raise UnsafeWeightError(f"Invalid data_offsets for tensor {key!r} in {p.name}")
        start, end = offsets
        if start < 0 or end < start or end > data_region_len:
            raise UnsafeWeightError(
                f"Out-of-bounds data_offsets {offsets} (data size {data_region_len}) "
                f"for tensor {key!r} in {p.name}"
            )
        tensor_count += 1

    if tensor_count < 1:
        raise UnsafeWeightError(f"Safetensors file contains no tensors: {p.name}")
    return header


def validate_safetensors_model_dir(model_dir: Path | str) -> tuple[Path, list[Path]]:
    """Validate that ``model_dir`` contains only safetensors weights and no pickle weights.

    Returns ``(config_path, verified_safetensors_paths)``.
    """
    root = Path(model_dir)
    if not root.exists():
        raise UnsafeWeightError(f"Model path does not exist: {root}")
    if not root.is_dir():
        raise UnsafeWeightError(
            f"Model path must be a local directory with safetensors weights, got file: {root}"
        )

    forbidden_found: list[str] = []
    for entry in sorted(root.rglob("*")):
        if entry.is_file() or entry.is_symlink():
            rel = entry.relative_to(root).as_posix()
            name_low = entry.name.lower()
            suffix_low = entry.suffix.lower()
            if (
                suffix_low in FORBIDDEN_WEIGHT_EXTENSIONS
                or name_low == "pytorch_model.bin.index.json"
            ):
                forbidden_found.append(rel)
    if forbidden_found:
        raise UnsafeWeightError(
            "Forbidden pickle or non-safetensors weight files present in model directory: "
            + ", ".join(forbidden_found)
        )

    config_path = root / "config.json"
    if not config_path.is_file() or not _is_within_directory(root, config_path):
        raise UnsafeWeightError(f"Model directory missing config.json: {root}")
    try:
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UnsafeWeightError(f"Invalid config.json in {root}: {exc}") from exc
    if not isinstance(cfg, dict):
        raise UnsafeWeightError(f"config.json must be a JSON object in {root}")

    index_path = root / "model.safetensors.index.json"
    weight_paths: list[Path] = []
    if index_path.is_file():
        if not _is_within_directory(root, index_path):
            raise UnsafeWeightError("model.safetensors.index.json escapes model directory")
        try:
            index_obj = json.loads(index_path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise UnsafeWeightError(f"Invalid model.safetensors.index.json: {exc}") from exc
        weight_map = index_obj.get("weight_map") if isinstance(index_obj, dict) else None
        if not isinstance(weight_map, dict) or not weight_map:
            raise UnsafeWeightError("model.safetensors.index.json missing non-empty weight_map")
        shard_names = sorted(set(weight_map.values()))
        for rel_name in shard_names:
            if not isinstance(rel_name, str) or not rel_name.lower().endswith(".safetensors"):
                raise UnsafeWeightError(
                    f"Non-safetensors entry in weight_map forbidden: {rel_name!r}"
                )
            shard_path = root / rel_name
            if not _is_within_directory(root, shard_path):
                raise UnsafeWeightError(f"Weight path escapes model directory: {rel_name!r}")
            validate_safetensors_file(shard_path)
            weight_paths.append(shard_path)
    else:
        single = root / "model.safetensors"
        if not single.is_file():
            raise UnsafeWeightError(
                f"Model directory must contain model.safetensors or model.safetensors.index.json: {root}"
            )
        if not _is_within_directory(root, single):
            raise UnsafeWeightError("model.safetensors escapes model directory")
        validate_safetensors_file(single)
        weight_paths.append(single)

    return config_path, weight_paths


def compute_model_fingerprint(model_dir: Path | str) -> str:
    """Compute a deterministic SHA-256 fingerprint of config.json and verified safetensors weights."""
    root = Path(model_dir)
    config_path, weight_paths = validate_safetensors_model_dir(root)
    h = hashlib.sha256()
    h.update(b"config.json\0")
    h.update(sha256_file(config_path).encode("ascii"))
    h.update(b"\n")
    for wp in sorted(weight_paths, key=lambda p: p.relative_to(root).as_posix()):
        rel = wp.relative_to(root).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(sha256_file(wp).encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Pure-Python safe NPZ cache inspection, validation, and invalidation
# ---------------------------------------------------------------------------


def _parse_npy_header(stream: io.BufferedIOBase) -> tuple[str, tuple[int, ...], bytes]:
    """Parse an NPY header without NumPy or pickle; return (descr, shape, remaining_bytes)."""
    magic = stream.read(6)
    if magic != b"\x93NUMPY":
        raise UnsafeCacheError("Invalid NPY magic header")
    ver = stream.read(2)
    if len(ver) != 2:
        raise UnsafeCacheError("Truncated NPY version header")
    major, minor = ver[0], ver[1]
    if major == 1:
        len_bytes = stream.read(2)
        if len(len_bytes) != 2:
            raise UnsafeCacheError("Truncated NPY v1 header length")
        (header_len,) = struct.unpack("<H", len_bytes)
        encoding = "latin1"
    elif major in (2, 3):
        len_bytes = stream.read(4)
        if len(len_bytes) != 4:
            raise UnsafeCacheError("Truncated NPY v2/v3 header length")
        (header_len,) = struct.unpack("<I", len_bytes)
        encoding = "latin1" if major == 2 else "utf-8"
    else:
        raise UnsafeCacheError(f"Unsupported NPY version {(major, minor)}")

    if header_len <= 0 or header_len > 1_048_576:
        raise UnsafeCacheError(f"Suspicious NPY header length {header_len}")
    header_raw = stream.read(header_len)
    if len(header_raw) != header_len:
        raise UnsafeCacheError("Truncated NPY header payload")
    try:
        header_dict = ast.literal_eval(header_raw.decode(encoding).strip())
    except (UnicodeDecodeError, SyntaxError, ValueError) as exc:
        raise UnsafeCacheError(f"Malformed NPY header dict: {exc}") from exc

    if not isinstance(header_dict, dict):
        raise UnsafeCacheError("NPY header is not a dict")
    descr = header_dict.get("descr")
    shape = header_dict.get("shape")
    if not isinstance(descr, str) or not _SAFE_NPY_DTYPE_RE.match(descr):
        raise UnsafeCacheError(f"Forbidden or non-numeric NPY dtype (pickle risk): {descr!r}")
    if not isinstance(shape, tuple) or not all(isinstance(d, int) and d >= 0 for d in shape):
        raise UnsafeCacheError(f"Invalid NPY shape: {shape!r}")
    return descr, shape, stream.read()


def _validate_cache_path(path: Path | str) -> Path:
    p = Path(path)
    if p.suffix.lower() in FORBIDDEN_CACHE_EXTENSIONS:
        raise UnsafeCacheError(f"Pickle cache format forbidden: {p.name}")
    if p.suffix.lower() != ".npz":
        raise UnsafeCacheError(f"Cache file must use .npz format, got: {p.name}")
    return p


def inspect_npz_cache(
    path: Path | str,
    expected_meta: Mapping[str, Any],
    required_arrays: Sequence[str] = ("X",),
    expected_shapes: Mapping[str, tuple[int | None, ...]] | None = None,
    required_meta_keys: Sequence[str] = (),
    same_first_dim: Sequence[str] = (),
) -> CacheCheckResult:
    """Inspect an ``.npz`` cache strictly in pure Python without unpickling.

    Returns ``CacheCheckResult`` with ``state`` in ``{"valid", "missing", "stale", "unsafe"}``.
    """
    p = _validate_cache_path(path)
    if not p.exists():
        return CacheCheckResult(state="missing", reason="cache file does not exist", valid=False)
    if not p.is_file():
        return CacheCheckResult(state="unsafe", reason="cache path is not a regular file", valid=False)

    with p.open("rb") as fh:
        prefix = fh.read(4)
    if len(prefix) >= 2 and prefix[0] == 0x80 and prefix[1] in (2, 3, 4, 5):
        return CacheCheckResult(state="unsafe", reason="raw pickle file in cache path", valid=False)
    if not zipfile.is_zipfile(p):
        return CacheCheckResult(state="unsafe", reason="cache is not a valid zip/npz archive", valid=False)

    shapes: dict[str, tuple[int, ...]] = {}
    meta_payload: bytes | None = None
    try:
        with zipfile.ZipFile(p, "r") as zf:
            infos = zf.infolist()
            if not infos:
                return CacheCheckResult(state="unsafe", reason="empty npz archive", valid=False)
            for info in infos:
                name = info.filename
                if name.startswith("/") or ".." in Path(name).parts:
                    return CacheCheckResult(
                        state="unsafe", reason=f"unsafe archive member path: {name!r}", valid=False
                    )
                if not name.endswith(".npy"):
                    return CacheCheckResult(
                        state="unsafe", reason=f"unexpected non-npy member in npz: {name!r}", valid=False
                    )
                with zf.open(info, "r") as member_fh:
                    descr, shape, raw_data = _parse_npy_header(member_fh)
                array_name = name[:-4]
                shapes[array_name] = shape
                if array_name == "meta_json":
                    if descr not in ("|u1", "u1") or len(shape) != 1 or len(raw_data) != shape[0]:
                        return CacheCheckResult(
                            state="unsafe",
                            reason="corrupt meta_json array encoding in npz cache",
                            valid=False,
                        )
                    meta_payload = raw_data
    except UnsafeCacheError as exc:
        return CacheCheckResult(state="unsafe", reason=str(exc), valid=False)
    except (zipfile.BadZipFile, OSError) as exc:
        return CacheCheckResult(state="unsafe", reason=f"corrupt npz archive: {exc}", valid=False)

    if meta_payload is None:
        return CacheCheckResult(
            state="stale",
            reason="legacy unkeyed cache missing meta_json (cannot verify pooling/model/inputs)",
            valid=False,
            shapes=shapes,
        )

    try:
        meta = json.loads(meta_payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return CacheCheckResult(state="unsafe", reason=f"malformed meta_json: {exc}", valid=False)
    if not isinstance(meta, dict):
        return CacheCheckResult(state="unsafe", reason="meta_json must be a JSON object", valid=False)

    missing_arrays = [name for name in required_arrays if name not in shapes]
    if missing_arrays:
        return CacheCheckResult(
            state="stale",
            reason=f"cache missing required arrays: {', '.join(missing_arrays)}",
            valid=False,
            meta=meta,
            shapes=shapes,
        )

    missing_meta = [k for k in required_meta_keys if k not in meta]
    if missing_meta:
        return CacheCheckResult(
            state="stale",
            reason=f"cache missing required metadata keys: {', '.join(missing_meta)}",
            valid=False,
            meta=meta,
            shapes=shapes,
        )

    for key, expected_val in expected_meta.items():
        actual_val = meta.get(key)
        if actual_val != expected_val:
            return CacheCheckResult(
                state="stale",
                reason=f"cache metadata mismatch for {key}: cached={actual_val!r} expected={expected_val!r}",
                valid=False,
                meta=meta,
                shapes=shapes,
            )

    if expected_shapes:
        for arr_name, exp_shape in expected_shapes.items():
            actual_shape = shapes.get(arr_name)
            if actual_shape is None or len(actual_shape) != len(exp_shape):
                return CacheCheckResult(
                    state="stale",
                    reason=f"shape rank mismatch for {arr_name}: cached={actual_shape} expected={exp_shape}",
                    valid=False,
                    meta=meta,
                    shapes=shapes,
                )
            for dim_actual, dim_exp in zip(actual_shape, exp_shape):
                if dim_exp is not None and dim_actual != dim_exp:
                    return CacheCheckResult(
                        state="stale",
                        reason=f"shape mismatch for {arr_name}: cached={actual_shape} expected={exp_shape}",
                        valid=False,
                        meta=meta,
                        shapes=shapes,
                    )

    if same_first_dim:
        first_dims = {name: shapes[name][0] for name in same_first_dim if name in shapes and shapes[name]}
        if len(first_dims) != len(same_first_dim) or len(set(first_dims.values())) > 1:
            return CacheCheckResult(
                state="stale",
                reason=f"inconsistent first dimensions across cached arrays: {first_dims}",
                valid=False,
                meta=meta,
                shapes=shapes,
            )

    return CacheCheckResult(state="valid", reason="ok", valid=True, meta=meta, shapes=shapes)


def prepare_npz_cache(
    path: Path | str,
    expected_meta: Mapping[str, Any],
    required_arrays: Sequence[str] = ("X",),
    expected_shapes: Mapping[str, tuple[int | None, ...]] | None = None,
    required_meta_keys: Sequence[str] = (),
    same_first_dim: Sequence[str] = (),
    invalidate: bool = True,
) -> CacheCheckResult:
    """Validate an ``.npz`` cache and unlink it if unsafe or stale."""
    p = _validate_cache_path(path)
    status = inspect_npz_cache(
        p,
        expected_meta=expected_meta,
        required_arrays=required_arrays,
        expected_shapes=expected_shapes,
        required_meta_keys=required_meta_keys,
        same_first_dim=same_first_dim,
    )
    if status.valid or status.state == "missing":
        return status
    invalidated = False
    if invalidate and p.exists():
        p.unlink()
        invalidated = True
    return CacheCheckResult(
        state=status.state,
        reason=status.reason,
        valid=False,
        invalidated=invalidated,
        meta=status.meta,
        shapes=status.shapes,
    )


def save_npz_cache(path: Path | str, arrays: Mapping[str, Any], meta: Mapping[str, Any]) -> None:
    """Atomically write numeric arrays + JSON metadata uint8 array to an ``.npz`` cache."""
    import numpy as np

    p = _validate_cache_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {}
    for name, arr in arrays.items():
        if name == "meta_json":
            raise UnsafeCacheError("meta_json is reserved for cache metadata")
        np_arr = np.asarray(arr)
        if np_arr.dtype.hasobject or not _SAFE_NPY_DTYPE_RE.match(np_arr.dtype.str):
            raise UnsafeCacheError(
                f"Refusing to write non-numeric/object dtype {np_arr.dtype} for {name!r}"
            )
        payload[name] = np_arr

    meta_bytes = json.dumps(dict(meta), sort_keys=True).encode("utf-8")
    payload["meta_json"] = np.frombuffer(meta_bytes, dtype=np.uint8).copy()

    fd, tmp_name = tempfile.mkstemp(prefix=f".{p.stem}.", suffix=".tmp", dir=str(p.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            np.savez_compressed(fh, **payload)
        os.replace(tmp_path, p)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def load_npz_cache(
    path: Path | str,
    expected_meta: Mapping[str, Any],
    required_arrays: Sequence[str] = ("X",),
    expected_shapes: Mapping[str, tuple[int | None, ...]] | None = None,
    required_meta_keys: Sequence[str] = (),
    same_first_dim: Sequence[str] = (),
    invalidate: bool = True,
) -> tuple[dict[str, Any] | None, CacheCheckResult]:
    """Safely validate and load an ``.npz`` cache with ``allow_pickle=False``."""
    status = prepare_npz_cache(
        path,
        expected_meta=expected_meta,
        required_arrays=required_arrays,
        expected_shapes=expected_shapes,
        required_meta_keys=required_meta_keys,
        same_first_dim=same_first_dim,
        invalidate=invalidate,
    )
    if not status.valid:
        return None, status

    import numpy as np

    with np.load(path, allow_pickle=False) as archive:
        data = {name: np.array(archive[name]) for name in required_arrays}
    return data, status


# ---------------------------------------------------------------------------
# Exact Wav2Vec2 conv feature lengths & mean pooling (pure-Python core)
# ---------------------------------------------------------------------------


def min_samples_for_one_frame(conv_kernel: Sequence[int], conv_stride: Sequence[int]) -> int:
    """Exact minimum input sample count producing >= 1 output frame for a 1D valid conv stack."""
    if len(conv_kernel) != len(conv_stride) or not conv_kernel:
        raise ValueError("conv_kernel and conv_stride must be non-empty sequences of equal length")
    req = 1
    for kernel, stride in reversed(list(zip(conv_kernel, conv_stride))):
        k = int(kernel)
        s = int(stride)
        if k < 1 or s < 1:
            raise ValueError(f"Invalid conv layer kernel={k}, stride={s}")
        req = (req - 1) * s + k
    return req


def compute_feature_lengths(
    model: Any,
    input_lengths: Any,
    max_frames: int | None = None,
) -> list[int]:
    """Compute exact feature-extractor output lengths via ``model._get_feat_extract_output_lengths``.

    Never uses ``length // 960`` approximation. Validates that every output length is
    at least 1 and at most ``max_frames``.
    """
    if not hasattr(model, "_get_feat_extract_output_lengths"):
        raise TypeError(
            "Model must provide _get_feat_extract_output_lengths; refusing stride approximation"
        )

    if hasattr(input_lengths, "tolist"):
        raw = input_lengths.tolist()
        raw_lengths = [int(raw)] if isinstance(raw, int) else [int(v) for v in raw]
    elif isinstance(input_lengths, int):
        raw_lengths = [int(input_lengths)]
    else:
        raw_lengths = [int(v) for v in input_lengths]

    if not raw_lengths:
        return []
    if any(v <= 0 for v in raw_lengths):
        raise ValueError(f"All input waveform lengths must be positive, got {raw_lengths}")

    try:
        out = model._get_feat_extract_output_lengths(input_lengths)
    except TypeError:
        out = [model._get_feat_extract_output_lengths(v) for v in raw_lengths]

    if hasattr(out, "tolist"):
        converted = out.tolist()
        feat_lengths = [int(converted)] if isinstance(converted, int) else [int(v) for v in converted]
    elif isinstance(out, (list, tuple)):
        feat_lengths = [int(v) for v in out]
    else:
        feat_lengths = [int(out)]

    if len(feat_lengths) != len(raw_lengths):
        raise ValueError(
            f"Feature length count mismatch: got {len(feat_lengths)} for {len(raw_lengths)} inputs"
        )

    for idx, (in_len, fl) in enumerate(zip(raw_lengths, feat_lengths)):
        if fl < 1:
            raise ValueError(
                f"Input {idx} (length={in_len} samples) is shorter than the conv receptive field "
                f"and yields {fl} output frames (< 1)"
            )
        if max_frames is not None and fl > max_frames:
            raise ValueError(
                f"Input {idx} (length={in_len} samples) computed {fl} output frames, "
                f"exceeding hidden-state time dimension {max_frames}"
            )
    return feat_lengths


def mean_pool_hidden_states(
    hidden_states: Sequence[Sequence[Sequence[float]]],
    feature_lengths: Sequence[int],
) -> list[list[float]]:
    """Pure-Python mean pooling over ``hidden_states[i][:feature_lengths[i]]``."""
    if len(hidden_states) != len(feature_lengths):
        raise ValueError("hidden_states batch size and feature_lengths must match")
    pooled: list[list[float]] = []
    for i, (seq, fl) in enumerate(zip(hidden_states, feature_lengths)):
        if fl < 1 or fl > len(seq):
            raise ValueError(
                f"Invalid feature_length={fl} for batch item {i} with {len(seq)} frames"
            )
        dim = len(seq[0])
        sums = [0.0] * dim
        for t in range(fl):
            frame = seq[t]
            for d in range(dim):
                sums[d] += float(frame[d])
        inv = 1.0 / fl
        pooled.append([s * inv for s in sums])
    return pooled


# ---------------------------------------------------------------------------
# Segment-bounded windowing and detection merging (pure stdlib)
# ---------------------------------------------------------------------------


def iter_segment_windows(
    segment_lengths: Sequence[int],
    win_samples: int = WIN_SAMPLES,
    hop_samples: int = HOP_SAMPLES,
    min_samples: int = 1,
) -> tuple[list[WindowSpec], list[int]]:
    """Build per-segment sliding window specs without crossing segment boundaries.

    Returns ``(windows, skipped_segment_ids)``. Segments shorter than ``min_samples``
    are skipped explicitly rather than emitting empty or under-receptive-field windows.
    """
    if win_samples < 1 or hop_samples < 1 or min_samples < 1:
        raise ValueError("win_samples, hop_samples, and min_samples must be >= 1")
    windows: list[WindowSpec] = []
    skipped: list[int] = []
    for seg_id, seg_len_raw in enumerate(segment_lengths):
        seg_len = int(seg_len_raw)
        if seg_len < min_samples:
            skipped.append(seg_id)
            continue
        if seg_len <= win_samples:
            windows.append(WindowSpec(seg_id, 0, 0, seg_len))
            continue
        for w_idx, start in enumerate(range(0, seg_len - win_samples + 1, hop_samples)):
            windows.append(WindowSpec(seg_id, w_idx, start, start + win_samples))
    return windows, skipped


def merge_segment_detections(
    confidences: Sequence[float],
    segment_ids: Sequence[int],
    threshold: float,
    max_hop_gap: int = MAX_MERGE_HOP_GAP,
    window_indices: Sequence[int] | None = None,
) -> list[MergedDetection]:
    """Merge kept windows (``confidence >= threshold``) strictly within each audio segment.

    Two kept windows merge iff they share the same ``segment_id`` AND their
    within-segment window index step is ``<= max_hop_gap``. Windows from different
    segments are NEVER merged, even if adjacent in the flattened array.
    """
    if len(confidences) != len(segment_ids):
        raise ValueError("confidences and segment_ids must have the same length")
    if max_hop_gap < 0:
        raise ValueError(f"max_hop_gap must be >= 0, got {max_hop_gap}")
    if window_indices is not None and len(window_indices) != len(confidences):
        raise ValueError("window_indices and confidences must have the same length")

    per_segment: dict[int, list[tuple[int, float]]] = {}
    fallback_idx: dict[int, int] = {}
    for pos, (conf, seg_id) in enumerate(zip(confidences, segment_ids)):
        seg_key = int(seg_id)
        if window_indices is None:
            w_idx = fallback_idx.get(seg_key, 0)
            fallback_idx[seg_key] = w_idx + 1
        else:
            w_idx = int(window_indices[pos])
        c_val = float(conf)
        if not math.isnan(c_val) and c_val >= threshold:
            per_segment.setdefault(seg_key, []).append((w_idx, c_val))

    merged: list[MergedDetection] = []
    for seg_key, items in per_segment.items():
        items.sort(key=lambda pair: pair[0])
        run_start, run_end, run_count, run_max = items[0][0], items[0][0], 1, items[0][1]
        for w_idx, conf in items[1:]:
            if w_idx - run_end <= max_hop_gap:
                run_end = w_idx
                run_count += 1
                if conf > run_max:
                    run_max = conf
            else:
                merged.append(MergedDetection(seg_key, run_start, run_end, run_count, run_max))
                run_start, run_end, run_count, run_max = w_idx, w_idx, 1, conf
        merged.append(MergedDetection(seg_key, run_start, run_end, run_count, run_max))
    return merged


# ---------------------------------------------------------------------------
# Pure-Python metrics, training-only SNR terciles, abstention, and recount
# ---------------------------------------------------------------------------


def _linear_quantile(sorted_vals: Sequence[float], q: float) -> float:
    if not sorted_vals:
        raise ValueError("Cannot compute quantile of empty sequence")
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    frac = pos - lo
    return float(sorted_vals[lo]) * (1.0 - frac) + float(sorted_vals[hi]) * frac


def fit_snr_terciles(train_snr_values: Sequence[float | None]) -> tuple[float, float]:
    """Fit SNR tercile boundaries (1/3, 2/3 quantiles) strictly on training data."""
    finite = sorted(
        float(v)
        for v in train_snr_values
        if v is not None and math.isfinite(float(v))
    )
    if not finite:
        raise ValueError("No finite training SNR values available to fit terciles")
    return _linear_quantile(finite, 1.0 / 3.0), _linear_quantile(finite, 2.0 / 3.0)


def compute_classification_metrics(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    classes: Sequence[str],
) -> ClassificationSummary:
    """Compute accuracy, per-class recall/precision/F1, macro recall, macro F1, and confusion."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    k = len(classes)
    conf = [[0] * k for _ in range(k)]
    correct = 0
    for yt, yp in zip(y_true, y_pred):
        ti, pi = int(yt), int(yp)
        if not (0 <= ti < k and 0 <= pi < k):
            raise ValueError(f"Label index out of range [0, {k}): true={ti}, pred={pi}")
        conf[ti][pi] += 1
        if ti == pi:
            correct += 1

    n = len(y_true)
    per_class: list[ClassScore] = []
    present: list[str] = []
    missing: list[str] = []
    recalls: list[float] = []
    f1s: list[float] = []
    for idx, label in enumerate(classes):
        tp = conf[idx][idx]
        support = sum(conf[idx])
        pred_pos = sum(conf[r][idx] for r in range(k))
        fn = support - tp
        fp = pred_pos - tp
        if support > 0:
            rec = tp / support
            prec = (tp / pred_pos) if pred_pos > 0 else 0.0
            f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0.0 else 0.0
            present.append(label)
            recalls.append(rec)
            f1s.append(f1)
        else:
            rec = None
            prec = (tp / pred_pos) if pred_pos > 0 else None
            f1 = None
            missing.append(label)
        per_class.append(ClassScore(label, support, tp, fp, fn, rec, prec, f1))

    return ClassificationSummary(
        n=n,
        accuracy=(correct / n) if n > 0 else None,
        macro_recall=(sum(recalls) / len(recalls)) if recalls else None,
        macro_f1=(sum(f1s) / len(f1s)) if f1s else None,
        classes=tuple(classes),
        present_classes=tuple(present),
        missing_classes=tuple(missing),
        per_class=tuple(per_class),
        confusion=tuple(tuple(row) for row in conf),
    )


def compute_signature_proxy_metrics(
    y_true_names: Sequence[str],
    y_pred_names: Sequence[str],
    signature_classes: Sequence[str] | None = None,
) -> SignatureProxySummary:
    """Evaluate 7-class ``SW_*`` signature-only clip-proxy metrics on ``SW_*`` clips.

    A signature clip predicted as an ``NSW_*`` class is counted as a miss (FN) for
    its true ``SW_*`` class and tallied explicitly in ``sw_predicted_as_nsw``.
    """
    if len(y_true_names) != len(y_pred_names):
        raise ValueError("y_true_names and y_pred_names must have the same length")
    if signature_classes is None:
        sig_classes = tuple(sorted({c for c in y_true_names if c.startswith("SW_")}))
    else:
        sig_classes = tuple(signature_classes)

    sig_set = set(sig_classes)
    tp_map = {c: 0 for c in sig_classes}
    fp_map = {c: 0 for c in sig_classes}
    sup_map = {c: 0 for c in sig_classes}
    n = 0
    correct = 0
    sw_as_nsw = 0

    for yt, yp in zip(y_true_names, y_pred_names):
        if yt not in sig_set:
            continue
        n += 1
        sup_map[yt] += 1
        if yp == yt:
            tp_map[yt] += 1
            correct += 1
        elif yp in sig_set:
            fp_map[yp] += 1
        else:
            sw_as_nsw += 1

    per_class: list[ClassScore] = []
    present: list[str] = []
    missing: list[str] = []
    recalls: list[float] = []
    f1s: list[float] = []
    for c in sig_classes:
        support = sup_map[c]
        tp = tp_map[c]
        fp = fp_map[c]
        fn = support - tp
        if support > 0:
            rec = tp / support
            pred_pos = tp + fp
            prec = (tp / pred_pos) if pred_pos > 0 else 0.0
            f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0.0 else 0.0
            present.append(c)
            recalls.append(rec)
            f1s.append(f1)
        else:
            rec, prec, f1 = None, None, None
            missing.append(c)
        per_class.append(ClassScore(c, support, tp, fp, fn, rec, prec, f1))

    return SignatureProxySummary(
        n=n,
        accuracy=(correct / n) if n > 0 else None,
        macro_recall=(sum(recalls) / len(recalls)) if recalls else None,
        macro_f1=(sum(f1s) / len(f1s)) if f1s else None,
        signature_classes=sig_classes,
        present_signature_classes=tuple(present),
        missing_signature_classes=tuple(missing),
        sw_predicted_as_nsw=sw_as_nsw,
        per_class=tuple(per_class),
    )


def evaluate_abstention(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    confidences: Sequence[float],
    classes: Sequence[str],
    thresholds: Sequence[float] = ABSTENTION_THRESHOLDS,
) -> list[AbstentionSummary]:
    """Evaluate confidence abstention keeping full denominator and selective/overall macro recall."""
    if not (len(y_true) == len(y_pred) == len(confidences)):
        raise ValueError("y_true, y_pred, and confidences must have the same length")
    total_n = len(y_true)
    k = len(classes)
    total_support = [0] * k
    for yt in y_true:
        total_support[int(yt)] += 1
    present_idx = [i for i, s in enumerate(total_support) if s > 0]

    results: list[AbstentionSummary] = []
    for th in thresholds:
        kept_support = [0] * k
        kept_tp = [0] * k
        kept_n = 0
        kept_correct = 0
        for yt, yp, c in zip(y_true, y_pred, confidences):
            c_val = float(c)
            if not math.isnan(c_val) and c_val >= th:
                kept_n += 1
                ti, pi = int(yt), int(yp)
                kept_support[ti] += 1
                if ti == pi:
                    kept_tp[ti] += 1
                    kept_correct += 1
        abstained_n = total_n - kept_n
        keep_rate = (kept_n / total_n) if total_n > 0 else 0.0
        abstain_rate = (abstained_n / total_n) if total_n > 0 else 0.0
        if kept_n == 0:
            acc_kept = None
            macro_recall_kept = None
        else:
            acc_kept = kept_correct / kept_n
            # Present classes with zero kept predictions contribute 0.0 (consistent with H60).
            macro_recall_kept = (
                sum(
                    (kept_tp[i] / kept_support[i]) if kept_support[i] > 0 else 0.0
                    for i in present_idx
                )
                / len(present_idx)
                if present_idx
                else None
            )
        macro_recall_overall = (
            sum(kept_tp[i] / total_support[i] for i in present_idx) / len(present_idx)
            if present_idx
            else None
        )
        results.append(
            AbstentionSummary(
                threshold=float(th),
                total_n=total_n,
                kept_n=kept_n,
                abstained_n=abstained_n,
                keep_rate=keep_rate,
                abstain_rate=abstain_rate,
                acc_kept=acc_kept,
                macro_recall_kept=macro_recall_kept,
                macro_recall_overall=macro_recall_overall,
            )
        )
    return results


def evaluate_snr_terciles(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    snr_values: Sequence[float | None],
    train_cuts: tuple[float, float],
    classes: Sequence[str],
) -> tuple[list[SnrBandSummary], int]:
    """Stratify held-out scores using training-only SNR tercile cuts; return (bands, missing_n)."""
    if not (len(y_true) == len(y_pred) == len(snr_values)):
        raise ValueError("y_true, y_pred, and snr_values must have the same length")
    q1, q2 = train_cuts
    buckets: dict[str, tuple[list[int], list[int]]] = {
        "snr_low": ([], []),
        "snr_mid": ([], []),
        "snr_high": ([], []),
    }
    missing_n = 0
    for yt, yp, s in zip(y_true, y_pred, snr_values):
        if s is None or not math.isfinite(float(s)):
            missing_n += 1
            continue
        sv = float(s)
        if sv <= q1:
            name = "snr_low"
        elif sv <= q2:
            name = "snr_mid"
        else:
            name = "snr_high"
        buckets[name][0].append(int(yt))
        buckets[name][1].append(int(yp))

    out: list[SnrBandSummary] = []
    for name in ("snr_low", "snr_mid", "snr_high"):
        yt_b, yp_b = buckets[name]
        summary = compute_classification_metrics(yt_b, yp_b, classes)
        out.append(SnrBandSummary(name, summary.n, summary.accuracy, summary.macro_recall))
    return out, missing_n


def evaluate_h65_verdict(
    all_classes_summary: ClassificationSummary,
    signature_summary: SignatureProxySummary,
) -> dict[str, str]:
    """Evaluate H65's clip-level rule while keeping full H60 gold gate vs clip proxy distinct."""
    h65_supported = (
        not all_classes_summary.missing_classes
        and all_classes_summary.macro_recall is not None
        and all_classes_summary.macro_recall >= H65_PLAN_MACRO_RECALL_TARGET
    )
    h60_proxy_cleared = (
        not signature_summary.missing_signature_classes
        and signature_summary.macro_recall is not None
        and signature_summary.macro_recall >= H60_CLIP_PROXY_MACRO_RECALL_TARGET
    )
    return {
        "h65_plan_10class_clip_verdict": "supported" if h65_supported else "inconclusive",
        "h60_clip_proxy_7class_note": (
            f"SW-only clip macro_recall={signature_summary.macro_recall:.4f} "
            f"({'meets' if h60_proxy_cleared else 'below'} H60 clip-proxy 0.70 bar; "
            f"SW-only acc={signature_summary.accuracy:.4f})"
            if signature_summary.macro_recall is not None and signature_summary.accuracy is not None
            else "SW-only clip metrics unavailable"
        ),
        "h60_full_continuous_gold_gate": (
            "untested (clip-level forced-choice head cannot test continuous detection recall >=0.90, "
            "overlap recall >=0.80, precision >=0.90, matched signature type accuracy >=0.85, "
            "or onset MAE <=50 ms on >=2 h manually annotated continuous gold stretches)"
        ),
    }


def independent_recount(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    classes: Sequence[str],
    expected_summary: ClassificationSummary,
    expected_sig: SignatureProxySummary,
    win_confidences: Sequence[float] | None = None,
    win_segment_ids: Sequence[int] | None = None,
    win_indices: Sequence[int] | None = None,
    expected_merged_counts: Mapping[float, int] | None = None,
    tol: float = 1e-12,
) -> dict[str, Any]:
    """Independent plain-loop recount of clip and segment-bounded detection scores."""
    n = len(y_true)
    if n != expected_summary.n:
        raise AssertionError(f"Recount n mismatch: {n} vs {expected_summary.n}")
    acc = sum(1 for a, b in zip(y_true, y_pred) if int(a) == int(b)) / n if n else None
    if acc is not None and expected_summary.accuracy is not None:
        if abs(acc - expected_summary.accuracy) > tol:
            raise AssertionError(f"Recount acc mismatch: {acc} vs {expected_summary.accuracy}")

    # Plain-loop per-class recall and F1
    recalls: list[float] = []
    f1s: list[float] = []
    for c_idx in range(len(classes)):
        tp = sum(1 for a, b in zip(y_true, y_pred) if int(a) == c_idx and int(b) == c_idx)
        sup = sum(1 for a in y_true if int(a) == c_idx)
        ppos = sum(1 for b in y_pred if int(b) == c_idx)
        if sup > 0:
            r = tp / sup
            p = tp / ppos if ppos > 0 else 0.0
            f1 = (2.0 * p * r / (p + r)) if (p + r) > 0 else 0.0
            recalls.append(r)
            f1s.append(f1)
    mrec = (sum(recalls) / len(recalls)) if recalls else None
    mf1 = (sum(f1s) / len(f1s)) if f1s else None
    if mrec is not None and expected_summary.macro_recall is not None:
        if abs(mrec - expected_summary.macro_recall) > tol:
            raise AssertionError(
                f"Recount macro_recall mismatch: {mrec} vs {expected_summary.macro_recall}"
            )
    if mf1 is not None and expected_summary.macro_f1 is not None:
        if abs(mf1 - expected_summary.macro_f1) > tol:
            raise AssertionError(f"Recount macro_f1 mismatch: {mf1} vs {expected_summary.macro_f1}")

    # Plain-loop signature-only recount
    sig_indices = [i for i, c in enumerate(classes) if c.startswith("SW_")]
    sig_set = set(sig_indices)
    sig_n = sum(1 for a in y_true if int(a) in sig_set)
    sig_acc = (
        sum(1 for a, b in zip(y_true, y_pred) if int(a) in sig_set and int(a) == int(b)) / sig_n
        if sig_n
        else None
    )
    sig_recalls: list[float] = []
    for c_idx in sig_indices:
        sup = sum(1 for a in y_true if int(a) == c_idx)
        if sup > 0:
            tp = sum(1 for a, b in zip(y_true, y_pred) if int(a) == c_idx and int(b) == c_idx)
            sig_recalls.append(tp / sup)
    sig_mrec = (sum(sig_recalls) / len(sig_recalls)) if sig_recalls else None
    if sig_n != expected_sig.n:
        raise AssertionError(f"Recount sig n mismatch: {sig_n} vs {expected_sig.n}")
    if sig_acc is not None and expected_sig.accuracy is not None:
        if abs(sig_acc - expected_sig.accuracy) > tol:
            raise AssertionError(f"Recount sig acc mismatch: {sig_acc} vs {expected_sig.accuracy}")
    if sig_mrec is not None and expected_sig.macro_recall is not None:
        if abs(sig_mrec - expected_sig.macro_recall) > tol:
            raise AssertionError(
                f"Recount sig macro_recall mismatch: {sig_mrec} vs {expected_sig.macro_recall}"
            )

    recount_merged: dict[float, int] = {}
    if (
        win_confidences is not None
        and win_segment_ids is not None
        and win_indices is not None
        and expected_merged_counts is not None
    ):
        for th, exp_cnt in expected_merged_counts.items():
            # Independent grouping by segment_id
            by_seg: dict[int, list[int]] = {}
            for c_val, seg_id, w_idx in zip(win_confidences, win_segment_ids, win_indices):
                if not math.isnan(float(c_val)) and float(c_val) >= th:
                    by_seg.setdefault(int(seg_id), []).append(int(w_idx))
            cnt = 0
            for w_list in by_seg.values():
                w_list.sort()
                cnt += 1
                for prev_w, cur_w in zip(w_list, w_list[1:]):
                    if cur_w - prev_w > MAX_MERGE_HOP_GAP:
                        cnt += 1
            if cnt != exp_cnt:
                raise AssertionError(f"Recount merged_det@{th} mismatch: {cnt} vs {exp_cnt}")
            recount_merged[th] = cnt

    return {
        "status": "PASS",
        "acc": acc,
        "macro_recall": mrec,
        "macro_f1": mf1,
        "sig_n": sig_n,
        "sig_acc": sig_acc,
        "sig_macro_recall": sig_mrec,
        "merged_det": recount_merged,
    }


# ---------------------------------------------------------------------------
# Audio, Wav2Vec2 embedding, and end-to-end execution (lazy ML/audio imports)
# ---------------------------------------------------------------------------


def load_wav(path: Path | str, target_sr: int = SR):
    import soundfile as sf
    from scipy.signal import resample_poly

    x, sr = sf.read(str(path), dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(1)
    if sr != target_sr:
        f = Fraction(target_sr, sr).limit_denominator(1000)
        x = resample_poly(x, f.numerator, f.denominator).astype("float32")
    return x


def load_audio_bytes(raw_bytes: bytes, target_sr: int = SR):
    import soundfile as sf
    from scipy.signal import resample_poly

    x, sr = sf.read(io.BytesIO(raw_bytes), dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(1)
    if sr != target_sr:
        f = Fraction(target_sr, sr).limit_denominator(1000)
        x = resample_poly(x, f.numerator, f.denominator).astype("float32")
    return x


def norm(x):
    return (x - x.mean()) / (x.std() + 1e-7)


class Embed:
    """Frozen Wav2Vec2 backbone loader enforcing safetensors-only and exact conv frame lengths."""

    def __init__(self, model_dir: Path | str, num_threads: int = 4):
        import torch
        from transformers import Wav2Vec2Model

        torch.set_num_threads(num_threads)
        torch.manual_seed(0)
        self.model_dir = Path(model_dir)
        validate_safetensors_model_dir(self.model_dir)
        self.model_fingerprint = compute_model_fingerprint(self.model_dir)
        self.m = Wav2Vec2Model.from_pretrained(
            str(self.model_dir),
            local_files_only=True,
            use_safetensors=True,
            trust_remote_code=False,
        ).eval()
        self.min_input_samples = min_samples_for_one_frame(
            self.m.config.conv_kernel,
            self.m.config.conv_stride,
        )

    def batch(self, waves):
        import numpy as np
        import torch

        if not waves:
            raise ValueError("Cannot embed an empty batch")
        lengths = [len(w) for w in waves]
        max_len = max(lengths)
        x = np.zeros((len(waves), max_len), dtype="float32")
        mask = np.zeros((len(waves), max_len), dtype="int64")
        for i, w in enumerate(waves):
            x[i, : len(w)] = norm(w)
            mask[i, : len(w)] = 1

        lengths_t = torch.tensor(lengths, dtype=torch.long)
        with torch.no_grad():
            out = self.m(
                torch.from_numpy(x),
                attention_mask=torch.from_numpy(mask),
            ).last_hidden_state
            feat_lengths = compute_feature_lengths(
                self.m,
                lengths_t,
                max_frames=int(out.shape[1]),
            )
            emb = np.stack(
                [out[i, :fl].mean(0).cpu().numpy() for i, fl in enumerate(feat_lengths)]
            ).astype("float32", copy=False)
        return emb


def _read_labels_csv(labels_path: Path, expected_sha256: str | None) -> tuple[list[dict[str, str]], str]:
    actual_sha = sha256_file(labels_path)
    if expected_sha256 is not None and actual_sha != expected_sha256:
        raise ValueError(
            f"labels.csv SHA-256 mismatch: got {actual_sha}, expected {expected_sha256} "
            "(pass --allow-unverified-labels to override)"
        )
    with labels_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"labels.csv is empty: {labels_path}")
    return rows, actual_sha


def _clip_manifest_fingerprint(rows: Sequence[Mapping[str, str]], labels_sha256: str) -> str:
    h = hashlib.sha256()
    h.update(labels_sha256.encode("ascii"))
    h.update(b"\n")
    for r in rows:
        h.update(f"{r.get('split', '')}|{r.get('file', '')}|{r.get('sha256', '')}\n".encode("utf-8"))
    return h.hexdigest()


def clip_embeddings(
    emb: Embed,
    clips_dir: Path,
    rows: Sequence[Mapping[str, str]],
    labels_sha256: str,
    cache_dir: Path,
):
    import numpy as np

    cache_path = cache_dir / "clip_emb.npz"
    expected_meta = {
        "cache_kind": "clip_embeddings",
        "cache_schema_version": CACHE_SCHEMA_VERSION,
        "pooling_method": POOLING_METHOD,
        "model_fingerprint": emb.model_fingerprint,
        "labels_sha256": labels_sha256,
        "clip_manifest_sha256": _clip_manifest_fingerprint(rows, labels_sha256),
        "sample_rate": SR,
        "num_clips": len(rows),
    }
    loaded, status = load_npz_cache(
        cache_path,
        expected_meta=expected_meta,
        required_arrays=("X",),
        expected_shapes={"X": (len(rows), None)},
        invalidate=True,
    )
    if loaded is not None:
        print(f"clip_cache: HIT ({cache_path.name})", flush=True)
        return loaded["X"], True

    if status.invalidated:
        print(f"clip_cache: INVALIDATED ({status.state}: {status.reason})", flush=True)
    else:
        print(f"clip_cache: MISS ({status.reason})", flush=True)

    waves = [load_wav(clips_dir / r["file"]) for r in rows]
    order = np.argsort([len(w) for w in waves])
    hidden_size = int(emb.m.config.hidden_size)
    X = np.zeros((len(waves), hidden_size), dtype="float32")
    for s in range(0, len(order), 64):
        idx = order[s : s + 64]
        X[idx] = emb.batch([waves[int(i)] for i in idx])
        print("clips", s + len(idx), flush=True)
    save_npz_cache(cache_path, {"X": X}, expected_meta)
    return X, False


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="H65 exploratory Wav2Vec2 pilot (safetensors-only, exact conv lengths, segment-bounded merging)."
    )
    parser.add_argument("--model", default=os.environ.get("H65_MODEL", ""), help="Local Wav2Vec2 safetensors model directory")
    parser.add_argument("--clips", default=os.environ.get("H65_CLIPS", ""), help="OpenWhistle classification-unbalanced export directory")
    parser.add_argument("--shard", default=os.environ.get("H65_SHARD", ""), help="One OpenWhistle pretraining parquet shard")
    parser.add_argument("--det", default=os.environ.get("H65_DET", ""), help="Optional OpenWhistle detection validation parquet")
    parser.add_argument("--cache", default=os.environ.get("H65_CACHE", ""), help="Cache directory outside repository")
    parser.add_argument("--max-slice-seconds", type=float, default=TARGET_SLICE_SECONDS)
    parser.add_argument("--allow-unverified-labels", action="store_true", help="Skip S01 labels.csv SHA-256 check")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    missing_args = [
        name
        for name, val in (
            ("H65_MODEL/--model", args.model),
            ("H65_CLIPS/--clips", args.clips),
            ("H65_SHARD/--shard", args.shard),
            ("H65_CACHE/--cache", args.cache),
        )
        if not val
    ]
    if missing_args:
        print(f"Missing required inputs: {', '.join(missing_args)}", file=sys.stderr)
        return 2

    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    from sklearn.linear_model import LogisticRegression

    t0 = time.time()
    model_dir = Path(args.model)
    clips_dir = Path(args.clips)
    shard_path = Path(args.shard)
    det_path = Path(args.det) if args.det else None
    cache_dir = Path(args.cache)
    cache_dir.mkdir(parents=True, exist_ok=True)

    rows, labels_sha = _read_labels_csv(
        clips_dir / "labels.csv",
        expected_sha256=None if args.allow_unverified_labels else S01_LABELS_SHA256,
    )
    split_counts: dict[str, int] = {}
    for r in rows:
        split_counts[r["split"]] = split_counts.get(r["split"], 0) + 1
    types = tuple(sorted({r["label_name"] for r in rows}))
    sig_types = tuple(t for t in types if t.startswith("SW_"))
    print(f"labels_sha256={labels_sha}")
    print("labels", len(rows), split_counts)
    print("types", list(types))

    emb = Embed(model_dir)
    print(f"model_fingerprint={emb.model_fingerprint} min_input_samples={emb.min_input_samples}")
    X, _clip_cached = clip_embeddings(emb, clips_dir, rows, labels_sha, cache_dir)

    y = np.array([types.index(r["label_name"]) for r in rows], dtype=np.int64)
    tr = np.array([r["split"] == "train" for r in rows], dtype=bool)
    te = ~tr

    clf = LogisticRegression(C=1.0, max_iter=1000, class_weight="balanced", random_state=0)
    clf.fit(X[tr], y[tr])
    prob = clf.predict_proba(X[te])
    pred = prob.argmax(1)
    conf = prob.max(1)
    yt = y[te]

    summary_all = compute_classification_metrics(yt.tolist(), pred.tolist(), types)
    yt_names = [types[int(i)] for i in yt.tolist()]
    pred_names = [types[int(i)] for i in pred.tolist()]
    summary_sig = compute_signature_proxy_metrics(yt_names, pred_names, sig_types)

    print(
        f"heldout_10class n={summary_all.n} acc={summary_all.accuracy:.4f} "
        f"macro_recall={summary_all.macro_recall:.4f} macro_f1={summary_all.macro_f1:.4f}"
    )
    for cs in summary_all.per_class:
        rec_s = f"{cs.recall:.3f}" if cs.recall is not None else "n/a"
        print(f" recall {cs.label} {rec_s} n={cs.support}")
    print("confusion rows=true cols=pred order", list(types))
    for row in summary_all.confusion:
        print(" ", list(row))

    print(
        f"signature_only_7class n={summary_sig.n} acc={summary_sig.accuracy:.4f} "
        f"macro_recall={summary_sig.macro_recall:.4f} macro_f1={summary_sig.macro_f1:.4f} "
        f"sw_predicted_as_nsw={summary_sig.sw_predicted_as_nsw}"
    )

    def _parse_snr(val: str | None) -> float | None:
        if val is None or val == "":
            return None
        f = float(val)
        return f if math.isfinite(f) else None

    snr_tr = [_parse_snr(r.get("snr_db")) for r, keep in zip(rows, tr) if keep]
    snr_te = [_parse_snr(r.get("snr_db")) for r, keep in zip(rows, te) if keep]
    snr_cuts = fit_snr_terciles(snr_tr)
    print(f"snr_terciles_train_only q1={snr_cuts[0]:.4f} q2={snr_cuts[1]:.4f}")
    snr_bands, snr_missing = evaluate_snr_terciles(yt.tolist(), pred.tolist(), snr_te, snr_cuts, types)
    for band in snr_bands:
        acc_s = f"{band.accuracy:.4f}" if band.accuracy is not None else "n/a"
        rec_s = f"{band.macro_recall:.4f}" if band.macro_recall is not None else "n/a"
        print(f" {band.name} n={band.n} acc={acc_s} macro_recall={rec_s}")
    print(f" snr_missing n={snr_missing}")

    abstention_rows = evaluate_abstention(yt.tolist(), pred.tolist(), conf.tolist(), types)
    for ab in abstention_rows:
        acc_s = f"{ab.acc_kept:.4f}" if ab.acc_kept is not None else "n/a"
        mrec_k = f"{ab.macro_recall_kept:.4f}" if ab.macro_recall_kept is not None else "n/a"
        mrec_o = f"{ab.macro_recall_overall:.4f}" if ab.macro_recall_overall is not None else "n/a"
        print(
            f"abstain>={ab.threshold} keep={ab.keep_rate:.3f} ({ab.kept_n}/{ab.total_n}) "
            f"abstain={ab.abstain_rate:.3f} acc_kept={acc_s} "
            f"macro_recall_kept={mrec_k} macro_recall_overall={mrec_o}"
        )

    preds_meta = {
        "cache_kind": "clip_predictions",
        "cache_schema_version": CACHE_SCHEMA_VERSION,
        "pooling_method": POOLING_METHOD,
        "model_fingerprint": emb.model_fingerprint,
        "labels_sha256": labels_sha,
        "heldout_n": int(te.sum()),
    }
    preds_path = cache_dir / "preds.npz"
    save_npz_cache(preds_path, {"yt": yt, "pred": pred, "conf": conf.astype("float32")}, preds_meta)

    # Optional detection-validation metadata inspection (no scoring claimed)
    if det_path is not None and det_path.exists():
        t_det = pq.read_table(det_path)
        print("detection_validation", t_det.num_rows, t_det.column_names)
        for col in t_det.column_names:
            if col != "audio":
                vals = t_det.column(col).to_pylist()
                print(" det", col, str(vals[:3])[:200])

    # Bounded sliding-window slice on one pretraining shard
    shard_sha = sha256_file(shard_path)
    pf = pq.ParquetFile(shard_path)
    print(f"shard_sha256={shard_sha} shard_rows={pf.metadata.num_rows}")
    tbl0 = pf.read_row_group(0, columns=["start_time", "end_time", "duration", "year", "hydrophone"])
    print(
        "shard rg0",
        tbl0.num_rows,
        "years",
        pd.Series(tbl0.column("year").to_pylist()).value_counts().to_dict(),
        "dur_h",
        round(sum(tbl0.column("duration").to_pylist()) / 3600.0, 4),
    )

    win_cache_path = cache_dir / "win_emb.npz"
    expected_win_meta = {
        "cache_kind": "window_embeddings",
        "cache_schema_version": CACHE_SCHEMA_VERSION,
        "pooling_method": POOLING_METHOD,
        "model_fingerprint": emb.model_fingerprint,
        "shard_sha256": shard_sha,
        "sample_rate": SR,
        "win_samples": WIN_SAMPLES,
        "hop_samples": HOP_SAMPLES,
        "target_slice_seconds": float(args.max_slice_seconds),
    }
    win_loaded, win_status = load_npz_cache(
        win_cache_path,
        expected_meta=expected_win_meta,
        required_arrays=("X", "segment_ids", "window_indices"),
        expected_shapes={"X": (None, None), "segment_ids": (None,), "window_indices": (None,)},
        required_meta_keys=("audio_seconds", "num_segments", "num_windows"),
        same_first_dim=("X", "segment_ids", "window_indices"),
        invalidate=True,
    )

    if win_loaded is not None and win_status.meta is not None:
        print(f"window_cache: HIT ({win_cache_path.name})", flush=True)
        WE = win_loaded["X"]
        win_seg_ids = win_loaded["segment_ids"].tolist()
        win_indices = win_loaded["window_indices"].tolist()
        tot_audio_s = float(win_status.meta["audio_seconds"])
        num_segments = int(win_status.meta["num_segments"])
        skipped_short = int(win_status.meta.get("skipped_short_segments", 0))
        fresh_timing = False
        elapsed_embed_s = None
    else:
        if win_status.invalidated:
            print(f"window_cache: INVALIDATED ({win_status.state}: {win_status.reason})", flush=True)
        else:
            print(f"window_cache: MISS ({win_status.reason})", flush=True)
        aud: list[Any] = []
        durs: list[float] = []
        for rg in range(pf.metadata.num_row_groups):
            tbla = pf.read_row_group(rg, columns=["audio", "duration"])
            aud.extend(tbla.column("audio").to_pylist())
            durs.extend(tbla.column("duration").to_pylist())
            if sum(durs) >= args.max_slice_seconds:
                break
        segs: list[Any] = []
        tot_audio_s = 0.0
        for a, d in zip(aud, durs):
            segs.append(a)
            tot_audio_s += float(d)
            if tot_audio_s >= args.max_slice_seconds:
                break
        num_segments = len(segs)
        waves = [
            load_audio_bytes(a["bytes"] if isinstance(a, dict) else a, target_sr=SR)
            for a in segs
        ]
        win_specs, skipped_segs = iter_segment_windows(
            [len(w) for w in waves],
            win_samples=WIN_SAMPLES,
            hop_samples=HOP_SAMPLES,
            min_samples=emb.min_input_samples,
        )
        skipped_short = len(skipped_segs)
        print(
            f"slice segments={num_segments} skipped_short_segments={skipped_short} "
            f"audio_s={tot_audio_s:.1f} samples={sum(len(w) for w in waves)} windows={len(win_specs)}"
        )

        t1 = time.time()
        batch_waves: list[Any] = []
        parts: list[Any] = []
        for spec in win_specs:
            batch_waves.append(waves[spec.segment_id][spec.start_sample : spec.end_sample])
            if len(batch_waves) >= 32:
                parts.append(emb.batch(batch_waves))
                batch_waves = []
        if batch_waves:
            parts.append(emb.batch(batch_waves))
        if not parts:
            raise ValueError("No valid sliding windows produced from shard slice")
        WE = np.vstack(parts)
        elapsed_embed_s = time.time() - t1
        fresh_timing = True
        win_seg_ids = [spec.segment_id for spec in win_specs]
        win_indices = [spec.window_idx for spec in win_specs]

        win_meta_to_save = dict(expected_win_meta)
        win_meta_to_save.update(
            {
                "audio_seconds": tot_audio_s,
                "num_segments": num_segments,
                "skipped_short_segments": skipped_short,
                "num_windows": len(win_specs),
            }
        )
        save_npz_cache(
            win_cache_path,
            {
                "X": WE,
                "segment_ids": np.array(win_seg_ids, dtype=np.int64),
                "window_indices": np.array(win_indices, dtype=np.int64),
            },
            win_meta_to_save,
        )

    t_clf = time.time()
    P = clf.predict_proba(WE)
    clf_s = time.time() - t_clf
    confw = P.max(1)
    predw = P.argmax(1)
    audio_h = tot_audio_s / 3600.0

    if fresh_timing and elapsed_embed_s is not None:
        total_infer_s = elapsed_embed_s + clf_s
        rt_per_h = total_infer_s / audio_h
        extrap_h = rt_per_h * EXTRAP_CORPUS_HOURS / 3600.0
        print(
            f"windows={len(P)} segments={num_segments} skipped_short={skipped_short} "
            f"window_embeddings_source=fresh infer_s={total_infer_s:.1f} audio_h={audio_h:.3f} "
            f"runtime_per_audio_h_s={rt_per_h:.1f} extrap_114h_h={extrap_h:.2f}"
        )
    else:
        print(
            f"windows={len(P)} segments={num_segments} skipped_short={skipped_short} "
            f"window_embeddings_source=cache audio_h={audio_h:.3f} "
            f"(fresh embedding CPU timing not measured on cached run)"
        )

    merged_counts: dict[float, int] = {}
    for th in ABSTENTION_THRESHOLDS:
        merged = merge_segment_detections(
            confw.tolist(),
            win_seg_ids,
            threshold=th,
            max_hop_gap=MAX_MERGE_HOP_GAP,
            window_indices=win_indices,
        )
        det = len(merged)
        merged_counts[th] = det
        frac = float((confw >= th).mean()) if len(confw) else 0.0
        print(
            f"win>={th} frac={frac:.3f} merged_det_segment_bounded={det} "
            f"det_per_h={det / audio_h:.1f}"
        )

    print(
        "window pred type shares",
        {types[i]: round(float((predw == i).mean()), 3) for i in range(len(types))},
    )
    print("conf quantiles", np.quantile(confw, [0, 0.25, 0.5, 0.75, 0.9, 0.99, 1]).round(3).tolist())

    # Independent plain-loop recount reading back saved preds.npz safely
    preds_loaded, preds_status = load_npz_cache(
        preds_path,
        expected_meta=preds_meta,
        required_arrays=("yt", "pred", "conf"),
        invalidate=False,
    )
    if preds_loaded is None:
        raise RuntimeError(f"Failed to reload saved preds.npz safely: {preds_status.reason}")
    recount = independent_recount(
        preds_loaded["yt"].tolist(),
        preds_loaded["pred"].tolist(),
        types,
        expected_summary=summary_all,
        expected_sig=summary_sig,
        win_confidences=confw.tolist(),
        win_segment_ids=win_seg_ids,
        win_indices=win_indices,
        expected_merged_counts=merged_counts,
    )
    print(
        f"independent_recount: {recount['status']} "
        f"acc={recount['acc']:.4f} macro_recall={recount['macro_recall']:.4f} "
        f"macro_f1={recount['macro_f1']:.4f} sig_acc={recount['sig_acc']:.4f} "
        f"sig_macro_recall={recount['sig_macro_recall']:.4f}"
    )

    verdict_info = evaluate_h65_verdict(summary_all, summary_sig)
    print("total_s", round(time.time() - t0, 1))
    print("h60_clip_proxy_note:", verdict_info["h60_clip_proxy_7class_note"])
    print("h60_full_gold_gate:", verdict_info["h60_full_continuous_gold_gate"])
    print("plan verdict:", verdict_info["h65_plan_10class_clip_verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
