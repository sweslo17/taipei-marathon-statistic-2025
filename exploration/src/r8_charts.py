"""Charts of round 8 (second-order questions, 2026). Numbers go to findings/numbers8.json."""
import json, re
from r8_second import *
src = open(ROOT / "src/r7_charts.py").read(); exec(src[src.index("from style import *"):src.index("# 61 clock")])
N = {}; one = lambda c: alt.value(c); f = F(2026)
# 71 what each leg still tells once the others are known
Lb = ["0–5", "5–10", "10–15", "15–20", "半程–25", "26.8–30", "30–35", "35–40", "40–終點"]; rows = []
for y in YRS:
    P = np.log(F(y).select([f"p{i}" for i in (1, 2, 3, 4, 6, 8, 9, 10, 11)]).to_numpy()); Q = np.linalg.inv(np.cov(P.T)); d = np.sqrt(np.diag(Q)); R = -Q / np.outer(d, d); rows += [dict(y=y, a=Lb[i], b=Lb[j], v=float(R[i, j]), t=f"{R[i,j]:.2f}".replace("-0.00", "0.00")) for i in range(9) for j in range(9) if i < j]
N["partial"] = rows; b = alt.Chart(D([r for r in rows if r["y"] == 2026])).encode(x=alt.X("b:N", sort=Lb, title="後面的路段（K）", axis=alt.Axis(labelAngle=0, ticks=False, domain=False)), y=alt.Y("a:N", sort=Lb, title="前面的路段（K）", axis=alt.Axis(ticks=False, domain=False)))
save(b.mark_rect(stroke=BG, strokeWidth=3).encode(color=alt.Color("v:Q", scale=alt.Scale(domain=[0, .6], range=["#eef3fa", "#1b5cab"], clamp=True), legend=None)) + b.mark_text(font=FONT, fontSize=13).encode(text="t:N", color=alt.condition("datum.v>0.3", alt.value("#fff"), alt.value(MUTE))), "71-relay", "馬拉松像接力賽：每一段只聽上一段的話", "知道其他所有路段之後，兩段配速還剩多少關聯（偏相關，0 = 沒有新資訊，2026）", w=720, h=360)
# 72 paradox
rows = []; o = ["兩段都穩", "有小警訊", "警報：慢 9% 以上"]
for y in YRS:
    P = F(y).select([f"p{i}" for i in range(1, 12)]).to_numpy(); c = P[:, 7:].max(1) > 1.25 * P[:, 1:4].mean(1); s = P[:, 5] / P[:, 3] - 1; t = P[:, 3] / P[:, 1] - 1; calm = (s <= .032) & (t <= .024); al = s > .093
    for lab, w in (("所有跑者", np.ones(len(c), bool)), ("後來大崩的人", c)):
        a = 0.
        for g, m in zip(o, (calm, ~calm & ~al, al)): v = float((m & w).sum() / w.sum()); rows.append(dict(y=y, q=lab, g=g, y0=a, y1=a + v, ym=a + v / 2, t=f"{v:.0%}", n=int((m & w).sum()), rate=float(c[m].mean()))); a += v
