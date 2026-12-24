"""Odd questions on the split times. Both years, chip pace."""
from common import *
from scipy import stats
rng=np.random.default_rng(3)
F={y:load("full",y) for y in (2025,2026)}
print("## 1 one slow leg, then back to pace (a stop?)  excess seconds of one 5K leg versus the mean of the legs on both sides")
for y,f in F.items():
    P=f.select([f"p{i}" for i in range(1,12)]).to_numpy(); sex=f["sex"].to_numpy(); legs={"5-10":(0,1,2,5),"10-15":(1,2,3,5),}
    tot=np.zeros(len(P)); out=[]
    for lab,(a,b,c,k) in legs.items():
        side=(P[:,a]+P[:,c])/2; even=abs(P[:,a]/P[:,c]-1)<.03; ex=(P[:,b]-side)*k; ex=ex-np.median(ex[even]); up=(ex>40)&(ex<240)&even; dn=(ex<-40)&(ex>-240)&even
        out.append((lab,int(even.sum()),"slow40-240",round(up[even].mean()*100,2),"fast40-240",round(dn[even].mean()*100,2),"men",round(up[even&(sex=='M')].mean()*100,2),"women",round(up[even&(sex=='F')].mean()*100,2),"median s",round(float(np.median(ex[up])),0)))
    print(y,out)
    for thr in (30,60,90):
        side=(P[:,0]+P[:,2])/2; e=abs(P[:,0]/P[:,2]-1)<.03; x=(P[:,1]-side)*5; x-=np.median(x[e]); s2=(P[:,1]+P[:,3])/2; e2=abs(P[:,1]/P[:,3]-1)<.03; x2=(P[:,2]-s2)*5; x2-=np.median(x2[e2]); print("  thr",thr,"5-10K +/-",round((x[e]>thr).mean()*100,2),round((x[e]<-thr).mean()*100,2),"10-15K +/-",round((x2[e2]>thr).mean()*100,2),round((x2[e2]<-thr).mean()*100,2))
print("## 2 tied at half on chip time: who wins, the one coming from behind or the one who led at 10K?")
for y,f in F.items():
    e=f.select((pl.col(f"t{i}")-pl.col("t0")).alias(f"e{i}") for i in range(12)).to_numpy(); o=np.argsort(e[:,5]); e=e[o]; res=[]
    for g in range(1,15):
        d5=e[g:,5]-e[:-g,5]; m=d5<=1; d10=(e[g:,2]-e[:-g,2])[m]; df=(e[g:,11]-e[:-g,11])[m]; res.append(np.c_[d10,df])
    r=np.vstack(res)
    for lo,hi in ((5,30),(30,60),(60,120),(120,400)):
        k=(abs(r[:,0])>=lo)&(abs(r[:,0])<hi); s=np.sign(r[k,0]); print(y,f"gap at 10K {lo}-{hi}s pairs",int(k.sum()),"chaser wins",round(float((np.sign(r[k,1])==-s).mean()),3),"median margin s",round(float(np.median(-s*r[k,1]))))
print("## 3 are your neighbours still there? share of runners within 10 s of you (gun clock) at 5K who are within 10 s / 60 s later")
for y,f in F.items():
    T=f.select([f"t{i}" for i in range(12)]).to_numpy(); o=np.argsort(T[:,1]); T=T[o]; A=[]
    for g in range(1,80):
        m=T[g:,1]-T[:-g,1]<=10
        if not m.any(): break
        A.append((T[g:]-T[:-g])[m])
    A=abs(np.vstack(A)); print(y,"pairs",len(A),{KM["full"][i]:(round((A[:,i]<=10).mean()*100,1),round((A[:,i]<=60).mean()*100,1)) for i in (2,4,8,11)},"median gap at finish s",round(np.median(A[:,11])))
