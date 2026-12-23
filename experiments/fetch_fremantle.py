"""Download S05 Fremantle Inner Harbour bottlenose dolphin whistle dataset from Figshare.

Standard library only. Files come from Figshare article 5011637
(DOI: 10.6084/m9.figshare.5011637.v1; Marley, Erbe & Salgado Kent 2017,
SOURCES.md S05): 336 single-whistle wav clips plus the companion metadata
spreadsheet (`Marley et al - Fremantle Dolphin Whistles.xlsx`).

Each file is checked against the MD5 that the Figshare API publishes, and a
deterministic manifest with SHA-256 hashes (`manifest-fremantle.csv`) is
written next to the files so later results can name the exact inputs.

Keep the output directory outside this repository.

    python3 -I experiments/fetch_fremantle.py --out "$HOME/dolphin-inputs/S05"
    python3 -I experiments/fetch_fremantle.py --out "$HOME/dolphin-inputs/S05" --dry-run
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ARTICLE_ID = 5011637
ARTICLE_URL = f"https://api.figshare.com/v2/articles/{ARTICLE_ID}"
USER_AGENT = "dolphins2human-fetch-fremantle/1.0"


def fetch_article() -> dict:
    req = urllib.request.Request(ARTICLE_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def download_one(item: dict, out: Path) -> tuple[str, int, str, int, str]:
    name = str(item["name"])
    size = int(item["size"])
    file_id = int(item["id"])
    expected_md5 = str(item.get("computed_md5") or "").lower()
    url = str(item["download_url"])

    # Guard against path traversal in remote filenames
    if Path(name).name != name or name in ("", ".", ".."):
        raise SystemExit(f"Unexpected remote filename: {name!r}")

    dest = out / name
    if not (dest.exists() and dest.stat().st_size == size):
        tmp = dest.with_suffix(dest.suffix + ".part")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=180) as resp, tmp.open("wb") as f:
            while chunk := resp.read(1 << 20):
                f.write(chunk)
        tmp.replace(dest)

    md5 = hashlib.md5()
    sha = hashlib.sha256()
    actual_bytes = 0
    with dest.open("rb") as f:
        while chunk := f.read(1 << 20):
            actual_bytes += len(chunk)
            md5.update(chunk)
            sha.update(chunk)

    got_md5 = md5.hexdigest().lower()
    if actual_bytes != size:
        raise SystemExit(f"Byte-size mismatch for {name}: got {actual_bytes}, expected {size}")
    if expected_md5 and got_md5 != expected_md5:
        raise SystemExit(f"MD5 mismatch for {name}: got {got_md5}, expected {expected_md5}")

    return name, actual_bytes, sha.hexdigest(), file_id, got_md5


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--out", type=Path, required=True, help="directory outside the repository")
    p.add_argument("--workers", type=int, default=6, help="parallel downloads (default 6)")
    p.add_argument("--dry-run", action="store_true", help="list files and total size without downloading")
    a = p.parse_args(argv)

    art = fetch_article()
    files = sorted(art.get("files", []), key=lambda x: str(x["name"]))
    total_bytes = sum(int(f["size"]) for f in files)
    print(
        f"Figshare article {art.get('id')} v{art.get('version')} "
        f"(DOI {art.get('doi')}): {len(files)} files, {total_bytes / 1e6:.2f} MB"
    )
    if a.dry_run:
        for f in files:
            print(f"{f['name']}\t{f['size']}\t{f.get('computed_md5', '')}")
        return 0

    a.out.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, int, str, int, str]] = []
    workers = max(1, min(16, int(a.workers)))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(download_one, item, a.out): str(item["name"]) for item in files}
        done = 0
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            done += 1
            if done % 50 == 0 or done == len(files):
                print(f"verified {done}/{len(files)} files")

    results.sort(key=lambda r: r[0])
    manifest = a.out / "manifest-fremantle.csv"
    with manifest.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "bytes", "sha256", "figshare_file_id", "md5"])
        for row in results:
            w.writerow(row)
    print(f"manifest: {manifest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
