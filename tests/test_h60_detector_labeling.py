"""Synthetic regression tests for H60 detector-labeling bounded proxy.

Core tests use the Python standard library only so they run in isolated CI
without third-party packages or raw S01 audio. An optional NumPy test also
exercises WAV FFT contour extraction end to end on synthetic 96 kHz clips.
"""

from __future__ import annotations

import csv
import importlib.util
import io
import math
import struct
import sys
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import h60_detector_labeling as h60  # noqa: E402

HAS_NUMPY = importlib.util.find_spec("numpy") is not None


def _const(value: float, dim: int = 4) -> tuple[float, ...]:
    return (float(value),) * dim


class H60MarginAndVerdictTests(unittest.TestCase):
    def test_margin_abstention_rescues_macro_recall_within_cap(self):
        # Centroids at 0.0 (A) and 10.0 (B).
        # Training has 2 low-margin errors (margin 1.0) and 8 accurate items (margin >= 2.0),
        # so fit_margin_threshold chooses threshold=2.0 (20% train abstention, 100% train recall).
        types = ("A", "B")
        train = [
            h60.Example("A", _const(0.0)),   # pred A, margin 10
            h60.Example("A", _const(0.0)),   # pred A, margin 10
            h60.Example("A", _const(0.0)),   # pred A, margin 10
            h60.Example("A", _const(4.0)),   # pred A, margin 2.0
            h60.Example("A", _const(5.5)),   # pred B (wrong), margin 1.0
            h60.Example("B", _const(10.0)),  # pred B, margin 10
            h60.Example("B", _const(10.0)),  # pred B, margin 10
            h60.Example("B", _const(10.0)),  # pred B, margin 10
            h60.Example("B", _const(6.0)),   # pred B, margin 2.0
            h60.Example("B", _const(4.5)),   # pred A (wrong), margin 1.0
        ]
        centroids, missing_tr, _ = h60.fit_centroids(train, types=types)
        self.assertEqual(missing_tr, ())
        train_scored = [h60.classify_example(ex, centroids, types=types) for ex in train]
        fit = h60.fit_margin_threshold(train_scored, max_abstention=0.30, types=types)
        self.assertAlmostEqual(fit.threshold, 2.0)
        self.assertAlmostEqual(fit.train_abstention, 0.20)
        self.assertAlmostEqual(fit.train_macro_recall_kept, 1.0)

        # Held-out: full-set macro recall is 0.60 (<0.70), because 4 of 10 are
        # misclassified (3 with margin 1.0 < 2.0, 1 with margin 4.0).
        # After abstaining the 3 low-margin errors (30% abstention), 6 of 7 kept
        # are right -> selective macro recall = (3/4 + 3/3) / 2 = 0.875 >= 0.70.
        held = [
            h60.Example("A", _const(0.0)),   # pred A, margin 10
            h60.Example("A", _const(0.0)),   # pred A, margin 10
            h60.Example("A", _const(0.0)),   # pred A, margin 10
            h60.Example("A", _const(7.0)),   # pred B (wrong), margin 4
            h60.Example("A", _const(5.5)),   # pred B (wrong), margin 1 -> abstained
            h60.Example("B", _const(10.0)),  # pred B, margin 10
            h60.Example("B", _const(10.0)),  # pred B, margin 10
            h60.Example("B", _const(10.0)),  # pred B, margin 10
            h60.Example("B", _const(4.5)),   # pred A (wrong), margin 1 -> abstained
            h60.Example("B", _const(4.5)),   # pred A (wrong), margin 1 -> abstained
        ]
        held_scored = [h60.classify_example(ex, centroids, types=types) for ex in held]

        full_rep = h60.evaluate_predictions(held_scored, threshold=0.0, types=types)
        self.assertAlmostEqual(full_rep.macro_recall_kept, 0.60)
        self.assertEqual(full_rep.verdict, "inconclusive")

        rep = h60.evaluate_predictions(held_scored, threshold=fit.threshold, types=types)
        self.assertEqual(rep.held_total, 10)
        self.assertEqual(rep.held_kept, 7)
        self.assertAlmostEqual(rep.abstention, 0.30)
        self.assertAlmostEqual(rep.macro_recall_kept, 0.875)
        self.assertAlmostEqual(rep.macro_recall_overall, 0.60)
        self.assertEqual(rep.verdict, "feasible")
        self.assertEqual(rep.failed_gates, ())

    def test_high_kept_accuracy_but_low_kept_macro_recall_fails(self):
        # Imbalanced held-out: 9 of 10 are A (all right), 1 is B (wrong).
        # Kept accuracy = 0.90, abstention = 0.0, but macro recall = 0.50 < 0.70.
        held_scored = [
            h60.ScoredExample("A", "A", 5.0, False, False) for _ in range(9)
        ] + [h60.ScoredExample("B", "A", 5.0, False, False)]
        rep = h60.evaluate_predictions(held_scored, threshold=1.0, types=("A", "B"))
        self.assertAlmostEqual(rep.kept_accuracy, 0.90)
        self.assertAlmostEqual(rep.macro_recall_kept, 0.50)
        self.assertEqual(rep.verdict, "inconclusive")
        self.assertIn("macro_recall_below_target", rep.failed_gates)

    def test_high_macro_recall_but_held_abstention_above_cap_fails(self):
        # Training threshold (4.0) stays frozen; held-out shift causes 40% abstention.
        types = ("A", "B")
        train_scored = [
            h60.ScoredExample("A", "B", 1.0, False, False),
            h60.ScoredExample("A", "B", 2.0, False, False),
            h60.ScoredExample("B", "A", 3.0, False, False),
            h60.ScoredExample("A", "A", 4.0, False, False),
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("A", "A", 6.0, False, False),
            h60.ScoredExample("B", "B", 7.0, False, False),
            h60.ScoredExample("B", "B", 8.0, False, False),
            h60.ScoredExample("B", "B", 9.0, False, False),
            h60.ScoredExample("B", "B", 10.0, False, False),
        ]
        fit = h60.fit_margin_threshold(train_scored, max_abstention=0.30, types=types)
        self.assertAlmostEqual(fit.threshold, 4.0)

        held_scored = [
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("A", "A", 1.0, False, False),  # abstained
            h60.ScoredExample("A", "A", 1.0, False, False),  # abstained
            h60.ScoredExample("B", "B", 5.0, False, False),
            h60.ScoredExample("B", "B", 5.0, False, False),
            h60.ScoredExample("B", "B", 5.0, False, False),
            h60.ScoredExample("B", "B", 1.0, False, False),  # abstained
            h60.ScoredExample("B", "B", 1.0, False, False),  # abstained
        ]
        rep = h60.evaluate_predictions(held_scored, threshold=fit.threshold, types=types)
        self.assertAlmostEqual(rep.macro_recall_kept, 1.0)
        self.assertAlmostEqual(rep.abstention, 0.40)
        self.assertEqual(rep.verdict, "inconclusive")
        self.assertIn("abstention_above_cap", rep.failed_gates)

    def test_threshold_uses_training_data_only_not_held_out(self):
        # Identical training set with completely different held-out margin scales
        # must produce the exact same frozen threshold (both optimal and quantile).
        types = ("A", "B")
        train_scored = [
            h60.ScoredExample("A", "B", 0.1, False, False),
            h60.ScoredExample("A", "B", 0.2, False, False),
            h60.ScoredExample("B", "A", 0.3, False, False),
            h60.ScoredExample("A", "A", 0.4, False, False),
            h60.ScoredExample("A", "A", 0.5, False, False),
            h60.ScoredExample("A", "A", 0.6, False, False),
            h60.ScoredExample("B", "B", 0.7, False, False),
            h60.ScoredExample("B", "B", 0.8, False, False),
            h60.ScoredExample("B", "B", 0.9, False, False),
            h60.ScoredExample("B", "B", 1.0, False, False),
        ]
        fit_opt = h60.fit_margin_threshold(train_scored, max_abstention=0.30, types=types)
        fit_q = h60.fit_quantile_threshold(train_scored, max_abstention=0.30, types=types)
        self.assertAlmostEqual(fit_opt.threshold, 0.4)
        self.assertAlmostEqual(fit_q.threshold, 0.4)

        held_high = [
            h60.ScoredExample("A", "A", 100.0, False, False),
            h60.ScoredExample("B", "B", 100.0, False, False),
        ]
        held_low = [
            h60.ScoredExample("A", "A", 0.01, False, False),
            h60.ScoredExample("B", "B", 0.01, False, False),
        ]
        rep_high = h60.evaluate_predictions(held_high, threshold=fit_opt.threshold, types=types)
        rep_low = h60.evaluate_predictions(held_low, threshold=fit_opt.threshold, types=types)
        self.assertAlmostEqual(rep_high.abstention, 0.0)
        self.assertAlmostEqual(rep_low.abstention, 1.0)

    def test_fast_sweep_matches_bruteforce_candidate_search(self):
        types = ("A", "B", "C")
        train_scored = [
            h60.ScoredExample("A", None, None, True, False),
            h60.ScoredExample("B", None, 0.0, False, True),
            h60.ScoredExample("A", "B", 0.2, False, False),
            h60.ScoredExample("C", "A", 0.2, False, False),
            h60.ScoredExample("B", "B", 0.5, False, False),
            h60.ScoredExample("A", "A", 0.5, False, False),
            h60.ScoredExample("C", "C", 0.5, False, False),
            h60.ScoredExample("A", "A", 0.9, False, False),
            h60.ScoredExample("B", "B", 1.2, False, False),
            h60.ScoredExample("C", "C", 1.5, False, False),
            h60.ScoredExample("A", "A", 2.0, False, False),
            h60.ScoredExample("B", "B", 2.0, False, False),
            h60.ScoredExample("C", "C", 2.5, False, False),
            h60.ScoredExample("A", "A", 3.0, False, False),
        ]
        fit = h60.fit_margin_threshold(train_scored, max_abstention=0.30, types=types)

        candidates = [0.0] + sorted(
            {
                item.margin
                for item in train_scored
                if not item.is_unextractable and not item.is_tie and item.margin is not None
            }
        )
        best_thr, best_rec = None, -1.0
        for thr in candidates:
            rep = h60.evaluate_predictions(train_scored, threshold=thr, types=types)
            if rep.abstention <= 0.30 + 1e-12 and rep.macro_recall_kept is not None:
                if rep.macro_recall_kept > best_rec + 1e-12:
                    best_rec = rep.macro_recall_kept
                    best_thr = thr
        self.assertAlmostEqual(fit.threshold, best_thr)
        self.assertAlmostEqual(fit.train_macro_recall_kept, best_rec)

    def test_every_held_out_example_stays_in_coverage_denominator(self):
        # 10 held-out examples: 2 unextractable, 1 centroid tie, 1 margin abstained,
        # 6 kept and right. Dropping unextractable clips would falsely yield 6/8=75%
        # coverage (25% abstention <= 30%), passing the gate; keeping all 10 gives
        # 6/10=60% coverage (40% abstention > 30%) -> inconclusive.
        held_scored = [
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("A", None, None, True, False),   # unextractable
            h60.ScoredExample("A", None, 0.0, False, True),    # centroid tie
            h60.ScoredExample("B", "B", 5.0, False, False),
            h60.ScoredExample("B", "B", 5.0, False, False),
            h60.ScoredExample("B", "B", 5.0, False, False),
            h60.ScoredExample("B", None, None, True, False),   # unextractable
            h60.ScoredExample("B", "B", 0.5, False, False),    # margin abstained
        ]
        rep = h60.evaluate_predictions(held_scored, threshold=1.0, types=("A", "B"))
        self.assertEqual(rep.held_total, 10)
        self.assertEqual(rep.held_extractable, 8)
        self.assertEqual(rep.held_unextractable, 2)
        self.assertEqual(rep.held_centroid_ties, 1)
        self.assertEqual(rep.held_margin_abstained, 1)
        self.assertEqual(rep.held_kept, 6)
        self.assertEqual(rep.held_abstained, 4)
        self.assertEqual(
            rep.held_kept
            + rep.held_margin_abstained
            + rep.held_centroid_ties
            + rep.held_unextractable,
            rep.held_total,
        )
        self.assertAlmostEqual(rep.coverage, 0.60)
        self.assertAlmostEqual(rep.abstention, 0.40)
        self.assertAlmostEqual(rep.macro_recall_kept, 1.0)
        self.assertAlmostEqual(rep.macro_recall_overall, 0.60)
        self.assertEqual(rep.verdict, "inconclusive")
        self.assertIn("abstention_above_cap", rep.failed_gates)


