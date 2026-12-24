"""Half marathon: goals, start delay, pacing, last 1.1 km."""
from common import *
for y in (2025,2026):
    a=load("half",y,complete=False); f=load("half",y); print("=====",y,"finish",len(a),"complete",len(f)); c=a["chip"]/60
    for g in (75,80,90,100,105,110,120,135,150,180):
        print(g,{k:(int(((t>=g-2)&(t<g)).sum()),int(((t>=g)&(t<g+2)).sum())) for k,t in (("chip",c),("gun",a["gun"]/60))},end="; ")
    print("\nstart delay quantiles",[round(a["t0"].quantile(q)) for q in (.05,.25,.5,.75,.95,1)]); print("sex",a.group_by("sex").agg(pl.len(),pl.col("chip").median()/60,(pl.col("chip")<7200).mean().alias("sub2")).rows())
    g=f.with_columns(b=((pl.col("base")*21.0975/60)/15).floor()*15); print(g.group_by("b").agg(pl.len(),pl.col("t0").median(),*[(pl.col(f"p{i}")/pl.col("base")).median().alias(f"p{i}") for i in range(1,6)],(pl.col("p4")>1.15*pl.col("base")).mean().alias("fade15")).sort("b"))
    print("sprint p5/p4 by sex",f.group_by("sex").agg((pl.col("p5")/pl.col("p4")).median()).rows(),"near sub2 at 20K")
    z=f.with_columns(need=(7200-(pl.col("t4")-pl.col("t0")))/1.0975)
    for lo,hi in ((180,240),(240,270),(270,300),(300,330),(330,360),(360,420)):
        s=z.filter((pl.col("need")>=lo)&(pl.col("need")<hi)); print("  need",hms(lo),len(s),"P",round((s["chip"]<7200).mean() or 0,2),"p5",hms(s["p5"].median() or 0),"p4",hms(s["p4"].median() or 0))
    # start later at equal base
    h=g.with_columns(q=((pl.col("t0").rank("ordinal").over("b")-1)/pl.len().over("b")*4).floor()); print(h.filter(pl.col("b").is_between(90,150)).group_by("q").agg(pl.len(),pl.col("t0").median(),(pl.col("p1")/pl.col("base")).median(),(pl.col("p4")/pl.col("base")).median()).sort("q"))
    n=a["gun"]>10800; print("gun >3:00",int(n.sum()),"of them chip<3:00",int((a.filter(n)["chip"]<10800).sum()))
    r=a.with_columns(rg=pl.col("gun").rank(),rc=pl.col("chip").rank()); print("rank move chip vs gun median abs",(r["rg"]-r["rc"]).abs().median(),"max",(r["rg"]-r["rc"]).abs().max())
