"""Quick probes of new directions. Aggregates only."""
import sys, contextlib, io
from common import *
from scipy import stats
F={y:load("full",y) for y in (2025,2026)}; p=sys.argv[1]
if p=="twins":
    from scipy.spatial import cKDTree
    for y,f in F.items():
        f=f.filter(pl.col("p2").is_not_null()); X=np.log(f.select("p1","p2","p3","p4").to_numpy()); c=f["chip"].to_numpy(); d,i=cKDTree(X).query(X,2); k=(abs(X-X[i[:,1]]).max(1)<.01); g=abs(c-c[i[:,1]])[k]/60; print(y,"twins: all four 5K legs within 1%, n",int(k.sum()),"finish gap median min",round(np.median(g),1),"p90",round(np.percentile(g,90),1),"gap>30min",round((g>30).mean(),3))
        for n,km,m in (("5K","t1",5),("10K","t2",10),("half","t5",21.0975),("30K","t8",30),("35K","t9",35),("40K","t10",40)):
            e=(f["chip"]-(f[km]-f["t0"])/m*42.195).to_numpy()/60; print("  projection at",n,"median error min",round(np.median(e),1),"too optimistic",round((e>0).mean(),3),">10 min late",round((e>10).mean(),3))
if p=="dnf":
    for y in F:
        a=load("full",y,finishers=False); T=a.select([f"t{i}" for i in range(12)]).to_numpy().astype(float); fin=a["fin"].to_numpy(); s=a["sex"].to_numpy(); b=(T[:,4]-T[:,1])/15
        r=(T[:,8]-T[:,6])/5/b; ok=~np.isnan(r)&(T[:,8]<14400); print(y,"reached 30K inside 4:00 gun: finish rate by slowdown at 25-30K",[(f"{l:.2f}-{h:.2f}",int(((r>=l)&(r<h)&ok).sum()),round(fin[(r>=l)&(r<h)&ok].mean(),3)) for l,h in ((.8,1.05),(1.05,1.15),(1.15,1.3),(1.3,1.5),(1.5,2.5))],{x:round(fin[(r>=1.3)&ok&(s==x)].mean(),3) for x in "MF"})
        last=np.array([np.max(np.where(~np.isnan(t))[0]) if (~np.isnan(t)).any() else -1 for t in T]); print("   DNF last mat",{KM["full"][i]:int(((last==i)&~fin).sum()) for i in range(12)}); r2=(T[:,4]-T[:,3])/5/((T[:,3]-T[:,1])/10); q=~fin&(last>=4)&(last<=7); print("   those who stopped at 20-27K: pace at 15-20K vs own 5-15K",round(np.nanmedian(r2[q]),3),"finishers",round(np.nanmedian(r2[fin]),3))
if p=="nine":
    with contextlib.redirect_stdout(io.StringIO()): import r2_standard as S
    d=S.d.to_numpy().astype(float); up,dn,same=int((d==10).sum()),int((d==-10).sum()),int((d==0).sum()); print("Standard full names: decade up",up,"same",same,"down (must be false)",dn,"-> age x9 share",round((up-dn)/(up-dn+same),3),"expected about 0.10; p",round(stats.binomtest(up-dn,up-dn+same,.1).pvalue,3))
    z=S.ok.with_columns(d=pl.col("age_s").cast(int)-pl.col("age").cast(int)).join(F[2025].select("bib","chip","wall","base"),on="bib",suffix="_c").filter(pl.col("age").is_in(["20","30","40","50"])); m=z.with_columns(r=pl.col("chip_c")-pl.col("chip_c").median().over("sex","age")); a,b=m.filter(pl.col("d")==10),m.filter(pl.col("d")==0); print("x9 runners",len(a),"median time vs own sex-decade s",a["r"].median(),"others",b["r"].median(),"p",stats.mannwhitneyu(a["r"],b["r"]).pvalue,"wall",a["wall"].mean(),b["wall"].mean())
if p=="bib":
    for race in ("full","half"):
        for y in (2025,2026):
            f=load(race,y) if race=="full" else pl.read_parquet(ROOT/f"cache/half_{y}.parquet").filter(pl.col("official").is_not_null()).with_columns(gun=pl.col("official").cast(float)); f=f.with_columns(n=pl.col("bib").str.extract(r"(\d+)$").cast(int),pre=pl.col("bib").str.extract(r"^(\D*)")).drop_nulls("n").sort("n"); n=f["n"].to_numpy(); g=f["gun"].to_numpy(); ix={v:i for i,v in enumerate(n)}; out={}
            for k in (1,2,3,10,30):
                q=[(i,ix[v+k]) for v,i in ix.items() if v+k in ix]; a=np.array(q); x=abs(g[a[:,0]]-g[a[:,1]]); out[k]=(len(a),round((x<=5).mean()*100,2),round((x<=60).mean()*100,1))
            print(race,y,"bib distance: pairs, % finish within 5 s, 60 s",out)
if p=="pack":
    for y,f in F.items():
        T=f.select([f"t{i}" for i in range(12)]).to_numpy(); P=f.select([f"p{i}" for i in range(1,12)]).to_numpy()
        for a,l in ((5,"half->25K elevated"),(8,"30->35K riverside")):
            X=np.column_stack([np.ones(len(P)),np.log(P[:,:a]),np.log(P[:,:a])**2,T[:,a]/1e4,(T[:,a]/1e4)**2,(T[:,a]/1e4)**3]); v=np.log(P[:,a]); r=v-X@np.linalg.lstsq(X,v,rcond=None)[0]; t=np.sort(T[:,a]); n=np.searchsorted(t,T[:,a]+3)-np.searchsorted(t,T[:,a]-3)-1; print(y,l,"others within 3 s -> next leg vs expected %",{k:(int(m.sum()),round(100*r[m].mean(),2),"+/-",round(196*r[m].std()/np.sqrt(m.sum()),2)) for k,m in (("0",n==0),("1-2",(n>0)&(n<3)),("3-5",(n>2)&(n<6)),("6+",n>5))})
if p=="half":
    for y in (2025,2026):
        for r in ("full","half"):
            a=pl.read_parquet(ROOT/f"cache/{r}_{y}.parquet"); s=a.filter(pl.col("n_mats")>0); print(y,r,"women share",round((s["sex"]=="F").mean(),3),"registered? rows",len(a),"no mats",len(a)-len(s))
    h=load("half",2026).with_columns(k=pl.col("p4")/pl.col("base")); print("half 2026 slow >15% at 15-20K by sex",h.group_by("sex").agg(pl.len(),(pl.col("k")>1.15).mean()).rows())
    h=h.with_columns(b=((pl.col("chip")/60-80)/20).floor()); print("by finish band",h.group_by("b").agg(pl.len(),(pl.col("k")>1.15).mean(),(pl.col("p1")/pl.col("base")).median()).sort("b").rows())
