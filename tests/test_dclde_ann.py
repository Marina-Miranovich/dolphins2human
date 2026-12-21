import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments"))

from contour_summary import inflections, resample  # noqa: E402
from dclde_ann import CALL, FREQ, SPECIES, TIME, USERCOMMENT, read_ann  # noqa: E402


def text(s: str) -> bytes:
    b = s.encode()
    return struct.pack(">H", len(b)) + b


class ReadAnn(unittest.TestCase):
    def write(self, data: bytes) -> Path:
        d = tempfile.mkdtemp()
        p = Path(d) / "x.ann"
        p.write_bytes(data)
        return p

    def test_headerless(self):
        data = b""
        for nodes in ([(0.0, 8000.0), (0.1, 9000.0)], [(1.0, 12000.0), (1.05, 11000.0), (1.1, 10000.0)]):
            data += struct.pack(">i", len(nodes))
            for t, f in nodes:
                data += struct.pack(">dd", t, f)
        h, cs = read_ann(self.write(data))
        self.assertEqual(h.version, -1)
        self.assertEqual([len(c.times) for c in cs], [2, 3])
        self.assertAlmostEqual(cs[1].freqs[2], 10000.0)

    def test_header_with_species_and_call(self):
        mask = TIME | FREQ | USERCOMMENT | SPECIES | CALL
        comment = text("test")
        header_size = 8 + 2 * 3 + 4 + len(comment)
        data = b"silbido!" + struct.pack(">HHHi", 4, mask, 1, header_size) + comment
        data += text("Tt") + text("signature") + struct.pack(">q", 7) + struct.pack(">i", 1) + struct.pack(">dd", 0.5, 7000.0)
        h, cs = read_ann(self.write(data))
        self.assertEqual((h.version, h.comment), (4, "test"))
        self.assertEqual((cs[0].species, cs[0].call, cs[0].graph_id), ("Tt", "signature", 7))
        self.assertEqual(cs[0].freqs, [7000.0])

    def test_truncated_file_fails_loudly(self):
        with self.assertRaises(ValueError):
            read_ann(self.write(struct.pack(">i", 3) + struct.pack(">dd", 0.0, 1.0)))


class Inflections(unittest.TestCase):
    def test_rise_fall_rise(self):
        series = [8000, 9000, 10000, 9000, 8000, 9000, 10000]
        self.assertEqual(inflections(series, 500), 2)

    def test_small_wiggles_ignored(self):
        self.assertEqual(inflections([8000, 8100, 8000, 8100, 8000], 500), 0)

    def test_resample_endpoints(self):
        out = resample([0.0, 0.1], [1000.0, 2000.0], 0.05)
        self.assertAlmostEqual(out[0], 1000.0)
        self.assertAlmostEqual(out[1], 1500.0)


if __name__ == "__main__":
    unittest.main()
