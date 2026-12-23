"""H29. Stream pinned S01 validation shards into temporary H14 ridge maps."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h14_detector as h14

REV = "54c553f64910e23a8d4d65365d9bb87248b5ccf6"
BASE = f"https://huggingface.co/datasets/dolphinteam/OpenWhistle-Pretraining/resolve/{REV}/data/"


def convert(row):
    return h14.ridge_map(row["audio"]["bytes"])


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder) as tmp, ProcessPoolExecutor(4) as pool:
        for i in range(17):
            name = f"validation-{i:05d}-of-00017.parquet"
            target = folder / f"maps-{i:02d}.npz"
            if target.exists():
                continue
            path = folder / name
            if not path.exists():
                path = Path(tmp) / name
                subprocess.run(["curl", "-fsSL", "--retry", "4", "--max-time", "300",
                                BASE + name, "-o", str(path)], check=True)
            with path.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            source = pq.ParquetFile(path)
            maps = {}
            years = []
            for batch in source.iter_batches(12, columns=["audio", "year"]):
                rows = batch.to_pylist()
                for row, grid in zip(rows, pool.map(convert, rows), strict=True):
                    maps[str(len(years))] = grid
                    years.append(row["year"])
            source.close()
            np.savez(Path(tmp) / target.name, years=years, sha=digest, **maps)
            (Path(tmp) / target.name).replace(target)
            if path.parent == Path(tmp):
                path.unlink()
            print(name, digest, len(years), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    prepare(parser.parse_args().work)
