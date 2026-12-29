#!/usr/bin/env python3
"""H66: partial fine-tune Wav2Vec2 (top transformer layers + 11-class head
including background) via cached layer-4/8 hidden states (exact for stable-LN
encoder; verified max diff 0.0 vs full forward).

Phases: extract | train | iter | all | primary (extract + top4 only)
Env: H66_MODEL H66_CLIPS H66_DET_DIR H66_SHARD H66_CACHE, optional H66_DEVICE (default cpu)

Dependencies (runtime extract/train/iter):
  numpy, pandas, scipy, scikit-learn, soundfile, pyarrow, torch,
  transformers>=4.53 (providing transformers.masking_utils.create_bidirectional_mask),
  safetensors.
Core pure helpers (segment windowing/consolidation, safetensors & pickle guards,
cache validation, split-leakage audit, train-fit SNR terciles, gate summaries)
use the Python standard library only so regression tests run without ML packages.

Safety and validity invariants:
- Fail closed on pickle payloads (.npy/.npz object arrays or raw pickle) and on
  model weights other than verified .safetensors files.
- Invalidate stale caches on schema/model/data/parameter changes via SHA-256
  fingerprints (cache schema v2).
- Consolidate positive shard windows (1.0 s window, 0.25 s hop, p_whistle >= 0.5)
  with start spacing <= 1.0 s strictly within independent recording segments.
- Fit SNR tercile cutoffs on training data only; audit split leakage and guard
  encoder/dataset assumptions.
- Preserve the original H66 top4 (seed=0) model, training set, and recipe.
- Distinguish H66's 10-class isolated-clip macro recall and curated 0.5 s window
  pilot checks from H60's continuous-audio event gates.
"""

from __future__ import annotations

import ast
import copy
import csv
import hashlib
import io
import json
import math
import os
import re
import struct
import sys
import time
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable, Sequence

SR = 44100
SHARD_WIN_SAMPLES = SR
SHARD_HOP_SAMPLES = SR // 4
SHARD_MAX_MERGE_GAP_SAMPLES = SR
SHARD_TARGET_SECONDS = 900.0
CACHE_SCHEMA_VERSION = 2

TYPES = (
    "NSW_1",
    "NSW_2",
    "NSW_3",
    "SW_Dana",
    "SW_Luna",
    "SW_Nana",
    "SW_Neo",
    "SW_Nikita",
    "SW_Shy",
    "SW_Yosefa",
)
SIGNATURE_TYPES = tuple(t for t in TYPES if t.startswith("SW_"))
SIGNATURE_INDICES = tuple(i for i, t in enumerate(TYPES) if t.startswith("SW_"))
DET_MAP = {
    "NSW_1": "NSW_1",
    "Dana": "SW_Dana",
    "Luna": "SW_Luna",
    "Nana": "SW_Nana",
    "Neo": "SW_Neo",
    "Nikita": "SW_Nikita",
    "Yosefa": "SW_Yosefa",
}
BG = 10
NUM_CLASSES = len(TYPES) + 1
VALID_SPLITS = ("train", "validation", "test")
EXPECTED_S01_LABELS_SHA256 = (
    "55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
)
DISALLOWED_WEIGHT_SUFFIXES = frozenset(
    {
        ".bin",
        ".pt",
        ".pth",
        ".ckpt",
        ".pkl",
        ".pickle",
        ".joblib",
        ".dill",
        ".h5",
        ".msgpack",
        ".onnx",
    }
)
# S01 detection "name" is a window filename, unlike classification "name".
SESSION_META_CANDIDATE_COLS = (
    "session",
    "session_id",
    "recording",
    "recording_id",
    "source_file",
)
DAY_RE = re.compile(r"(20\d{2}[-_]?\d{2}[-_]?\d{2})")
MAX_SAFETENSORS_HEADER_BYTES = 100_000_000


class UnsafeFormatError(ValueError):
    """Raised when a pickle payload or non-safetensors weight file is encountered."""


class CacheStaleError(ValueError):
    """Raised when cached hidden states or checkpoints are missing or stale."""


class SplitLeakageError(ValueError):
    """Raised when train/held-out split leakage or invalid split schema is detected."""


@dataclass(frozen=True)
class Config:
    model: Path
    clips: Path
    det_dir: Path
    shard: Path
    cache: Path

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Config":
        src = os.environ if env is None else env
        missing = [
            k
            for k in ("H66_MODEL", "H66_CLIPS", "H66_DET_DIR", "H66_SHARD", "H66_CACHE")
            if not src.get(k)
        ]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
        return cls(
            model=Path(src["H66_MODEL"]),
            clips=Path(src["H66_CLIPS"]),
            det_dir=Path(src["H66_DET_DIR"]),
            shard=Path(src["H66_SHARD"]),
            cache=Path(src["H66_CACHE"]),
        )


@dataclass(frozen=True)
class WindowSliceResult:
    waves: list[Any]
    segment_ids: list[int]
    start_samples: list[int]
    n_segments: int
    skipped_empty_segments: int
    segment_window_counts: tuple[int, ...]


@dataclass(frozen=True)
class ConsolidatedDetection:
    segment_id: int
    start_sample: int
    last_start_sample: int
    end_sample: int
    n_windows: int
    max_prob: float


@dataclass(frozen=True)
class ClsSplitAudit:
    n_total: int
    split_counts: dict[str, int]
    session_counts: dict[str, int]
    session_overlap_train_heldout: int
    session_overlap_val_test: int
    day_overlap_train_heldout: int
    shared_days_train_heldout: tuple[str, ...]
    missing_train_classes: tuple[str, ...]
    missing_heldout_classes: tuple[str, ...]
    nan_snr_train: int
    nan_snr_heldout: int
    has_session_col: bool
    has_sha256_col: bool


@dataclass(frozen=True)
class DetSplitAudit:
    split_counts: dict[str, int]
    exact_byte_overlap_det_train_heldout: int
    exact_byte_overlap_det_train_cls_heldout: int
    session_columns_found: tuple[str, ...]
    session_disjointness_verified: bool
    session_overlap_det_train_heldout: int | None
    session_overlap_det_train_cls_heldout: int | None
    warnings: tuple[str, ...]


# ---------------------------------------------------------------------------
# Fail-closed format validation (safetensors + no-pickle .npy/.npz)
# ---------------------------------------------------------------------------


