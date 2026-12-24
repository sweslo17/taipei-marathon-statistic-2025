"""Data-mining pass, part 1. python r6_mine.py [cluster|pca|anomaly|predict|subgroup|missing|clock]"""
import sys, itertools, collections
from r4_lib import *
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score, r2_score
from sklearn.ensemble import HistGradientBoostingRegressor, HistGradientBoostingClassifier, IsolationForest
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.neighbors import LocalOutlierFactor
rng=np.random.default_rng(6); Y=(2025,2026)
F={y:load("full",y) for y in Y}
def shape(f): P=np.log(f.select([f"p{i}" for i in range(1,12)]).to_numpy()); w=np.diff(KM["full"]); return P-(P*w).sum(1,keepdims=True)/w.sum()
def demo(f):
    a=f["age"].cast(float).fill_null(45).to_numpy(); return np.column_stack([(f["sex"]=="F").to_numpy()*1.0,a,(~f["country"].is_in(["TW","TPE"])).to_numpy()*1.0,f["t0"].to_numpy()])
def cluster():
    X={y:shape(F[y]) for y in Y}; X={y:np.clip(x,*np.percentile(x,[.5,99.5],axis=0)) for y,x in X.items()}
    for k in range(2,9):
        m={y:KMeans(k,n_init=10,random_state=1).fit(X[y]) for y in Y}; sil=[silhouette_score(X[y],m[y].labels_,sample_size=3000,random_state=1) for y in Y]
        cross=[adjusted_rand_score(m[a].labels_,m[b].predict(X[a])) for a,b in ((2025,2026),(2026,2025))]
        N=rng.multivariate_normal(X[2026].mean(0),np.cov(X[2026].T),size=len(X[2026])); nul=silhouette_score(N,KMeans(k,n_init=5,random_state=1).fit_predict(N),sample_size=3000,random_state=1)
        print(k,"silhouette",np.round(sil,3),"gaussian null",round(nul,3),"cross-year ARI",np.round(cross,2))
    for k in (4,5):
        A=np.vstack([X[y] for y in Y]); m=KMeans(k,n_init=20,random_state=1).fit(A); o=np.argsort(m.cluster_centers_[:,9]); yr=np.repeat(Y,[len(X[y]) for y in Y]); J=pl.concat([F[y].select("sex","age","chip","year","country") for y in Y])
        for c in o:
            s=m.labels_==c; g=J.filter(pl.Series(s)); print(k,"shape %",np.round(100*(np.exp(m.cluster_centers_[c])-1)).astype(int),"share 25/26",[round(float(s[yr==y].mean()),3) for y in Y],"F",round((g["sex"]=="F").mean(),2),"median",hms(g["chip"].median()))
    for y in Y: print(y,"GMM BIC by k",{k:round(GaussianMixture(k,random_state=1,reg_covar=1e-6).fit(X[y]).bic(X[y])/1e3,1) for k in range(1,9)})
def pca():
    for y in Y:
        P=np.log(F[y].select([f"p{i}" for i in range(1,12)]).to_numpy()); C=P-P.mean(0); u,s,v=np.linalg.svd(C,full_matrices=False); print(y,"var share",np.round(s**2/(s**2).sum(),3)[:6]); 
        for i in range(4): print("  PC",i+1,np.round(v[i],2))
        S=shape(F[y]); S=S-S.mean(0); u,s,v=np.linalg.svd(S,full_matrices=False); print("  shape only",np.round(s**2/(s**2).sum(),3)[:6])
    a,b=[np.linalg.svd((lambda P:P-P.mean(0))(np.log(F[y].select([f"p{i}" for i in range(1,12)]).to_numpy())),full_matrices=False)[2] for y in Y]; print("cross-year |cos|",np.round(np.abs((a*b).sum(1))[:5],3))
    for y in Y:
        T=np.diff(F[y].select([f"t{i}" for i in range(12)]).to_numpy(),axis=1); chip=T.sum(1); r=np.log(T/chip[:,None]); print(y,"median abs error of one split x its mean share, % of chip",{f"to {KM['full'][i+1]}":round(100*float(np.median(np.abs(T[:,i]/np.exp(r[:,i].mean())/chip-1))),2) for i in range(11)})
def anomaly():
    for y in Y:
        X=shape(F[y]); s=IsolationForest(n_estimators=400,random_state=1).fit(X).score_samples(X); l=-LocalOutlierFactor(35).fit(X).negative_outlier_factor_; top=np.argsort(s)[:80]; lt=np.argsort(-l)[:80]; dl=100*np.diff(X,axis=1); print(y,"overlap of both top 80",len(set(top)&set(lt)))
        kinds=collections.Counter()
        for i in set(top)|set(lt):
            x=X[i]; e=x-np.median(X,0); j=int(np.argmax(np.abs(e))); kinds[(["5","10","15","20","half","25","26.8","30","35","40","fin"][j],"slow" if e[j]>0 else "fast")]+=1
        print("  main odd leg",kinds.most_common(12)); d=X-np.median(X,0)
        one=[(int((d[:,j]>np.log(1.5)).sum()),int(((d[:,j]>np.log(1.5))&(np.delete(np.abs(d),j,1).max(1)<np.log(1.25))).sum())) for j in range(11)]; print("  legs >50% slower than usual, of which isolated",one); print("  legs >20% faster than usual (possible mat clock error or a short cut, NOT judged)",[int((d[:,j]<np.log(.8)).sum()) for j in range(11)])
