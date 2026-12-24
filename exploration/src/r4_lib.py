"""Shared tools for the theory tests: surprise = next-leg log pace minus what the runner's own history predicts."""
from common import *
ROUND=[180,210,240,270,300]; HOURS=[180,240,300]; PLACEBO=[g+d for g in (180,210,240,270) for d in (7,8,12,13,17,18,22,23)]
def arrays(f):
    return f.select([f"t{i}" for i in range(12)]).to_numpy().astype(float), f.select([f"p{i}" for i in range(1,12)]).to_numpy().astype(float)
def surprise(f,a,extra=None):
    """% surprise of leg a+1 (after mat a). Positive = slower than expected."""
    T,P=arrays(f); L=np.log(P[:,:a]); L=L-L.mean(0); t=(T[:,a]-T[:,a].mean())/T[:,a].std(); t0=T[:,[0]]/300
    sx=(f["sex"]=="F").to_numpy()[:,None]*1.0; X=np.column_stack([np.ones(len(P)),L,L**2,L[:,-1]**3,t,t**2,t**3,t0,sx]+([] if extra is None else [extra]))
    v=np.log(P[:,a]); be=np.linalg.lstsq(X,v,rcond=None)[0]; r=v-X@be; lo,hi=np.percentile(r,[.5,99.5]); return 100*np.clip(r,lo,hi), np.exp(X@be)
def ms(x): x=np.asarray(x,float); return (round(float(x.mean()),2),round(1.96*float(x.std())/max(len(x),1)**.5,2),len(x)) if len(x) else (None,None,0)
def ols(X,y):
    X=np.column_stack([np.ones(len(y)),X]); b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; XtX=np.linalg.inv(X.T@X); V=XtX@(X.T*(e**2))@X@XtX; return b[1:],(b/np.sqrt(np.diag(V)))[1:]
z=lambda x:(x-np.nanmean(x))/np.nanstd(x)
