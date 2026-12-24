"""Bibs, countries, ranks gun/chip, women pacing, banked time, recovery, cutoffs, DNF."""
from common import *
C=[0,2880,None]
for y in (2025,2026):
    f=load("full",y); s=load("full",y,finishers=False).filter(pl.col("n_mats")>0); print("=====",y)
    r=f.with_columns(rg=pl.col("gun").rank().over("sex","age"),rc=pl.col("chip").rank().over("sex","age"),og=pl.col("gun").rank("min"),oc=pl.col("chip").rank("min")); print("overall rank move abs median",(r["og"]-r["oc"]).abs().median(),"p95",(r["og"]-r["oc"]).abs().quantile(.95))
    top=r.filter((pl.col("rg")<=10)|(pl.col("rc")<=10)); print("AG top10 different by basis",len(top.filter((pl.col("rg")<=10)!=(pl.col("rc")<=10)))/2,"podium changes",len(r.filter((pl.col("rg")<=3)!=(pl.col("rc")<=3)))/2)
    print("chip<3h",int((f["chip"]<10800).sum()),"gun<3h",int((f["gun"]<10800).sum()),"; chip sub3 but gun over",int(((f["chip"]<10800)&(f["gun"]>=10800)).sum()),"sub4",int(((f["chip"]<14400)&(f["gun"]>=14400)).sum()))
    t=f.with_columns(c=pl.when(pl.col("country").is_in(["TW","TPE"])).then(pl.lit("TW")).otherwise("country"))
    print(t.group_by("c").agg(pl.len(),(pl.col("chip").median()/60).round(1),(pl.col("h2")/pl.col("h1")).median().round(3).alias("fade"),pl.col("wall").mean().round(3),(pl.col("h2")<pl.col("h1")).mean().round(3).alias("neg")).filter(pl.col("len")>=25).sort("fade").rows())
    # sex/age at the same base pace: standardise 210-270 min
    k=f.with_columns(b=((pl.col("base")*42.195/60)/10).floor()*10).filter(pl.col("b").is_between(190,260)); print("fade by sex age in 3:10-4:30 pace bands"); print(k.group_by("sex","age").agg(pl.len(),(pl.col("late")/pl.col("base")).median().round(3).alias("late"),pl.col("wall").mean().round(3)).filter(pl.col("len")>30).sort("sex","age").rows())
    # banked time: first 5K vs 5-20K at equal base
    k=k.with_columns(v=((pl.col("p1")/pl.col("base")-1)*100)); 
    for lo,hi in ((-30,-6),(-6,-3),(-3,-1),(-1,1),(1,3),(3,6),(6,30)):
        g=k.filter((pl.col("v")>=lo)&(pl.col("v")<hi)); print("  first5K",lo,hi,"n",len(g),"late/base",round((g["late"]/g["base"]).median(),3),"wall",round(g["wall"].mean(),3))
    k=k.with_columns(v=((pl.col("p2")/pl.col("p4")-1)*100)); 
    for lo,hi in ((-30,-6),(-6,-3),(-3,-1),(-1,1),(1,3),(3,6),(6,30)):
        g=k.filter((pl.col("v")>=lo)&(pl.col("v")<hi)); print("  5-10K vs 15-20K",lo,hi,"n",len(g),"p5-11/base",round(((g["t11"]-g["t4"])/22.195/g["base"]).median(),3),"wall",round(g["wall"].mean(),3))
    # recovery after a bad 25-30K / 30-35K
    b=f.filter(pl.col("p9")>1.15*pl.col("base")); print("slowed >15% in 30-35K",len(b),"got faster in 35-40K",round((b["p10"]<b["p9"]).mean(),3),"back within 5% of base",round((b["p10"]<1.05*b["base"]).mean(),3)); 
    first=f.filter((pl.col("p6")>1.15*pl.col("base"))); print("slow at 21-25",len(first),"back within 5% in 30-40",round(((first["t10"]-first["t8"])/10<1.05*first["base"]).mean(),3))
    # cutoffs in gun seconds
    for i,km,cut in ((2,10,4680),(7,26.8,12540),(10,40,18720),(11,42.195,19800)):
        x=s.filter(pl.col(f"t{i}").is_not_null())[f"t{i}"]; h=[int(((x>=cut-60*a)&(x<cut-60*a+60)).sum()) for a in range(8,-16,-1)]; print("  cutoff",km,"counts per min from -8 to +15",h)
        z=s.filter(pl.col(f"t{i}").is_between(cut-600,cut)); print("     within 10 min before: n",len(z),"finished",round(z["fin"].mean() or 0,3))
    print("DNF by sex/age",s.group_by("sex","age").agg(pl.len(),(~pl.col("fin")).mean().round(3).alias("dnf")).filter(pl.col("len")>30).sort("sex","age").rows())
    print("bib blocks",f.with_columns(p=pl.col("bib").str.slice(0,3)).group_by("p").agg(pl.len(),(pl.col("sex")=="F").mean().round(2).alias("F"),(pl.col("chip").median()/60).round(0),pl.col("t0").median().round(0),pl.col("wall").mean().round(2)).sort("p").rows())
