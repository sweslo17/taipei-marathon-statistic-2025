"""Data-mining pass, part 3. python r6_mine3.py [gap|noofficial|source|bib|bibteam|goal|swaps|bigpack|markov|clubs2]"""
import sys, collections, json, bisect
from r4_lib import *
from scipy.stats import spearmanr
rng=np.random.default_rng(8); Y=(2025,2026); raw=lambda race,y:pl.read_parquet(ROOT/f"cache/{race}_{y}.parquet")
def gap():
    for race in ("half","full"):
        for y in Y:
            d=raw(race,y).filter(pl.col("official").is_not_null()); n=len(KM[race])-1; m=(d["official"]//60).to_numpy(); ns=(d["t0"].is_null()|(d["t0"]<=0)).to_numpy(); hi=200 if race=="half" else 0
            print(race,y,"finishers",len(d),"start reading null",d["t0"].null_count(),"start<=0",int((d["t0"]<=0).sum())); 
            if race=="half":
                print("  minute: finishers / without usable start"); print("  "," ".join(f"{k}:{int((m==k).sum())}/{int((ns&(m==k)).sum())}" for k in range(68,185,1) if (m==k).sum()))
                b=d.with_columns(ns=pl.Series(ns),b=pl.col("bib").cast(int,strict=False)//1000); print("  no start by bib thousand",{int(k[0]):round(float(v["ns"].mean()),2) for k,v in sorted(b.partition_by("b",as_dict=True).items())}); print("  by sex",[round(float(ns[(d['sex']==s).to_numpy()].mean()),3) for s in "MF"],"official median all runners",hms(d["official"].median()),"without start",hms(d["official"].to_numpy()[ns].mean()) if ns.any() else "")
def noofficial():
    for race in ("full","half"):
        n=len(KM[race])-1
        for y in Y:
            d=raw(race,y).filter(pl.col("official").is_null()&pl.col(f"t{n}").is_not_null()); t=d[f"t{n}"].to_numpy()/60; print(race,y,"finish mat but no official time",len(d),"gun minutes p0/10/50/90/100",np.percentile(t,[0,10,50,90,100]).round(1) if len(t) else "","on10ms",int(d["on10ms"].sum()),"mats",collections.Counter(d["n_mats"].to_list()).most_common(5),"start null",d["t0"].null_count()); o=raw(race,y)["official"].drop_nulls().to_numpy()/60; print("   last official",o.max().round(1),"officials in last 10 min of the limit",int((o>o.max()-10).sum()))
def source():
    p=[]
    for l in open(ROOT.parent/"data/2025_taipei_marathon.jsonl",encoding="utf-8"):
        r=json.loads(l); p.append(((r.get("raw_record") or {}).get("estimatePosition"),(r.get("raw_record") or {}).get("estimateComplete")))
    d=raw("full",2025).with_columns(pos=pl.Series([x[0] for x in p]),done=pl.Series([x[1] for x in p])); print(d.group_by("on10ms","pos").len().sort("len",descending=True).head(12)); print("on10ms official finish share",d.filter("on10ms")["official"].is_not_null().mean())
def T0(race,y):
    d=raw(race,y).filter(~pl.col("category").fill_null("").str.contains("輪椅|視障")).with_columns(b=pl.col("bib").cast(int,strict=False)); n=len(KM[race])-1
    if race=="full": d=d.filter(~pl.col("on10ms"))
    return d.with_columns(show=((pl.col("n_mats")>0)|(pl.col("t0")>0)).fill_null(False),cn=pl.col("country").replace({"TPE":"TW"})).sort("b"),n
def bib():
    """Are neighbours in bib number people who registered together? Compare lag 1 with lag 20-40 in the same block."""
    for race in ("full","half"):
        for y in Y:
            d,n=T0(race,y); b=d["b"].to_numpy(); ix={v:i for i,v in enumerate(b)}; sh=d["show"].to_numpy(); t0=d["t0"].to_numpy().astype(float); t=d[f"t{n}"].to_numpy().astype(float); sx=d["sex"].to_numpy(); c=d["cn"].to_numpy(); nm=d["name"].str.slice(0,1).to_numpy(); M=d.select([f"t{i}" for i in range(1,n+1)]).to_numpy().astype(float)
            def st(L):
                P=[(i,ix[v+l]) for l in L for v,i in ix.items() if v+l in ix and (v+l)//100==v//100 or (v+l in ix and l<5)]; i,j=np.array(P).T; both=sh[i]&sh[j]; none=~sh[i]&~sh[j]; ok=~np.isnan(t0[i])&~np.isnan(t0[j])&(t0[i]>0)&(t0[j]>0); f=ok&~np.isnan(t[i])&~np.isnan(t[j]); tog=np.nanmax(np.abs(M[i[f]]-M[j[f]]),axis=1)<=30; ns=1-sh.mean(); same=(sx[i]==sx[j])&(c[i]==c[j]); return {"pairs":len(i),"start within 10s %":round(100*float((np.abs(t0[i]-t0[j])[ok]<=10).mean()),1),"together all race %":round(100*float(tog.mean()),2),"both absent / chance":round(float(none.mean()/max(ns**2,1e-9)),2),"same family name %":round(100*float((nm[i]==nm[j]).mean()),1),"finish r":round(spearmanr((t-t0)[i[f]],(t-t0)[j[f]])[0],2)}
            for lab,L in (("lag1",[1]),("lag2",[2]),("lag3",[3]),("lag5",[5]),("lag10",[10]),("lag30-40",range(30,40))): print(race,y,lab,st(list(L)))
            x=d.filter("show"); print("   within 100-block spearman bib x chip",round(float(np.nanmean([spearmanr(g["b"],(g[f"t{n}"]-g["t0"]),nan_policy="omit")[0] for k,g in x.partition_by(pl.col("b")//100 if False else "b100",as_dict=True).items()] if "b100" in x.columns else [spearmanr(g["b"],(g[f"t{n}"]-g["t0"]),nan_policy="omit")[0] for g in x.with_columns(b100=pl.col("b")//100).partition_by("b100") if len(g)>40])),3))
def bibteam():
    R=[]
    for l in open(ROOT.parent/"data/2026_standard_marathon.jsonl",encoding="utf-8"):
        r=json.loads(l); 
        if str(r.get("bib","")).isdigit(): R.append((int(r["bib"]),str(r.get("team")).strip()))
    D=dict(R)
    for l in (1,2,3,5,10,50): p=[(D[b],D[b+l]) for b in D if b+l in D and D[b]!="None"]; print("Standard: lag",l,"same club given club %",round(100*np.mean([a==c for a,c in p]),1),len(p))
def goal():
    """Bunching just before round chip and gun times, against a smooth density. Placebo = every other minute."""
    for race,G,lo,hi in (("full",(180,210,240,270,300),165,325),("half",(90,100,105,110,120,130,140,150),80,175)):
        for nm in ("chip","gun"):
            tot=collections.defaultdict(list)
            for y in Y:
                if (race,y)==("half",2025): continue
                f=load(race,y,complete=False); x=(f["chip"] if nm=="chip" else f["official"]).drop_nulls().to_numpy()/60; e=np.arange(lo-10,hi+10); h=np.array([((x>=k)&(x<k+1)).sum() for k in e]).astype(float); 
                for g in range(lo,hi):
                    k=g-e[0]; s=[i for i in range(k-9,k+9) if i not in range(k-3,k+3)]; c=np.polyfit(np.array(s)-k,h[s],2); fit=np.polyval(c,np.arange(-3,3)); tot[g].append(((h[k-3:k].sum()-fit[:3].sum())/fit[:3].sum()*100,(h[k:k+3].sum()-fit[3:].sum())/fit[3:].sum()*100))
            v={g:np.mean([a-b for a,b in q]) for g,q in tot.items()}; pl_=np.array([v[g] for g in v if min(abs(g-k) for k in G)>3]); print(race,nm,{f"{g//60}:{g%60:02d}":(f"before {np.mean([q[0] for q in tot[g]]):+.0f}%","after",f"{np.mean([q[1] for q in tot[g]]):+.0f}%","placebo as big",round(float((pl_>=v[g]).mean()),3)) for g in G})
def swaps():
    def inv(T,a,b):
        o=np.argsort(T[:,a],kind="stable"); L=[];c=0
        for x in T[o,b]: k=bisect.bisect_right(L,x); c+=len(L)-k; L.insert(k,x)
        return c
    for race in ("full","half"):
        for y in Y:
            if (race,y)==("half",2025): continue
            n=len(KM[race])-1; T=load(race,y).select([f"t{i}" for i in range(n+1)]).to_numpy(); v=np.array([inv(T,i,i+1) for i in range(n)]); w=np.diff(KM[race]); print(race,y,"n",len(T),"total M",round(v.sum()/1e6,2),"per runner",round(2*v.sum()/len(T)),"share first 5K",round(v[0]/v.sum(),3),"per runner per km",np.round(2*v/len(T)/w,1))
            r=np.argsort(np.argsort(T,axis=0),axis=0); g=r[:,0]-r[:,-1]; print("   places gained p5..p95",np.percentile(g,[5,25,50,75,95]).astype(int),"gained >1000",round(float((g>1000).mean()),3))
def bigpack():
    f=load("half",2026); T=f.select([f"t{i}" for i in range(1,6)]).to_numpy(); n=len(T); o=np.argsort(T[:,0]); T=T[o]; f=f[o]; par=list(range(n))
    def fd(x):
        while par[x]!=x: x=par[x]
        return x
    for i in range(n):
        j=i+1
        while j<n and T[j,0]-T[i,0]<=10:
            if (np.abs(T[j]-T[i])<=10).all(): par[fd(i)]=fd(j)
            j+=1
    g=collections.defaultdict(list); [g[fd(i)].append(i) for i in range(n)]
    for v in sorted(g.values(),key=len)[-4:]:
        q=f[v]; b=np.sort(q["bib"].cast(int).to_numpy()); print("size",len(v),"start spread s",round(float(q["t0"].max()-q["t0"].min())),"spread at each mat",np.ptp(T[v],axis=0).round().tolist(),"F",int((q["sex"]=="F").sum()),"countries",q["country"].n_unique(),"bib gaps<=5",int((np.diff(b)<=5).sum()),"pace cv %",round(float(np.std(np.log(np.diff(T[v].mean(0))/np.diff(KM['half'][1:])))*100),1))
def markov():
    for y in Y:
        f=load("full",y); P=f.select([f"p{i}" for i in range(1,12)]).to_numpy(); r=P[:,5:11]/f["base"].to_numpy()[:,None]; S=np.digitize(r,[1.05,1.15,1.30]); L=["hold <5%","5-15%","15-30%",">30%"]; A=np.zeros((4,4)); B=np.zeros((4,4,4))
        for a in range(5): np.add.at(A,(S[:,a],S[:,a+1]),1)
        for a in range(4): np.add.at(B,(S[:,a],S[:,a+1],S[:,a+2]),1)
        print(y,"next state given state (25K on)"); [print("   ",L[i],np.round(A[i]/A[i].sum(),2),int(A[i].sum())) for i in range(4)]; print("   does the state before matter? P(hold next | now 5-15%, before)",{L[i]:(round(B[i,1,0]/max(B[i,1].sum(),1),2),int(B[i,1].sum())) for i in range(4)},"P(worse next | now 5-15%, before)",{L[i]:round(B[i,1,2:].sum()/max(B[i,1].sum(),1),2) for i in range(4)})
def clubs2():
    R=[]
    for l in open(ROOT.parent/"data/2026_standard_marathon.jsonl",encoding="utf-8"):
        r=json.loads(l); cp=(r.get("raw_record") or {}).get("cp") or {}; t=[float((cp.get(k) or {}).get("unixtime") or 0) for k in ("0","1","2","3")]
        if r.get("finish_status")=="FINISHED" and all(t) and t==sorted(t) and t[-1]-t[0]>7200 and str(r.get("team")).strip() not in ("None",""): R.append((str(r["team"]).strip(),np.log(t[-1]-t[0]),r.get("gender")=="女",t))
    g=collections.defaultdict(list); [g[r[0]].append(r) for r in R]
    def icc(u): N=sum(map(len,u)); m=np.concatenate(u).mean(); B=sum(len(x)*(x.mean()-m)**2 for x in u)/(len(u)-1); W=sum(((x-x.mean())**2).sum() for x in u)/(N-len(u)); n0=(N-sum(len(x)**2 for x in u)/N)/(len(u)-1); return round((B-W)/(B+(n0-1)*W),3),len(u),N
    sexm=[np.mean([r[1] for r in R if r[2]==s]) for s in (False,True)]
    for lab,lo,hi in (("size 2",2,2),("size 3-5",3,5),("size 6+",6,999)):
        u=[np.array([r[1]-sexm[r[2]] for r in v]) for v in g.values() if lo<=len(v)<=hi]; al=np.concatenate(u); s=np.cumsum([len(x) for x in u])[:-1]; nul=[icc(np.split(rng.permutation(al),s))[0] for _ in range(300)]; pr=[(a,b) for v in g.values() if lo<=len(v)<=hi for i,a in enumerate(v) for b in v[i+1:]]; print(lab,"ICC finish time",icc(u),"null 97.5",round(np.percentile(nul,97.5),3),"mates who stay within 60 s at every mat %",round(100*np.mean([max(abs(x-y) for x,y in zip(a[3],b[3]))<=60 for a,b in pr]),1),"pairs",len(pr),"median finish gap min",round(float(np.median([abs((a[3][-1]-a[3][0])-(b[3][-1]-b[3][0])) for a,b in pr]))/60,1))
globals()[sys.argv[1]]()
