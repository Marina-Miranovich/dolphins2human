"""H14 whistle-type detector: fixed contour templates, no neural network.

Every recording becomes a ridge map: STFT (23 ms window, 10 ms hop) on a
common 100 Hz grid from 4 to 20 kHz, in dB, minus the median of each frequency
bin and of each frame (removes steady noise and broadband clicks); a cell counts
from 3 dB (0) to 12 dB (1) if it lies within 2 dB of the local maximum over
+-400 Hz. Templates are ridge paths of labeled TRAINING clips, traced by
dynamic programming. A template's score at a start time is the mean ridge value
along its path (tolerance +-200 Hz) minus the mean 800 Hz above and below it, so broadband
pulses score near 0 and a full, clear match scores near 1. A match with a
break longer than MAX_GAP is rejected, since Dana's contour is unbroken.
"""
from __future__ import annotations

import io

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d

HOP, F = 0.010, np.arange(4000, 20000, 100.0)
MAX_GAP = 15  # frames
TYPES = ["SW_Neo", "SW_Dana", "SW_Luna", "SW_Nana", "SW_Nikita", "SW_Yosefa", "SW_Shy", "NSW_1"]


def ridge_map(raw: bytes) -> np.ndarray:
    """frequency x time, uint8 0..100."""
    x, sr = sf.read(io.BytesIO(raw), dtype="float32")
    if x.ndim > 1:
        x = x[:, 0]
    n, hop = int(round(0.0232 * sr)), int(round(HOP * sr))
    x = np.pad(x, n // 2)
    if len(x) < n + hop:
        return np.zeros((len(F), 1), np.uint8)
    f, _, z = signal.stft(x, sr, nperseg=n, noverlap=n - hop, boundary=None, padded=False)
    db = 20 * np.log10(np.abs(z) + 1e-9)
    j = np.searchsorted(f, F)
    w = ((F - f[j - 1]) / (f[j] - f[j - 1]))[:, None]
    s = db[j - 1] * (1 - w) + db[j] * w
    s = s - np.median(s, 1, keepdims=True)
    s = s - np.median(s, 0, keepdims=True)
    e = np.clip((s - 3) / 9, 0, 1) * (s >= maximum_filter1d(s, 9, axis=0) - 2)
    return np.round(100 * e).astype(np.uint8)


def trace(m: np.ndarray, jump: int = 4, cost: float = 6.0) -> tuple[np.ndarray, float]:
    """Best continuous path (bin per frame), trimmed to its clear part, and its mean ridge value."""
    nf, nt = m.shape
    acc, back = m[:, 0].astype(float), np.zeros((nt, nf), np.int16)
    for t in range(1, nt):
        cand = np.full((2 * jump + 1, nf), -1e9)
        for k, d in enumerate(range(-jump, jump + 1)):
            a, b = max(0, -d), min(nf, nf - d)
            cand[k, a:b] = acc[a + d:b + d] - cost * abs(d)
        k = cand.argmax(0)
        back[t] = np.arange(nf) + k - jump
        acc = cand[k, np.arange(nf)] + m[:, t]
    p = np.zeros(nt, int)
    p[-1] = acc.argmax()
    for t in range(nt - 1, 0, -1):
        p[t - 1] = back[t, p[t]]
    v = m[p, np.arange(nt)]
    on = np.flatnonzero(v >= 40)
    if len(on) < 15:
        return p[:0], 0.0
    p, v = p[on[0]:on[-1] + 1], v[on[0]:on[-1] + 1]
    return p, float(v.mean()) / 100


def prepare(m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ridge map with +-200 Hz tolerance, and its contrast to the cells 800 Hz above and below."""
    d = maximum_filter1d(m, 5, axis=0).astype(np.int16)
    off = np.zeros_like(d)
    off[:-8] += d[8:] // 2
    off[8:] += d[:-8] // 2
    return d, d - off


def score(c: np.ndarray, path: np.ndarray, step: int = 2) -> np.ndarray:
    """Mean contrast along the path for every start frame."""
    n = c.shape[1] - len(path) + 1
    if n < 1:
        return np.zeros(0, np.float32)
    acc = np.zeros(n, np.int16)  # at most 100 * 250 samples fits
    idx = range(0, len(path), step)
    for i in idx:
        acc += c[path[i], i:i + n]
    return acc / np.float32(100 * len(idx))


def longest_gap(d: np.ndarray, path: np.ndarray, i: int) -> int:
    """Longest run of frames in which the template placed at frame i meets no ridge."""
    hit = d[path, np.arange(i, i + len(path))] >= 30
    return int(np.diff(np.flatnonzero(np.r_[True, hit, True])).max()) - 1