def predict(ks=(1,2,4,5,6,8,9,10)):
    ks=[int(sys.argv[2])] if len(sys.argv)>2 else ks
    def fx(f,a): P=np.log(f.select([f"p{i}" for i in range(1,a+1)]).to_numpy()); return np.column_stack([P,demo(f)])
    par=dict(max_iter=120,learning_rate=.08,max_leaf_nodes=15,min_samples_leaf=40,random_state=1)
    for a in ks:
        o=[]
        for tr,te in ((2025,2026),(2026,2025)):
            rem=lambda f:np.log((f["t11"]-f[f"t{a}"]).to_numpy()/(42.195-KM["full"][a])/(f[f"t{a}"]-f["t0"]).to_numpy()*KM["full"][a])
            m=HistGradientBoostingRegressor(loss="absolute_error",**par).fit(fx(F[tr],a),rem(F[tr])); f=F[te]; el=(f[f"t{a}"]-f["t0"]).to_numpy(); d=42.195-KM["full"][a]; pr=el+np.exp(m.predict(fx(f,a)))*el/KM["full"][a]*d; ch=f["chip"].to_numpy(); naive=el*42.195/KM["full"][a]; rg=el*(42.195/KM["full"][a])**1.06
            cvp=cross_val_predict(HistGradientBoostingRegressor(loss="absolute_error",**par),fx(f,a),rem(f),cv=KFold(5,shuffle=True,random_state=1)); pc=el+np.exp(cvp)*el/KM["full"][a]*d
            o.append([round(float(np.median(np.abs(x-ch))/60),1) for x in (naive,rg,pr,pc)]+[round(float(np.percentile(np.abs(pc-ch),90)/60),1)])
        print("km",KM["full"][a],"median abs error min [even, Riegel, other-year model, same-year CV, CV p90] tested on 2026, 2025:",o)
    if ks!=[5]: return
    f=F[2026]; a=5; X=fx(f,a); yv=np.log(f["h2"]/f["h1"]).to_numpy(); names=["5K","10K","15K","20K","half","female","age","visitor","start"]; m=HistGradientBoostingRegressor(**par).fit(X[::2],yv[::2]); base=r2_score(yv[1::2],m.predict(X[1::2])); print("R2 fade from first half",round(base,3)); 
    from sklearn.inspection import permutation_importance; r=permutation_importance(m,X[1::2],yv[1::2],n_repeats=5,random_state=1); print({n:round(v,3) for n,v in sorted(zip(names,r.importances_mean),key=lambda t:-t[1])})
