"""Charts of the audit. Numbers go to findings/numbers9.json."""
import json
from r9_final import *
src = open(ROOT / "src/r7_charts.py").read(); exec(src[src.index("from style import *"):src.index("# 61 clock")]); N = {}
# 81 the clock on a second course
T, P, _ = SC(); C = C_(2026)[:, [0, 2, 4, 8, 11]]; Q = np.diff(C, axis=1) / np.diff(K[[0, 2, 4, 8, 11]]); rows = []
for g, T_, P_, km in (("台北馬 2026", C, Q, ("30K", "終點")), ("渣打馬 2026", T, P, ("30.8K", "終點"))):
    b = P_[:, 1]; q = np.digitize(b, np.quantile(b, np.linspace(0, 1, 9)[1:-1])); a1 = P_[:, 2] / b > 1.1; a2 = a1 | (P_[:, 3] / b > 1.1)
    for k in range(8):
        for lab, a, c in ((km[0], a1, 3), (km[1], a2, 4)): rows.append(dict(g=g, at=lab, q="30K 左右" if c == 3 else "終點", x=float(np.median(T_[q == k, c])), v=float(a[q == k].mean()), n=int((q == k).sum())))
N["sc"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("x:Q", title="已經跑了多久", scale=alt.Scale(domain=[115, 345]), axis=alt.Axis(grid=False, values=[120, 150, 180, 210, 240, 270, 300, 330], labelExpr="floor(datum.value/60)+':'+format(datum.value%60,'02')")), y=alt.Y("v:Q", title="已經慢 10% 以上的比例", axis=alt.Axis(format="%", tickCount=5)), color=lg(["台北馬 2026", "渣打馬 2026"], [C26, C25]))
save(b.mark_point(filled=True, size=130, opacity=.9).encode(shape=alt.Shape("q:N", title=None, scale=alt.Scale(domain=["30K 左右", "終點"], range=["circle", "triangle-up"]), legend=alt.Legend(orient="top"))), "81-second-course", "換一條賽道，「看時間」仍然成立", "每場依 10–20K 配速分 8 組，每組各看兩個檢查點。比自己 10–20K 慢 10% 以上，沒有扣掉賽道起伏", w=740)
# 82 women
rows = []
for y in YRS:
    f = F(y); s = (f["sex"] == "F").to_numpy(); b = f["base"].to_numpy(); c = f["wall"].to_numpy(); r = np.empty(len(f))
    for g in (s, ~s): r[g] = (np.argsort(np.argsort(b[g])) + .5) / g.sum()
    for l, k in (("配速相同", b), ("在自己性別裡名次相同", r)): e = np.quantile(k[s], np.linspace(0, 1, 11)); z = np.digitize(k, e[1:-1]); i = (k >= e[0]) & (k <= e[-1]); v = float(np.mean([c[~s & i & (z == d)].mean() - c[s & (z == d)].mean() for d in range(10)])); rows.append(dict(y=y, g=YL[y], q=l, v=v, t=f"{100*v:.0f} 點"))
N["women"] = rows; bars(rows, "82-women", "女生比較不撞牆，不只是因為「同配速對女生更難」", "男生的撞牆率比女生高幾個百分點，用兩種方式配對", bw=70, w=640)
# 83 sprint
rows = []
for y in YRS:
    A, _ = adj(y)
    for nm, s, n in (("最後 2.2K（有終點）", 9, 10), ("25–26.8K（一樣短，沒有終點）", 5, 6)):
        for g, lo, hi in (("慢 15–30%", .15, .3), ("慢 30% 以上", .3, 9)): e = np.expm1(A[:, s]); m = (e >= lo) & (e < hi); rows.append((g, nm, A[m, n] - A[m, s]))
R = []
for g in ("慢 15–30%", "慢 30% 以上"):
    for nm in ("25–26.8K（一樣短，沒有終點）", "最後 2.2K（有終點）"): d = np.concatenate([x for a, b_, x in rows if a == g and b_ == nm]); v = float((d < np.log(.95)).mean()); R.append(dict(q=g, g=nm, v=v, t=f"{v:.0%}", n=len(d)))
N["sprint"] = R; bars(R, "83-sprint", "最後的加速，大半只是「路段短」造成的", "已經掉速的人，下一段比這一段快 5% 以上的比例（兩年合計）", bw=70, w=660, color=lg(["25–26.8K（一樣短，沒有終點）", "最後 2.2K（有終點）"], [GREY, C26]))
# 84 graded risk
rows = []
for y in YRS:
    A, _ = adj(y); X = np.expm1(A[:, [3, 5, 7, 8, 9]])
    for q, lo, hi in (("慢不到 5%", -.2, .05), ("慢 5–10%", .05, .1), ("慢 10–15%", .1, .15), ("慢 15–25%", .15, .25)):
        m = (X[:, :-1] >= lo) & (X[:, :-1] < hi) & (np.maximum.accumulate(X[:, :-1], axis=1) <= .25)
        for g, v in (("下一段慢 25% 以上（大崩）", X[:, 1:][m] > .25), ("下一段慢不到 5%（回來了）", X[:, 1:][m] < .05)): rows.append(dict(y=y, q=q, g=g, v=float(v.mean()), t=f"{v.mean():.0%}", n=int(m.sum())))
N["graded"] = rows; bars([r for r in rows if r["y"] == 2026], "84-graded", "掉得越多，離大崩越近，沒有明顯的門檻", "依這一段慢多少，看下一段的結果（20K 之後，已扣掉賽道起伏，2026）", bw=58, color=lg(["下一段慢 25% 以上（大崩）", "下一段慢不到 5%（回來了）"], [C25, C26]), w=760)
json.dump(N, open(ROOT / "findings/numbers9.json", "w"), ensure_ascii=False, indent=1, default=float)
print([(r["g"], r["q"], round(r["x"]), round(r["v"], 2)) for r in N["sc"]]); print(N["women"]); print(R); print([(r["y"], r["q"], r["g"][:7], r["t"], r["n"]) for r in N["graded"]])
