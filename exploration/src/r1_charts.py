"""Ten round-one charts. Every number is computed here, and also written to findings/numbers.json."""
import json
from common import *
from r1_pairs import pairs, two
from style import *
F = {y: load("full", y) for y in (2025, 2026)}
N = {}  # numbers for the report
# 1 recovery
rows = []; N["recover"] = {}
for y, f in F.items():
    b = f.filter(pl.col("p9") > 1.15 * pl.col("base")); r = (b["p10"] / b["base"]).to_numpy(); k = int((r < 1.05).sum()); N["recover"][y] = (len(b), k, k / len(b), float((b["p10"] > b["p9"]).mean()))
    for lo, lab in ((0, "回到原配速（差 5% 內）"), (1.05, "還慢 5–15%"), (1.15, "還慢 15–25%"), (1.25, "還慢 25–40%"), (1.40, "還慢 40% 以上")):
        hi = {0: 1.05, 1.05: 1.15, 1.15: 1.25, 1.25: 1.4, 1.4: 99}[lo]; s = float(((r >= lo) & (r < hi)).mean()); rows.append(dict(y=str(y), lab=lab, v=s, t=f"{s:.1%}"))
b = alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(labelLimit=220, ticks=False, domain=False)), yOffset="y:N", x=alt.X("v:Q", axis=None))
save(b.mark_bar(cornerRadiusEnd=4, height=20).encode(color=Y()) + b.mark_text(align="left", dx=6, fontSize=14, color=INK, font=FONT).encode(text="t:N"), "01-recovery", "掉速之後，幾乎沒有人跑得回來", "30–35K 比自己 5–20K 慢 15% 以上的跑者，接下來 35–40K 的配速")
# 2 year effect
A, B = F[2025], F[2026]; b = B.filter(pl.col("official") <= 19800); a = A.filter(pl.col("official") <= 19800); z = pl.read_parquet(ROOT / "cache/same_pairs.parquet")
d = [("所有完賽者", B["chip"].median() - A["chip"].median()), ("只算 5:30 內完賽的人", b["chip"].median() - a["chip"].median()), ("推定兩年都跑的同一批人", z["dd"].median())]
N["year"] = {k: round(v) for k, v in d} | {"n_same": len(z), "n25": len(A), "n26": len(B), "over530_26": len(B) - len(b), "over530_25": len(A) - len(a)}
rows = [dict(lab=k, v=v, t=("慢 " if v > 0 else "快 ") + f"{int(abs(round(v)))//60} 分 {int(abs(round(v)))%60} 秒", y="slow" if v > 0 else "fast") for k, v in d]
b0 = alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(labelLimit=240, ticks=False, domain=False)), x=alt.X("v:Q", axis=None, scale=alt.Scale(domain=[-230, 170])))
save(b0.mark_bar(cornerRadiusEnd=4, height=34).encode(color=alt.Color("y:N", scale=alt.Scale(domain=["slow", "fast"], range=[C25, C26]), legend=None)) + b0.transform_filter("datum.v>0").mark_text(align="left", dx=8, fontSize=15, font=FONT, color=INK).encode(text="t:N") + b0.transform_filter("datum.v<0").mark_text(align="right", dx=-8, fontSize=15, font=FONT, color=INK).encode(text="t:N") + alt.Chart(D([{"v": 0}])).mark_rule(color="#898781").encode(x="v:Q"), "02-year", "今年真的比較慢嗎？看你跟誰比", "2026 減 2025 的晶片時間差（前兩列是中位數相減，第三列是每人差值的中位數）", h=230)
# 3 habit
rows = []
for lab, m in (("去年撞牆的人", pl.col("wall")), ("去年沒撞牆的人", ~pl.col("wall"))):
    g = z.filter(m); rows.append(dict(lab=lab, v=float(g["wall6"].mean()), t=f"{g['wall6'].mean():.0%}（{len(g)} 人）")); N["habit_" + lab] = dict(n=len(g), wall26=float(g["wall6"].mean()), first_half_change_s=float((g["h16"] - g["h1"]).median()))
