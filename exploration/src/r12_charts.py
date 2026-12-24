"""Charts of round 12. Numbers go to findings/numbers12.json."""
import json
from r12_hold import *
src = open(ROOT / "src/r7_charts.py").read(); exec(src[src.index("from style import *"):src.index("# 61 clock")]); N = {}
MF = lg(["男生", "女生"], [C26, C25]); B = {y: base(y) for y in YRS}; Z = (("男生", True), ("女生", False)); med = lambda v: float(np.median(v))
# 101 the alarm table
R = []
for y in YRS:
    d, A, m, s, c, pj = B[y]; C = C_(y); P = np.diff(C, axis=1) / L; x = C[:, 11] - C[:, 6] - 17.195 * P[:, 3]
    for q, a, b in (("沒有變慢", -.2, 0), ("慢 0–3%", 0, .03), ("慢 3–6%", .03, .06), ("慢 6–9%", .06, .09), ("慢 9–12%", .09, .12), ("慢 12–20%", .12, .2)):
        for g, z in Z: k = (m == z) & (s >= a) & (s < b); p = np.percentile(x[k], [10, 50, 90]); R.append(dict(y=y, q=q, g=g, v=float(c[k].mean()), t=f"{c[k].mean():.0%}", lo=float(p[0]), mid=float(p[1]), hi=float(p[2]), n=int(k.sum()), u=f"{p[1]:+.0f} 分（{p[0]:+.0f} 到 {p[2]:+.0f}）"))
