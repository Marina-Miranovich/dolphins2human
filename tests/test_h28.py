"""Small H28 controls. The repository's standard-library-only CI skips these."""
import importlib.util
from pathlib import Path
import sys
import unittest


HAS_DEPS = all(importlib.util.find_spec(pkg) for pkg in ("numpy", "scipy", "pandas"))
if HAS_DEPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import h28_whistle_order as model
    import numpy as np
    import pandas as pd


@unittest.skipUnless(HAS_DEPS, "H28 requires numpy, scipy, pandas")
class TestWhistleOrder(unittest.TestCase):
    names = ["Dana", "Luna", "Nana", "Neo", "Nikita", "Shy", "Yosefa"]

    @staticmethod
    def session(labels):
        t = np.arange(len(labels))
        return pd.DataFrame(dict(name="morning", split="test", day="2020-01-02",
                                 type=labels, onset=t, offset=t + .5, row=t))

    def test_no_bridge_and_reversal(self):
        frame = self.session(["Neo", "Dana", "Nikita", "Nana", "Yosefa", "Luna"])
        edges, _ = model.design(frame, self.names)
        reverse, _ = model.design(frame, self.names, reverse=True)
        pooled, _ = model.design(frame, self.names, pool=True)
        self.assertEqual(list(edges.edge), [(2, 3), (3, 4), (4, 5)])
        self.assertEqual(list(reverse.edge), list(reversed(edges.edge)))
        self.assertEqual(list(pooled.edge), [(2, 3), (4, 5)])
        self.assertEqual(reverse.iloc[0].a, "Luna")

    def test_only_completed_history(self):
        labels = np.array(["Neo"] * 5)
        x = model.features(["Neo", "Luna"], labels, np.array([1, 40, 90, 99, 101]), 100)
        np.testing.assert_allclose(x[0], [np.log(5), np.log(4), np.log(3), np.exp(-.5)])
        np.testing.assert_array_equal(x[1], np.zeros(4))

    def test_signal_and_day_exclusion(self):
        # Each edge in a separate session. A cycle and its reverse have
        # identical unordered pair counts. The held date also has train rows.
        rows = []
        for day, split, cycle in [("01", "train", "forward"), ("02", "train", "reverse"),
                                  ("02", "test", "forward")]:
            ring = ["Neo", "Luna", "Nikita", "Nana", "Yosefa"]
            if cycle == "reverse":
                ring.reverse()
            for a, b in zip(ring, ring[1:] + ring[:1]):
                frame = self.session([a, b])
                frame["name"] = day + split + a
                frame["row"] += 2 * len(rows)
                frame["day"], frame["split"] = day, split
                rows.append(frame)
        data = pd.concat(rows)
        edges, widths = model.design(data, self.names)
        reverse, _ = model.design(data, self.names, reverse=True)
        result = model.forecast(edges, widths, reverse)
        self.assertTrue((result.fit_n == 5).all())
        self.assertTrue((result[~result.reverse].order > 0).all())
        self.assertTrue((result[result.reverse].order < 0).all())


if __name__ == "__main__":
    unittest.main()
