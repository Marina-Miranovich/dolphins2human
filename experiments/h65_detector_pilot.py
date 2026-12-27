#!/usr/bin/env python3
"""H65 pilot: frozen Wav2Vec2 backbone + logistic head (train only),
held-out expert clips; sliding window on one pretraining shard slice.
Inputs outside repo via env: H65_MODEL, H65_CLIPS, H65_SHARD, H65_DET,
H65_CACHE. Safe-load safetensors only (transformers from_pretrained)."""
import os, time, json, hashlib
import numpy as np, pandas as pd, soundfile as sf
import torch
from scipy.signal import resample_poly
from fractions import Fraction
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, recall_score, f1_score, confusion_matrix
from transformers import Wav2Vec2Model

MODEL=os.environ["H65_MODEL"]; CLIPS=os.environ["H65_CLIPS"]
SHARD=os.environ["H65_SHARD"]; DET=os.environ.get("H65_DET","")
CACHE=os.environ["H65_CACHE"]; SR=44100
torch.set_num_threads(4); torch.manual_seed(0)

def load_wav(path):
    x,sr=sf.read(path,dtype="float32",always_2d=False)
    if x.ndim>1: x=x.mean(1)
    if sr!=SR:
        f=Fraction(SR,sr).limit_denominator(1000)
        x=resample_poly(x,f.numerator,f.denominator).astype("float32")
    return x

def norm(x):
    return (x-x.mean())/(x.std()+1e-7)

