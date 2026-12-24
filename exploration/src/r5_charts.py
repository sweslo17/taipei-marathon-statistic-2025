"""Deep-dive charts. Numbers go to findings/numbers5.json."""
import json, sys
sys.argv = ["x", "none"]
from r5_break import *
from style import *
from r1_pairs import pairs, two
N = {}; T_ = dict(fontSize=14, font=FONT, color=INK); pc = lambda v, d=0: f"{v:.{d}%}"
C3 = ["#2a78d6", "#eb6834", "#00a884"]
LATE = pl.max_horizontal(*[pl.col(f"p{i}") for i in (8, 9, 10, 11)]) > 1.25 * pl.col("base")  # wall after the 26.8K mat, no overlap with the predictors
# 41 forest
def diff(a, b, cols=("p1", "p2", "p3", "p4")):
    i, j = twins(a, b, .01, cols); u, v = a["bad"].to_numpy()[i], b["bad"].to_numpy()[j]; d = u - v; bs = [d[rng.integers(len(d), size=len(d))].mean() for _ in range(800)]; lo, hi = np.percentile(bs, [2.5, 97.5]); ta, tb = a["rest"].to_numpy()[i], b["rest"].to_numpy()[j]; return dict(n=len(i), a=u.mean(), b=v.mean(), v=100 * d.mean(), lo=100 * lo, hi=100 * hi, median_min=(np.median(ta) - np.median(tb)) / 60)
rows = []
def add(lab, y, r): rows.append(dict(lab=lab, y=str(y), **r))
for y, f in S.items():
    m = f.filter(pl.col("sex") == "M"); tw = pl.col("country").is_in(["TW", "TPE"]); g = F[y]; T = g.select([f"t{i}" for i in range(12)]).to_numpy(); bibs = np.array(g["bib"].to_list()); t, _ = two(pairs(T, 4, [1, 2, 3, 4])); c = list({bibs[i] for q in t for i in q})
    k = f.filter((pl.col("p1") / pl.col("p3") - 1).abs() < .03).with_columns(x=(pl.col("p2") - (pl.col("p1") + pl.col("p3")) / 2) * 5); k = k.with_columns(x=pl.col("x") - k["x"].median()); r = rng.random(len(f)) < .5
    add("女生（對男生）", y, diff(f.filter(pl.col("sex") == "F"), m)); add("20 幾歲男生（對 40 幾歲）", y, diff(m.filter(pl.col("age") == "20"), m.filter(pl.col("age") == "40"))); add("60 歲以上男生（對 40 幾歲）", y, diff(m.filter(pl.col("age") == "60"), m.filter(pl.col("age") == "40")))
    add("國外跑者（對台灣）", y, diff(f.filter(~tw), f.filter(tw))); add("有人同行（對獨自跑）", y, diff(f.filter(pl.col("bib").is_in(c) & pl.col("fin")), f.filter(~pl.col("bib").is_in(c) & pl.col("fin")))); add("最晚起跑的 1/4（對前半）", y, diff(f.filter(pl.col("t0") > f["t0"].quantile(.75)), f.filter(pl.col("t0") < f["t0"].median())))
    add("5–10K 停過一下（對沒停）", y, diff(k.filter(pl.col("x").is_between(60, 300) & (pl.col("proj") < 300)), k.filter(pl.col("x").abs() < 20), ("p1", "p3", "p4"))); add("隨機分兩半（對照）", y, diff(f.filter(pl.Series(r)), f.filter(pl.Series(~r))))
N["forest"] = rows; b = alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, ticks=False, domain=False)), yOffset="y:N", color=Y())
save(alt.Chart(D([{"v": 0}])).mark_rule(color="#898781").encode(x="v:Q") + b.mark_rule(strokeWidth=3).encode(x=alt.X("lo:Q", title="撞牆或退賽的比例差（百分點，線段是 95% 信賴區間）", axis=alt.Axis(tickCount=7)), x2="hi:Q") + b.mark_point(filled=True, size=110, opacity=1).encode(x="v:Q"), "41-parallel", "前 20K 完全相同，誰比較容易崩？", "每個人都和一個前 20K 配速相同的分身比較", h=430)
# 42 cold
rows = []
for lo, hi, l in ((150, 190, "3:10 內"), (190, 210, "3:10–3:30"), (210, 230, "3:30–3:50"), (230, 250, "3:50–4:10"), (250, 275, "4:10–4:35"), (275, 310, "4:35–5:10")):
    r = diff(S[2026].filter(pl.col("proj").is_between(lo, hi)), S[2025]); rows += [dict(q=l, y="2025", v=r["b"], t=pc(r["b"]), n=r["n"]), dict(q=l, y="2026", v=r["a"], t=pc(r["a"]), n=r["n"], ci=(r["lo"], r["hi"]), minutes=r["median_min"])]
