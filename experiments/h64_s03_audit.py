#!/usr/bin/env python3
"""H64: audit ledgered S03 Dryad bounding-box data without downloading it.

Recomputes the associated paper's Table I counts (Sugarman et al.,
JASA 2025, doi:10.1121/10.0036942) and prints the access/license
findings checked 2026-12-26. Optionally inventories a local S03
download directory (outside the repo) if one is supplied: file
names/sizes only, no audio is read and no model/notebook is run.

Usage: python3 -I experiments/h64_s03_audit.py [S03_DOWNLOAD_DIR]
"""
import os
import sys

# Table I: site, train whistle, train overlap, train noise,
# test whistle, test overlap. Noise samples are synthetic negatives.
TABLE_I = [
    ("OF aquarium (Valencia)", 1832, 191, 3474, 208, 11),
    ("IMMS aquarium (Gulfport)", 1322, 67, 1491, 551, 48),
    ("DCLDE 2011 Palmyra", 1571, 143, 1539, 164, 52),
    ("SWFSC towed arrays", 1317, 567, 546, 398, 110),
]


def main() -> int:
    print("S03 Dryad audit (checked 2026-12-26, no download attempted)")
    print("record: doi:10.5061/dryad.z34tmpgq6, published 2025-08-01, "
          "4 files, 8.25 GB total. Public listing checked 2026-12-28: "
          "networks and results 5.09 GB, README 7.53 KB, "
          "testing 376.96 MB, training 2.79 GB.")
    print("access: browse/search open; download requires Dryad login "
          "since 2026-12-11 (Dryad news, bot-cost measure); API also "
          "needs account registration. No account created, no bypass.")
    print("license: CC0 1.0 for all Dryad datasets (Dryad reuse guide); "
          "original audit relied on policy for the license")
    print()
    tot = [0] * 5
    for site, tw, to, tn, ew, eo in TABLE_I:
        vals = [tw, to, tn, ew, eo]
        tot = [a + b for a, b in zip(tot, vals)]
        print(f"{site}: whistle {tw + ew}, overlap {to + eo}, "
              f"noise(train) {tn}, non-noise {tw + to + ew + eo}")
    tw, to, tn, ew, eo = tot
    whistle, overlap = tw + ew, to + eo
    print(f"TOTAL: whistle {whistle}, overlap {overlap}, "
          f"non-noise {whistle + overlap}, noise(train) {tn}")
    assert (whistle, overlap, tn) == (7363, 1189, 7050)
    print()
    print("labels: Raven bounding boxes (begin/end s, low/high Hz, "
          "harmonics included), classes Whistle/Overlap/Noise; "
          "bottlenose only; no signature type, caller, receiver or "
          "behaviour labels; overlaps annotated to be ignored, "
          "sampled from whistle periods, not exhaustive")
    print(f"eligible: detector train/val up to {whistle + overlap} "
          f"boxes + {tn} noise; any-onset timing upper bound "
          f"{whistle} isolated boxes if file timestamps survive "
          "(sampled, non-exhaustive: annotation rival remains); "
          "type/caller reply tests 0")
    if len(sys.argv) > 1:
        root = sys.argv[1]
        print(f"\nlocal inventory of {root}:")
        n = total = 0
        for dirpath, _dirs, files in os.walk(root):
            for name in sorted(files):
                path = os.path.join(dirpath, name)
                size = os.path.getsize(path)
                n += 1
                total += size
                print(f"  {os.path.relpath(path, root)} {size} bytes")
        print(f"  {n} files, {total} bytes")
    print("\nplan verdict: infeasible without login; useful after "
          "logged-in download for detector work only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
