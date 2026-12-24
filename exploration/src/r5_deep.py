import sys
from r5_lib import *
from scipy import stats
p=sys.argv[1]; F={y:load("full",y).with_columns(proj=pl.col("base")*42.195/60) for y in (2025,2026)}; rng=np.random.default_rng(21); A25,A26=F[2025],F[2026]
if p=="sub3":
    print("## bump at 3:00 under other definitions (rate just beyond minus both sides)")
    for nm,bf in (("5-20K",lambda T:(T[:,4]-T[:,1])/15),("5-15K",lambda T:(T[:,3]-T[:,1])/10),("10-20K",lambda T:(T[:,4]-T[:,2])/10),("0-half",lambda T:(T[:,5]-T[:,0])/21.0975)):
        for thr in (1.15,1.25,1.35):
            o=[]
            for y,f in F.items():
                T,P=arrays(f); b=bf(T); q=b*42.195/60; w=(P[:,4:].max(1)>thr*b)*1.0; m=(q>=180)&(q<183.5); L=(q>=173)&(q<179.5); R=(q>=184)&(q<190.5); o.append((round(w[m].mean()-(w[L].mean()+w[R].mean())/2,3),int(m.sum())))
            print(nm,"slow leg >",thr,o)
    print("## finish by projected time"); 
    for y,f in F.items():
        q=f["proj"].to_numpy(); c=f["chip"].to_numpy()/60; print(y,{f"{int(a//60)}:{int(a%60):02d}":(round(float(np.median(c[(q>=a)&(q<a+2)])-a-1),1),round(float(np.mean(c[(q>=a)&(q<a+2)])-a-1),1),int(((q>=a)&(q<a+2)).sum())) for a in range(170,196,2)},"= minutes lost against projection (median, mean, n)")
        T,P=arrays(f); b=f["base"].to_numpy(); G={"faster":(q>=173)&(q<179.5),"3:00-3:03":(q>=180)&(q<183.5),"slower":(q>=184)&(q<190.5)}; 
        for k,m in G.items(): print("   ",y,k,"mean pace vs base % by leg",dict(zip(KM["full"][1:],(100*((P[m]/b[m][:,None]).mean(0)-1)).round(1))),"first5K<-3%",round(float((P[m,0]/b[m]<.97).mean()),2))
        e=T-T[:,[0]]; m=G["3:00-3:03"]; r35=(180*60-e[:,9])/7.195/b; n=m&(c>=180); print("   ",y,"those who missed: at 35K needed pace vs own base median",round(float(np.median(r35[n])),3))
    print("## success rate by even-pace projection from 5-20K")
    for g in (180,210,240):
        for y,f in F.items():
            q=f["proj"].to_numpy(); c=f["chip"].to_numpy()/60; print(g,y,{f"{d}..{d+2} min ahead":(round(float((c[(g-q>=d)&(g-q<d+2)]<g).mean()),2),int(((g-q>=d)&(g-q<d+2)).sum())) for d in (-2,0,2,4,6,8,10,12,14)})
if p=="sub3x":
    import contextlib,io
    with contextlib.redirect_stdout(io.StringIO()): import r2_standard as S
    s=S.S.filter(pl.col("fin")&pl.all_horizontal(pl.col(f"s{i}").is_not_null() for i in range(5))); b=((s["s2"]-s["s1"])/10).to_numpy(); q=b*42.195/60; late=((s["s4"]-s["s3"])/11.395).to_numpy()/b; print("Standard: runners",len(s))
    def bump(q,v,g,hi=3.5,side=7): 
        m=(q>=g)&(q<g+hi); L=(q>=g-side)&(q<g-.5); R=(q>=g+hi+.5)&(q<g+hi+side); return v[m].mean()-(v[L].mean()+v[R].mean())/2,int(m.sum())
    for thr in (1.1,1.15,1.25):
        v=(late>thr)*1.0; c=[bump(q,v,g)[0] for g in range(176,290) if min(abs(g-r) for r in ROUND)>=5]; print("Standard last 11.4K slower than",thr,{g:(round(float(bump(q,v,g)[0]),3),bump(q,v,g)[1],"placebo above",int(sum(x>=bump(q,v,g)[0] for x in c)),"of",len(c)) for g in (180,210,240)})
    for y in (2025,2026):
        h=load("half",y); q=(h["base"]*21.0975/60).to_numpy(); v=(h["p4"]/h["base"]).to_numpy(); v5=((h["t5"]-h["t3"])/6.0975/h["base"]).to_numpy(); w=(v5>1.08)*1.0; f=lambda g:bump(q,w,g,2,4); c=[f(g)[0] for g in range(86,150) if min(abs(g-r) for r in (90,100,105,120,135))>=3]; print("half",y,{g:(round(float(f(g)[0]),3),f(g)[1],"placebo above",int(sum(x>=f(g)[0] for x in c)),"of",len(c)) for g in (90,100,105,120)})
