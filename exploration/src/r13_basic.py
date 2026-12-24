"""The basic picture of the 2026 race: numbers and three charts. findings/numbers13.json"""
import json
from r11_persona import *
src = open(ROOT / "src/r7_charts.py").read(); exec(src[src.index("from style import *"):src.index("# 61 clock")]); N = {}; Q5 = [10, 25, 50, 75, 90]
for r, y in (("full", 2026), ("full", 2025), ("half", 2026), ("half", 2025)):
    d = pl.read_parquet(ROOT / f"cache/{r}_{y}.parquet").filter(~pl.col("category").fill_null("").str.contains("輪椅")); st = d.filter(pl.col("n_mats") > 0); fi = d.filter(pl.col("official").is_not_null()); c = load(r, y); t = (c["t11" if r == "full" else "t5"] - c["t0"]).to_numpy() / 60; g = fi["official"].to_numpy() / 60
    N[f"{r}{y}"] = dict(listed=len(d), seen=len(st), finished=len(fi), clean=len(c), women=pct((fi["sex"] == "F").to_numpy()), foreign=pct(~fi["country"].is_in(["TW", "TPE"]).to_numpy()), gun_median=hms(60 * np.median(g)), chip=[hms(60 * v) for v in np.percentile(t, Q5)], wait_median=hms(np.median(c["t0"].to_numpy()))); print(r, y, N[f"{r}{y}"])
d = G(2026); t = d["cm"].to_numpy(); s = d["sex"].to_numpy()
for l, k in (("all", s == s), ("M", s == "M"), ("F", s == "F")): print(l, k.sum(), "chip", [hms(60 * v) for v in np.percentile(t[k], Q5)], "sub3/3:30/4/5", [pct(t[k] < v) for v in (180, 210, 240, 300)], "wall", pct(d["wall"].to_numpy()[k]), "neg", pct(d["neg"].to_numpy()[k]), "half split diff median", round(float(np.median(((d["h2"] - d["h1"]) / 60).to_numpy()[k])), 1))
print("clean 2025: chip median", hms(60 * np.median(G(2025)["cm"].to_numpy())), "wall", pct(G(2025)["wall"].to_numpy()), "neg", pct(G(2025)["neg"].to_numpy()))
h = load("half", 2026); ht = ((h["t5"] - h["t0"]) / 60).to_numpy(); print("half sub 1:30/1:45/2:00/2:30", [pct(ht < v) for v in (90, 105, 120, 150)], {x: hms(60 * np.median(ht[(h["sex"] == x).to_numpy()])) for x in "MF"}, len(h))
P = np.diff(C_(2026), axis=1) / L; mp = np.median(P, 0); print("median pace by leg", [hms(60 * v) for v in mp])
print(pl.read_parquet(ROOT / "cache/full_2026.parquet").filter(pl.col("official").is_not_null() & ~pl.col("country").is_in(["TW", "TPE"]))["country"].value_counts(sort=True).head(6).rows())
R = [dict(g=SX, x=int(b), n=int(((t[s == z] // 10) * 10 == b).sum())) for z, SX in (("M", "男生"), ("F", "女生")) for b in range(130, 360, 10)]; N["hist"] = R
save(alt.Chart(D(R)).mark_bar().encode(x=alt.X("x:Q", bin=alt.Bin(binned=True, step=10), title="晶片時間（每格 10 分鐘）", axis=alt.Axis(grid=False, values=list(range(150, 361, 30)), labelExpr="floor(datum.value/60)+':'+format(datum.value%60,'02')")), x2="x2:Q", y=alt.Y("n:Q", stack=True, title="人數", axis=alt.Axis(tickCount=5)), color=lg(["男生", "女生"], [C26, C25])).transform_calculate(x2="datum.x+10"), "111-times", "最多人在 3:50–4:00 之間完賽", f"乾淨樣本 {len(t):,} 人，中位數 {hms(60*np.median(t))}", w=760)
R = []
for z, SX in (("M", "男生"), ("F", "女生")):
    for a in AG: v = d.filter((pl.col("sex") == z) & (pl.col("age") == a))["cm"].to_numpy(); q = np.percentile(v, [25, 50, 75]); R.append(dict(p=f"{SX} {a} 幾歲" if a != "60" else f"{SX} 60 歲以上", g=SX, lo=q[0], m=q[1], hi=q[2], t=hms(60 * q[1])[:4], n=len(v)))
N["age"] = R; b = alt.Chart(D(R)).encode(y=alt.Y("p:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False))); ax = alt.X("lo:Q", title="晶片時間", scale=alt.Scale(domain=[190, 310]), axis=alt.Axis(values=[210, 240, 270, 300], labelExpr="floor(datum.value/60)+':'+format(datum.value%60,'02')"))
save(b.mark_bar(height=12, cornerRadius=6, opacity=.35).encode(x=ax, x2="hi:Q", color=lg(["男生", "女生"], [C26, C25])) + b.mark_point(filled=True, size=130, opacity=1).encode(x="m:Q", color="g:N") + b.mark_text(dy=-15, **TX).encode(x="m:Q", text="t:N"), "112-age", "男生 30 和 40 幾歲最快，女生是 40 幾歲", "圓點是中位數，橫條是中間一半的人（2026 全馬）", h=430)
R = []
for l, lo, hi in PACE:
    k = d["proj"].is_between(lo, hi, closed="left").to_numpy(); nm = {"<3:15": "3:15 內", ">4:45": "4:45 以上"}.get(l, l.replace("-", "–")); [R.append(dict(g=nm, x=float((K[i] + K[i + 1]) / 2), v=float(np.median(P[k, i])))) for i in range(11)]
N["course"] = R; ds = ["3:15 內", "3:15–3:45", "3:45–4:15", "4:15–4:45", "4:45 以上"]
save(alt.Chart(D(R)).mark_line(point=alt.OverlayMarkDef(size=50), strokeWidth=2.5).encode(x=alt.X("x:Q", title="公里（每段的中點）", scale=alt.Scale(domain=[0, 42.2]), axis=alt.Axis(grid=False, values=[0, 10, 20, 30, 40])), y=alt.Y("v:Q", title="每公里配速（分）", scale=alt.Scale(domain=[4, 8.2], reverse=True), axis=alt.Axis(labelExpr="floor(datum.value)+':'+format(round(datum.value%1*60),'02')", tickCount=5)), color=alt.Color("g:N", sort=ds, scale=alt.Scale(domain=ds, range=["#0b2f5e", "#2a78d6", "#86b6ec", "#f3a683", "#eb6834"]), legend=alt.Legend(title=None, orient="top", columns=5))), "113-course", "每一組在 20K 之後都變慢，慢的人掉得更多", "每段配速的中位數，依 5–20K 配速換算的完賽時間分組（2026 全馬）", w=760)
json.dump(N, open(ROOT / "findings/numbers13.json", "w"), ensure_ascii=False, indent=1, default=float); print([(r["p"], r["t"], r["n"]) for r in N["age"]]); print([(r["g"], round(r["x"], 1), hms(60 * r["v"])) for r in N["course"]])
