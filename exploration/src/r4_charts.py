"""Charts for the theory round. Numbers go to findings/numbers4.json."""
import json, contextlib, io
from scipy import stats
from scipy.spatial import cKDTree
from r4_lib import *
from style import *
F = {y: load("full", y) for y in (2025, 2026)}; N = {}; T_ = dict(fontSize=14, font=FONT, color=INK); pc = lambda v, d=0: f"{v:.{d}%}"
def grouped(rows, name, title, sub, xt=None, bw=44, **k):
    b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title=xt, axis=alt.Axis(labelAngle=0, ticks=False)), xOffset="y:N", y=alt.Y("v:Q", axis=None)); N[name] = rows
    save(b.mark_bar(cornerRadiusEnd=4, width=bw).encode(color=Y()) + b.mark_text(dy=-9, **T_).encode(text="t:N"), name, title, sub, **k)
rows = []
for y, f in F.items():
    b = (f["base"] * 42.195 / 60).to_numpy(); w = f["wall"].to_numpy()
    for q, m in (("2:53–2:59", (b >= 173) & (b < 179.5)), ("3:00–3:03", (b >= 180) & (b < 183.5)), ("3:04–3:10", (b >= 184) & (b < 190.5))): rows.append(dict(y=str(y), q=q, v=w[m].mean(), t=pc(w[m].mean()), n=int(m.sum())))
grouped(rows, "31-strive", "追著破三跑的人，比前後的人更容易撞牆", "依照 5–20K 配速換算的完賽時間分組，撞牆的比例", "5–20K 配速換算的完賽時間", bw=80)
rows = []
for y, f in F.items():
    b = f["base"].to_numpy()
    for v in range(240, 285, 3): rows.append(dict(y=str(y), q=f"{v//60}:{v%60:02d}", v=int(((b >= v) & (b < v + 3)).sum())))
N["32-pace"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="5–20K 配速（每公里，每格 3 秒）", axis=alt.Axis(labelAngle=0, ticks=False)), y=alt.Y("v:Q", title="人數", axis=alt.Axis(tickCount=4)), color=Y())
save(b.mark_line(strokeWidth=2) + b.mark_point(filled=True, size=70, opacity=1), "32-pace", "破三的引力：配速在 4:15 附近擠成一團", "全程 4:15 配速的完賽時間是 2:59:20，剛好破三")
S = {}
for y, f in F.items():
    T, P = arrays(f); rem = 12.195; L = np.log(P[:, :8]); X = np.column_stack([np.ones(len(L)), L, L**2]); v = np.log((T[:, 11] - T[:, 8]) / rem); S[y] = (surprise(f, 8)[0], (T[:, 8] - T[:, 0]) / 60, np.exp(X @ np.linalg.lstsq(X, v, rcond=None)[0]))
def st(d, lo, hi):
    v = []
    for r, e, xr in S.values():
        for g in ROUND: q = (g + d - e) * 60 / rem / xr; v.append(r[(q >= lo) & (q < hi)])
    v = np.concatenate(v); return v.mean(), len(v)
rows = []
for q, lo, hi in (("有餘裕 3–8%", 1.03, 1.08), ("剛好達標 0–3%", 1, 1.03), ("差一點 0–3%", .97, 1), ("差 3–6%", .94, .97), ("已經沒望 6–12%", .88, .94)):
    c = [st(d, lo, hi)[0] for d in range(-14, 16) if abs(d) >= 4]; m, n = st(0, lo, hi); rows.append(dict(q=q, v=m - np.mean(c), t=f"{m-np.mean(c):+.1f}%", n=n, lo=min(c) - np.mean(c), hi=max(c) - np.mean(c)))
N["33-hold"] = rows; b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="30K 時，照目前狀況推算離整數目標多遠", axis=alt.Axis(labelAngle=0, ticks=False)))
save(b.mark_bar(width=70, color=GREY, opacity=.35).encode(y=alt.Y("lo:Q", title="30–35K 比預期慢多少（%）", scale=alt.Scale(domain=[-.8, .8]), axis=alt.Axis(tickCount=5)), y2="hi:Q") + alt.Chart(D([{"v": 0}])).mark_rule(color="#898781").encode(y="v:Q") + b.mark_point(filled=True, size=170, color=C26, opacity=1).encode(y="v:Q") + b.mark_text(dx=30, **T_).encode(y="v:Q", text="t:N"), "33-hold", "剛好達標的人會守，沒望的人會放", "和「普通時間」相比（灰色 = 把目標換成其他時間時，會出現的範圍）")
rows = []
for y in F:
    a = load("full", y, finishers=False); T = a.select([f"t{i}" for i in range(12)]).to_numpy().astype(float); b = (T[:, 4] - T[:, 1]) / 15; k = KM["full"]; last = np.array([np.max(np.where(~np.isnan(t))[0]) for t in T])
    for prev, m, lim in ((4, 6, 180), (6, 8, 210), (8, 9, 240), (9, 10, 270)):
        r = (T[:, m] - T[:, prev]) / (k[m] - k[prev]) / b; q = (r >= 1.15) & (r < 2.2) & (T[:, m] < lim * 60); v = (last[q] == m).mean(); rows.append(dict(y=str(y), q=f"{k[m]}K", v=v, t=pc(v, 1), n=int(q.sum())))
