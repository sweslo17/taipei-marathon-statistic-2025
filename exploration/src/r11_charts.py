"""Charts of round 11: the persona. Numbers go to findings/numbers11.json."""
import json
from r11_persona import *
src = open(ROOT / "src/r7_charts.py").read(); exec(src[src.index("from style import *"):src.index("# 61 clock")]); N = {}
MF = lg(["男生", "女生"], [C26, C25]); D26 = G(2026); D25 = G(2025); SX = {"M": "男生", "F": "女生"}; both = {2026: D26, 2025: D25}; col = lambda d, c: d[c].to_numpy()
# 91 same slip
R = []
for y, d in both.items():
    for q, a, b in (("慢 0–3%", 0, .03), ("慢 3–6%", .03, .06), ("慢 6–9%", .06, .09), ("慢 9–12%", .09, .12)):
        for s in "MF": v = d.filter((pl.col("sex") == s) & (pl.col("slip") >= a) & (pl.col("slip") < b))["coll"]; R.append(dict(y=y, q=q, g=SX[s], v=float(v.mean()), t=f"{v.mean():.0%}", n=len(v)))
N["slip"] = R; bars([r for r in R if r["y"] == 2026], "91-slip-sex", "同樣掉速，男生後來大崩的機率約是女生的兩倍", "「半程–25K」比 15–20K 慢多少，和 26.8K 後出現慢 25% 以上路段的比例（2026）", bw=58, color=MF)
# 92 what you know
v = {}
for l in open(ROOT / "cache/r11_who.txt"): p = l.split(); v[(p[0], p[1])] = float(p[4])
R = [dict(q=q, g=g, v=v[(y, k)] - .5, t=f"{v[(y, k)]:.2f}") for q, k in (("只知道性別、年齡、國籍", "persona"), ("只知道 5–20K 配速", "pace"), ("配速＋性別、年齡、國籍", "pace_persona"), ("前 20K 的四段配速", "split20"), ("再加 25K 前的兩段", "split25")) for g, y in (("2026", "2026"), ("2025（佐證）", "2025"))]
N["who"] = R; bars(R, "92-who", "平均配速加上「你是誰」，就追平前 20K 的分段", "預測「後來會不會大崩」的準確度（AUC，0.50 = 亂猜，1.00 = 全對）。長條從 0.50 開始畫", bw=52, w=860)
# 93 map
R = []; Q = [("3:15 內", 0, 195), ("3:15–3:45", 195, 225), ("3:45–4:15", 225, 255), ("4:15–4:45", 255, 285), ("4:45 以上", 285, 999)]
for s in "MF":
    for a in AG:
        for q, lo, hi in Q:
            m = (pl.col("sex") == s) & (pl.col("age") == a) & pl.col("proj").is_between(lo, hi, closed="left"); w, w5 = D26.filter(m)["wall"], D25.filter(m)["wall"]
            if len(w) >= 30: R.append(dict(p=f"{SX[s]} {a} 幾歲" if a != "60" else f"{SX[s]} 60 歲以上", q=q, v=float(w.mean()), t=f"{w.mean():.0%}", n=len(w), v25=float(w5.mean()) if len(w5) else None, n25=len(w5)))
N["map"] = R; b = alt.Chart(D(R)).encode(x=alt.X("q:N", sort=[x[0] for x in Q], title="用 5–20K 配速換算的完賽時間", axis=alt.Axis(labelAngle=0, ticks=False, domain=False, orient="top")), y=alt.Y("p:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False)))
save(b.mark_rect(cornerRadius=3, stroke=BG, strokeWidth=3).encode(color=alt.Color("v:Q", scale=alt.Scale(range=["#e8f0fa", "#0b2f5e"], domain=[0, .55]), legend=None)) + b.mark_text(fontSize=15, font=FONT).encode(text="t:N", color=alt.condition("datum.v>0.27", alt.value("white"), alt.value(INK))), "93-map", "撞牆地圖：找到你自己那一格", "20K 後任一段比自己 5–20K 慢 25% 以上的比例（2026）。少於 30 人的格子不顯示", w=680, h=430)
# 94 two extremes
R = []
for a in AG:
    c = col(D26.filter((pl.col("sex") == "M") & (pl.col("age") == a)), "cm"); q = f"{a} 幾歲" if a != "60" else "60 歲以上"
    for g, x in (("破三", c < 180), ("超過 5 小時", c > 300)): R.append(dict(q=q, g=g, v=float(x.mean()), t=f"{x.mean():.1%}", n=len(c)))
N["extremes"] = R; bars(R, "94-young", "20 幾歲的男生最兩極：破三最多，跑超過 5 小時的也不少", "各年齡組男生的比例（晶片時間，2026）", bw=46, color=lg(["破三", "超過 5 小時"], [C26, GREY]))
# 95 stop
R = []
for y, d in both.items():
    x = d.filter((pl.col("p1") / pl.col("p3") - 1).abs() < .06).with_columns(s=(pl.col("p2") - (pl.col("p1") + pl.col("p3")) / 2) * 5 > 60)
    for q, lo, hi in Q[1:]:
        for s in "MF": z = x.filter((pl.col("sex") == s) & pl.col("proj").is_between(lo, hi, closed="left"))["s"]; R.append(dict(y=y, q=q, g=SX[s], v=float(z.mean()), t=f"{z.mean():.0%}", n=len(z)))
N["stop"] = R; bars([r for r in R if r["y"] == 2026], "95-stop", "5–10K 停一下的，男生比女生多", "5–10K 比前後兩段多花 1 分鐘以上的比例。只算前後配速一致的人（2026）", xt="用 5–20K 配速換算的完賽時間", bw=58, color=MF)
# 96 pairs, both years, by pace
from scipy.spatial import cKDTree
acc = {}
for y, d in both.items():
    T = d.select([f"t{i}" for i in range(5)]).to_numpy(); s, fin, pj = col(d, "sex"), col(d, "t11"), col(d, "proj"); i, j = np.array(sorted(cKDTree(T).query_pairs(5, p=np.inf))).T; k = np.where(s[i] != s[j], "一男一女", np.where(s[i] == "M", "兩個男生", "兩個女生")); near = abs(fin[i] - fin[j]) < 10
    for q, lo, hi in (("3:15 內", 0, 195), *Q[1:3], ("4:15 以上", 255, 999)):
        for g in ("一男一女", "兩個男生"): m = (pj[i] >= lo) & (pj[i] < hi) & (k == g); acc.setdefault((q, g), []).append((near[m].sum(), m.sum()))
R = [dict(q=q, g=g, v=sum(a for a, _ in z) / sum(b for _, b in z), n=int(sum(b for _, b in z))) for (q, g), z in acc.items()]; [r.update(v=float(r["v"]), t=f"{r['v']:.0%}") for r in R]
N["pairs"] = R; bars(R, "96-pairs", "一男一女最會一起跑到終點", "前 20K 每個檢查點都相差 5 秒內的兩個人，到終點仍相差 10 秒內的比例（兩年合計）", xt="用 5–20K 配速換算的完賽時間", bw=58, color=lg(["一男一女", "兩個男生"], [C25, C26]))
json.dump(N, open(ROOT / "findings/numbers11.json", "w"), ensure_ascii=False, indent=1, default=float)
for k in ("slip", "stop", "pairs"): print(k, [(r.get("y"), r["q"], r["g"], r["t"], r["n"]) for r in N[k]])
print("map", [(r["p"], r["q"], r["t"], r["n"], round(r["v25"] or 0, 2), r["n25"]) for r in N["map"]])
