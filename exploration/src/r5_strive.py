"""The price of chasing a round time: wall rate by projected time (5-20K pace x 42.195)."""
import sys, json
from r4_lib import *
F={y:load("full",y) for y in (2025,2026)}; rng=np.random.default_rng(8)
if sys.argv[1]=="strive":
    J={}
    for y,f in F.items():
        J[y]=((f["base"]*42.195/60).to_numpy(),f["wall"].to_numpy()*1.0,(f["h2"]/f["h1"]).to_numpy(),(f["sex"]=="M").to_numpy())
    def bump(g,ys,col=1,lo=0,hi=3.5,side=7):  # rate just beyond the goal minus the mean of both sides
        d=[];n=0
        for y in ys:
            b=J[y][0]; v=J[y][col]; m=(b>=g+lo)&(b<g+hi); L=(b>=g-side)&(b<g-.5); R=(b>=g+hi+.5)&(b<g+hi+side); d.append((v[m].mean()-(v[L].mean()+v[R].mean())/2,m.sum()));n+=m.sum()
        return sum(a*k for a,k in d)/n,n
    allg=np.arange(176,300,1.0); pl_=[g for g in allg if min(abs(g-r) for r in ROUND)>=5]
    for col,lab in ((1,"wall rate"),(2,"h2/h1")):
        c=np.array([bump(g,(2025,2026),col)[0] for g in pl_])
        for g in ROUND[:4]:
            b,n=bump(g,(2025,2026),col); print(lab,f"{g//60}:{g%60:02d}","bump",round(b,3),"n",n,"by year",[round(bump(g,(y,),col)[0],3) for y in F],"placebo mean/sd",round(c.mean(),3),round(c.std(),3),"placebo above",int((c>=b).sum()),"of",len(c))
    for y in F:
        b,w,_,s=J[y]; m=(b>=180)&(b<183.5); s1=((b>=173)&(b<179.5))|((b>=184)&(b<190.5)); print(y,"3:00-3:03 projected: walls",int(w[m].sum()),"of",m.sum(),"neighbours",int(w[s1].sum()),"of",s1.sum())
    k=[]
    for _ in range(1000):
        d=[]
        for y in F:
            b,w,_x,s=J[y]; A=w[(b>=180)&(b<183.5)]; L=w[(b>=173)&(b<179.5)]; R=w[(b>=184)&(b<190.5)]; q=lambda v:rng.choice(v,len(v)).mean(); d.append(q(A)-(q(L)+q(R))/2)
        k.append(np.mean(d))
    print("3:00 bump 95% CI",np.percentile(k,[2.5,97.5]).round(3))
if sys.argv[1]=="herd":
    for y,f in F.items():
        T,P=arrays(f); S=(f["sex"]=="F").to_numpy().astype(float); b=f["base"].to_numpy()
        for a in (3,8,9,10):
            r,_=surprise(f,a); o=np.argsort(T[:,a]); t=T[o,a]; pp=np.log(P[o,a-1]); w=(P[o,a-1]>1.25*b[o])*1.0; s=S[o]; r=r[o]; lo=np.searchsorted(t,t-10,"left"); hi=np.searchsorted(t,t+10,"right"); n=(hi-lo-1).astype(float); C=lambda v:np.r_[0.0,np.cumsum(v)]; mean=lambda v:(C(v)[hi]-C(v)[lo]-v)/np.where(n>0,n,np.nan); ok=n>=5
            X=np.column_stack([mean(pp)-pp,mean(w),mean(s)])[ok]; X=(X-X.mean(0))/np.where(X.std(0)>0,X.std(0),1); R=r[ok]; sx=s[ok]
            def go(m):
                keep=X[m].std(0)>1e-9; o_=["-"]*3; B,t_=ols(X[m][:,keep],R[m])
                for i,(b_,q) in zip(np.where(keep)[0],zip(B,t_)): o_[i]=f"{b_:+.2f} (t {q:+.1f})"
                return o_
            print(y,"after",KM["full"][a],"% per SD [slower stream, walkers, women] all",go(sx>-1),"| men",go(sx==0),"| women",go(sx==1))
if sys.argv[1]=="final":  # social facilitation in the last 2.2K
    for y,f in F.items():
        T,P=arrays(f); r,_=surprise(f,10); t=T[:,10]; o=np.sort(t); n=np.searchsorted(o,t+5)-np.searchsorted(o,t-5)-1; print(y,"kick vs expected % by others within 5 s at 40K",{l:ms(-r[(n>=a)&(n<b)]) for l,a,b in (("0-2",0,3),("3-5",3,6),("6-9",6,10),("10+",10,99))})
        c=f["chip"].to_numpy(); sec=np.sort(T[:,11]); g=np.diff(sec); print("   finish gaps <0.5 s share",round((g<.5).mean(),3),"exponential expectation",round(1-np.exp(-.5/np.median(g)*np.log(2)),3))
