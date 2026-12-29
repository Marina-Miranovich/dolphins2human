"""Synthetic regression tests for H65 Wav2Vec2 detector pilot.

Runs strictly on the Python standard library (no third-party packages, no model
weights, no S01 audio, no network, no credentials) so it executes cleanly in
isolated CI.
"""

from __future__ import annotations

import ast
import io
import json
import pickle
import struct
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import h65_detector_pilot as h65  # noqa: E402


# ---------------------------------------------------------------------------
# Pure-Python helpers to construct synthetic safetensors and .npy/.npz files
# ---------------------------------------------------------------------------


def _write_valid_safetensors(path: Path, tensor_name: str = "encoder.weight", n_floats: int = 4) -> None:
    payload = struct.pack(f"<{n_floats}f", *[float(i) for i in range(n_floats)])
    header = {
        tensor_name: {
            "dtype": "F32",
            "shape": [n_floats],
            "data_offsets": [0, len(payload)],
        }
    }
    header_bytes = json.dumps(header).encode("utf-8")
    with path.open("wb") as fh:
        fh.write(struct.pack("<Q", len(header_bytes)))
        fh.write(header_bytes)
        fh.write(payload)


def _make_npy_bytes(descr: str, shape: tuple[int, ...], raw_data: bytes) -> bytes:
    header_str = f"{{'descr': {descr!r}, 'fortran_order': False, 'shape': {shape!r}, }}"
    preamble_len = 10  # 6 magic + 2 version + 2 header_len (v1.0)
    pad_len = (64 - ((preamble_len + len(header_str) + 1) % 64)) % 64
    header_bytes = (header_str + (" " * pad_len) + "\n").encode("latin1")
    return b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header_bytes)) + header_bytes + raw_data


