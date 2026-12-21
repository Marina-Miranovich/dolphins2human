"""Download DCLDE 2011 whistle annotations (and optionally audio) for dolphins.

Standard library only. Files come from NOAA's public passive acoustic bucket
(SOURCES.md, S02). Each file is checked against the MD5 that the bucket
publishes, and a manifest with SHA-256 hashes is written next to the files so
that later results can name the exact inputs.

Keep the output directory outside this repository.

    python3 -I experiments/fetch_dclde.py --out "$HOME/dolphin-inputs/S02"
    python3 -I experiments/fetch_dclde.py --out "$HOME/dolphin-inputs/S02" --species common --audio

By default it fetches the 2011 annotations for bottlenose dolphins
(development and evaluation folders). Audio files are large (192 kHz wav).
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BUCKET = "noaa-passive-bioacoustic"
PREFIX = "dclde/2011/dclde_2011/"
LIST_URL = "https://storage.googleapis.com/storage/v1/b/{bucket}/o?{query}"
FILE_URL = "https://storage.googleapis.com/{bucket}/{name}"

# Folder names in the bucket that hold each species group.
SPECIES_FOLDERS = {
    "bottlenose": ("development/bottlenose/", "evaluation/tursiops_truncatus-palmyra/", "evaluation/tursiops_truncatus-socal/"),
    "common": ("development/common/", "evaluation/delphinus_capensis/", "evaluation/delphinus_delphis/"),
    "spinner": ("development/spinner/", "evaluation/stenellalongirostrislongirostris/"),
    "melon-headed": ("development/melon-headed/", "evaluation/peponocephala_electra/"),
    "spotted": ("evaluation/sfrontalis/",),
}


def list_objects(prefix: str) -> list[dict]:
    items: list[dict] = []
    token = None
    while True:
        q = {"prefix": prefix, "maxResults": "1000"}
        if token:
            q["pageToken"] = token
        url = LIST_URL.format(bucket=BUCKET, query=urllib.parse.urlencode(q))
        with urllib.request.urlopen(url, timeout=60) as resp:
            page = json.load(resp)
        items.extend(page.get("items", []))
        token = page.get("nextPageToken")
        if not token:
            return items


def wanted(name: str, species: list[str], annotations: str, audio: bool) -> bool:
    rel = name[len(PREFIX):]
    exts = (".ann", ".wav") if audio else (".ann",)
    if not rel.lower().endswith(exts):
        return False
    if annotations == "2025":
        if rel.endswith(".ann") and not rel.startswith("annotations2025/"):
            return False
        rel = rel.removeprefix("annotations2025/")
    elif rel.startswith("annotations2025/"):
        return False
    return any(rel.startswith(folder) for s in species for folder in SPECIES_FOLDERS[s])


def download(item: dict, out: Path) -> tuple[Path, str]:
    rel = item["name"][len(PREFIX):]
    dest = out / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    expected_md5 = base64.b64decode(item["md5Hash"]).hex() if "md5Hash" in item else None
    if not (dest.exists() and dest.stat().st_size == int(item["size"])):
        url = FILE_URL.format(bucket=BUCKET, name=urllib.parse.quote(item["name"]))
        tmp = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(url, timeout=300) as resp, tmp.open("wb") as f:
            while chunk := resp.read(1 << 20):
                f.write(chunk)
        tmp.replace(dest)
    md5 = hashlib.md5()
    sha = hashlib.sha256()
    with dest.open("rb") as f:
        while chunk := f.read(1 << 20):
            md5.update(chunk)
            sha.update(chunk)
    if expected_md5 and md5.hexdigest() != expected_md5:
        raise SystemExit(f"MD5 mismatch for {rel}; delete it and run again")
    return dest, sha.hexdigest()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, required=True, help="directory outside the repository")
    p.add_argument("--species", action="append", choices=sorted(SPECIES_FOLDERS), help="repeatable; default bottlenose")
    p.add_argument("--annotations", choices=("2011", "2025"), default="2011", help="original or revised annotation set")
    p.add_argument("--audio", action="store_true", help="also download the wav files (large)")
    p.add_argument("--dry-run", action="store_true", help="list what would be downloaded")
    a = p.parse_args(argv)
    species = a.species or ["bottlenose"]
    items = [it for it in list_objects(PREFIX) if wanted(it["name"], species, a.annotations, a.audio)]
    total = sum(int(it["size"]) for it in items)
    print(f"{len(items)} files, {total / 1e6:.1f} MB")
    if a.dry_run:
        for it in items:
            print(it["name"][len(PREFIX):])
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = a.out / f"manifest-{a.annotations}.csv"
    with manifest.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "bytes", "sha256", "bucket_generation"])
        for it in items:
            dest, sha = download(it, a.out)
            w.writerow([dest.relative_to(a.out).as_posix(), it["size"], sha, it.get("generation", "")])
            print(f"ok {dest.relative_to(a.out)}")
    print(f"manifest: {manifest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