print("## 4 contagion: correlation of the next-leg surprise between strangers, by time gap at the mat")
for y,f in F.items():
    T=f.select([f"t{i}" for i in range(12)]).to_numpy(); P=f.select([f"p{i}" for i in range(1,12)]).to_numpy(); t0=T[:,0]
    for a,lab in ((2,"10K->15K"),(4,"20K->21.1K"),(8,"30K->35K")):
        X=np.column_stack([np.ones(len(P)),np.log(P[:,:a]),np.log(P[:,:a])**2,T[:,a]/1e4,(T[:,a]/1e4)**2]); yv=np.log(P[:,a]); r=yv-X@np.linalg.lstsq(X,yv,rcond=None)[0]; r=np.clip(r,*np.percentile(r,[1,99])); o=np.argsort(T[:,a]); t=T[o]; r=r[o]; r=(r-r.mean())/r.std(); out=[]
        for lo,hi in ((0,1),(1,3),(3,10),(10,30),(30,60)):
            v=[]
            for g in range(1,260):
                d=t[g:,a]-t[:-g,a]; m=(d>=lo)&(d<hi)&(abs(t[g:,a-1]-t[:-g,a-1])>10)
                if g>5 and d.min()>hi: break
                v.append((r[g:]*r[:-g])[m])
            v=np.concatenate(v); out.append((f"{lo}-{hi}s",len(v),round(float(v.mean()),3)))
        print(y,lab,out)
print("## 5 is the wall a distance or a time? first leg >15% slower than base, by 5-20K pace")
for y,f in F.items():
    P=f.select([f"p{i}" for i in range(6,12)]).to_numpy(); b=f["base"].to_numpy(); T=f.select([f"t{i}" for i in range(12)]).to_numpy(); hit=P>1.15*b[:,None]; any_=hit.any(1); first=hit.argmax(1); mid=np.array([23,25.9,28.4,32.5,37.5,41.1]); 
    for lo,hi in ((180,210),(210,240),(240,270),(270,300)):
        m=(b*42.195/60>=lo)&(b*42.195/60<hi); k=m&any_; km=mid[first[k]]; mn=km*b[k]/60; print(y,f"{lo}-{hi}min pace",int(m.sum()),"slowed",round(any_[m].mean(),2),"onset km mean",round(km.mean(),1),"onset minutes mean",round(mn.mean()),"share by leg",np.round(np.bincount(first[k],minlength=6)/k.sum(),2).tolist())
print("## 6 watch-the-clock: finishers in the last vs first 10 s of a minute, chip")
for race in ("full","half"):
    for y in (2025,2026):
        f=load(race,y); s=(np.floor(f["chip"].to_numpy())%60); g=(np.floor(f["gun"].to_numpy())%60); m=np.floor(f["chip"].to_numpy()/60); c5=np.isin(m%5,[4,0]); a=((s>=50).sum(),(s<10).sum()); b=((s[c5&(m%5==4)]>=50).sum(),(s[c5&(m%5==0)]<10).sum()); n5=~c5|((m%5==4)&(s<50))|((m%5==0)&(s>=10)); o=((s[(m%5!=4)]>=50).sum(),(s[(m%5!=0)]<10).sum()); print(race,y,"chip :50-:59 vs :00-:09",a,"p",round(stats.binomtest(int(a[0]),int(sum(a))).pvalue,3),"around 5-min marks",b,"other minutes",o,"gun",((g>=50).sum(),(g<10).sum()))
print("## 7 perfectly even: every leg within x% of own mean pace")
for y,f in F.items():
    P=f.select([f"p{i}" for i in range(1,12)]).to_numpy(); c=(f["chip"]/42.195).to_numpy()[:,None]; mx=abs(P/c-1).max(1); L=P[:,[0,1,2,3,8,9]]; print(y,{x:int((mx<x/100).sum()) for x in (2,3,5,10)},"of",len(P),"median worst leg",round(np.median(mx)*100,1))
print("## 8 last-leg champions: who speeds up most at 40K+? by sex and age"); 
for y,f in F.items(): print(y,f.with_columns(k=pl.col("p11")/pl.col("p10")).group_by("sex").agg(pl.col("k").median(),pl.len()).sort("sex").rows(),f.with_columns(k=pl.col("p11")/pl.col("p10")).group_by("age").agg(pl.col("k").median(),pl.len()).sort("age").rows())
