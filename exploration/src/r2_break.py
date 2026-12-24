"""Try to break the round-two surprises."""
import sys
from common import *
from scipy import stats
rng=np.random.default_rng(11); F={y:load("full",y) for y in (2025,2026)}; OUT=[]
part=sys.argv[1]
if part=="match":
    exec(open(ROOT/"src/r2_standard.py").read().split("# truth test")[0])
    M=lambda c:pl.col(c).str.slice(0,1)+"*"+pl.col(c).str.slice(2); L=lambda d:d.filter(pl.col("name").str.len_chars()>=3).with_columns(k=M("name"))
    H=pl.read_parquet(ROOT/"cache/half_2025.parquet").with_columns(pl.col("name").str.strip_chars()).filter(pl.col("name").str.contains(HAN))
    am,bm=uq(L(T),["k","sex"]),uq(L(S),["k","sex"]); jm=am.join(bm,on=["k","sex"],suffix="_s").with_columns(d=pl.col("age_s").cast(int,strict=False)-pl.col("age").cast(int,strict=False),true=pl.col("name")==pl.col("name_s")).filter(pl.col("d").is_not_null())
    acc=pl.col("d").is_in([0,10]); fa=jm.filter(~pl.col("true")); ra=fa.select(acc.mean()).item(); rej=len(jm.filter(~acc)); est=rej*ra/(1-ra); a=jm.filter(acc)
    print("Standard: accepted",len(a),"really false",int((~a["true"]).sum()),"| age method estimate",round(est),"(accept rate of false pairs",round(ra,3),")")
    x=pl.read_parquet(ROOT/"cache/full_2026.parquet"); keyed=x.filter(pl.col("name").str.contains(r"^[\p{Han}\*]{3,4}$")).with_columns(k=pl.col("name")); b=uq(keyed,["k","sex"]); j2=am.join(b,on=["k","sex"],suffix="_s").with_columns(d=pl.col("age_s").cast(int,strict=False)-pl.col("age").cast(int,strict=False)).filter(pl.col("d").is_not_null()); rej=len(j2.filter(~acc)); n=len(j2.filter(acc)); est=rej*ra/(1-ra); print("Taipei x Taipei: accepted",n,"rejected",rej,"estimated false",round(est),"share",round(est/n,3)); print("second method, pool size: false per (rows x rows)",(int((~jm["true"]).sum())/len(am)/len(bm)),"-> expected false incl. age-rejected",round(int((~jm["true"]).sum())/len(am)/len(bm)*len(am)*len(b)),"observed all",len(j2))
    # same-person result re-estimated: observed = (1-f)*true + f*random pairs of same sex and compatible age
    z=pl.read_parquet(ROOT/"cache/same_pairs.parquet"); f=est/n
    A,B=F[2025].filter(pl.col("age").is_not_null()),F[2026].filter(pl.col("age").is_not_null()); G={k:g for k,g in B.group_by("sex","age")}
    def rnd(c):
        out=[]
        for s,g,h in z.select("sex","ag","h1").iter_rows():
            q=G[(s,g)][c]; out.append(q[int(rng.integers(len(q)))])
        return np.array(out)
    for ff in (f,.2,.32):
        for lab,c25,c26 in (("total","chip","chip6"),("h1","h1","h16"),("h2","h2","h26")):
            v=(z[c26]-z[c25]).to_numpy(); r=rnd({"chip":"chip","h1":"h1","h2":"h2"}[c25])-z[c25].to_numpy(); grid=np.arange(-600,601,2.0); cdf=lambda x:np.searchsorted(np.sort(x),grid)/len(x); t=(cdf(v)-ff*cdf(r))/(1-ff); print("  false share",round(ff,2),lab,"observed median",round(np.median(v)),"corrected",grid[np.argmax(np.maximum.accumulate(t)>=.5)])
        w=z["wall"].to_numpy(); w6=z["wall6"].to_numpy(); base=B["wall"].mean(); print("  repeat wall corrected",round((w6[w].mean()-ff*base)/(1-ff),3),"others",round((w6[~w].mean()-ff*base)/(1-ff),3))
    tz=ok.join(F[2025].select("bib","base","late","wall","h1"),on="bib",suffix="_c"); 
if part=="stop":
    from scipy.ndimage import median_filter
    for y,f in F.items():
        P=f.select([f"p{i}" for i in range(1,12)]).to_numpy(); T=f.select([f"t{i}" for i in range(12)]).to_numpy(); sx=f["sex"].to_numpy(); b=(f["base"]*42.195/60).to_numpy()
        for lab,a,c,d in (("5-10K",0,1,2),("10-15K",1,2,3)):
            e=abs(P[:,a]/P[:,d]-1)<.03; x=(P[:,c]-(P[:,a]+P[:,d])/2)*5; o=np.where(e)[0]; o=o[np.argsort(T[o,c])]; r=x[o]-median_filter(x[o],101,mode="nearest"); B=b[o]; S=sx[o]
            OUT+=[dict(year=y,leg=lab,band=f"{l}-{h}",v=float((r[(B>=l)&(B<h)]>60).mean()),n=int(((B>=l)&(B<h)).sum()),median_s=float(np.median(r[(r>60)&(B>=l)&(B<h)]))) for l,h in ((160,210),(210,240),(240,270),(270,330))]; row=lambda m:(int(m.sum()),round((r[m]>60).mean()*100,1),round((r[m]<-60).mean()*100,1)); k=r>60; near=np.mean([np.mean(k[max(0,i-5):i+6].sum()-1)/10 for i in np.where(k)[0]]); print(y,lab,"n, % >60s slow, % >60s fast | all",row(B>0),"men",row(S=="M"),"women",row(S=="F"),{f"{l}-{h}":row((B>=l)&(B<h)) for l,h in ((160,210),(210,240),(240,270),(270,330))},"median stop s",round(np.median(r[k])),"neighbours also slow",round(near,3))
