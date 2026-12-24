"""Pace twins: a runner of group A against the nearest runner of group B with the same first 20K."""
from r4_lib import *
from scipy.spatial import cKDTree
def twins(a,b,tol=.01,cols=("p1","p2","p3","p4")):
    XA,XB=(np.log(d.select(cols).to_numpy()) for d in (a,b)); d,i=cKDTree(XB).query(XA,1,p=np.inf); k=d<tol; return np.where(k)[0],i[k]
def compare(a,b,rng,tol=.01,cols=("p1","p2","p3","p4"),B=600):
    """A minus B: time after 20K (s), wall rate. Bootstrap over A. The pace gap left over is reported."""
    i,j=twins(a,b,tol,cols); ra,rb=((d["t11"]-d["t4"]).to_numpy() for d in (a,b)); wa,wb=(d["wall"].to_numpy()*1.0 for d in (a,b)); d=ra[i]-rb[j]; w=wa[i]-wb[j]; g=((a["t4"]-a["t0"]).to_numpy()[i]-(b["t4"]-b["t0"]).to_numpy()[j])
    s=[rng.integers(len(i),size=len(i)) for _ in range(B)]; q=lambda v,f:tuple(np.percentile([f(v[x]) for x in s],[2.5,97.5]).round(3))
    return dict(n=len(i),of=len(a),distinct_b=len(set(j.tolist())),median_s=round(float(np.median(d))),ci=tuple(int(x) for x in q(d,np.median)),mean_s=round(float(d.mean())),wall_a=round(float(wa[i].mean()),3),wall_b=round(float(wb[j].mean()),3),wall_ci=q(w,np.mean),first20_gap_s=round(float(np.median(g)),1))