def _write_npz(path: Path, members: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in members.items():
            zf.writestr(name, data)


def _meta_npy_bytes(meta: dict) -> bytes:
    raw = json.dumps(meta, sort_keys=True).encode("utf-8")
    return _make_npy_bytes("|u1", (len(raw),), raw)


class _FakeWav2Vec2Model:
    """Fake Wav2Vec2 implementing HF's exact 1D valid conv output-length recurrence."""

    def __init__(self, conv_kernel=(10, 3, 3, 3, 3, 2, 2, 3), conv_stride=(5, 2, 2, 2, 2, 2, 2, 3)):
        self.conv_kernel = tuple(conv_kernel)
        self.conv_stride = tuple(conv_stride)

    def _conv_out(self, length: int) -> int:
        out = int(length)
        for k, s in zip(self.conv_kernel, self.conv_stride):
            out = (out - k) // s + 1
        return out

    def _get_feat_extract_output_lengths(self, input_lengths):
        if isinstance(input_lengths, int):
            return self._conv_out(input_lengths)
        return [self._conv_out(int(v)) for v in input_lengths]


class H65ConvFeatureLengthTests(unittest.TestCase):
    def test_exact_conv_lengths_diverge_from_naive_stride_960(self):
        # Product of strides = 5 * 2^5 * 3 = 960, yet exact conv lengths are strictly smaller
        # than length // 960 on clips where valid-padding kernel shrinkage bites.
        model = _FakeWav2Vec2Model()
        lengths = [44100, 43200, 9600]
        naive = [max(v // 960, 1) for v in lengths]
        exact = h65.compute_feature_lengths(model, lengths, max_frames=45)

        self.assertEqual(naive, [45, 45, 10])
        self.assertEqual(exact, [45, 44, 9])
        self.assertNotEqual(exact, naive)

    def test_mean_pooling_excludes_padded_tail_frames(self):
        model = _FakeWav2Vec2Model()
        lengths = [44100, 43200, 9600]
        exact = h65.compute_feature_lengths(model, lengths, max_frames=45)

        # Fill valid frames with clip-specific constants and padded frames with a huge sentinel.
        sentinel = 9999.0
        hidden = []
        expected_vals = [1.0, 2.0, 3.0]
        for fl, val in zip(exact, expected_vals):
            frames = [[val, -val] for _ in range(fl)] + [[sentinel, sentinel] for _ in range(45 - fl)]
            hidden.append(frames)

        pooled_exact = h65.mean_pool_hidden_states(hidden, exact)
        for vec, val in zip(pooled_exact, expected_vals):
            self.assertAlmostEqual(vec[0], val, places=12)
            self.assertAlmostEqual(vec[1], -val, places=12)

        # Confirm the old // 960 bug would have pulled in the sentinel padding frames.
        naive = [max(v // 960, 1) for v in lengths]
        pooled_naive = h65.mean_pool_hidden_states(hidden, naive)
        self.assertGreater(pooled_naive[1][0], 100.0)
        self.assertGreater(pooled_naive[2][0], 100.0)

    def test_min_samples_for_one_frame_is_exact_and_rejects_short_inputs(self):
        model = _FakeWav2Vec2Model()
        min_len = h65.min_samples_for_one_frame(model.conv_kernel, model.conv_stride)
        self.assertEqual(model._get_feat_extract_output_lengths(min_len), 1)
        self.assertEqual(model._get_feat_extract_output_lengths(min_len - 1), 0)

        self.assertEqual(h65.compute_feature_lengths(model, [min_len], max_frames=1), [1])
        # 960 samples would have given 960 // 960 == 1 under the buggy formula,
        # but actually produces 0 frames and must be rejected.
        with self.assertRaises(ValueError):
            h65.compute_feature_lengths(model, [960], max_frames=5)
        with self.assertRaises(ValueError):
            h65.compute_feature_lengths(model, [min_len - 1], max_frames=5)

    def test_rejects_model_without_feature_length_method_or_exceeding_max_frames(self):
        with self.assertRaises(TypeError):
            h65.compute_feature_lengths(object(), [44100])
        model = _FakeWav2Vec2Model()
        with self.assertRaises(ValueError):
            h65.compute_feature_lengths(model, [44100], max_frames=40)


class H65SegmentBoundaryMergingTests(unittest.TestCase):
    def test_never_merges_adjacent_kept_windows_across_segment_boundary(self):
        # Segment 0 ends with a kept window at flat index 3; segment 1 starts with a kept
        # window at flat index 4. Old flattened np.diff(idx) <= 4 merged these into 1.
        confs = [0.1, 0.2, 0.1, 0.92, 0.88, 0.1, 0.1]
        seg_ids = [0, 0, 0, 0, 1, 1, 1]
        win_idx = [0, 1, 2, 3, 0, 1, 2]

        merged = h65.merge_segment_detections(
            confs, seg_ids, threshold=0.7, max_hop_gap=4, window_indices=win_idx
        )
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0], h65.MergedDetection(0, 3, 3, 1, 0.92))
        self.assertEqual(merged[1], h65.MergedDetection(1, 0, 0, 1, 0.88))

    def test_never_merges_across_intermediate_empty_segment(self):
        # Segment 0 has kept window at flat pos 0, segment 1 has 2 quiet windows (pos 1, 2),
        # segment 2 has kept window at flat pos 3. Flat diff is 3 <= 4, but segments differ!
        confs = [0.95, 0.10, 0.10, 0.85]
        seg_ids = [0, 1, 1, 2]
        win_idx = [0, 0, 1, 0]

        merged = h65.merge_segment_detections(
            confs, seg_ids, threshold=0.7, max_hop_gap=4, window_indices=win_idx
        )
        self.assertEqual(len(merged), 2)
        self.assertEqual([d.segment_id for d in merged], [0, 2])

    def test_within_segment_hop_gap_boundary_merges_at_4_and_splits_at_5(self):
        # Within segment 0: kept at w_idx 1 and 5 (diff=4 -> merge), and w_idx 10 (diff=5 -> split).
        confs = [0.1] * 11
        confs[1] = 0.70  # exact threshold tie kept
        confs[5] = 0.82
        confs[10] = 0.91
        seg_ids = [0] * 11
        win_idx = list(range(11))

        merged = h65.merge_segment_detections(
            confs, seg_ids, threshold=0.70, max_hop_gap=4, window_indices=win_idx
        )
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0], h65.MergedDetection(0, 1, 5, 2, 0.82))
        self.assertEqual(merged[1], h65.MergedDetection(0, 10, 10, 1, 0.91))

    def test_iter_segment_windows_skips_too_short_segments_and_tracks_bounds(self):
        windows, skipped = h65.iter_segment_windows(
            segment_lengths=[500, 2000, 44100 + 22050],
            win_samples=44100,
            hop_samples=11025,
            min_samples=1040,
        )
        self.assertEqual(skipped, [0])
        self.assertEqual(
            windows,
            [
                h65.WindowSpec(1, 0, 0, 2000),
                h65.WindowSpec(2, 0, 0, 44100),
                h65.WindowSpec(2, 1, 11025, 55125),
                h65.WindowSpec(2, 2, 22050, 66150),
            ],
        )


class H65SafetensorsAndPicklePolicyTests(unittest.TestCase):
    def test_accepts_valid_single_and_sharded_safetensors_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "single"
            root.mkdir()
            (root / "config.json").write_text(json.dumps({"model_type": "wav2vec2"}), encoding="utf-8")
            _write_valid_safetensors(root / "model.safetensors")

            cfg, weights = h65.validate_safetensors_model_dir(root)
            self.assertEqual(cfg, root / "config.json")
            self.assertEqual(weights, [root / "model.safetensors"])
            fp1 = h65.compute_model_fingerprint(root)

            # Modifying weight bytes must change fingerprint.
            _write_valid_safetensors(root / "model.safetensors", n_floats=8)
            fp2 = h65.compute_model_fingerprint(root)
            self.assertNotEqual(fp1, fp2)

            # Sharded safetensors directory with valid index.
            sharded = Path(tmp) / "sharded"
            sharded.mkdir()
            (sharded / "config.json").write_text(json.dumps({"model_type": "wav2vec2"}), encoding="utf-8")
            _write_valid_safetensors(sharded / "model-00001-of-00002.safetensors", "w1")
            _write_valid_safetensors(sharded / "model-00002-of-00002.safetensors", "w2")
            (sharded / "model.safetensors.index.json").write_text(
                json.dumps(
                    {
                        "weight_map": {
                            "w1": "model-00001-of-00002.safetensors",
                            "w2": "model-00002-of-00002.safetensors",
                        }
                    }
                ),
                encoding="utf-8",
            )
            _, s_weights = h65.validate_safetensors_model_dir(sharded)
            self.assertEqual(len(s_weights), 2)

    def test_forbids_pickle_and_non_safetensors_weights(self):
        for bad_name in ("pytorch_model.bin", "weights.pt", "model.pth", "state.pkl", "x.pickle", "a.ckpt"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "config.json").write_text(json.dumps({"model_type": "wav2vec2"}), encoding="utf-8")
                _write_valid_safetensors(root / "model.safetensors")
                (root / bad_name).write_bytes(pickle.dumps({"evil": 1}))
                with self.assertRaises(h65.UnsafeWeightError):
                    h65.validate_safetensors_model_dir(root)

    def test_forbids_disguised_pickle_or_zip_renamed_to_safetensors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.json").write_text(json.dumps({"model_type": "wav2vec2"}), encoding="utf-8")
            # Raw pickle renamed to model.safetensors
            (root / "model.safetensors").write_bytes(pickle.dumps({"not": "safetensors"}))
            with self.assertRaises(h65.UnsafeWeightError):
                h65.validate_safetensors_model_dir(root)

            # ZIP archive (PyTorch .pt format) renamed to model.safetensors
            with zipfile.ZipFile(root / "model.safetensors", "w") as zf:
                zf.writestr("archive/data.pkl", pickle.dumps({"a": 1}))
            with self.assertRaises(h65.UnsafeWeightError):
                h65.validate_safetensors_model_dir(root)

    def test_forbids_index_path_traversal_and_non_safetensors_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside.safetensors"
            _write_valid_safetensors(outside)
            root = Path(tmp) / "model"
            root.mkdir()
            (root / "config.json").write_text(json.dumps({"model_type": "wav2vec2"}), encoding="utf-8")
            (root / "model.safetensors.index.json").write_text(
                json.dumps({"weight_map": {"w": "../outside.safetensors"}}),
                encoding="utf-8",
            )
            with self.assertRaises(h65.UnsafeWeightError):
                h65.validate_safetensors_model_dir(root)

    def test_forbids_file_path_missing_weights_and_out_of_bounds_safetensors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Passing a direct file path instead of a directory must fail.
            f = root / "model.safetensors"
            _write_valid_safetensors(f)
            with self.assertRaises(h65.UnsafeWeightError):
                h65.validate_safetensors_model_dir(f)

            # Directory with config.json only (no safetensors weights) must fail.
            empty_dir = root / "empty"
            empty_dir.mkdir()
            (empty_dir / "config.json").write_text(json.dumps({"model_type": "wav2vec2"}), encoding="utf-8")
            with self.assertRaises(h65.UnsafeWeightError):
                h65.validate_safetensors_model_dir(empty_dir)

            # Safetensors with out-of-bounds data_offsets must fail.
            bad_header = json.dumps(
                {"w": {"dtype": "F32", "shape": [4], "data_offsets": [0, 9999]}}
            ).encode("utf-8")
            bad_st = empty_dir / "model.safetensors"
            bad_st.write_bytes(struct.pack("<Q", len(bad_header)) + bad_header + b"\x00" * 16)
            with self.assertRaises(h65.UnsafeWeightError):
                h65.validate_safetensors_model_dir(empty_dir)

    def test_labels_sha256_verification_and_cli_missing_args(self):
        with tempfile.TemporaryDirectory() as tmp:
            lp = Path(tmp) / "labels.csv"
            lp.write_text("split,label_name,file,snr_db\ntrain,SW_A,train/0.wav,12.0\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                h65._read_labels_csv(lp, expected_sha256=h65.S01_LABELS_SHA256)
            rows, sha = h65._read_labels_csv(lp, expected_sha256=None)
            self.assertEqual(len(rows), 1)
            self.assertEqual(len(sha), 64)
            err = io.StringIO()
            with redirect_stderr(err):
                rc = h65.main([])
            self.assertEqual(rc, 2)
            self.assertIn("Missing required inputs", err.getvalue())

    def test_ast_enforces_safetensors_no_pickle_and_no_div_960(self):
        src = (Path(__file__).resolve().parents[1] / "experiments" / "h65_detector_pilot.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(src)

        # Never import pickle or joblib or torch.load.
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn(alias.name, {"pickle", "_pickle", "cPickle", "joblib", "dill"})
            elif isinstance(node, ast.ImportFrom):
                self.assertNotIn(node.module, {"pickle", "_pickle", "cPickle", "joblib", "dill"})
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.FloorDiv):
                if isinstance(node.right, ast.Constant):
                    self.assertNotEqual(node.right.value, 960, "Found forbidden // 960 floor division")

        # Verify from_pretrained enforces use_safetensors=True, local_files_only=True, trust_remote_code=False.
        from_pretrained_calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "from_pretrained"
        ]
        self.assertEqual(len(from_pretrained_calls), 1)
        kw = {k.arg: k.value for k in from_pretrained_calls[0].keywords if k.arg is not None}
        self.assertIsInstance(kw.get("use_safetensors"), ast.Constant)
        self.assertIs(kw["use_safetensors"].value, True)
        self.assertIsInstance(kw.get("local_files_only"), ast.Constant)
        self.assertIs(kw["local_files_only"].value, True)
        self.assertIsInstance(kw.get("trust_remote_code"), ast.Constant)
        self.assertIs(kw["trust_remote_code"].value, False)

        # Verify every np.load call passes allow_pickle=False.
        np_load_calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "load"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "np"
        ]
        self.assertGreaterEqual(len(np_load_calls), 1)
        for call in np_load_calls:
            load_kw = {k.arg: k.value for k in call.keywords if k.arg is not None}
            self.assertIsInstance(load_kw.get("allow_pickle"), ast.Constant)
            self.assertIs(load_kw["allow_pickle"].value, False)

        self.assertIn("_get_feat_extract_output_lengths", src)