N["alarm"] = R; r6 = [r for r in R if r["y"] == 2026]; b = alt.Chart(D(r6)).encode(y=alt.Y("q:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False)))
cell = b.encode(x=alt.X("g:N", sort=["男生", "女生"], title="後來大崩的機率", axis=alt.Axis(labelAngle=0, orient="top", ticks=False, domain=False))).properties(width=250, height=300)
tim = b.encode(x=alt.X("g:N", sort=["男生", "女生"], title="比照 15–20K 配速推算晚多少：中位數（八成的人）", axis=alt.Axis(labelAngle=0, orient="top", ticks=False, domain=False)), text="u:N").mark_text(**TX).properties(width=440, height=300)
hm = cell.mark_rect(stroke=BG, strokeWidth=3, cornerRadius=3).encode(color=alt.Color("v:Q", scale=alt.Scale(range=["#e8f0fa", "#0b2f5e"], domain=[0, .75]), legend=None)) + cell.mark_text(fontSize=16, font=FONT).encode(text="t:N", color=alt.condition("datum.v>0.35", alt.value("white"), alt.value(INK)))
t = alt.hconcat(hm, tim.encode(y=alt.Y("q:N", sort=None, title=None, axis=None)), spacing=20).properties(title=alt.TitleParams("25K 警報表：同一個掉速，男女要看不同的欄", subtitle="「半程–25K」的配速比自己 15–20K 慢多少（2026 台北馬，晶片時間）", anchor="start", offset=14, fontSize=22, subtitleFontSize=14, subtitleColor=MUTE, color=INK, font=FONT, subtitleFont=FONT, subtitlePadding=6))
t.configure(font=FONT, background=BG, padding=22).configure_view(stroke=None).configure_axis(labelColor=MUTE, titleColor=MUTE, labelFontSize=14, titleFontSize=13, titleFontWeight="normal", grid=False).save(ROOT / "figures/101-alarm.png", scale_factor=2)
# 102 two skills
R = []
for y in YRS:
    d, A, m, s, c, pj = B[y]; e = np.expm1(A[:, 5]); qs = np.quantile(pj[~m], np.linspace(0, 1, 9)); b = np.digitize(pj, qs[1:-1]); a = d["age"].to_numpy(); hk = (d["country"] == "HK").to_numpy(); rate = lambda v, k: float(np.mean([v[k & (b == i)].mean() for i in range(8) if (k & (b == i)).sum() > 4]))
    for l, k in (("女生", ~m), ("男生全體", m), ("香港男生", m & hk), ("20 幾歲男生", m & (a == "20"))):
        for g, v in (("25K 時已掉速 4% 以上", rate(e > .04, k)), ("掉速後大崩", rate(c, k & (e > .04) & (e < .15)))): R.append(dict(y=y, q=l, g=g, v=v, t=f"{v:.0%}", n=int(k.sum())))
N["two"] = R; bars([r for r in R if r["y"] == 2026], "102-two-skills", "兩種「穩」：女生靠掉速後守住，香港男生靠不掉速", "配速分布調成和女生一樣後的比例（2026）", bw=62, color=lg(["25K 時已掉速 4% 以上", "掉速後大崩"], [GREY, C26]))
# 103 path
R = []
for y in YRS:
    d, A, m, s, c, pj = B[y]; f, g = match(A, s, pj, m); g = g.ravel()
    for l, k in (("女生", f), ("條件相同的男生", g)):
        for i, x in ((3, "15–20K"), (5, "半程–25K"), (7, "26.8–30K"), (8, "30–35K"), (9, "35–40K")): v = np.expm1(A[k, i]); R.append(dict(y=y, g=l, x=x, v=med(v), t=f"{med(v):.0%}", hi=float(np.percentile(v, 75)), n=len(k)))
N["path"] = R; b = alt.Chart(D([r for r in R if r["y"] == 2026])).encode(x=alt.X("x:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("v:Q", title="比自己 5–20K 慢多少（中位數）", axis=alt.Axis(format="%", tickCount=5)), color=lg(["條件相同的男生", "女生"], [C26, C25]))
save(b.mark_line(strokeWidth=3) + b.mark_point(filled=True, size=90) + b.transform_filter("datum.g!='女生'").mark_text(dy=-15, **TX).encode(text="t:N", color=alt.value(INK)) + b.transform_filter("datum.g=='女生' && (datum.x=='30–35K' || datum.x=='35–40K')").mark_text(dy=19, **TX).encode(text="t:N", color=alt.value(INK)), "103-path", "25K 時一樣慢，30K 之後才分開", "25K 時慢 4–12% 的女生，和掉速、配速都相近的男生（2026，已扣掉賽道起伏）", w=720)
# 104 jump
R = []
for y in YRS:
    d, A, m, s, c, pj = B[y]; J = [5, 7, 8, 9]; X = np.concatenate([np.c_[np.expm1(A[:, i]), A[:, j] - A[:, i], m] for i, j in zip(J, J[1:])])
    for q, lo, hi in (("慢 3–6%", .03, .06), ("慢 6–10%", .06, .1), ("慢 10–15%", .1, .15), ("慢 15–25%", .15, .25)):
        for g, z in Z: v = X[(X[:, 0] >= lo) & (X[:, 0] < hi) & (X[:, 2] == z)][:, 1] > .1; R.append(dict(y=y, q=q, g=g, v=float(v.mean()), t=f"{v.mean():.0%}", n=len(v)))
N["jump"] = R; bars([r for r in R if r["y"] == 2026], "104-jump", "女生少的是「突然掉一大段」", "這一段已經慢多少，和下一段再慢約 10% 以上的比例（25K 之後，2026）", bw=58, color=MF)
# 105 second check, raw pace
R = []
for y in YRS:
    d, A, m, s, c, pj = B[y]; P = np.diff(C_(y), axis=1) / L; late = P[:, 8:].max(1) > 1.25 * P[:, 1:4].mean(1); ch = P[:, 7] / P[:, 5] - 1; sl = (s > .04) & (s < .12); print(y, "raw 26.8-30 against half-25 for steady runners", np.median(ch[abs(s) < .02]).round(3))
    for q, lo, hi in (("變快或持平", -1, 0), ("再慢 0–5%", 0, .05), ("再慢 5–10%", .05, .1), ("再慢 10% 以上", .1, 9)):
        for g, z in Z: k = sl & (m == z) & (ch >= lo) & (ch < hi); R.append(dict(y=y, q=q, g=g, v=float(late[k].mean()), t=f"{late[k].mean():.0%}", n=int(k.sum())))
N["second"] = R; bars([r for r in R if r["y"] == 2026], "105-second", "30K 再檢查一次：沒有再變慢，風險就降很多", "25K 時已慢 4–12% 的人。26.8–30K 和「半程–25K」比，以及 30K 後大崩的比例（2026）", bw=58, color=MF)
# 106 trait, with sex, pace, slip taken out
p = pl.read_parquet(ROOT / "cache/same_pairs.parquet"); X = {y: B[y][0].select("bib", "sex").with_columns(e=pl.Series(np.expm1(B[y][1][:, 5])), c=pl.Series(B[y][4]), pj=pl.Series(B[y][5])) for y in YRS}
j = p.select("a_bib", "b_bib").join(X[2025], left_on="a_bib", right_on="bib").join(X[2026], left_on="b_bib", right_on="bib", suffix="6"); k = j.filter(pl.col("e6") > .04); print("slipped 2026, collapse 2025 -> collapse 2026, given sex, pace, slip", len(k), effect(k["c"].to_numpy(), np.c_[S_(k["pj6"]), S_(k["e6"]), (k["sex6"] == "M").to_numpy()], k["c6"].to_numpy().astype(int), 200))
R = [dict(q=q, g="2026", v=float(z["c6"].mean()), t=f"{z['c6'].mean():.0%}", n=len(z)) for q, z in (("去年大崩過", k.filter("c")), ("去年沒有大崩", k.filter(~pl.col("c"))))]; [print(s_, [(pct(z["c6"].to_numpy()), len(z)) for z in (k.filter(pl.col("c") & (pl.col("sex6") == s_)), k.filter(~pl.col("c") & (pl.col("sex6") == s_)))]) for s_ in "MF"]
N["trait"] = R; bars(R, "106-trait", "掉速後守不住，會重複發生", "推定兩年都跑的同一批人，今年 25K 已慢 4% 以上，後來大崩的比例", bw=130, w=700, color=alt.value(C26))
json.dump(N, open(ROOT / "findings/numbers12.json", "w"), ensure_ascii=False, indent=1, default=float)
for q in ("alarm", "two", "path", "jump", "second", "trait"): print(q, [(r.get("y"), r.get("q", r.get("x")), r["g"], r["t"], r["n"]) for r in N[q]])