N["paradox"] = rows; b = alt.Chart(D([r for r in rows if r["y"] == 2026])).encode(y=alt.Y("q:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelFontSize=15)))
save(b.mark_bar(size=62, stroke=BG, strokeWidth=2).encode(x=alt.X("y0:Q", axis=None), x2="y1:Q", color=lg(o, ["#d9d8d1", "#8fbbee", C25])) + b.mark_text(font=FONT, fontSize=16, color=INK).encode(x="ym:Q", text="t:N"), "72-paradox", "三分之二的大崩，來自 25K 沒響警報的人", "依半程–25K 比 15–20K 慢多少分組（2026，大崩 = 26.8K 後曾慢 25% 以上）", w=760, h=210)
# 73 rule
rows = []; from sklearn.ensemble import HistGradientBoostingRegressor as HB; from scipy.spatial import cKDTree
Ca, Cb = C_(2025), C_(2026); Pb = np.diff(Cb, axis=1) / L
for i, j, q in ((5, 4, "半程"), (6, 5, "25K"), (8, 7, "30K")):
    Rk = 42.195 - K[i]; t = Cb[:, 11]; leg = (Cb[:, i] - Cb[:, j]) / (K[i] - K[j]); X = lambda C: np.diff(C[:, :i + 1], axis=1) / L[:i]; ml = HB(loss="absolute_error", max_iter=200, learning_rate=.05, random_state=0).fit(X(Ca), (Ca[:, 11] - Ca[:, i]) / Rk).predict(X(Cb)) * Rk + Cb[:, i]
    for g, e in (("照全程平均配速", Cb[:, i] * 42.195 / K[i]), ("機器學習（用 2025 訓練）", ml), ("只看剛跑完那一段", Cb[:, i] + Rk * leg)): v = float(np.median(abs(e - t))); rows.append(dict(q=q, g=g, v=v, t=f"{v:.1f}", in5=float((abs(e - t) < 5).mean()), late=float(np.median(t - e))))
N["rule"] = rows; bars(rows, "73-rule", "一行算式，打平機器學習", "預測完賽時間的誤差中位數（分鐘，越低越準，2026 晶片時間）", bw=46, color=lg(["照全程平均配速", "機器學習（用 2025 訓練）", "只看剛跑完那一段"], [GREY, "#8fbbee", C26]), w=760)
# 74 half against full
h = load("half", 2026); rows = []
for l, lo, hi in (("5:00 內", 0, 300), ("5:00–5:40", 300, 340), ("5:40–6:20", 340, 380), ("6:20 以上", 380, 999)):
    a, b_ = (d.filter(pl.col("p2").is_between(lo, hi)) for d in (h, f)); i, j = twins(a, b_, .01, ("p1", "p2")); mn = float(np.median((b_["t4"] - b_["t0"]).to_numpy()[j]) / 60)
    for g, d, ix in (("半馬跑者", a, i), ("全馬跑者", b_, j)): v = float(((d["p4"] / d["p2"]).to_numpy()[ix] > 1.1).mean()); rows.append(dict(q=l, g=g, v=v, t=f"{v:.0%}", n=len(i), minutes=mn))
N["tele"] = rows; bars(rows, "74-tele", "同樣配速、同樣時間，半馬的人反而先掉", "前 10K 配速相同的人，15–20K 比自己 5–10K 慢 10% 以上的比例（依 5–10K 配速分組，2026）", bw=48, color=lg(["半馬跑者", "全馬跑者"], [C25, C26]), w=760)
# 75 hazard
rows = []
for y in YRS:
    A, _ = adj(y); T = C_(y); S = A[:, 4:] > np.log(1.1); ev = S.any(1); k = S.argmax(1); on = np.where(ev, (T[np.arange(len(T)), k + 4] + T[np.arange(len(T)), k + 5]) / 2, np.inf); end = T[:, 11]
    for a in range(90, 240, 15): r = (np.minimum(on, end) > a) & (end >= a + 15); v = float((r & (on <= a + 15)).sum() / r.sum()); rows.append(dict(y=y, g=YL[y], x=a, v=v, n=int(r.sum()), t=f"{v:.0%}" if y == 2026 and a > 90 else ""))
N["hazard"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("x:Q", title="已經跑了多久", scale=alt.Scale(domain=[88, 230]), axis=alt.Axis(grid=False, values=list(range(90, 240, 15)), labelExpr="floor(datum.value/60)+':'+format(datum.value%60,'02')")), y=alt.Y("v:Q", title="接下來 15 分鐘開始掉速的機率", scale=alt.Scale(domain=[0, .17]), axis=alt.Axis(format="%", tickCount=4)), color=alt.Color("g:N", scale=W, legend=alt.Legend(title=None, orient="top")))
save(b.mark_line(strokeWidth=2.5) + b.mark_point(filled=True, size=65, opacity=1) + b.transform_filter("datum.t!=''").mark_text(dy=20, fontSize=13, font=FONT).encode(text="t:N", color=alt.value(INK)), "75-hazard", "沒有一個「撞牆時刻」，風險升上去就不下來", "還沒掉速的人，接下來 15 分鐘內第一次比原配速慢 10% 以上的機率", w=720)
# 76 hidden states
G = open(ROOT / "cache/r8d_hmm.txt").read().replace("np.float64", ""); sh = [list(map(float, re.findall(r"[\d.]+", l))) for l in G.split("share by leg")[1].split("never")[0].strip().split("\n")]; rows = []
o = ["巡航", "漏氣", "崩盤"]
for k, q in enumerate(["20–半程", "半程–25", "26.8–30", "30–35", "35–40", "40–終點"]):
    a = 0.
    for s in (2, 1, 0): v = sh[s][k]; rows.append(dict(q=q, g=o[s], y0=a, y1=a + v, ym=a + v / 2, t=f"{v:.0%}")); a += v
N["hmm"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="路段（K）", axis=alt.Axis(labelAngle=0, ticks=False)))
save(b.mark_bar(width=76, stroke=BG, strokeWidth=2).encode(y=alt.Y("y0:Q", axis=None), y2="y1:Q", color=lg(o, ["#d9d8d1", "#8fbbee", C25])) + b.mark_text(font=FONT, fontSize=14, color=INK).encode(y="ym:Q", text="t:N"), "76-states", "崩盤前，幾乎都先經過「漏氣」", "模型自己找出的三種狀態。巡航約慢 1%，漏氣約慢 8%，崩盤約慢 20%（2026）", w=720)
# 77 reserve
rows = []
for y in YRS:
    A, _ = adj(y)
    for q, lo, hi in (("慢 15–30%", .15, .3), ("慢 30–50%", .3, .5), ("慢 50% 以上", .5, 2)):
        for g, s in (("30–35K 選出來，看 35–40K", 8), ("35–40K 選出來，看最後 2.2K", 9)): e = np.expm1(A[:, s]); m = (e >= lo) & (e < hi); v = float((A[m, s + 1] - A[m, s] < np.log(.95)).mean()); rows.append(dict(y=y, q=q, g=g, v=v, t=f"{v:.0%}", n=int(m.sum())))
N["reserve"] = rows; bars([r for r in rows if r["y"] == 2026], "77-reserve", "崩得最深的人，最後 2.2K 反而最會加速", "下一段比這一段快 5% 以上的比例。灰色是對照：同樣崩、但終點還遠（2026）", bw=56, color=lg(["30–35K 選出來，看 35–40K", "35–40K 選出來，看最後 2.2K"], [GREY, C26]), w=720)
# 78 person
G = open(ROOT / "cache/r8d_person.txt").read(); nm = {"fade after 30K": "30K 後掉速", "first 5K relative": "前 5K 快慢", "drift 5-20K": "5–20K 漸快漸慢", "last 2.2K kick": "最後 2.2K 加速", "hill half-25K": "環東那段"}; rows = []
for k, q in nm.items():
    a, s = re.search(rf"^{re.escape(k)} same person r ([-\d.]+).*stranger r ([-\d.]+)", G, re.M).groups()
    for g, v in (("同一個人", a), ("同速度的陌生人", s)): rows.append(dict(q=q, g=g, v=float(v), t=f"{float(v):.2f}"))
N["person"] = rows; bars(rows, "78-person", "掉速，只有一小部分是你的「體質」", "2025 和 2026 的名次相關（1 = 完全一樣，0 = 沒有關聯，已扣掉速度的影響）", bw=44, color=lg(["同一個人", "同速度的陌生人"], [C26, GREY]), w=820)
json.dump(N, open(ROOT / "findings/numbers8.json", "w"), ensure_ascii=False, indent=1, default=float)
for k in ("paradox", "rule", "tele", "hazard", "hmm", "reserve", "person"): print(k, [{a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items() if a not in ("y0", "y1", "ym", "t")} for r in N[k]])
