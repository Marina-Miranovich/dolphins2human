import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_records  # noqa: E402


class Records(unittest.TestCase):
    def test_build_and_links(self):
        pages = build_records.build("https://github.com/kirylsol/dolphins2human")
        self.assertIn("## Open tracks", pages["LOG.md"])
        for sid in ("s01", "s02"):
            self.assertIn(f'<a id="{sid}"></a>', pages["SOURCES.md"])

    def test_unknown_source_rejected(self):
        with self.assertRaises(build_records.RecordError):
            build_records.source_links("S999", {"S01"})


if __name__ == "__main__":
    unittest.main()
