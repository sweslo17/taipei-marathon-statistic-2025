"""Do the twin results survive when the runners who stopped are counted too?"""
import sys, json
from r5_lib import *
F={y:load("full",y).with_columns(proj=pl.col("base")*42.195/60) for y in (2025,2026)}; rng=np.random.default_rng(31)
def starters(y):
    d=load("full",y,finishers=False).filter(pl.all_horizontal(pl.col(f"t{i}").is_not_null() for i in range(5))).filter(pl.all_horizontal(pl.col(f"p{i}")>140 for i in range(1,5)))
    slow=pl.max_horizontal(*[pl.col(f"p{i}") for i in range(5,12)])>1.25*pl.col("base")
    return d.with_columns(proj=pl.col("base")*42.195/60,bad=((~pl.col("fin"))|slow.fill_null(False)).cast(float),dnf=(~pl.col("fin")).cast(float),rest=pl.when(pl.col("fin")&pl.col("t11").is_not_null()).then(pl.col("t11")-pl.col("t4")).otherwise(1e9))
S={y:starters(y) for y in F}
def cmp(a,b,tol=.01,B=500):
    i,j=twins(a,b,tol); o={"n":len(i)}
    for c in ("bad","dnf"):
        u,v=a[c].to_numpy()[i],b[c].to_numpy()[j]; d=u-v; bs=[d[rng.integers(len(d),size=len(d))].mean() for _ in range(B)]; o[c]=(round(float(u.mean()),3),round(float(v.mean()),3),tuple(np.percentile(bs,[2.5,97.5]).round(3).tolist()))
    u,v=a["rest"].to_numpy()[i],b["rest"].to_numpy()[j]; o["win_share"]=round(float((u<v).mean()),3); o["quantiles_diff_s"]={q:int(np.quantile(u,q)-np.quantile(v,q)) for q in (.1,.25,.5,.75) if np.quantile(u,q)<1e8 and np.quantile(v,q)<1e8}; return o
p=sys.argv[1]
if p=="sex":
    for y,f in S.items():
        for tol in (.01,.005): print(y,"women minus men, tol",tol,cmp(f.filter(pl.col("sex")=="F"),f.filter(pl.col("sex")=="M"),tol))
    print("sub-4 success, same even-pace projection, men | women")
    for y,f in S.items():
        q=240-f["proj"].to_numpy(); ok=(f["chip"].fill_null(1e9).to_numpy()<14400)&f["fin"].to_numpy(); s=f["sex"].to_numpy(); print(y,{f"{a}-{a+4} min":tuple((round(float(ok[(s==x)&(q>=a)&(q<a+4)].mean()),2),int(((s==x)&(q>=a)&(q<a+4)).sum())) for x in "MF") for a in (0,4,8,12)})
if p=="age":
    for y,f in S.items():
        m=f.filter(pl.col("sex")=="M")
        for a in ("20","30","50","60"): print(y,"men",a,"minus 40s",cmp(m.filter(pl.col("age")==a),m.filter(pl.col("age")=="40")))
if p=="cold":
    print("all",cmp(S[2026],S[2025])); 
    for lo,hi in ((150,190),(190,210),(210,230),(230,250),(250,275),(275,310)): print(lo,hi,cmp(S[2026].filter(pl.col("proj").is_between(lo,hi)),S[2025]))
    # placebo: split one year at random
    for y,f in S.items(): r=rng.random(len(f))<.5; print("placebo half vs half",y,cmp(f.filter(pl.Series(r)),f.filter(pl.Series(~r))))
if p=="sub3":
    for y,f in S.items():
        q=f["proj"].to_numpy(); b=f["bad"].to_numpy(); print(y,"wall or DNF",{k:(round(float(b[m].mean()),3),int(m.sum())) for k,m in (("faster",(q>=173)&(q<179.5)),("3:00-3:03",(q>=180)&(q<183.5)),("slower",(q>=184)&(q<190.5)))})
    J={y:(f["proj"].to_numpy(),f["bad"].to_numpy()) for y,f in S.items()}
    def bump(g): 
        o=[];n=0
        for q,b in J.values(): m=(q>=g)&(q<g+3.5);L=(q>=g-7)&(q<g-.5);R=(q>=g+4)&(q<g+10.5); o.append((b[m].mean()-(b[L].mean()+b[R].mean())/2)*m.sum()); n+=m.sum()
        return sum(o)/n
    c=[bump(g) for g in range(176,300) if min(abs(g-r) for r in ROUND)>=5]; print({g:(round(float(bump(g)),3),"placebo above",int(sum(x>=bump(g) for x in c)),"of",len(c)) for g in ROUND[:4]})
if p=="hill":
    for y,f in S.items():
        k=f.filter(pl.col("t6").is_not_null()).with_columns(h=((pl.col("t6")-pl.col("t4"))/5/pl.col("p4")-1)*100); h=k["h"].to_numpy(); b=k["bad"].to_numpy(); e=k["p4"].to_numpy()/k["p2"].to_numpy(); st=(e>.98)&(e<1.02); print(y,"wall or DNF by hill loss",{f"{l}-{m}%":(round(float(b[(h>=l)&(h<m)].mean()),2),"steady before",round(float(b[st&(h>=l)&(h<m)].mean()),2),int(((h>=l)&(h<m)).sum())) for l,m in ((-5,3),(3,5),(5,7),(7,10),(10,20),(20,60))})
if p=="stop":
    for y,f in S.items():
        k=f.filter((pl.col("p1")/pl.col("p3")-1).abs()<.03).with_columns(x=(pl.col("p2")-(pl.col("p1")+pl.col("p3"))/2)*5); k=k.with_columns(x=pl.col("x")-k["x"].median()); a=k.filter(pl.col("x").is_between(60,300)&(pl.col("proj")<300)); b=k.filter(pl.col("x").abs()<20); i,j=twins(a,b,.01,("p1","p3","p4")); u,v=a["bad"].to_numpy()[i],b["bad"].to_numpy()[j]; d=u-v; bs=[d[rng.integers(len(d),size=len(d))].mean() for _ in range(500)]; r=a["rest"].to_numpy()[i]-b["rest"].to_numpy()[j]; ok=abs(r)<1e7; print(y,"n",len(i),"wall or DNF stopped/not",u.mean().round(3),v.mean().round(3),np.percentile(bs,[2.5,97.5]).round(3),"median extra time after 20K s",round(float(np.median(r[ok]))))