def subgroup():
    """Conjunctions of up to 3 conditions. Found in one year, tested in the other. Target: wall rate minus what pace alone predicts."""
    def prep(f):
        t=f["proj"] if "proj" in f.columns else f["base"]*42.195/60; w=f["wall"].to_numpy()*1.0; q=np.argsort(np.argsort(t.to_numpy()))*40//len(f); e=w-np.array([w[q==k].mean() for k in range(40)])[q]
        p=[f[f"p{i}"].to_numpy() for i in range(1,5)]; pr=t.to_numpy(); a=f["age"].fill_null("x"); c=f["country"]; r=p[0]/((p[1]+p[2])/2); v=np.std(np.log(np.column_stack(p[1:])),axis=1); t0=f["t0"].to_numpy()
        C={"female":(f["sex"]=="F").to_numpy(),"male":(f["sex"]=="M").to_numpy(),**{f"age{k}":(a==k).to_numpy() for k in ("20","30","40","50","60")},"HK":(c=="HK").to_numpy(),"JP":(c=="JP").to_numpy(),"visitor other":(~c.is_in(["TW","TPE","HK","JP"])).to_numpy(),"first5 fast>3%":r<.97,"first5 slow>5%":r>1.05,"20K slower than 10K >2%":p[3]/p[1]>1.02,"20K faster than 10K >1%":p[3]/p[1]<.99,"steady 5-20":v<np.percentile(v,25),"uneven 5-20":v>np.percentile(v,75),"start early":t0<np.percentile(t0,25),"start late":t0>np.percentile(t0,75),"<3:15":pr<195,"3:15-3:45":(pr>=195)&(pr<225),"3:45-4:15":(pr>=225)&(pr<255),">4:15":pr>=255}; return e,w,C
    D={y:prep(F[y]) for y in Y}; names=list(D[2025][2]); res=[]
    for k in (1,2,3):
        for c in itertools.combinations(names,k):
            m={y:np.logical_and.reduce([D[y][2][n] for n in c]) for y in Y}
            if min(m[y].sum() for y in Y)<60: continue
            s=[D[y][0][m[y]].mean()/(D[y][0].std()/m[y].sum()**.5) for y in Y]; res.append((c,s,[round(100*D[y][0][m[y]].mean(),1) for y in Y],[int(m[y].sum()) for y in Y],[round(100*D[y][1][m[y]].mean()) for y in Y]))
    print("tested",len(res)); lim=3.9; g=[r for r in res if r[1][0]*r[1][1]>0 and min(map(abs,r[1]))>lim]; print("pass |z|>3.9 in both years, same sign",len(g))
    A=np.array([r[1] for r in res]); print("corr of z across years",round(np.corrcoef(A.T)[0,1],2))
    for sg in (1,-1):
        print("\nMORE walls" if sg>0 else "\nFEWER walls")
        for r in sorted((r for r in g if r[1][0]*sg>0),key=lambda r:-min(abs(x) for x in r[2]))[:14]: print("  ",r[0],"excess pts 25/26",r[2],"wall % ",r[4],"n",r[3])
    # interactions: 2-way excess beyond the sum of the parts
    one={r[0][0]:r[2] for r in res if len(r[0])==1}; I=[(r[0],[round(r[2][j]-one[r[0][0]][j]-one[r[0][1]][j],1) for j in (0,1)],r[3]) for r in res if len(r[0])==2]; print("\ninteractions (same sign, largest smaller side)"); [print("  ",x) for x in sorted((x for x in I if x[1][0]*x[1][1]>0),key=lambda x:-min(map(abs,x[1])))[:12]]
def missing():
    for race in ("full","half"):
        n=len(KM[race])-1
        for y in Y:
            d=pl.read_parquet(ROOT/f"cache/{race}_{y}.parquet"); 
            if (race,y)==("full",2025): d=d.filter(~pl.col("on10ms"))
            d=d.filter(pl.col("official").is_not_null()); M=np.column_stack([d[f"t{i}"].is_null().to_numpy() for i in range(n+1)]); print(race,y,"finishers",len(d),"missed by mat %",np.round(100*M.mean(0),2),"mats missed per runner",dict(collections.Counter(M[:,1:n].sum(1).tolist())))
            p=M[:,1:n].mean(0); e2=1-np.prod(1-p)-sum(p[i]*np.prod(np.delete(1-p,i)) for i in range(len(p))); print("   two or more: seen",round(float((M[:,1:n].sum(1)>1).mean()),4),"expected if independent",round(float(e2),4))
            full=[f"t{i}" for i in range(n+1)]; j=int(np.argmax(p))+1; t=d[f"t{j-1}"].to_numpy(); ok=~np.isnan(t.astype(float)); t=t[ok]; mm=M[ok,j]; h=np.floor(t/60).astype(int); cnt=collections.Counter(h.tolist()); dens=np.array([cnt[x] for x in h]); q=np.quantile(dens,[0,.25,.5,.75,1]); print("   worst mat",KM[race][j],"miss rate by crowd per minute quartile",[round(100*float(mm[(dens>=q[i])&(dens<=q[i+1])].mean()),2) for i in range(4)],"by sex",[round(100*float(M[(d['sex']==s).to_numpy(),j].mean()),2) for s in "MF"])
def clock():
    """Same place, different clock time. Remove pace and leg effects, look at what is left by wall-clock time."""
    for y in Y:
        f=F[y].filter(pl.col("base").is_between(230,430)); T,P=arrays(f); K=KM["full"]; rows=[]
        for a in range(5,11):
            s,_=surprise(f,a); mid=(T[:,a]+T[:,a+1])/2/60; rows.append(np.column_stack([np.full(len(s),a),mid,s]))
        R=np.vstack(rows); print(y,"surprise % by minutes after the gun (rows: leg end; columns 10-min bins 90..350)"); B=np.arange(90,350,20)
        for a in range(5,11):
            r=R[R[:,0]==a]; print("  ",f"{K[a]:>5}-{K[a+1]}",[("%.1f"%r[(r[:,1]>=b)&(r[:,1]<b+20),2].mean() if ((r[:,1]>=b)&(r[:,1]<b+20)).sum()>60 else ".") for b in B])
        print("   all legs",[("%.2f"%R[(R[:,1]>=b)&(R[:,1]<b+20),2].mean()) if ((R[:,1]>=b)&(R[:,1]<b+20)).sum()>100 else "." for b in B])
        # start time as a shift: runners with the same splits so far but 5+ min later on the clock
globals()[sys.argv[1]]()
