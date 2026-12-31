"""Window checks need only Python. Calibration checks also use NumPy and SciPy."""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from h49_windows import Anchor, match, score

HAS_DEPS = all(importlib.util.find_spec(p) for p in ("numpy", "scipy"))
if HAS_DEPS:
    import numpy as np
    import h49_redesign as design


class Windows(unittest.TestCase):
    def test_order_and_competing_calls(self):
        a = Anchor(20000, ())
        self.assertEqual(score(a, 1000, [20400, 22000], [21500]),
                         (True, True, False, False, True, False))
        self.assertEqual(score(a, 1000, [20050, 21000, 21500], []), (False,) * 6)
        self.assertEqual(score(a, 1000, [23000, 1, 26500], []),
                         (False, True, True, True, False, True))

    def test_matching(self):
        a = Anchor(500000, (2, 0))
        bad = [Anchor(550000, a.history), Anchor(560000, (2, 1)),
               Anchor(561000, a.history, False), Anchor(800001, a.history)]
        self.assertIsNone(match(a, bad))
        good = [Anchor(560000, a.history), Anchor(440000, a.history)]
        self.assertEqual(match(a, bad + good), good[1])

    def test_grid_is_relative_to_real_onset(self):
        a = Anchor(500125, ())
        off_grid = Anchor(560500, ())
        last = Anchor(800125, ())
        self.assertEqual(match(a, [off_grid, last]), last)
        self.assertIsNone(match(a._replace(eligible=False), [last]))

    def test_rival_tie_and_placebo_boundaries(self):
        a = Anchor(0, ())
        self.assertEqual(score(a, 1000, [51, 1501, -20000, 6000], [51]),
                         (True, True, False, False, False, False))
        self.assertEqual(score(a, 1000, [-18500, 7500], []),
                         (False, False, True, True, False, False))
        with self.assertRaises(ValueError):
            score(a, 50, [], [])


@unittest.skipUnless(HAS_DEPS, "H49 simulation requires numpy and scipy")
class Calibration(unittest.TestCase):
    def test_three_point_sensitivity_keeps_original_rule(self):
        count = np.full((1, 100, 10), 2)
        z = np.zeros_like(count)
        for net, expected in [(59, False), (60, True)]:
            diff = z.copy()
            for day in range(net):
                diff[0, day, day % 10] = 1
            cells = [(diff, diff), (z, z)]
            self.assertFalse(design.decide(count, [z, z], cells)[2].any())
            _, sig, passed = design.decide(count, [z, z], cells, 3)
            self.assertTrue(sig[0, 0])
            self.assertEqual(passed.tolist(), [[expected, False]])
            scalar = design.recount(count[0], [z[0], z[0]],
                                    [(diff[0], diff[0]), (z[0], z[0])], 3)
            self.assertEqual(scalar, [expected, False])

    def test_minimum_cluster_counts(self):
        for shape in [(1, 29, 10), (1, 35, 9)]:
            count = np.full(shape, 2)
            z = np.zeros_like(count)
            effect = z.copy()
            effect[:, ::2] = 1
            _, sig, passed = design.decide(count, [z, z], [(effect, effect)] * 2)
            self.assertFalse(sig.any() or passed.any())

    def test_two_sided_family(self):
        self.assertAlmostEqual(design.critical(35, 10), 2.6850108468, places=8)

    def test_zero_information_abstains(self):
        z = np.zeros((1, 35, 10), int)
        est, positive, passed = design.decide(z, [z, z], [(z, z)] * 2)
        self.assertFalse(positive.any() or passed.any())
        self.assertTrue(np.isfinite(est).all())

    def test_vetoes(self):
        count = np.full((1, 35, 10), 2)
        z = np.zeros_like(count)
        effect = z.copy()
        effect[:, ::2] = 1
        placebo = z.copy()
        placebo.ravel()[:14] = 1  # exactly 2% at n=700
        for check, strict, expected in [(z, effect, True), (placebo, effect, False),
                                        (z, z, False)]:
            _, sig, passed = design.decide(count, [check, z], [(effect, strict), (z, z)])
            self.assertEqual(sig.tolist(), [[True, False]])
            self.assertEqual(passed.tolist(), [[expected, False]])
            self.assertEqual(design.recount(count[0], [check[0], z[0]],
                                             [(effect[0], strict[0]), (z[0], z[0])]),
                             [expected, False])

    def test_nonidentifiability(self):
        results = [design.simulate(35, 10, s) for s in design.SCENARIOS
                   if s.name in ("overlap08", "acute")]
        np.testing.assert_array_equal(*results)