def validate_safetensors_file(path: str | Path) -> Path:
    """Validate that `path` is a readable .safetensors file with a valid binary header.

    Checks `.suffix == '.safetensors'` on the given path (so Hugging Face snapshot
    symlinks like `model.safetensors -> ../../blobs/<sha256>` are supported) while
    validating the actual bytes of the target file so disguised pickle/zip files fail
    closed before any loader touches them.
    """
    p = Path(path)
    if p.suffix.lower() != ".safetensors":
        raise UnsafeFormatError(
            f"Refusing non-safetensors weight file '{p}': only .safetensors weights are allowed."
        )
    if not p.exists() or not p.is_file():
        raise UnsafeFormatError(f"Safetensors weight file does not exist or is not a file: '{p}'")
    file_size = p.stat().st_size
    if file_size < 8:
        raise UnsafeFormatError(f"Invalid safetensors file '{p}': smaller than 8-byte header length.")
    with p.open("rb") as f:
        header_len_bytes = f.read(8)
        header_len = struct.unpack("<Q", header_len_bytes)[0]
        if header_len == 0 or header_len > MAX_SAFETENSORS_HEADER_BYTES or header_len > file_size - 8:
            raise UnsafeFormatError(
                f"Invalid safetensors header length {header_len} for '{p}' (file size {file_size})."
            )
        header_raw = f.read(header_len)
    try:
        header = json.loads(header_raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UnsafeFormatError(f"Corrupt or non-safetensors header in '{p}': {exc}") from exc
    if not isinstance(header, dict):
        raise UnsafeFormatError(f"Safetensors header in '{p}' must be a JSON object.")
    data_size = file_size - 8 - header_len
    tensor_count = 0
    for key, entry in header.items():
        if key == "__metadata__":
            if not isinstance(entry, dict):
                raise UnsafeFormatError(f"Invalid __metadata__ block in '{p}'.")
            continue
        if not isinstance(entry, dict):
            raise UnsafeFormatError(f"Invalid tensor entry '{key}' in '{p}'.")
        dtype = entry.get("dtype")
        shape = entry.get("shape")
        offsets = entry.get("data_offsets")
        if not isinstance(dtype, str) or not dtype:
            raise UnsafeFormatError(f"Invalid dtype for tensor '{key}' in '{p}'.")
        if not isinstance(shape, list) or not all(
            isinstance(d, int) and not isinstance(d, bool) and d >= 0 for d in shape
        ):
            raise UnsafeFormatError(f"Invalid shape for tensor '{key}' in '{p}'.")
        if (
            not isinstance(offsets, list)
            or len(offsets) != 2
            or not all(isinstance(o, int) and not isinstance(o, bool) for o in offsets)
        ):
            raise UnsafeFormatError(f"Invalid data_offsets for tensor '{key}' in '{p}'.")
        start, end = offsets
        if start < 0 or end < start or end > data_size:
            raise UnsafeFormatError(
                f"Out-of-bounds data_offsets {offsets} (data_size={data_size}) for tensor '{key}' in '{p}'."
            )
        tensor_count += 1
    if tensor_count == 0:
        raise UnsafeFormatError(f"Safetensors file '{p}' contains no tensors.")
    return p


def _check_relative_shard_path(model_dir: Path, shard_name: str) -> Path:
    if not isinstance(shard_name, str) or not shard_name:
        raise UnsafeFormatError(f"Invalid shard filename in safetensors index: {shard_name!r}")
    rel = Path(shard_name)
    if rel.is_absolute() or ".." in rel.parts:
        raise UnsafeFormatError(f"Disallowed shard path in safetensors index: '{shard_name}'")
    return model_dir / rel


def validate_safetensors_model_dir(model_dir: str | Path) -> tuple[Path, ...]:
    """Fail closed if `model_dir` lacks safetensors weights or contains pickle/other weights."""
    root = Path(model_dir)
    if not root.exists() or not root.is_dir():
        raise UnsafeFormatError(
            f"H66_MODEL must be an existing local directory with safetensors weights: '{root}'"
        )
    config_path = root / "config.json"
    if not config_path.is_file():
        raise UnsafeFormatError(f"Missing config.json in model directory: '{root}'")
    try:
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UnsafeFormatError(f"Invalid config.json in '{root}': {exc}") from exc
    if not isinstance(cfg, dict):
        raise UnsafeFormatError(f"config.json in '{root}' must be a JSON object.")
    if "auto_map" in cfg:
        raise UnsafeFormatError(
            f"Refusing model directory '{root}' with config.json auto_map (remote code disallowed)."
        )

    disallowed: list[str] = []
    discovered_safetensors: list[Path] = []
    for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
        dp = Path(dirpath)
        for fname in sorted(filenames):
            fp = dp / fname
            low = fname.lower()
            suffix = fp.suffix.lower()
            if suffix in DISALLOWED_WEIGHT_SUFFIXES or low.endswith(".bin.index.json"):
                disallowed.append(str(fp.relative_to(root)))
            elif suffix == ".safetensors":
                discovered_safetensors.append(fp)

    if disallowed:
        raise UnsafeFormatError(
            f"Refusing model directory '{root}': found disallowed non-safetensors/pickle files: "
            f"{', '.join(disallowed)}"
        )

    index_path = root / "model.safetensors.index.json"
    if index_path.is_file():
        try:
            index_obj = json.loads(index_path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise UnsafeFormatError(f"Invalid safetensors index '{index_path}': {exc}") from exc
        weight_map = index_obj.get("weight_map") if isinstance(index_obj, dict) else None
        if not isinstance(weight_map, dict) or not weight_map:
            raise UnsafeFormatError(f"Safetensors index '{index_path}' lacks a valid weight_map.")
        shard_paths = sorted(
            {_check_relative_shard_path(root, shard) for shard in weight_map.values()}
        )
        for sp in shard_paths:
            validate_safetensors_file(sp)
        return tuple(shard_paths)

    if not discovered_safetensors:
        raise UnsafeFormatError(
            f"No .safetensors weight files found in model directory '{root}'."
        )
    for sp in discovered_safetensors:
        validate_safetensors_file(sp)
    return tuple(sorted(discovered_safetensors))


def _descr_contains_object(descr: Any) -> bool:
    if isinstance(descr, str):
        return "O" in descr
    if isinstance(descr, (list, tuple)):
        return any(_descr_contains_object(item) for item in descr)
    return True


def validate_npy_bytes(raw: bytes, label: str = "<memory>") -> dict[str, Any]:
    """Validate raw .npy bytes in pure stdlib and reject pickle/object dtypes."""
    if len(raw) < 10 or raw[:6] != b"\x93NUMPY":
        raise UnsafeFormatError(
            f"Refusing non-NPY or raw pickle payload in '{label}' (missing NUMPY magic)."
        )
    major, minor = raw[6], raw[7]
    if major == 1:
        header_len = struct.unpack("<H", raw[8:10])[0]
        hdr_start = 10
    elif major in (2, 3):
        if len(raw) < 12:
            raise UnsafeFormatError(f"Truncated NPY v{major}.{minor} header in '{label}'.")
        header_len = struct.unpack("<I", raw[8:12])[0]
        hdr_start = 12
    else:
        raise UnsafeFormatError(f"Unsupported NPY format version {major}.{minor} in '{label}'.")
    hdr_end = hdr_start + header_len
    if hdr_end > len(raw):
        raise UnsafeFormatError(f"Truncated NPY header in '{label}'.")
    encoding = "utf-8" if major >= 3 else "latin1"
    try:
        header_text = raw[hdr_start:hdr_end].decode(encoding).strip()
        header = ast.literal_eval(header_text)
    except Exception as exc:
        raise UnsafeFormatError(f"Invalid NPY header in '{label}': {exc}") from exc
    if not isinstance(header, dict) or "descr" not in header or "shape" not in header:
        raise UnsafeFormatError(f"Malformed NPY header dict in '{label}'.")
    if _descr_contains_object(header["descr"]):
        raise UnsafeFormatError(
            f"Refusing pickled object-dtype NPY array (descr={header['descr']!r}) in '{label}'."
        )
    return header


def validate_npy_no_pickle(path: str | Path) -> dict[str, Any]:
    """Fail closed if a .npy file is pickled, object-dtype, or not a valid .npy file."""
    p = Path(path)
    if not p.is_file():
        raise UnsafeFormatError(f"Expected .npy file does not exist: '{p}'")
    with p.open("rb") as f:
        head = f.read(65536)
    if len(head) >= 12 and head[:6] == b"\x93NUMPY":
        major = head[6]
        if major == 1:
            needed = 10 + struct.unpack("<H", head[8:10])[0]
        elif major in (2, 3):
            needed = 12 + struct.unpack("<I", head[8:12])[0]
        else:
            needed = len(head)
        if needed > len(head):
            with p.open("rb") as f:
                head = f.read(needed)
    return validate_npy_bytes(head, label=str(p))


def validate_npz_no_pickle(path: str | Path) -> tuple[str, ...]:
    """Fail closed if a .npz archive contains pickle/object arrays or non-.npy entries."""
    p = Path(path)
    if not p.is_file():
        raise UnsafeFormatError(f"Expected .npz file does not exist: '{p}'")
    if not zipfile.is_zipfile(p):
        raise UnsafeFormatError(
            f"Refusing non-zip .npz file '{p}' (possible raw pickle or corrupt cache)."
        )
    members: list[str] = []
    try:
        with zipfile.ZipFile(p, "r") as zf:
            infos = zf.infolist()
            if not infos:
                raise UnsafeFormatError(f"Empty .npz archive: '{p}'")
            for info in infos:
                name = info.filename
                if name.startswith("/") or ".." in Path(name).parts:
                    raise UnsafeFormatError(f"Unsafe zip member path '{name}' in '{p}'.")
                if not name.endswith(".npy"):
                    raise UnsafeFormatError(
                        f"Refusing non-.npy member '{name}' inside .npz archive '{p}'."
                    )
                with zf.open(info, "r") as mf:
                    prefix = mf.read(65536)
                    if len(prefix) >= 12 and prefix[:6] == b"\x93NUMPY":
                        major = prefix[6]
                        needed = (
                            10 + struct.unpack("<H", prefix[8:10])[0]
                            if major == 1
                            else (12 + struct.unpack("<I", prefix[8:12])[0] if major in (2, 3) else len(prefix))
                        )
                        if needed > len(prefix):
                            prefix += mf.read(needed - len(prefix))
                validate_npy_bytes(prefix, label=f"{p}:{name}")
                members.append(name[:-4])
    except zipfile.BadZipFile as exc:
        raise UnsafeFormatError(f"Corrupt .npz archive '{p}': {exc}") from exc
    return tuple(members)


# ---------------------------------------------------------------------------
# Fingerprinting and cache validation / invalidation
# ---------------------------------------------------------------------------


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def compute_model_fingerprint(model_dir: str | Path) -> str:
    root = Path(model_dir)
    weight_paths = validate_safetensors_model_dir(root)
    files_to_hash = [root / "config.json", *weight_paths]
    index_path = root / "model.safetensors.index.json"
    if index_path.is_file():
        files_to_hash.append(index_path)
    items = [
        (str(p.relative_to(root).as_posix()), sha256_file(p))
        for p in sorted(set(files_to_hash))
    ]
    return sha256_json({"schema": CACHE_SCHEMA_VERSION, "model_files": items})


def compute_cls_fingerprint(
    model_fp: str,
    clips_dir: str | Path,
    labels_rows: Sequence[dict[str, Any]] | None = None,
) -> str:
    root = Path(clips_dir)
    labels_path = root / "labels.csv"
    if not labels_path.is_file():
        raise FileNotFoundError(f"Missing labels.csv in '{root}'")
    labels_sha = sha256_file(labels_path)
    if labels_rows is None:
        with labels_path.open("r", encoding="utf-8", newline="") as f:
            labels_rows = list(csv.DictReader(f))
    wav_manifest = []
    for row in labels_rows:
        rel = str(row["file"])
        wp = root / rel
        if not wp.is_file():
            raise FileNotFoundError(f"Missing clip WAV referenced by labels.csv: '{wp}'")
        wav_manifest.append((rel, wp.stat().st_size))
    return sha256_json(
        {
            "schema": CACHE_SCHEMA_VERSION,
            "model": model_fp,
            "labels_csv_sha256": labels_sha,
            "wav_manifest_sha256": sha256_json(wav_manifest),
            "sr": SR,
            "types": list(TYPES),
        }
    )


def compute_det_fingerprint(model_fp: str, det_dir: str | Path, split: str) -> str:
    pq_path = Path(det_dir) / f"detection-{split}.parquet"
    if not pq_path.is_file():
        raise FileNotFoundError(f"Missing detection parquet: '{pq_path}'")
    return sha256_json(
        {
            "schema": CACHE_SCHEMA_VERSION,
            "model": model_fp,
            "split": split,
            "parquet_sha256": sha256_file(pq_path),
            "sr": SR,
            "types": list(TYPES),
            "det_map": DET_MAP,
        }
    )


def compute_shard_fingerprint(model_fp: str, shard_path: str | Path) -> str:
    sp = Path(shard_path)
    if not sp.is_file():
        raise FileNotFoundError(f"Missing shard parquet: '{sp}'")
    return sha256_json(
        {
            "schema": CACHE_SCHEMA_VERSION,
            "model": model_fp,
            "shard_sha256": sha256_file(sp),
            "sr": SR,
            "win_samples": SHARD_WIN_SAMPLES,
            "hop_samples": SHARD_HOP_SAMPLES,
            "target_seconds": SHARD_TARGET_SECONDS,
        }
    )


def compute_train_fingerprint(model_fp: str, cls_fp: str, det_train_fp: str) -> str:
    return sha256_json(
        {
            "schema": CACHE_SCHEMA_VERSION,
            "model": model_fp,
            "cls": cls_fp,
            "det_train": det_train_fp,
            "start_layer": 8,
            "seed": 0,
            "epochs": 3,
        }
    )


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def cache_entry_status(
    cache_dir: str | Path,
    name: str,
    expected_fingerprint: str,
    *,
    companion_npy: Sequence[str] = (),
    require_shard_meta: bool = False,
) -> tuple[bool, str]:
    """Check whether a cached feature set is present, safe, and matches expected_fingerprint."""
    cdir = Path(cache_dir)
    npz_path = cdir / f"{name}.npz"
    meta_path = cdir / f"{name}.meta.json"
    if not npz_path.is_file():
        return False, "missing_npz"
    if not meta_path.is_file():
        return False, "missing_meta_legacy_or_unverified"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return False, "corrupt_meta_json"
    if not isinstance(meta, dict):
        return False, "invalid_meta_type"
    if meta.get("cache_schema_version") != CACHE_SCHEMA_VERSION:
        return False, f"schema_version_mismatch:{meta.get('cache_schema_version')}!={CACHE_SCHEMA_VERSION}"
    if meta.get("name") != name:
        return False, f"name_mismatch:{meta.get('name')}!={name}"
    if meta.get("fingerprint") != expected_fingerprint:
        return False, "fingerprint_mismatch"

    try:
        members = set(validate_npz_no_pickle(npz_path))
    except UnsafeFormatError as exc:
        return False, f"unsafe_or_corrupt_npz:{exc}"
    required_members = {"H4flat", "H8flat", "off", "FL", "extract_s"}
    if require_shard_meta:
        required_members |= {"segment_ids", "start_samples"}
    missing_members = sorted(required_members - members)
    if missing_members:
        return False, f"missing_npz_members:{','.join(missing_members)}"

    for comp in companion_npy:
        cp = cdir / comp
        if not cp.is_file():
            return False, f"missing_companion:{comp}"
        try:
            validate_npy_no_pickle(cp)
        except UnsafeFormatError as exc:
            return False, f"unsafe_companion:{comp}:{exc}"

    if require_shard_meta:
        smeta_path = cdir / "shard_meta.json"
        if not smeta_path.is_file():
            return False, "missing_shard_meta"
        try:
            smeta = json.loads(smeta_path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return False, "corrupt_shard_meta"
        if not isinstance(smeta, dict):
            return False, "invalid_shard_meta"
        if smeta.get("cache_schema_version") != CACHE_SCHEMA_VERSION:
            return False, "shard_meta_schema_mismatch"
        if smeta.get("fingerprint") != expected_fingerprint:
            return False, "shard_meta_fingerprint_mismatch"
        for req_k in ("audio_s", "windows", "n_segments", "window_samples", "hop_samples"):
            if req_k not in smeta:
                return False, f"shard_meta_missing:{req_k}"

    return True, "ok"


def invalidate_stale_cache(
    cache_dir: str | Path,
    name: str,
    *,
    companion_files: Sequence[str] = (),
    invalidate_models: bool = False,
) -> list[str]:
    """Delete stale cache files for `name` (and downstream checkpoints when training inputs change)."""
    cdir = Path(cache_dir)
    targets = [f"{name}.npz", f"{name}.meta.json", *companion_files]
    if invalidate_models:
        targets.extend(
            [
                "top4.safetensors",
                "top4.safetensors.meta.json",
                "top4_over.safetensors",
                "top4_over.safetensors.meta.json",
                "preds_top4.npz",
                "preds_top4over.npz",
            ]
        )
    removed: list[str] = []
    for rel in dict.fromkeys(targets):
        p = cdir / rel
        if p.exists() or p.is_symlink():
            p.unlink()
            removed.append(rel)
    return removed


def assert_cache_valid(
    cache_dir: str | Path,
    name: str,
    expected_fingerprint: str,
    *,
    companion_npy: Sequence[str] = (),
    require_shard_meta: bool = False,
) -> None:
    ok, reason = cache_entry_status(
        cache_dir,
        name,
        expected_fingerprint,
        companion_npy=companion_npy,
        require_shard_meta=require_shard_meta,
    )
    if not ok:
        raise CacheStaleError(
            f"Cache entry '{name}' in '{cache_dir}' is stale or invalid ({reason}). "
            "Re-run the 'extract' phase to rebuild caches cleanly."
        )


def validate_checkpoint_cache(ckpt_path: str | Path, expected_train_fingerprint: str) -> Path:
    """Validate that a fine-tuned .safetensors checkpoint is safe and matches current inputs."""
    p = validate_safetensors_file(ckpt_path)
    meta_path = Path(f"{p}.meta.json")
    if not meta_path.is_file():
        raise CacheStaleError(
            f"Checkpoint '{p}' lacks cache metadata '{meta_path.name}' (legacy or unverified). "
            "Re-run the 'train' phase."
        )
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CacheStaleError(f"Corrupt checkpoint metadata '{meta_path}': {exc}") from exc
    if (
        not isinstance(meta, dict)
        or meta.get("cache_schema_version") != CACHE_SCHEMA_VERSION
        or meta.get("train_fingerprint") != expected_train_fingerprint
    ):
        raise CacheStaleError(
            f"Checkpoint '{p}' is stale for the current model/training inputs. Re-run 'train'."
        )
    return p


# ---------------------------------------------------------------------------
# Segment-aware sliding windows & within-segment-only detection consolidation
# ---------------------------------------------------------------------------


def slice_segment_windows(
    segments: Sequence[Any],
    *,
    win_samples: int = SHARD_WIN_SAMPLES,
    hop_samples: int = SHARD_HOP_SAMPLES,
) -> WindowSliceResult:
    """Slice independent recording segments into windows while preserving segment IDs and start offsets.

    Each non-empty segment is windowed independently with `win_samples` (default 1.0 s)
    and `hop_samples` (default 0.25 s). Short non-empty segments (< win_samples) yield a
    single window at start_sample=0. Empty 0-sample segments are skipped and counted.
    """
    if not isinstance(win_samples, int) or isinstance(win_samples, bool) or win_samples <= 0:
        raise ValueError(f"win_samples must be a positive int, got {win_samples!r}")
    if not isinstance(hop_samples, int) or isinstance(hop_samples, bool) or hop_samples <= 0:
        raise ValueError(f"hop_samples must be a positive int, got {hop_samples!r}")

    waves: list[Any] = []
    segment_ids: list[int] = []
    start_samples: list[int] = []
    segment_window_counts: list[int] = []
    skipped_empty = 0

    for seg_idx, seg in enumerate(segments):
        n = len(seg)
        if n == 0:
            skipped_empty += 1
            continue
        count = 0
        for s in range(0, max(1, n - win_samples + 1), hop_samples):
            waves.append(seg[s : s + win_samples])
            segment_ids.append(seg_idx)
            start_samples.append(s)
            count += 1
        segment_window_counts.append(count)

    return WindowSliceResult(
        waves=waves,
        segment_ids=segment_ids,
        start_samples=start_samples,
        n_segments=len(segment_window_counts),
        skipped_empty_segments=skipped_empty,
        segment_window_counts=tuple(segment_window_counts),
    )


def consolidate_segment_detections(
    probs_whistle: Sequence[float],
    segment_ids: Sequence[int],
    start_samples: Sequence[int],
    *,
    threshold: float = 0.5,
    max_gap_samples: int = SHARD_MAX_MERGE_GAP_SAMPLES,
    win_samples: int = SHARD_WIN_SAMPLES,
) -> list[ConsolidatedDetection]:
    """Consolidate positive window detections (p >= threshold) with start spacing <= max_gap_samples
    strictly WITHIN each independent recording segment.

    Positive windows from different segments are never merged, regardless of adjacency
    in the flattened window sequence or start_sample values.
    """
    n = len(probs_whistle)
    if len(segment_ids) != n or len(start_samples) != n:
        raise ValueError(
            f"Length mismatch: probs={n}, segment_ids={len(segment_ids)}, start_samples={len(start_samples)}"
        )
    if not math.isfinite(threshold) or threshold < 0.0 or threshold > 1.0:
        raise ValueError(f"threshold must be finite in [0, 1], got {threshold!r}")
    if (
        not isinstance(max_gap_samples, int)
        or isinstance(max_gap_samples, bool)
        or max_gap_samples < 0
    ):
        raise ValueError(f"max_gap_samples must be a non-negative int, got {max_gap_samples!r}")
    if not isinstance(win_samples, int) or isinstance(win_samples, bool) or win_samples <= 0:
        raise ValueError(f"win_samples must be a positive int, got {win_samples!r}")

    seen_keys: set[tuple[int, int]] = set()
    positives_by_seg: dict[int, list[tuple[int, float]]] = {}
    seg_order: list[int] = []

    for i in range(n):
        p = float(probs_whistle[i])
        if not math.isfinite(p) or p < -1e-6 or p > 1.0 + 1e-6:
            raise ValueError(f"Invalid probability {probs_whistle[i]!r} at window index {i}")
        seg = segment_ids[i]
        start = start_samples[i]
        if isinstance(seg, bool) or not isinstance(seg, (int,)) and not hasattr(seg, "__index__"):
            raise ValueError(f"Invalid segment_id {seg!r} at window index {i}")
        if isinstance(start, bool) or not isinstance(start, (int,)) and not hasattr(start, "__index__"):
            raise ValueError(f"Invalid start_sample {start!r} at window index {i}")
        seg_i = int(seg)
        start_i = int(start)
        if start_i < 0:
            raise ValueError(f"Negative start_sample {start_i} at window index {i}")
        key = (seg_i, start_i)
        if key in seen_keys:
            raise ValueError(f"Duplicate window (segment_id={seg_i}, start_sample={start_i})")
        seen_keys.add(key)

        if p >= threshold:
            if seg_i not in positives_by_seg:
                positives_by_seg[seg_i] = []
                seg_order.append(seg_i)
            positives_by_seg[seg_i].append((start_i, p))

    detections: list[ConsolidatedDetection] = []
    for seg_i in seg_order:
        pts = sorted(positives_by_seg[seg_i], key=lambda item: item[0])
        cur_start, cur_prob = pts[0]
        cur_last = cur_start
        cur_count = 1
        cur_max_p = cur_prob
        for start_i, p in pts[1:]:
            if start_i - cur_last <= max_gap_samples:
                cur_last = start_i
                cur_count += 1
                if p > cur_max_p:
                    cur_max_p = p
            else:
                detections.append(
                    ConsolidatedDetection(
                        segment_id=seg_i,
                        start_sample=cur_start,
                        last_start_sample=cur_last,
                        end_sample=cur_last + win_samples,
                        n_windows=cur_count,
                        max_prob=cur_max_p,
                    )
                )
                cur_start = start_i
                cur_last = start_i
                cur_count = 1
                cur_max_p = p
        detections.append(
            ConsolidatedDetection(
                segment_id=seg_i,
                start_sample=cur_start,
                last_start_sample=cur_last,
                end_sample=cur_last + win_samples,
                n_windows=cur_count,
                max_prob=cur_max_p,
            )
        )
    return detections


def count_naive_flat_detections(
    probs_whistle: Sequence[float],
    *,
    threshold: float = 0.5,
    max_gap_hops: int = 4,
) -> int:
    """Legacy flat-index count (diagnostic only, to report cross-segment merges prevented)."""
    idx = [i for i, p in enumerate(probs_whistle) if float(p) >= threshold]
    if not idx:
        return 0
    return sum(1 for a, b in zip(idx, idx[1:]) if (b - a) > max_gap_hops) + 1


# ---------------------------------------------------------------------------
# Split-leakage audit, train-fit SNR terciles, encoder & gate helpers
# ---------------------------------------------------------------------------


def parse_day(session: str) -> str | None:
    from datetime import datetime

    # The year followed by a clock time can also match a numeric date regex.
    if session.startswith("Exp_"):
        try:
            return datetime.strptime(session.rsplit("_", 1)[0], "Exp_%d_%b_%Y").date().isoformat()
        except ValueError:
            return None
    if session == "13-11-19-1221":
        return "2019-11-13"
    m = DAY_RE.search(str(session))
    if m:
        try:
            digits = re.sub(r"[-_]", "", m.group(1))
            return datetime.strptime(digits, "%Y%m%d").date().isoformat()
        except ValueError:
            pass
    return None


def _is_finite_number(val: Any) -> bool:
    if val is None or val == "":
        return False
    try:
        return math.isfinite(float(val))
    except (TypeError, ValueError):
        return False


def audit_cls_splits(rows: Sequence[dict[str, Any]]) -> ClsSplitAudit:
    """Validate classification labels.csv schema and fail closed on train/held-out leakage."""
    if not rows:
        raise SplitLeakageError("Classification labels table is empty.")

    split_counts = {s: 0 for s in VALID_SPLITS}
    files_by_split: dict[str, set[str]] = defaultdict(set)
    sha_by_split: dict[str, set[str]] = defaultdict(set)
    sessions_by_split: dict[str, set[str]] = defaultdict(set)
    days_by_split: dict[str, set[str]] = defaultdict(set)
    classes_train: set[str] = set()
    classes_heldout: set[str] = set()
    nan_snr_train = 0
    nan_snr_heldout = 0
    has_session_col = False
    has_sha256_col = False

    type_set = set(TYPES)
    for i, row in enumerate(rows):
        split = str(row.get("split", "")).strip()
        if split not in split_counts:
            raise SplitLeakageError(
                f"Unexpected split value {split!r} at row {i}; expected one of {VALID_SPLITS}."
            )
        label_name = str(row.get("label_name", "")).strip()
        if label_name not in type_set:
            raise SplitLeakageError(
                f"Unexpected label_name {label_name!r} at row {i}; expected one of {TYPES}."
            )
        split_counts[split] += 1

        rel_file = str(row.get("file", "")).strip()
        if rel_file:
            files_by_split[split].add(rel_file)

        sha = str(row.get("sha256", "")).strip() if "sha256" in row and row.get("sha256") is not None else ""
        if sha and sha.lower() != "nan":
            has_sha256_col = True
            sha_by_split[split].add(sha)

        sess = str(row.get("name", "")).strip() if "name" in row and row.get("name") is not None else ""
        if sess and sess.lower() != "nan":
            has_session_col = True
            sessions_by_split[split].add(sess)
            day = parse_day(sess)
            if day is not None:
                days_by_split[split].add(day)

        is_train = split == "train"
        if is_train:
            classes_train.add(label_name)
            if not _is_finite_number(row.get("snr_db")):
                nan_snr_train += 1
        else:
            classes_heldout.add(label_name)
            if not _is_finite_number(row.get("snr_db")):
                nan_snr_heldout += 1

    if split_counts["train"] == 0:
        raise SplitLeakageError("Classification labels have 0 training rows.")
    if split_counts["validation"] + split_counts["test"] == 0:
        raise SplitLeakageError("Classification labels have 0 held-out (validation+test) rows.")

    held_files = files_by_split["validation"] | files_by_split["test"]
    file_overlap = files_by_split["train"] & held_files
    if file_overlap:
        raise SplitLeakageError(
            f"Train/held-out file overlap detected ({len(file_overlap)} files, e.g. {sorted(file_overlap)[0]})."
        )

    held_sha = sha_by_split["validation"] | sha_by_split["test"]
    sha_overlap = sha_by_split["train"] & held_sha
    if sha_overlap:
        raise SplitLeakageError(
            f"Train/held-out audio SHA-256 overlap detected ({len(sha_overlap)} clips)."
        )

    held_sessions = sessions_by_split["validation"] | sessions_by_split["test"]
    sess_overlap_tr = sessions_by_split["train"] & held_sessions
    if sess_overlap_tr:
        raise SplitLeakageError(
            f"Train/held-out session overlap detected ({len(sess_overlap_tr)} sessions, "
            f"e.g. {sorted(sess_overlap_tr)[0]})."
        )
    sess_overlap_vt = sessions_by_split["validation"] & sessions_by_split["test"]
    held_days = days_by_split["validation"] | days_by_split["test"]
    shared_days = tuple(sorted(days_by_split["train"] & held_days))

    return ClsSplitAudit(
        n_total=len(rows),
        split_counts=split_counts,
        session_counts={s: len(sessions_by_split[s]) for s in VALID_SPLITS},
        session_overlap_train_heldout=0,
        session_overlap_val_test=len(sess_overlap_vt),
        day_overlap_train_heldout=len(shared_days),
        shared_days_train_heldout=shared_days,
        missing_train_classes=tuple(t for t in TYPES if t not in classes_train),
        missing_heldout_classes=tuple(t for t in TYPES if t not in classes_heldout),
        nan_snr_train=nan_snr_train,
        nan_snr_heldout=nan_snr_heldout,
        has_session_col=has_session_col,
        has_sha256_col=has_sha256_col,
    )


def audit_det_splits(
    det_meta_by_split: dict[str, dict[str, Any]],
    *,
    cls_heldout_sha256: Iterable[str] = (),
    cls_heldout_sessions: Iterable[str] = (),
) -> DetSplitAudit:
    """Audit detection-{train,validation,test} splits for exact audio and session overlap.

    `det_meta_by_split[split]` is expected to contain:
      - `n`: int
      - `audio_sha256`: set/list of hex digests
      - `session_columns`: list/tuple of discovered session-like column names
      - `sessions`: set/list of non-empty session identifiers (if any session column exists)
    """
    for split in VALID_SPLITS:
        if split not in det_meta_by_split:
            raise SplitLeakageError(f"Missing detection split metadata for '{split}'.")

    split_counts = {s: int(det_meta_by_split[s]["n"]) for s in VALID_SPLITS}
    tr_sha = set(det_meta_by_split["train"].get("audio_sha256", ()))
    he_sha = set(det_meta_by_split["validation"].get("audio_sha256", ())) | set(
        det_meta_by_split["test"].get("audio_sha256", ())
    )
    det_byte_overlap = tr_sha & he_sha
    if det_byte_overlap:
        raise SplitLeakageError(
            f"Detection train/held-out exact audio-byte overlap detected ({len(det_byte_overlap)} windows)."
        )

    cls_he_sha_set = {s for s in cls_heldout_sha256 if s}
    cross_byte_overlap = tr_sha & cls_he_sha_set
    if cross_byte_overlap:
        raise SplitLeakageError(
            f"Cross-dataset det_train vs cls held-out exact audio-byte overlap detected "
            f"({len(cross_byte_overlap)} clips)."
        )

    common = set(SESSION_META_CANDIDATE_COLS)
    for split in VALID_SPLITS:
        common.intersection_update(det_meta_by_split[split].get("session_columns", ()))
    all_sess_cols = tuple(sorted(common))
    warnings: list[str] = []
    if common and all(det_meta_by_split[s].get("sessions") for s in VALID_SPLITS):
        tr_sess = {str(x) for x in det_meta_by_split["train"].get("sessions", ()) if str(x)}
        he_sess = {
            str(x)
            for s in ("validation", "test")
            for x in det_meta_by_split[s].get("sessions", ())
            if str(x)
        }
        det_sess_overlap = tr_sess & he_sess
        if det_sess_overlap:
            raise SplitLeakageError(
                f"Detection train/held-out session overlap detected ({len(det_sess_overlap)} sessions)."
            )
        cls_he_sess_set = {str(x) for x in cls_heldout_sessions if str(x)}
        cross_sess_overlap = tr_sess & cls_he_sess_set
        if cross_sess_overlap:
            raise SplitLeakageError(
                f"Cross-dataset det_train vs cls held-out session overlap detected "
                f"({len(cross_sess_overlap)} sessions)."
            )
        sess_verified = True
        sess_ov_det: int | None = 0
        sess_ov_cross: int | None = 0
    else:
        sess_verified = False
        sess_ov_det = None
        sess_ov_cross = None
        warnings.append(
            "Detection parquet files lack session/recording metadata columns; exact audio-byte "
            "overlap is 0, but same-session cropped-window overlap between det_train and "
            "cls/det held-out cannot be verified from parquet metadata alone."
        )

    return DetSplitAudit(
        split_counts=split_counts,
        exact_byte_overlap_det_train_heldout=0,
        exact_byte_overlap_det_train_cls_heldout=0,
        session_columns_found=all_sess_cols,
        session_disjointness_verified=sess_verified,
        session_overlap_det_train_heldout=sess_ov_det,
        session_overlap_det_train_cls_heldout=sess_ov_cross,
        warnings=tuple(warnings),
    )


def _quantile_linear(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo]) * (1.0 - frac) + float(sorted_vals[hi]) * frac


def fit_train_snr_terciles(train_snrs: Sequence[Any]) -> tuple[float, float]:
    """Fit SNR tercile cutoffs strictly on finite training SNR values."""
    vals = sorted(float(v) for v in train_snrs if _is_finite_number(v))
    if len(vals) < 3:
        raise ValueError(f"Need at least 3 finite training SNR values, got {len(vals)}.")
    return (_quantile_linear(vals, 1.0 / 3.0), _quantile_linear(vals, 2.0 / 3.0))


def assign_snr_terciles(
    snrs: Sequence[Any],
    cuts: tuple[float, float],
) -> dict[str, list[int]]:
    """Partition indices into train-fit SNR terciles plus an explicit `snr_missing` bucket."""
    q1, q2 = cuts
    buckets: dict[str, list[int]] = {
        "snr_low": [],
        "snr_mid": [],
        "snr_high": [],
        "snr_missing": [],
    }
    for i, raw in enumerate(snrs):
        if not _is_finite_number(raw):
            buckets["snr_missing"].append(i)
            continue
        v = float(raw)
        if v <= q1:
            buckets["snr_low"].append(i)
        elif v <= q2:
            buckets["snr_mid"].append(i)
        else:
            buckets["snr_high"].append(i)
    return buckets


def validate_encoder_assumptions(config: Any, start_layer: int) -> None:
    """Guard assumptions required for exact cached hidden-state fine-tuning."""
    if not getattr(config, "do_stable_layer_norm", False):
        raise ValueError(
            "Cached layer-k hidden-state fine-tuning requires a stable-LN (pre-LN) Wav2Vec2 "
            "encoder (config.do_stable_layer_norm=True); post-LN encoders are not exact."
        )
    num_layers = getattr(config, "num_hidden_layers", None)
    if not isinstance(num_layers, int) or start_layer < 0 or start_layer >= num_layers:
        raise ValueError(
            f"Invalid start_layer={start_layer} for encoder with num_hidden_layers={num_layers!r}."
        )
    hidden_size = getattr(config, "hidden_size", None)
    if not isinstance(hidden_size, int) or hidden_size <= 0:
        raise ValueError(f"Invalid encoder hidden_size={hidden_size!r}.")


def summarize_pilot_gates(
    *,
    macro_recall_10: float,
    curated_window_recall: float,
    curated_window_precision: float,
    is_exploratory: bool = False,
) -> dict[str, Any]:
    """Evaluate H66's pilot checks and separate them explicitly from H60 continuous event gates.

    Note:
    - `pilot_type_10class_macro_recall_pass`: isolated-clip 10-class macro recall >= 0.85
      (distinct from H60's frozen >=0.85 type accuracy on matched continuous signature events).
    - `pilot_curated_window_pass`: balanced 0.5 s curated-window recall >= 0.90 and
      precision >= 0.90 (distinct from H60's frozen continuous-audio event gates: >=2 h
      gold stretches, event recall >=0.90 overall / >=0.80 overlap-dense, event precision
      >=0.90, onset MAE <=50 ms).
    - An exploratory iteration (`is_exploratory=True`) is never promoted to `supported`.
    """
    type_ok = math.isfinite(macro_recall_10) and macro_recall_10 >= 0.85
    win_rec_ok = math.isfinite(curated_window_recall) and curated_window_recall >= 0.90
    win_prec_ok = math.isfinite(curated_window_precision) and curated_window_precision >= 0.90
    win_ok = win_rec_ok and win_prec_ok
    pilot_ok = type_ok and win_ok
    if is_exploratory:
        verdict = "exploratory_pilot_targets_met_unconfirmed" if pilot_ok else "inconclusive"
    else:
        verdict = "supported_pilot_only_h60_gold_gate_pending" if pilot_ok else "inconclusive"
    return {
        "pilot_type_10class_macro_recall_pass": type_ok,
        "pilot_curated_window_recall_pass": win_rec_ok,
        "pilot_curated_window_precision_pass": win_prec_ok,
        "pilot_curated_window_pass": win_ok,
        "pilot_all_pass": pilot_ok,
        "h60_continuous_event_gate_passed": False,
        "is_exploratory": is_exploratory,
        "verdict": verdict,
    }


# ---------------------------------------------------------------------------
# Runtime audio, extraction, training and evaluation (lazy ML imports)
# ---------------------------------------------------------------------------


def norm(x):
    if len(x) == 0:
        raise ValueError("Cannot normalize an empty audio waveform.")
    return (x - x.mean()) / (x.std() + 1e-7)


def resample(x, sr: int):
    if sr == SR:
        return x
    from scipy.signal import resample_poly

    f = Fraction(SR, sr).limit_denominator(1000)
    return resample_poly(x, f.numerator, f.denominator).astype("float32")


def load_wav(path: str | Path):
    import soundfile as sf

    x, sr = sf.read(str(path), dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(1)
    if len(x) == 0:
        raise ValueError(f"Empty WAV file: '{path}'")
    return resample(x, sr)


def load_bytes(b: bytes):
    import soundfile as sf

    if not b:
        raise ValueError("Empty audio byte payload.")
    x, sr = sf.read(io.BytesIO(b), dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(1)
    if len(x) == 0:
        raise ValueError("Decoded empty audio waveform from bytes.")
    return resample(x, sr)


def load_backbone_safetensors(model_dir: str | Path, start_layer: int = 8):
    """Fail-closed safetensors-only Wav2Vec2 loader."""
    validate_safetensors_model_dir(model_dir)
    from transformers import Wav2Vec2Model

    model = Wav2Vec2Model.from_pretrained(
        str(model_dir),
        local_files_only=True,
        use_safetensors=True,
        trust_remote_code=False,
    ).eval()
    validate_encoder_assumptions(model.config, start_layer=start_layer)
    return model


def load_safetensors_state_dict(path: str | Path):
    validate_safetensors_file(path)
    from safetensors.torch import load_file

    return load_file(str(path))


def load_npy_safe(path: str | Path):
    import numpy as np

    validate_npy_no_pickle(path)
    return np.load(str(path), allow_pickle=False)


def _atomic_save_npy(path: Path, arr) -> None:
    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npy")
    np.save(str(tmp), arr, allow_pickle=False)
    os.replace(tmp, path)


def _atomic_savez(path: Path, **arrays) -> None:
    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez(str(tmp), **arrays)
    os.replace(tmp, path)


def _atomic_save_safetensors(path: Path, state_dict: dict[str, Any], meta: dict[str, Any]) -> None:
    from safetensors.torch import save_file

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.safetensors")
    save_file(state_dict, str(tmp))
    os.replace(tmp, path)
    _atomic_write_json(Path(f"{path}.meta.json"), meta)


class Trunk:
    def __init__(self, model_dir: str | Path):
        self.device = os.environ.get("H66_DEVICE", "cpu")
        self.m = load_backbone_safetensors(model_dir, start_layer=8).to(self.device)

    def batch(self, waves):
        import numpy as np
        import torch

        with torch.no_grad():
            L = max(len(w) for w in waves)
            x = np.zeros((len(waves), L), dtype="float32")
            mask = np.zeros((len(waves), L), dtype="int64")
            for i, w in enumerate(waves):
                x[i, : len(w)] = norm(w)
                mask[i, : len(w)] = 1
            out = self.m(
                torch.from_numpy(x).to(self.device),
                attention_mask=torch.from_numpy(mask).to(self.device),
                output_hidden_states=True,
            )
            fl = self.m._get_feat_extract_output_lengths(
                torch.from_numpy(mask.sum(1))
            ).numpy()
            return out.hidden_states[4].cpu().numpy(), out.hidden_states[8].cpu().numpy(), fl


def extract_set(
    trunk: Trunk,
    cache_dir: Path,
    name: str,
    waves: Sequence[Any],
    expected_fingerprint: str,
    *,
    extra_arrays: dict[str, Any] | None = None,
) -> None:
    import numpy as np

    if len(waves) == 0:
        raise ValueError(f"Cannot extract hidden states for empty dataset '{name}'.")
    path = cache_dir / f"{name}.npz"
    meta_path = cache_dir / f"{name}.meta.json"
    order = np.argsort([len(w) for w in waves])
    H4 = [None] * len(waves)
    H8 = [None] * len(waves)
    FL = np.zeros(len(waves), dtype="int64")
    t0 = time.time()
    for s in range(0, len(order), 32):
        idx = order[s : s + 32]
        h4, h8, fl = trunk.batch([waves[i] for i in idx])
        for j, i in enumerate(idx):
            H4[i] = h4[j, : fl[j]].astype("float16")
            H8[i] = h8[j, : fl[j]].astype("float16")
            FL[i] = fl[j]
        if s % 320 == 0:
            print(name, s + len(idx), "/", len(waves), round(time.time() - t0), "s", flush=True)
    off = np.zeros(len(waves) + 1, dtype="int64")
    off[1:] = np.cumsum(FL)
    payload: dict[str, Any] = {
        "H4flat": np.concatenate(H4),
        "H8flat": np.concatenate(H8),
        "off": off,
        "FL": FL,
        "extract_s": np.array(time.time() - t0, dtype="float64"),
    }
    if extra_arrays:
        payload.update(extra_arrays)
    _atomic_savez(path, **payload)
    _atomic_write_json(
        meta_path,
        {
            "cache_schema_version": CACHE_SCHEMA_VERSION,
            "name": name,
            "fingerprint": expected_fingerprint,
            "n_items": len(waves),
            "sr": SR,
        },
    )
    print(name, "done", round(float(payload["extract_s"]), 1), "s")


def det_waves_and_meta(det_dir: Path, split: str):
    import numpy as np
    import pyarrow.parquet as pq

    pq_path = det_dir / f"detection-{split}.parquet"
    t = pq.read_table(str(pq_path))
    cols = set(t.column_names)
    for req in ("audio", "binary_label", "source_label"):
        if req not in cols:
            raise ValueError(f"Detection parquet '{pq_path}' missing required column '{req}'.")

    aud_list = t.column("audio").to_pylist()
    bin_list = t.column("binary_label").to_pylist()
    src_list = t.column("source_label").to_pylist()

    waves = []
    audio_sha256: list[str] = []
    y_vals: list[int] = []
    for i, (a, b, s) in enumerate(zip(aud_list, bin_list, src_list)):
        if not isinstance(a, dict) or not a.get("bytes"):
            raise ValueError(f"Detection parquet '{pq_path}' row {i} lacks embedded audio bytes.")
        raw_b = a["bytes"]
        audio_sha256.append(hashlib.sha256(raw_b).hexdigest())
        waves.append(load_bytes(raw_b))
        if b not in (0, 1):
            raise ValueError(f"Invalid binary_label={b!r} in '{pq_path}' row {i}.")
        if b == 0:
            y_vals.append(BG)
        else:
            if s not in DET_MAP:
                raise ValueError(f"Unexpected positive source_label={s!r} in '{pq_path}' row {i}.")
            y_vals.append(TYPES.index(DET_MAP[s]))

    session_cols = [
        c for c in SESSION_META_CANDIDATE_COLS if c in cols
        and all(v is not None and str(v).strip() for v in t.column(c).to_pylist())
    ]
    sessions: set[str] = set()
    for c in session_cols:
        for val in t.column(c).to_pylist():
            if val is not None and str(val).strip():
                sessions.add(str(val).strip())

    meta = {
        "n": len(y_vals),
        "audio_sha256": audio_sha256,
        "session_columns": session_cols,
        "sessions": sorted(sessions),
        "columns": list(t.column_names),
    }
    return waves, np.array(y_vals, dtype="int64"), meta


def shard_windows(shard_path: Path):
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(str(shard_path))
    schema_cols = set(pf.schema_arrow.names)
    for req in ("audio", "duration"):
        if req not in schema_cols:
            raise ValueError(f"Shard parquet '{shard_path}' missing required column '{req}'.")
    read_cols = ["audio", "duration"]
    has_year = "year" in schema_cols
    if has_year:
        read_cols.append("year")

    aud: list[Any] = []
    durs: list[float] = []
    years: list[Any] = []
    for rg in range(pf.metadata.num_row_groups):
        tbl = pf.read_row_group(rg, columns=read_cols)
        aud += tbl.column("audio").to_pylist()
        durs += tbl.column("duration").to_pylist()
        if has_year:
            years += tbl.column("year").to_pylist()
        if sum(durs) >= SHARD_TARGET_SECONDS:
            break

    segs = []
    tot = 0.0
    actual_audio_s = 0.0
    year_counts: dict[str, int] = defaultdict(int)
    labeled_period_segs = 0
    for idx, (a, d) in enumerate(zip(aud, durs)):
        if not isinstance(a, dict) or not a.get("bytes"):
            raise ValueError(f"Shard parquet '{shard_path}' segment {idx} lacks audio bytes.")
        w = load_bytes(a["bytes"])
        segs.append(w)
        tot += float(d)
        actual_audio_s += len(w) / float(SR)
        if has_year:
            yr = years[idx]
            yr_str = str(yr)
            year_counts[yr_str] += 1
            if yr in (2019, 2020, "2019", "2020"):
                labeled_period_segs += 1
        if tot >= SHARD_TARGET_SECONDS:
            break

    sliced = slice_segment_windows(
        segs,
        win_samples=SHARD_WIN_SAMPLES,
        hop_samples=SHARD_HOP_SAMPLES,
    )
    shard_info = {
        "audio_s": tot,
        "actual_audio_s": actual_audio_s,
        "n_segments": sliced.n_segments,
        "skipped_empty_segments": sliced.skipped_empty_segments,
        "windows": len(sliced.waves),
        "window_samples": SHARD_WIN_SAMPLES,
        "hop_samples": SHARD_HOP_SAMPLES,
        "max_merge_gap_samples": SHARD_MAX_MERGE_GAP_SAMPLES,
        "year_counts": dict(sorted(year_counts.items())) if has_year else None,
        "labeled_period_2019_2020_segments": labeled_period_segs if has_year else None,
    }
    return sliced, shard_info


def _load_labels_and_audit(clips_dir: Path):
    import pandas as pd

    labels_path = clips_dir / "labels.csv"
    labels_sha = sha256_file(labels_path)
    labels = pd.read_csv(str(labels_path))
    rows = labels.to_dict("records")
    audit = audit_cls_splits(rows)
    sha_match = (
        "matches pinned S01"
        if labels_sha == EXPECTED_S01_LABELS_SHA256
        else "differs from pinned S01 (external/custom dataset)"
    )
    print(f"[audit] labels.csv sha256={labels_sha} ({sha_match})")
    print(
        f"[audit] cls splits={audit.split_counts} sessions={audit.session_counts} "
        f"sess_overlap(tr/he)={audit.session_overlap_train_heldout} "
        f"sess_overlap(val/te)={audit.session_overlap_val_test} "
        f"day_overlap(tr/he)={audit.day_overlap_train_heldout} "
        f"nan_snr(tr/he)={audit.nan_snr_train}/{audit.nan_snr_heldout}"
    )
    if audit.day_overlap_train_heldout > 0:
        print(
            f"[assumption] OpenWhistle splits separate recording sessions, not days: "
            f"{audit.day_overlap_train_heldout} days appear in both train and held-out."
        )
    return labels, rows, audit


def _compute_all_fingerprints(cfg: Config, labels_rows: Sequence[dict[str, Any]]) -> dict[str, str]:
    device = os.environ.get("H66_DEVICE", "cpu")
    model_fp = hashlib.sha256((device + ":" + compute_model_fingerprint(cfg.model)).encode()).hexdigest()
    cls_fp = compute_cls_fingerprint(model_fp, cfg.clips, labels_rows=labels_rows)
    det_fps = {
        f"det_{split}": compute_det_fingerprint(model_fp, cfg.det_dir, split)
        for split in VALID_SPLITS
    }
    shard_fp = compute_shard_fingerprint(model_fp, cfg.shard)
    train_fp = compute_train_fingerprint(model_fp, cls_fp, det_fps["det_train"])
    return {
        "model": model_fp,
        "cls": cls_fp,
        **det_fps,
        "shard_win": shard_fp,
        "train_top4": train_fp,
    }


def extract(cfg: Config) -> None:
    import numpy as np

    cfg.cache.mkdir(parents=True, exist_ok=True)
    labels, labels_rows, _cls_audit = _load_labels_and_audit(cfg.clips)
    fps = _compute_all_fingerprints(cfg, labels_rows)

    trunk: Trunk | None = None

    def get_trunk() -> Trunk:
        nonlocal trunk
        if trunk is None:
            trunk = Trunk(cfg.model)
        return trunk

    # 1. Classification clips
    ok, reason = cache_entry_status(cfg.cache, "cls", fps["cls"])
    if ok:
        print("cls cached (fingerprint verified)")
    else:
        removed = invalidate_stale_cache(cfg.cache, "cls", invalidate_models=True)
        print(f"cls invalidating stale cache ({reason}); removed={removed}")
        waves = [load_wav(cfg.clips / f) for f in labels.file]
        extract_set(get_trunk(), cfg.cache, "cls", waves, fps["cls"])
        del waves

    # 2. Detection windows (train / validation / test) + cross-split audit
    det_meta_all: dict[str, dict[str, Any]] = {}
    det_meta_path = cfg.cache / "det_audit_meta.json"
    cached_det_audit: dict[str, Any] = {}
    if det_meta_path.is_file():
        try:
            loaded = json.loads(det_meta_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded.get("cache_schema_version") == CACHE_SCHEMA_VERSION:
                cached_det_audit = loaded.get("splits", {})
        except (UnicodeDecodeError, json.JSONDecodeError):
            cached_det_audit = {}

    for split in VALID_SPLITS:
        name = f"det_{split}"
        y_file = f"det_{split}_y.npy"
        ok, reason = cache_entry_status(
            cfg.cache,
            name,
            fps[name],
            companion_npy=(y_file,),
        )
        if ok and split in cached_det_audit and cached_det_audit[split].get("fingerprint") == fps[name]:
            print(name, "cached (fingerprint verified)")
            det_meta_all[split] = cached_det_audit[split]
        else:
            inv_reason = reason if not ok else "missing_or_stale_det_audit_meta"
            removed = invalidate_stale_cache(
                cfg.cache,
                name,
                companion_files=(y_file,),
                invalidate_models=(split == "train"),
            )
            print(f"{name} invalidating stale cache ({inv_reason}); removed={removed}")
            w, y, meta = det_waves_and_meta(cfg.det_dir, split)
            _atomic_save_npy(cfg.cache / y_file, y)
            extract_set(get_trunk(), cfg.cache, name, w, fps[name])
            del w
            meta["fingerprint"] = fps[name]
            det_meta_all[split] = meta

    cls_heldout_sha = [
        str(r.get("sha256", "")).strip()
        for r in labels_rows
        if r.get("split") != "train" and r.get("sha256")
    ]
    cls_heldout_sessions = [
        str(r.get("name", "")).strip()
        for r in labels_rows
        if r.get("split") != "train" and r.get("name")
    ]
    det_audit = audit_det_splits(
        det_meta_all,
        cls_heldout_sha256=cls_heldout_sha,
        cls_heldout_sessions=cls_heldout_sessions,
    )
    _atomic_write_json(
        det_meta_path,
        {"cache_schema_version": CACHE_SCHEMA_VERSION, "splits": det_meta_all},
    )
    print(
        f"[audit] det splits={det_audit.split_counts} "
        f"exact_byte_overlap(det_tr/he)={det_audit.exact_byte_overlap_det_train_heldout} "
        f"exact_byte_overlap(det_tr/cls_he)={det_audit.exact_byte_overlap_det_train_cls_heldout} "
        f"session_disjointness_verified={det_audit.session_disjointness_verified}"
    )
    for warn in det_audit.warnings:
        print(f"[assumption] {warn}")

    # 3. Continuous pretraining shard slice (segment-aware)
    ok, reason = cache_entry_status(
        cfg.cache,
        "shard_win",
        fps["shard_win"],
        require_shard_meta=True,
    )
    if ok:
        print("shard_win cached (fingerprint verified)")
    else:
        removed = invalidate_stale_cache(
            cfg.cache,
            "shard_win",
            companion_files=("shard_meta.json",),
        )
        print(f"shard_win invalidating stale cache ({reason}); removed={removed}")
        sliced, shard_info = shard_windows(cfg.shard)
        extract_set(
            get_trunk(),
            cfg.cache,
            "shard_win",
            sliced.waves,
            fps["shard_win"],
            extra_arrays={
                "segment_ids": np.array(sliced.segment_ids, dtype="int64"),
                "start_samples": np.array(sliced.start_samples, dtype="int64"),
            },
        )
        _atomic_write_json(
            cfg.cache / "shard_meta.json",
            {
                "cache_schema_version": CACHE_SCHEMA_VERSION,
                "fingerprint": fps["shard_win"],
                **shard_info,
            },
        )


def load_set(
    cache_dir: str | Path,
    name: str,
    layer: int,
    *,
    expected_fingerprint: str | None = None,
    companion_npy: Sequence[str] = (),
    require_shard_meta: bool = False,
    extra_keys: Sequence[str] = (),
):
    import numpy as np

    cdir = Path(cache_dir)
    if expected_fingerprint is not None:
        assert_cache_valid(
            cdir,
            name,
            expected_fingerprint,
            companion_npy=companion_npy,
            require_shard_meta=require_shard_meta,
        )
    npz_path = cdir / f"{name}.npz"
    validate_npz_no_pickle(npz_path)
    with np.load(str(npz_path), allow_pickle=False) as d:
        key_flat = f"H{layer}flat"
        for req in (key_flat, "off", "FL", "extract_s", *extra_keys):
            if req not in d:
                raise CacheStaleError(
                    f"Cache '{npz_path}' missing required non-pickled array '{req}'."
                )
        flat = d[key_flat]
        off = d["off"]
        fl = d["FL"]
        extract_s = float(d["extract_s"])
        if len(off) != len(fl) + 1 or int(off[0]) != 0 or int(off[-1]) != len(flat):
            raise CacheStaleError(f"Corrupt offset table in cache '{npz_path}'.")
        if not np.array_equal(np.diff(off), fl):
            raise CacheStaleError(f"Offset/length mismatch in cache '{npz_path}'.")
        H = [flat[int(off[i]) : int(off[i + 1])] for i in range(len(fl))]
        if extra_keys:
            extras = {k: d[k].copy() for k in extra_keys}
            return H, fl.copy(), extract_s, extras
        return H, fl.copy(), extract_s


def _build_top_class():
    import torch
    import torch.nn as nn
    from transformers.masking_utils import create_bidirectional_mask

    class Top(nn.Module):
        def __init__(self, base, start: int):
            super().__init__()
            validate_encoder_assumptions(base.config, start_layer=start)
            self.layers = nn.ModuleList([copy.deepcopy(l) for l in base.encoder.layers[start:]])
            self.ln = copy.deepcopy(base.encoder.layer_norm)
            self.head = nn.Linear(base.config.hidden_size, NUM_CLASSES)
            self.config = base.config

        def forward(self, h, fl):
            fm = torch.arange(h.shape[1], device=h.device)[None, :] < fl[:, None]
            am = create_bidirectional_mask(
                config=self.config, inputs_embeds=h, attention_mask=fm
            )
            for layer in self.layers:
                h = layer(h, attention_mask=am)
                if isinstance(h, tuple):
                    h = h[0]
            h = self.ln(h)
            return self.head((h * fm.unsqueeze(-1)).sum(1) / fl[:, None].float())

    return Top


def make_batch(H, idx, hidden_size: int = 768):
    import numpy as np
    import torch

    L = max(len(H[int(i)]) for i in idx)
    x = np.zeros((len(idx), L, hidden_size), dtype="float32")
    fl = np.zeros(len(idx), dtype="int64")
    for j, i in enumerate(idx):
        arr = H[int(i)]
        x[j, : len(arr)] = arr.astype("float32")
        fl[j] = len(arr)
    return torch.from_numpy(x), torch.from_numpy(fl)


def predict(model, H, idx=None):
    import numpy as np
    import torch
    import torch.nn.functional as F

    model.eval()
    idx_arr = np.arange(len(H)) if idx is None else np.asarray(idx, dtype="int64")
    if len(idx_arr) == 0:
        return np.zeros((0, NUM_CLASSES), dtype="float32")
    hidden_size = int(model.config.hidden_size)
    order = idx_arr[np.argsort([len(H[int(i)]) for i in idx_arr])]
    out = np.zeros((len(H), NUM_CLASSES), dtype="float32")
    with torch.no_grad():
        for s in range(0, len(order), 64):
            b = order[s : s + 64]
            x, fl = make_batch(H, b, hidden_size=hidden_size)
            out[b] = F.softmax(model(x, fl), 1).numpy()
    return out[idx_arr]


def train_one(
    cfg: Config,
    fps: dict[str, str],
    start: int,
    base,
    labels,
    epochs: int = 3,
    oversample: int = 0,
    init: Path | None = None,
    lr_scale: float = 1.0,
):
    """Preserve the exact original H66 top4 (seed=0) model, training set, and training recipe."""
    import numpy as np
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    torch.manual_seed(0)
    np.random.seed(0)
    Hc, _, _ = load_set(cfg.cache, "cls", start, expected_fingerprint=fps["cls"])
    Hd, _, _ = load_set(
        cfg.cache,
        "det_train",
        start,
        expected_fingerprint=fps["det_train"],
        companion_npy=("det_train_y.npy",),
    )
    ydet = load_npy_safe(cfg.cache / "det_train_y.npy")
    tr = np.where(labels.split.values == "train")[0]
    ycls = np.array([TYPES.index(v) for v in labels.label_name], dtype="int64")
    H = [Hc[int(i)] for i in tr] + Hd
    y = np.concatenate([ycls[tr], ydet])
    counts = np.bincount(y, minlength=NUM_CLASSES)
    if np.any(counts == 0):
        missing = [
            TYPES[c] if c < len(TYPES) else "background"
            for c in range(NUM_CLASSES)
            if counts[c] == 0
        ]
        raise ValueError(f"Training set is missing classes: {', '.join(missing)}")
    print(f"top{12 - start} train n={len(y)} counts={counts.tolist()}")

    Top = _build_top_class()
    device = os.environ.get("H66_DEVICE", "cpu")
    model = Top(base, start).to(device)
    if init is not None:
        validate_checkpoint_cache(init, fps["train_top4"])
        model.load_state_dict(load_safetensors_state_dict(init))
        print("init from", init)

    w_arr = 1.0 / counts
    w = None if oversample else torch.tensor(w_arr / w_arr.mean(), dtype=torch.float32).to(device)
    params = [
        {"params": model.layers.parameters(), "lr": 1e-4 * lr_scale},
        {
            "params": list(model.ln.parameters()) + list(model.head.parameters()),
            "lr": 1e-3 * lr_scale,
        },
    ]
    opt = torch.optim.AdamW(params, weight_decay=0.01)
    pool_n = (
        len(y) + sum(max(0, oversample - int((y == c).sum())) for c in range(NUM_CLASSES))
        if oversample
        else len(y)
    )
    steps = epochs * ((pool_n + 31) // 32)
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=[1e-4 * lr_scale, 1e-3 * lr_scale], total_steps=steps
    )
    rng = np.random.default_rng(0)
    hidden_size = int(base.config.hidden_size)
    t0 = time.time()
    for ep in range(epochs):
        model.train()
        tot = 0.0
        if oversample:
            extra = [
                rng.choice(
                    np.where(y == c)[0],
                    size=oversample - int((y == c).sum()),
                    replace=True,
                )
                for c in range(NUM_CLASSES)
                if (y == c).sum() < oversample
            ]
            pool = np.concatenate([np.arange(len(y))] + extra) if extra else np.arange(len(y))
        else:
            pool = np.arange(len(y))
        lens = np.array([len(H[int(i)]) for i in pool])
        order = pool[np.argsort(lens, kind="stable")]
        perm = np.concatenate(
            [rng.permutation(order[i : i + 256]) for i in range(0, len(order), 256)]
        )
        batches = [perm[i : i + 32] for i in range(0, len(perm), 32)]
        rng.shuffle(batches)
        for b in batches:
            x, fl = make_batch(H, b, hidden_size=hidden_size)
            loss = F.cross_entropy(model(x.to(device), fl.to(device)), torch.from_numpy(y[b]).to(device), weight=w)
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += float(loss.detach()) * len(b)
        print(f" epoch {ep + 1} loss={tot / len(pool):.4f} {round(time.time() - t0)}s", flush=True)

    model.cpu()
    sd = {k: v.contiguous() for k, v in model.state_dict().items()}
    ckpt_name = f"top{12 - start}{'_over' if oversample else ''}.safetensors"
    _atomic_save_safetensors(
        cfg.cache / ckpt_name,
        sd,
        {
            "cache_schema_version": CACHE_SCHEMA_VERSION,
            "train_fingerprint": fps["train_top4"],
            "start_layer": start,
            "epochs": epochs,
            "oversample": oversample,
            "lr_scale": lr_scale,
            "seed": 0,
        },
    )
    return model


def _report_cls_split(tag: str, split_name: str, yt, P) -> tuple[float, float, float]:
    import numpy as np
    from sklearn.metrics import accuracy_score, f1_score, recall_score

    pred10 = P[:, :10].argmax(1)
    present = sorted(set(int(v) for v in yt))
    acc = float(accuracy_score(yt, pred10)) if len(yt) else math.nan
    mr = (
        float(recall_score(yt, pred10, average="macro", labels=present, zero_division=0))
        if present
        else math.nan
    )
    mf1 = (
        float(f1_score(yt, pred10, average="macro", labels=present, zero_division=0))
        if present
        else math.nan
    )
    bg_rate = float((P.argmax(1) == BG).mean()) if len(yt) else math.nan

    # Signature-only (7-class) isolated-clip breakdown
    sig_mask = np.isin(yt, SIGNATURE_INDICES)
    if sig_mask.any():
        yt_sig = yt[sig_mask]
        pred_sig = np.array(SIGNATURE_INDICES, dtype="int64")[
            P[sig_mask][:, SIGNATURE_INDICES].argmax(1)
        ]
        sig_present = sorted(set(int(v) for v in yt_sig))
        sig_acc = float(accuracy_score(yt_sig, pred_sig))
        sig_mr = float(
            recall_score(yt_sig, pred_sig, average="macro", labels=sig_present, zero_division=0)
        )
    else:
        sig_acc = math.nan
        sig_mr = math.nan

    print(
        f"[{tag}] cls {split_name} n={len(yt)} acc10={acc:.4f} macro_recall10={mr:.4f} "
        f"macro_f1_10={mf1:.4f} sig7_acc={sig_acc:.4f} sig7_macro_recall={sig_mr:.4f} "
        f"bg_rate={bg_rate:.4f}"
    )
    return acc, mr, mf1


def _report_det_split(tag: str, split_name: str, yd, Pd, threshold: float = 0.5) -> tuple[float, float, float]:
    pw = 1.0 - Pd[:, BG]
    true_w = yd != BG
    pred_w = pw >= threshold
    tp = int((pred_w & true_w).sum())
    fp = int((pred_w & ~true_w).sum())
    fn = int((~pred_w & true_w).sum())
    n_pos = int(true_w.sum())
    n_neg = int((~true_w).sum())
    prec = tp / max(tp + fp, 1)
    recw = tp / max(n_pos, 1)
    fpr = fp / max(n_neg, 1)
    print(
        f"[{tag}] curated_window {split_name} n={len(yd)} whistle={n_pos} noise={n_neg} "
        f"recall={recw:.4f} precision={prec:.4f} noise_fpr={fpr:.4f} tp={tp} fp={fp} fn={fn}"
    )
    return recw, prec, fpr


def evaluate(
    cfg: Config,
    fps: dict[str, str],
    model,
    start: int,
    labels,
    tag: str,
    *,
    is_exploratory: bool = False,
) -> dict[str, Any]:
    import numpy as np
    from sklearn.metrics import accuracy_score, confusion_matrix, recall_score

    Hc, _, _ = load_set(cfg.cache, "cls", start, expected_fingerprint=fps["cls"])
    ycls = np.array([TYPES.index(v) for v in labels.label_name], dtype="int64")
    tr = np.where(labels.split.values == "train")[0]
    te = np.where(labels.split.values != "train")[0]
    val_mask_in_te = labels.split.values[te] == "validation"
    test_mask_in_te = labels.split.values[te] == "test"

    P = predict(model, Hc, te)
    yt = ycls[te]
    pred10 = P[:, :10].argmax(1)
    denom10 = P[:, :10].sum(1)
    conf = np.where(denom10 > 0.0, P[:, :10].max(1) / np.where(denom10 > 0.0, denom10, 1.0), 0.0)

    _acc, mr, _mf1 = _report_cls_split(tag, "heldout(val+test)", yt, P)
    if val_mask_in_te.any():
        _report_cls_split(tag, "validation", yt[val_mask_in_te], P[val_mask_in_te])
    if test_mask_in_te.any():
        _report_cls_split(tag, "test", yt[test_mask_in_te], P[test_mask_in_te])

    rec = recall_score(yt, pred10, average=None, labels=range(10), zero_division=0)
    for t_name, r, n_c in zip(TYPES, rec, np.bincount(yt, minlength=10)):
        print(f" recall {t_name} {r:.3f} n={n_c}")
    print("confusion order", list(TYPES))
    print(confusion_matrix(yt, pred10, labels=range(10)))

    # Train-fit SNR terciles (fixes held-out SNR cutoff leakage)
    train_snr_cuts = fit_train_snr_terciles(labels.snr_db.values[tr])
    print(f"[{tag}] train_fit_snr_tercile_cuts={train_snr_cuts[0]:.4f},{train_snr_cuts[1]:.4f}")
    snr_buckets = assign_snr_terciles(labels.snr_db.values[te], train_snr_cuts)
    for bname in ("snr_low", "snr_mid", "snr_high", "snr_missing"):
        bidx = snr_buckets[bname]
        if bidx:
            b_acc = float(accuracy_score(yt[bidx], pred10[bidx]))
            print(f"{bname} {len(bidx)} acc={b_acc:.4f}")
        else:
            print(f"{bname} 0 acc=nan")

    for th in (0.5, 0.7, 0.9):
        m = conf >= th
        if m.any():
            print(
                f"abstain>={th} keep={float(m.mean()):.3f} "
                f"acc_kept={float(accuracy_score(yt[m], pred10[m])):.4f}"
            )
        else:
            print(f"abstain>={th} keep=0.000 acc_kept=nan")
    print("recount acc", float((yt == pred10).mean()))

    # Curated 0.5 s detection windows (validation + test, reported separately and pooled)
    Pall = []
    yall = []
    for split in ("validation", "test"):
        Hd, _, _ = load_set(
            cfg.cache,
            f"det_{split}",
            start,
            expected_fingerprint=fps[f"det_{split}"],
            companion_npy=(f"det_{split}_y.npy",),
        )
        Ps = predict(model, Hd)
        ys = load_npy_safe(cfg.cache / f"det_{split}_y.npy")
        _report_det_split(tag, split, ys, Ps, threshold=0.5)
        Pall.append(Ps)
        yall.append(ys)
    Pd = np.vstack(Pall)
    yd = np.concatenate(yall)
    recw, prec, _fpr = _report_det_split(tag, "heldout(val+test)", yd, Pd, threshold=0.5)
    pw = 1.0 - Pd[:, BG]
    _atomic_savez(cfg.cache / f"preds_{tag}.npz", yt=yt, pred=pred10, P=P, pw=pw)
    true_w = yd != BG
    n_pos_total = max(int(true_w.sum()), 1)
    for th in (0.3, 0.7, 0.9):
        pw2 = pw >= th
        tp2 = int((pw2 & true_w).sum())
        fp2 = int((pw2 & ~true_w).sum())
        print(
            f" win_thr={th} recall={tp2 / n_pos_total:.4f} precision={tp2 / max(tp2 + fp2, 1):.4f}"
        )

    # Continuous pretraining shard slice (within-segment-only consolidation)
    Hw, _, ext_s, shard_extra = load_set(
        cfg.cache,
        "shard_win",
        start,
        expected_fingerprint=fps["shard_win"],
        require_shard_meta=True,
        extra_keys=("segment_ids", "start_samples"),
    )
    meta = json.loads((cfg.cache / "shard_meta.json").read_text(encoding="utf-8"))
    if meta.get("windows") != len(Hw):
        raise CacheStaleError(
            f"shard_meta.json windows={meta.get('windows')} != shard_win.npz len={len(Hw)}"
        )
    tot = float(meta["audio_s"])
    t0 = time.time()
    Pw = predict(model, Hw)
    head_s = time.time() - t0
    pww = 1.0 - Pw[:, BG]
    detections = consolidate_segment_detections(
        pww,
        shard_extra["segment_ids"],
        shard_extra["start_samples"],
        threshold=0.5,
        max_gap_samples=SHARD_MAX_MERGE_GAP_SAMPLES,
        win_samples=SHARD_WIN_SAMPLES,
    )
    det = len(detections)
    naive_det = count_naive_flat_detections(pww, threshold=0.5, max_gap_hops=4)
    prevented = det - naive_det
    det_per_h = det / (tot / 3600.0) if tot > 0 else math.nan
    shares = {TYPES[i]: round(float((Pw.argmax(1) == i).mean()), 3) for i in range(10)}
    print(
        f"[{tag}] shard audio_s={tot:.1f} n_segments={meta['n_segments']} windows={len(Pw)} "
        f"bg_frac={float((Pw.argmax(1) == BG).mean()):.3f} "
        f"win_whistle_frac={float((pww >= 0.5).mean()):.3f} "
        f"merged_det={det} det_per_h={det_per_h:.1f} "
        f"(naive_flat_det={naive_det} cross_segment_merges_prevented={prevented})"
    )
    if meta.get("year_counts") is not None:
        print(
            f"[{tag}] shard year_counts={meta['year_counts']} "
            f"labeled_period_2019_2020_segments={meta['labeled_period_2019_2020_segments']}"
        )
    print(f"[{tag}] type shares {shares}")
    per_audio_h_s = (ext_s + head_s) / (tot / 3600.0) if tot > 0 else math.nan
    print(
        f"[{tag}] runtime extract_s={ext_s:.1f} head_s={head_s:.1f} "
        f"per_audio_h_s={per_audio_h_s:.1f} extrap_114h_h={per_audio_h_s * 114.3 / 3600.0:.2f}"
    )

    gate = summarize_pilot_gates(
        macro_recall_10=mr,
        curated_window_recall=recw,
        curated_window_precision=prec,
        is_exploratory=is_exploratory,
    )
    print(
        f"[{tag}] pilot_checks "
        f"cls_10class_macro_recall>=0.85:{mr:.4f}({gate['pilot_type_10class_macro_recall_pass']}) "
        f"curated_0.5s_win_rec>=0.90:{recw:.4f}({gate['pilot_curated_window_recall_pass']}) "
        f"curated_0.5s_win_prec>=0.90:{prec:.4f}({gate['pilot_curated_window_precision_pass']}) "
        f"h60_continuous_event_gate_passed:False"
    )
    return gate


def validate_all_caches_for_train(cfg: Config, fps: dict[str, str]) -> None:
    """Fail closed immediately before training if any required cache entry is missing or stale."""
    assert_cache_valid(cfg.cache, "cls", fps["cls"])
    for split in VALID_SPLITS:
        assert_cache_valid(
            cfg.cache,
            f"det_{split}",
            fps[f"det_{split}"],
            companion_npy=(f"det_{split}_y.npy",),
        )
    assert_cache_valid(
        cfg.cache,
        "shard_win",
        fps["shard_win"],
        require_shard_meta=True,
    )


def _report_cached_det_audit(cfg: Config, fps: dict[str, str], labels_rows: Sequence[dict[str, Any]]) -> None:
    det_meta_path = cfg.cache / "det_audit_meta.json"
    if not det_meta_path.is_file():
        return
    try:
        loaded = json.loads(det_meta_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return
    if not isinstance(loaded, dict) or loaded.get("cache_schema_version") != CACHE_SCHEMA_VERSION:
        return
    splits = loaded.get("splits")
    if not isinstance(splits, dict) or any(
        split not in splits or splits[split].get("fingerprint") != fps[f"det_{split}"]
        for split in VALID_SPLITS
    ):
        return
    cls_heldout_sha = [
        str(r.get("sha256", "")).strip()
        for r in labels_rows
        if r.get("split") != "train" and r.get("sha256")
    ]
    cls_heldout_sessions = [
        str(r.get("name", "")).strip()
        for r in labels_rows
        if r.get("split") != "train" and r.get("name")
    ]
    det_audit = audit_det_splits(
        splits,
        cls_heldout_sha256=cls_heldout_sha,
        cls_heldout_sessions=cls_heldout_sessions,
    )
    print(
        f"[audit] det splits={det_audit.split_counts} "
        f"exact_byte_overlap(det_tr/he)={det_audit.exact_byte_overlap_det_train_heldout} "
        f"exact_byte_overlap(det_tr/cls_he)={det_audit.exact_byte_overlap_det_train_cls_heldout} "
        f"session_disjointness_verified={det_audit.session_disjointness_verified}"
    )
    for warn in det_audit.warnings:
        print(f"[assumption] {warn}")


def train(cfg: Config, primary_only: bool = False) -> None:
    labels, labels_rows, _ = _load_labels_and_audit(cfg.clips)
    fps = _compute_all_fingerprints(cfg, labels_rows)
    validate_all_caches_for_train(cfg, fps)
    _report_cached_det_audit(cfg, fps, labels_rows)
    base = load_backbone_safetensors(cfg.model, start_layer=8)
    print(
        "[assumption] OpenWhistle-Wav2Vec2.0 was self-supervised pretrained on "
        "OpenWhistle-Pretraining (including 2019-2020 segments and H66_SHARD); "
        "curated 0.5 s window precision does not establish H60 continuous-audio event precision."
    )
    m = train_one(cfg, fps, 8, base, labels)
    primary_gate = evaluate(cfg, fps, m, 8, labels, "top4", is_exploratory=False)
    manifest = cfg.det_dir / "split_manifest.csv"
    if manifest.is_file():
        # The public detection Parquets omit the recording session identifiers.
        import importlib.util
        import numpy as np
        spec = importlib.util.spec_from_file_location(
            "h66_session_audit", Path(__file__).with_name("h66_session_audit.py")
        )
        audit_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(audit_module)
        with np.load(cfg.cache / "preds_top4.npz", allow_pickle=False) as scores:
            audit_module.audit(cfg.clips / "labels.csv", manifest, cfg.det_dir,
                               scores["P"], scores["pw"])
    else:
        print("Cross-task session independence unverified. Supply split_manifest.csv.")
    print("eval rerun (top4):")
    evaluate(cfg, fps, m, 8, labels, "top4", is_exploratory=False)
    if not primary_only and not primary_gate["pilot_all_pass"]:
        print(
            "primary top4 pilot targets missed: running disclosed EXPLORATORY rare-class "
            "oversampling iteration on same held-out data (cannot confirm primary verdict)"
        )
        m2 = train_one(
            cfg,
            fps,
            8,
            base,
            labels,
            epochs=2,
            oversample=300,
            init=cfg.cache / "top4.safetensors",
            lr_scale=0.5,
        )
        iter_gate = evaluate(cfg, fps, m2, 8, labels, "top4over", is_exploratory=True)
        print("eval rerun (top4over, exploratory):")
        evaluate(cfg, fps, m2, 8, labels, "top4over", is_exploratory=True)
        print("exploratory iteration verdict:", iter_gate["verdict"])
    print("plan verdict:", primary_gate["verdict"])


def run_iter(cfg: Config) -> None:
    labels, labels_rows, _ = _load_labels_and_audit(cfg.clips)
    fps = _compute_all_fingerprints(cfg, labels_rows)
    validate_all_caches_for_train(cfg, fps)
    _report_cached_det_audit(cfg, fps, labels_rows)
    validate_checkpoint_cache(cfg.cache / "top4.safetensors", fps["train_top4"])
    base = load_backbone_safetensors(cfg.model, start_layer=8)
    m2 = train_one(
        cfg,
        fps,
        8,
        base,
        labels,
        epochs=2,
        oversample=300,
        init=cfg.cache / "top4.safetensors",
        lr_scale=0.5,
    )
    iter_gate = evaluate(cfg, fps, m2, 8, labels, "top4over", is_exploratory=True)
    print("eval rerun (top4over, exploratory):")
    evaluate(cfg, fps, m2, 8, labels, "top4over", is_exploratory=True)
    print("exploratory iteration verdict:", iter_gate["verdict"])


def main(argv: Sequence[str] | None = None) -> int:
    import torch

    torch.set_num_threads(2)
    args = list(sys.argv[1:] if argv is None else argv)
    phase = args[0] if args else "all"
    if phase not in ("extract", "train", "iter", "all", "primary"):
        raise ValueError(f"Unknown phase {phase!r}; expected extract | train | iter | all | primary.")
    cfg = Config.from_env()
    if phase in ("extract", "all", "primary"):
        extract(cfg)
    if phase in ("train", "all", "primary"):
        train(cfg, primary_only=phase == "primary")
    if phase == "iter":
        run_iter(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
