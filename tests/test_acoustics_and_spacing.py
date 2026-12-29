"""Synthetic T-71 fixtures. Public files are not needed."""
import importlib.util
from pathlib import Path
import sys
import unittest

HAS_DEPS = all(importlib.util.find_spec(p) for p in ("numpy", "openpyxl"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import numpy as np
    import acoustics_and_spacing as s


@unittest.skipUnless(HAS_DEPS, "The T-63 model needs NumPy and openpyxl")
class Spacing(unittest.TestCase):
    def test_lag_no_crossing_and_concurrent_baseline(self):
        a = s.Record("A", 0, (3,), (11, 9), 2)
        b = s.Record("A", 1, (4,), (1, 2), 2)
        records = {(10, 1): a, (10, 2): b, (10, 4): a,
                   (10, 5): s.Record("A", 0, (1,), (8, 9), 3),
                   (11, 6): a, (11, 7): s.Record("B", 1, (2,), (5, 6), 2)}
        keys, _, x, z, y = s.examples(records)
        self.assertEqual(keys, [(10, 1)])
        np.testing.assert_array_equal(x, [[3, 0]])
        np.testing.assert_array_equal(z, [[11, 9]])
        np.testing.assert_array_equal(y, [1])
        self.assertEqual(s.examples(records, concurrent=True)[2].shape, (6, 1))

    def test_rotation_preserves_gaps_and_pairing(self):
        parts = list(s.runs([(1, 1), (1, 2), (1, 4), (2, 5), (2, 6)]))
        self.assertEqual(parts, [slice(0, 2), slice(2, 3), slice(3, 5)])
        z = np.arange(10).reshape(5, 2)
        shifted = s.rotate(z, parts, np.random.default_rng(71))
        for part in parts:
            self.assertCountEqual(shifted[part].tolist(), z[part].tolist())

    def test_held_out_outcomes_do_not_influence_predictions(self):
        a = np.repeat([True, False], 3)
        x = np.arange(6).reshape(6, 1)
        y = np.array([1., 0., 1., 0., 1., 0.])
        for model in (None, x):
            initial = s.predict(model, y, [a, ~a])
            modified = s.predict(model, np.where(a, 1-y, y), [a, ~a])
            np.testing.assert_allclose(initial[a], modified[a])
        np.testing.assert_allclose(s.scores(np.zeros(6), y, [a, ~a]), [2/3, 1/3])
        with self.assertRaises(ValueError):
            s.predict(x, np.ones(6), [a, ~a])

    def test_duplicate_and_unknown_categories_rejected(self):
        with self.assertRaises(ValueError):
            s.unique([1, 1], lambda i: i)
        with self.assertRaises(ValueError):
            s.indicators("?", ["", "tight"])
