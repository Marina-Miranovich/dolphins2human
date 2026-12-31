"""Synthetic playback tests, no access to S14 required."""
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


HAS_DEPS = all(importlib.util.find_spec(pkg) for pkg in ("numpy", "openpyxl"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import numpy as np
    import shark_bay_avoidance as s


@unittest.skipUnless(HAS_DEPS, "Shark Bay forecast requires numpy and openpyxl")
class SharkBay(unittest.TestCase):
    def setUp(self):
        self.data = {
            s.FEMALE: np.array(list("AABBCDDE")),
            s.MALE: np.array(list("abacadxy")),
            "Date": np.array([1, 2, 3, 1, 4, 5, 6, 7]),
            s.STATE: np.array([0, 0, 0, 0, 0, 0, 0, 1]),
            s.TARGET: np.array([5., 8., 0., 7., 9., 3., 5., 7.]),
            "consort_male": np.array([.1, .5, .1, .7, .1, .2, .9, .3]),
            "SRI": np.zeros(8),
        }

    def test_exclusions_and_weighting(self):
        tr, te, w = next(s.folds(self.data))
        np.testing.assert_array_equal(te, [0, 1])
        np.testing.assert_array_equal(tr, [2, 4, 5, 6])
        np.testing.assert_allclose(w, [1, 1, .5, .5])
        tr, _, _ = next(s.folds(self.data, purge_males=True))
        np.testing.assert_array_equal(tr, [5, 6])
        with self.assertRaisesRegex(ValueError, "Abstain"):
            list(s.folds(self.data))

    def test_no_held_out_outcome_or_constant_feature_leakage(self):
        tr, te, w = next(s.folds(self.data))
        x = np.column_stack([self.data[k] for k in s.HISTORY])
        y = self.data[s.TARGET]
        pred = s.predict(x, y, tr, te, w)
        y[te] = 300
        x[te, 1] = 8000
        np.testing.assert_allclose(pred, s.predict(x, y, tr, te, w))

    def test_lower_median_tie(self):
        errors = s.median_losses(np.array([5, 2, 2, 2, 0]),
                                 [(np.arange(4), np.array([4]), np.array([1, 1/3, 1/3, 1/3]))])
        self.assertEqual(errors.tolist(), [2])

    def test_recount(self):
        self.data[s.STATE][:] = 0
        np.testing.assert_allclose(s.compare(self.data, list(s.folds(self.data))),
                                   s.recount(self.data), atol=1e-8)

    def test_reject_unverified_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.xlsx"
            path.write_bytes(b"other file")
            with self.assertRaisesRegex(ValueError, "checksum"):
                s.load(path)
