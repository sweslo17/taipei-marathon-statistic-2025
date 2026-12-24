"""Charts of round 7. 2026 is the subject (blue). 2025 is the witness (grey). Numbers go to findings/numbers7.json."""
import json
from r7_lib import *
from r7_clock import curves
from style import *
N = {}; TX = dict(fontSize=14, font=FONT, color=INK); W = alt.Scale(domain=["2026", "2025（佐證）"], range=[C26, GREY]); YL = {2026: "2026", 2025: "2025（佐證）"}
lg = lambda dom, ran, **k: alt.Color("g:N", sort=None, scale=alt.Scale(domain=dom, range=ran), legend=alt.Legend(title=None, orient="top", labelLimit=400, columns=5), **k)
def bars(rows, name, title, sub, xt=None, bw=36, color=None, w=760, ls=200):
    d = sorted({r["g"]: 0 for r in rows}, key=[r["g"] for r in rows].index)
    b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title=xt, axis=alt.Axis(labelAngle=0, ticks=False, labelLimit=ls)), xOffset=alt.XOffset("g:N", sort=d), y=alt.Y("v:Q", axis=None))
    save(b.mark_bar(cornerRadiusEnd=4, width=bw).encode(color=color or alt.Color("g:N", scale=W, legend=alt.Legend(title=None, orient="top", labelLimit=400))) + b.mark_text(dy=-9, **TX).encode(text="t:N"), name, title, sub, w=w)
# 61 clock
SP = ["3:15 內", "3:15–3:45", "3:45–4:15", "4:15–4:45", "4:45 以上"]; SEQ = ["#0b2f5e", "#1b5cab", "#2a78d6", "#6fa8e8", "#eb6834"]; rows = []
for y in YRS:
    for l, (p, km, tt, s, n) in zip(SP, curves(y)): rows += [dict(y=y, g=l, km=float(a), min=float(b), v=float(c), n=n) for a, b, c in zip(km, tt, s)]
N["clock"] = rows; R = [r for r in rows if r["y"] == 2026]
def panel(f, t, vals): b = alt.Chart(D(R)).encode(x=alt.X(f"{f}:Q", title=t, scale=alt.Scale(zero=False), axis=alt.Axis(grid=False, values=vals)), y=alt.Y("v:Q", title="已經慢下來的比例" if f == "km" else None, axis=alt.Axis(format="%", tickCount=5)), color=lg(SP, SEQ)); return (b.mark_line(strokeWidth=2.5) + b.mark_point(filled=True, size=50, opacity=1)).properties(width=400, height=330)
save_ = alt.hconcat(panel("km", "用公里看：五條線分得很開（K）", [21, 25, 30, 35, 40]), panel("min", "用時間看：五條線靠得很近（跑了幾分鐘）", [90, 120, 150, 180, 210, 240, 270, 300]), spacing=34)
def raw_save(ch, name, title, sub):
    ch = ch.properties(title=alt.TitleParams(title, subtitle=sub, anchor="start", offset=14, fontSize=22, subtitleFontSize=14, subtitleColor=MUTE, color=INK, font=FONT, subtitleFont=FONT, subtitlePadding=6)).configure(font=FONT, background=BG, padding=22).configure_view(stroke=None).configure_axis(gridColor=GRID, domainColor="#c3c2b7", tickColor="#c3c2b7", labelColor=MUTE, titleColor=MUTE, labelFontSize=13, titleFontSize=13, titleFontWeight="normal").configure_legend(labelFontSize=14, symbolType="square"); ch.save(ROOT / "figures" / f"{name}.png", scale_factor=2)
raw_save(save_, "61-clock", "你的牆，比較像「跑了幾小時」，不是「第幾公里」", "20K 後曾比自己 5–20K 配速慢 10% 以上的比例（已扣掉賽道起伏），依前段配速換算的完賽時間分組，2026")
# 62 asymmetry
rows = []
for y in YRS:
    C = F(y).select([f"t{i}" for i in range(12)]).to_numpy(); C = (C - C[:, :1]) / 60
    for g, l in ((90, "半程 1:30"), (105, "半程 1:45"), (120, "半程 2:00"), (135, "半程 2:15")): m = abs(C[:, 5] - g) < 1.5; q = np.percentile(C[m, 11] * g / C[m, 5], [10, 50, 90]); rows.append(dict(y=y, q=l, n=int(m.sum()), med=hms(q[1] * 60), good=float(q[1] - q[0]), bad=float(q[2] - q[1])))
