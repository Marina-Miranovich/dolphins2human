"""H57 (T02): dyadic shared state vs stranger-session twin.

Plan: experiments/h57-dyad-shared-state-plan.md (committed before scoring).
    python3 -I experiments/h57_dyad_shared_state.py "$D/S01/classification-unbalanced"
S01 labels.csv only, revision 1026daf811, CC BY 4.0. Deterministic.
"""
from __future__ import annotations
import argparse, hashlib, math, re, sys, time
from pathlib import Path
import numpy as np, pandas as pd

SEED=20261226; SIG=["SW_Dana","SW_Luna","SW_Nana","SW_Neo","SW_Nikita","SW_Shy","SW_Yosefa"]
SHA="55fd5fe38b15d9573840b370601c6c4456a0ad0ffc32f6f5b14f70f628feaafa"
DAY_RE=re.compile(r"Exp_(\d{2})_([A-Za-z]{3})_(\d{4})_")
def day(s):
    m=DAY_RE.search(str(s)); return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else str(s)
def month(s):
    m=DAY_RE.search(str(s)); return f"{m.group(3)}-{m.group(2)}" if m else str(s)

def build(labels):
    sig=labels[labels.label_name.isin(SIG)].sort_values(["name","onset","offset","label_name"])
    all_by={s:np.sort(g.onset.to_numpy(float)) for s,g in labels.groupby("name")}
    rows=[]; sessions={}
    for session,g in sig.groupby("name",sort=True):
        g=g.reset_index(drop=True); on=g.onset.to_numpy(float); off=g.offset.to_numpy(float)
        ty=g.label_name.to_numpy(); rec=float(g.recording_duration.iloc[0])
        sessions[session]=(on,ty,rec)
        for i in range(len(g)):
            onset,offset,X=float(on[i]),float(off[i]),ty[i]
            if onset<600 or offset+10>rec: continue
            prior=(on>=onset-600)&(on<onset)
            counts={t:int(np.sum(prior&(ty==t))) for t in SIG if t!=X}
            mx=max(counts.values())
            if mx==0 or list(counts.values()).count(mx)>1: continue
            Y=max(counts,key=counts.get)
            seq=ty[prior&np.isin(ty,[X,Y])]
            alt=int(np.sum(seq[1:]!=seq[:-1])) if len(seq)>1 else 0
            mn=min(counts.values()); Z=sorted(t for t,c in counts.items() if c==mn)[0]
            def has(types,lo,hi,lo_inc=True):
                m=(on>lo if not lo_inc else on>=lo)&(on<=hi)&np.isin(ty,types)
                return int(np.any(m))
            overlap=any(not (off[j]<=onset or on[j]>=offset) for j in range(len(g)) if j!=i)
            rows.append(dict(split=g.split.iloc[i],session=session,day=day(session),month=month(session),
                X=X,Y=Y,Z=Z,onset=onset,offset=offset,duration=offset-onset,
                snr_db=float(g.snr_db.iloc[i]),progress=onset/rec,alt=alt,
                other60=int(np.sum((on>=onset-60)&(on<onset)&(ty!=X))),
                other600=int(np.sum(prior&(ty!=X))),yrate600=counts[Y],
                y=has([Y],offset+0.5,offset+2.0,False),
                y_pre=int(np.any((on>=onset-2.0)&(on<onset-0.5)&(ty==Y))),
                y_any=has([t for t in SIG if t!=X],offset+0.5,offset+2.0,False),
                y_same=has([X],offset+0.5,offset+2.0,False),
                y_z=has([Z],offset+0.5,offset+2.0,False),
                y_placebo=int(np.any((all_by[session]>offset+5)&(all_by[session]<=offset+10))),
                lat05=has([Y],offset,offset+0.5,False),lat10=has([Y],offset+0.5,offset+1.0,False),
                lat15=has([Y],offset+1.0,offset+1.5,False),lat20=has([Y],offset+1.5,offset+2.0,False),
                lat40=has([Y],offset+2.0,offset+4.0,False),clean=int(not overlap)))
    return pd.DataFrame(rows),sessions