N["same_h1"] = float((z["h16"] - z["h1"]).median()); N["same_h2"] = float((z["h26"] - z["h2"]).median())
b0 = alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=200)), x=alt.X("v:Q", axis=None, scale=alt.Scale(domain=[0, .42])))
save(b0.mark_bar(cornerRadiusEnd=4, height=38, color=C26).encode() + b0.mark_text(align="left", dx=8, fontSize=16, font=FONT, color=INK).encode(text="t:N"), "03-habit", "去年撞牆的人，今年又撞牆的機率是別人的 2.5 倍", "推定兩年都完賽的同一批人，2026 年撞牆的比例", h=170)
# 4 stakes: kick by need
P = []
for y, f in F.items():
    k = (f["p11"] / f["p10"]).to_numpy(); el = (f["t10"] - f["t0"]).to_numpy(); fd = (f["p10"] / f["base"]).to_numpy(); bb = f["base"].to_numpy(); X = np.column_stack([np.ones(len(k)), bb, bb**2, fd, fd**2]); ok = (fd < 1.6) & (k > .6) & (k < 1.4); be = np.linalg.lstsq(X[ok], k[ok], rcond=None)[0]; e = X @ be; ex = e * f["p10"].to_numpy()
    for kind, gs in (("整數關卡（3:00、3:30、4:00…）", (180, 210, 240, 270, 300)), ("普通時間（3:07、3:22、3:37…）", (187, 202, 217, 233, 247, 262, 283))):
        for g in gs:
            r = (g * 60 - el) / 2.195 / ex; m = ok & (r > .94) & (r < 1); P += [(kind, -100 * v) for v in (k - e)[m]]
rng = np.random.default_rng(7); rows = []
for kind in dict.fromkeys(p[0] for p in P):
    v = np.array([p[1] for p in P if p[0] == kind]); q = np.percentile([rng.choice(v, len(v)).mean() for _ in range(2000)], [2.5, 97.5]); rows.append(dict(lab=kind, v=v.mean(), lo=q[0], hi=q[1], t=f"{v.mean():+.1f}%（{len(v)} 人）")); N["stakes_" + kind] = (len(v), v.mean(), *q)
b0 = alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=260)))
save(alt.Chart(D([{"v": 0}])).mark_rule(color="#898781").encode(x="v:Q") + b0.mark_rule(strokeWidth=3, color=C26).encode(x=alt.X("lo:Q", title="最後 2.2K 比預期快多少（%）", scale=alt.Scale(domain=[-2, 4])), x2="hi:Q") + b0.mark_point(filled=True, size=180, color=C26, opacity=1).encode(x="v:Q") + b0.mark_text(dy=-18, fontSize=14, font=FONT, color=INK).encode(x="v:Q", text="t:N"), "04-stakes", "目標就在眼前，也只多擠出約 11 秒", "過 40K 時還差一點、必須再快 0–6% 才達標的人（線段是 95% 信賴區間）", h=190)
# 5 hill
rows = []
for y, f in F.items():
    k = f.with_columns(b=((pl.col("base") * 42.195 / 60) / 10).floor() * 10, hill=(pl.col("t6") - pl.col("t4")) / 5 / pl.col("p4"), tr=pl.col("p4") / pl.col("p2")).filter(pl.col("b").is_between(180, 270) & pl.col("tr").is_between(.98, 1.02)).with_columns(q=((pl.col("hill").rank("ordinal").over("b") - 1) / pl.len().over("b") * 5).floor())
    for q, n, hl, s in k.group_by("q").agg(pl.len(), pl.col("hill").median(), (pl.col("p9") > 1.15 * pl.col("base")).mean().alias("s")).sort("q").iter_rows(): rows.append(dict(y=str(y), q=["幾乎沒慢", "第 2 組", "第 3 組", "第 4 組", "慢最多"][int(q)], v=s, t=f"{s:.0%}", n=n, hill=hl))