if p=="twin":
    print("## cold twins: 2026 minus 2025, same first 20K"); print("all",compare(A26,A25,rng))
    for lo,hi in ((150,190),(190,210),(210,230),(230,250),(250,275),(275,310)): print(f"  proj {lo}-{hi}",compare(A26.filter(pl.col("proj").is_between(lo,hi)),A25,rng))
    for s in "MF": print("  sex",s,compare(A26.filter(pl.col("sex")==s),A25.filter(pl.col("sex")==s),rng))
    for a in ("20","30","40","50","60"): print("  age",a,compare(A26.filter(pl.col("age")==a),A25.filter(pl.col("age")==a),rng))
    for y,f in F.items():
        print("##",y,"women minus men",compare(f.filter(pl.col("sex")=="F"),f.filter(pl.col("sex")=="M"),rng))
        m=f.filter(pl.col("sex")=="M"); print("  men 20s minus 40s",compare(m.filter(pl.col("age")=="20"),m.filter(pl.col("age")=="40"),rng)); print("  men 60+ minus 40s",compare(m.filter(pl.col("age")=="60"),m.filter(pl.col("age")=="40"),rng))
        tw=pl.col("country").is_in(["TW","TPE"]); print("  visitors minus Taiwan",compare(f.filter(~tw),f.filter(tw),rng)); print("  back quarter of start minus front half",compare(f.filter(pl.col("t0")>f["t0"].quantile(.75)),f.filter(pl.col("t0")<f["t0"].median()),rng))
if p=="pair":
    from r1_pairs import pairs,two
    for y,f in F.items():
        T,P=arrays(f); s=f["sex"].to_numpy(); t,_=two(pairs(T,4,[1,2,3,4])); t=[tuple(x) for x in t]; I=set(i for q in t for i in q); f=f.with_row_index("ix"); a=f.filter(pl.col("ix").is_in(list(I))); b=f.filter(~pl.col("ix").is_in(list(I))); print(y,"pairs",len(t),"companions minus solo twins",compare(a,b,rng)); 
        for x in "MF": print("   ",x,compare(a.filter(pl.col("sex")==x),b.filter(pl.col("sex")==x),rng))
        out=[];ctl=[]
        for i,j in t:
            for m in (6,8,9):
                if abs(T[i,m]-T[j,m])>20:
                    if abs(T[i,m-1 if m!=8 else 7]-T[j,m-1 if m!=8 else 7])<=10:
                        x,z_=(i,j) if T[i,m]<T[j,m] else (j,i); out.append((P[x,m-1]/P[x,m-2 if m!=6 else 3],P[z_,m-1]/P[z_,m-2 if m!=6 else 3],s[x],s[z_])); ctl.append(np.median(P[:,m-1]/P[:,m-2 if m!=6 else 3]))
                    break
        o=np.array([(u,v) for u,v,_,_ in out]); c=np.array(ctl); print("   split leg n",len(o),"the one ahead vs own previous leg, relative to everyone %",round(100*float(np.median(o[:,0]/c)-1),1),"the one behind",round(100*float(np.median(o[:,1]/c)-1),1))
if p=="learn":
    import contextlib,io
    with contextlib.redirect_stdout(io.StringIO()): import r2_standard as S
    z=pl.read_parquet(ROOT/"cache/same_pairs.parquet"); w=z.filter("wall").with_columns(ch=(pl.col("h16")/pl.col("h1")-1)*100).filter(pl.col("ch").abs()<20)
    for lo,hi in ((-20,-2),(-2,2),(2,6),(6,20)): g=w.filter(pl.col("ch").is_between(lo,hi)); print("Taipei->Taipei, walled 2025, first half change",lo,hi,"% n",len(g),"walled again",round(g["wall6"].mean(),2),"total change s",round(g["dd"].median()),"second half s",round((g["h26"]-g["h2"]).median()))
    x=S.z.with_columns(ch=(pl.col("sbase")/pl.col("base")-1)*100).filter((pl.col("tf")>1.15)&(pl.col("ch").abs()<20))
    for lo,hi in ((-20,-2),(-2,2),(2,6),(6,20)): g=x.filter(pl.col("ch").is_between(lo,hi)); print("Taipei->Standard (real names), faded >15%, 10-20K pace change",lo,hi,"n",len(g),"faded again",round((g["sf"]>1.15).mean(),2) if len(g) else None,"total change s",round(g["dd"].median()) if len(g) else None)
    k=S.z; print("persistence by sex",{s:(len(k.filter(pl.col("sex")==s)),round(stats.spearmanr(k.filter(pl.col("sex")==s)["tf"],k.filter(pl.col("sex")==s)["sf"])[0],2)) for s in "MF"}); st=(k["base"]/k["chip_c"]*42.195).to_numpy(); s2=(k["sbase"]/k["sc"]*42.195).to_numpy(); print("start aggressiveness repeats: spearman",round(stats.spearmanr(st,s2)[0],2),"time itself",round(stats.spearmanr(k["chip_c"],k["sc"])[0],2))
