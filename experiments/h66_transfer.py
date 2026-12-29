"""External H66 transfer check. See h66-transfer-plan.md for the frozen design."""
import argparse
import hashlib
import json
from pathlib import Path


def overlap(events):
    return [any(i != j and a < d and c < b
                for j, (c, d) in enumerate(events))
            for i, (a, b) in enumerate(events)]


def references(directory):
    groups = [[], [], []]
    for path in sorted(directory.glob("*-contours.json")):
        stem = path.name.removesuffix("-contours.json")
        points = json.loads(path.read_text()).values()
        events = sorted((max(0., min(p[0] for p in pts)),
                         min(60., max(p[0] for p in pts))) for pts in points if pts)
        if any(a >= b for a, b in events):
            raise ValueError(f"Invalid interval in {stem}")
        group = 2 if any(overlap(events)) else int(bool(events))
        groups[group].append((stem, events))
    if list(map(len, groups)) != [124, 43, 108]:
        raise ValueError("Expected all 275 S21 icListen annotation files")
    def key(pair):
        return hashlib.sha256(pair[0].encode()).digest()
    return dict(pair for group, n in zip(groups, [45, 35, 45])
                for pair in sorted(group, key=key)[:n])


def merged(positive):
    runs = []
    for i, hit in enumerate(positive):
        if hit:
            start = i / 4
            if runs and start <= runs[-1][1]:
                runs[-1] = (runs[-1][0], start + 1)
            else:
                runs.append((start, start + 1))
    return runs


def match(events, predictions):
    """Each extra match outweighs all possible onset error in a minute."""
    if not events or not predictions:
        return []

    from scipy.optimize import linear_sum_assignment

    penalty = 61 * (1 + min(len(events), len(predictions)))
    costs = [[abs(a - c) if a < d and b > c else penalty
              for c, d in predictions] for a, b in events]
    return [(int(i), int(j)) for i, j in zip(*linear_sum_assignment(costs))
            if costs[i][j] < penalty]


def recount(events, positive):
    """Check cardinality independently with earliest-ending intervals first."""
    starts = [i for i, flag in enumerate(positive) if flag]
    groups = [i for i in range(1, len(starts)) if starts[i] - starts[i - 1] > 4]
    remaining = [(b, a) for a, b in events]
    count = 0
    if starts:
        for left, right in zip([0] + groups, groups + [len(starts)]):
            begin = starts[left] / 4
            end = starts[right - 1] / 4 + 1
            eligible = [(b, a) for b, a in remaining if b > begin and a < end]
            if eligible:
                remaining.remove(min(eligible))
            count += 1
    return count, len(events) - len(remaining)


def simultaneous(events):
    active, duration, last = 0, 0., 0.
    for t, delta in sorted(edge for a, b in events for edge in ((a, 1), (b, -1))):
        if active >= 2:
            duration += t - last
        active += delta
        last = t
    return duration


def measure(events, positive):
    ov = overlap(events)
    pred = merged(positive)
    matches = match(events, pred)
    if recount(events, positive) != (len(pred), len(matches)):
        raise ValueError("Event recount disagrees with primary matching")
    found = {i for i, _ in matches}
    return dict(ref=len(events), alerts=len(pred), matched=len(matches),
                overlap=sum(ov), overlap_found=sum(ov[i] for i in found),
                overlap_s=simultaneous(events), overlap_files=int(any(ov)),
                empty=int(not events), empty_alerts=len(pred) if not events else 0,
                windows=len(positive), active_windows=sum(map(int, positive)),
                long_alerts=sum(int(b - a >= 30) for a, b in pred),
                alert_seconds=sum(b - a for a, b in pred),
                error_s=sum(abs(events[i][0] - pred[j][0]) for i, j in matches),
                missed=[i for i in range(len(events)) if i not in found],
                assignments=matches, predictions=pred)


def summarize(rows):
    counts = {k: sum(r[k] for r in rows) for k, v in rows[0].items()
              if not isinstance(v, list)}
    def ratio(num, den):
        return num / den if den else None
    return dict(counts, files=len(rows), minutes=counts.get("audio_s", 0) / 60,
                recall=ratio(counts["matched"], counts["ref"]),
                precision=ratio(counts["matched"], counts["alerts"]),
                overlap_recall=ratio(counts["overlap_found"], counts["overlap"]),
                mae_ms=ratio(1000 * counts["error_s"], counts["matched"]))


def sample_count(stem):
    return 18605261 if stem == "SCW6070_20210709_113600" else 60 * 512000


