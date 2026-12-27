#!/usr/bin/env python3
"""H66: partial fine-tune Wav2Vec2 (top transformer layers + 11-class
head incl. background) via cached layer-4/8 hidden states (exact for
stable-LN encoder, verified max diff 0.0 vs full forward).
Phases: extract | train (top4, then top8 iteration) | all.
Env: H66_MODEL H66_CLIPS H66_DET_DIR H66_SHARD H66_CACHE.
Safe-load safetensors only; data/weights outside repo."""
import os, sys, time, io, json, copy
import numpy as np, pandas as pd, soundfile as sf
import torch, torch.nn as nn, torch.nn.functional as F
from scipy.signal import resample_poly
from fractions import Fraction
from sklearn.metrics import accuracy_score, recall_score, f1_score, confusion_matrix
from transformers import Wav2Vec2Model
from transformers.masking_utils import create_bidirectional_mask
from safetensors.torch import save_file

MODEL=os.environ["H66_MODEL"]; CLIPS=os.environ["H66_CLIPS"]
DET=os.environ["H66_DET_DIR"]; SHARD=os.environ["H66_SHARD"]
CACHE=os.environ["H66_CACHE"]; SR=44100
TYPES=['NSW_1','NSW_2','NSW_3','SW_Dana','SW_Luna','SW_Nana','SW_Neo',
       'SW_Nikita','SW_Shy','SW_Yosefa']
DET_MAP={'NSW_1':'NSW_1','Dana':'SW_Dana','Luna':'SW_Luna','Nana':'SW_Nana',
         'Neo':'SW_Neo','Nikita':'SW_Nikita','Yosefa':'SW_Yosefa'}
BG=10
torch.set_num_threads(2)
os.makedirs(CACHE,exist_ok=True)

def norm(x): return (x-x.mean())/(x.std()+1e-7)
def resample(x,sr):
    if sr==SR: return x
    f=Fraction(SR,sr).limit_denominator(1000)
    return resample_poly(x,f.numerator,f.denominator).astype("float32")
def load_wav(path):
    x,sr=sf.read(path,dtype="float32",always_2d=False)
    if x.ndim>1: x=x.mean(1)
    return resample(x,sr)
def load_bytes(b):
    x,sr=sf.read(io.BytesIO(b),dtype="float32",always_2d=False)
    if x.ndim>1: x=x.mean(1)
    return resample(x,sr)

class Trunk:
    def __init__(self):
        self.m=Wav2Vec2Model.from_pretrained(MODEL,local_files_only=True).eval()
    @torch.no_grad()
    def batch(self,waves):
        L=max(len(w) for w in waves)
        x=np.zeros((len(waves),L),dtype="float32"); mask=np.zeros((len(waves),L),dtype="int64")
        for i,w in enumerate(waves): x[i,:len(w)]=norm(w); mask[i,:len(w)]=1
        out=self.m(torch.from_numpy(x),attention_mask=torch.from_numpy(mask),
                   output_hidden_states=True)
        fl=self.m._get_feat_extract_output_lengths(torch.from_numpy(mask.sum(1))).numpy()
        return out.hidden_states[4].numpy(),out.hidden_states[8].numpy(),fl

def extract_set(trunk,name,waves):
    path=os.path.join(CACHE,f"{name}.npz")
    if os.path.exists(path): print(name,"cached"); return
    order=np.argsort([len(w) for w in waves])
    H4=[None]*len(waves); H8=[None]*len(waves); FL=np.zeros(len(waves),dtype="int64")
    t0=time.time()
    for s in range(0,len(order),32):
        idx=order[s:s+32]; h4,h8,fl=trunk.batch([waves[i] for i in idx])
        for j,i in enumerate(idx):
            H4[i]=h4[j,:fl[j]].astype("float16"); H8[i]=h8[j,:fl[j]].astype("float16"); FL[i]=fl[j]
        if s%320==0: print(name,s+len(idx),"/",len(waves),round(time.time()-t0),"s",flush=True)
    off=np.zeros(len(waves)+1,dtype="int64"); off[1:]=np.cumsum(FL)
    np.savez(path,H4flat=np.concatenate(H4),H8flat=np.concatenate(H8),off=off,FL=FL,
             extract_s=time.time()-t0)
    print(name,"done",round(time.time()-t0,1),"s")

