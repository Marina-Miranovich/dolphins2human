#!/usr/bin/env python3
"""H67 gold-gate preparation: frozen stratified sample, segment export,
detector proposals (separate), H60 gate scorer, synthetic validation.
Phases: sample | proposals | score GOLD_JSON PROPOSALS_JSON | synthetic
Env: H67_SHARDS (comma parquet paths) H67_DIR (output, outside repo)
     H67_MODEL H67_WEIGHTS (top4_over.safetensors) for proposals.
No annotation claims; no pseudo-label hypothesis scoring."""
import os, sys, io, json, hashlib, random, collections
import numpy as np

SEED = 67
TYPES = ['NSW_1','NSW_2','NSW_3','SW_Dana','SW_Luna','SW_Nana','SW_Neo',
         'SW_Nikita','SW_Shy','SW_Yosefa','unknown']
GATE = dict(recall=0.90, recall_overlap=0.80, precision=0.90,
            type_acc=0.85, onset_mae_s=0.050, low_snr_recall=0.70)

def load_segments(paths):
    import pyarrow.parquet as pq, soundfile as sf
    segs = []
    for p in paths:
        t = pq.read_table(p)
        shard = os.path.basename(p)
        for i, r in enumerate(t.to_pylist()):
            x, sr = sf.read(io.BytesIO(r['audio']['bytes']),
                            dtype='float32', always_2d=False)
            if x.ndim > 1: x = x.mean(1)
            # density proxy: RMS + spectral flux on 2048-FFT frames
            rms = float(np.sqrt(np.mean(x**2)) + 1e-12)
            fr = np.abs(np.fft.rfft(
                x[:len(x)//2048*2048].reshape(-1, 2048) *
                np.hanning(2048), axis=1))
            flux = float(np.mean(np.maximum(np.diff(fr, axis=0), 0)))
            segs.append(dict(shard=shard, row=i, year=int(r['year']),
                hydrophone=r['hydrophone'], duration=float(r['duration']),
                start_time=float(r['start_time']), sr=int(sr),
                rms=rms, flux=flux, proxy=float(np.log10(rms) +
                np.log10(flux + 1e-12)), _x=x))
    return segs

def sample():
    paths = os.environ['H67_SHARDS'].split(',')
    out = os.environ['H67_DIR']; os.makedirs(out + '/segments', exist_ok=True)
    segs = load_segments(paths)
    for s in segs:
        s['sha'] = hashlib.sha256(
            np.round(s['_x'][:48000], 4).tobytes()).hexdigest()[:12]
    qs = np.quantile([s['proxy'] for s in segs], [0.25, 0.75])
    for s in segs:
        s['stratum'] = ('quiet' if s['proxy'] <= qs[0] else
                        'overlap' if s['proxy'] >= qs[1] else 'mid')
        s['leakage_risk'] = s['year'] <= 2020
    rng = random.Random(SEED)
    pools = collections.defaultdict(list)
    for s in segs: pools[(s['stratum'], s['year'], s['hydrophone'])].append(s)
    for v in pools.values(): rng.shuffle(v)
    quotas = {'overlap': 32*60, 'quiet': 32*60, 'mid': 56*60}  # 2.0 h
    picked, reserve = [], []
    # round-robin across year x hydrophone within stratum for balance
    for stratum, quota in quotas.items():
        keys = sorted(k for k in pools if k[0] == stratum)
        got, idx = 0.0, collections.Counter()
        while got < quota:
            progressed = False
            for k in keys:
                if idx[k] < len(pools[k]) and got < quota:
                    s = pools[k][idx[k]]; idx[k] += 1
                    if s['leakage_risk'] and sum(
                            p['duration'] for p in picked
                            if p['leakage_risk']) > 0.15*132*60:
                        reserve.append(s); continue
                    picked.append(s); got += s['duration']; progressed = True
            if not progressed: break
        for k in keys: reserve.extend(pools[k][idx[k]:idx[k]+5])
    rng.shuffle(picked)  # annotation order blind to stratum
    import soundfile as sf
    from scipy.signal import resample_poly, spectrogram
    manifest = []
    for n, s in enumerate(picked):
        sid = f"gold-{n:03d}"
        x48 = resample_poly(s['_x'], 1, s['sr']//48000).astype('float32') \
            if s['sr'] % 48000 == 0 else s['_x']
        sf.write(f"{out}/segments/{sid}.wav", x48, 48000, subtype='PCM_16')
        f, tt, S = spectrogram(x48, 48000, nperseg=2048, noverlap=1536)
        keep = f <= 24000
        db = 10*np.log10(S[keep] + 1e-12)
        hi, wi = min(160, db.shape[0]), min(700, db.shape[1])
        db = db[:hi*(db.shape[0]//hi), :wi*(db.shape[1]//wi)] \
            .reshape(hi, -1, wi, db.shape[1]//wi).max(axis=(1, 3))
        lo, up = np.quantile(db, [0.05, 0.995])
        px = np.clip((db-lo)/(up-lo+1e-9)*255, 0, 255).astype('uint8')
        json.dump(dict(w=wi, h=hi, fmax=24000,
            px=px[::-1].ravel().tolist()),
            open(f"{out}/segments/{sid}.spec.json", 'w'))
        manifest.append(dict(id=sid, shard=s['shard'], row=s['row'],
            year=s['year'], hydrophone=s['hydrophone'],
            duration=round(s['duration'], 3), stratum_proxy=s['stratum'],
            leakage_risk=s['leakage_risk'], sha=s['sha'],
            wav=f"segments/{sid}.wav", spec=f"segments/{sid}.spec.json"))
    meta = dict(seed=SEED, shards=[os.path.basename(p) for p in paths],
        n_segments=len(manifest),
        total_s=round(sum(m['duration'] for m in manifest), 1),
        by_stratum={k: round(sum(m['duration'] for m in manifest
                    if m['stratum_proxy'] == k), 1) for k in quotas},
        by_year=dict(collections.Counter(m['year'] for m in manifest)),
        by_hydrophone=dict(collections.Counter(
            m['hydrophone'] for m in manifest)),
        leakage_s=round(sum(m['duration'] for m in manifest
                        if m['leakage_risk']), 1),
        reserve=[dict(shard=s['shard'], row=s['row'], year=s['year'],
                 hydrophone=s['hydrophone'], stratum_proxy=s['stratum'],
                 duration=round(s['duration'], 3)) for s in reserve[:60]],
        segments=manifest)
    json.dump(meta, open(out + '/manifest.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in meta.items()
                      if k not in ('segments', 'reserve')}, indent=1))

def proposals():
    """H66 top4_over detector, 1 s windows hop 0.25, thr 0.5, merged.
    Written separately; never shown in blind annotation mode."""
    import soundfile as sf, torch, torch.nn as nn
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from h66_finetune_background import Trunk, Top, TYPES as T10, BG
    out = os.environ['H67_DIR']
    man = json.load(open(out + '/manifest.json'))
    trunk = Trunk(); top = Top(trunk.m, 8)
    from safetensors.torch import load_file
    top.load_state_dict(load_file(os.environ['H67_WEIGHTS'])); top.eval()
    props = []
    for m in man['segments']:
        x, sr = sf.read(f"{out}/{m['wav']}", dtype='float32')
        from scipy.signal import resample_poly
        from fractions import Fraction
        f = Fraction(44100, sr).limit_denominator(1000)
        x = resample_poly(x, f.numerator, f.denominator).astype('float32')
        wins, starts = [], []
        for st in np.arange(0, max(len(x)/44100 - 1.0, 0.01), 0.25):
            wins.append(x[int(st*44100):int((st+1)*44100)]); starts.append(st)
        P = []
        for i in range(0, len(wins), 64):
            _, h8, fl = trunk.batch(wins[i:i+64])
            with torch.no_grad():
                P.append(torch.softmax(top(torch.from_numpy(h8.astype('float32')),
                             torch.from_numpy(fl)),1).numpy())
        P = np.concatenate(P); pw = 1 - P[:, BG]
        det = pw >= 0.5
        i = 0
        while i < len(det):
            if not det[i]: i += 1; continue
            j = i
            while j + 1 < len(det) and det[j+1]: j += 1
            k = i + int(np.argmax(pw[i:j+1]))
            props.append(dict(segment=m['id'], onset=round(float(starts[i]), 3),
                offset=round(float(starts[j] + 1.0), 3),
                type=T10[int(np.argmax(P[k, :10]))],
                confidence=round(float(pw[k]), 4),
                stratum_proxy=m['stratum_proxy']))
            i = j + 1
        print(m['id'], len(props), flush=True)
    json.dump(props, open(out + '/proposals.json', 'w'), indent=1)
    print('proposals', len(props), 'per hour',
          round(len(props) / (man['total_s']/3600), 1))

def score(gold, props):
    """H60 gate exactly. gold/props: list of dicts segment,onset,offset,
    type[,stratum,snr,uncertain]. Uncertain gold excluded, counted."""
    gold = [g for g in gold if not g.get('uncertain')]
    pairs = []
    for gi, g in enumerate(gold):
        for pi, p in enumerate(props):
            if g['segment'] == p['segment'] and \
               abs(g['onset'] - p['onset']) <= 0.25 and \
               min(g['offset'], p['offset']) > max(g['onset'], p['onset']):
                pairs.append((abs(g['onset'] - p['onset']), gi, pi))
    mg, mp = set(), set()
    for d, gi, pi in sorted(pairs):
        if gi not in mg and pi not in mp: mg.add(gi); mp.add(pi)
    def rec(idxs): return (sum(i in mg for i in idxs) / len(idxs)
                           if idxs else None)
    ov = [i for i, g in enumerate(gold) if g.get('stratum') == 'overlap']
    sig = [i for i in mg if gold[i]['type'].startswith('SW_')]
    # matched proposal per gold
    match = {}
    for d, gi, pi in sorted(pairs):
        if gi in mg and pi in mp and gi not in match and \
           pi not in match.values(): match[gi] = pi
    r = dict(n_gold=len(gold), n_props=len(props), n_matched=len(mg),
        recall=rec(range(len(gold))), recall_overlap=rec(ov),
        precision=(len(mp)/len(props) if props else None),
        type_acc=(float(np.mean([props[match[i]]['type'] == gold[i]['type']
                  for i in sig])) if sig else None),
        onset_mae_s=(float(np.mean([abs(gold[i]['onset'] -
                     props[match[i]]['onset']) for i in match]))
                     if match else None))
    snr = [g.get('snr') for g in gold]
    if all(s is not None for s in snr) and len(gold) >= 9:
        q = np.quantile(snr, [1/3, 2/3])
        r['snr_recall'] = [rec([i for i in range(len(gold))
            if (snr[i] <= q[0] if b == 0 else
                q[0] < snr[i] <= q[1] if b == 1 else snr[i] > q[1])])
            for b in range(3)]
    r['gate'] = dict(
        recall=r['recall'] is not None and r['recall'] >= GATE['recall'],
        recall_overlap=r['recall_overlap'] is not None and
            r['recall_overlap'] >= GATE['recall_overlap'],
        precision=r['precision'] is not None and
            r['precision'] >= GATE['precision'],
        type_acc=r['type_acc'] is not None and
            r['type_acc'] >= GATE['type_acc'],
        onset_mae=r['onset_mae_s'] is not None and
            r['onset_mae_s'] <= GATE['onset_mae_s'])
    r['gate']['pass'] = all(r['gate'].values())
    return r

def synthetic():
    rng = np.random.default_rng(67); gold, props = [], []
    for i in range(200):
        on = float(i * 3); typ = TYPES[i % 10]
        gold.append(dict(segment='s', onset=on, offset=on+0.8, type=typ,
            stratum='overlap' if i < 60 else 'mid', snr=float(i % 30)))
        if i % 20 != 0:  # 95% recall
            props.append(dict(segment='s', onset=on+0.03, offset=on+0.83,
                type=typ if i % 25 else 'SW_Neo', confidence=0.9))
    props += [dict(segment='s', onset=1000+i*3, offset=1000.8+i*3,
              type='SW_Neo', confidence=0.6) for i in range(5)]
    r = score(gold, props); print(json.dumps(r, indent=1, default=float))
    assert abs(r['recall'] - 0.95) < 1e-9 and r['gate']['pass']
    bad = score(gold, props[:50]); assert not bad['gate']['pass']
    print('synthetic PASS')

if __name__ == '__main__':
    phase = sys.argv[1]
    if phase == 'sample': sample()
    elif phase == 'proposals': proposals()
    elif phase == 'synthetic': synthetic()
    elif phase == 'score':
        print(json.dumps(score(json.load(open(sys.argv[2])),
              json.load(open(sys.argv[3]))), indent=1, default=float))
