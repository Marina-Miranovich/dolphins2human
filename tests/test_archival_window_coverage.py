import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from archival_window_coverage import flags


class WindowCoverage(unittest.TestCase):
    def test_boundaries(self):
        block = [(0, 1600)]
        self.assertTrue(flags(0, block)[0])
        self.assertFalse(flags(400, block)[3])
        self.assertFalse(flags(1600, block)[0])
        self.assertFalse(flags(2100, block)[1])
        self.assertTrue(flags(3600, block)[1])
        self.assertFalse(flags(3601, block)[1])

    def test_later_playback(self):
        block = [(0, 1600), (2600, 4200)]
        self.assertEqual(flags(3100, block), (True, True, False, False))
        self.assertEqual(flags(4800, block), (False, True, True, False))
