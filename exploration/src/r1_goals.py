"""Round-number goals, bunching, bank of time, last 2.2K."""
from common import *
for y in (2025,2026):
    f=load("full",y); print("=====",y,len(f))
    for g in (180,195,210,225,240,270,300):
        r={}
        for k in ("chip","gun"):
            t=f[k]/60; r[k]=(int(((t>=g-3)&(t<g)).sum()),int(((t>=g)&(t<g+3)).sum()))
        print("goal",g,{k:(v,round(v[0]/max(v[1],1),2)) for k,v in r.items()},"last min",int(((f['chip']/60>=g-1)&(f['chip']/60<g)).sum()),"first min over",int(((f['chip']/60>=g)&(f['chip']/60<g+1)).sum()))
    # P(sub4) given projected finish at each mat (even pace projection on chip), margin seconds
    print("P(chip<4:00) by margin at mat (even pace), rows = margin bin in s")
    for i,km in ((5,21.0975),(8,30),(9,35),(10,40)):
        m=14400*km/42.195-(f[f"t{i}"]-f["t0"]); ok=f["chip"]<14400
        out=[]
        for a,b in ((-300,-180),(-180,-60),(-60,0),(0,60),(60,180),(180,300),(300,480),(480,720),(720,1000)):
            s=(m>=a)&(m<b); out.append((a,int(s.sum()),round(ok.filter(s).mean() or 0,2)))
        print("  km",km,out)
    # 40K: required pace for next goal vs p11/p10
    c40=f["t10"]-f["t0"]
    z=f.with_columns(need4=(14400-(pl.col("t10")-pl.col("t0")))/2.195, kick=pl.col("p11")/pl.col("p10"), rel=pl.col("p11")/pl.col("base"))
    print("needed pace at 40K for 4h -> P(success), median kick")
    for a,b in ((240,270),(270,290),(290,310),(310,330),(330,350),(350,380),(380,430),(430,500)):
        s=z.filter((pl.col("need4")>=a)&(pl.col("need4")<b)); print("  ",hms(a),len(s),"P",round((s["chip"]<14400).mean() or 0,2),"kick",round(s["kick"].median() or 0,3),"p11",hms(s["p11"].median() or 0),"p10",hms(s["p10"].median() or 0))
    # half split needed for sub-X
    for g in (180,210,240,270):
        s=f.filter((pl.col("chip")/60>=g-3)&(pl.col("chip")/60<g)); print("finish just under",g,"n",len(s),"half median",hms(s["h1"].median()),"h2-h1 median",hms(s["h2"].median()-s["h1"].median()),"neg split",round((s["h2"]<s["h1"]).mean(),3))
    print("neg split overall",round((f["h2"]<f["h1"]).mean(),3),"even±1%",round(((f["h2"]/f["h1"]-1).abs()<.01).mean(),3))
    # sexes at the goal
    for s in "MF":
        for ag in ("20","30","40","50","60"):
            t=f.filter((pl.col("sex")==s)&(pl.col("age")==ag))["chip"]/60; out=[]
            for g in (180,185,190,195,200,205,210,215,220,225,230,240,250,260,270): out.append((g,int(((t>=g-2)&(t<g)).sum()),int(((t>=g)&(t<g+2)).sum())))
            print("  ",s,ag,len(t),out)
