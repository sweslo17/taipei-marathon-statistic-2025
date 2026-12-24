"""Name statistics only. No name of one person is printed: counts of groups of 20 or more."""
from common import *
from scipy import stats
rng=np.random.default_rng(5); HAN=r"^\p{Han}{3}$"
A={r:pl.read_parquet(ROOT/f"cache/{r}_2025.parquet").with_columns(pl.col("name").str.strip_chars()) for r in ("full","half")}
f=load("full",2025).with_columns(pl.col("name").str.strip_chars()).filter(pl.col("name").str.contains(HAN)); h=A["half"].filter(pl.col("name").str.contains(HAN)&pl.col("official").is_not_null())
al=pl.concat([A[r].select("name","sex") for r in A]).filter(pl.col("name").str.contains(HAN)); n=al["name"].value_counts(); print("## 1 same full name: runners",len(al),"distinct",len(n),"runners who share a full name",int(n.filter(pl.col("count")>1)["count"].sum()),"share",round(n.filter(pl.col("count")>1)["count"].sum()/len(al),3),"largest group",n["count"].max())
print("## 2 speed-like characters in the given name vs others, chip residual after sex, age")
g=f.filter(pl.col("age").is_not_null()).with_columns(r=pl.col("chip")-pl.col("chip").median().over("sex","age"),giv=pl.col("name").str.slice(1))
for lab,ch in (("speed 捷迅速飛馳奔騰駿驥馬","捷迅速飛馳奔騰駿驥馬"),("strong 強勇健壯力剛武","強勇健壯力剛武"),("calm 靜安寧慢恬","靜安寧慢恬"),("animal 龍虎豹鵬鷹馬駿","龍虎豹鵬鷹馬駿")):
    m=g["giv"].str.contains(f"[{ch}]"); x,o=g.filter(m)["r"],g.filter(~m)["r"]; print(lab,len(x),"median diff s",round(x.median()-o.median()),"p",round(stats.mannwhitneyu(x,o).pvalue,3))
print("## 3 family? same surname AND same given-name character, finishing within 2 s, vs shuffled names")
def fam(d,tcol,start=None):
    s=d.sort(tcol); t=s[tcol].to_numpy(); nm=np.array(s["name"].to_list()); sx=np.array(s["sex"].to_list()); ag=np.array([int(a) if a and a.isdigit() else -1 for a in s["age"].to_list()]) if "age" in s.columns else None
    I=[];J=[]
    for g in range(1,60):
        m=np.where(t[g:]-t[:-g]<=2)[0]
        if len(m)==0: break
        I.append(m);J.append(m+g)
    I=np.concatenate(I);J=np.concatenate(J); sur=np.array([x[0] for x in nm]); c1=np.array([x[1] for x in nm]); c2=np.array([x[2] for x in nm])
    def st(p): a,b=p[I],p[J]; ss=sur[a]==sur[b]; sib=ss&((c1[a]==c1[b])|(c2[a]==c2[b])); return ss.sum(),sib.sum()
    r=st(np.arange(len(nm))); blk=np.arange(len(nm))//200; null=[]
    for _ in range(200):
        p=np.lexsort((rng.random(len(nm)),blk)); null.append(st(p))
    null=np.array(null); print("  pairs within 2 s",len(I),"same surname",int(r[0]),"expected",round(null[:,0].mean(),1),"max of 200",null[:,0].max(),"| also a shared given character",int(r[1]),"expected",round(null[:,1].mean(),1),"max",null[:,1].max())
print("full");fam(f,"gun"); print("half");fam(h,"official")
print("## 4 most crowded given names (groups >=25 only): median chip vs own sex-age median")
gg=g.group_by("giv","sex").agg(pl.len(),pl.col("r").median()).filter(pl.col("len")>=25).sort("r"); print(gg.rows())
print("## 5 generation names: era of the given name should track age, name vs time inside one age group is noise. groups >=60 by last character")
E=g.with_columns(c=pl.col("giv").str.slice(1)); k=E.group_by("c","sex").agg(pl.len(),pl.col("r").median()).filter(pl.col("len")>=60).sort("r"); print(k.rows()); s=E.filter((pl.len().over("c","sex")>=60)&(pl.col("sex")=="M")); print("Kruskal men",stats.kruskal(*[x["r"].to_numpy() for _,x in s.group_by("c")]))
