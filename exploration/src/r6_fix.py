"""Rechecks after the 2025 half gap. python r6_fix.py [t0|bump|halfsex|pack|bib26|years|drift]"""
import sys, collections
from r5_lib import *
rng=np.random.default_rng(9); Y=(2025,2026); raw=lambda race,y:pl.read_parquet(ROOT/f"cache/{race}_{y}.parquet")
def H(y):
    """Half finishers by mats 5K on. No start reading is needed, so the fast runners of 2025 stay in."""
    d=raw("half",y).filter(pl.col("official").is_not_null()&(pl.col("n_mats")==5)&~pl.col("category").str.contains("輪椅|視障")); k=KM["half"]
    d=d.with_columns(*[((pl.col(f"t{i}")-pl.col(f"t{i-1}"))/(k[i]-k[i-1])).alias(f"p{i}") for i in range(2,6)]).filter(pl.all_horizontal(pl.col(f"p{i}")>140 for i in range(2,6)))
    return d.with_columns(base=(pl.col("t3")-pl.col("t1"))/10,rest=pl.col("t5")-pl.col("t3")).with_columns(slow=pl.max_horizontal("p4","p5")>1.15*pl.col("base"),proj=pl.col("base")*21.0975/60)
def t0():
    d=raw("half",2025).filter(pl.col("official").is_not_null()&(pl.col("t0")<=0)); print("values of start",d["t0"].value_counts().sort("count",descending=True).head(5).rows(),"net==gun share",round(float((d["net_site"]==d["official"]).mean()),3),"on10ms",round(float(d["on10ms"].mean()),3)); r=raw("half",2025).filter(pl.col("official").is_not_null()&(pl.col("t0")>0)); print("others on10ms",round(float(r["on10ms"].mean()),3)); print({y:len(H(y)) for y in Y})
def bump():
    D={y:(H(y)["proj"].to_numpy(),H(y)["slow"].to_numpy()*1.0) for y in Y}
    def b(g,ys):
        o=n=0
        for y in ys:
            q,w=D[y]; m=(q>=g)&(q<g+1.75); s=((q>=g-3.5)&(q<g-.25))|((q>=g+2)&(q<g+5.25)); o+=(w[m].mean()-w[s].mean())*m.sum(); n+=m.sum()
        return 100*o/n,int(n)
    G=(90,100,105,110,120,135,150)
    for ys in ((2025,),(2026,),Y):
        P=np.array([b(g,ys)[0] for g in np.arange(86,160,.5) if min(abs(g-k) for k in G)>2.5]); print(ys,{g:(round(b(g,ys)[0],1),"n",b(g,ys)[1],"placebo above",round(float((P>=b(g,ys)[0]).mean()),2)) for g in G},"placebo n",len(P))
def halfsex():
    for y in Y:
        f=H(y); a,b=f.filter(pl.col("sex")=="F"),f.filter(pl.col("sex")=="M"); 
        for lab,lo,hi in (("all",0,999),("<1:50",0,110),("1:50-2:10",110,130),("2:10-2:30",130,150),(">2:30",150,999)):
            A=a.filter(pl.col("proj").is_between(lo,hi)); i,j=twins(A,b,.01,("p2","p3")); r=A["rest"].to_numpy()[i]-b["rest"].to_numpy()[j]; w=A["slow"].to_numpy()[i]*1.0-b["slow"].to_numpy()[j]; s=[rng.integers(len(i),size=len(i)) for _ in range(400)]; print("half",y,lab,"n",len(i),"women minus men s after 15K",round(float(np.median(r))),"slow >15% F/M",round(100*A["slow"].to_numpy()[i].mean(),1),round(100*b["slow"].to_numpy()[j].mean(),1),"diff CI",np.percentile([100*w[x].mean() for x in s],[2.5,97.5]).round(1))
        f=load("full",y).with_columns(s2=((pl.col("t4")-pl.col("t3"))/5/((pl.col("t3")-pl.col("t1"))/10)>1.1)); a,b=f.filter(pl.col("sex")=="F"),f.filter(pl.col("sex")=="M"); i,j=twins(a,b,.01,("p2","p3")); print("FULL",y,"same 5-15K, slower >10% already at 15-20K F/M",round(100*a["s2"].to_numpy()[i].mean(),2),round(100*b["s2"].to_numpy()[j].mean(),2))
