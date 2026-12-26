"""Synthetic checks for the S15 body orientation forecast."""
import importlib.util
from pathlib import Path
import sys
import unittest

HAS_DEPS = all(importlib.util.find_spec(p) for p in ("numpy", "openpyxl"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import numpy as np
    import two_second_turns as t


@unittest.skipUnless(HAS_DEPS, "T-63 uses NumPy and openpyxl")
class Turns(unittest.TestCase):
    def setUp(self):
        self.block = np.array([[a, 0, 500+i, i, i, i, 2*i, 1, i/10]
                               for i, a in enumerate([0, np.pi/6, .1, .7, .3])])

    def test_next_interval_and_inclusive_boundary(self):
        x, y = t.examples(self.block)
        np.testing.assert_array_equal(y, [1, 0, 1, 0])
        np.testing.assert_array_equal(x[:, 0], self.block[:-1, 0])
        self.block[-1, :6] = 1
        changed, targets = t.examples(self.block)
        np.testing.assert_array_equal(x, changed)
        self.assertEqual(targets[-1], 1)
        self.block[-1, 6] += 2
        with self.assertRaises(ValueError):
            t.examples(self.block)

    def test_rotation_keeps_movement_and_coverage(self):
        self.block[1, 2:6] = np.nan
        x, _ = t.examples(self.block)
        shifted = t.rotate(x, 1)
        np.testing.assert_array_equal(shifted[:, :4], x[:, :4])
        np.testing.assert_array_equal(shifted[:, 4:], x[[3, 1, 0, 2], 4:])
        self.assertEqual(x[1, 3], 0)

    def test_train_only_scaling_penalty_and_imputation(self):
        x = np.array([[-1.], [-1.], [1.], [1.]])
        y = np.array([0., 0., 1., 1.])
        p = t.logistic(x, y, np.array([[1.], [np.nan], [500.]]))
        self.assertAlmostEqual(p[1], .5)
        # Symmetric training design gives slope = 1 - p(1).
        self.assertAlmostEqual(np.log(p[0]/(1-p[0])), 1-p[0])
        self.assertAlmostEqual(p[0], t.logistic(x, y, x[2:3])[0])
        with self.assertRaises(ValueError):
            t.logistic(x, np.zeros(4), x)

    def test_verdict_checks_both_encounters_and_sparse_events(self):
        y = [np.array([0., 1.]*3)]*2
        scores = np.array([[.25, .21, .22, .19], [.22, .21, .20, .19]])
        self.assertEqual(t.verdict(y, scores, .05), "candidate")
        self.assertEqual(t.verdict(y, scores, .06), "inconclusive")
        scores[1, -1] = .23
        self.assertEqual(t.verdict(y, scores, .01), "inconclusive")
        scores[0, -1] = .21
        self.assertEqual(t.verdict(y, scores, .01), "failed")
        self.assertIn("sparse", t.verdict([y[0][1:], y[1]], scores, .01))
