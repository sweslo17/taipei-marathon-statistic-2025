"""Every raw field: coverage, distinct values, type. No names or bibs are printed."""
import json, sys, collections
from pathlib import Path
R=Path(__file__).parents[2]/"data"; f=sys.argv[1]; C=collections.Counter(); D=collections.defaultdict(collections.Counter); n=0
def walk(v,p):
    if isinstance(v,dict):
        for k,w in v.items(): walk(w,f"{p}.{k}" if p else k)
    elif isinstance(v,list):
        C[p+"[]"]+=len(v)
        for w in v[:3]: walk(w,p+"[]")
    else:
        if v not in (None,"",[]): C[p]+=1
        if len(D[p])<3000: D[p][str(v)[:40]]+=1
for l in open(R/f"{f}.jsonl",encoding="utf-8"):
    r=json.loads(l); n+=1; walk(r,"")
print("==",f,n)
HIDE=("name","bib","url","id","athlete","team","unix","time","tod")
for p in D:
    k=p.split(".")
    if len(k)>3 and k[-2] not in ("-1","0","4"): continue
    top="" if any(h in k[-1].lower() for h in HIDE) and len(D[p])>40 else D[p].most_common(5)
    print(f"{p:48s} filled {C[p]/n:6.1%} distinct {len(D[p])}{'+' if len(D[p])>=3000 else ''} {top}")
