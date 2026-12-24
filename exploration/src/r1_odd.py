"""Odd questions: stakes in the last km, habit across years, learning, hill, pacer trains, predictability."""
from common import *
from scipy import stats
F={y:load("full",y) for y in (2025,2026)}
print("## stakes: extra speed at 40K->finish when a goal is on the line")
for basis in ("chip","gun"):
  for goals,lab in (((180,210,240,270,300),"round goals"),((187,203,217,233,247,263,283),"placebo goals")):
    rows=[]
    for y,f in F.items():
        k=(f["p11"]/f["p10"]).to_numpy(); el=f["t10"].to_numpy()-(f["t0"].to_numpy() if basis=="chip" else 0); fd=(f["p10"]/f["base"]).to_numpy(); b=f["base"].to_numpy()
        # expected kick from pace and fade (local linear via OLS with squares)
        X=np.column_stack([np.ones(len(k)),b,b**2,fd,fd**2]); ok=(fd<1.6)&(k>.6)&(k<1.4); beta=np.linalg.lstsq(X[ok],k[ok],rcond=None)[0]; res=k-X@beta; exp=(X@beta)*f["p10"].to_numpy()
        for g in goals:
            need=(g*60-el)/2.195; m=ok&(need/exp>.94)&(need/exp<1.0); s=ok&(need/exp>1.0)&(need/exp<1.03); h=ok&(need/exp>.80)&(need/exp<.90)
            rows.append([res[m].sum(),m.sum(),res[s].sum(),s.sum(),res[h].sum(),h.sum()]); 
        if lab[0]=="r": print("   ",y,basis,[(g,int(r[1]),round(r[0]/max(r[1],1)*100,2)) for g,r in zip(goals,rows[-len(goals):])])
    r=np.array(rows).sum(0); print(basis,lab,"must speed up 0-6%: n",int(r[1]),"extra kick %.2f%%"%(100*r[0]/r[1]),"| just safe n",int(r[3]),"%.2f%%"%(100*r[2]/r[3]),"| hopeless 10-20%% n",int(r[5]),"%.2f%%"%(100*r[4]/r[5]))
print("\n## same people: habit"); z=pl.read_parquet(ROOT/"cache/same_pairs.parquet")
print("n",len(z),"first half |diff| median",(z["h16"]-z["h1"]).abs().median(),"second",(z["h26"]-z["h2"]).abs().median(),"signed h1",(z["h16"]-z["h1"]).median(),"h2",(z["h26"]-z["h2"]).median())
rng=np.random.default_rng(0); 
def boot(v): v=np.asarray(v); q=[np.median(rng.choice(v,len(v))) for _ in range(1000)]; return round(np.median(v),1),np.percentile(q,[2.5,97.5]).round(1)
print("boot h1",boot(z["h16"]-z["h1"]),"h2",boot(z["h26"]-z["h2"]),"total",boot(z["dd"]))
tight=z.filter((pl.col("h16")/pl.col("h1")-1).abs()<.15); print("tight h1 within 15%: n",len(tight),boot(tight["h16"]-tight["h1"]),boot(tight["h26"]-tight["h2"]))
r1=(z["h2"]/z["h1"]).to_numpy(); r2=(z["h26"]/z["h16"]).to_numpy(); print("fade repeatability spearman",stats.spearmanr(r1,r2)); 
q=z.with_columns(f1=pl.Series(r1),f2=pl.Series(r2),c1=pl.col("h16")/pl.col("h1")-1).with_columns(g=(pl.col("f1").rank()/pl.len()*5).ceil()); print(q.group_by("g").agg(pl.len(),pl.col("f1").median(),pl.col("f2").median(),(pl.col("c1").median()*100).alias("h1 change %"),(pl.col("base6")/pl.col("base")).median().alias("base chg"),pl.col("wall6").mean(),pl.col("dd").median()).sort("g"))
print("walled in 25 -> walled in 26",z.filter("wall")["wall6"].mean(),"not walled ->",z.filter(~pl.col("wall"))["wall6"].mean())
print("\n## couples again: pairs of 2025 both present in 2026")
sm=pl.read_parquet(ROOT/"cache/same_full.parquet"); mp=dict(zip(sm["a_bib"],sm["b_bib"]))
from r1_pairs import pairs,two
f=F[2025]; T=f.select([f"t{i}" for i in range(12)]).to_numpy(); two_,_=two(pairs(T,4,[1,2,3,4])); bib=f["bib"].to_list(); g=F[2026]; ix={b:i for i,b in enumerate(g["bib"])}; G=g.select([f"t{i}" for i in range(12)]).to_numpy(); sx=f["sex"].to_list(); n=0; tog=0; det=[]
for a,b in two_:
    x,y=mp.get(bib[a]),mp.get(bib[b])
    if x in ix and y in ix:
        n+=1; d=abs(G[ix[x]]-G[ix[y]]); det.append((sx[a]+sx[b],int(d[0]),int(d[4]),int(d[11])))