class H60MissingClassesAndTiesTests(unittest.TestCase):
    def test_missing_train_class_handled_without_nan_or_crash(self):
        types = ("A", "B", "C")
        train = [
            h60.Example("A", _const(0.0)),
            h60.Example("B", _const(10.0)),
            h60.Example("C", None),  # only unextractable clip in train -> missing
        ]
        centroids, missing_tr, used = h60.fit_centroids(train, types=types)
        self.assertEqual(missing_tr, ("C",))
        self.assertEqual(used["C"], 0)
        self.assertNotIn("C", centroids)

        held = [
            h60.Example("A", _const(0.0)),
            h60.Example("B", _const(10.0)),
            h60.Example("C", _const(0.0)),
        ]
        held_scored = [h60.classify_example(ex, centroids, types=types) for ex in held]
        rep = h60.evaluate_predictions(
            held_scored, threshold=0.0, types=types, missing_train_types=missing_tr
        )
        self.assertEqual(rep.missing_train_types, ("C",))
        self.assertAlmostEqual(rep.per_class["C"].kept_recall, 0.0)
        self.assertEqual(rep.verdict, "inconclusive")
        self.assertIn("missing_train_classes", rep.failed_gates)

    def test_fewer_than_two_trained_classes_abstains_cleanly(self):
        types = ("A", "B")
        train = [h60.Example("A", _const(0.0))]
        centroids, missing_tr, _ = h60.fit_centroids(train, types=types)
        self.assertEqual(missing_tr, ("B",))
        scored = [h60.classify_example(h60.Example("A", _const(0.0)), centroids, types=types)]
        self.assertTrue(scored[0].is_tie)
        self.assertIsNone(scored[0].margin)
        fit = h60.fit_margin_threshold(scored, max_abstention=0.30, types=types)
        self.assertTrue(math.isinf(fit.threshold))
        rep = h60.evaluate_predictions(
            scored, threshold=fit.threshold, types=types, missing_train_types=missing_tr
        )
        self.assertEqual(rep.verdict, "inconclusive")
        self.assertIn("insufficient_trained_classes", rep.failed_gates)

    def test_missing_held_class_excluded_from_mean_and_blocks_feasible(self):
        types = ("A", "B", "C")
        held_scored = [
            h60.ScoredExample("A", "A", 5.0, False, False),
            h60.ScoredExample("B", "B", 5.0, False, False),
        ]
        rep = h60.evaluate_predictions(held_scored, threshold=1.0, types=types)
        self.assertEqual(rep.missing_held_types, ("C",))
        self.assertEqual(rep.present_held_types, ("A", "B"))
        self.assertIsNone(rep.per_class["C"].kept_recall)
        self.assertAlmostEqual(rep.macro_recall_kept, 1.0)
        self.assertEqual(rep.verdict, "inconclusive")
        self.assertIn("missing_held_classes", rep.failed_gates)

    def test_zero_kept_present_class_contributes_zero_to_macro_recall(self):
        # Class C is present in held-out (2 examples), but both are abstained.
        # Overall abstention is 2/10 = 20% <= 30%, A and B are 100%, but C must
        # contribute 0.0 (not be skipped!) -> macro recall = 2/3 < 0.70 -> inconclusive.
        types = ("A", "B", "C")
        held_scored = (
            [h60.ScoredExample("A", "A", 5.0, False, False) for _ in range(4)]
            + [h60.ScoredExample("B", "B", 5.0, False, False) for _ in range(4)]
            + [h60.ScoredExample("C", "C", 0.2, False, False) for _ in range(2)]
        )
        rep = h60.evaluate_predictions(held_scored, threshold=1.0, types=types)
        self.assertAlmostEqual(rep.abstention, 0.20)
        self.assertEqual(rep.zero_kept_types, ("C",))
        self.assertAlmostEqual(rep.per_class["C"].kept_recall, 0.0)
        self.assertAlmostEqual(rep.macro_recall_kept, 2.0 / 3.0)
        self.assertEqual(rep.verdict, "inconclusive")
        self.assertIn("macro_recall_below_target", rep.failed_gates)

    def test_nearest_centroid_tie_abstains_instead_of_alphabetical_choice(self):
        centroids = {"A": _const(0.0), "B": _const(10.0)}
        # Equidistant point 5.0 with true label "A" (alphabetically first) must abstain.
        scored = h60.classify_example(h60.Example("A", _const(5.0)), centroids, types=("A", "B"))
        self.assertTrue(scored.is_tie)
        self.assertIsNone(scored.pred_label)
        self.assertAlmostEqual(scored.margin, 0.0)
        self.assertFalse(h60.is_kept(scored, threshold=0.0))

    def test_threshold_ties_kept_and_counted_explicitly(self):
        # 2 wrong items below 0.5, 7 right items tied at 0.5, 1 right item at 0.9.
        types = ("A", "B")
        train_scored = [
            h60.ScoredExample("A", "B", 0.1, False, False),
            h60.ScoredExample("B", "A", 0.2, False, False),
            h60.ScoredExample("A", "A", 0.5, False, False),
            h60.ScoredExample("A", "A", 0.5, False, False),
            h60.ScoredExample("A", "A", 0.5, False, False),
            h60.ScoredExample("A", "A", 0.5, False, False),
            h60.ScoredExample("B", "B", 0.5, False, False),
            h60.ScoredExample("B", "B", 0.5, False, False),
            h60.ScoredExample("B", "B", 0.5, False, False),
            h60.ScoredExample("B", "B", 0.9, False, False),
        ]
        fit = h60.fit_margin_threshold(train_scored, max_abstention=0.30, types=types)
        qfit = h60.fit_quantile_threshold(train_scored, max_abstention=0.30, types=types)
        self.assertAlmostEqual(fit.threshold, 0.5)
        self.assertAlmostEqual(qfit.threshold, 0.5)
        self.assertEqual(fit.train_kept, 8)
        self.assertEqual(fit.train_abstained, 2)
        self.assertEqual(fit.train_threshold_ties, 7)
        self.assertTrue(fit.feasible_on_train)

        held_scored = [
            h60.ScoredExample("A", "A", 0.5, False, False),
            h60.ScoredExample("B", "B", 0.5, False, False),
            h60.ScoredExample("B", "B", 0.2, False, False),
        ]
        rep = h60.evaluate_predictions(held_scored, threshold=fit.threshold, types=types)
        self.assertEqual(rep.held_kept, 2)
        self.assertEqual(rep.held_threshold_ties, 2)

    def test_mandatory_training_ties_exceeding_cap_set_zero_threshold(self):
        # 4 of 10 training items are centroid ties (40% > 30%).
        types = ("A", "B")
        train_scored = [
            h60.ScoredExample("A", None, 0.0, False, True) for _ in range(4)
        ] + [
            h60.ScoredExample("A", "A", 0.5 + 0.1 * i, False, False) for i in range(3)
        ] + [
            h60.ScoredExample("B", "B", 0.8 + 0.1 * i, False, False) for i in range(3)
        ]
        fit = h60.fit_margin_threshold(train_scored, max_abstention=0.30, types=types)
        self.assertAlmostEqual(fit.threshold, 0.0)
        self.assertEqual(fit.train_kept, 6)
        self.assertAlmostEqual(fit.train_abstention, 0.40)
        self.assertFalse(fit.feasible_on_train)

    def test_snr_terciles_use_training_data_only_and_skip_missing(self):
        train = [
            h60.Example("A", _const(0.0), 1.0),
            h60.Example("A", _const(0.0), 2.0),
            h60.Example("A", _const(0.0), 3.0),
            h60.Example("B", _const(10.0), 4.0),
            h60.Example("B", _const(10.0), None),
        ]
        cuts = h60.fit_snr_terciles(train)
        self.assertIsNotNone(cuts)
        self.assertAlmostEqual(cuts[0], 2.0)
        self.assertAlmostEqual(cuts[1], 3.0)

        held_scored = [
            h60.ScoredExample("A", "A", 5.0, False, False, 1.5),
            h60.ScoredExample("A", "A", 5.0, False, False, 2.5),
            h60.ScoredExample("B", "B", 5.0, False, False, 50.0),
            h60.ScoredExample("B", "B", 5.0, False, False, None),
        ]
        strata, missing_snr = h60.evaluate_snr_strata(
            held_scored, cuts, threshold=1.0, types=("A", "B")
        )
        self.assertEqual(missing_snr, 1)
        self.assertEqual([s.total for s in strata], [1, 1, 1])

    def test_run_experiment_with_synthetic_csv_and_contour_fn(self):
        types = ("A", "B")
        contour_map: dict[str, tuple[float, ...] | None] = {
            "train/a0.wav": _const(0.0),
            "train/a1.wav": _const(0.2),
            "train/b0.wav": _const(10.0),
            "train/b1.wav": _const(9.8),
            "test/a0.wav": _const(0.1),
            "test/a1.wav": None,
            "test/b0.wav": _const(9.9),
            "test/b1.wav": _const(5.0),  # centroid tie between 0.1 and 9.9
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (root / "labels.csv").open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["split", "index", "label_name", "file", "snr_db"])
                w.writerow(["train", 0, "A", "train/a0.wav", "5.0"])
                w.writerow(["train", 1, "A", "train/a1.wav", "10.0"])
                w.writerow(["train", 2, "B", "train/b0.wav", "15.0"])
                w.writerow(["train", 3, "B", "train/b1.wav", "20.0"])
                w.writerow(["test", 0, "A", "test/a0.wav", "6.0"])
                w.writerow(["test", 1, "A", "test/a1.wav", "12.0"])
                w.writerow(["test", 2, "B", "test/b0.wav", "18.0"])
                w.writerow(["test", 3, "B", "test/b1.wav", ""])

            report, _, lines = h60.run_experiment(
                root,
                types=types,
                contour_fn=lambda p: contour_map[p.relative_to(root).as_posix()],
            )
            self.assertEqual(report.held_total, 4)
            self.assertEqual(report.held_unextractable, 1)
            self.assertEqual(report.held_centroid_ties, 1)
            self.assertEqual(report.held_kept, 2)
            self.assertAlmostEqual(report.abstention, 0.50)
            self.assertEqual(report.verdict, "inconclusive")
            self.assertIn("exploratory verdict", lines[-1])


