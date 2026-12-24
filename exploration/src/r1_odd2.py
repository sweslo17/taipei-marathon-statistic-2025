from common import *
from collections import Counter
print("## half 2025 start readings"); a=pl.read_parquet(ROOT/"cache/half_2025.parquet"); f=a.filter(pl.col("official").is_not_null()); print(f.with_columns(z=pl.col("t0")<=0).group_by("gun_unix","z").agg(pl.len(),pl.col("t0").min(),pl.col("t0").median().alias("m"),pl.col("chip").median()/60,pl.col("bib").min(),pl.col("bib").max().alias("bmax"))); 
b=pl.read_parquet(ROOT/"cache/half_2026.parquet").filter(pl.col("official").is_not_null()); 
for n,x in (("25",f),("26",b)): print(n,x.with_columns(p=pl.col("bib").str.slice(0,3)).group_by("p").agg(pl.len(),(pl.col("t0")<=0).mean().round(2).alias("z"),(pl.col("chip").median()/60).round(1),pl.col("t0").median().round(0),(pl.col("sex")=="F").mean().round(2).alias("F")).sort("p").rows())
print("## late crossers of a closed gate, and finishing after 12:00 gun limit")
for y in (2025,2026):
    s=load("full",y,finishers=False)
    for i,cut in ((2,4680),(7,12540),(10,18720)):
        z=s.filter(pl.col(f"t{i}")>cut); print(y,KM["full"][i],"after gate",len(z),"finished",z["fin"].sum(),"max late s",round((z[f"t{i}"].max() or cut)-cut))
    g=s.filter("fin"); print("   official >5:30",(g["official"]>19800).sum(),"of them chip<=5:30",((g["official"]>19800)&(g["chip"]<=19800)).sum(),"max official",hms(g["official"].max()))
print("## finish-line crowd & exact ties"); 
for y in (2025,2026):
    f=load("full",y); c=Counter((f["gun"]//1).cast(int).to_list()); print(y,"alone in their second",sum(v==1 for v in c.values()),"max same second",max(c.values()))
print("## rank after 5K vs finish; how many people pass you before 5K / after 30K (chip even)")
for y in (2025,2026):
    f=load("full",y); T=f.select([f"t{i}" for i in range(12)]).to_numpy(); N=len(T); 
    def crossings(i,j,idx): return np.median([((T[:,i]>T[k,i])&(T[:,j]<T[k,j])).sum() for k in idx]),np.median([((T[:,i]<T[k,i])&(T[:,j]>T[k,j])).sum() for k in idx])
    ev=(f["late"]/f["base"]).to_numpy(); idx=np.where((abs(f["chip"].to_numpy()/60-240)<4))[0]; print(y,"4h runners: passed by / pass  0-5K",crossings(0,1,idx),"5-30K",crossings(1,8,idx),"30K-fin",crossings(8,11,idx)); e=idx[ev[idx]<1.01]; print("    even-paced 4h runners after 30K",len(e),crossings(8,11,e)); h=idx[ev[idx]>1.15]; print("    faded",len(h),crossings(8,11,h))
print("## near misses 4:00:00-4:00:59 chip: seconds per km short; slowest leg"); 
for y in (2025,2026):
    f=load("full",y); m=f.filter(pl.col("chip").is_between(14400,14460)); q=f.filter(pl.col("chip").is_between(14340,14400)); print(y,len(m),len(q),[round(float((m[f'p{i}']).median()-(q[f'p{i}']).median()),1) for i in range(1,12)])
print("## half goals in the last km: same test as full"); 
for y in (2025,2026):
    f=load("half",y); k=(f["p5"]/f["p4"]).to_numpy(); b=f["base"].to_numpy(); fd=(f["p4"]/f["base"]).to_numpy(); X=np.column_stack([np.ones(len(k)),b,b*b,fd,fd*fd]); ok=(k>.6)&(k<1.4)&(fd<1.5); be=np.linalg.lstsq(X[ok],k[ok],rcond=None)[0]; e=X@be; res=k-e; ex=e*f["p4"].to_numpy()
    for lab,gs in (("round",(90,100,120,150)),("placebo",(94,106,113,127,136,143))):
        A=[];B=[]
        for g in gs:
            need=(g*60-(f["t4"]-f["t0"]).to_numpy())/1.0975; r=need/ex; A+=list(res[ok&(r>.92)&(r<1)]); B+=list(res[ok&(r>1)&(r<1.05)])
        print(y,lab,"must speed up n",len(A),"%.2f%% ± %.2f"%(100*np.mean(A),196*np.std(A)/len(A)**.5),"just safe",len(B),"%.2f%%"%(100*np.mean(B)))
print("## surname / name length nonsense test 2025"); a=pl.concat([load("full",2025).select("name","chip","sex").filter(pl.col("sex")=="M")]).with_columns(s=pl.col("name").str.slice(0,1)).filter(pl.col("name").str.contains(r"^\p{Han}{2,4}$")); t=a.group_by("s").agg(pl.len(),pl.col("chip").median()/60).filter(pl.col("len")>120).sort("chip"); print(t.rows()); from scipy import stats; print(stats.kruskal(*[g["chip"].to_numpy() for _,g in a.group_by("s") if len(g)>120]))
print("## lucky bibs"); 
for y in (2025,2026):
    f=load("full",y).filter(pl.col("sex")=="M"); print(y,"has 4:",round(f.filter(pl.col("bib").str.slice(2).str.contains("4"))["wall"].mean(),3),"no 4:",round(f.filter(~pl.col("bib").str.slice(2).str.contains("4"))["wall"].mean(),3),"has 8",round(f.filter(pl.col("bib").str.slice(2).str.contains("8"))["wall"].mean(),3))
