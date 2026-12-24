"""Second round: try to break the candidates from r4_tests."""
import sys, contextlib, io
from r4_lib import *
from scipy import stats
p=sys.argv[1]; F={y:load("full",y) for y in (2025,2026)}; rng=np.random.default_rng(6)
def need(f,a):
    T,P=arrays(f); rem=42.195-KM["full"][a]; v=np.log((T[:,11]-T[:,a])/rem); L=np.log(P[:,:a]); X=np.column_stack([np.ones(len(L)),L,L**2]); return (T[:,a]-T[:,0])/60, np.exp(X@np.linalg.lstsq(X,v,rcond=None)[0]), rem
if p=="hold":   # every clock offset as its own placebo
    D={}
    for y,f in F.items():
        for a in (8,9): D[y,a]=(surprise(f,a)[0],*need(f,a))
    def stat(d,a,lo,hi,ys=(2025,2026)):
        v=[]
        for y in ys:
            r,e,xr,rem=D[y,a]
            for g in ROUND: q=(g+d-e)*60/rem/xr; v.append(r[(q>=lo)&(q<hi)])
        v=np.concatenate(v); return v.mean(),len(v)
    offs=[d for d in range(-14,16)]
    for a in (8,9):
        for lab,lo,hi in (("just enough 0-3%",1.0,1.03),("cushion 3-8%",1.03,1.08),("must gain 0-3%",.97,1.0),("lost 6-12%",.88,.94)):
            m={d:stat(d,a,lo,hi)[0] for d in offs}; ctl=[m[d] for d in offs if abs(d)>=4 and d!=-15]; print("after",KM["full"][a],lab,"round goal",round(m[0],2),"n",stat(0,a,lo,hi)[1],"by year",[round(stat(0,a,lo,hi,(y,))[0],2) for y in F],"other offsets mean",round(np.mean(ctl),2),"min..max",round(min(ctl),2),round(max(ctl),2),"rank",sum(c<m[0] for c in ctl)+1,"of",len(ctl)+1)
if p=="pace3":
    for y,f in F.items():
        b=f["base"].to_numpy(); c=f["chip"].to_numpy()/60; s=(f["sex"]=="M").to_numpy(); print(y,"runners by 5-20K pace, 3 s bins",{f"{v//60}:{v%60:02d}":int(((b>=v)&(b<v+3)).sum()) for v in range(240,283,3)}); m=(b>=250)&(b<256); print("   4:10-4:16 pace: n",m.sum(),"sub-3 chip",round((c[m]<180).mean(),3),"missed by <5",round(((c[m]>=180)&(c[m]<185)).mean(),3),"missed by >10",round((c[m]>=190).mean(),3),"median",round(np.median(c[m]),1),"men",round(s[m].mean(),2),"wall",round(f["wall"].to_numpy()[m].mean(),2)); m2=(b>=262)&(b<268); print("   4:22-4:28 pace: wall",round(f["wall"].to_numpy()[m2].mean(),2),"n",m2.sum())
        for lo in (244,247,250,253,256,259,262,265,268): q=(b>=lo)&(b<lo+3); print("     pace",lo,"wall",round(f["wall"].to_numpy()[q].mean(),2),"even projection min",round(lo*42.195/60,1),"slowdown h2/h1",round(float((f["h2"]/f["h1"]).to_numpy()[q].mean()),3))
if p=="limit":
    for y in F:
        a=pl.read_parquet(ROOT/f"cache/full_{y}.parquet"); g=(a.filter(pl.col("official").is_not_null())["official"].to_numpy())/60; print(y,"official finishers per 3 min 5:15-5:51",{f"5:{int(m-300):02d}":int(((g>=m)&(g<m+3)).sum()) for m in range(315,351,3)})
        f=F[y]; T,P=arrays(f); k=P[:,10]/P[:,9]; e=T[:,10]/60; print("   last 2.2K pace / 35-40K pace by clock time at 40K",{f"{int(m//60)}:{int(m%60):02d}":(round(float(np.median(k[(e>=m)&(e<m+4)])),3),int(((e>=m)&(e<m+4)).sum())) for m in range(296,336,4)})