N["hill"] = rows
b0 = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="20–25K 相對於自己 15–20K 的減速程度（各配速段內分成五組）", axis=alt.Axis(labelAngle=0, ticks=False)), xOffset="y:N", y=alt.Y("v:Q", axis=None))
save(b0.mark_bar(cornerRadiusEnd=4, width=44).encode(color=Y()) + b0.mark_text(dy=-9, fontSize=14, font=FONT, color=INK).encode(text="t:N"), "05-hill", "撞牆的徵兆，在環東大道就看得到", "前 20K 配速同樣穩定的跑者，30–35K 慢 15% 以上的比例")
# 6 first 5K
rows = []
for y, f in F.items():
    k = f.with_columns(b=pl.col("base") * 42.195 / 60, v=(pl.col("p1") / pl.col("base") - 1) * 100).filter(pl.col("b").is_between(190, 270))
    for lo, hi, l in ((-30, -6, "快 6%+"), (-6, -3, "快 3–6%"), (-3, -1, "快 1–3%"), (-1, 1, "一樣"), (1, 3, "慢 1–3%"), (3, 6, "慢 3–6%"), (6, 30, "慢 6%+")):
        g = k.filter((pl.col("v") >= lo) & (pl.col("v") < hi)); rows.append(dict(y=str(y), q=l, v=float(g["wall"].mean()), n=len(g), t=f"{g['wall'].mean():.0%}"))
N["first5"] = rows
b0 = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="前 5K 相對於自己 5–20K 的配速", axis=alt.Axis(labelAngle=0, ticks=False)), y=alt.Y("v:Q", title="撞牆比例", axis=alt.Axis(format="%", tickCount=4), scale=alt.Scale(domain=[0, .65])), color=Y())
save(b0.mark_line(strokeWidth=2) + b0.mark_point(filled=True, size=80, opacity=1) + b0.transform_filter("datum.q=='慢 6%+'||(datum.q=='快 6%+'&&datum.y=='2026')").mark_text(dy=-14, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)), "06-first5k", "前 5K 跑慢了，不是壞事", "5–20K 配速換算 3:10–4:30 的跑者，依前 5K 快慢分組")
# 7 pairs
rows = []; tot = [0, 0]
for y, f in F.items():
    T = f.select([f"t{i}" for i in range(12)]).to_numpy(); s = f["sex"].to_list(); t, _ = two(pairs(T, 4, [1, 2, 3, 4])); mf = [(p, q) if s[p] == "F" else (q, p) for p, q in t if s[p] != s[q]]; g = np.array([T[p, 11] - T[q, 11] for p, q in mf]); w, m = int((g < -30).sum()), int((g > 30).sum()); tot[0] += w; tot[1] += m; N[f"pairs{y}"] = dict(mixed=len(mf), within30=int((abs(g) <= 30).sum()), woman=w, man=m)
    mm = [(p, q) for p, q in t if s[p] == s[q] == "M"]; N[f"pairs{y}"]["mm"] = len(mm)
n = sum(N[f"pairs{y}"]["mixed"] for y in F); same = sum(N[f"pairs{y}"]["within30"] for y in F)
rows = [dict(lab=l, v=v, t=f"{v} 組（{v/n:.0%}）") for l, v in (("一起到終點（30 秒內）", same), ("女生先到", tot[0]), ("男生先到", tot[1]))]
b0 = alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=220)), x=alt.X("v:Q", axis=None, scale=alt.Scale(domain=[0, max(same, *tot) * 1.25])))
save(b0.mark_bar(cornerRadiusEnd=4, height=34, color=C26) + b0.mark_text(align="left", dx=8, fontSize=15, font=FONT, color=INK).encode(text="t:N"), "07-pairs", "一男一女同行，如果走散，多半是女生先到", f"前 20K 每個計時點都相差 4 秒內的一男一女，兩年共 {n} 組", h=210)
# 8 passing for 4h runners
rows = []
for y, f in F.items():
    T = f.select([f"t{i}" for i in range(12)]).to_numpy(); ev = (f["late"] / f["base"]).to_numpy(); idx = np.where(abs(f["chip"].to_numpy() / 60 - 240) < 4)[0]
    for l, m in (("後段配速不變", ev[idx] < 1.01), ("後段慢 15% 以上", ev[idx] > 1.15)):
        e = idx[m]; ps = np.median([((T[:, 8] < T[k, 8]) & (T[:, 11] > T[k, 11])).sum() for k in e]); by = np.median([((T[:, 8] > T[k, 8]) & (T[:, 11] < T[k, 11])).sum() for k in e]); N[f"pass{y}{l}"] = (len(e), ps, by)
        rows += [dict(y=str(y), q=l, k="超過別人", v=ps, t=f"{ps:.0f}"), dict(y=str(y), q=l, k="被超過", v=-by, t=f"{by:.0f}")]