def score(refs, outputs):
    import numpy as np
    details, quiet = {}, []
    for stem, events in sorted(refs.items()):
        with np.load(outputs / (stem + ".npz"), allow_pickle=False) as result:
            pw, rms = result["pw"], result["rms"]
        frames = sample_count(stem)
        duration = frames / 512000
        if any(b > duration for _, b in events):
            raise ValueError(f"Label outside audio for {stem}")
        if (pw.shape != (1 + (frames - 512000) // 128000,) or rms.shape != (frames // 512000,) or
                not np.isfinite(rms).all() or not ((pw >= 0) & (pw <= 1)).all()):
            raise ValueError(f"Invalid outputs for {stem}")
        positive = pw >= .5
        details[stem] = [measure(events, positive), measure(events, np.roll(positive, 120))]
        for row in details[stem]:
            row["audio_s"] = duration
        if not events:
            quiet.extend((float(x), stem, t, int(positive[t * 4]))
                         for t, x in enumerate(rms))
    def aggregate(keys):
        return [summarize([details[k][i] for k in sorted(keys)]) for i in range(2)]
    days = sorted({k.split("_")[1] for k in refs})
    daily = {d: aggregate([k for k in refs if k.split("_")[1] == d]) for d in days}
    leave = {d: aggregate([k for k in refs if k.split("_")[1] != d]) for d in days}
    quiet = sorted(quiet)[:1800]
    if len(refs) != 125 or len(quiet) != 1800 or sum(map(sample_count, refs)) < 7200 * 512000:
        raise ValueError("Incomplete validation")
    report = dict(overall=aggregate(refs), daily=daily, leave_day_out=leave,
                  quiet_positive=sum(x[-1] for x in quiet), quiet_seconds=len(quiet),
                  quiet_files=len({x[1] for x in quiet}), details=details)
    (outputs / "results.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items()
                      if k not in ("daily", "leave_day_out", "details")}, indent=2))


def detector(weights, device):
    import numpy as np
    import torch
    import os
    from h66_finetune_background import (
        BG, _build_top_class, load_backbone_safetensors, load_safetensors_state_dict, norm,
    )
    base = load_backbone_safetensors(os.environ["H66_MODEL"])
    top = _build_top_class()(base, 8)
    top.load_state_dict(load_safetensors_state_dict(weights))
    base.to(device)
    top.eval().to(device)

    @torch.inference_mode()
    def predict(samples):
        windows = np.lib.stride_tricks.sliding_window_view(samples, 44100)[::11025]
        probs = []
        for pos in range(0, len(windows), 32):
            x = torch.from_numpy(np.stack([norm(w) for w in windows[pos:pos + 32]])).to(device)
            h = base(x, attention_mask=torch.ones_like(x, dtype=torch.long),
                     output_hidden_states=True).hidden_states[8]
            lengths = torch.full((len(x),), h.shape[1], device=device)
            # H66 stores each intermediate sequence as float16 before the top layers.
            logits = top(h.half().float(), lengths)
            probs.extend((1 - logits.softmax(1)[:, BG]).cpu().numpy())
        return np.asarray(probs)
    return predict


def process(samples, predict, output):
    import numpy as np
    from scipy.signal import butter, sosfilt
    if samples.ndim != 1 or len(samples) < 44100 or not np.isfinite(samples).all():
        raise ValueError("Expected finite mono 44.1 kHz audio")
    band = butter(4, [3000, 20000], btype="bandpass", fs=44100, output="sos")
    filtered = sosfilt(band, samples)
    rms = np.sqrt(np.mean(filtered[:len(filtered) // 44100 * 44100].reshape(-1, 44100) ** 2, axis=1))
    np.savez(output, pw=predict(samples), rms=rms)


def main():
    import soundfile as sf
    from scipy.signal import resample_poly
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="S21 Single_hydrophone folder")
    parser.add_argument("weights", type=Path, help="H66 top4.safetensors")
    parser.add_argument("outputs", type=Path, help="new directory outside the repository")
    parser.add_argument("--device", choices=["cpu", "mps", "cuda"], default="cpu")
    args = parser.parse_args()
    refs = references(args.root / "Whistle_annotations")
    args.outputs.mkdir(exist_ok=False)
    predict = detector(args.weights, args.device)
    for stem in sorted(refs):
        samples, sr = sf.read(args.root / "Audio_data" / (stem + ".wav"), dtype="float32")
        if sr != 512000 or samples.shape != (sample_count(stem),):
            raise ValueError(f"Unexpected recording {stem}")
        process(resample_poly(samples, 441, 5120), predict, args.outputs / (stem + ".npz"))
    score(refs, args.outputs)


if __name__ == "__main__":
    main()