if p=="signal":
    def auc(s,y): r=stats.rankdata(s); n=y.sum(); return (r[y].sum()-n*(n+1)/2)/(n*(len(y)-n))
    def feats(f,a):
        P=np.log(f.select([f"p{i}" for i in range(1,a+1)]).to_numpy()); m=P.mean(1,keepdims=True); L=np.column_stack([m,m**2,P-m]) if a>1 else np.column_stack([m,m**2]); return np.column_stack([np.ones(len(P)),L,L[:,2:]**2])
    print("## how early can the wall be seen? train on one year, test on the other. AUC")
    for tr,te in ((2025,2026),(2026,2025)):
        o={}
        for a in range(1,11):
            X,y=feats(F[tr],a),F[tr]["wall"].to_numpy(); b=np.linalg.lstsq(X,y*1.0,rcond=None)[0]; o[KM["full"][a]]=round(float(auc(feats(F[te],a)@b,F[te]["wall"].to_numpy())),3)
        print("train",tr,"test",te,o)
    print("## warning on the 20-25K road: risk by slowdown against own 15-20K")
    for y,f in F.items():
        h=((f["t6"]-f["t4"])/5/f["p4"]-1).to_numpy()*100; w=(f["p9"]>1.15*f["base"]).to_numpy(); print(y,{f"{l}-{h_}%":(round(float(w[(h>=l)&(h<h_)].mean()),2),int(((h>=l)&(h<h_)).sum())) for l,h_ in ((-5,1),(1,2),(2,3),(3,4),(4,5),(5,7),(7,10),(10,20))})
    print("## after the warning (hill loss 4-8%): ease off or press on at 25-30K?")
    for y,f in F.items():
        k=f.with_columns(h=(pl.col("t6")-pl.col("t4"))/5/pl.col("p4")-1,e=(pl.col("t8")-pl.col("t6"))/5/((pl.col("t6")-pl.col("t4"))/5)-1).filter(pl.col("h").is_between(.04,.08)&pl.col("proj").is_between(180,270)); 
        for lo,hi in ((-.2,-.03),(-.03,0),(0,.03),(.03,.07),(.07,.4)): g=k.filter(pl.col("e").is_between(lo,hi)); print(y,f"25-30K vs 20-25K {lo:+.2f}..{hi:+.2f}",len(g),"last 12.2K vs base",round((g["late"]/g["base"]).median(),3),"loss of whole race % vs base",round(100*(g["chip"]/42.195/g["base"]-1).median(),1),"wall",round(g["wall"].mean(),2))
if p=="stop":
    for y,f in F.items():
        k=f.filter(((pl.col("p1")/pl.col("p3")-1).abs()<.03)).with_columns(x=(pl.col("p2")-(pl.col("p1")+pl.col("p3"))/2)*5); x=k["x"].to_numpy(); k=k.with_columns(x=pl.col("x")-float(np.median(x))); a=k.filter(pl.col("x").is_between(60,300)&(pl.col("proj")<300)); b=k.filter(pl.col("x").abs()<20); print(y,"stopped >60 s vs same pace at 0-5,10-15,15-20K, after 20K",compare(a,b,rng,.01,("p1","p3","p4"))); print("   stop seconds median",round(a["x"].median()))
    print("## tracker table: train 2025+2026, minutes to add to the half-way projection (median, 80% range)")
    for y,f in F.items():
        h=(f["h1"]*2/60).to_numpy(); q=(f["h1"]/21.0975*42.195/60).to_numpy(); c=f["chip"].to_numpy()/60
        print(y,{f"{lo//60}:{lo%60:02d}-{hi//60}:{hi%60:02d}":(tuple(np.percentile((c-q)[(q>=lo)&(q<hi)],[10,50,90]).round(0)),int(((q>=lo)&(q<hi)).sum())) for lo,hi in ((170,190),(190,210),(210,225),(225,240),(240,255),(255,270),(270,300))})
    for y in F:
        a=F[y]; g=a["gun"].to_numpy()/60; T,P=arrays(a); e=T[:,10]/60; r,_=surprise(a,10); q=e+2.195*P[:,9]/60*.95; print(y,"projected gun finish -> last 2.2K vs expected % (neg = faster)",{f"5:{int(l-300)}":ms(r[(q>=l)&(q<l+4)]) for l in range(312,346,4)})
        h=pl.read_parquet(ROOT/f"cache/half_{y}.parquet")["official"].drop_nulls().to_numpy()/60; print(y,"half finishers per 3 min",{f"{int(m//60)}:{int(m%60):02d}":int(((h>=m)&(h<m+3)).sum()) for m in range(165,204,3)})
