"""Data-mining pass, part 2. python r6_mine2.py [half|noshow|flow|unique|clubs|groups|bunch|country|order|special]"""
import sys, collections, json
from r4_lib import *
from scipy.stats import spearmanr
rng=np.random.default_rng(7); Y=(2025,2026); q=sys.argv[1]
raw=lambda race,y:pl.read_parquet(ROOT/f"cache/{race}_{y}.parquet")
def wall_h(f): return (pl.max_horizontal("p4","p5")>1.15*pl.col("base"))
def half():
    H={y:load("half",y) for y in Y}
    for y,f in H.items():
        P=f.select([f"p{i}" for i in range(1,6)]).to_numpy(); r=P/P[:,1:3].mean(1,keepdims=True); print(y,"n",len(f),"F",round((f["sex"]=="F").mean(),3),"chip median",hms(f["chip"].median()),"median leg vs 5-15K",np.round(np.median(r,0),3),"last-1.1K faster",round(float((r[:,4]<1).mean()),3))
        s=np.log(P[:,3]/P[:,1]); print("  15-20K vs 5-10K: slower >10%",round(float((s>.095).mean()),3),"faster",round(float((s<0).mean()),3),"| M/F slower>10%",[round(float((s[(f['sex']==x).to_numpy()]>.095).mean()),3) for x in "MF"])
        c=f["chip"].to_numpy()/60; print("  by chip: slower>10%, neg split share",{f"{a}-{b}":(round(float((s[(c>=a)&(c<b)]>.095).mean()),2),round(float((s[(c>=a)&(c<b)]<0).mean()),2),int(((c>=a)&(c<b)).sum())) for a,b in ((60,90),(90,105),(105,120),(120,135),(135,150),(150,165),(165,200))})
        print("  start delay min p10/50/90",np.percentile(f["t0"]/60,[10,50,90]).round(1),"spearman start x chip",round(spearmanr(f["t0"],f["chip"])[0],2))
        w=f["t0"].to_numpy(); hh=np.histogram(w,bins=np.arange(0,1800,60))[0]; print("  starters per min",hh.tolist())