class H65CacheValidationAndInvalidationTests(unittest.TestCase):
    def _expected_meta(self) -> dict:
        return {
            "cache_kind": "clip_embeddings",
            "cache_schema_version": h65.CACHE_SCHEMA_VERSION,
            "pooling_method": h65.POOLING_METHOD,
            "model_fingerprint": "abc123",
            "labels_sha256": "def456",
            "sample_rate": h65.SR,
            "num_clips": 2,
        }

    def test_accepts_valid_v2_cache_and_keeps_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "clip_emb.npz"
            x_raw = struct.pack("<6f", 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
            _write_npz(
                cache,
                {
                    "X.npy": _make_npy_bytes("<f4", (2, 3), x_raw),
                    "meta_json.npy": _meta_npy_bytes(self._expected_meta()),
                },
            )
            status = h65.prepare_npz_cache(
                cache,
                expected_meta=self._expected_meta(),
                required_arrays=("X",),
                expected_shapes={"X": (2, None)},
                invalidate=True,
            )
            self.assertTrue(status.valid)
            self.assertEqual(status.state, "valid")
            self.assertFalse(status.invalidated)
            self.assertTrue(cache.exists())

    def test_invalidates_legacy_unkeyed_cache_and_stale_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Legacy cache missing meta_json (like pre-fix //960 clip_emb.npz)
            legacy = Path(tmp) / "clip_emb.npz"
            x_raw = struct.pack("<6f", 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
            _write_npz(legacy, {"X.npy": _make_npy_bytes("<f4", (2, 3), x_raw)})

            status = h65.prepare_npz_cache(
                legacy, expected_meta=self._expected_meta(), required_arrays=("X",), invalidate=True
            )
            self.assertFalse(status.valid)
            self.assertEqual(status.state, "stale")
            self.assertTrue(status.invalidated)
            self.assertFalse(legacy.exists())

            # Stale cache with mismatched pooling_method / model_fingerprint
            stale = Path(tmp) / "stale.npz"
            bad_meta = dict(self._expected_meta(), pooling_method="mask_sum_div_960")
            _write_npz(
                stale,
                {
                    "X.npy": _make_npy_bytes("<f4", (2, 3), x_raw),
                    "meta_json.npy": _meta_npy_bytes(bad_meta),
                },
            )
            status2 = h65.prepare_npz_cache(
                stale, expected_meta=self._expected_meta(), required_arrays=("X",), invalidate=True
            )
            self.assertFalse(status2.valid)
            self.assertEqual(status2.state, "stale")
            self.assertTrue(status2.invalidated)
            self.assertFalse(stale.exists())

    def test_invalidates_unsafe_object_dtype_and_pickle_caches_without_unpickling(self):
        with tempfile.TemporaryDirectory() as tmp:
            # NPZ containing an object-dtype (|O) .npy member (pickle payload)
            obj_cache = Path(tmp) / "obj.npz"
            _write_npz(
                obj_cache,
                {
                    "X.npy": _make_npy_bytes("|O", (1,), pickle.dumps(["evil"])),
                    "meta_json.npy": _meta_npy_bytes(self._expected_meta()),
                },
            )
            status = h65.prepare_npz_cache(
                obj_cache, expected_meta=self._expected_meta(), required_arrays=("X",), invalidate=True
            )
            self.assertFalse(status.valid)
            self.assertEqual(status.state, "unsafe")
            self.assertTrue(status.invalidated)
            self.assertFalse(obj_cache.exists())

            # Raw pickle file written directly to a .npz path
            raw_pkl = Path(tmp) / "raw.npz"
            raw_pkl.write_bytes(pickle.dumps({"X": [1, 2, 3]}))
            status2 = h65.prepare_npz_cache(
                raw_pkl, expected_meta=self._expected_meta(), required_arrays=("X",), invalidate=True
            )
            self.assertFalse(status2.valid)
            self.assertEqual(status2.state, "unsafe")
            self.assertTrue(status2.invalidated)
            self.assertFalse(raw_pkl.exists())

            # Unexpected .pkl entry inside a valid ZIP archive
            mixed_zip = Path(tmp) / "mixed.npz"
            _write_npz(
                mixed_zip,
                {
                    "X.npy": _make_npy_bytes("<f4", (2, 3), struct.pack("<6f", 1, 2, 3, 4, 5, 6)),
                    "meta_json.npy": _meta_npy_bytes(self._expected_meta()),
                    "extra.pkl": pickle.dumps({"bad": True}),
                },
            )
            status3 = h65.prepare_npz_cache(
                mixed_zip, expected_meta=self._expected_meta(), required_arrays=("X",), invalidate=True
            )
            self.assertFalse(status3.valid)
            self.assertEqual(status3.state, "unsafe")
            self.assertTrue(status3.invalidated)
            self.assertFalse(mixed_zip.exists())

            # Pickle extension cache path is forbidden outright
            with self.assertRaises(h65.UnsafeCacheError):
                h65.prepare_npz_cache(Path(tmp) / "clip_emb.pkl", expected_meta=self._expected_meta())

    def test_invalidates_window_cache_with_mismatched_segment_id_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            wcache = Path(tmp) / "win_emb.npz"
            meta = {
                "cache_kind": "window_embeddings",
                "cache_schema_version": h65.CACHE_SCHEMA_VERSION,
                "pooling_method": h65.POOLING_METHOD,
                "audio_seconds": 10.0,
                "num_segments": 2,
                "num_windows": 2,
            }
            _write_npz(
                wcache,
                {
                    "X.npy": _make_npy_bytes("<f4", (2, 2), struct.pack("<4f", 1, 2, 3, 4)),
                    "segment_ids.npy": _make_npy_bytes("<i8", (1,), struct.pack("<q", 0)),
                    "window_indices.npy": _make_npy_bytes("<i8", (2,), struct.pack("<2q", 0, 1)),
                    "meta_json.npy": _meta_npy_bytes(meta),
                },
            )
            status = h65.prepare_npz_cache(
                wcache,
                expected_meta={"cache_kind": "window_embeddings"},
                required_arrays=("X", "segment_ids", "window_indices"),
                required_meta_keys=("audio_seconds", "num_segments", "num_windows"),
                same_first_dim=("X", "segment_ids", "window_indices"),
                invalidate=True,
            )
            self.assertFalse(status.valid)
            self.assertEqual(status.state, "stale")
            self.assertTrue(status.invalidated)
            self.assertFalse(wcache.exists())


class H65MetricsTerminologyAndRecountTests(unittest.TestCase):
    def test_separates_10class_vs_signature_proxy_and_full_h60_gold_gate(self):
        classes = ("NSW_1", "SW_A", "SW_B")
        # 1 NSW_1 (wrong -> SW_A), 2 SW_A (both right), 2 SW_B (1 right, 1 wrong -> NSW_1)
        y_true = [0, 1, 1, 2, 2]
        y_pred = [1, 1, 1, 2, 0]

        all_sum = h65.compute_classification_metrics(y_true, y_pred, classes)
        sig_sum = h65.compute_signature_proxy_metrics(
            [classes[i] for i in y_true],
            [classes[i] for i in y_pred],
            signature_classes=("SW_A", "SW_B"),
        )

        # 10-class (here 3-class): acc = 3/5 = 0.60, recalls = (0.0, 1.0, 0.5) -> macro = 0.50
        self.assertAlmostEqual(all_sum.accuracy, 0.60)
        self.assertAlmostEqual(all_sum.macro_recall, 0.50)

        # Signature-only (SW_A, SW_B): n=4, acc=3/4=0.75, recalls=(1.0, 0.5) -> macro=0.75,
        # and 1 SW clip predicted as NSW_1 is explicitly counted.
        self.assertEqual(sig_sum.n, 4)
        self.assertAlmostEqual(sig_sum.accuracy, 0.75)
        self.assertAlmostEqual(sig_sum.macro_recall, 0.75)
        self.assertEqual(sig_sum.sw_predicted_as_nsw, 1)

        # Even if SW-only macro recall (0.75) clears H60 clip-proxy 0.70, H65 10-class rule
        # (>= 0.85) is inconclusive AND full H60 continuous gold gate remains untested.
        verdict = h65.evaluate_h65_verdict(all_sum, sig_sum)
        self.assertEqual(verdict["h65_plan_10class_clip_verdict"], "inconclusive")
        self.assertIn("meets H60 clip-proxy 0.70 bar", verdict["h60_clip_proxy_7class_note"])
        self.assertTrue(verdict["h60_full_continuous_gold_gate"].startswith("untested"))

        # Even perfect clip scores CANNOT claim full H60 continuous gold gate passed.
        perf_all = h65.compute_classification_metrics([0, 1, 2], [0, 1, 2], classes)
        perf_sig = h65.compute_signature_proxy_metrics(["SW_A", "SW_B"], ["SW_A", "SW_B"], ("SW_A", "SW_B"))
        perf_v = h65.evaluate_h65_verdict(perf_all, perf_sig)
        self.assertEqual(perf_v["h65_plan_10class_clip_verdict"], "supported")
        self.assertTrue(perf_v["h60_full_continuous_gold_gate"].startswith("untested"))

    def test_train_only_snr_terciles_and_missing_snr_accounting(self):
        # Train cuts fit strictly on train [0, 10, 20, 30] -> q1=10.0, q2=20.0.
        cuts = h65.fit_snr_terciles([0.0, 10.0, 20.0, 30.0, None, float("nan")])
        self.assertAlmostEqual(cuts[0], 10.0)
        self.assertAlmostEqual(cuts[1], 20.0)

        # Held-out values all shifted high [100, 100, None] still use train cuts (not held-out cuts!).
        bands, missing = h65.evaluate_snr_terciles(
            y_true=[0, 1, 0],
            y_pred=[0, 0, 0],
            snr_values=[100.0, 15.0, None],
            train_cuts=cuts,
            classes=("SW_A", "SW_B"),
        )
        self.assertEqual(missing, 1)
        by_name = {b.name: b for b in bands}
        self.assertEqual(by_name["snr_low"].n, 0)
        self.assertIsNone(by_name["snr_low"].accuracy)
        self.assertEqual(by_name["snr_mid"].n, 1)
        self.assertAlmostEqual(by_name["snr_mid"].accuracy, 0.0)
        self.assertEqual(by_name["snr_high"].n, 1)
        self.assertAlmostEqual(by_name["snr_high"].accuracy, 1.0)

    def test_abstention_handles_zero_kept_and_zero_kept_class_penalty(self):
        # Class 0 has 2 items (conf 0.95 right, 0.80 right), class 1 has 2 items (conf 0.40 wrong, 0.40 right).
        rows = h65.evaluate_abstention(
            y_true=[0, 0, 1, 1],
            y_pred=[0, 0, 0, 1],
            confidences=[0.95, 0.80, 0.40, 0.40],
            classes=("SW_A", "SW_B"),
            thresholds=(0.5, 0.99),
        )
        at_05, at_99 = rows
        self.assertEqual(at_05.kept_n, 2)
        self.assertAlmostEqual(at_05.keep_rate, 0.50)
        self.assertAlmostEqual(at_05.acc_kept, 1.0)
        # Present class 1 has 0 kept predictions -> contributes 0.0 to selective macro recall -> (1.0 + 0.0)/2 = 0.5.
        self.assertAlmostEqual(at_05.macro_recall_kept, 0.50)
        self.assertAlmostEqual(at_05.macro_recall_overall, 0.50)

        # Threshold 0.99 keeps 0 clips -> must not crash, reports None.
        self.assertEqual(at_99.kept_n, 0)
        self.assertIsNone(at_99.acc_kept)
        self.assertIsNone(at_99.macro_recall_kept)
        self.assertAlmostEqual(at_99.macro_recall_overall, 0.0)

    def test_independent_recount_verifies_clip_and_segment_bounded_detections(self):
        classes = ("NSW_1", "SW_A", "SW_B")
        y_true = [0, 1, 1, 2, 2]
        y_pred = [0, 1, 2, 2, 0]
        all_sum = h65.compute_classification_metrics(y_true, y_pred, classes)
        sig_sum = h65.compute_signature_proxy_metrics(
            [classes[i] for i in y_true],
            [classes[i] for i in y_pred],
            signature_classes=("SW_A", "SW_B"),
        )
        confs = [0.8, 0.2, 0.9, 0.85]
        seg_ids = [0, 0, 1, 1]
        win_idx = [0, 1, 0, 1]
        merged = h65.merge_segment_detections(confs, seg_ids, threshold=0.7, window_indices=win_idx)
        self.assertEqual(len(merged), 2)

        res = h65.independent_recount(
            y_true,
            y_pred,
            classes,
            expected_summary=all_sum,
            expected_sig=sig_sum,
            win_confidences=confs,
            win_segment_ids=seg_ids,
            win_indices=win_idx,
            expected_merged_counts={0.7: 2},
        )
        self.assertEqual(res["status"], "PASS")

        # Tampered merged count must fail the independent recount.
        with self.assertRaises(AssertionError):
            h65.independent_recount(
                y_true,
                y_pred,
                classes,
                expected_summary=all_sum,
                expected_sig=sig_sum,
                win_confidences=confs,
                win_segment_ids=seg_ids,
                win_indices=win_idx,
                expected_merged_counts={0.7: 1},
            )


if __name__ == "__main__":
    unittest.main()