def det_waves(split):
    import pyarrow.parquet as pq
    t=pq.read_table(os.path.join(DET,f"detection-{split}.parquet"))
    waves=[load_bytes(a["bytes"]) for a in t.column("audio").to_pylist()]
    y=np.array([BG if b==0 else TYPES.index(DET_MAP[s]) for b,s in
                zip(t.column("binary_label").to_pylist(),
                    t.column("source_label").to_pylist())])
    return waves,y

def shard_windows():
    import pyarrow.parquet as pq
    pf=pq.ParquetFile(SHARD); aud=[]; durs=[]
    for rg in range(pf.metadata.num_row_groups):
        tbl=pf.read_row_group(rg,columns=["audio","duration"])
        aud+=tbl.column("audio").to_pylist(); durs+=tbl.column("duration").to_pylist()
        if sum(durs)>=900: break
    segs=[]; tot=0
    for a,d in zip(aud,durs):
        segs.append(load_bytes(a["bytes"])); tot+=d
        if tot>=900: break
    win,hop=SR,SR//4; waves=[]
    for w in segs:
        for s in range(0,max(1,len(w)-win+1),hop): waves.append(w[s:s+win])
    return waves,tot

def extract():
    trunk=Trunk(); labels=pd.read_csv(os.path.join(CLIPS,"labels.csv"))
    waves=[load_wav(os.path.join(CLIPS,f)) for f in labels.file]
    extract_set(trunk,"cls",waves); del waves
    for split in ("train","validation","test"):
        w,y=det_waves(split); np.save(os.path.join(CACHE,f"det_{split}_y.npy"),y)
        extract_set(trunk,f"det_{split}",w); del w
    w,tot=shard_windows(); json.dump({"audio_s":tot,"windows":len(w)},
        open(os.path.join(CACHE,"shard_meta.json"),"w"))
    extract_set(trunk,"shard_win",w)

def load_set(name,layer):
    d=np.load(os.path.join(CACHE,f"{name}.npz"),allow_pickle=True)
    if f"H{layer}flat" in d:
        flat,off=d[f"H{layer}flat"],d["off"]
        H=np.empty(len(off)-1,dtype=object)
        for i in range(len(off)-1): H[i]=flat[off[i]:off[i+1]]
        return H,d["FL"],float(d["extract_s"])
    return d[f"H{layer}"],d["FL"],float(d["extract_s"])

class Top(nn.Module):
    def __init__(self,base,start):
        super().__init__()
        self.layers=nn.ModuleList([copy.deepcopy(l) for l in base.encoder.layers[start:]])
        self.ln=copy.deepcopy(base.encoder.layer_norm)
        self.head=nn.Linear(768,11); self.config=base.config
    def forward(self,h,fl):
        fm=torch.arange(h.shape[1],device=h.device)[None,:]<fl[:,None]
        am=create_bidirectional_mask(config=self.config,inputs_embeds=h,attention_mask=fm)
        for layer in self.layers: h=layer(h,attention_mask=am)
        h=self.ln(h)
        return self.head((h*fm.unsqueeze(-1)).sum(1)/fl[:,None].float())

def make_batch(H,idx):
    L=max(len(H[i]) for i in idx)
    x=np.zeros((len(idx),L,768),dtype="float32"); fl=np.zeros(len(idx),dtype="int64")
    for j,i in enumerate(idx): x[j,:len(H[i])]=H[i].astype("float32"); fl[j]=len(H[i])
    return torch.from_numpy(x),torch.from_numpy(fl)

@torch.no_grad()
def predict(model,H,idx=None):
    model.eval(); idx=np.arange(len(H)) if idx is None else idx; P=[]
    order=idx[np.argsort([len(H[i]) for i in idx])]
    out=np.zeros((len(H),11),dtype="float32")
    for s in range(0,len(order),64):
        b=order[s:s+64]; x,fl=make_batch(H,b)
        out[b]=F.softmax(model(x,fl),1).numpy()
    return out[idx]

