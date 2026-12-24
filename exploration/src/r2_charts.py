"""Round-two charts. Numbers go to findings/numbers2.json."""
import json, contextlib, io
from common import *
from style import *
with contextlib.redirect_stdout(io.StringIO()):
    import r2_standard as std
F = {y: load("full", y) for y in (2025, 2026)}; N = {}
hb = lambda rows, dom=None: alt.Chart(D(rows)).encode(y=alt.Y("lab:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=260)), x=alt.X("v:Q", axis=None, scale=alt.Scale(domain=dom) if dom else alt.Undefined))
T_ = dict(fontSize=14, font=FONT, color=INK)
def grouped(rows, name, title, sub, xt=None, color=None, **k):
    b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title=xt, axis=alt.Axis(labelAngle=0, ticks=False)), xOffset="y:N", y=alt.Y("v:Q", axis=None))
    save(b.mark_bar(cornerRadiusEnd=4, width=k.pop("bw", 44)).encode(color=color or Y()) + b.mark_text(dy=-9, **T_).encode(text="t:N"), name, title, sub, **k)
pc = lambda v, d=0: f"{v:.{d}%}"
# contagion
C = json.load(open(ROOT / "findings/r2_contagion.json")); N["contagion"] = C
rows = [dict(y=str(c["year"]), q=f"{l}（{c['km']}K 後）", v=max(c[k], 0), t=f"{c[k]:.2f}") for k, l in (("together", "一路同行"), ("strangers", "剛好在旁邊")) for c in sorted(C, key=lambda c: c["km"])]
grouped(rows, "21-contagion", "旁邊的陌生人，不會影響你的配速", "兩人同時通過計時點後，下一個 5K「意外變快或變慢」的相關程度（1 = 完全同步，0 = 無關）")
# neighbours
rows = []
for y, f in F.items():
    T = f.select([f"t{i}" for i in range(12)]).sort("t1").to_numpy(); A = []
    for g in range(1, 200):
        m = T[g:, 1] - T[:-g, 1] <= 10
        if not m.any(): break
        A.append(abs(T[g:] - T[:-g])[m])
    A = np.vstack(A); N[f"neighbours{y}"] = dict(pairs=len(A), median_gap_finish=float(np.median(A[:, 11])))
    rows += [dict(y=str(y), q=l, v=float((A[:, i] <= 10).mean()), t=pc((A[:, i] <= 10).mean(), 1)) for i, l in ((2, "10K"), (4, "20K"), (8, "30K"), (11, "終點"))]
N["neighbours"] = rows
grouped(rows, "22-neighbours", "5K 時在你身邊的人，終點幾乎都不在了", "5K 時相差 10 秒內的兩人，後來仍相差 10 秒內的比例（大會時間）")
# repeat fade, real names
g = std.q.group_by("q").agg(n=pl.len(), v=(pl.col("sf") > 1.15).mean(), base=(pl.col("sbase") / pl.col("base") - 1).median()).sort("q").to_dicts(); N["fade3weeks"] = g
rows = [dict(lab=l, v=r["v"], t=f"{pc(r['v'])}（{r['n']} 人）") for l, r in zip(("台北馬後段掉最少的一組", "第 2 組", "第 3 組", "台北馬後段掉最多的一組"), g)]
b = hb(rows, [0, .62]); save(b.mark_bar(cornerRadiusEnd=4, height=30, color=C26) + b.mark_text(align="left", dx=8, **T_).encode(text="t:N"), "23-repeat", "三週後再跑一場，崩的還是同一批人", "2025 台北馬後，三週內又跑完渣打馬的人，在渣打馬後段掉速 15% 以上的比例", h=220)
# sex passing
rows = []
for y, f in F.items():
    T = f.select("t5", "t11").to_numpy(); s = f["sex"].to_numpy(); m, w = T[s == "M"], T[s == "F"]; a = sum(int(((m[:, 0] < k[0]) & (m[:, 1] > k[1])).sum()) for k in w); c = sum(int(((m[:, 0] > k[0]) & (m[:, 1] < k[1])).sum()) for k in w); N[f"sex{y}"] = dict(women_pass_men=a, men_pass_women=c, women=len(w), men=len(m), wall=f.group_by("sex").agg(pl.col("wall").mean()).to_dicts())
    rows += [dict(y=str(y), q="女生超過男生", v=a, t=f"{a/1e4:.0f} 萬次"), dict(y=str(y), q="男生超過女生", v=c, t=f"{c/1e4:.0f} 萬次")]
grouped(rows, "24-sex", "後半馬，是女生在超過男生", "半程到終點之間，男女互相超過的次數（以大會時間的先後計算）", w=520, bw=70)
# chaser
rows = []
for y, f in F.items():
    e = f.select((pl.col(f"t{i}") - pl.col("t0")).alias(f"e{i}") for i in range(12)).sort("e5").to_numpy(); R = []
    for k in range(1, 40):
        q = e[k:, 5] - e[:-k, 5] <= 1
        if not q.any(): break
        R.append(np.c_[(e[k:, 2] - e[:-k, 2])[q], (e[k:, 11] - e[:-k, 11])[q]])
    R = np.vstack(R)
    for lo, hi, l in ((5, 30, "落後 5–30 秒"), (30, 60, "30–60 秒"), (60, 120, "1–2 分鐘"), (120, 400, "2 分鐘以上")):
        k = (abs(R[:, 0]) >= lo) & (abs(R[:, 0]) < hi); v = float((np.sign(R[k, 1]) == -np.sign(R[k, 0])).mean()); rows.append(dict(y=str(y), q=l, v=v, t=pc(v), n=int(k.sum())))