if part=="contagion":
    for y,f in F.items():
        T=f.select([f"t{i}" for i in range(12)]).to_numpy(); P=f.select([f"p{i}" for i in range(1,12)]).to_numpy()
        for a in (3,8):
            X=np.column_stack([np.ones(len(P)),np.log(P[:,:a]),np.log(P[:,:a])**2,T[:,a]/1e4]); yv=np.log(P[:,a]); r=yv-X@np.linalg.lstsq(X,yv,rcond=None)[0]; r=np.clip(r,*np.percentile(r,[1,99])); r=(r-r.mean())/r.std(); o=np.argsort(T[:,a]); t=T[o]; q=r[o]; tog=[];st=[]
            for g in range(1,40):
                d=abs(t[g:]-t[:-g]); now=d[:,a]<=2; tg=now&(d[:,1:a]<=4).all(1); s=now&(d[:,a-1]>10); w=(q[g:]*q[:-g]); tog.append(w[tg]); st.append(w[s])
            tog,st=np.concatenate(tog),np.concatenate(st); OUT.append(dict(year=y,km=KM["full"][a],together=float(tog.mean()),n_together=len(tog),strangers=float(st.mean()),n_strangers=len(st))); se=st.std()/np.sqrt(len(st)); print(y,"from",KM["full"][a],"K: together all along r",round(tog.mean(),3),len(tog),"| strangers side by side r",round(st.mean(),4),"+/-",round(1.96*se,4),len(st))
if part=="misc":
    def inv(o):
        o=list(o); n=0
        def ms(v):
            nonlocal n
            if len(v)<2: return v
            m=len(v)//2; a,b=ms(v[:m]),ms(v[m:]); r=[];i=j=0
            while i<len(a) and j<len(b):
                if a[i]<=b[j]: r.append(a[i]);i+=1
                else: n+=len(a)-i; r.append(b[j]);j+=1
            return r+a[i:]+b[j:]
        ms(o); return n
    for y,f in F.items():
        T=f.select([f"t{i}" for i in range(12)]).to_numpy(); s=f["sex"].to_numpy(); L=[]
        for i in range(11): o=np.argsort(T[:,i]); L.append(inv(T[o,i+1]))
        print(y,"overtakes between mats, at least",sum(L),"per runner",round(2*sum(L)/len(T)),"by leg",L)
        m,w=T[s=="M"],T[s=="F"]; up=dn=0; sm,sw=m[:,5],w[:,5]
        for k in w: up+=int(((m[:,5]<k[5])&(m[:,11]>k[11])).sum()); dn+=int(((m[:,5]>k[5])&(m[:,11]<k[11])).sum())
        print(y,"after half: women pass men",up,"men pass women",dn,"ratio",round(up/dn,2),"per woman",round(up/len(w)),round(dn/len(w)))
        c=f["chip"].to_numpy()/60; print(y,"3:5x vs 4:0x one-minute",((c>=239)&(c<240)).sum(),((c>=240)&(c<241)).sum(),((c>=241)&(c<242)).sum(),"3:55-3:59",((c>=235)&(c<240)).sum(),"4:00-4:04",((c>=240)&(c<245)).sum())
        print(y,"wall by sex",f.group_by("sex").agg(pl.col("wall").mean()).sort("sex").rows())
        k=(f["p11"]/f["p10"]).to_numpy(); fd=(f["p10"]/f["base"]).to_numpy(); st_=(fd<1.05); ag=f["age"].to_numpy(); print(y,"kick, only runners who still hold pace at 35-40K",{a:(round(float(np.median(k[st_&(ag==a)])),3),int((st_&(ag==a)).sum())) for a in ("20","30","40","50","60")},{x:round(float(np.median(k[st_&(s==x)])),3) for x in "MF"})
        e=T-T[:,[0]]; o=np.argsort(e[:,5]); e=e[o]; ab=[]
        base=f["base"].to_numpy()[o]
        for g in range(1,15):
            d5=e[g:,5]-e[:-g,5]; q=(d5<=1)&(abs(e[g:,2]-e[:-g,2])>=30); sgn=np.sign((e[g:,2]-e[:-g,2])[q]); win=np.sign((e[g:,11]-e[:-g,11])[q])==-sgn; tm=e[:-g,5][q]/60; ab.append(np.c_[win,tm])
        ab=np.vstack(ab); print(y,"chaser wins by half time",{f"{l}-{h}":(round(ab[(ab[:,1]>=l)&(ab[:,1]<h),0].mean(),3),int(((ab[:,1]>=l)&(ab[:,1]<h)).sum())) for l,h in ((80,100),(100,115),(115,130),(130,160))})
import json
if OUT: json.dump(OUT,open(ROOT/f"findings/r2_{part}.json","w"),indent=1)
