"""T-70. Paired Shark Bay male pop timing check, Sørensen (2023), Table 5.8.1."""
import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import mean

from pypdf import PdfReader


PAGE_HASH = "ca0fc3ca2150f0b2f2f13f6a31d1d0ab533ae9abbb823fc229a99c4d96e089e8"


def read(path):
    # The portal can regenerate the cover and PDF metadata on download.
    with path.open("rb") as stream:
        page = PdfReader(stream).pages[171].extract_text()
    if sha256(" ".join(page.split()).encode()).hexdigest() != PAGE_HASH:
        raise ValueError("Expected S17 Appendix 5.8.1, PDF page 172 with pypdf 7.4.2")
    lines = page.split("distance (m)")[1].strip().splitlines()
    if len(lines) != 25 or lines[-1].strip() != "154":
        raise ValueError("Expected 24 stimulus rows on printed page 154")
    return lines[:-1]


def female_differences(lines):
    """Return one (number of focal IDs, T minus C metres) per female unit."""
    pairs = {}
    for line in lines:
        # Focal IDs have variable width. Read the ten fixed fields from the right.
        *focal, sex, condition, subject, caller, _, _, _, _, _, distance = line.split()
        if sex == "M":  # Includes mixed consort groups.
            continue
        if sex != "F" or not focal or condition not in ("T", "C"):
            raise ValueError("Unexpected trial labels")
        key = (tuple(focal), caller)
        previous, trials = pairs.setdefault(subject, (key, {}))
        if key != previous or condition in trials:
            raise ValueError("Unmatched focal or caller IDs, or duplicate condition")
        trials[condition] = int(distance)

    result = []
    for (focal, _), trials in pairs.values():
        if trials.keys() != {"T", "C"}:
            raise ValueError("Incomplete female pair")
        result.append((len(focal), trials["T"] - trials["C"]))
    return result


def sign_flips(deltas):
    """Two-sided comparison of absolute means via sums, retaining zero ties."""
    observed = abs(sum(deltas))
    extreme = 0
    for signs in product((-1, 1), repeat=len(deltas)):
        extreme += abs(sum(s * d for s, d in zip(signs, deltas))) >= observed
    return extreme, 2**len(deltas)


def report(label, deltas):
    # Negative signed approach differences mean more avoidance after synchrony.
    omitted = [mean(deltas[:i] + deltas[i+1:]) for i in range(len(deltas))]
    extreme, total = sign_flips(deltas)
    print(f"{label}: {len(deltas)} pairs, mean T-C {mean(deltas):+.2f} m")
    print(f"  negative {sum(d < 0 for d in deltas)}, positive {sum(d > 0 for d in deltas)}, "
          f"ties {deltas.count(0)}")
    print(f"  omit one pair: {min(omitted):+.2f} to {max(omitted):+.2f} m")
    print(f"  two-sided sign flips as extreme: {extreme}/{total}")


def main(path):
    lines = read(path)
    pairs = female_differences(lines)
    single = [d for n, d in pairs if n == 1]
    if len(pairs) != 5 or len(single) != 3:
        raise ValueError("Unexpected number of focal units")
    print(f"{len(lines)} trials, {len(lines)-2*len(pairs)} male-coded trials excluded")
    report("All female focal units", [d for _, d in pairs])
    report("Single focal females only", single)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("thesis_pdf", type=Path)
    main(parser.parse_args().thesis_pdf)