def pack():
    """Pairs within 10 s at every mat, against pairs that keep a constant 30-40 s gap (same width of window, no reason to be together)."""
    for race,n in (("full",11),("half",5)):
        for y in Y:
            f=load(race,y) if race=="full" else H(y); T=f.select([f"t{i}" for i in range(1,n+1)]).to_numpy(); T=T[np.argsort(T[:,0])]; near=far=0; N=len(T); G=[]
            for i in range(N):
                j=i+1
                while j<N and T[j,0]-T[i,0]<=50:
                    d=T[j]-T[i]
                    if (np.abs(d)<=10).all(): near+=1; G.append(T[i,-1]/60)
                    if (np.abs(d-40)<=10).all(): far+=1
                    j+=1
            # near window counts only j>i (d0 in 0..10); far has d0 in 30..50, twice as wide
            print(race,y,"pairs together",near,"expected by chance",round(far/2),"real share",round(1-far/2/near,2),"by finish (gun min)",np.histogram(G,bins=[60,105,120,135,150,165,180,210,240,270,300,360])[0].tolist())
def bib26():
    d=raw("full",2026).filter(~pl.col("category").str.contains("輪椅|視障")).with_columns(b=pl.col("bib").cast(int)); show=((d["n_mats"]>0)|(d["t0"]>0)).fill_null(False).to_numpy(); b=d["b"].to_numpy(); ix={v:i for i,v in enumerate(b)}; T=d.select([f"t{i}" for i in range(12)]).to_numpy().astype(float); print("whole-second source",round(float(d["on10ms"].mean()),2))
    for L in ([1],[2],[3],[5],[10],range(30,40)):
        P=np.array([(i,ix[v+l]) for l in L for v,i in ix.items() if v+l in ix]); i,j=P.T; both=show[i]&show[j]; D=np.nanmax(np.abs(T[i[both]][:,1:]-T[j[both]][:,1:]),axis=1); print(list(L)[:2],"pairs",len(P),"both absent/chance",round(float((~show[i]&~show[j]).mean()/(1-show.mean())**2),2),"together all race %",round(100*float((D<=30).mean()),2))
def years():
    a,b=H(2025),H(2026); print("5K-to-finish time (no start needed) median",[hms((f['t5']-f['t1']).median()) for f in (a,b)],"slow >15%",[round(100*f["slow"].mean(),1) for f in (a,b)]); i,j=twins(b,a,.01,("p2","p3")); r=b["rest"].to_numpy()[i]-a["rest"].to_numpy()[j]; w=b["slow"].to_numpy()[i]*1.0-a["slow"].to_numpy()[j]; print("2026 minus 2025, same 5-15K: n",len(i),"median s after 15K",np.median(r),"slow",round(100*b["slow"].to_numpy()[i].mean(),1),round(100*a["slow"].to_numpy()[j].mean(),1))
    for lo,hi in ((0,100),(100,115),(115,130),(130,145),(145,160),(160,200)):
        k=b["proj"].is_between(lo,hi).to_numpy()[i]; print("  proj",lo,hi,int(k.sum()),"median s",np.median(r[k]),"slow 26/25",round(100*b["slow"].to_numpy()[i][k].mean(),1),round(100*a["slow"].to_numpy()[j][k].mean(),1))
def drift():
    from sklearn.linear_model import LogisticRegression
    F={y:load("full",y) for y in Y}; X=lambda f:np.column_stack([np.log(f.select(["p1","p2","p3","p4"]).to_numpy())@np.array([[1,-1,0,0],[0,1,-1,0],[0,0,1,-1],[.25]*4]).T,(f["sex"]=="F").to_numpy()*1.0])
    for a,b in ((2025,2026),(2026,2025)):
        mu,sd=X(F[a]).mean(0),X(F[a]).std(0); p=LogisticRegression().fit((X(F[a])-mu)/sd,F[a]["wall"].to_numpy()).predict_proba((X(F[b])-mu)/sd)[:,1]; w=F[b]["wall"].to_numpy(); q=np.quantile(p,np.linspace(0,1,6)); print("trained",a,"used on",b,"predicted wall",round(100*p.mean(),1),"real",round(100*w.mean(),1),"by fifth (pred, real)",[(round(100*p[(p>=q[i])&(p<=q[i+1])].mean()),round(100*w[(p>=q[i])&(p<=q[i+1])].mean())) for i in range(5)])
globals()[sys.argv[1]]()