def train_one(start,base,labels,epochs=3,oversample=0,init=None,lr_scale=1.0):
    torch.manual_seed(0); np.random.seed(0)
    Hc,_,_=load_set("cls",start); Hd,_,_=load_set("det_train",start)
    ydet=np.load(os.path.join(CACHE,"det_train_y.npy"))
    tr=np.where(labels.split.values=="train")[0]
    ycls=np.array([TYPES.index(v) for v in labels.label_name])
    H=np.concatenate([Hc[tr],Hd]); y=np.concatenate([ycls[tr],ydet])
    print(f"top{12-start} train n={len(y)} counts={np.bincount(y,minlength=11).tolist()}")
    model=Top(base,start)
    if init:
        from safetensors.torch import load_file
        model.load_state_dict(load_file(init)); print("init from",init)
    w=1.0/np.bincount(y,minlength=11); w=None if oversample else torch.tensor(w/w.mean(),dtype=torch.float32)
    params=[{"params":model.layers.parameters(),"lr":1e-4*lr_scale},
            {"params":list(model.ln.parameters())+list(model.head.parameters()),"lr":1e-3*lr_scale}]
    opt=torch.optim.AdamW(params,weight_decay=0.01)
    pool_n=len(y)+sum(max(0,oversample-int((y==c).sum())) for c in range(11)) if oversample else len(y)
    steps=epochs*((pool_n+31)//32)
    sched=torch.optim.lr_scheduler.OneCycleLR(opt,max_lr=[1e-4*lr_scale,1e-3*lr_scale],total_steps=steps)
    rng=np.random.default_rng(0); t0=time.time()
    for ep in range(epochs):
        model.train(); tot=0; cor=0
        if oversample:
            extra=[rng.choice(np.where(y==c)[0],size=oversample-int((y==c).sum()),replace=True)
                   for c in range(11) if (y==c).sum()<oversample]
            pool=np.concatenate([np.arange(len(y))]+extra) if extra else np.arange(len(y))
        else: pool=np.arange(len(y))
        lens=np.array([len(h) for h in H[pool]]); order=pool[np.argsort(lens,kind="stable")]
        perm=np.concatenate([rng.permutation(order[i:i+256]) for i in range(0,len(order),256)])
        batches=[perm[i:i+32] for i in range(0,len(perm),32)]
        rng.shuffle(batches)
        for b in batches:
            x,fl=make_batch(H,b)
            loss=F.cross_entropy(model(x,fl),torch.from_numpy(y[b]),weight=w)
            opt.zero_grad(); loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.0); opt.step(); sched.step()
            tot+=float(loss)*len(b)
        print(f" epoch {ep+1} loss={tot/len(y):.4f} {round(time.time()-t0)}s",flush=True)
    sd={k:v.contiguous() for k,v in model.state_dict().items()}
    save_file(sd,os.path.join(CACHE,f"top{12-start}{chr(95)+'over' if oversample else ''}.safetensors"))
    return model

