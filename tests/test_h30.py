"""Synthetic tests for H30. No external data or network required."""
import importlib.util
from datetime import datetime, timedelta
from pathlib import Path
import sys
import unittest

HAS_DEPS = all(importlib.util.find_spec(pkg) for pkg in ("numpy", "openpyxl"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import numpy as np
    import h30_oltremare as h30


@unittest.skipUnless(HAS_DEPS, "H30 needs numpy and openpyxl")
class Oltremare(unittest.TestCase):
    def setUp(self):
        base = datetime(2021, 11, 20, 10)
        self.blocks = [
            h30.Block(base + timedelta(minutes=5*i), [(0, 1, "W")] * n)
            for i, n in enumerate([1, 2, 3, 4, 5, 42, 1])
        ]
        self.blocks[5].activity = "ORD"
        self.blocks[6].activity = "ORD"

    def test_history_and_activity_boundary(self):
        self.assertEqual(list(h30.breaks(self.blocks)), [(0, 5)])
        scores = h30.forecast(self.blocks, 0, 5, h30.SINGLE)
        self.assertEqual(scores.tolist(), [[3, 4, 7], [4, 4, 9]])
        self.blocks[5].labels.clear()
        self.blocks[4].labels.append((2, 3, "MW"))
        np.testing.assert_array_equal(scores, h30.forecast(self.blocks, 0, 5, h30.SINGLE))
        self.assertEqual(h30.forecast(self.blocks, 0, 5, h30.BOTH)[-1, 1], 5)

    def test_no_bridge(self):
        self.blocks[3].activity = "PLAY"
        self.assertEqual(list(h30.breaks(self.blocks)), [])
        self.blocks[3].activity = "other"
        self.blocks[5].time += timedelta(seconds=151)
        self.assertEqual(list(h30.breaks(self.blocks)), [])

    def test_tied_ranks(self):
        np.testing.assert_array_equal(h30.ranks([7, 4, 4]), [1, .25, .25])
        np.testing.assert_array_equal(h30.ranks([0, 0]), [.5, .5])

    def test_gap_edges_and_shift_against_direct_loop(self):
        events = [(0, 1_000_000), (800_000, 900_000), (1_000_000, 1_200_000),
                  (1_500_000, 1_700_000), (2_000_000, 2_500_000), (14_000_000, 14_500_000),
                  (299_000_000, 299_999_999)]
        counts, shifted = h30.gap_counts(events, np.random.default_rng(17))
        gaps = [s - e for i, (s, _) in enumerate(events) for _, e in events[:i]]
        expected = [sum(g < 0 for g in gaps), sum(0 <= g < 500_000 for g in gaps),
                    sum(500_000 <= g < 1_000_000 for g in gaps),
                    sum(1_000_000 <= g < 2_000_000 for g in gaps)]
        self.assertEqual(counts.tolist(), expected)
        rng = np.random.default_rng(17)
        shifts = rng.choice([-1, 1], 999) * rng.integers(5_000_000, 30_000_001, 999)
        direct = [sum(500_000 <= (s+d) % 300_000_000 - e < 1_000_000
                      for i, (s, _) in enumerate(events) for j, (_, e) in enumerate(events)
                      if i != j) for d in shifts]
        self.assertGreater(max(direct), 0)
        self.assertEqual(shifted.tolist(), direct)
