"""Regression tests for the H66 independent validation, no audio required."""
import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import h66_transfer as transfer


class TransferTests(unittest.TestCase):
    def test_touching_contours_are_separate(self):
        events = [(0, 1), (1, 3), (2, 4), (2.5, 4)]
        self.assertEqual(transfer.overlap(events), [False, True, True, True])
        self.assertEqual(transfer.simultaneous(events), 2)

    def test_exactly_four_hops_join_but_five_do_not(self):
        self.assertEqual(transfer.merged([i in {0, 4, 9} for i in range(10)]),
                         [(0, 2), (2.25, 3.25)])
        self.assertEqual(transfer.merged([]), [])

    def test_empty_file_is_not_a_measured_false_positive(self):
        stats = transfer.summarize([transfer.measure([], [True, False])])
        self.assertEqual(stats["empty_alerts"], 1)
        self.assertIsNone(stats["recall"])
        self.assertIsNone(stats["mae_ms"])

    @unittest.skipUnless(importlib.util.find_spec("scipy"), "requires scipy")
    def test_one_long_detection_cannot_claim_two_overlapping_whistles(self):
        stats = transfer.measure([(0, .8), (.1, 1.1)], [True, True])
        self.assertEqual(stats["overlap_found"], 1)
        self.assertEqual(stats["missed"], [1])

    @unittest.skipUnless(importlib.util.find_spec("scipy"), "requires scipy")
    def test_cardinality_precedes_nearest_onset(self):
        events = [(.1, 5), (.3, .6)]
        self.assertEqual(transfer.match(events, [(0, 1), (3, 4)]), [(0, 1), (1, 0)])
        self.assertEqual(transfer.match([(0, 1)], [(1, 2)]), [])