N["asym"] = rows; R = [dict(q=f'{r["q"]}', g=g, v=r[k] * s, t=f'{r[k]:.0f} 分') for r in rows if r["y"] == 2026 for g, k, s in (("最好的 10%：至少早這麼多", "good", -1), ("最差的 10%：至少晚這麼多", "bad", 1))]
b = alt.Chart(D(R)).encode(y=alt.Y("q:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False)), x=alt.X("v:Q", axis=None, scale=alt.Scale(domain=[-20, 26]))); c = alt.Color("g:N", sort=None, scale=alt.Scale(domain=["最好的 10%：至少早這麼多", "最差的 10%：至少晚這麼多"], range=[C26, C25]), legend=alt.Legend(title=None, orient="top", labelLimit=400))
save(b.mark_bar(size=34, cornerRadiusEnd=4).encode(color=c) + b.transform_filter("datum.v<0").mark_text(align="right", dx=-6, **TX).encode(text="t:N") + b.transform_filter("datum.v>0").mark_text(align="left", dx=6, **TX).encode(text="t:N"), "62-asym", "半程之後，驚喜很小，驚嚇很大", "半程時間相同的人，完賽時間和這群人的中位數差幾分鐘（晶片時間，2026）", w=720, h=280)
# 63 lost time
rows = []; cur = []
for y in YRS:
    A, _ = adj(y); P = F(y).select([f"p{i}" for i in range(1, 12)]).to_numpy(); T = np.clip(((P - P / np.exp(A)) * L)[:, 4:].sum(1), 0, None); o = np.sort(T)[::-1]; k = len(o) // 5; z = [o[i * k:(i + 1) * k if i < 4 else None].sum() / o.sum() for i in range(5)]
    rows += [dict(g=YL[y], q=l, v=float(v), t=f"{v:.0%}") for l, v in zip(("掉最多的 1/5", "第 2 個 1/5", "第 3 個 1/5", "第 4 個 1/5", "掉最少的 1/5"), z)]; cur.append(dict(y=y, hours=T.sum() / 3600, days=T.sum() / 86400, median_min=float(np.median(T) / 60), cut20=float(o[k] / 60), under2=float((T < 120).mean())))
N["lost"] = rows + cur; bars(rows, "63-lost", "全場掉的時間，一半以上在五分之一的人身上", "把 20K 後比自己原配速多花的時間全部加起來，看誰佔多少（已扣掉賽道起伏）", bw=48)
# 64 memory
rows = []
for y in YRS:
    P = np.log(F(y).select([f"p{i}" for i in (2, 3, 4, 6)]).to_numpy()); pj = F(y)["proj"].to_numpy(); q = np.digitize(pj, np.quantile(pj, np.linspace(0, 1, 21)[1:-1])); Rr = P.copy()
    for g in range(20): Rr[q == g] -= np.median(Rr[q == g], 0)
    d = Rr[:, 1] - Rr[:, 0]
    for l, m in (("10–15K 變快 1–4% 的人", (d < -.01) & (d > -.04)), ("10–15K 變慢 1–4% 的人", (d > .01) & (d < .04))):
        for km, v in (("10–15K", d), ("15–20K", Rr[:, 2] - Rr[:, 0]), ("半程–25K", Rr[:, 3] - Rr[:, 0])): x = 100 * float(np.median(v[m])); rows.append(dict(y=y, g=l, q=km, v=x, n=int(m.sum()), t=f"{x:+.1f}%"))
N["memory"] = rows; R = [r for r in rows if r["y"] == 2026]; b = alt.Chart(D(R)).encode(x=alt.X("q:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("v:Q", title="比自己 5–10K 慢幾 %（往下 = 變快）", scale=alt.Scale(domain=[-2.8, 2.8]), axis=alt.Axis(tickCount=5)), color=lg(["10–15K 變快 1–4% 的人", "10–15K 變慢 1–4% 的人"], [C26, C25]))
save(b.mark_line(strokeWidth=2.5) + b.mark_point(filled=True, size=80, opacity=1) + b.transform_filter("datum.v>0").mark_text(dy=-16, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)) + b.transform_filter("datum.v<0").mark_text(dy=18, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)), "64-memory", "變快會維持，變慢會長大", "和同速度的人相比，配速變化的中位數（2026）", w=640)
# 65 the 3:00 train
rows = []
for y in YRS:
    T = F(y).select([f"t{i}" for i in range(12)]).to_numpy(); x = np.array([T[:, i] - 10800 * K[i] / 42.195 for i in range(12)]).T; m = abs(x[:, 3]) < 45
    for i in (3, 4, 6, 7, 8, 9, 10, 11):
        for g, k in (("領先 45 秒以上", (x[m, i] <= -45)), ("還在車上（前後 45 秒內）", abs(x[m, i]) < 45), ("落後 45 秒以上", x[m, i] >= 45)): rows.append(dict(y=y, g=g, q=f"{K[i]:g}K" if i < 11 else "終點", v=float(k.mean()), c=int(k.sum()), t=f"{k.mean():.0%}" if k.mean() > .05 else ""))
    N[f"train_{y}"] = dict(n=int(m.sum()), under3=float((F(y)["official"].to_numpy()[m] < 10800).mean()))
N["train"] = rows; R = [r for r in rows if r["y"] == 2026]; o = ["領先 45 秒以上", "還在車上（前後 45 秒內）", "落後 45 秒以上"]
S = []
for q in dict.fromkeys(r["q"] for r in R):
    a = 0.
    for g in reversed(o): r = next(r for r in R if r["q"] == q and r["g"] == g); S.append(dict(r, y0=a, y1=a + r["v"], ym=a + r["v"] / 2)); a += r["v"]
b = alt.Chart(D(S)).encode(x=alt.X("q:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, ticks=False)))
save(b.mark_bar(width=60, stroke=BG, strokeWidth=2).encode(y=alt.Y("y0:Q", axis=None), y2="y1:Q", color=lg(o, ["#0b2f5e", C26, "#d9d8d1"])) + b.mark_text(font=FONT, fontSize=14).encode(y="ym:Q", text="t:N", color=alt.condition("datum.g=='落後 45 秒以上'", alt.value(INK), alt.value("#fff"))), "65-train", "破三列車：15K 上車 248 人，終點前大多下車了", "15K 時剛好壓在大會時間 3:00 均速線上的人，後來在哪裡（2026）", w=760)
# 66 same finish
rows = []
for y in YRS:
    C = F(y).select([f"t{i}" for i in range(12)]).to_numpy(); C = (C - C[:, :1]) / 60
    for g in (180, 210, 240, 270, 300): m = abs(C[:, 11] - g) <= 2; q = np.percentile(C[m, 5] * g / C[m, 11], [2.5, 50, 97.5]); rows.append(dict(y=y, q=f"{hms(g*60)[:-3]} 完賽", lo=float(q[0]), md=float(q[1]), hi=float(q[2]), n=int(m.sum()), even=g / 2, a=hms(q[0] * 60)[:-3], b=hms(q[2] * 60)[:-3], t=f"差 {q[2]-q[0]:.0f} 分鐘", neg=float((C[m, 11] < 2 * C[m, 5]).mean())))
N["samefin"] = rows; b = alt.Chart(D([r for r in rows if r["y"] == 2026])).encode(y=alt.Y("q:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False)))
xs = alt.Scale(domain=[80, 162]); ax = alt.Axis(values=[90, 105, 120, 135, 150], labelExpr="floor(datum.value/60)+':'+format(datum.value%60,'02')")
save(b.mark_bar(size=16, cornerRadius=8, color="#a9c8ee").encode(x=alt.X("lo:Q", scale=xs, title="半程晶片時間", axis=ax), x2="hi:Q") + b.mark_tick(thickness=3, size=28, color=C25).encode(x="even:Q") + b.mark_point(filled=True, size=130, color=C26, opacity=1).encode(x="md:Q") + b.mark_text(align="right", dx=-6, **TX).encode(x="lo:Q", text="a:N") + b.mark_text(align="left", dx=6, **TX).encode(x="hi:Q", text="b:N") + b.mark_text(dy=-17, align="left", fontSize=13, font=FONT, color=MUTE).encode(x="lo:Q", text="t:N"), "66-samefin", "一樣 4 小時完賽，半程可以差 18 分鐘", "同樣完賽時間（前後 2 分鐘內）的人，中間 95% 的半程時間。藍點 = 中位數，橘線 = 均速（2026）", w=720, h=330)
# 67 snowball
rows = []
for y in YRS:
    A, _ = adj(y); a = A[:, 6:8] @ L[6:8] / L[6:8].sum()
    for l, lo, hi in (("慢不到 2%", -.05, .02), ("慢 2–5%", .02, .05), ("慢 5–10%", .05, .1), ("慢 10–15%", .1, .15), ("慢 15–25%", .15, .25)): m = (a > lo) & (a <= hi); rows.append(dict(y=y, q=l, n=int(m.sum()), now=float(np.median(a[m])), v1=float(np.median(A[m, 8])), v2=float(np.median(A[m, 9])), worse=float((A[m, 9] > a[m] + .02).mean()), back=float((A[m, 9] < .05).mean())))
N["snow"] = rows; pc = lambda v: 100 * (np.exp(v) - 1); R = [dict(q=r["q"], g=g, v=float(pc(r[k])), t=f"{pc(r[k]):.0f}%") for r in rows if r["y"] == 2026 for g, k in (("25–30K", "now"), ("30–35K", "v1"), ("35–40K", "v2"))]
bars(R, "67-snow", "掉速不是撞一下，是一路往下掉", "依 25–30K 慢了多少分組，看同一群人接下來慢多少（比自己 5–20K 配速，中位數，2026）", bw=34, color=lg(["25–30K", "30–35K", "35–40K"], ["#a9c8ee", C26, "#0b2f5e"]), w=820)
# 68 clumps
rows = []; r8 = np.random.default_rng(3)
def ratio(t): pr = lambda t: (np.searchsorted(np.sort(t), np.sort(t) + 3, side="right") - np.arange(len(t)) - 1).sum(); return float(pr(t) / np.mean([pr(t + r8.integers(-45, 46, len(t))) for _ in range(40)]))
H26 = load("half", 2026)
for l, f, y, n in (("全馬 3 小時內", F(2026).filter(pl.col("chip") < 10800), 2026, 12), ("全馬 3:00–3:30", F(2026).filter(pl.col("chip").is_between(10800, 12600)), 2026, 12), ("全馬 3:30 以上", F(2026).filter(pl.col("chip") > 12600), 2026, 12), ("半馬（全部）", H26, 2026, 6), ("全馬 3 小時內", F(2025).filter(pl.col("chip") < 10800), 2025, 12)):
    for i in range(1, n): rows.append(dict(y=y, g=l, km=(K if n == 12 else KM["half"])[i] * 1., v=ratio(f[f"t{i}"].to_numpy()), n=len(f)))
N["clump"] = rows; dm = ["全馬 3 小時內", "全馬 3:00–3:30", "全馬 3:30 以上", "半馬（全部）"]; b = alt.Chart(D([r for r in rows if r["y"] == 2026])).encode(x=alt.X("km:Q", title="里程（K）", axis=alt.Axis(grid=False)), y=alt.Y("v:Q", title="3 秒內的同伴數 ÷ 隨機人流（1 = 沒有成團）", scale=alt.Scale(domain=[.9, 2.4]), axis=alt.Axis(tickCount=5)), color=lg(dm, ["#0b2f5e", C26, "#8fbbee", C25]))
save(b.mark_line(strokeWidth=2.5) + b.mark_point(filled=True, size=55, opacity=1), "68-clump", "跑得快的人會組團，20–25K 最緊，終點前散開", "通過每個檢查點時，前後 3 秒內的人比隨機人流多幾倍（2026）", w=720)
# 69 half against full, quicker second part
rows = []; h = H26; c = (h["chip"] / 60).to_numpy(); q2 = (((h["t5"] - h["t2"]) / 11.0975) < ((h["t2"] - h["t0"]) / 10)).to_numpy(); f = F(2026); fc = (f["chip"] / 60).to_numpy(); q3 = (f["chip"] < 2 * f["h1"]).to_numpy()
for l, lo, hi in (("最快 1/5", 0, .2), ("第 2 個 1/5", .2, .4), ("第 3 個 1/5", .4, .6), ("第 4 個 1/5", .6, .8), ("最慢 1/5", .8, 1)):
    for g, v, z in (("半馬（10K 後）", c, q2), ("全馬（半程後）", fc, q3)): a, b_ = np.quantile(v, [lo, hi]); m = (v >= a) & (v <= b_); rows.append(dict(g=g, q=l, v=float(z[m].mean()), t=f"{z[m].mean():.0%}", n=int(m.sum()), up_to=hms(60 * b_)))
N["neg"] = rows + [dict(half=float(q2.mean()), full=float(q3.mean()))]; bars(rows, "69-neg", "半馬越跑越快的人，是全馬的兩倍多", "後段平均配速比前段快的人佔多少，依完賽名次分五組（2026）", color=lg(["半馬（10K 後）", "全馬（半程後）"], [C25, C26]), bw=48, w=820)
json.dump(N, open(ROOT / "findings/numbers7.json", "w"), ensure_ascii=False, indent=1, default=float)
for k in ("asym", "lost", "memory", "train_2026", "train_2025", "samefin", "snow", "neg"): print(k, N[k])
print([(r["y"], r["g"], r["km"], round(r["v"], 2), r["n"]) for r in N["clump"]])
