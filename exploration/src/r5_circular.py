"""Hill check and early signal with an outcome that starts after the 26.8K mat (no overlap with the predictor)."""
import sys; sys.argv=["x","none"]
from r5_break import *
from scipy.stats import rankdata
late=pl.max_horizontal(*[pl.col(f"p{i}") for i in (8,9,10,11)])>1.25*pl.col("base")
for y,f in S.items():
    k=f.filter(pl.col("t6").is_not_null()).with_columns(h=((pl.col("t6")-pl.col("t4"))/5/pl.col("p4")-1)*100,o=((~pl.col("fin"))|late.fill_null(False)).cast(float)); h=k["h"].to_numpy(); o=k["o"].to_numpy(); old=k["bad"].to_numpy(); print(y,"hill",{l:(round(o[m].mean(),2),"old",round(old[m].mean(),2)) for l,m in (("<3",(h>=-9)&(h<3)),("3-5",(h>=3)&(h<5)),("5-7",(h>=5)&(h<7)),("7-10",(h>=7)&(h<10)),("10-20",(h>=10)&(h<20)))})
def feats(f,a):
    P=np.log(f.select([f"p{i}" for i in range(1,a+1)]).to_numpy()); m=P.mean(1,keepdims=True); L=np.column_stack([m,m**2,P-m]) if a>1 else np.column_stack([m,m**2]); return np.column_stack([np.ones(len(P)),L,L[:,2:]**2])
def auc(s,y): r=rankdata(s); n=y.sum(); return (r[y].sum()-n*(n+1)/2)/(n*(len(y)-n))
G={y:f.with_columns(o=late) for y,f in F.items()}
for tr,te in ((2025,2026),(2026,2025)): print("test",te,{KM["full"][a]:round(float(auc(feats(G[te],a)@np.linalg.lstsq(feats(G[tr],a),G[tr]["o"].to_numpy()*1.0,rcond=None)[0],G[te]["o"].to_numpy())),3) for a in range(1,8)})
print("share of walls that appear only before 26.8K",{y:round(float(((f["wall"])&(~G[y]["o"])).sum()/f["wall"].sum()),3) for y,f in F.items()})
