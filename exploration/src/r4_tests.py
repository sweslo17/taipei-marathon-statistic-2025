import sys
from r4_lib import *
from scipy import stats
p=sys.argv[1]; F={y:load("full",y) for y in (2025,2026)}; rng=np.random.default_rng(4)
if p=="goal":   # loss aversion, giving up, choking, coasting on a cushion
    for y,f in F.items():
        T,P=arrays(f); e=(T-T[:,[0]])/60
        for a in (8,9,10):
            r,ex=surprise(f,a); rem=42.195-KM["full"][a]; q=P[:,:a]; 
            # expected pace for all the remaining distance, from runners with the same history
            v=np.log((T[:,11]-T[:,a])/rem); L=np.log(P[:,:a]); X=np.column_stack([np.ones(len(L)),L,L**2]); xr=np.exp(X@np.linalg.lstsq(X,v,rcond=None)[0])
            for lab,lo,hi in (("cushion 3-8%",1.03,1.08),("just enough 0-3%",1.0,1.03),("must gain 0-3%",.97,1.0),("must gain 3-6%",.94,.97),("lost 6-12%",.88,.94)):
                g={}
                for nm,G in (("round",ROUND),("hour",HOURS),("placebo",PLACEBO)):
                    g[nm]=np.concatenate([r[((h-e[:,a])*60/rem/xr>=lo)&((h-e[:,a])*60/rem/xr<hi)] for h in G])
                d=g["round"].mean()-g["placebo"].mean(); se=1.96*np.hypot(g["round"].std()/len(g["round"])**.5,g["placebo"].std()/len(g["placebo"])**.5); dh=g["hour"].mean()-g["placebo"].mean() if len(g["hour"]) else np.nan
                print(y,"after",KM["full"][a],lab,"round-placebo %",round(d,2),"+/-",round(se,2),"n",len(g["round"]),"| hour",round(dh,2),len(g["hour"]))
if p=="marks":  # left digit, goal ladder: excess in the 2 min before every 5-min mark
    for y,f in F.items():
        for clock in ("chip","gun"):
            c=f[clock].to_numpy()/60; g=np.arange(170,331); R={int(m):(((c>=m-2)&(c<m)).sum(),((c>=m)&(c<m+2)).sum()) for m in g}; lr={m:np.log((a+.5)/(b+.5)) for m,(a,b) in R.items()}; oth=np.array([lr[m] for m in lr if m%5 in(2,3)]); print(y,clock,"control sd",round(oth.std(),2),{f"{m//60}:{m%60:02d}":(R[m],round((lr[m]-oth.mean())/oth.std(),1)) for m in range(175,331,5)})
if p=="pace":   # round paces on the watch
    for y,f in F.items():
        for lab,v in (("5-20K",f["base"].to_numpy()),("10-15K",f["p3"].to_numpy())):
            out={}
            h=np.array([((v>=s-2)&(v<s+2)).sum() for s in range(230,421)]); s=np.arange(230,421); sm=np.array([np.mean([h[j] for j in range(len(h)) if 5<=abs(j-i)<=12]) for i in range(len(h))]); ex=h/sm-1; k=lambda m:ex[np.isin(s,m)]
            print(y,lab,"excess near round pace %",{f"{m//60}:{m%60:02d}":round(100*float(ex[s==m][0])) for m in (240,255,270,284,285,300,315,330,341,345,360,375,390)},"mean at :00/:30",round(100*k([240,270,300,330,360,390]).mean(),1),"control mean abs",round(100*np.abs(ex[10:-20]).mean(),1))
if p=="quit":   # sunk cost / goal proximity: who stops, by km, at the same slowdown
    for y in F:
        a=load("full",y,finishers=False); T=a.select([f"t{i}" for i in range(12)]).to_numpy().astype(float); b=(T[:,4]-T[:,1])/15; k=KM["full"]; last=np.array([np.max(np.where(~np.isnan(t))[0]) for t in T]); lim={6:180,8:210,9:240,10:270}
        for lo,hi in ((1.0,1.15),(1.15,1.35),(1.35,2.2)):
            o=[]
            for prev,m in ((4,6),(6,8),(8,9),(9,10)):
                r=(T[:,m]-T[:,prev])/(k[m]-k[prev])/b; q=(r>=lo)&(r<hi)&(T[:,m]<lim[m]*60); o.append((f"at {k[m]}K",int(q.sum()),"stop before next mats %",round(100*float((last[q]==m).mean()),2) if q.any() else None))
            print(y,f"slowdown {lo}-{hi}",o)
if p=="herd":   # neighbours: pace of the stream, walkers around, women around men, being overtaken
    for y,f in F.items():
        T,P=arrays(f); S=(f["sex"]=="F").to_numpy(); b=f["base"].to_numpy()
        for a in (3,8,9,10):
            o=np.argsort(T[:,a]); t=T[o,a]; pp=P[o,a-1]; w=(P[o,a-1]>1.25*b[o])*1.0; s=S[o]*1.0; lo=np.searchsorted(t,t-10); hi=np.searchsorted(t,t+10); c=lambda v:np.r_[0,np.cumsum(v)]; n=hi-lo-1; ok=n>=5
            mean=lambda v:(c(v)[hi]-c(v)[lo]-v)/np.maximum(n,1)
            st=np.where(ok,np.log(np.where(ok,mean(pp),1)/pp),np.nan); wk=mean(w); wm=mean(s); r,_=surprise(f,a); r=r[o]; x=np.column_stack([z(st),z(np.where(ok,wk,np.nan)),z(np.where(ok,wm,np.nan))]); B,Tt=ols(x[ok],r[ok]); m=ok&(s==0); B2,T2=ols(x[m],r[m]); q=ok&(s==1); B3,T3=ols(x[q],r[q]); per=lambda b,t:[f"{i:+.2f} (t {j:+.1f})" for i,j in zip(b,t)]
            print(y,"after",KM["full"][a],"effect per 1 SD on next leg % [slower stream, more walkers, more women] all",per(B,Tt),"| men",per(B2,T2),"| women",per(B3,T3))
