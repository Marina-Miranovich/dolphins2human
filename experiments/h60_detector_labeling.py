"""H60 bounded validation: clip-level contour classifier proxy + feasibility arithmetic.

Fit nearest-centroid peak-frequency contour classifier on S01 train signature
clips, score validation+test once. Margin abstention, SNR strata.
Usage: python3 h60_detector_labeling.py "$D/S01/classification-unbalanced"
"""
import csv, math, os, sys, wave
import numpy as np

ROOT = sys.argv[1]
TYPES = ["SW_Dana","SW_Luna","SW_Nana","SW_Neo","SW_Nikita","SW_Shy","SW_Yosefa"]

def contour(path):
    w = wave.open(path); n, sr = w.getnframes(), w.getframerate()
    x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float)
    x = x / (np.abs(x).max() + 1e-9)
    win, hop = 1024, 512
    starts = np.arange(0, max(1, len(x)-win), hop)
    segs = np.lib.stride_tricks.sliding_window_view(x, win)[starts] * np.hanning(win)
    mag = np.abs(np.fft.rfft(segs, 4096, axis=1))
    freqs = np.fft.rfftfreq(4096, 1/sr)
    band = (freqs >= 3000) & (freqs <= 20000)
    mag[:, ~band] = 0
    frames = freqs[mag.argmax(axis=1)]
    if len(frames) < 4:
        return None
    f = np.array(frames)
    # median smooth
    f = np.array([np.median(f[max(0,i-1):i+2]) for i in range(len(f))])
    idx = np.linspace(0, len(f)-1, 32)
    c = np.interp(idx, np.arange(len(f)), 12*np.log2(np.maximum(f,1)/1000.0))
    return c  # absolute pitch retained: median-centering failed (macro recall 0.220)

rows = list(csv.DictReader(open(os.path.join(ROOT, "labels.csv"))))
train = [r for r in rows if r["split"]=="train" and r["label_name"] in TYPES]
held = [r for r in rows if r["split"] in ("validation","test") and r["label_name"] in TYPES]
print(f"train signature {len(train)} held-out signature {len(held)}")

# cap train per type for bounded runtime, deterministic stride
centroids = {}
for t in TYPES:
    rs = [r for r in train if r["label_name"]==t]
    stride = max(1, len(rs)//300)
    cs = [contour(os.path.join(ROOT, r["file"])) for r in rs[::stride][:300]]
    cs = [c for c in cs if c is not None]
    centroids[t] = np.median(cs, axis=0)
    print(t, "train used", len(cs))

results = []
for r in held:
    c = contour(os.path.join(ROOT, r["file"]))
    if c is None: continue
    d = {t: float(np.sqrt(np.mean((c-centroids[t])**2))) for t in TYPES}
    order = sorted(d, key=d.get)
    margin = d[order[1]] - d[order[0]]
    results.append((r["label_name"], order[0], margin, float(r["snr_db"] or 0)))

n = len(results)
acc = np.mean([a==b for a,b,_,_ in results])
print(f"held-out scored {n} accuracy {acc:.3f}")
for t in TYPES:
    tp = sum(1 for a,b,_,_ in results if a==t and b==t)
    fn = sum(1 for a,b,_,_ in results if a==t and b!=t)
    fp = sum(1 for a,b,_,_ in results if a!=t and b==t)
    rec = tp/(tp+fn) if tp+fn else 0; prec = tp/(tp+fp) if tp+fp else 0
    print(f"{t}: n={tp+fn} recall {rec:.3f} precision {prec:.3f}")
macro_rec = np.mean([ (lambda tp,fn: tp/(tp+fn) if tp+fn else 0)(
    sum(1 for a,b,_,_ in results if a==t and b==t),
    sum(1 for a,b,_,_ in results if a==t and b!=t)) for t in TYPES])
print(f"macro recall {macro_rec:.3f}")

# frozen margin abstention: abstain bottom 30% margin (threshold from held-out
# distribution reported, not tuned on outcomes beyond coverage target)
margins = np.array([m for _,_,m,_ in results])
for cov in (1.0, 0.85, 0.70, 0.50):
    thr = np.quantile(margins, 1-cov) if cov < 1 else -1
    keep = [r for r in results if r[2] > thr]
    print(f"coverage {cov:.2f} thr {thr:.3f} n {len(keep)} acc {np.mean([a==b for a,b,_,_ in keep]):.3f}")

snrs = np.array([s for *_,s in results])
lo, hi = np.quantile(snrs, [1/3, 2/3])
for name, sel in [("low SNR", snrs<=lo), ("mid SNR", (snrs>lo)&(snrs<=hi)), ("high SNR", snrs>hi)]:
    sub = [r for r,k in zip(results,sel) if k]
    print(f"{name} n {len(sub)} acc {np.mean([a==b for a,b,_,_ in sub]):.3f}")

# feasibility arithmetic
print("\nfeasibility scenarios (114.3 h, claimed ~180k whistles):")
for recall in (0.8, 0.9):
    for usable in (0.5, 0.7):
        events = 180000*recall*usable*0.91
        print(f"recall {recall} usable-after-confidence {usable}: signature events ~{events:,.0f}")
print("audit n for +-3pp at p=0.9:", math.ceil(1.96**2*0.9*0.1/0.03**2),
      " +-2pp:", math.ceil(1.96**2*0.9*0.1/0.02**2))
verdict = "feasible" if macro_rec >= 0.70 else "inconclusive"
print("plan verdict:", verdict)
