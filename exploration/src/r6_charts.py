"""Charts of the data-mining round. Numbers go to findings/numbers6.json."""
import json, sys, re, collections
sys.argv = ["x", "none"]

src = (__import__("pathlib").Path(__file__).parent / "r6_fix.py").read_text().rsplit("globals()", 1)[0]; exec(src)
from style import *
F = {y: load("full", y) for y in (2025, 2026)}; N = {}; pc = lambda v, d=0: f"{v:.{d}%}"; TX = dict(fontSize=14, font=FONT, color=INK)
def bars(rows, name, title, sub, xt=None, bw=40, color=None, **k):
    b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title=xt, axis=alt.Axis(labelAngle=0, ticks=False, labelLimit=200)), xOffset=alt.XOffset("y:N", sort=None), y=alt.Y("v:Q", axis=None)); save(b.mark_bar(cornerRadiusEnd=4, width=bw).encode(color=color or Y_()) + b.mark_text(dy=-9, **TX).encode(text="t:N"), name, title, sub, **k)
import style; Y_ = style.Y; YRS = (2025, 2026); Y = YRS
def lines(rows, name, title, sub, xt, yt, color, lab=None, scale=None, fmt=None, vals=None, **k):
    b = alt.Chart(D(rows)).encode(x=alt.X("km:Q", title=xt, axis=alt.Axis(grid=False, **({"values": vals} if vals else {}))), y=alt.Y("v:Q", title=yt, scale=scale or alt.Scale(), axis=alt.Axis(tickCount=5, **({"format": fmt} if fmt else {}))), color=color)
    l = b.mark_line(strokeWidth=2.5) + b.mark_point(filled=True, size=70, opacity=1); save(l + b.transform_filter("datum.t!=''").mark_text(dy=-15, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)) if lab else l, name, title, sub, **k)
# 51 one leg against the finish
LEG = ["0–5", "5–10", "10–15", "15–20", "20–半程", "半程–25", "25–26.8", "26.8–30", "30–35", "35–40", "40–終點"]; rows = []
for y in YRS:
    T = np.diff(F[y].select([f"t{i}" for i in range(12)]).to_numpy(), axis=1); ch = T.sum(1); r = np.log(T / ch[:, None])
    for i in range(11): v = float(np.median(np.abs(T[:, i] / np.exp(r[:, i].mean()) / ch - 1))) * 100; rows.append(dict(y=str(y), q=LEG[i], v=v, t=f"{v:.1f}"))
N["oneleg"] = rows; bars(rows, "51-oneleg", "只看一段，就能猜出完賽時間", "用單獨一段配速推算完賽時間的誤差（%，越低越準）", "路段（K）", bw=26, w=860)
# 52 prediction error
rows = []
for a in (1, 2, 4, 5, 6, 8, 9, 10):
    o = eval(re.search(r"2026, 2025: (\[\[.*\]\])", open(ROOT / f"cache/r6_pred_{a}.txt").read()).group(1)); km = [0, 5, 10, 15, 20, 21.0975, 25, 26.8, 30, 35, 40][a]
    for lab, i in (("照目前均速推算", 0), ("機器學習模型", 3)): v = (o[0][i] + o[1][i]) / 2; rows.append(dict(g=lab, km=km, v=v, t=f"{v:.1f}" if a in (1, 5, 8) else ""))
N["predict"] = rows; cg = lambda d, c: alt.Color("g:N", sort=None, scale=alt.Scale(domain=d, range=c), legend=alt.Legend(title=None, orient="top"))
lines(rows, "52-predict", "模型再聰明，半程時還是會差 4 分鐘", "猜完賽時間的誤差中位數（分鐘），兩年平均", "看到哪裡為止（K）", "誤差（分鐘）", cg(["照目前均速推算", "機器學習模型"], [GREY, C26]), lab=1, scale=alt.Scale(domain=[0, 11]))
# 53 subgroups
rows = []
for y in YRS:
    f = F[y].with_columns(d=pl.col("p4") / pl.col("p2")); m, w = pl.col("sex") == "M", pl.col("sex") == "F"
    for lab, e in (("20 幾歲男生，已變慢", m & (pl.col("age") == "20") & (pl.col("d") > 1.02)), ("所有男生，已變慢", m & (pl.col("d") > 1.02)), ("全體", pl.lit(True)), ("所有女生，已變慢", w & (pl.col("d") > 1.02)), ("所有女生，正在加速", w & (pl.col("d") < .99))): g = f.filter(e); rows.append(dict(y=str(y), q=lab, v=g["wall"].mean(), t=pc(g["wall"].mean()), n=len(g)))
N["sub"] = rows; bars(rows, "53-subgroup", "電腦自己找出來的高風險組合", "20K 之後撞牆的比例。已變慢 = 15–20K 比 5–10K 慢 2% 以上，加速 = 快 1% 以上", w=760)
# 54 overtakes
import bisect
def inv(T, a, b):
    o = np.argsort(T[:, a], kind="stable"); L = []; c = 0
    for x in T[o, b]: k = bisect.bisect_right(L, x); c += len(L) - k; L.insert(k, x)
    return c
rows = []; tot = {}
for y in YRS:
    T = F[y].select([f"t{i}" for i in range(12)]).to_numpy(); v = np.array([inv(T, i, i + 1) for i in range(11)]); tot[y] = (int(v.sum()), float(v[0] / v.sum()), float(2 * v.sum() / len(T)))
    for i in range(11): z_ = 2 * v[i] / len(T) / (KM["full"][i + 1] - KM["full"][i]); rows.append(dict(y=str(y), q=LEG[i], v=float(z_), t=f"{z_:.0f}"))
