"""Synthetic regression tests for H61 continuous outcome-window coverage."""
import json
from datetime import datetime, timedelta
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import h61_dolphinfree_slowdown as h61  # noqa: E402


def _write_encounter(root: Path, base_time: datetime, file_contours: dict[int, list[tuple[float, float]]]) -> None:
    """Write synthetic per-minute PyAVA JSON contour files under the DOLPHINFREE layout."""
    ann_dir = root / "DOLPHINFREE_public" / "Single_hydrophone" / "Whistle_annotations"
    ann_dir.mkdir(parents=True, exist_ok=True)
    for start_s, spans in file_contours.items():
        ts = base_time + timedelta(seconds=start_s)
        fname = f"SCW0001_{ts.strftime('%Y%m%d_%H%M%S')}-contours.json"
        payload = {
            str(k): [[onset, 10000.0], [offset, 11000.0]]
            for k, (onset, offset) in enumerate(spans)
        }
        (ann_dir / fname).write_text(json.dumps(payload), encoding="utf-8")


class H61ContinuousCoverage(unittest.TestCase):
    def test_merge_and_window_coverage_helpers(self):
        # Missing minute between [0, 60] and [120, 180]
        merged = h61.merge_coverage_intervals([0.0, 120.0])
        self.assertEqual(merged, [(0.0, 60.0), (120.0, 180.0)])
        self.assertFalse(h61.window_continuously_covered(merged, 20.1, 140.1))
        self.assertFalse(h61.window_continuously_covered(merged, 60.0, 180.0))

        # Contiguous three minutes [0, 180]
        merged = h61.merge_coverage_intervals([0.0, 60.0, 120.0])
        self.assertEqual(merged, [(0.0, 180.0)])
        self.assertTrue(h61.window_continuously_covered(merged, 20.1, 140.1))
        self.assertTrue(h61.window_continuously_covered(merged, 60.0, 180.0))
        self.assertFalse(h61.window_continuously_covered(merged, 60.1, 180.1))

        # Sub-minute gap [60, 65) inside outcome window
        merged = h61.merge_coverage_intervals([0.0, 65.0, 125.0])
        self.assertEqual(merged, [(0.0, 60.0), (65.0, 185.0)])
        self.assertFalse(h61.window_continuously_covered(merged, 20.1, 140.1))

        # Overlapping starts merge into one continuous interval
        merged = h61.merge_coverage_intervals([0.0, 30.0, 60.0, 120.0])
        self.assertEqual(merged, [(0.0, 180.0)])
        self.assertTrue(h61.window_continuously_covered(merged, 20.1, 140.1))

    def test_missing_minute_0_and_120_not_counted_as_bout_ending(self):
        # Regression for the exact review bug: files at 0 s and 120 s leave [60, 120)
        # unannotated; a 4th whistle ending at 20.1 s must NOT be eligible or count y=1.
        with tempfile.TemporaryDirectory() as tmp:
            _write_encounter(
                Path(tmp),
                datetime(2022, 7, 16, 12, 0, 0),
                {
                    0: [(1.0, 1.5), (5.0, 5.5), (10.0, 10.5), (19.5, 20.1)],
                    120: [],
                },
            )
            rows, nenc, nfiles = h61.load(tmp)
            self.assertEqual((nenc, nfiles), (1, 2))
            self.assertEqual(rows, [])

    def test_180s_gap_inside_same_encounter_rejected(self):
        # Files at 0 s and 180 s are grouped into one encounter (gap <= 180 s),
        # and the next start (180 s) lies past offset + 120 (140.1 s).
        # The outcome window crosses unannotated [60, 180) and must be rejected.
        with tempfile.TemporaryDirectory() as tmp:
            _write_encounter(
                Path(tmp),
                datetime(2022, 7, 16, 12, 0, 0),
                {
                    0: [(1.0, 1.5), (5.0, 5.5), (10.0, 10.5), (19.5, 20.1)],
                    180: [],
                },
            )
            rows, nenc, nfiles = h61.load(tmp)
            self.assertEqual((nenc, nfiles), (1, 2))
            self.assertEqual(rows, [])

    def test_subminute_gap_rejected(self):
        # Files at 0 s, 65 s, 125 s leave [60, 65) unannotated inside (20.1, 140.1].
        with tempfile.TemporaryDirectory() as tmp:
            _write_encounter(
                Path(tmp),
                datetime(2022, 7, 16, 12, 0, 0),
                {
                    0: [(1.0, 1.5), (5.0, 5.5), (10.0, 10.5), (19.5, 20.1)],
                    65: [],
                    125: [],
                },
            )
            rows, nenc, nfiles = h61.load(tmp)
            self.assertEqual((nenc, nfiles), (1, 3))
            self.assertEqual(rows, [])

    def test_gap_starting_right_at_offset_boundary_rejected(self):
        # Files at 0 s, 120 s, 180 s: candidate ending at 60.0 s needs (60, 180],
        # which crosses missing (60, 120) and must be rejected.
        with tempfile.TemporaryDirectory() as tmp:
            _write_encounter(
                Path(tmp),
                datetime(2022, 7, 16, 12, 0, 0),
                {
                    0: [(10.0, 10.5), (25.0, 25.5), (40.0, 40.5), (59.5, 60.0)],
                    120: [],
                    180: [],
                },
            )
            rows, _, _ = h61.load(tmp)
            self.assertEqual(rows, [])

    def test_contiguous_boundaries_and_true_bout_ending(self):
        # Files at 0 s, 60 s, 120 s give continuous coverage [0, 180].
        # Candidate 4 ends at 20.1 s (eligible), candidate 5 ends at 60.0 s (eligible),
        # candidate 6 ends at 60.1 s (ineligible: 60.1 + 120 > 180).
        with tempfile.TemporaryDirectory() as tmp:
            _write_encounter(
                Path(tmp),
                datetime(2022, 7, 16, 12, 0, 0),
                {
                    0: [
                        (1.0, 1.5),
                        (5.0, 5.5),
                        (10.0, 10.5),
                        (19.5, 20.1),  # 2 further onsets in (20.1, 140.1] -> y=1
                        (59.5, 60.0),  # 1 further onset in (60.0, 180.0] -> y=1
                    ],
                    60: [(0.05, 0.1)],  # offset=60.1 -> window ends 180.1 > 180 (ineligible)
                    120: [],
                },
            )
            rows, nenc, nfiles = h61.load(tmp)
            self.assertEqual((nenc, nfiles), (1, 3))
            self.assertEqual([round(r["offset"], 2) for r in rows], [20.1, 60.0])
            self.assertEqual([r["future"] for r in rows], [2, 1])
            self.assertEqual([r["y"] for r in rows], [1, 1])

    def test_gap_after_window_and_second_continuous_span(self):
        # Files at 0, 60, 120, 240, 300, 360 -> spans [0, 180] and [240, 420].
        # - First span: offset 20.1 and 60.0 are covered; offset 65.0 crosses [180, 240).
        # - Second span: offset 270.0 is covered (window (270, 390] <= 420);
        #   offset 305.0 exceeds 420.
        with tempfile.TemporaryDirectory() as tmp:
            _write_encounter(
                Path(tmp),
                datetime(2022, 7, 16, 12, 0, 0),
                {
                    0: [
                        (1.0, 1.5),
                        (5.0, 5.5),
                        (10.0, 10.5),
                        (19.5, 20.1),
                        (59.5, 60.0),
                    ],
                    60: [(4.5, 5.0)],  # offset 65.0 -> crosses gap [180, 240)
                    120: [(1.0, 1.5), (2.0, 2.5)],  # >=3 future onsets for 20.1 -> y=0
                    240: [
                        (1.0, 1.5),
                        (5.0, 5.5),
                        (10.0, 10.5),
                        (29.5, 30.0),  # offset 270.0 -> covered in [240, 420]
                    ],
                    300: [(4.5, 5.0)],  # offset 305.0 -> window ends 425 > 420
                    360: [],
                },
            )
            rows, nenc, nfiles = h61.load(tmp)
            self.assertEqual((nenc, nfiles), (1, 6))
            self.assertEqual([round(r["offset"], 2) for r in rows], [20.1, 60.0, 270.0])
            self.assertEqual([r["y"] for r in rows], [0, 0, 1])

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(h61.load(tmp), ([], 0, 0))


if __name__ == "__main__":
    unittest.main()
