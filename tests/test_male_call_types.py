"""Synthetic T-70 checks, without downloads."""
import importlib.util
from pathlib import Path
import sys
import unittest
from fractions import Fraction

HAS_DEPS = all(importlib.util.find_spec(p) for p in ("numpy", "openpyxl", "pypdf"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import numpy as np
    import male_call_types as m


@unittest.skipUnless(HAS_DEPS, "S16 uses pypdf, NumPy and openpyxl")
class MaleCalls(unittest.TestCase):
    def test_grid_requires_full_agreement(self):
        marks = [(5, "QU"), (20, "W"), (45, "B")]
        self.assertEqual(m.labels(marks, 3, range(-1, 11)), [None, None, {"B"}])
        self.assertEqual(m.labels(marks, 3, [0]), [{"QU"}, {"W"}, {"B"}])
        # Both endpoints give W in the middle bin, an interior offset does not.
        self.assertIsNone(m.labels([(12, "W"), (35, "W")], 3, range(-1, 11))[1])
        with self.assertRaises(ValueError):
            m.labels([(0, "QU")], 3, [-1])

    def test_no_implicit_silence_or_double_counting(self):
        for s in (None, set(), {"IND"}, {"B", "IND"}, {"B", "QU"}):
            self.assertIsNone(m.arm(s))
        self.assertEqual(m.arm({"QU"}), "quack")
        self.assertEqual(m.arm({"W", "CS"}), "other")
        self.assertIsNone(m.arm({"W", "CS"}, burst_only=True))
        self.assertEqual(m.arm({"B"}, burst_only=True), "other")

    def test_strata_ties_and_unique_coverage(self):
        labels = np.array(["quack", "quack", "other", "quack", "other", None])
        current = np.array([0, 0, 0, 1, 1, 0])
        future = np.array([0, 1, 1, 1, 1, 0])
        # 1 win and 2 ties, ignoring cross-stratum pairs and excluded rows.
        self.assertEqual(m.match(labels, current, future), (Fraction(1, 3), 2))
        self.assertEqual(m.match(labels, current, 1-future), (Fraction(-1, 3), 2))
        self.assertEqual(m.match(labels[:2], current[:2], future[:2]), (None, 0))

    def test_next_vs_delayed_and_last_bin(self):
        from contextlib import redirect_stdout
        import io
        block = np.zeros((5, 9))
        block[3, 0] = m.TURN
        grid = [{"QU"}, None, {"B"}, None, {"B"}]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(m.evaluate(grid, block)[:2], (1, 1))
            self.assertEqual(m.evaluate(grid, block, lag=2)[:2], (0, 1))