def _write_tone_wav(path: Path, freq_hz: float, n_samples: int, sr: int = 96_000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = [
        int(16000 * math.sin(2.0 * math.pi * freq_hz * i / sr))
        for i in range(n_samples)
    ]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))


@unittest.skipUnless(HAS_NUMPY, "NumPy required for WAV FFT contour extraction")
class H60WavEndToEndTests(unittest.TestCase):
    def test_wav_contour_and_short_clip_handling(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            long_a = root / "train/a0.wav"
            long_b = root / "train/b0.wav"
            short_clip = root / "test/short.wav"
            _write_tone_wav(long_a, 6000.0, 4096)
            _write_tone_wav(long_b, 14000.0, 4096)
            _write_tone_wav(short_clip, 6000.0, 256)

            c_a = h60.contour(long_a)
            c_b = h60.contour(long_b)
            c_short = h60.contour(short_clip)
            self.assertIsNotNone(c_a)
            self.assertIsNotNone(c_b)
            self.assertEqual(len(c_a), 32)
            self.assertEqual(len(c_b), 32)
            self.assertLess(c_a[0], c_b[0])
            self.assertIsNone(c_short)

            with (root / "labels.csv").open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["split", "index", "label_name", "file", "snr_db"])
                for idx, t in enumerate(h60.TYPES):
                    freq = 5000.0 + idx * 1800.0
                    tr_rel = f"train/{idx:06d}.wav"
                    te_rel = f"test/{idx:06d}.wav"
                    _write_tone_wav(root / tr_rel, freq, 4096)
                    _write_tone_wav(root / te_rel, freq, 4096)
                    w.writerow(["train", idx, t, tr_rel, str(5.0 + idx)])
                    w.writerow(["test", idx, t, te_rel, str(5.0 + idx)])
                w.writerow(["test", 99, h60.TYPES[0], "test/short.wav", "10.0"])

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = h60.main([str(root)])
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("unextractable=1", out)
            self.assertIn("kept=7/8", out)
            self.assertIn("exploratory verdict", out)
            self.assertIn(": feasible", out)


if __name__ == "__main__":
    unittest.main()
