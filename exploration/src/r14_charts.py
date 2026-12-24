"""Charts of the last round. Numbers in findings/numbers14.json. Reads the outputs of r14_last.py and r14_check.py."""
import json, re, ast
from r14_check import *
src = open(ROOT / "src/r7_charts.py").read(); exec(src[src.index("from style import *"):src.index("# 61 clock")]); N = {}; MF = lg(["男生", "女生"], [C26, C25])
rd = lambda f: re.sub(r"np\.\w+\(([^()]*)\)", r"\1", (ROOT / f"cache/{f}.txt").read_text())
# 121 cushion for 80%
R = []
for l in rd("r14c_goal").splitlines():
    m = re.match(r"(\d{4}) (\d:\d\d):00 ([MF]) (\d+) cushion.*\[\s*([\d.]+)\s+([\d.]+)\s*\] CI", l)
    if m: y, g, z, n, a, b_ = m.groups(); R.append(dict(y=int(y), q=f"破 {g}", g={"M": "男生", "F": "女生"}[z], v=float(b_), t=f"{float(b_):.1f}", n=int(n)))
N["goal"] = R; bars([r for r in R if r["y"] == 2026], "121-goal", "想有八成把握，半程要先快幾分鐘", "半程要比「目標時間的一半」快多少分鐘（2026，晶片時間）。破三的女生人數太少，不顯示", bw=54, color=MF)
# 122 far back
R = []; cur = None
for l in rd("r14c_back").splitlines():
    m = re.match(r"(full|half) (\d{4})", l); cur = m.groups() if m else cur; m = re.match(r"\s+(first5|chip) (\[.*\])", l)
    if m: v = ast.literal_eval(m[2])[3]; R.append(dict(q={"full": "全馬 ", "half": "半馬 "}[cur[0]] + cur[1], g={"first5": "前 5K 多花", "chip": "整場多花（晶片）"}[m[1]], v=v[0], t=f"{v[0]:.0f} 秒", lo=v[1][0], hi=v[1][1]))
N["back"] = R; bars(R, "122-back", "站太後面起跑，1 到 2 分鐘回不來", "10–15K 配速相同時，最晚起跑的四分之一比最早的四分之一多花多少（中位數）", bw=74, color=lg(["前 5K 多花", "整場多花（晶片）"], [GREY, C26]))
# 123 the finish by the clock
d = G(2026); t = d["t11"].to_numpy() + 23400; w = d["wall"].to_numpy(); R = [dict(q=CL(q), g="2026", v=float(w[k].mean()), t=f"{w[k].mean():.0%}", n=int(k.sum())) for q in range(9 * 3600, 12 * 3600 + 900, 900) for k in [(t >= q) & (t < q + 900)]]
N["clock"] = R; bars(R, "123-clock", "越晚到終點的人，撞過牆的比例越高", "每 15 分鐘抵達終點的全馬跑者中，途中撞牆的比例（2026）", xt="抵達終點的時刻", bw=40, color=alt.value(C26))
# 124 gun and chip
R = []
for l, x, off, gs in (("全馬", d, d["cm"].to_numpy() * 60, (180, 210, 240)), ("半馬", load("half", 2026), None, (90, 105, 120))):
    c = off if off is not None else (x["t5"] - x["t0"]).to_numpy(); g = x["official"].to_numpy()
    for m in gs: a = c < m * 60; b_ = a & (g >= m * 60); R.append(dict(q=f"{l}破 {hms(m*60)[:4]}", g="2026", v=float(b_.sum() / a.sum()), t=f"{b_.sum():,} 人（{b_.sum()/a.sum():.0%}）", n=int(a.sum())))
N["gun"] = R; bars(R, "124-gun", "半馬有 1,448 人：晶片破二，大會時間沒破", "晶片時間達標的人裡，大會時間沒有達標的比例（2026）", bw=70, color=alt.value(C26))
# 125 cone
R = []
for l in rd("r14_cone").splitlines():
    m = re.match(r"at ([\d.]+) .*early side ([\d.]+) ([\d.]+)", l)
    if m and float(m[1]) != 20: [R.append(dict(q="半程" if m[1] == "21.0975" else f"{float(m[1]):.0f}K", g=g, v=v, t=f"{abs(v):.0f}")) for g, v in (("可能更晚", float(m[2])), ("可能更早", -float(m[3])))]
N["cone"] = R; b = alt.Chart(D(R)).encode(x=alt.X("q:N", sort=None, title="在哪裡看錶", axis=alt.Axis(labelAngle=0, ticks=False, domain=False, orient="bottom")), y=alt.Y("v:Q", axis=None, scale=alt.Scale(domain=[-14, 31])))
save(b.mark_bar(width=48, cornerRadiusEnd=4).encode(color=lg(["可能更晚", "可能更早"], [C25, C26])) + b.transform_filter("datum.v>0").mark_text(dy=-9, **TX).encode(text="t:N") + b.transform_filter("datum.v<0").mark_text(dy=11, **TX).encode(text="t:N"), "125-cone", "跑到 30K，完賽時間才收進 11 分鐘的範圍", "預測約 4 小時完賽的人，八成機會的範圍：比預測晚或早幾分鐘（2026）", w=760)
# 126 places
R = []
for r, gs in (("full", (180, 210, 238, 270, 300)), ("half", (90, 105, 118, 135, 150))):
    x = load(r, 2026); t = ((x["t11" if r == "full" else "t5"] - x["t0"]) / 60).to_numpy(); [R.append(dict(q=("全馬 " if r == "full" else "半馬 ") + hms(m * 60)[:4], g="全馬" if r == "full" else "半馬", v=float(((t > m - 5) & (t <= m + 5)).sum() / 10), t=f"{((t > m - 5) & (t <= m + 5)).sum() / 10:.0f}")) for m in gs]
N["places"] = R; b = alt.Chart(D(R)).encode(x=alt.X("q:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, ticks=False)), y=alt.Y("v:Q", axis=None)); save(b.mark_bar(width=50, cornerRadiusEnd=4).encode(color=lg(["全馬", "半馬"], [C26, C25])) + b.mark_text(dy=-9, **TX).encode(text="t:N"), "126-places", "快一分鐘，可以前進幾名", "成績落在附近時，每一分鐘裡有多少人（2026，晶片時間）", w=860)
json.dump(N, open(ROOT / "findings/numbers14.json", "w"), ensure_ascii=False, indent=1, default=float); [print(k, [(r.get("y"), r["q"], r["g"], r["t"]) for r in v]) for k, v in N.items()]