N["cold"] = rows
def grouped(rows, name, title, sub, xt=None, bw=44, color=None, off="y:N", **k):
    b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title=xt, axis=alt.Axis(labelAngle=0, ticks=False)), xOffset=off, y=alt.Y("v:Q", axis=None))
    save(b.mark_bar(cornerRadiusEnd=4, width=bw).encode(color=color or Y()) + b.mark_text(dy=-9, **T_).encode(text="t:N"), name, title, sub, **k)
grouped(rows, "42-cold", "天冷幫到的，主要是跑得快的人", "前 20K 配速相同的 2025 和 2026 跑者，撞牆或退賽的比例", "5–20K 配速換算的完賽時間", bw=36)
# 43 hill
rows = []
for y, f in S.items():
    k = f.filter(pl.col("t6").is_not_null()).with_columns(h=((pl.col("t6") - pl.col("t4")) / 5 / pl.col("p4") - 1) * 100, o=((~pl.col("fin")) | LATE.fill_null(False)).cast(float)); h = k["h"].to_numpy(); b_ = k["o"].to_numpy()
    for lo, hi, l in ((-9, 3, "3% 以內"), (3, 5, "3–5%"), (5, 7, "5–7%"), (7, 10, "7–10%"), (10, 20, "10–20%")): m = (h >= lo) & (h < hi); rows.append(dict(y=str(y), q=l, v=b_[m].mean(), t=pc(b_[m].mean()), n=int(m.sum())))
N["hill"] = rows; grouped(rows, "43-hill", "25K 自我檢查：你在環東大道慢了多少？", "20–25K 比自己 15–20K 慢多少，和 26.8K 之後撞牆或退賽的比例", "20–25K 的減速")
# 44 signal
def feats(f, a):
    P = np.log(f.select([f"p{i}" for i in range(1, a + 1)]).to_numpy()); m = P.mean(1, keepdims=True); L = np.column_stack([m, m**2, P - m]) if a > 1 else np.column_stack([m, m**2]); return np.column_stack([np.ones(len(P)), L, L[:, 2:]**2])
def auc(s, y): from scipy.stats import rankdata; r = rankdata(s); n = y.sum(); return (r[y].sum() - n * (n + 1) / 2) / (n * (len(y) - n))
W = {y: f.select(o=LATE)["o"].to_numpy() for y, f in F.items()}
rows = []
for tr, te in ((2025, 2026), (2026, 2025)):
    for a in range(1, 8): b_ = np.linalg.lstsq(feats(F[tr], a), W[tr] * 1.0, rcond=None)[0]; v = auc(feats(F[te], a) @ b_, W[te]); rows.append(dict(y=str(te), km=KM["full"][a], v=v, t=pc(v)))
N["signal"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("km:Q", title="看到哪裡為止的配速（K）", scale=alt.Scale(domain=[4, 28]), axis=alt.Axis(grid=False)), y=alt.Y("v:Q", title="猜對的比例", scale=alt.Scale(domain=[.5, .9]), axis=alt.Axis(format="%", tickCount=5)), color=Y())
save(b.mark_line(strokeWidth=2) + b.mark_point(filled=True, size=70, opacity=1) + b.transform_filter("datum.y=='2026' && (datum.km==5||datum.km==15||datum.km==25)").mark_text(dy=-15, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)), "44-signal", "多早能看出誰會在 26.8K 之後撞牆？", "一個會撞牆、一個不會，只看目前配速猜出是哪一個（50% = 亂猜）。用另一年的資料訓練")
# 45 sub3 timeline
rows = []; G = (("2:53–2:59", 173, 179.5), ("3:00–3:03", 180, 183.5), ("3:04–3:10", 184, 190.5)); lab = ["5K", "10K", "15K", "20K", "半程", "25K", "26.8K", "30K", "35K", "40K", "終點"]
for l, lo, hi in G:
    for i in range(1, 12): v = np.mean([100 * (F[y].filter(pl.col("proj").is_between(lo, hi, closed="left")).select((pl.col(f"p{i}") / pl.col("base")).mean()).item() - 1) for y in F]); rows.append(dict(g=l, q=lab[i - 1], v=v))