def design(df,stats=None):
    num=["duration","snr_db","progress","other60","other600","yrate600"]
    X=df[num].to_numpy(float); X=np.where(np.isfinite(X),X,np.nan)
    if stats is None:
        med=np.nanmedian(X,axis=0); X=np.where(np.isfinite(X),X,med)
        mu,sd=X.mean(0),X.std(0); sd[sd==0]=1; stats=(med,mu,sd)
    med,mu,sd=stats; X=np.where(np.isfinite(X),X,med); X=(X-mu)/sd
    oh=[]
    for col in ["X","Y"]:
        for t in SIG: oh.append((df[col].to_numpy()==t).astype(float))
    return np.column_stack([np.ones(len(df)),X]+oh),stats

def fit_predict(train,df):
    A,stats=design(train); B,_=design(df,stats); y=train.y.to_numpy(float); w=np.zeros(A.shape[1])
    for _ in range(100):
        p=1/(1+np.exp(-A@w)); W=p*(1-p)+1e-9
        grad=A.T@(y-p)-1.0*np.r_[0,w[1:]]
        H=(A.T*W)@A+1.0*np.diag(np.r_[0,np.ones(len(w)-1)])
        step=np.linalg.solve(H,grad); w+=step
        if np.max(np.abs(step))<1e-10: break
    return 1/(1+np.exp(-B@w))

def rd(df,outcome="y",arm="arm"):
    """Residual RD within session x X strata with both arms, harmonic weights."""
    num=den=0.0; used=0
    for _,g in df.groupby(["session","X"]):
        a=g[g[arm]==1]; b=g[g[arm]==0]
        if len(a)==0 or len(b)==0: continue
        wt=len(a)*len(b)/(len(a)+len(b))
        num+=wt*((a[outcome]-a.p).mean()-(b[outcome]-b.p).mean()); den+=wt; used+=len(g)
    return (num/den if den else math.nan),used

def primary(df):
    return df[df.arm.isin([0,1])].copy()

def strata_parts(df,outcome="y"):
    parts=[]
    for _,g in df.groupby(["session","X"]):
        a=g[g.arm==1]; b=g[g.arm==0]
        if len(a)==0 or len(b)==0: continue
        wt=len(a)*len(b)/(len(a)+len(b))
        parts.append((g.session.iloc[0],g.day.iloc[0],wt,wt*((a[outcome]-a.p).mean()-(b[outcome]-b.p).mean())))
    return parts
def boot(df,cluster,reps=10000):
    rng=np.random.default_rng(SEED); parts=strata_parts(df)
    by={}
    for ses,day_,wt,num in parts: by.setdefault(ses if cluster=="session" else day_,[]).append((wt,num))
    keys=list(by); vals=[]
    for _ in range(reps):
        pick=rng.choice(keys,size=len(keys),replace=True); num=den=0.0
        for k in pick:
            for wt,n in by[k]: den+=wt; num+=n
        vals.append(num/den)
    return np.quantile(vals,[0.025,0.975])
def perm(df,reps=20000):
    rng=np.random.default_rng(SEED+1); obs,_=rd(df); cnt=0
    strata=[]
    for _,g in df.groupby(["session","X"]):
        if g.arm.nunique()!=2: continue
        r=(g.y-g.p).to_numpy(); n1=int((g.arm==1).sum()); n0=len(g)-n1
        wt=n1*n0/(n1+n0); strata.append((r,n1,n0,wt))
    den=sum(w for _,_,_,w in strata)
    for _ in range(reps):
        num=0.0
        for r,n1,n0,wt in strata:
            idx=rng.permutation(len(r)); num+=wt*(r[idx[:n1]].mean()-r[idx[n1:]].mean())
        if abs(num/den)>=abs(obs): cnt+=1
    return (cnt+1)/(reps+1)

