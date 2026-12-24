"""Taipei 2025-12-21 -> Standard Chartered 2026-01-11 (three weeks later). Full names, aggregates only.
The full names also measure how often the masked-name match is wrong."""
import json, re
from common import *
MID=1768060800
def rows():
    for l in open(ROOT.parent/"data/2026_standard_marathon.jsonl",encoding="utf-8"):
        r=json.loads(l); cp=(r.get("raw_record") or {}).get("cp") or {}
        def u(k):
            try: v=float(cp[str(k)]["unixtime"])
            except (KeyError,TypeError,ValueError): return None
            return v if v>MID+60 else None
        g=u(-1); t=[u(i) for i in range(5)]
        yield dict(name=(r.get("name") or "").strip(),sex={"男":"M","女":"F"}.get(r.get("gender")),age=(re.findall(r"\d\d",r.get("category") or "") or [None])[0],fin=r["finish_status"]=="FINISHED",**{f"s{i}":(x-g if x and g else None) for i,x in enumerate(t)})
S=pl.DataFrame(list(rows()),infer_schema_length=None)
HAN=r"^\p{Han}{2,4}$"
S=S.filter(pl.col("name").str.contains(HAN)&pl.col("sex").is_not_null()); T=pl.read_parquet(ROOT/"cache/full_2025.parquet").with_columns(pl.col("name").str.strip_chars()).filter(pl.col("name").str.contains(HAN))
uq=lambda d,k:d.filter(pl.len().over(k)==1)
a=uq(T,["name","sex"]); b=uq(S,["name","sex"])
j=a.join(b,on=["name","sex"],suffix="_s"); d=(j["age_s"].cast(int,strict=False)-j["age"].cast(int,strict=False)); print("full-name matches",len(j),"age decade diff",d.value_counts().sort("count",descending=True).rows())
ok=j.filter(d.is_in([0,10]).fill_null(False))
# truth test of masking
M=lambda c:pl.col(c).str.slice(0,1)+"*"+pl.col(c).str.slice(2)
am=uq(T.filter(pl.col("name").str.len_chars()>=3).with_columns(k=M("name")),["k","sex"]); bm=uq(S.filter(pl.col("name").str.len_chars()>=3).with_columns(k=M("name")),["k","sex"])
jm=am.join(bm,on=["k","sex"],suffix="_s"); dm=(jm["age_s"].cast(int,strict=False)-jm["age"].cast(int,strict=False)); jm=jm.filter(dm.is_in([0,10]).fill_null(False)); print("masked matches after age rule",len(jm),"full name really equal",round((jm["name"]==jm["name_s"]).mean(),3))
c=load("full",2025).select("bib","chip","base","h1","h2","wall","p11","p10")
z=ok.join(c,on="bib",suffix="_c").with_columns(sc=pl.col("s4")-pl.col("s0")).filter(pl.col("fin")&pl.col("s0").is_between(0,1800)&pl.all_horizontal(pl.col(f"s{i}").is_not_null() for i in range(5)))
z=z.with_columns(sbase=(pl.col("s2")-pl.col("s1"))/10,sl=(pl.col("s4")-pl.col("s3"))/11.395,tl=(pl.col("t11")-pl.col("t8"))/12.195); z=z.with_columns(sf=pl.col("sl")/pl.col("sbase"),tf=pl.col("tl")/pl.col("base"),dd=pl.col("sc")-pl.col("chip_c"))
print("both clean",len(z),"time corr",round(np.corrcoef(z["sc"],z["chip_c"])[0,1],3),"median diff s (standard - taipei)",z["dd"].median(),"faster 3 weeks later",round((z["dd"]<0).mean(),3))
from scipy import stats
print("late/early fade: spearman",stats.spearmanr(z["sf"],z["tf"]),"median Taipei",z["tf"].median(),"Standard",z["sf"].median())
q=z.with_columns(q=((pl.col("tf").rank("ordinal")-1)*4/pl.len()).floor()); print(q.group_by("q").agg(pl.len(),pl.col("tf").median(),pl.col("sf").median(),pl.col("dd").median(),(pl.col("dd")<0).mean().alias("faster"),(pl.col("sf")>1.15).mean().alias("faded15_std"),(pl.col("sbase")/pl.col("base")-1).median().alias("start_change")).sort("q"))
print("finish rate standard: matched Taipei runners",round(ok.join(c.select("bib"),on="bib")["fin"].mean(),3),len(ok.join(c.select("bib"),on="bib")),"all others",round(S["fin"].mean(),3))
w=ok.join(load("full",2025).select("bib","wall","base"),on="bib",suffix="_w"); print("Taipei wall -> Standard finish rate",w.group_by("wall").agg(pl.len(),pl.col("fin").mean()).rows())
al=load("full",2025); m=al.with_columns(back=pl.col("bib").is_in(ok["bib"].to_list())); print("who runs again in 3 weeks: median chip back/not",m.group_by("back").agg(pl.len(),pl.col("chip").median(),pl.col("wall").mean()).rows())