def noshow():
    for race in ("full","half"):
        for y in Y:
            d=raw(race,y).filter(~pl.col("category").fill_null("").str.contains("輪椅|視障"))
            if y==2025 and race=="full": print("full 2025 on10ms share",round(d["on10ms"].mean(),2))
            d=d.with_columns(show=pl.any_horizontal(*[pl.col(f"t{i}").is_not_null() for i in range(1,len(KM[race]))])|pl.col("official").is_not_null()|(pl.col("t0")>0).fill_null(False),b=pl.col("bib").cast(int,strict=False)); tw=pl.col("country").is_in(["TW","TPE"])
            g=lambda e:{str(k[0]):(round(v["show"].mean()*100,1),len(v)) for k,v in sorted(d.with_columns(z=e).partition_by("z",as_dict=True).items(),key=lambda t:str(t[0])) if len(v)>80}
            print(race,y,"registered in file",len(d),"no-show %",round(100*(1-d["show"].mean()),1),"| show rate by sex",g(pl.col("sex")),"| local",g(tw),"| age",g(pl.col("age")),"| country",g(pl.col("country"))); print("   by bib thousand",g(pl.col("b")//1000))
def flow():
    for race in ("full","half"):
        for y in Y:
            f=load(race,y,complete=False); n=len(KM[race])-1; o={}
            for i in range(0,n+1):
                t=f[f"t{i}"].drop_nulls().to_numpy(); h=np.bincount((t//60).astype(int)); o[KM[race][i]]=(int(h.max()),int(h.argmax()),round(float(np.percentile(t,90)-np.percentile(t,10))/60)) 
            print(race,y,"peak runners per min, minute of peak, spread p10-p90 min",o)
    for y in Y:
        T=load("full",y).select([f"t{i}" for i in range(12)]).to_numpy(); r=np.argsort(np.argsort(T,axis=0),axis=0); 
        def inv(a,b):
            o=np.argsort(T[:,a]); s=T[o,b]; import bisect; L=[];c=0
            for x in s: k=bisect.bisect_right(L,x); c+=len(L)-k; L.insert(k,x)
            return c
        print(y,"net overtakes per leg",[inv(i,i+1) for i in range(11)],"start->finish pairs swapped",round(inv(0,11)/(len(T)*(len(T)-1)/2),3),"rank spearman with finish by mat",[round(spearmanr(T[:,i]-T[:,0],T[:,11]-T[:,0])[0],3) for i in range(1,11)])
    # crowding: does the crowd at the start mat cost time? same pace-class via the later legs
    for race in ("full","half"):
        for y in Y:
            f=load(race,y); t=f["t0"].to_numpy(); h=collections.Counter((t//15).astype(int).tolist()); dens=np.array([h[int(x//15)]*4 for x in t]); v=np.log(f["p1"]/f["p2"]).to_numpy(); X=np.column_stack([z(dens),z(f["p2"].to_numpy()),z(f["p2"].to_numpy())**2,z(t)]); b,s=ols(X,100*v); print(race,y,"first 5K % slower per 1 SD of start crowd",round(b[0],2),"t",round(s[0],1),"| start time",round(b[3],2),round(s[3],1))
def unique():
    """How many public splits identify one runner? Aggregate counts only."""
    for race in ("full","half"):
        for y in Y:
            f=load(race,y); n=len(KM[race])-1; C=np.column_stack([f[f"t{i}"].to_numpy()-f["t0"].to_numpy() for i in range(1,n+1)]); hf=5
            def share(cols,unit):
                k=collections.Counter(map(tuple,np.floor(C[:,cols]/unit).astype(int).tolist())); return round(100*np.mean([k[tuple(x)]==1 for x in np.floor(C[:,cols]/unit).astype(int).tolist()]),1)
            fin=n-1; h=4 if race=="full" else 1; print(race,y,"unique % : finish to the second",share([fin],1),"| finish to the minute",share([fin],60),"| finish+one split, minute",share([fin,h],60),"| finish+2 splits, minute",share([fin,h,1 if race=='full' else 2],60),"| finish minute + sex + age",round(100*float(f.with_columns(m=(pl.col("chip")//60)).select(pl.struct("m","sex","category").is_unique()).to_series().mean()),1))
def clubs():
    R=[]
    for l in open(ROOT.parent/"data/2026_standard_marathon.jsonl",encoding="utf-8"):
        r=json.loads(l); cp=(r.get("raw_record") or {}).get("cp") or {}; g=lambda k:float((cp.get(k) or {}).get("unixtime") or 0) or None
        ks=[k for k in cp if k not in("-1",)]; t=[g(k) for k in sorted(ks,key=int)]; R.append(dict(team=str(r.get("team")).strip(),sex=r.get("gender"),age=(r.get("category") or "")[1:3],fin=r.get("finish_status")=="FINISHED",t=t,n=len(t)))
    print(collections.Counter(r["n"] for r in R)); ok=[r for r in R if r["fin"] and all(r["t"]) and r["t"]==sorted(r["t"]) and r["t"][-1]-r["t"][0]>7200]; chip=np.array([r["t"][-1]-r["t"][0] for r in ok]); club=np.array([r["team"] not in("None","","無","個人") for r in ok]); s=np.array([r["sex"]=="女" for r in ok]); a=np.array([int(r["age"]) if r["age"].isdigit() else 45 for r in ok])
    seg=np.array([np.diff(r["t"]) for r in ok]); print("n",len(ok),"club",club.sum(),"median chip club / none",hms(np.median(chip[club])),hms(np.median(chip[~club])),"by sex",[(hms(np.median(chip[club&(s==x)])),hms(np.median(chip[~club&(s==x)]))) for x in (False,True)])
    print("start seen: finish rate club/none",[round(np.mean([r["fin"] for r in R if (r["team"] not in("None","","無","個人"))==x and any(r["t"][1:])]),3) for x in (True,False)],"no-show",[round(np.mean([not any(r["t"]) for r in R if (r["team"] not in("None","","無","個人"))==x]),3) for x in (True,False)])
    fade=np.log(seg[:,-1]/seg[:,0]); X=np.column_stack([club,s,z(a),z(np.log(seg[:,0])),z(np.log(seg[:,0]))**2]); print("log chip on club,sex,age",[np.round(v,3) for v in ols(X[:,:3],np.log(chip))]); print("fade on club, same first segment",[np.round(v,3) for v in ols(X,fade)])
    def icc(v,g):
        u=collections.defaultdict(list); [u[k].append(x) for k,x in zip(g,v)]; u=[np.array(x) for x in u.values() if len(x)>1]; N=sum(map(len,u)); m=np.concatenate(u).mean(); B=sum(len(x)*(x.mean()-m)**2 for x in u)/(len(u)-1); W=sum(((x-x.mean())**2).sum() for x in u)/(N-len(u)); n0=(N-sum(len(x)**2 for x in u)/N)/(len(u)-1); return (B-W)/(B+(n0-1)*W),len(u),N
    g=np.array([r["team"] for r in ok])[club]
    for nm,v in (("log chip",np.log(chip)),("fade",fade),("start delay",np.array([r["t"][0] for r in ok]))):
        e=v-np.column_stack([np.ones(len(v)),X[:,1:3]])@np.linalg.lstsq(np.column_stack([np.ones(len(v)),X[:,1:3]]),v,rcond=None)[0]; r=icc(e[club],g); nul=[icc(e[club],rng.permutation(g))[0] for _ in range(200)]; print("club ICC",nm,round(r[0],3),"null 97.5%",round(np.percentile(nul,97.5),3),r[1:])
def groups():
    """People who cross every mat within 10 s: size of the groups, full and half."""
    for race,cols in (("full",range(1,12)),("half",range(1,6))):
        for y in Y:
            f=load(race,y); T=f.select([f"t{i}" for i in cols]).to_numpy(); o=np.argsort(T[:,0]); T=T[o]; n=len(T); par=list(range(n)); s=(f["sex"]=="F").to_numpy()[o]; pairs=[]
            def fd(x):
                while par[x]!=x: par[x]=par[par[x]]; x=par[x]
                return x
            for i in range(n):
                j=i+1
                while j<n and T[j,0]-T[i,0]<=10:
                    if (np.abs(T[j]-T[i])<=10).all(): par[fd(i)]=fd(j); pairs.append((i,j))
                    j+=1
            c=collections.Counter(collections.Counter(fd(i) for i in range(n)).values()); mix=np.mean([s[i]!=s[j] for i,j in pairs]); p=s.mean(); print(race,y,"n",n,"in a group %",round(100*(n-c[1])/n,1),"group sizes",dict(sorted(c.items())),"mixed-sex pairs",round(float(mix),2),"random",round(2*p*(1-p),2),"pairs",len(pairs))
def bunch():
    for race,G in (("full",(180,195,210,225,240,255,270,285,300,315,330)),("half",(80,85,90,95,100,105,110,115,120,125,130,135,140,150,160,170,180))):
        for y in Y:
            f=load(race,y,complete=False)
            for nm,c in (("chip",f["chip"]),("gun",f["official"])):
                x=(c.drop_nulls().to_numpy()/60); print(race,y,nm,"last 2 min before / first 2 min after, z",{g:(int(((x>=g-2)&(x<g)).sum()),int(((x>=g)&(x<g+2)).sum()),round(float((((x>=g-2)&(x<g)).sum()-((x>=g)&(x<g+2)).sum())/max((((x>=g-2)&(x<g+2)).sum()),1)**.5),1)) for g in G})
            s=(f["chip"].drop_nulls().to_numpy()%60).astype(int); print("   chip seconds in 5 s bins",np.bincount(s//5).tolist())
def country():
    for race in ("full","half"):
        n=len(KM[race])-1
        for y in Y:
            f=load(race,y).with_columns(c=pl.col("country").replace({"TPE":"TW"}),fd=((pl.col("chip")-(pl.col("t2")-pl.col("t0"))*KM[race][n]/10)/pl.col("chip")*100)); print(race,y,"n, F%, median chip, fade % vs 10K projection, median start min",{k[0]:(len(v),round(100*(v["sex"]=="F").mean()),hms(v["chip"].median()),round(v["fd"].median(),1),round(v["t0"].median()/60,1)) for k,v in sorted(f.partition_by("c",as_dict=True).items(),key=lambda t:-len(t[1])) if len(v)>=25})
def order():
    """What does the bib number know? Bib against start time, pace, sex, country."""
    for race in ("full","half"):
        for y in Y:
            f=load(race,y).with_columns(b=pl.col("bib").cast(int,strict=False)//1000); print(race,y,{int(k[0]):(len(v),hms(v["chip"].median()),"start",round(v["t0"].median()/60,1),"F",round(100*(v["sex"]=="F").mean()),"visitor",round(100*(~v["country"].is_in(["TW","TPE"])).mean())) for k,v in sorted(f.partition_by("b",as_dict=True).items()) if len(v)>=25})
def special():
    for race in ("full","half"):
        for y in Y:
            d=raw(race,y).filter(pl.col("category").str.contains("輪椅|視障")); print(race,y,"groups with special categories: n",len(d),"finish",int(d["official"].is_not_null().sum()))
    for race in ("full","half"):
        for y in Y:
            d=raw(race,y); f=d.filter(pl.col("official").is_not_null()); n=len(KM[race])-1; print(race,y,"finish at official but no mat",int(f[f"t{n}"].null_count()),"| mat finish without official",int((d[f"t{n}"].is_not_null()&d["official"].is_null()).sum()),"| no start",int(f["t0"].null_count()),"| two or more gun values",d["gun_unix"].value_counts().sort("count",descending=True).head(4).rows())
globals()[q]()
