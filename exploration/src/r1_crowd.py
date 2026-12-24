"""Start position, crowding, merge with the half marathon, passing."""
from common import *
for y in (2025,2026):
    f=load("full",y); print("=====",y)
    # start position at equal ability
    g=f.with_columns(b=((pl.col("base")*42.195/60)/10).floor()*10)
    g=g.with_columns(r=(pl.col("t0").rank("ordinal").over("b")-1)/pl.len().over("b"))
    g=g.with_columns(q=(pl.col("r")*4).floor())
    s=g.filter(pl.col("b").is_between(180,290)).group_by("q").agg(pl.len(),pl.col("t0").median(),((pl.col("p1")/pl.col("base")).median()).alias("p1rel"),((pl.col("late")/pl.col("base")).median()).alias("late_rel"),pl.col("wall").mean(),(pl.col("chip")-pl.col("base")*42.195).median().alias("excess_s")).sort("q"); print("start quartile inside equal 5-20K pace band"); print(s)
    # half runners as a flow past the full 10K mat (half 7.1 km) and full 20K (half 17.1)
    h=load("half",y,finishers=False); off=1800
    pos=h.filter(pl.col("t1").is_not_null()&pl.col("t2").is_not_null()).with_columns(x=off+pl.col("t1")+(pl.col("t2")-pl.col("t1"))*2.1/5)["x"].sort().to_numpy()
    t2=f["t2"].to_numpy(); near=np.searchsorted(pos,t2+60)-np.searchsorted(pos,t2-60)
    g=f.with_columns(near=pl.Series(near),b=((pl.col("p2")*42.195/60)/15).floor()*15)
    # rel change 10-20K vs 5-10K by how many half runners surround you, at the same 5-10K pace
    g=g.with_columns(rel=((pl.col("t4")-pl.col("t2"))/10)/pl.col("p2"))
    print("half runners within 60s when you pass 10K"); print(g.filter(pl.col("b").is_between(195,300)).group_by("b").agg(pl.len(),pl.col("near").median(),pl.col("rel").median(),pl.corr("near","rel",method="spearman").alias("rho"),(pl.col("p3")/pl.col("p2")).median().alias("p3"),(pl.col("p4")/pl.col("p2")).median().alias("p4")).sort("b"))
    # passing: how many you pass/are passed, by gun order at mats
    T=f.select([f"t{i}" for i in range(12)]).to_numpy(); N=len(T)
    R=np.argsort(np.argsort(T,axis=0),axis=0); print("rank change 30K->finish: median abs",np.median(abs(R[:,11]-R[:,8])))
    ev=((f["late"]/f["base"]).to_numpy()); 
    for lo,hi in ((0,1.0),(1.0,1.03),(1.03,1.08),(1.08,1.15),(1.15,1.3),(1.3,3)):
        m=(ev>=lo)&(ev<hi); mid=m&(R[:,8]>N*.2)&(R[:,8]<N*.8); print("  late/base",lo,hi,"n",m.sum(),"net places gained after 30K (middle runners)",int(np.median((R[:,8]-R[:,11])[mid])) if mid.sum() else None)
    # loneliness & density at each mat: runners within 5 s
    for i in (1,5,8,10,11):
        t=np.sort(T[:,i]); c=np.searchsorted(t,T[:,i]+5)-np.searchsorted(t,T[:,i]-5)-1; mn=np.bincount((t//60).astype(int)); print("  mat",i,"within5s median",np.median(c),"alone",round((c==0).mean(),3),"busiest minute",mn.argmax()/60,mn.max())