if p=="back":
    a=F[2025]; raw=pl.read_parquet(ROOT/"cache/full_2025.parquet").filter(pl.col("name").str.contains(r"^\p{Han}{3,4}$")).with_columns(k=pl.col("name").str.slice(0,1)+"*"+pl.col("name").str.slice(2)+pl.col("sex")).filter(pl.len().over("k")==1); ret=set(pl.read_parquet(ROOT/"cache/same_full.parquet")["a_bib"].to_list()); f=a.filter(pl.col("bib").is_in(raw["bib"].to_list())&pl.col("age").is_not_null()); y=f["bib"].is_in(list(ret)).to_numpy()*100.0
    T,P=arrays(f); b=f["base"].to_numpy(); age=f["age"].cast(int).to_numpy(); c=f["chip"].to_numpy(); bb=z(b); ctl=np.column_stack([bb,bb**2,bb**3,(f["sex"]=="F").to_numpy()*1.0]+[(age==g)*1.0 for g in (20,30,50,60)])
    for nm,v in (("worst leg",P.max(1)/b),("ending",P[:,10]/b),("average fade",c/42.195/b)): B,t=ols(np.column_stack([z(np.clip(v,*np.percentile(v,[1,99]))),ctl]),y); print("ability = 5-20K pace. per SD",nm,B[0].round(2),"t",t[0].round(1))
    w=f["wall"].to_numpy()*1.0; B,t=ols(np.column_stack([w,ctl]),y); print("walled -> return points",B[0].round(1),"t",t[0].round(1)); B,t=ols(np.column_stack([w,z(c),z(c)**2,z(c)**3,ctl[:,3:]]),y); print("same finish time: walled -> return points",B[0].round(1),"t",t[0].round(1))
    m=c/60; print("return % by 15-min band",{int(g):ms(y[(m>=g)&(m<g+15)]) for g in range(165,315,15)})
if p=="last":   # own last-year time as a reference point; near miss with placebo
    q=pl.read_parquet(ROOT/"cache/same_pairs.parquet"); d=q["dd"].to_numpy()/60; print("2026 minus 2025, 1-min bins around zero",{k:int(((d>=k)&(d<k+1)).sum()) for k in range(-8,8)},"just beat 0-2:",int(((d>=-2)&(d<0)).sum()),"just lost",int(((d>=0)&(d<2)).sum()))
    u=q["chip"].to_numpy()/60; D=q["dd"].to_numpy(); out={}
    for g in range(172,280,1):
        A=D[(u>=g-5)&(u<g)]; B=D[(u>=g)&(u<g+5)]
        if min(len(A),len(B))>=25: out[g]=np.median(B)-np.median(A)
    v=np.array(list(out.values())); print("missers minus makers, s (neg = missers improve more)",{g:round(out[g]) for g in (180,210,240,270) if g in out},"all cut points mean",round(v.mean()),"sd",round(v.std()),"rank of 3:00",int((v<out[180]).sum())+1,"of",len(v))
if p=="dk":
    with contextlib.redirect_stdout(io.StringIO()): import r2_standard as S
    w=S.z.join(F[2025].select("bib"),on="bib"); s10=((w["s1"]-w["s0"])/10).to_numpy(); t10=((w["t2"]-w["t0"])/10).to_numpy(); sf=w["sc"].to_numpy()/42.195; tf=w["chip_c"].to_numpy()/42.195
    for nm,ab,o in (("group by Standard, look at Taipei start / Taipei finish",sf,t10/tf),("group by Taipei, look at Standard start / Standard finish",tf,s10/sf),("group by mean of both, Taipei start / mean ability",(sf+tf)/2,t10/((sf+tf)/2))):
        q=(stats.rankdata(ab)*4//(len(ab)+1)).astype(int); print(nm,{int(i):ms(100*(1-o[q==i])) for i in range(4)})
if p=="sex":
    for y,f in F.items():
        x=f.with_columns(o=pl.col("p1")*42.195/pl.col("chip"),r=pl.col("h2")/pl.col("h1")); 
        def match(col,w):
            k=x.with_columns(b=(pl.col(col)/w).floor()); g=k.group_by("b","sex").agg(pl.len(),pl.col("o").mean(),pl.col("r").mean(),pl.col("r").std().alias("s"),pl.col("wall").mean()); j=g.filter(pl.col("sex")=="F").join(g.filter(pl.col("sex")=="M"),on="b").filter((pl.col("len")>=15)&(pl.col("len_right")>=15)); n=j["len"]; return {c:(round(float((j[c+"_right"]*n).sum()/n.sum()),3),round(float((j[c]*n).sum()/n.sum()),3)) for c in ("o","r","s","wall")}
        print(y,"(men,women) same finish time",match("chip",300),"| same first half",match("h1",180))
        T,P=arrays(f); sx=(f["sex"]=="F").to_numpy(); L=np.log(P[:,1:3]); dd=L[:,1]-L[:,0]; b=f["base"].to_numpy(); print("   Weber: leg-to-leg noise, robust sd %, by pace",{f"{l}-{l+30}":(round(100*float(stats.median_abs_deviation(dd[(b>=l)&(b<l+30)],scale='normal')),2),round(float(l+15)*float(stats.median_abs_deviation(dd[(b>=l)&(b<l+30)],scale='normal')),1)) for l in range(240,420,30)})
