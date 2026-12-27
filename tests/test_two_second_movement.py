"""Synthetic checks only. No archive required."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

HAS_DEPS = all(importlib.util.find_spec(p) for p in ("numpy", "openpyxl"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import numpy as np
    import two_second_movement as m


@unittest.skipUnless(HAS_DEPS, "T-62 uses NumPy and openpyxl")
class Movement(unittest.TestCase):
    @staticmethod
    def block(n, start):
        return np.array([[i/10, i % 2, 100 + i, 2*i, 3*i, 4*i, start + 2*i, 1, i/20]
                         for i in range(n)], float)

    def test_target_is_next_interval(self):
        a = self.block(6, 100)
        x, y = m.examples(a, 1)
        np.testing.assert_array_equal(x[:, 0], a[:-1, 8])
        np.testing.assert_array_equal(y, a[1:, 8])
        np.testing.assert_array_equal(m.examples(a, 2)[1], a[2:, 8])
        with self.assertRaises(ValueError):
            m.examples(a, 0)

    def test_missing_sounds_and_shift(self):
        a = self.block(6, 100)
        a[1, 2:6] = np.nan
        x, _ = m.examples(a, 1)
        rotated = m.rotate(x, 1)
        np.testing.assert_array_equal(rotated[:, :4], x[:, :4])
        np.testing.assert_array_equal(rotated[:, 4:], x[[4, 1, 0, 2, 3], 4:])
        self.assertEqual(rotated[1, 3], 0)
        self.assertTrue(np.isnan(rotated[1, 4:]).all())

    def test_no_held_out_leakage(self):
        tr = m.examples(self.block(10, 200), 1)
        test = self.block(6, 600)
        before = m.predict(tr, m.examples(test, 1))
        test[1:, 8] += 100
        test[1:, 2:6] *= 30
        after = m.predict(tr, m.examples(test, 1))
        np.testing.assert_allclose(before[0], after[0])

    def test_constant_and_missing_training_inputs(self):
        x = np.array([[3., 2.], [3., np.nan], [3., 4.]])
        y = np.array([1., 2., 3.])
        pred, beta = m.ridge(x, y, np.array([[1000., np.nan]]))
        self.assertEqual(beta[0], 0)
        self.assertAlmostEqual(pred[0], 2)
        with self.assertRaises(ValueError):
            m.ridge(x * np.nan, y, x)

    def test_recount_and_rotations(self):
        a, b = self.block(5, 0), self.block(8, 500)
        b[2, 2:6] = np.nan
        first, second = m.examples(a, 1), m.examples(b, 1)
        fwd, reverse = m.predict(first, second), m.predict(second, first)
        p, y = m.recount(a, b, 1)
        np.testing.assert_allclose(p, fwd, atol=1e-12)
        np.testing.assert_array_equal(y, second[1])
        score = (abs(fwd[:, 4] - y).mean() + abs(reverse[:, 4] - first[1]).mean()) / 2
        hits, total = m.alignment([first, second], score)
        self.assertEqual(total, 4 * 6)
        self.assertGreaterEqual(hits, 1)

    def test_gap_and_partial_data_rejected(self):
        rows = []
        for key, n, mcount in [(1, 25, 21), (2, 104, 79)]:
            a = self.block(n, 1000 * key)
            a[:, 7] = key
            for i, r in enumerate(a.tolist()):
                if i >= mcount:
                    r[2:6] = ["NA"] * 4
                rows.append(r)
        self.assertEqual([len(a) for a in m.validate(rows)], [25, 104])
        rows[30][6] += 1
        with self.assertRaisesRegex(ValueError, "unordered"):
            m.validate(rows)
        rows[30][6] -= 1
        rows[24][2] = 50
        with self.assertRaisesRegex(ValueError, "missingness"):
            m.validate(rows)

    def test_input_checksum(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "case1.xlsx"
            path.write_bytes(b"other version")
            with self.assertRaisesRegex(ValueError, "v3"):
                m.read(path)
