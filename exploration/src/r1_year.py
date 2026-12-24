"""Year effect, weather, course profile."""
from common import *
A={y:load("full",y) for y in (2025,2026)}; H={y:load("half",y) for y in (2025,2026)}
for y in A: print(y,"full",len(A[y]),hms(A[y]["chip"].median()),"half",len(H[y]),hms(H[y]["chip"].median()))
d=pl.concat([A[y].select("year","sex","age","chip","base","late","h1","h2","wall","t0",*[f"p{i}" for i in range(1,12)]) for y in A])
print("by sex/age: n, median"); print(d.group_by("sex","age","year").agg(pl.len(),(pl.col("chip").median()/60).round(2)).pivot("year",index=["sex","age"],values=["len","chip"]).sort("sex","age"))
print("quantiles diff 26-25 (s) full",[(q,round(A[2026]["chip"].quantile(q)-A[2025]["chip"].quantile(q))) for q in (.02,.05,.1,.25,.5,.75,.9,.95)])
print("quantiles diff half",[(q,round(H[2026]["chip"].quantile(q)-H[2025]["chip"].quantile(q))) for q in (.02,.05,.1,.25,.5,.75,.9,.95)])
print("wall",d.group_by("year").agg(pl.col("wall").mean(),((pl.col("h2")/pl.col("h1")).median()).alias("h2/h1")))
# reweight 2026 to 2025 sex-age mix
w=A[2025].group_by("sex","age").len().rename({"len":"w"}); x=A[2026].join(w,on=["sex","age"],nulls_equal=True); n=A[2026].group_by("sex","age").len()
x=x.join(n,on=["sex","age"],nulls_equal=True).with_columns(w=pl.col("w")/pl.col("len")).sort("chip"); c=x["w"].cum_sum()/x["w"].sum(); print("2026 median at 2025 mix",hms(x["chip"][int((c<.5).sum())]))
print("profile p_i/base by ability (chip hour bands)")
d=d.with_columns(b=(pl.col("base")*42.195/60).cut([180,210,240,270,300],labels=["<3:00","-3:30","-4:00","-4:30","-5:00","5+"]))
with pl.Config(tbl_cols=20,tbl_width_chars=220,float_precision=3): print(d.group_by("b","year").agg(pl.len(),*[(pl.col(f"p{i}")/pl.col("base")).median().alias(f"p{i}") for i in range(1,12)],pl.col("wall").mean()).sort("b","year"))
for y in (2025,2026):
    a=load("full",y,finishers=False); s=a.filter(pl.col("n_mats")>0); print(y,"starters",len(s),"DNF",(~s["fin"]).sum(),round((~s["fin"]).mean(),4)); 
    q=s.filter(~pl.col("fin")).with_columns(last=pl.max_horizontal(*[pl.when(pl.col(f"t{i}").is_not_null()).then(i).otherwise(0) for i in range(1,12)])); print("  last mat",q["last"].value_counts().sort("last").rows())