class Embed:
    def __init__(self):
        self.m=Wav2Vec2Model.from_pretrained(MODEL,local_files_only=True).eval()
    @torch.no_grad()
    def batch(self,waves):
        L=max(len(w) for w in waves)
        x=np.zeros((len(waves),L),dtype="float32"); mask=np.zeros((len(waves),L),dtype="int64")
        for i,w in enumerate(waves): x[i,:len(w)]=norm(w); mask[i,:len(w)]=1
        out=self.m(torch.from_numpy(x),attention_mask=torch.from_numpy(mask)).last_hidden_state
        # frame mask approx: stride 960
        fl=np.maximum(mask.sum(1)//960,1)
        emb=np.stack([out[i,:fl[i]].mean(0).numpy() for i in range(len(waves))])
        return emb

def clip_embeddings(emb,labels):
    cache=os.path.join(CACHE,"clip_emb.npz")
    if os.path.exists(cache):
        d=np.load(cache); return d["X"]
    waves=[load_wav(os.path.join(CLIPS,f)) for f in labels.file]
    order=np.argsort([len(w) for w in waves]); X=np.zeros((len(waves),768),dtype="float32")
    for s in range(0,len(order),64):
        idx=order[s:s+64]; X[idx]=emb.batch([waves[i] for i in idx]); print("clips",s+len(idx),flush=True)
    np.savez_compressed(cache,X=X); return X

def main():
    t0=time.time(); labels=pd.read_csv(os.path.join(CLIPS,"labels.csv"))
    print("labels",len(labels),labels.split.value_counts().to_dict())
    print("types",sorted(labels.label_name.unique()))
    emb=Embed(); X=clip_embeddings(emb,labels)
    types=sorted(labels.label_name.unique()); y=np.array([types.index(v) for v in labels.label_name])
    tr=labels.split.values=="train"; te=~tr
    clf=LogisticRegression(C=1.0,max_iter=1000,class_weight="balanced")
    clf.fit(X[tr],y[tr]); prob=clf.predict_proba(X[te]); pred=prob.argmax(1); conf=prob.max(1)
    yt=y[te]
    print(f"heldout n={te.sum()} acc={accuracy_score(yt,pred):.4f} macro_recall={recall_score(yt,pred,average='macro'):.4f} macro_f1={f1_score(yt,pred,average='macro'):.4f}")
    rec=recall_score(yt,pred,average=None,labels=range(len(types)))
    for t,r,n in zip(types,rec,np.bincount(yt,minlength=len(types))): print(f" recall {t} {r:.3f} n={n}")
    print("confusion rows=true cols=pred order",types); print(confusion_matrix(yt,pred,labels=range(len(types))))
    snr=labels.snr_db.values[te]; qs=np.nanquantile(snr,[1/3,2/3])
    for name,m in [("snr_low",snr<=qs[0]),("snr_mid",(snr>qs[0])&(snr<=qs[1])),("snr_high",snr>qs[1])]:
        print(name,int(m.sum()),f"acc={accuracy_score(yt[m],pred[m]):.4f}")
    for th in (0.5,0.7,0.9):
        m=conf>=th; print(f"abstain>={th} keep={m.mean():.3f} acc_kept={accuracy_score(yt[m],pred[m]):.4f}")
    # signature-only
    sig=np.array([t.startswith("SW_") for t in labels.label_name.values[te]])
    print(f"signature_only n={sig.sum()} acc={accuracy_score(yt[sig],pred[sig]):.4f}")
    np.savez(os.path.join(CACHE,"preds.npz"),yt=yt,pred=pred,conf=conf)
    # independent recount
    print("recount acc",float((yt==pred).mean()))
    # detection validation windows
    if DET and os.path.exists(DET):
        import pyarrow.parquet as pq
        t=pq.read_table(DET); print("detection_validation",t.num_rows,t.column_names)
        for c in t.column_names:
            if c!="audio":
                v=t.column(c).to_pylist(); print(" det",c,str(v[:3])[:200])
    # shard slice sliding window
    import pyarrow.parquet as pq
    pf=pq.ParquetFile(SHARD); print("shard rows",pf.metadata.num_rows)
    tbl=pf.read_row_group(0,columns=["start_time","end_time","duration","year","hydrophone"])
    print("shard rg0",tbl.num_rows,"years",pd.Series(tbl.column("year").to_pylist()).value_counts().to_dict(),
          "dur_h",sum(tbl.column("duration").to_pylist())/3600)
    aud=[]; durs=[]
    for rg in range(pf.metadata.num_row_groups):
        tbla=pf.read_row_group(rg,columns=["audio","duration"])
        aud+=tbla.column("audio").to_pylist(); durs+=tbla.column("duration").to_pylist()
        if sum(durs)>=900: break
    # bounded slice: first segments totalling >=900 s
    segs=[]; tot=0
    for a,d in zip(aud,durs):
        segs.append(a); tot+=d
        if tot>=900: break
    print("slice segments",len(segs),"audio_s",round(tot,1))
    import io
    waves=[]
    for a in segs:
        b=a["bytes"] if isinstance(a,dict) else a
        x,sr=sf.read(io.BytesIO(b),dtype="float32",always_2d=False)
        if x.ndim>1: x=x.mean(1)
        if sr!=SR:
            f=Fraction(SR,sr).limit_denominator(1000); x=resample_poly(x,f.numerator,f.denominator).astype("float32")
        waves.append(x)
    print("slice sr resampled to",SR,"samples",sum(len(w) for w in waves))
    win,hop=SR,SR//4; t1=time.time()
    wcache=os.path.join(CACHE,"win_emb.npz")
    if os.path.exists(wcache): WE=np.load(wcache)["X"]
    else:
        batch=[]; parts=[]
        def flush(batch):
            if batch: parts.append(emb.batch(batch))
        for w in waves:
            for s in range(0,max(1,len(w)-win+1),hop):
                batch.append(w[s:s+win])
                if len(batch)>=32: flush(batch); batch=[]
        flush(batch); WE=np.vstack(parts); np.savez_compressed(wcache,X=WE)
    P=clf.predict_proba(WE); elapsed=time.time()-t1
    confw=P.max(1); predw=P.argmax(1)
    print(f"windows={len(P)} infer_s={elapsed:.1f} audio_h={tot/3600:.3f} runtime_per_audio_h_s={elapsed/(tot/3600):.1f} extrap_114h_h={elapsed/(tot/3600)*114.3/3600:.2f}")
    for th in (0.5,0.7,0.9):
        m=confw>=th
        # merged detections approx: runs of kept windows separated >4 hops
        idx=np.where(m)[0]; det=int((np.diff(idx)>4).sum()+1) if len(idx) else 0
        print(f"win>={th} frac={m.mean():.3f} merged_det={det} det_per_h={det/(tot/3600):.1f}")
    print("window pred type shares",{types[i]:round(float((predw==i).mean()),3) for i in range(len(types))})
    print("conf quantiles",np.quantile(confw,[0,.25,.5,.75,.9,.99,1]).round(3).tolist())
    print("total_s",round(time.time()-t0,1))
    print("plan verdict:", "supported" if recall_score(yt,pred,average='macro')>=0.85 else "inconclusive")

if __name__=="__main__": main()
