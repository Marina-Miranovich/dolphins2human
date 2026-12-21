"""Read whistle contours from DCLDE 2011 / silbido `.ann` annotation files.

Standard library only. This is an independent implementation of the binary
format described by the silbido project (Roch et al.) and its Python reader
silbidopy (see SOURCES.md, S09). It reads two layouts:

* headerless files: a sequence of contours, each a big-endian int32 node
  count N followed by N (time, frequency) float64 pairs;
* files that start with the magic string ``silbido!`` and a header whose
  bit mask says which per-node and per-contour fields are present.

Usage:
    python3 -I experiments/dclde_ann.py FILE.ann            # summary line
    python3 -I experiments/dclde_ann.py FILE.ann --csv out.csv  # one row per node
"""

from __future__ import annotations

import argparse
import csv
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

MAGIC = b"silbido!"

TIME = 1
FREQ = 1 << 1
SNR = 1 << 2
PHASE = 1 << 3
SCORE = 1 << 4
CONFIDENCE = 1 << 5
RIDGE = 1 << 6
TIMESTAMP = 1 << 7
USERCOMMENT = 1 << 8
SPECIES = 1 << 9
CALL = 1 << 10

# A whistle with more nodes than this is almost certainly a misread file.
MAX_NODES = 10_000_000


@dataclass
class Header:
    version: int = -1
    mask: int = TIME | FREQ
    user_version: int = -1
    comment: str = ""
    timestamp: str = ""


@dataclass
class Contour:
    times: list[float]
    freqs: list[float]
    species: str = ""
    call: str = ""
    graph_id: int = -1
    score: float = 0.0
    confidence: float = 0.0
    extra: dict[str, list[float]] = field(default_factory=dict)


class AnnFormatError(ValueError):
    pass


class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def remaining(self) -> int:
        return len(self.data) - self.pos

    def take(self, n: int) -> bytes:
        if n < 0 or self.pos + n > len(self.data):
            raise AnnFormatError(f"truncated file at byte {self.pos} (wanted {n} bytes)")
        chunk = self.data[self.pos : self.pos + n]
        self.pos += n
        return chunk

    def u16(self) -> int:
        return struct.unpack(">H", self.take(2))[0]

    def i32(self) -> int:
        return struct.unpack(">i", self.take(4))[0]

    def i64(self) -> int:
        return struct.unpack(">q", self.take(8))[0]

    def f64(self) -> float:
        return struct.unpack(">d", self.take(8))[0]

    def text(self) -> str:
        return self.take(self.u16()).decode("utf-8", errors="replace")


def _read_header(r: _Reader) -> Header:
    if r.data[: len(MAGIC)] != MAGIC:
        return Header()
    r.take(len(MAGIC))
    h = Header()
    h.version = r.u16()
    h.mask = r.u16()
    h.user_version = r.u16()
    header_size = r.i32()
    used = len(MAGIC) + 3 * 2 + 4
    if header_size - used > 0:
        if h.mask & (USERCOMMENT | TIMESTAMP):
            if h.mask & USERCOMMENT:
                h.comment = r.text()
            if h.mask & TIMESTAMP:
                h.timestamp = r.text()
        else:
            h.comment = r.text()
    return h


def read_ann(path: str | Path) -> tuple[Header, list[Contour]]:
    """Return the header and every contour in an annotation file."""
    r = _Reader(Path(path).read_bytes())
    h = _read_header(r)
    node_fields = [(TIME, "time"), (FREQ, "freq"), (SNR, "snr"), (PHASE, "phase"), (RIDGE, "ridge")]
    present = [(bit, name) for bit, name in node_fields if h.mask & bit]
    contours: list[Contour] = []
    while r.remaining() > 0:
        c = Contour(times=[], freqs=[])
        if h.mask & CONFIDENCE:
            c.confidence = r.f64()
        if h.mask & SCORE:
            c.score = r.f64()
        if h.mask & SPECIES:
            c.species = r.text()
        if h.mask & CALL:
            c.call = r.text()
        if h.version > 2:
            c.graph_id = r.i64()
        n = r.i32()
        if n < 0 or n > MAX_NODES:
            raise AnnFormatError(f"implausible node count {n} at byte {r.pos - 4}")
        for _ in range(n):
            for bit, name in present:
                value = r.f64()
                if name == "time":
                    c.times.append(value)
                elif name == "freq":
                    c.freqs.append(value)
                else:
                    c.extra.setdefault(name, []).append(value)
        contours.append(c)
    return h, contours


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ann", type=Path)
    p.add_argument("--csv", type=Path, help="write one row per contour node")
    a = p.parse_args(argv)
    h, contours = read_ann(a.ann)
    nodes = sum(len(c.times) for c in contours)
    print(f"{a.ann.name}: {len(contours)} contours, {nodes} nodes, format version {h.version}")
    if a.csv:
        with a.csv.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["contour", "time_s", "freq_hz"])
            for i, c in enumerate(contours):
                for t, fr in zip(c.times, c.freqs):
                    w.writerow([i, f"{t:.6f}", f"{fr:.2f}"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