rows = [dict(r, lab=f"{r['q']}（{r['y']}）") for r in rows]; rows.sort(key=lambda r: (r["q"] != "後段配速不變", r["y"]))
b0 = alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=240)), x=alt.X("v:Q", axis=None, scale=alt.Scale(domain=[-900, 760])))
save(b0.mark_bar(cornerRadiusEnd=4, height=28).encode(color=alt.Color("k:N", scale=alt.Scale(domain=["被超過", "超過別人"], range=[C25, C26]), legend=alt.Legend(title=None, orient="top"))) + b0.transform_filter("datum.v>0").mark_text(align="left", dx=6, fontSize=14, font=FONT, color=INK).encode(text="t:N") + b0.transform_filter("datum.v<=0").mark_text(align="right", dx=-6, fontSize=14, font=FONT, color=INK).encode(text="t:N"), "08-passing", "30K 後只要不變慢，就會超過幾百人", "晶片時間 4 小時前後 4 分鐘的跑者，30K 到終點超過和被超過的人數（中位數）", h=230)
# 9 age
rows = []
for y, f in F.items():
    k = f.filter((pl.col("sex") == "M") & (pl.col("base") * 42.195 / 60).is_between(190, 270))
    for ag in ("20", "30", "40", "50", "60"):
        g = k.filter(pl.col("age") == ag); rows.append(dict(y=str(y), q={"60": "60+"}.get(ag, f"{ag}–{int(ag)+9}"), v=float(g["wall"].mean()), n=len(g), t=f"{g['wall'].mean():.0%}"))
N["age"] = rows
b0 = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="年齡組（男生）", axis=alt.Axis(labelAngle=0, ticks=False)), xOffset="y:N", y=alt.Y("v:Q", axis=None))
save(b0.mark_bar(cornerRadiusEnd=4, width=44).encode(color=Y()) + b0.mark_text(dy=-9, fontSize=14, font=FONT, color=INK).encode(text="t:N"), "09-age", "最會撞牆的是 20 幾歲，不是 60 歲", "5–20K 配速換算 3:10–4:30 的男生，撞牆的比例")
# 10 away
rows = []
for y, f in F.items():
    t = f.with_columns(tw=pl.col("country").is_in(["TW", "TPE"]), b=((pl.col("base") * 42.195 / 60) / 10).floor() * 10).filter(pl.col("b").is_between(180, 290)); g = t.group_by("b", "sex", "tw").agg(pl.len(), (pl.col("h2") < pl.col("h1")).mean().alias("neg")); j = g.filter("tw").join(g.filter(~pl.col("tw")), on=["b", "sex"], suffix="_o"); w = j["len_o"]
    for l, c in (("台灣跑者", "neg"), ("國外跑者", "neg_o")): v = float((j[c] * w).sum() / w.sum()); rows.append(dict(y=str(y), q=l, v=v, t=f"{v:.0%}", n=int(w.sum())))
N["away"] = rows
b0 = alt.Chart(D(rows)).encode(x=alt.X("y:N", title=None, axis=alt.Axis(labelAngle=0, ticks=False)), xOffset=alt.XOffset("q:N", sort=None), y=alt.Y("v:Q", axis=None))
save(b0.mark_bar(cornerRadiusEnd=4, width=60).encode(color=alt.Color("q:N", sort=None, scale=alt.Scale(domain=["台灣跑者", "國外跑者"], range=[C25, C26]), legend=alt.Legend(title=None, orient="top"))) + b0.mark_text(dy=-9, fontSize=15, font=FONT, color=INK).encode(text="t:N"), "10-away", "後半馬跑得比前半快的人，國外跑者比例較高", "後半馬比前半馬快的比例（已調成相同的性別和配速組成）", w=440, h=280)
json.dump(N, open(ROOT / "findings/numbers.json", "w"), ensure_ascii=False, indent=1, default=float)
print(json.dumps(N, ensure_ascii=False, default=lambda v: round(float(v), 3))[:6000])
