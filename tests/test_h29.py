"""Synthetic controls for H29. Skip when only standard-library packages are installed."""
import importlib.util
from pathlib import Path
import sys
import unittest

HAS_DEPS = all(importlib.util.find_spec(pkg) for pkg in ("numpy", "pyarrow", "scipy", "soundfile"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import h29_detect as detector
    import h29_timing as timing
    import numpy as np


@unittest.skipUnless(HAS_DEPS, "H29 scientific packages required")
class ContinuousTiming(unittest.TestCase):
    def test_simultaneous_distinct_tracks(self):
        a = (1, 0, "A", np.zeros(50, int) + 30)
        b = (1, 0, "B", np.zeros(50, int) + 75)
        harmonic = (1, 0, "C", np.zeros(50, int) + 100)
        self.assertFalse(detector.duplicate(a, b))
        self.assertTrue(detector.duplicate(a, harmonic))
        self.assertTrue(detector.duplicate(a, a))

    def test_gap_boundaries_and_censor(self):
        calls = [(0, 60, "A")] + [(i, i + 10, "B") for i in [0, 39, 40, 60, 110, 160, 260, 560]]
        self.assertEqual(list(timing.histogram(calls)), [3, 1, 1, 1, 1])
        self.assertEqual(timing.censor(calls)[1][0], 40)
        self.assertEqual(timing.recount({0: (2021, 600, calls)}), [3, 1, 1, 1, 1])

    def test_shift_keeps_rhythm_and_matches_pair_loop(self):
        calls = [(10, 40, "A"), (50, 70, "A"), (65, 100, "B"), (130, 170, "C")]
        for mode in ["broad", "tight"]:
            starts, dur = timing.phases(calls, 400, np.random.default_rng(5), mode, 999)
            self.assertTrue(np.all((starts[:, 1] - starts[:, 0]) % 400 == 40))
            batch = timing.shifted(calls, 400, np.random.default_rng(5), mode)
            for s, score in zip(starts, batch):
                events = [(x, x + d, c[2]) for x, d, c in zip(s, dur, calls)]
                self.assertEqual(list(score), list(timing.histogram(events)))

    def test_reversal_preserves_gap_and_exchanges_order(self):
        calls = [(40, 90, "A"), (170, 180, "B"), (200, 280, "A")]
        rev = timing.mirror(300, calls)
        self.assertEqual(timing.mirror(300, rev), calls)
        self.assertEqual(timing.order(calls), {("A", "B"): 1})
        self.assertEqual(timing.order(rev), {("B", "A"): 1})
