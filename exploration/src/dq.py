import json,polars as pl
from collections import Counter
from pathlib import Path
RAW=Path(__file__).parents[2]/"data"
for race,stem,n,dist in (("full","taipei_marathon",11,42.195),("half","taipei_half_marathon",5,21.0975)):
    L=[]
    for l in open(RAW/f"2026_{stem}.jsonl"):
        r=json.loads(l);cp=r.get("raw_record",{}).get("cp",{})
        x=[cp[str(i)].get("unixtime") for i in range(1,n+1) if float(cp[str(i)].get("unixtime") or 0)>1797696060] if cp else []
        ty=type(cp[str(n)].get("chip_time")).__name__ if cp else None
        ms=[round(float(v)*1000)%1000 for v in x]
        gran="none" if not x else "sec" if all(m==0 for m in ms) else "10ms" if all(m%10==0 for m in ms) else "ms"
        s=cp.get("0",{}).get("unixtime") if cp else None
        sg="none" if not s else "sec" if float(s)%1==0 else "frac"
        L.append(dict(bib=r["bib"],sex=r["gender"],cat=r["category"],gran=gran,ctype=ty,startg=sg,fin=not r["is_dnf"],nm=len(x),gun=str(cp.get("-1",{}).get("unixtime")) if cp else None,chip=r.get("chip_time_seconds"),off=r.get("official_time_str"),delay=r.get("start_delay_seconds")))
    d=pl.DataFrame(L,infer_schema_length=None)
    print("=====",race); 
    with pl.Config(tbl_rows=40,tbl_width_chars=200,tbl_cols=20):
        print(d.group_by("gran","ctype","startg","fin").agg(pl.len(),pl.col("nm").mean(),pl.col("chip").median()/60,pl.col("delay").median()).sort("len",descending=True))
        print(d.group_by("gun","fin").len()); print(d.group_by("cat","sex").agg(pl.col("fin").sum()).filter(~pl.col("cat").str.contains("歲|組")))
        f=d.filter("fin"); print("finish w/ missing mats",f["nm"].value_counts().sort("nm"))
        print("chip implausible",len(f.filter(pl.col("chip").is_null()|(pl.col("chip")/60<dist*3))), "delay<=0",len(f.filter(pl.col("delay")<=0)),"delay>900",len(f.filter(pl.col("delay")>900)),"chip>5:30",len(f.filter(pl.col("chip")>19800)))
        lim=19800 if race=="full" else 10800
        o=f.with_columns(o=pl.col("off").str.split(":").list.eval(pl.element().cast(pl.Int64)).list.eval(pl.element()*pl.Series([3600,60,1])).list.sum())
        print("official > limit",len(o.filter(pl.col("o")>lim)),"official max",o["o"].max(), "sub3 (off) by gran",o.filter(pl.col("o")<10800).group_by("gran").len().rows())