N["sub3"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="分段終點", axis=alt.Axis(labelAngle=0, ticks=False)), y=alt.Y("v:Q", title="比自己 5–20K 慢多少（%）", axis=alt.Axis(tickCount=5)), color=alt.Color("g:N", sort=None, scale=alt.Scale(domain=[g[0] for g in G], range=["#8fb8ea", C25, "#7b7a74"]), legend=alt.Legend(title="5–20K 配速換算", orient="top", titleFontSize=13)))
save(b.mark_line(strokeWidth=2.5) + b.mark_point(filled=True, size=60, opacity=1), "45-sub3", "追破三的人，25K 就開始比別人掉得多", "各組平均配速的變化，兩年平均")
# 46 margin
rows = []
for g, l in ((180, "破三"), (210, "破 3:30"), (240, "破四")):
    for d in range(0, 16, 2):
        o = [(f["chip"].fill_null(1e9).to_numpy() < g * 60) & f["fin"].to_numpy() for f in S.values()]; q = [g - f["proj"].to_numpy() for f in S.values()]; v = np.concatenate([a[(b_ >= d) & (b_ < d + 2)] for a, b_ in zip(o, q)]); rows.append(dict(g=l, x=d + 1, v=v.mean(), n=len(v), t=pc(v.mean()), by=[round(float(a[(b_ >= d) & (b_ < d + 2)].mean()), 2) for a, b_ in zip(o, q)]))
N["margin"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("x:Q", title="照 5–20K 配速推算，比目標快幾分鐘", axis=alt.Axis(grid=False, values=list(range(1, 16, 2)))), y=alt.Y("v:Q", title="達標比例", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%", tickCount=5)), color=alt.Color("g:N", sort=None, scale=alt.Scale(domain=["破三", "破 3:30", "破四"], range=C3), legend=alt.Legend(title=None, orient="top")))
save(b.mark_line(strokeWidth=2.5) + b.mark_point(filled=True, size=70, opacity=1) + b.transform_filter("(datum.g=='破三'&&(datum.x==1||datum.x==7))||(datum.g=='破四'&&datum.x==15)").mark_text(dy=-15, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)), "46-margin", "照著目標配速跑，多半不會達標", "依照前段配速預留的時間，最後真的達標的比例（兩年合計，退賽算沒達標）")
# 47 tracker
rows = []
for lo, hi, l in ((170, 190, "2:50–3:10"), (190, 210, "3:10–3:30"), (210, 225, "3:30–3:45"), (225, 240, "3:45–4:00"), (240, 255, "4:00–4:15"), (255, 270, "4:15–4:30"), (270, 300, "4:30–5:00")):
    v = np.concatenate([((f["chip"] - f["h1"] * 2) / 60).to_numpy()[((f["h1"] * 2 / 60) >= lo).to_numpy() & ((f["h1"] * 2 / 60) < hi).to_numpy()] for f in F.values()]); q = np.percentile(v, [10, 50, 90]); rows.append(dict(q=l, lo=q[0], v=q[1], hi=q[2], n=len(v), t=f"+{q[1]:.0f} 分", h=f"+{q[2]:.0f}"))
N["tracker"] = rows; b = alt.Chart(D(rows)).encode(y=alt.Y("q:N", sort=None, title="半程時間 × 2", axis=alt.Axis(ticks=False, domain=False)))
save(b.mark_rule(strokeWidth=6, color=C26, opacity=.3).encode(x=alt.X("lo:Q", title="實際完賽時間要再加幾分鐘"), x2="hi:Q") + b.mark_point(filled=True, size=150, color=C26, opacity=1).encode(x="v:Q") + b.mark_text(dy=-15, **T_).encode(x="v:Q", text="t:N"), "47-tracker", "親友加油對照表：半程時間乘以 2，再加幾分鐘", "點是中位數，淡色線涵蓋中間 80% 的人（兩年合計）", h=340)
json.dump(N, open(ROOT / "findings/numbers5.json", "w"), ensure_ascii=False, indent=1, default=float)
for r in N["forest"]: print(r["lab"], r["y"], r["n"], f"{r['a']:.3f} {r['b']:.3f} diff {r['v']:.1f} [{r['lo']:.1f},{r['hi']:.1f}] min {r['median_min']:.1f}")
for k in ("margin", "tracker", "cold", "hill"): print(k, [{a: (round(b, 2) if isinstance(b, float) else b) for a, b in r.items() if a not in ("t", "h")} for r in N[k]])