if p=="back":   # peak-end, near miss: who returns in 2026
    a=F[2025]; raw=pl.read_parquet(ROOT/"cache/full_2025.parquet").filter(pl.col("name").str.contains(r"^\p{Han}{3,4}$")).with_columns(k=pl.col("name").str.slice(0,1)+"*"+pl.col("name").str.slice(2)+pl.col("sex")).filter(pl.len().over("k")==1); ret=set(pl.read_parquet(ROOT/"cache/same_full.parquet")["a_bib"].to_list()); f=a.filter(pl.col("bib").is_in(raw["bib"].to_list())&pl.col("age").is_not_null()); y=f["bib"].is_in(list(ret)).to_numpy()*1.0; print("eligible",len(f),"return rate",round(y.mean(),3))
    T,P=arrays(f); b=f["base"].to_numpy(); worst=P.max(1)/b; end=P[:,10]/b; mean=(f["chip"]/42.195).to_numpy()/b; c=f["chip"].to_numpy()/60; age=f["age"].cast(int).to_numpy(); ctl=np.column_stack([z(c),z(c)**2,(f["sex"]=="F").to_numpy()*1.0]+[(age==g)*1.0 for g in (20,30,50,60)])
    B,t=ols(np.column_stack([z(worst),z(end),z(mean),ctl]),100*y); print("return %, per SD [worst leg, ending, average fade]",B[:3].round(2),t[:3].round(1)); 
    for nm,v in (("ending",end),("worst",worst),("fade",mean)): B,t=ols(np.column_stack([z(v),ctl]),100*y); print("  alone",nm,B[0].round(2),t[0].round(1))
    for g in (180,210,240,270): m=lambda l,h:(c>=l)&(c<h); print("goal",g,"made by <5 min",ms(100*y[m(g-5,g)]),"missed by <5",ms(100*y[m(g,g+5)]))
    zz=pl.read_parquet(ROOT/"cache/same_pairs.parquet"); u=zz["chip"].to_numpy()/60; d=zz["dd"].to_numpy(); print("2026 change s after near make/miss",{g:(np.median(d[(u>=g-5)&(u<g)]),((u>=g-5)&(u<g)).sum(),np.median(d[(u>=g)&(u<g+5)]),((u>=g)&(u<g+5)).sum()) for g in (180,210,240,270)})
if p=="over":   # overconfidence by sex, ability from another race; variability; Weber
    import contextlib,io
    with contextlib.redirect_stdout(io.StringIO()): import r2_standard as S
    w=S.z.join(F[2025].select("bib","p1","p2","p3"),on="bib",suffix="_q"); ab=w["sc"].to_numpy()/42.195; st=((w["t2"]-w["t0"])/10).to_numpy()/ab; fin=w["chip_c"].to_numpy()/w["sc"].to_numpy(); q=stats.rankdata(ab)*4//(len(ab)+1); print("ability = Standard race. Taipei first 10K relative to that ability",{int(i):(round(float(np.median(st[q==i])),3),"finish ratio",round(float(np.median(fin[q==i])),3),int((q==i).sum())) for i in range(4)},{x:round(float(np.median(st[(w['sex']==x).to_numpy()])),3) for x in "MF"},"n F",(w["sex"]=="F").sum())
    for y,f in F.items():
        x=f.with_columns(o=pl.col("p1")*42.195/pl.col("chip"),r=pl.col("h2")/pl.col("h1"),b=((pl.col("chip")/60-170)/20).floor()); print(y,"first 5K / own average, same finish band M,F",[(170+20*int(b),g.filter(pl.col("sex")=="M")["o"].median().__round__(3),g.filter(pl.col("sex")=="F")["o"].median().__round__(3),(g["sex"]=="F").sum()) for (b,),g in sorted(x.group_by("b"),key=lambda t:t[0]) if 1<=b<=6]); k=x.with_columns(bb=(pl.col("h1")/600).floor()); print("   spread of h2/h1 at equal first half, sd M,F",[(int(b)*10,round(g.filter(pl.col("sex")=="M")["r"].std(),3),round(g.filter(pl.col("sex")=="F")["r"].std(),3)) for (b,),g in sorted(k.group_by("bb"),key=lambda t:t[0]) if 9<=b<=13])
if p=="middle":  # goal gradient and stuck in the middle, runners who never slow much; relative to course = other runners impossible, so use year-average shape by group
    for y,f in F.items():
        T,P=arrays(f); c=(f["chip"]/42.195).to_numpy()[:,None]; m=f["wall"].to_numpy(); 
        for lab,k in (("no wall",~m),("wall",m)): print(y,lab,"pace vs own mean % by leg",dict(zip(KM["full"][1:],(100*(np.median(P[k]/c[k],0)-1)).round(1))))
if p=="gate":    # deadline: speed by minutes to the 26.8K gate and to the finish limit
    for y,g in ((2025,(209,330)),(2026,(224,345))):
        f=F[y]; T,P=arrays(f)
        for a,km,lim in ((6,26.8,g[0]),(10,42.195,g[1]),(9,42.195,g[1])):
            r,_=surprise(f,a); proj=T[:,a]/60+(km-KM["full"][a])*np.median(P[:,a-1:a],1)/60; mg=lim-proj; print(y,"gate",km,"from",KM["full"][a],{f"{l}..{h}":ms(r[(mg>=l)&(mg<h)]) for l,h in ((-15,0),(0,5),(5,10),(10,20),(20,40))})
