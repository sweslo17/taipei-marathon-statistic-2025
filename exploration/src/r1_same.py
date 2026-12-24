"""Same person in both years, through masked names. Aggregate output only.
False matches are measured with 2025 full x 2025 half: nobody runs both on one day."""
from common import *
import re
def mask(n):
    n=(n or "").strip()
    return n if "*" in n else (n[0]+"*"+n[2:] if len(n)>1 else n)
raw={(r,y):pl.read_parquet(ROOT/"cache"/f"{r}_{y}.parquet") for r in KM for y in (2025,2026)}
m26=raw["full",2026]["name"]; print("mask shapes 2026",m26.str.replace_all(r"[^\*\s]","x").value_counts().sort("count",descending=True).head(8).rows())
def keyed(d,cjk=True):
    d=d.with_columns(k=pl.col("name").map_elements(mask,return_dtype=pl.String))
    d=d.filter(pl.col("name").str.contains(r"^[\p{Han}\*]{3,4}$"))
    d=d.with_columns(key=pl.col("k")+"|"+pl.col("sex")); return d.filter(pl.len().over("key")==1)
K={k:keyed(v) for k,v in raw.items()}
for k,v in K.items(): print(k,"rows",len(raw[k]),"unique masked keys",len(v))
def j(a,b): return K[a].select("key","age",a_bib="bib").join(K[b].select("key",age2="age",b_bib="bib"),on="key")
null=j(("full",2025),("half",2025)); print("NULL 2025 full x 2025 half (all are false):",len(null))
null2=j(("full",2026),("half",2026)); print("NULL 2026 full x half:",len(null2))
x=j(("full",2025),("full",2026)); ok=x.with_columns(d=(pl.col("age2").cast(int)-pl.col("age").cast(int))); print("full x full",len(x),"age diff",ok["d"].value_counts().sort("d").rows())
hh=j(("half",2025),("half",2026)); hf=j(("half",2025),("full",2026)); fh=j(("full",2025),("half",2026)); print("half>half",len(hh),"half>full",len(hf),"full>half",len(fh))
good=ok.filter(pl.col("d").is_in([0,10])); good.write_parquet(ROOT/"cache/same_full.parquet")
a=load("full",2025).select("bib","sex","chip","base","h1","h2","wall","late","t0",ag="age"); b=load("full",2026).select("bib","chip","base","h1","h2","wall","late","t0")
z=good.join(a,left_on="a_bib",right_on="bib").join(b,left_on="b_bib",right_on="bib",suffix="6"); print("both finished & clean",len(z),"corr",round(np.corrcoef(z["chip"],z["chip6"])[0,1],3))
z=z.with_columns(dd=pl.col("chip6")-pl.col("chip")); z.write_parquet(ROOT/"cache/same_pairs.parquet")
print("median diff s",z["dd"].median(),"faster",round((z["dd"]<0).mean(),3),"IQR",z["dd"].quantile(.25),z["dd"].quantile(.75)); print("h1 diff",(z["h16"]-z["h1"]).median(),"h2 diff",(z["h26"]-z["h2"]).median())
print("wall 25",z["wall"].mean(),"wall 26",z["wall6"].mean()); print(z.group_by("wall","wall6").agg(pl.len(),pl.col("dd").median()))
print("by 2025 time band"); zz=z.with_columns(b=(pl.col("chip")/1800).floor()/2); print(zz.group_by("b").agg(pl.len(),pl.col("dd").median(),(pl.col("dd")<0).mean().alias("faster"),(pl.col("h16")-pl.col("h1")).median().alias("dh1"),(pl.col("h26")-pl.col("h2")).median().alias("dh2")).sort("b"))
print(z.group_by("sex","ag").agg(pl.len(),pl.col("dd").median(),(pl.col("dd")<0).mean().alias("faster")).sort("sex","ag"))
s=z.filter((pl.col("chip6")/60>=237)&(pl.col("chip6")/60<240)); print("2025 near-miss/just made -> 2026"); 
for lo,hi in ((235,240),(240,245),(175,180),(180,185),(205,210),(210,215)):
    g=z.filter((pl.col("chip")/60>=lo)&(pl.col("chip")/60<hi)); print(lo,hi,len(g),"dd",g["dd"].median(),"faster",round((g["dd"]<0).mean(),2))
