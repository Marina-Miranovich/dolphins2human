"""Synthetic timing pairs only. No thesis download needed."""
import importlib.util
from pathlib import Path
import sys
import unittest

HAS_PYPDF = importlib.util.find_spec("pypdf") is not None
if HAS_PYPDF:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import pop_timing as timing


@unittest.skipUnless(HAS_PYPDF, "S17 timing check uses pypdf")
class PopTiming(unittest.TestCase):
    def setUp(self):
        self.control = "ABC XYZ F C A PAIR 0 NA 0 0 0 0"
        self.treatment = "ABC XYZ F T A PAIR 1 5 2 0 10 -8"

    def test_variable_focal_width_exclusions_and_sign(self):
        rows = ["QRS F T B DUO 1 1 4 1 45 20", self.control,
                "AAA BBB w/ CCC M C X PAIR 1 3 2 1 30 5",
                self.treatment, "QRS F C B DUO 1 2 4 1 45 10"]
        self.assertCountEqual(timing.female_differences(rows), [(2, -8), (1, 10)])

    def test_reject_incomplete_duplicate_or_mismatched_pair(self):
        for extra in ([], [self.control], [self.treatment.replace("PAIR", "OTHER")],
                      [self.treatment.replace("XYZ", "GHI")]):
            with self.assertRaises(ValueError):
                timing.female_differences([self.control] + extra)

    def test_two_sided_flips_include_zero_and_equal_magnitude(self):
        self.assertEqual(timing.sign_flips([1, 2, 0]), (4, 8))
        self.assertEqual(timing.sign_flips([-1, 2, 0]), (8, 8))