print("both back",n,sorted(det,key=lambda v:v[2]))
print("\n## hill 20-25K: push or yield, at equal base & equal early trend")
for y,f in F.items():
    k=f.with_columns(b=((pl.col("base")*42.195/60)/10).floor()*10,hill=(pl.col("t6")-pl.col("t4"))/5/pl.col("p4"),after=(pl.col("t11")-pl.col("t6"))/17.195/pl.col("p4"),tr=pl.col("p4")/pl.col("p2")).filter(pl.col("b").is_between(180,270)&pl.col("tr").is_between(.98,1.02)); k=k.with_columns(q=((pl.col("hill").rank("ordinal").over("b")-1)/pl.len().over("b")*5).floor()); print(y,k.group_by("q").agg(pl.len(),pl.col("hill").median(),pl.col("after").median(),((pl.col("p9")>1.15*pl.col("base")).mean()).alias("slow30-35")).sort("q").rows())
print("\n## when is the result known: R2 of chip time from time at mat i"); 
for y,f in F.items(): print(y,[(KM["full"][i],round(np.corrcoef(f[f"t{i}"]-f["t0"],f["chip"])[0,1]**2,3)) for i in range(1,11)])
print("\n## recovery with thresholds"); 
for y,f in F.items():
    for th in (1.10,1.15,1.25):
        b=f.filter(pl.col("p9")>th*pl.col("base")); print(y,th,len(b),"35-40 within 5%% of base %.2f%%"%(100*(b["p10"]<1.05*b["base"]).mean()),"within 10%% %.2f%%"%(100*(b["p10"]<1.10*b["base"]).mean()),"last 2.2 within 5%% %.1f%%"%(100*(b["p11"]<1.05*b["base"]).mean()),"35-40 slower still %.1f%%"%(100*(b["p10"]>b["p9"]).mean()))
    b=f.filter((pl.col("p8")>1.15*pl.col("base"))); print("   slow at 26.8-30:",len(b),"30-35 back within 5%% %.2f%%"%(100*(b["p9"]<1.05*b["base"]).mean()))
print("\n## pacer trains: density of even-pace projection (gun and chip), bunching at mats")
for y,f in F.items():
    for g in (180,210,240,270,300):
        o=[]
        for i in (1,3,5,8,10):
            t=(f[f"t{i}"]/KM["full"][i]*42.195/60).to_numpy(); w=.5; c=((t>=g-1.0)&(t<g)).sum(); side=(((t>=g-4)&(t<g-1)).sum()+((t>=g+0)&(t<g+3)).sum())/6; o.append((KM["full"][i],int(c),round(c/max(side,1),2)))
        print(y,"gun proj",g,o)
print("\n## woman ahead when a mixed pair splits (all splits >30s)")
for y,f in F.items():
    T=f.select([f"t{i}" for i in range(12)]).to_numpy(); s=f["sex"].to_list(); 
    for tol in (3,4,6):
        t,_=two(pairs(T,tol,[1,2,3,4])); d=[(T[a,11]-T[b,11])*(1 if s[a]=="F" else -1) for a,b in t if s[a]!=s[b]]; d=np.array([v for v in d if abs(v)>30]); print(y,tol,"split pairs",len(d),"woman ahead",round((d<0).mean(),3),"median lead when ahead",hms(np.median(-d[d<0])),"behind",hms(np.median(d[d>0])))
