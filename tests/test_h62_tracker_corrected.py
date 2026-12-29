"""Synthetic regression tests for H62 tracker correction. No external data or network required."""
import importlib.util
from pathlib import Path
import sys
import unittest

HAS_DEPS = all(importlib.util.find_spec(pkg) for pkg in ("numpy", "pandas", "scipy"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import numpy as np
    import h59_tracker_corrected as h59
    import h62_tracker_corrected as h62


def _synthetic_white(n_frames, peaks_by_hz, floor_db=0.0):
    fb = np.linspace(3000.0, 22000.0, 381)
    tst = np.arange(n_frames, dtype=float) * 0.01
    sw = np.full((len(fb), n_frames), floor_db, dtype=float)
    for freq, db in peaks_by_hz.items():
        idx = int(np.argmin(np.abs(fb - freq)))
        if np.ndim(db) == 0:
            sw[idx, :] = float(db)
        else:
            sw[idx, :] = np.asarray(db, dtype=float)
    return fb, tst, sw


@unittest.skipUnless(HAS_DEPS, "H62 tests need numpy, pandas, and scipy")
class H62TrackerCorrected(unittest.TestCase):
    def test_harmonic_2x_recomputes_peak_strength_for_low_snr(self):
        # Six 12 kHz frames at 4 dB with 6 kHz peaks at 12 dB must retain
        # six corrected 6 kHz frames rather than discarding them on old sf0.
        white = _synthetic_white(6, {12000.0: 4.0, 6000.0: 12.0})
        tt = white[1].copy()
        hz = np.full(6, 12000.0)

        t_out, hz_out, stats = h62.corrected_frames(None, tt, hz, white=white)
        t_ref, hz_ref, stats_ref = h59.corrected_frames(None, tt, hz, white=white)

        self.assertEqual(len(t_out), 6)
        np.testing.assert_allclose(hz_out, np.full(6, 6000.0))
        self.assertEqual(stats["harm2x"], 6)
        self.assertEqual(stats["octave"], 6)
        self.assertEqual(stats["noise"], 0)
        self.assertEqual(stats["noise_octave"], 0)
        np.testing.assert_array_equal(t_out, t_ref)
        np.testing.assert_array_equal(hz_out, hz_ref)
        self.assertEqual(stats, stats_ref)

    def test_subharmonic_05x_recomputes_peak_strength_for_low_snr(self):
        white = _synthetic_white(6, {4000.0: 4.0, 8000.0: 12.0})
        tt = white[1].copy()
        hz = np.full(6, 4000.0)

        t_out, hz_out, stats = h62.corrected_frames(None, tt, hz, white=white)
        t_ref, hz_ref, stats_ref = h59.corrected_frames(None, tt, hz, white=white)

        self.assertEqual(len(t_out), 6)
        np.testing.assert_allclose(hz_out, np.full(6, 8000.0))
        self.assertEqual(stats["sub05x"], 6)
        self.assertEqual(stats["octave"], 6)
        self.assertEqual(stats["noise"], 0)
        np.testing.assert_array_equal(t_out, t_ref)
        np.testing.assert_array_equal(hz_out, hz_ref)
        self.assertEqual(stats, stats_ref)

    def test_lowband_check_uses_corrected_peak_strength(self):
        # Frame 0..2: 9 kHz (4 dB) -> 4.5 kHz (10 dB); >5.5 kHz peak at 11 dB
        # is < 10 + 3 dB, so must be retained (old sf0=4 dB falsely dropped it).
        # Frame 3..5: 9 kHz (4 dB) -> 4.5 kHz (8 dB); >5.5 kHz peak at 12 dB
        # is >= 8 + 3 dB, so must be dropped by lowband after octave fix.
        white = _synthetic_white(
            6,
            {
                9000.0: 4.0,
                4500.0: [10.0, 10.0, 10.0, 8.0, 8.0, 8.0],
                7500.0: [11.0, 11.0, 11.0, 12.0, 12.0, 12.0],
            },
        )
        tt = white[1].copy()
        hz = np.full(6, 9000.0)

        t_out, hz_out, stats = h62.corrected_frames(None, tt, hz, white=white)
        t_ref, hz_ref, stats_ref = h59.corrected_frames(None, tt, hz, white=white)

        np.testing.assert_allclose(t_out, tt[:3])
        np.testing.assert_allclose(hz_out, np.full(3, 4500.0))
        self.assertEqual(stats["harm2x"], 6)
        self.assertEqual(stats["noise"], 3)
        self.assertEqual(stats["noise_octave"], 3)
        np.testing.assert_array_equal(t_out, t_ref)
        np.testing.assert_array_equal(hz_out, hz_ref)
        self.assertEqual(stats, stats_ref)

    def test_parity_with_h59_including_shuffle(self):
        white = _synthetic_white(
            8,
            {
                6000.0: [12.0, 12.0, 12.0, 12.0, 2.0, 12.0, 12.0, 12.0],
                12000.0: [4.0, 4.0, 4.0, 12.0, 2.0, 4.0, 4.0, 4.0],
                16000.0: [2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 10.0, 2.0],
            },
        )
        tt = white[1].copy()
        hz = np.array([12000.0, 12000.0, 18000.0, 12000.0, 6000.0, 12000.0, 8000.0, 12000.0])

        for shuffle in (False, True):
            r1 = np.random.default_rng(h62.SEED)
            r2 = np.random.default_rng(h62.SEED)
            t_out, hz_out, stats = h62.corrected_frames(
                None, tt, hz, shuffle=shuffle, rng=r1, white=white
            )
            t_ref, hz_ref, stats_ref = h59.corrected_frames(
                None, tt, hz, shuffle=shuffle, rng=r2, white=white
            )
            np.testing.assert_array_equal(t_out, t_ref)
            np.testing.assert_array_equal(hz_out, hz_ref)
            self.assertEqual(stats, stats_ref)

    def test_raw_replication_safeguard(self):
        self.assertTrue(h62.raw_replication_ok(1786, 904, 0.0002, (-0.0328, 0.0301), recount_ok=True))
        self.assertFalse(h62.raw_replication_ok(1785, 904, 0.0002, (-0.0328, 0.0301), recount_ok=True))
        self.assertFalse(h62.raw_replication_ok(1786, 903, 0.0002, (-0.0328, 0.0301), recount_ok=True))
        self.assertFalse(h62.raw_replication_ok(1786, 904, 0.0020, (-0.0328, 0.0301), recount_ok=True))
        self.assertFalse(h62.raw_replication_ok(1786, 904, 0.0002, (-0.0328, 0.0301), recount_ok=False))


if __name__ == "__main__":
    unittest.main()
