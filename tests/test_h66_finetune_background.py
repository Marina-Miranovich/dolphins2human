"""Regression tests for H66 Wav2Vec2 fine-tune with background class.

Core tests use only the Python standard library so they run in isolated CI
without third-party ML packages or S01 audio/weights. Optional NumPy tests
exercise real .npy/.npz safe-loading and pickle rejection end to end when
NumPy is installed.
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import pickle
import struct
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import h66_finetune_background as h66  # noqa: E402

HAS_NUMPY = importlib.util.find_spec("numpy") is not None


def _make_npy_bytes(descr: str | list, shape: tuple[int, ...], payload: bytes = b"") -> bytes:
    header_dict = f"{{'descr': {descr!r}, 'fortran_order': False, 'shape': {shape!r}, }}"
    header_raw = header_dict.encode("latin1")
    pad = 16 - ((10 + len(header_raw) + 1) % 16)
    if pad == 16:
        pad = 0
    header_padded = header_raw + (b" " * pad) + b"\n"
    return b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header_padded)) + header_padded + payload


def _write_minimal_safetensors(path: Path, tensor_name: str = "w", n_floats: int = 2) -> None:
    data = struct.pack(f"<{n_floats}f", *[float(i) for i in range(n_floats)])
    header = json.dumps(
        {
            tensor_name: {
                "dtype": "F32",
                "shape": [n_floats],
                "data_offsets": [0, len(data)],
            }
        }
    ).encode("utf-8")
    path.write_bytes(struct.pack("<Q", len(header)) + header + data)


def _write_valid_v2_npz(
    path: Path,
    *,
    include_shard_keys: bool = False,
    legacy_object_key: bool = False,
) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("H4flat.npy", _make_npy_bytes("<f2", (2, 4), b"\x00" * (2 * 4 * 2)))
        zf.writestr("H8flat.npy", _make_npy_bytes("<f2", (2, 4), b"\x00" * (2 * 4 * 2)))
        zf.writestr("off.npy", _make_npy_bytes("<i8", (2,), struct.pack("<2q", 0, 2)))
        zf.writestr("FL.npy", _make_npy_bytes("<i8", (1,), struct.pack("<q", 2)))
        zf.writestr("extract_s.npy", _make_npy_bytes("<f8", (), struct.pack("<d", 1.5)))
        if include_shard_keys:
            zf.writestr("segment_ids.npy", _make_npy_bytes("<i8", (1,), struct.pack("<q", 0)))
            zf.writestr("start_samples.npy", _make_npy_bytes("<i8", (1,), struct.pack("<q", 0)))
        if legacy_object_key:
            zf.writestr("H8.npy", _make_npy_bytes("|O", (1,), pickle.dumps([1, 2, 3])))


class H66SegmentWindowAndConsolidationTests(unittest.TestCase):
    def test_slice_segment_windows_boundary_lengths_and_empty_segments(self):
        sr = h66.SR
        hop = h66.SHARD_HOP_SAMPLES
        segs = [
            [],                        # empty -> skipped
            [0.0] * (sr // 2),         # short (< 1.0 s) -> 1 window at 0
            [0.0] * sr,                # exact 1.0 s -> 1 window at 0
            [0.0] * (sr + hop - 1),    # 1 sample shy of 1.25 s -> 1 window at 0
            [0.0] * (sr + hop),        # exact 1.25 s -> 2 windows at 0, hop
            [0.0] * (sr + 4 * hop),    # exact 2.0 s -> 5 windows at 0..4*hop
        ]
        res = h66.slice_segment_windows(segs)
        self.assertEqual(res.n_segments, 5)
        self.assertEqual(res.skipped_empty_segments, 1)
        self.assertEqual(res.segment_window_counts, (1, 1, 1, 2, 5))
        self.assertEqual(len(res.waves), 10)
        self.assertEqual(res.segment_ids, [1, 2, 3, 4, 4, 5, 5, 5, 5, 5])
        self.assertEqual(
            res.start_samples,
            [0, 0, 0, 0, hop, 0, hop, 2 * hop, 3 * hop, 4 * hop],
        )
        self.assertEqual(len(res.waves[0]), sr // 2)
        self.assertEqual(len(res.waves[1]), sr)

        empty_res = h66.slice_segment_windows([])
        self.assertEqual(empty_res.n_segments, 0)
        self.assertEqual(empty_res.waves, [])

        with self.assertRaises(ValueError):
            h66.slice_segment_windows([[0.0]], win_samples=0)
        with self.assertRaises(ValueError):
            h66.slice_segment_windows([[0.0]], hop_samples=0)

    def test_never_merges_across_independent_segments(self):
        # Segment 0 ends positive at start=44100; segment 1 starts positive at start=0.
        # Naive flat index merging falsely merges global idx 1 and 2 into 1 detection;
        # segment-bounded consolidation must keep them as 2 separate detections.
        hop = h66.SHARD_HOP_SAMPLES
        probs = [0.1, 0.9, 0.9, 0.1]
        seg_ids = [0, 0, 1, 1]
        starts = [0, 4 * hop, 0, hop]

        dets = h66.consolidate_segment_detections(probs, seg_ids, starts)
        self.assertEqual(len(dets), 2)
        self.assertEqual(dets[0].segment_id, 0)
        self.assertEqual(dets[0].start_sample, 4 * hop)
        self.assertEqual(dets[1].segment_id, 1)
        self.assertEqual(dets[1].start_sample, 0)
        self.assertEqual(h66.count_naive_flat_detections(probs), 1)

    def test_never_merges_across_intervening_short_segment(self):
        # Seg 0 positive, seg 1 has 1 negative window, seg 2 positive.
        # Global idx diff is 2 <= 4, but segments are independent -> 2 detections.
        probs = [0.8, 0.1, 0.85]
        seg_ids = [0, 1, 2]
        starts = [0, 0, 0]

        dets = h66.consolidate_segment_detections(probs, seg_ids, starts)
        self.assertEqual(len(dets), 2)
        self.assertEqual([d.segment_id for d in dets], [0, 2])
        self.assertEqual(h66.count_naive_flat_detections(probs), 1)

    def test_within_segment_1s_exact_boundary_and_chaining(self):
        sr = h66.SR
        hop = h66.SHARD_HOP_SAMPLES
        # Exactly 1.0 s apart (4 hops = 44100 samples) -> consolidated into 1 detection.
        dets_eq = h66.consolidate_segment_detections(
            [0.6, 0.1, 0.1, 0.1, 0.7],
            [0, 0, 0, 0, 0],
            [0, hop, 2 * hop, 3 * hop, 4 * hop],
        )
        self.assertEqual(len(dets_eq), 1)
        self.assertEqual(dets_eq[0].start_sample, 0)
        self.assertEqual(dets_eq[0].last_start_sample, 4 * hop)
        self.assertEqual(dets_eq[0].end_sample, 4 * hop + sr)
        self.assertEqual(dets_eq[0].n_windows, 2)
        self.assertAlmostEqual(dets_eq[0].max_prob, 0.7)

        # 1 sample past 1.0 s -> 2 detections.
        dets_plus1 = h66.consolidate_segment_detections(
            [0.6, 0.7], [0, 0], [0, sr + 1]
        )
        self.assertEqual(len(dets_plus1), 2)

        # 1.25 s apart (5 hops) -> 2 detections.
        dets_gt = h66.consolidate_segment_detections(
            [0.6, 0.1, 0.1, 0.1, 0.1, 0.7],
            [0, 0, 0, 0, 0, 0],
            [0, hop, 2 * hop, 3 * hop, 4 * hop, 5 * hop],
        )
        self.assertEqual(len(dets_gt), 2)

        # Chaining: 0.0 s, 1.0 s, 2.0 s -> 1 detection; 0.0 s, 1.0 s, 2.25 s -> 2 detections.
        dets_chain = h66.consolidate_segment_detections(
            [0.6, 0.8, 0.7], [0, 0, 0], [0, sr, 2 * sr]
        )
        self.assertEqual(len(dets_chain), 1)
        self.assertEqual(dets_chain[0].n_windows, 3)

        dets_break = h66.consolidate_segment_detections(
            [0.6, 0.8, 0.7], [0, 0, 0], [0, sr, 2 * sr + hop]
        )
        self.assertEqual(len(dets_break), 2)

    def test_threshold_unsorted_and_invalid_inputs(self):
        # Exact threshold 0.5 included, 0.5 - 1e-9 excluded.
        dets = h66.consolidate_segment_detections(
            [0.5, 0.5 - 1e-9], [0, 1], [0, 0], threshold=0.5
        )
        self.assertEqual(len(dets), 1)
        self.assertEqual(dets[0].segment_id, 0)

        # Empty and all-negative.
        self.assertEqual(h66.consolidate_segment_detections([], [], []), [])
        self.assertEqual(h66.consolidate_segment_detections([0.1, 0.2], [0, 0], [0, 11025]), [])

        # Unsorted within segment & interleaved segment IDs.
        dets_mixed = h66.consolidate_segment_detections(
            [0.9, 0.8, 0.7],
            [0, 1, 0],
            [44100, 0, 0],
        )
        self.assertEqual(len(dets_mixed), 2)
        self.assertEqual(dets_mixed[0].segment_id, 0)
        self.assertEqual(dets_mixed[0].n_windows, 2)
        self.assertEqual(dets_mixed[1].segment_id, 1)

        # Fail-closed validation errors.
        with self.assertRaises(ValueError):
            h66.consolidate_segment_detections([0.9], [0, 1], [0])
        with self.assertRaises(ValueError):
            h66.consolidate_segment_detections([math.nan], [0], [0])
        with self.assertRaises(ValueError):
            h66.consolidate_segment_detections([1.5], [0], [0])
        with self.assertRaises(ValueError):
            h66.consolidate_segment_detections([0.8], [0], [-1])
        with self.assertRaises(ValueError):
            h66.consolidate_segment_detections([0.8, 0.9], [0, 0], [0, 0])  # duplicate
        with self.assertRaises(ValueError):
            h66.consolidate_segment_detections([0.8], [True], [0])

    def test_slice_and_consolidate_end_to_end_across_segments_and_short_segments(self):
        sr = h66.SR
        # Two independent 2.0 s segments (5 windows each: starts 0..44100).
        sliced = h66.slice_segment_windows([[0.0] * (2 * sr), [0.0] * (2 * sr)])
        self.assertEqual(len(sliced.waves), 10)
        # Positive at last window of seg 0 (idx 4) and first window of seg 1 (idx 5).
        probs = [0.1, 0.1, 0.1, 0.1, 0.9, 0.9, 0.1, 0.1, 0.1, 0.1]
        dets = h66.consolidate_segment_detections(
            probs, sliced.segment_ids, sliced.start_samples
        )
        self.assertEqual(len(dets), 2)
        self.assertEqual((dets[0].segment_id, dets[0].start_sample), (0, sr))
        self.assertEqual((dets[1].segment_id, dets[1].start_sample), (1, 0))
        self.assertEqual(h66.count_naive_flat_detections(probs), 1)

        # Two consecutive short (<1.0 s) segments both positive must stay 2 detections.
        short_sliced = h66.slice_segment_windows([[0.0] * 10000, [0.0] * 12000])
        short_dets = h66.consolidate_segment_detections(
            [0.8, 0.85], short_sliced.segment_ids, short_sliced.start_samples
        )
        self.assertEqual(len(short_dets), 2)
        self.assertEqual([d.segment_id for d in short_dets], [0, 1])


class H66FailClosedFormatTests(unittest.TestCase):
    def test_safetensors_file_and_hf_symlink_blob_validation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            blob_dir = root / "blobs"
            snap_dir = root / "snapshots" / "rev1"
            blob_dir.mkdir(parents=True)
            snap_dir.mkdir(parents=True)

            # Extensionless HF blob symlinked as model.safetensors must pass.
            blob_file = blob_dir / "deadbeefcafebabe"
            _write_minimal_safetensors(blob_file)
            link_path = snap_dir / "model.safetensors"
            os.symlink(blob_file, link_path)
            (snap_dir / "config.json").write_text(
                json.dumps({"do_stable_layer_norm": True, "num_hidden_layers": 12, "hidden_size": 768}),
                encoding="utf-8",
            )
            validated = h66.validate_safetensors_model_dir(snap_dir)
            self.assertEqual(validated, (link_path,))

            # Pickle disguised as .safetensors must fail closed.
            fake_st = root / "fake.safetensors"
            fake_st.write_bytes(pickle.dumps({"evil": 1}))
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_file(fake_st)

            # Non-safetensors extensions must fail closed.
            for ext in (".pt", ".pth", ".bin", ".pkl", ".pickle", ".ckpt"):
                bad = root / f"model{ext}"
                bad.write_bytes(b"not safetensors")
                with self.assertRaises(h66.UnsafeFormatError):
                    h66.validate_safetensors_file(bad)

            # 0-tensor safetensors file must fail closed.
            empty_hdr = json.dumps({"__metadata__": {"format": "pt"}}).encode("utf-8")
            zero_st = root / "empty.safetensors"
            zero_st.write_bytes(struct.pack("<Q", len(empty_hdr)) + empty_hdr)
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_file(zero_st)

    def test_model_dir_rejects_pickle_bin_pt_remote_code_and_index_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            # Direct .pt file path rejected.
            pt_file = root / "weights.pt"
            pt_file.write_bytes(pickle.dumps({"a": 1}))
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_model_dir(pt_file)

            # Dir with pytorch_model.bin only rejected.
            d_bin = root / "bin_only"
            d_bin.mkdir()
            (d_bin / "config.json").write_text("{}", encoding="utf-8")
            (d_bin / "pytorch_model.bin").write_bytes(pickle.dumps({"a": 1}))
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_model_dir(d_bin)

            # Dir with model.safetensors AND stray .bin/.pt/.pkl rejected.
            d_mixed = root / "mixed"
            d_mixed.mkdir()
            (d_mixed / "config.json").write_text("{}", encoding="utf-8")
            _write_minimal_safetensors(d_mixed / "model.safetensors")
            (d_mixed / "extra.pt").write_bytes(b"x")
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_model_dir(d_mixed)

            # Dir with config.json auto_map rejected.
            d_auto = root / "auto_map_dir"
            d_auto.mkdir()
            (d_auto / "config.json").write_text(json.dumps({"auto_map": {"AutoModel": "x.Y"}}), encoding="utf-8")
            _write_minimal_safetensors(d_auto / "model.safetensors")
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_model_dir(d_auto)

            # Sharded safetensors index: valid passes, traversal/non-safetensors rejected.
            d_sharded = root / "sharded"
            d_sharded.mkdir()
            (d_sharded / "config.json").write_text("{}", encoding="utf-8")
            _write_minimal_safetensors(d_sharded / "model-00001-of-00001.safetensors")
            (d_sharded / "model.safetensors.index.json").write_text(
                json.dumps({"weight_map": {"w": "model-00001-of-00001.safetensors"}}),
                encoding="utf-8",
            )
            self.assertEqual(len(h66.validate_safetensors_model_dir(d_sharded)), 1)

            (d_sharded / "model.safetensors.index.json").write_text(
                json.dumps({"weight_map": {"w": "../escape.safetensors"}}),
                encoding="utf-8",
            )
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_model_dir(d_sharded)

            # pytorch_model.bin.index.json fails closed.
            d_bin_idx = root / "bin_idx"
            d_bin_idx.mkdir()
            (d_bin_idx / "config.json").write_text("{}", encoding="utf-8")
            _write_minimal_safetensors(d_bin_idx / "model.safetensors")
            (d_bin_idx / "pytorch_model.bin.index.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_safetensors_model_dir(d_bin_idx)

            # Loaders fail closed before touching external ML libraries.
            with self.assertRaises(h66.UnsafeFormatError):
                h66.load_backbone_safetensors(d_bin)
            with self.assertRaises(h66.UnsafeFormatError):
                h66.load_safetensors_state_dict(pt_file)

    def test_npy_and_npz_pickle_rejection_pure_stdlib(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            # Valid numeric .npy passes.
            ok_npy = root / "ok.npy"
            ok_npy.write_bytes(_make_npy_bytes("<i8", (2,), struct.pack("<2q", 1, 2)))
            self.assertEqual(h66.validate_npy_no_pickle(ok_npy)["descr"], "<i8")

            # Raw pickle disguised as .npy fails.
            raw_pkl = root / "raw.npy"
            raw_pkl.write_bytes(pickle.dumps([1, 2, 3]))
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_npy_no_pickle(raw_pkl)

            # Object-dtype .npy fails.
            obj_npy = root / "obj.npy"
            obj_npy.write_bytes(_make_npy_bytes("|O", (1,), pickle.dumps("x")))
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_npy_no_pickle(obj_npy)

            # Structured dtype containing object field fails.
            struct_obj_npy = root / "struct_obj.npy"
            struct_obj_npy.write_bytes(_make_npy_bytes([("a", "<i4"), ("b", "|O")], (1,), b"\x00" * 8))
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_npy_no_pickle(struct_obj_npy)

            # Legacy .npz containing pickled H8 object array fails.
            legacy_npz = root / "legacy.npz"
            _write_valid_v2_npz(legacy_npz, legacy_object_key=True)
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_npz_no_pickle(legacy_npz)

            # .npz with non-.npy member fails.
            bad_member_npz = root / "bad_member.npz"
            with zipfile.ZipFile(bad_member_npz, "w") as zf:
                zf.writestr("evil.pkl", pickle.dumps({"a": 1}))
            with self.assertRaises(h66.UnsafeFormatError):
                h66.validate_npz_no_pickle(bad_member_npz)


class H66CacheInvalidationTests(unittest.TestCase):
    def test_stale_legacy_and_fingerprint_change_invalidation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            model_dir = root / "model"
            model_dir.mkdir()
            (model_dir / "config.json").write_text("{}", encoding="utf-8")
            _write_minimal_safetensors(model_dir / "model.safetensors", n_floats=2)
            shard_file = root / "shard.parquet"
            shard_file.write_bytes(b"shard-v1")
            cache_dir = root / "cache"
            cache_dir.mkdir()

            fp_model_1 = h66.compute_model_fingerprint(model_dir)
            fp_shard_1 = h66.compute_shard_fingerprint(fp_model_1, shard_file)

            # Legacy v1 shard cache (missing .meta.json and segment_ids/start_samples) fails.
            _write_valid_v2_npz(cache_dir / "shard_win.npz", include_shard_keys=False)
            (cache_dir / "shard_meta.json").write_text(
                json.dumps({"audio_s": 909.0, "windows": 1}), encoding="utf-8"
            )
            ok, reason = h66.cache_entry_status(
                cache_dir, "shard_win", fp_shard_1, require_shard_meta=True
            )
            self.assertFalse(ok)
            self.assertIn("missing_meta", reason)
            with self.assertRaises(h66.CacheStaleError):
                h66.assert_cache_valid(
                    cache_dir, "shard_win", fp_shard_1, require_shard_meta=True
                )

            # Write valid v2 shard cache -> passes.
            _write_valid_v2_npz(cache_dir / "shard_win.npz", include_shard_keys=True)
            (cache_dir / "shard_win.meta.json").write_text(
                json.dumps(
                    {
                        "cache_schema_version": h66.CACHE_SCHEMA_VERSION,
                        "name": "shard_win",
                        "fingerprint": fp_shard_1,
                    }
                ),
                encoding="utf-8",
            )
            (cache_dir / "shard_meta.json").write_text(
                json.dumps(
                    {
                        "cache_schema_version": h66.CACHE_SCHEMA_VERSION,
                        "fingerprint": fp_shard_1,
                        "audio_s": 909.0,
                        "windows": 1,
                        "n_segments": 1,
                        "window_samples": h66.SHARD_WIN_SAMPLES,
                        "hop_samples": h66.SHARD_HOP_SAMPLES,
                    }
                ),
                encoding="utf-8",
            )
            ok2, reason2 = h66.cache_entry_status(
                cache_dir, "shard_win", fp_shard_1, require_shard_meta=True
            )
            self.assertTrue(ok2, reason2)

            # Changing shard file or model weights invalidates fingerprint.
            shard_file.write_bytes(b"shard-v2")
            fp_shard_2 = h66.compute_shard_fingerprint(fp_model_1, shard_file)
            self.assertNotEqual(fp_shard_1, fp_shard_2)
            ok3, reason3 = h66.cache_entry_status(
                cache_dir, "shard_win", fp_shard_2, require_shard_meta=True
            )
            self.assertFalse(ok3)
            self.assertEqual(reason3, "fingerprint_mismatch")

            _write_minimal_safetensors(model_dir / "model.safetensors", n_floats=4)
            fp_model_2 = h66.compute_model_fingerprint(model_dir)
            self.assertNotEqual(fp_model_1, fp_model_2)

            # invalidate_stale_cache cleans up stale files and downstream checkpoints.
            _write_minimal_safetensors(cache_dir / "top4.safetensors")
            (cache_dir / "top4.safetensors.meta.json").write_text("{}", encoding="utf-8")
            (cache_dir / "preds_top4.npz").write_bytes(b"x")
            removed = h66.invalidate_stale_cache(
                cache_dir,
                "shard_win",
                companion_files=("shard_meta.json",),
                invalidate_models=True,
            )
            self.assertIn("shard_win.npz", removed)
            self.assertIn("shard_meta.json", removed)
            self.assertIn("top4.safetensors", removed)
            self.assertIn("preds_top4.npz", removed)
            self.assertFalse((cache_dir / "top4.safetensors").exists())

    def test_checkpoint_cache_validation(self):
        with tempfile.TemporaryDirectory() as td:
            ckpt = Path(td) / "top4.safetensors"
            _write_minimal_safetensors(ckpt)
            # Missing metadata fails closed.
            with self.assertRaises(h66.CacheStaleError):
                h66.validate_checkpoint_cache(ckpt, "fp-abc")
            # Stale metadata fails closed.
            Path(f"{ckpt}.meta.json").write_text(
                json.dumps({"cache_schema_version": h66.CACHE_SCHEMA_VERSION, "train_fingerprint": "fp-old"}),
                encoding="utf-8",
            )
            with self.assertRaises(h66.CacheStaleError):
                h66.validate_checkpoint_cache(ckpt, "fp-abc")
            # Matching metadata passes.
            Path(f"{ckpt}.meta.json").write_text(
                json.dumps({"cache_schema_version": h66.CACHE_SCHEMA_VERSION, "train_fingerprint": "fp-abc"}),
                encoding="utf-8",
            )
            self.assertEqual(h66.validate_checkpoint_cache(ckpt, "fp-abc"), ckpt)

    def test_cls_fingerprint_tracks_labels_and_wav_changes_and_preflight_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            clips = root / "clips"
            (clips / "train").mkdir(parents=True)
            wav = clips / "train" / "000000.wav"
            wav.write_bytes(b"RIFF1234")
            labels_csv = clips / "labels.csv"
            labels_csv.write_text(
                "split,label_name,file,snr_db\ntrain,SW_Luna,train/000000.wav,12.0\n",
                encoding="utf-8",
            )
            fp1 = h66.compute_cls_fingerprint("model-fp", clips)
            # Modifying WAV size invalidates fingerprint.
            wav.write_bytes(b"RIFF12345678")
            fp2 = h66.compute_cls_fingerprint("model-fp", clips)
            self.assertNotEqual(fp1, fp2)
            # Modifying labels.csv invalidates fingerprint.
            labels_csv.write_text(
                "split,label_name,file,snr_db\ntrain,SW_Nana,train/000000.wav,12.0\n",
                encoding="utf-8",
            )
            fp3 = h66.compute_cls_fingerprint("model-fp", clips)
            self.assertNotEqual(fp2, fp3)

            # validate_all_caches_for_train fails closed immediately on missing/stale cache.
            cfg = h66.Config(
                model=root / "model",
                clips=clips,
                det_dir=root / "det",
                shard=root / "shard.parquet",
                cache=root / "cache",
            )
            cfg.cache.mkdir()
            fps = {
                "cls": fp3,
                "det_train": "d1",
                "det_validation": "d2",
                "det_test": "d3",
                "shard_win": "s1",
            }
            with self.assertRaises(h66.CacheStaleError):
                h66.validate_all_caches_for_train(cfg, fps)


class H66LeakageAndAssumptionAuditTests(unittest.TestCase):
    def _base_rows(self):
        return [
            {
                "split": "train",
                "label_name": "SW_Luna",
                "file": "train/000000.wav",
                "sha256": "aaa",
                "name": "2019-11-13_sess1",
                "snr_db": "10.0",
            },
            {
                "split": "train",
                "label_name": "SW_Nana",
                "file": "train/000001.wav",
                "sha256": "bbb",
                "name": "2019-11-13_sess2",
                "snr_db": "20.0",
            },
            {
                "split": "validation",
                "label_name": "SW_Luna",
                "file": "validation/000000.wav",
                "sha256": "ccc",
                "name": "2019-11-13_sess3",  # same day as train, different session
                "snr_db": "15.0",
            },
            {
                "split": "test",
                "label_name": "SW_Nana",
                "file": "test/000000.wav",
                "sha256": "ddd",
                "name": "2019-11-14_sess4",
                "snr_db": "",  # missing SNR counted explicitly
            },
        ]

    def test_cls_split_audit_passes_and_reports_shared_days_and_nan_snr(self):
        audit = h66.audit_cls_splits(self._base_rows())
        self.assertEqual(audit.split_counts, {"train": 2, "validation": 1, "test": 1})
        self.assertEqual(audit.session_overlap_train_heldout, 0)
        self.assertEqual(audit.day_overlap_train_heldout, 1)
        self.assertEqual(audit.shared_days_train_heldout, ("2019-11-13",))
        self.assertEqual(audit.nan_snr_train, 0)
        self.assertEqual(audit.nan_snr_heldout, 1)

    def test_cls_split_audit_fails_closed_on_session_file_sha_and_schema_leakage(self):
        # Session leakage
        rows = self._base_rows()
        rows[2]["name"] = "2019-11-13_sess1"
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_cls_splits(rows)

        # File path leakage
        rows = self._base_rows()
        rows[2]["file"] = "train/000000.wav"
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_cls_splits(rows)

        # SHA-256 leakage
        rows = self._base_rows()
        rows[3]["sha256"] = "aaa"
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_cls_splits(rows)

        # Unknown split value
        rows = self._base_rows()
        rows[2]["split"] = "dev"
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_cls_splits(rows)

        # Unknown label_name
        rows = self._base_rows()
        rows[2]["label_name"] = "UNKNOWN_TYPE"
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_cls_splits(rows)

    def test_det_split_audit_guards_bytes_sessions_and_warns_when_session_meta_absent(self):
        meta = {
            "train": {"n": 2, "audio_sha256": ["h1", "h2"], "session_columns": [], "sessions": []},
            "validation": {"n": 1, "audio_sha256": ["h3"], "session_columns": [], "sessions": []},
            "test": {"n": 1, "audio_sha256": ["h4"], "session_columns": [], "sessions": []},
        }
        audit = h66.audit_det_splits(meta, cls_heldout_sha256=["c1"])
        self.assertFalse(audit.session_disjointness_verified)
        self.assertTrue(any("lack session" in w for w in audit.warnings))

        # Exact audio-byte overlap within det fails closed.
        meta_dup = {
            **meta,
            "test": {"n": 1, "audio_sha256": ["h1"], "session_columns": [], "sessions": []},
        }
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_det_splits(meta_dup)

        # Cross-dataset exact audio-byte overlap with cls held-out fails closed.
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_det_splits(meta, cls_heldout_sha256=["h2"])

        # Cross-dataset session overlap fails closed when session metadata is present.
        meta_sess = {
            "train": {"n": 1, "audio_sha256": ["h1"], "session_columns": ["session_id"], "sessions": ["s1"]},
            "validation": {"n": 1, "audio_sha256": ["h2"], "session_columns": ["session_id"], "sessions": ["s2"]},
            "test": {"n": 1, "audio_sha256": ["h3"], "session_columns": ["session_id"], "sessions": ["s3"]},
        }
        audit_ok = h66.audit_det_splits(meta_sess, cls_heldout_sessions=["s9"])
        self.assertTrue(audit_ok.session_disjointness_verified)
        with self.assertRaises(h66.SplitLeakageError):
            h66.audit_det_splits(meta_sess, cls_heldout_sessions=["s1"])

    def test_s01_day_and_window_names(self):
        self.assertEqual(h66.parse_day("Exp_13_Nov_2019_0915am"), "2019-11-13")
        self.assertEqual(h66.parse_day("13-11-19-1221"), "2019-11-13")
        self.assertEqual(h66.parse_day("Exp_01_Feb_2020_0945am"), "2020-02-01")
        meta = {split: {"n": 1, "session_columns": ["name"], "sessions": [split + ".wav"]}
                for split in ("train", "validation", "test")}
        self.assertFalse(h66.audit_det_splits(meta).session_disjointness_verified)

    def test_train_fit_snr_terciles_prevent_heldout_leakage_and_track_missing(self):
        train_snrs = [0.0, 10.0, 20.0, 30.0, math.nan]
        cuts = h66.fit_train_snr_terciles(train_snrs)
        self.assertAlmostEqual(cuts[0], 10.0)
        self.assertAlmostEqual(cuts[1], 20.0)

        # Held-out shift does not affect train-fit cuts, and NaN is bucketed explicitly.
        buckets = h66.assign_snr_terciles([5.0, 10.0, 15.0, 25.0, math.nan, None], cuts)
        self.assertEqual(buckets["snr_low"], [0, 1])
        self.assertEqual(buckets["snr_mid"], [2])
        self.assertEqual(buckets["snr_high"], [3])
        self.assertEqual(buckets["snr_missing"], [4, 5])

    def test_encoder_assumptions_and_pilot_vs_h60_gate_separation(self):
        good_cfg = types.SimpleNamespace(
            do_stable_layer_norm=True, num_hidden_layers=12, hidden_size=768
        )
        h66.validate_encoder_assumptions(good_cfg, start_layer=8)

        post_ln_cfg = types.SimpleNamespace(
            do_stable_layer_norm=False, num_hidden_layers=12, hidden_size=768
        )
        with self.assertRaises(ValueError):
            h66.validate_encoder_assumptions(post_ln_cfg, start_layer=8)

        # Curated window passes, 10-class macro recall misses -> inconclusive, H60 event gate False.
        g_inc = h66.summarize_pilot_gates(
            macro_recall_10=0.6430,
            curated_window_recall=0.9702,
            curated_window_precision=0.9939,
            is_exploratory=False,
        )
        self.assertFalse(g_inc["pilot_type_10class_macro_recall_pass"])
        self.assertTrue(g_inc["pilot_curated_window_pass"])
        self.assertFalse(g_inc["h60_continuous_event_gate_passed"])
        self.assertEqual(g_inc["verdict"], "inconclusive")

        # Even if pilot thresholds were met, H60 continuous event gate remains False,
        # and an exploratory iteration is marked unconfirmed rather than supported.
        g_exp = h66.summarize_pilot_gates(
            macro_recall_10=0.90,
            curated_window_recall=0.95,
            curated_window_precision=0.95,
            is_exploratory=True,
        )
        self.assertTrue(g_exp["pilot_all_pass"])
        self.assertFalse(g_exp["h60_continuous_event_gate_passed"])
        self.assertEqual(g_exp["verdict"], "exploratory_pilot_targets_met_unconfirmed")


@unittest.skipUnless(HAS_NUMPY, "NumPy not installed in this isolated test environment")
class H66NumpySafeLoadTests(unittest.TestCase):
    def test_load_set_and_load_npy_safe_reject_pickles_and_load_v2(self):
        import numpy as np

        with tempfile.TemporaryDirectory() as td:
            cdir = Path(td)
            # Pickled object .npy rejected.
            obj_arr = np.array([{"a": 1}], dtype=object)
            np.save(str(cdir / "bad_y.npy"), obj_arr, allow_pickle=True)
            with self.assertRaises(h66.UnsafeFormatError):
                h66.load_npy_safe(cdir / "bad_y.npy")

            # Legacy pickled object .npz rejected.
            np.savez(
                str(cdir / "legacy.npz"),
                H8=obj_arr,
                FL=np.array([1], dtype="int64"),
                extract_s=np.array(1.0),
            )
            with self.assertRaises(h66.UnsafeFormatError):
                h66.load_set(cdir, "legacy", 8)

            # Valid v2 numeric shard cache loads cleanly as list of arrays with segment keys.
            fp = "fp-test"
            np.savez(
                str(cdir / "shard_win.npz"),
                H4flat=np.zeros((5, 4), dtype="float16"),
                H8flat=np.arange(20, dtype="float16").reshape(5, 4),
                off=np.array([0, 2, 5], dtype="int64"),
                FL=np.array([2, 3], dtype="int64"),
                extract_s=np.array(2.5, dtype="float64"),
                segment_ids=np.array([0, 1], dtype="int64"),
                start_samples=np.array([0, 0], dtype="int64"),
            )
            (cdir / "shard_win.meta.json").write_text(
                json.dumps(
                    {
                        "cache_schema_version": h66.CACHE_SCHEMA_VERSION,
                        "name": "shard_win",
                        "fingerprint": fp,
                    }
                ),
                encoding="utf-8",
            )
            (cdir / "shard_meta.json").write_text(
                json.dumps(
                    {
                        "cache_schema_version": h66.CACHE_SCHEMA_VERSION,
                        "fingerprint": fp,
                        "audio_s": 2.0,
                        "windows": 2,
                        "n_segments": 2,
                        "window_samples": h66.SHARD_WIN_SAMPLES,
                        "hop_samples": h66.SHARD_HOP_SAMPLES,
                    }
                ),
                encoding="utf-8",
            )
            H, fl, ext_s, extra = h66.load_set(
                cdir,
                "shard_win",
                8,
                expected_fingerprint=fp,
                require_shard_meta=True,
                extra_keys=("segment_ids", "start_samples"),
            )
            self.assertIsInstance(H, list)
            self.assertEqual([len(a) for a in H], [2, 3])
            self.assertEqual(fl.tolist(), [2, 3])
            self.assertAlmostEqual(ext_s, 2.5)
            self.assertEqual(extra["segment_ids"].tolist(), [0, 1])
            self.assertEqual(extra["start_samples"].tolist(), [0, 0])

            # Corrupt offset table fails closed.
            np.savez(
                str(cdir / "bad_off.npz"),
                H4flat=np.zeros((5, 4), dtype="float16"),
                H8flat=np.zeros((5, 4), dtype="float16"),
                off=np.array([0, 3, 5], dtype="int64"),
                FL=np.array([2, 3], dtype="int64"),
                extract_s=np.array(1.0, dtype="float64"),
            )
            with self.assertRaises(h66.CacheStaleError):
                h66.load_set(cdir, "bad_off", 8)


if __name__ == "__main__":
    unittest.main()