def recount(labels,df):
    """Plain-loop recount of held-out primary rows: partner, alternations, outcome."""
    sig=labels[labels.label_name.isin(SIG)]
    by={s:g.sort_values("onset") for s,g in sig.groupby("name")}
    ok=0
    for _,r in df.iterrows():
        g=by[r.session]; prior=g[(g.onset>=r.onset-600)&(g.onset<r.onset)]
        counts={t:int((prior.label_name==t).sum()) for t in SIG if t!=r.X}
        Y=max(counts,key=counts.get); seq=prior[prior.label_name.isin([r.X,Y])].label_name.tolist()
        alt=sum(a!=b for a,b in zip(seq,seq[1:]))
        y=int(((g.onset>r.offset+0.5)&(g.onset<=r.offset+2.0)&(g.label_name==Y)).any())
        assert Y==r.Y and alt==r.alt and y==r.y,(r.session,r.onset)
        ok+=1
    return ok

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("root"); a=ap.parse_args(); t0=time.time()
    path=Path(a.root)/"labels.csv"
    sha=hashlib.sha256(path.read_bytes()).hexdigest(); assert sha==SHA,sha
    labels=pd.read_csv(path); df,sessions=build(labels)
    train=df[df.split=="train"].copy(); held=df[df.split.isin(["validation","test"])].copy()
    lo,hi=np.quantile(train.alt,[1/3,2/3]); lo,hi=float(lo),float(hi)
    for d in (train,held):
        d["arm"]=np.where(d.alt>=hi,1,np.where(d.alt<=lo,0,-1))
    held["p"]=fit_predict(train,held); train=train.copy(); train["p"]=fit_predict(train,train)
    prim=primary(held); est,used=rd(prim)
    # strata-restricted counts
    keep=[]
    for _,g in prim.groupby(["session","X"]):
        if g.arm.nunique()==2: keep.append(g)
    pstrat=pd.concat(keep) if keep else prim.iloc[0:0]
    ci_s=boot(pstrat,"session"); ci_d=boot(pstrat,"day"); pval=perm(pstrat)
    # stranger twin: same relative position in a different session (plan),
    # 20 draws per seed, 5 seeds to report seed variation
    by_month={}
    for s,(on,ty,rec) in sessions.items(): by_month.setdefault(month(s),[]).append(s)
    def stranger_median(seed):
        rng=np.random.default_rng(seed); draws=[]
        for draw in range(20):
            arms=[]
            for _,r in held.iterrows():
                cand=[s for s in by_month[r.month] if s!=r.session]
                if not cand: arms.append(-1); continue
                s=cand[rng.integers(len(cand))]; on,ty,rec=sessions[s]
                pos=r.progress*rec
                prior=(on>=pos-600)&(on<pos); seq=ty[prior&np.isin(ty,[r.X,r.Y])]
                alt=int(np.sum(seq[1:]!=seq[:-1])) if len(seq)>1 else 0
                arms.append(1 if alt>=hi else 0 if alt<=lo else -1)
            d=held.copy(); d["arm"]=arms; v,_=rd(primary(d)); draws.append(v)
        return float(np.median(draws)),np.array(draws)
    seed_meds=[]; stranger=None
    for k in range(5):
        med,draws=stranger_median(SEED+2+k); seed_meds.append(med)
        if k==0: stranger=draws
    s_med=seed_meds[0]
    probes={k:rd(pstrat,k)[0] for k in ["y_pre","y_any","y_same","y_z","y_placebo"]}
    dose={}
    for name,m in [("low",held.alt<=lo),("mid",(held.alt>lo)&(held.alt<hi)),("high",held.alt>=hi)]:
        g=held[m]; dose[name]=(len(g),int(g.y.sum()),float((g.y-g.p).mean()))
    lat={k:rd(pstrat,k)[0] for k in ["lat05","lat10","lat15","lat20","lat40"]}
    splits={}
    for sp in ["validation","test"]:
        d=primary(held[held.split==sp]); splits[sp]=rd(d)[0]
    loo_s=[rd(pstrat[pstrat.session!=s])[0] for s in pstrat.session.unique()]
    loo_d=[rd(pstrat[pstrat.day!=d])[0] for d in pstrat.day.unique()]
    loo_t=[rd(pstrat[(pstrat.X!=t)&(pstrat.Y!=t)])[0] for t in SIG]
    pairs=pstrat.groupby(["X","Y"]).size().sort_values(ascending=False)
    pair_ex=[rd(pstrat[~((pstrat.X==x)&(pstrat.Y==y))])[0] for x,y in pairs.head(3).index]
    clean=rd(pstrat[pstrat.clean==1])[0]
    nrec=recount(labels,pstrat)
    abstain=(pstrat.session.nunique()<30 or (pstrat.arm==1).sum()<100 or
             (pstrat.arm==0).sum()<100 or pstrat.y.sum()<20)
    probes_ok=all(v<est for v in probes.values())
    dose_mono=dose["low"][2]<=dose["mid"][2]<=dose["high"][2]
    if abstain: verdict="inconclusive"
    elif est>=0.03 and ci_s[0]>0 and est-s_med>=0.03 and probes_ok and dose_mono: verdict="supported"
    elif est<=0 and ci_s[1]<0.03: verdict="failed"
    else: verdict="inconclusive"
    print(f"H57 dyad shared state vs stranger twin")
    print(f"cuts lower<={lo:.0f} upper>={hi:.0f} train eligible {len(train)}")
    print(f"held-out eligible {len(held)} ({(held.arm==1).sum()} high, {(held.arm==-1).sum()} mid, {(held.arm==0).sum()} low, {held.y.sum()} outcomes, {held.session.nunique()} sessions/{held.day.nunique()} days)")
    print(f"primary strata {len(pstrat)} ({(pstrat.arm==1).sum()}/{(pstrat.arm==0).sum()}, {pstrat.y.sum()} outcomes, {pstrat.session.nunique()} sessions/{pstrat.day.nunique()} days) abstain={abstain}")
    print(f"pooled high {held[held.arm==1].y.sum()}/{(held.arm==1).sum()}={held[held.arm==1].y.mean():.4f} low {held[held.arm==0].y.sum()}/{(held.arm==0).sum()}={held[held.arm==0].y.mean():.4f}")
    print(f"adjusted RD {est:+.4f} session CI [{ci_s[0]:+.4f},{ci_s[1]:+.4f}] day CI [{ci_d[0]:+.4f},{ci_d[1]:+.4f}] permutation p={pval:.4f}")
    print(f"stranger twin (relative position) median RD {s_med:+.4f} draws [{stranger.min():+.4f},{stranger.max():+.4f}] real-minus-stranger {est-s_med:+.4f}")
    print("stranger seed variation real-minus-stranger "+" ".join(f"{est-m:+.4f}" for m in seed_meds)+f" (5 seeds x 20 draws, range [{est-max(seed_meds):+.4f},{est-min(seed_meds):+.4f}])")
    print("probes "+" ".join(f"{k} {v:+.4f}" for k,v in probes.items())+f" probes_below_primary={probes_ok}")
    print("dose "+" ".join(f"{k} n={v[0]} y={v[1]} resid={v[2]:+.4f}" for k,v in dose.items())+f" monotone={dose_mono}")
    print("latency "+" ".join(f"{k} {v:+.4f}" for k,v in lat.items()))
    print(f"splits validation {splits['validation']:+.4f} test {splits['test']:+.4f} clean-turn {clean:+.4f}")
    print(f"LOO session [{min(loo_s):+.4f},{max(loo_s):+.4f}] LOO day [{min(loo_d):+.4f},{max(loo_d):+.4f}] LOO type [{min(loo_t):+.4f},{max(loo_t):+.4f}] top-pair exclusions "+" ".join(f"{v:+.4f}" for v in pair_ex))
    print(f"recount PASS ({nrec} primary rows) runtime {time.time()-t0:.1f}s")
    print(f"plan verdict: {verdict}")
if __name__=="__main__": main()