N["chaser"] = rows
grouped(rows, "25-chaser", "半程同時到，10K 時落後的那個人會贏", "半程晶片時間相差 1 秒內的兩人，原本落後的人先完賽的比例（50% = 沒差別）", "10K 時落後多少")
# kick
rows = []
for y, f in F.items():
    k = f.filter(pl.col("p10") < 1.05 * pl.col("base")).with_columns(k=1 - pl.col("p11") / pl.col("p10"))
    for a in ("20", "30", "40", "50", "60"): v = k.filter(pl.col("age") == a)["k"]; rows.append(dict(y=str(y), q={"60": "60+"}.get(a, f"{a}–{int(a)+9}"), v=v.median(), n=len(v), t=pc(v.median(), 1)))
N["kick"] = rows
grouped(rows, "26-kick", "最後 2.2K 的加速，20 歲和 60 歲一樣多", "35–40K 還守得住配速的人，最後 2.2K 比 35–40K 快多少（中位數）", "年齡組")
# stop
S = json.load(open(ROOT / "findings/r2_stop.json")); N["stop"] = S; lab = {"160-210": "2:40–3:30", "210-240": "3:30–4:00", "240-270": "4:00–4:30", "270-330": "4:30–5:30"}
grouped([dict(y=str(r["year"]), q=lab[r["band"]], v=r["v"], t=pc(r["v"])) for r in S if r["leg"] == "5-10K"], "27-stop", "5–10K 之間，有人停了一下", "單獨這 5K 慢了 1 分鐘以上，前後 5K 配速卻一樣的比例", "5–20K 配速換算的全馬時間")
# onset
rows = []; mid = np.array([23, 25.9, 28.4, 32.5, 37.5, 41.1])
for y, f in F.items():
    P = f.select([f"p{i}" for i in range(6, 12)]).to_numpy(); b = f["base"].to_numpy(); hit = P > 1.15 * b[:, None]; first = mid[hit.argmax(1)]
    for lo, l in ((180, "3:00–3:30"), (210, "3:30–4:00"), (240, "4:00–4:30"), (270, "4:30–5:00")):
        m = (b * 42.195 / 60 >= lo) & (b * 42.195 / 60 < lo + 30) & hit.any(1); rows.append(dict(y=str(y), q=l, v=float(first[m].mean()), t=f"{first[m].mean():.1f}K", n=int(m.sum()), minutes=float((first[m] * b[m] / 60).mean())))
N["onset"] = rows
b = alt.Chart(D(rows)).encode(x=alt.X("q:N", sort=None, title="5–20K 配速換算的全馬時間", axis=alt.Axis(labelAngle=0, ticks=False)), y=alt.Y("v:Q", title="第一次慢 15% 以上的位置（K）", scale=alt.Scale(domain=[26, 36]), axis=alt.Axis(tickCount=5)), color=Y())
save(b.mark_line(strokeWidth=2) + b.mark_point(filled=True, size=90, opacity=1) + b.transform_filter("datum.y=='2026'").mark_text(dy=-14, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)) + b.transform_filter("datum.y=='2025'").mark_text(dy=18, fontSize=14, font=FONT).encode(text="t:N", color=alt.value(INK)), "28-onset", "牆不在 30K，它的位置跟著你的速度走", "曾經慢 15% 以上的人，第一次發生的平均位置")
# even
rows = []
for y, f in F.items():
    P = f.select([f"p{i}" for i in range(1, 12)]).to_numpy(); mx = abs(P / (f["chip"] / 42.195).to_numpy()[:, None] - 1).max(1)
    for x in (2, 3, 5, 10): rows.append(dict(y=str(y), q=f"±{x}%", v=float((mx < x / 100).mean()), n=int((mx < x / 100).sum()), t=pc((mx < x / 100).mean(), 1)))
    M = f.select([f"t{i}" for i in range(12)]).to_numpy()
    def swaps(v):  # Fenwick tree inversion count
        r = np.argsort(np.argsort(v, kind="stable")) + 1; n = len(r); t = [0] * (n + 1); c = 0
        for i, k in enumerate(r.tolist()):
            j = k; s = 0
            while j: s += t[j]; j &= j - 1
            c += i - s; j = k
            while j <= n: t[j] += 1; j += j & -j
        return c
    N[f"overtakes{y}"] = int(sum(swaps(M[np.argsort(M[:, i], kind="stable"), i + 1]) for i in range(11)))
N["even"] = rows
grouped(rows, "29-even", "全程均速，比想像中稀有", "每一段配速都在自己平均配速範圍內的完賽者比例", "允許的誤差")
json.dump(N, open(ROOT / "findings/numbers2.json", "w"), ensure_ascii=False, indent=1, default=float); print(json.dumps({k: v for k, v in N.items() if k not in ("stop", "contagion")}, ensure_ascii=False, default=float)[:5000])