N["swaps"] = rows; N["swaps_total"] = tot; bars(rows, "54-overtakes", "全場約一千萬次超車，四成發生在前 5K", "平均每人每公里和別人交換幾次位置（至少）", "路段（K）", bw=26, w=860)
# 55 goals
G = open(ROOT / "cache/r6c_goal.txt").read(); rows = []
for race, l, gs in (("full", "全馬", ("3:00", "3:30", "4:00", "4:30")), ("half", "半馬", ("1:30", "1:40", "1:50", "2:00"))):
    for nm, s in (("chip", "晶片時間"), ("gun", "大會時間")):
        q = re.search(rf"^{race} {nm} (.*)$", G, re.M).group(1)
        for g in gs: v = int(re.search(rf"'{g}': \('before ([+-]\d+)%", q).group(1)); p = re.search(rf"'{g}': .*?'placebo as big', ([\d.]+)\)", q).group(1); rows.append(dict(q=f"{l} {g}", y=s, v=v, t=f"{v:+d}%", placebo=float(p)))
N["goal"] = rows; bars(rows, "55-goal", "全馬破三、半馬破二，都有人潮擠在門前", "整數時間前 3 分鐘的人數，比平滑趨勢多幾 %（半馬只用 2026）", bw=36, w=860, color=alt.Color("y:N", sort=None, scale=alt.Scale(domain=["晶片時間", "大會時間"], range=[C26, GREY]), legend=alt.Legend(title=None, orient="top")))
# 56 women's advantage by distance
rows = []
for race in ("full", "half"):
    for y in YRS:
        f = F[y] if race == "full" else H(y); n = 11 if race == "full" else 5; a, b = f.filter(pl.col("sex") == "F"), f.filter(pl.col("sex") == "M"); i, j = twins(a, b, .01, ("p2", "p3")); rows.append(dict(y=str(y), race=race, km=15, v=0., n=len(i), t=""))
        for k in range(4, n + 1):
            d = (a[f"t{k}"] - a["t3"]).to_numpy()[i] - (b[f"t{k}"] - b["t3"]).to_numpy()[j]; bs = [d[rng.integers(len(d), size=len(d))].mean() for _ in range(300)]; km = KM[race][k]; rows.append(dict(y=str(y), race=race, km=km, v=float(d.mean()) / 60, median=float(np.median(d)) / 60, ci=[float(x) / 60 for x in np.percentile(bs, [2.5, 97.5])], n=len(i), t=f"{d.mean()/60:.1f} 分" if k == n and race == "full" else ""))
N["women"] = rows; lines([r for r in rows if r["race"] == "full"], "56-women", "女生的優勢，25K 之後才真正拉開", "5–15K 配速相同的男女全馬跑者，女生平均快幾分鐘（負數 = 女生較快）", "里程（K）", "女生減男生（分鐘）", Y_(), lab=1)
# 57 transitions
rows = []
for y in YRS:
    P = F[y].select([f"p{i}" for i in range(6, 12)]).to_numpy(); S_ = np.digitize(P / F[y]["base"].to_numpy()[:, None], [1.05, 1.15, 1.30])
    for s, l in enumerate(("慢 5% 以內", "慢 5–15%", "慢 15–30%", "慢 30% 以上")): m = S_[:, :-1] == s; v = float((S_[:, 1:][m] == 0).mean()); rows.append(dict(y=str(y), q=l, v=v, t=pc(v), n=int(m.sum())))
N["markov"] = rows; bars(rows, "57-markov", "掉得越深，越回不來", "這一段在某個狀態，下一段跑回原配速（慢 5% 以內）的機率", "這一段的狀態")
# 58 gap
d = raw("half", 2025).filter(pl.col("official").is_not_null()).with_columns(m=(pl.col("official") // 60), ns=pl.col("t0") <= 0).filter(pl.col("m") < 185); g = d.group_by("m", "ns").len().sort("m").with_columns(k=pl.when("ns").then(pl.lit("沒有起跑讀數")).otherwise(pl.lit("有起跑讀數"))); rows = g.select("m", "k", "len").to_dicts(); N["gap"] = dict(missing=int(d["ns"].sum()), finishers=len(d))
c = alt.Chart(D(rows)).mark_bar(width=5).encode(x=alt.X("m:Q", title="大會時間（分鐘）", axis=alt.Axis(grid=False)), y=alt.Y("len:Q", title="每分鐘完賽人數", axis=alt.Axis(tickCount=4)), color=alt.Color("k:N", scale=alt.Scale(domain=["有起跑讀數", "沒有起跑讀數"], range=[GREY, C25]), legend=alt.Legend(title=None, orient="top"))); save(c, "58-gap", "資料地雷：2025 半馬少了整塊起跑時間", "完賽 1:45 以內，以及 2:10–2:15 之間的人，幾乎都沒有起跑讀數", w=860)
json.dump(N, open(ROOT / "findings/numbers6.json", "w"), ensure_ascii=False, indent=1, default=float)
print(tot); print([(r["race"], r["y"], r["km"], round(r["v"], 2), [round(x, 2) for x in r.get("ci", [])], round(r.get("median", 0), 2), r["n"]) for r in N["women"]]); print([(r["y"], r["q"], r["t"], r["n"]) for r in N["sub"] + N["markov"]]); print([(r["q"], r["y"], r["t"], r["placebo"]) for r in N["goal"]]); print(N["predict"])
