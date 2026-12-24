"""Pairs: consecutive or near runners who stay within 4 s at the first four mats."""
from common import *
from collections import Counter
rng=np.random.default_rng(1)
def pairs(T,tol,mats):
    o=np.argsort(T[:,mats[0]]); out=[]; S=T[o]
    for a in range(len(S)):
        b=a+1
        while b<len(S) and S[b,mats[0]]-S[a,mats[0]]<=tol:
            if all(abs(S[a,m]-S[b,m])<=tol for m in mats): out.append((o[a],o[b]))
            b+=1
    return out
def two(p):
    c=Counter(x for q in p for x in q); return [q for q in p if c[q[0]]==1 and c[q[1]]==1],c
for y in (2025,2026) if __name__=="__main__" else ():
    f=load("full",y); T=f.select([f"t{i}" for i in range(12)]).to_numpy(); sex=f["sex"].to_numpy(); chip=f["chip"].to_numpy()
    p=pairs(T,4,[1,2,3,4]); two_,c=two(p); print("==",y,"links",len(p),"pure pairs",len(two_),"people in groups>2",sum(v>1 for v in c.values()))
    # null: shuffle paces: use start-time+path of a random runner with the same t1 bin (swap later legs)
    n=[]; 
    for _ in range(3):
        S=T.copy(); o=np.argsort(T[:,1]); leg=np.diff(T[:,1:],axis=1)
        for k in range(leg.shape[1]):
            blk=np.arange(len(o)).reshape(-1)//10; perm=np.lexsort((rng.random(len(o)),blk)); leg[o,k]=leg[o[perm],k]
        S[:,2:]=T[:,[1]]+np.cumsum(leg,axis=1); n.append(len(two(pairs(S,4,[1,2,3,4]))[0]))
    print("  null pairs (legs mixed among neighbours)",n)
    kinds={"MM":[],"MF":[],"FF":[]}
    for a,b in two_: kinds["".join(sorted((sex[a],sex[b]),reverse=True)) if sex[a]!=sex[b] else sex[a]*2].append((a,b)) if sex[a]==sex[b] else kinds["MF"].append((a,b))
    for k,v in kinds.items():
        if not v: continue
        e=np.array([[abs(T[a,m]-T[b,m])<=4 for m in range(5,12)] for a,b in v]); alive=np.cumprod(e,axis=1).mean(0)
        fin=np.array([abs(T[a,11]-T[b,11]) for a,b in v]); sameStart=np.mean([abs(T[a,0]-T[b,0])<=4 for a,b in v])
        print("  ",k,len(v),"together until mat5..11",alive.round(2),"finish within 4s",round((fin<=4).mean(),2),"start together",round(sameStart,2),"base",hms(np.median([f['base'][int(a)] for a,b in v])))
        if k=="MF":
            fa=[(a,b) if sex[a]=="F" else (b,a) for a,b in v]; sp=[(T[a,11]-T[b,11]) for a,b in fa if abs(T[a,11]-T[b,11])>30]; print("     when split at finish: woman ahead",round(np.mean(np.array(sp)<0),2),len(sp))
    w=f["wall"].to_numpy(); ind=np.array([i for q in two_ for i in q]); m=np.zeros(len(T),bool); m[ind]=True
    # compare wall rate to matched singles (same sex, base within 3s, start within 60 s)
    b=f["base"].to_numpy(); r=[];q=[]
    for i in ind:
        k=np.where((sex==sex[i])&(abs(b-b[i])<3)&~m)[0]
        if len(k): r.append(w[i]); q.append(w[k].mean())
    print("  wall: paired",round(np.mean(r),3),"matched single",round(np.mean(q),3))