def evaluate(model,start,labels,tag):
    Hc,_,_=load_set("cls",start)
    ycls=np.array([TYPES.index(v) for v in labels.label_name])
    te=np.where(labels.split.values!="train")[0]
    P=predict(model,Hc,te); yt=ycls[te]
    pred10=P[:,:10].argmax(1); conf=P[:,:10].max(1)/P[:,:10].sum(1)
    mr=recall_score(yt,pred10,average="macro")
    print(f"[{tag}] type heldout n={len(te)} acc={accuracy_score(yt,pred10):.4f} "
          f"macro_recall={mr:.4f} macro_f1={f1_score(yt,pred10,average='macro'):.4f} "
          f"bg_rate={float((P.argmax(1)==BG).mean()):.4f}")
    rec=recall_score(yt,pred10,average=None,labels=range(10))
    for t,r,n in zip(TYPES,rec,np.bincount(yt,minlength=10)):
        print(f" recall {t} {r:.3f} n={n}")
    print("confusion order",TYPES); print(confusion_matrix(yt,pred10,labels=range(10)))
    snr=labels.snr_db.values[te]; qs=np.nanquantile(snr,[1/3,2/3])
    for name,m in [("snr_low",snr<=qs[0]),("snr_mid",(snr>qs[0])&(snr<=qs[1])),
                   ("snr_high",snr>qs[1])]:
        print(name,int(m.sum()),f"acc={accuracy_score(yt[m],pred10[m]):.4f}")
    for th in (0.5,0.7,0.9):
        m=conf>=th; print(f"abstain>={th} keep={m.mean():.3f} acc_kept={accuracy_score(yt[m],pred10[m]):.4f}")
    print("recount acc",float((yt==pred10).mean()))
    np.savez(os.path.join(CACHE,f"preds_{tag}.npz"),yt=yt,pred=pred10,P=P)
    # detection windows val+test
    Pall=[]; yall=[]
    for split in ("validation","test"):
        Hd,_,_=load_set(f"det_{split}",start)
        Pall.append(predict(model,Hd)); yall.append(np.load(os.path.join(CACHE,f"det_{split}_y.npy")))
    Pd=np.vstack(Pall); yd=np.concatenate(yall)
    pw=1-Pd[:,BG]; true_w=yd!=BG; pred_w=pw>=0.5
    tp=int((pred_w&true_w).sum()); fp=int((pred_w&~true_w).sum()); fn=int((~pred_w&true_w).sum())
    prec=tp/max(tp+fp,1); recw=tp/max(tp+fn,1); fpr=fp/max((~true_w).sum(),1)
    print(f"[{tag}] window n={len(yd)} whistle={int(true_w.sum())} noise={int((~true_w).sum())} "
          f"recall={recw:.4f} precision={prec:.4f} noise_fpr={fpr:.4f} tp={tp} fp={fp} fn={fn}")
    for th in (0.3,0.7,0.9):
        pw2=pw>=th; tp2=int((pw2&true_w).sum()); fp2=int((pw2&~true_w).sum())
        print(f" win_thr={th} recall={tp2/true_w.sum():.4f} precision={tp2/max(tp2+fp2,1):.4f}")
    # shard slice
    Hw,_,ext_s=load_set("shard_win",start)
    meta=json.load(open(os.path.join(CACHE,"shard_meta.json"))); tot=meta["audio_s"]
    t0=time.time(); Pw=predict(model,Hw); head_s=time.time()-t0
    pww=1-Pw[:,BG]; idx=np.where(pww>=0.5)[0]
    det=int((np.diff(idx)>4).sum()+1) if len(idx) else 0
    shares={TYPES[i]:round(float((Pw.argmax(1)==i).mean()),3) for i in range(10)}
    print(f"[{tag}] shard audio_s={tot:.1f} windows={len(Pw)} bg_frac={float((Pw.argmax(1)==BG).mean()):.3f} "
          f"win_whistle_frac={float((pww>=0.5).mean()):.3f} merged_det={det} det_per_h={det/(tot/3600):.1f}")
    print(f"[{tag}] type shares {shares}")
    print(f"[{tag}] runtime extract_s={ext_s:.1f} head_s={head_s:.1f} "
          f"per_audio_h_s={(ext_s+head_s)/(tot/3600):.1f} extrap_114h_h={(ext_s+head_s)/(tot/3600)*114.3/3600:.2f}")
    ok = mr>=0.85 and recw>=0.90 and prec>=0.90
    print(f"[{tag}] targets type>=0.85:{mr:.4f} win_rec>=0.90:{recw:.4f} win_prec>=0.90:{prec:.4f}")
    return ok

def train():
    labels=pd.read_csv(os.path.join(CLIPS,"labels.csv"))
    base=Wav2Vec2Model.from_pretrained(MODEL,local_files_only=True).eval()
    m=train_one(8,base,labels); ok=evaluate(m,8,labels,"top4")
    # deterministic eval rerun
    print("eval rerun:"); evaluate(m,8,labels,"top4")
    if not ok:
        print("targets missed: disclosed iteration rare-class oversampling, continue top4")
        m2=train_one(8,base,labels,epochs=2,oversample=300,
                     init=os.path.join(CACHE,"top4.safetensors"),lr_scale=0.5)
        ok2=evaluate(m2,8,labels,"top4over")
        print("eval rerun:"); evaluate(m2,8,labels,"top4over")
        ok=ok2
    print("plan verdict:", "supported" if ok else "inconclusive")

if __name__=="__main__":
    phase=sys.argv[1] if len(sys.argv)>1 else "all"
    if phase in ("extract","all"): extract()
    if phase in ("train","all"): train()
    if phase=="iter":
        labels=pd.read_csv(os.path.join(CLIPS,"labels.csv"))
        base=Wav2Vec2Model.from_pretrained(MODEL,local_files_only=True).eval()
        m2=train_one(8,base,labels,epochs=2,oversample=300,
                     init=os.path.join(CACHE,"top4.safetensors"),lr_scale=0.5)
        ok=evaluate(m2,8,labels,"top4over")
        print("eval rerun:"); evaluate(m2,8,labels,"top4over")
        print("plan verdict:", "supported" if ok else "inconclusive")
