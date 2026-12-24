"""Checks for the headline claims."""
from common import *
from scipy import stats
rng=np.random.default_rng(7); F={y:load("full",y) for y in (2025,2026)}
A,B=F[2025],F[2026]
def med(x): return hms(np.median(x))
print("median chip",med(A["chip"]),med(B["chip"]))
for lim in (19800,):
    a=A.filter(pl.col("official")<=lim); b=B.filter(pl.col("official")<=lim); print("only official<=5:30:",len(a),len(b),med(a["chip"]),med(b["chip"]))
def wmed(b,keys,ref):
    w=ref.group_by(keys).len().rename({"len":"w"}); n=b.group_by(keys).len(); x=b.join(w,on=keys,nulls_equal=True).join(n,on=keys,nulls_equal=True).with_columns(w=pl.col("w")/pl.col("len")).sort("chip"); c=x["w"].cum_sum()/x["w"].sum(); return x["chip"][int((c<.5).sum())]
print("  plus 2025 sex-age mix",hms(wmed(b,["sex","age"],a)))
s={y:load("full",y,finishers=False).filter(pl.col("n_mats")>0) for y in F}
print("starters median incl DNF as inf",{y:hms(s[y].with_columns(c=pl.when("fin").then("chip").otherwise(1e9))["c"].median()) for y in s})
print("first 5K pace quantiles",{y:[hms(F[y]["p1"].quantile(q)) for q in (.1,.25,.5,.75,.9)] for y in F},"h1/h2 medians",{y:(med(F[y]["h1"]),med(F[y]["h2"])) for y in F})
# false-match share in the same-person sample, from impossible age changes
m=pl.read_parquet(ROOT/"cache/same_full.parquet"); print("accepted",len(m),"rejected by age 147 of 1707")
p=pl.read_parquet(ROOT/"cache/full_2025.parquet")["age"].drop_nulls().cast(int).to_numpy(); q=pl.read_parquet(ROOT/"cache/full_2026.parquet")["age"].drop_nulls().cast(int).to_numpy(); d=rng.choice(q,200000)-rng.choice(p,200000); acc=np.isin(d,[0,10]).mean(); print("random pair accepted by the age rule",round(acc,3),"-> est. false in accepted",round(147*acc/(1-acc)),"share",round(147*acc/(1-acc)/len(m),3))
z=pl.read_parquet(ROOT/"cache/same_pairs.parquet"); dh1=(z["h16"]-z["h1"]).to_numpy(); dh2=(z["h26"]-z["h2"]).to_numpy()
# placebo: random strangers of same sex-age & 2025 h1 +-? -> what is the h1 diff for strangers
al=B.select("sex","age","h1","h2"); r=[]
for sx,ag,h in z.select("sex","ag","h1").iter_rows():
    g=al.filter((pl.col("sex")==sx)&(pl.col("age")==ag)) if (sx,ag) not in (C:=globals().setdefault("C",{})) else C[(sx,ag)]; C[(sx,ag)]=g; r.append(g["h1"][int(rng.integers(len(g)))]-h)
print("|h1 diff| median same",np.median(abs(dh1)),"strangers",np.median(np.abs(r)))
w=z.filter("wall"); nw=z.filter(~pl.col("wall")); 
for lab,g in (("walled 25",w),("not",nw)):
    v=((g["h16"]/g["h1"]-1)*100).to_numpy(); print(lab,len(g),"first half change % median",round(np.median(v),2),np.percentile([np.median(rng.choice(v,len(v))) for _ in range(800)],[2.5,97.5]).round(2),"first half change s",np.median((g["h16"]-g["h1"])),"started >2% slower",round((v>2).mean(),2),"walled 26",round(g["wall6"].mean(),3))
# woman ahead
for k,n in ((72,117),): print("woman ahead binom",stats.binomtest(k,n).pvalue,stats.binomtest(k,n).proportion_ci())
# stakes with bootstrap CI, chip, round minus placebo
def kick(goals):
    V=[]
    for y,f in F.items():
        k=(f["p11"]/f["p10"]).to_numpy(); el=(f["t10"]-f["t0"]).to_numpy(); fd=(f["p10"]/f["base"]).to_numpy(); b=f["base"].to_numpy(); X=np.column_stack([np.ones(len(k)),b,b**2,fd,fd**2]); ok=(fd<1.6)&(k>.6)&(k<1.4); be=np.linalg.lstsq(X[ok],k[ok],rcond=None)[0]; e=X@be; ex=e*f["p10"].to_numpy()
        for g in goals:
            r=(g*60-el)/2.195/ex; V+=list((k-e)[ok&(r>.94)&(r<1)])
    return np.array(V)
a=kick((180,210,240,270,300)); b=kick((187,195+7,217,233,247,255+7,283)); q=[rng.choice(a,len(a)).mean()-rng.choice(b,len(b)).mean() for _ in range(2000)]; print("stakes extra % (neg=faster)",round(100*(a.mean()-b.mean()),2),(100*np.percentile(q,[2.5,97.5])).round(2),len(a),len(b),"-> sec over 2.2K",round(-(a.mean()-b.mean())*350*2.195,1))
# age-group ranks gun vs chip
for y,f in F.items():
    r=f.with_columns(rg=pl.col("gun").rank("min").cast(int).over("sex","age"),rc=pl.col("chip").rank("min").cast(int).over("sex","age"),og=pl.col("gun").rank("min").cast(int),oc=pl.col("chip").rank("min").cast(int)); m=(r["og"]-r["oc"]).abs(); print(y,"places moved median",m.median(),"p95",m.quantile(.95),"max",m.max(),"AG podium seats that change",int(((r["rg"]<=3)&(r["rc"]>3)).sum()),"AG top10",int(((r["rg"]<=10)&(r["rc"]>10)).sum()))
# home vs away
for y,f in F.items():
    t=f.with_columns(tw=pl.col("country").is_in(["TW","TPE"])).with_columns(b=((pl.col("base")*42.195/60)/10).floor()*10).filter(pl.col("b").is_between(180,290)); g=t.group_by("b","sex","tw").agg(pl.len(),pl.col("wall").mean(),(pl.col("h2")<pl.col("h1")).mean().alias("neg")); j=g.filter("tw").join(g.filter(~pl.col("tw")),on=["b","sex"],suffix="_o"); wt=j["len_o"]; print(y,"away n",wt.sum(),"wall TW (matched)",round((j["wall"]*wt).sum()/wt.sum(),3),"away",round((j["wall_o"]*wt).sum()/wt.sum(),3),"neg TW",round((j["neg"]*wt).sum()/wt.sum(),3),"away",round((j["neg_o"]*wt).sum()/wt.sum(),3))
# half: gun times, last km
for y in (2025,2026):
    h=pl.read_parquet(ROOT/f"cache/half_{y}.parquet").filter(pl.col("official").is_not_null()); c=load("half",y); print(y,"half official median",hms(h["official"].median()),"faster in last 1.1K than 15-20K",round((c["p5"]<c["p4"]).mean(),3),"full: last 2.2 faster than 35-40",round((F[y]["p11"]<F[y]["p10"]).mean(),3))