grouped(rows, "34-quit", "過了 30K，再慢也幾乎沒有人退賽", "已經慢 15% 以上的人，在下一個計時點之前停下來的比例（只看離關門還很遠的人）")
rows = []
for y in F:
    g = pl.read_parquet(ROOT / f"cache/full_{y}.parquet")["official"].drop_nulls().to_numpy() / 60
    for m in range(315, 351, 3): c = int(((g >= m) & (g < m + 3)).sum()); rows.append(dict(y=str(y), q=f"5:{m-300}", v=c, t=str(c)))
grouped(rows, "35-limit", "關門延後了，大家還是趕在 5:30 前", "大會時間每 3 分鐘的完賽人數（2026 實際關門時間約 5:45）", "大會時間", bw=20)
rows = []
for y, f in F.items():
    T, P = arrays(f); d = np.log(P[:, 2]) - np.log(P[:, 1]); b = f["base"].to_numpy()
    for l in range(240, 420, 30): m = (b >= l) & (b < l + 30); v = float(stats.median_abs_deviation(d[m], scale="normal")); rows.append(dict(y=str(y), q=f"{l//60}:{l%60:02d}–{(l+30)//60}:{(l+30)%60:02d}", v=v, t=pc(v, 1), n=int(m.sum())))
grouped(rows, "36-noise", "跑得快的人，也跑得比較準", "5–10K 和 10–15K 兩段配速的不一致程度（越低越穩）", "5–20K 配速（每公里）", bw=38)
with contextlib.redirect_stdout(io.StringIO()): import r2_standard as std
w = std.z.join(F[2025].select("bib"), on="bib"); ab = (w["sc"].to_numpy() + w["chip_c"].to_numpy()) / 84.39; s10 = ((w["t2"] - w["t0"]) / 10).to_numpy(); q = (stats.rankdata(ab) * 4 // (len(ab) + 1)).astype(int)
rows = [dict(lab=l, v=float(np.mean(1 - s10[q == i] / ab[q == i])), n=int((q == i).sum())) for i, l in enumerate(("最快的一組", "第 2 組", "第 3 組", "最慢的一組"))]; N["37-ability"] = rows
b = alt.Chart(D([dict(r, t=f"快 {pc(r['v'])}（{r['n']} 人）") for r in rows])).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False)), x=alt.X("v:Q", axis=None, scale=alt.Scale(domain=[0, .13])))
save(b.mark_bar(cornerRadiusEnd=4, height=30, color=C26) + b.mark_text(align="left", dx=8, **T_).encode(text="t:N"), "37-ability", "越慢的人，起跑時越高估自己", "2025 台北馬前 10K，比自己兩場馬拉松的平均配速快多少", h=210)
rows = []
for y, f in F.items():
    X = np.log(f.select("p1", "p2", "p3", "p4").to_numpy()); c = f["chip"].to_numpy(); _, i = cKDTree(X).query(X, 2); k = abs(X - X[i[:, 1]]).max(1) < .01; g = abs(c - c[i[:, 1]])[k] / 60; N[f"twins{y}"] = dict(n=int(k.sum()), median=float(np.median(g)))
    for lo, hi, l in ((0, 2, "2 分內"), (2, 5, "2–5 分"), (5, 10, "5–10 分"), (10, 20, "10–20 分"), (20, 30, "20–30 分"), (30, 999, "30 分以上")): v = ((g >= lo) & (g < hi)).mean(); rows.append(dict(y=str(y), q=l, v=v, t=pc(v)))
grouped(rows, "38-twins", "前 20K 一模一樣，結局可以差半小時", "前四個 5K 配速都相差 1% 以內的兩個人，完賽時間差多少", "完賽時間差", bw=38)
rows = []
for y, f in F.items():
    for q, t, m in (("5K", "t1", 5), ("10K", "t2", 10), ("半程", "t5", 21.0975), ("30K", "t8", 30), ("35K", "t9", 35), ("40K", "t10", 40)): e = (f["chip"] - (f[t] - f["t0"]) / m * 42.195) / 60; rows.append(dict(y=str(y), q=q, v=float(e.median()), late=float((e > 0).mean()), late10=float((e > 10).mean()), t=f"{e.median():.0f} 分"))
grouped(rows, "39-tracker", "用平均配速推算的完賽時間，幾乎都太樂觀", "在各點用目前平均配速推算完賽時間，實際上晚了多久（中位數）", "推算的位置", bw=38)
json.dump(N, open(ROOT / "findings/numbers4.json", "w"), ensure_ascii=False, indent=1, default=float); print(json.dumps({k: v for k, v in N.items() if k not in ("32-pace",)}, ensure_ascii=False, default=lambda v: round(float(v), 3)))
