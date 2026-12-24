"""Round 7, stress tests of the good leads. python r7_check.py [wobble|memory|asym|train|lost|onset|halfshape|samefin|snow|flat]"""
import sys
from r7_lib import *
from r7_mine import fit
def wobble():
    """Unevenness, split by its sign, inside speed groups, flat trend only (15-20K within 1% of 5-10K). Outcome only after 25K."""
    for y in YRS:
        A, _ = adj(y); f = F(y); pj = f["proj"].to_numpy(); w = (A[:, 6:].max(1) > np.log(1.25)); mid = A[:, 2] - (A[:, 1] + A[:, 3]) / 2; flat = abs(A[:, 3] - A[:, 1]) < .01
        B = [("calm <0.5%", abs(mid) < .005), ("quick 10-15K by 1-3%", (mid < -.01) & (mid > -.03)), ("slow 10-15K by 1-3%", (mid > .01) & (mid < .03)), ("slow >3% (stop?)", mid >= .03)]
        for g, lo, hi in [("all", 0, 999)] + PACE: m = flat & (pj >= lo) & (pj < hi); print(y, g, [(l, round(100 * w[m & b].mean(), 1), int((m & b).sum())) for l, b in B])
        q = np.digitize(pj, np.quantile(pj, np.linspace(0, 1, 21)[1:-1])); ref = np.array([w[flat & B[0][1] & (q == k)].mean() if (flat & B[0][1] & (q == k)).any() else np.nan for k in range(20)])
        for l, b in B[1:]: m = flat & b; print("    speed-adjusted extra points", l, (100 * np.nanmean(w[m] - ref[q[m]])).round(1), (100 * boot((w[m] - ref[q[m]])[~np.isnan(ref[q[m]])])).round(1))
def memory():
    """How much of a change between 5-10K and 10-15K is left at 15-20K and at 20-25K? Residuals inside 20 speed groups."""
    for y in YRS:
        f = F(y); P = np.log(f.select([f"p{i}" for i in (2, 3, 4, 6)]).to_numpy())
        for lab, key in (("speed from 5-20K", f["proj"].to_numpy()), ("speed from 0-5K only", f["p1"].to_numpy())):
            q = np.digitize(key, np.quantile(key, np.linspace(0, 1, 21)[1:-1])); R = P.copy()
            for g in range(20): R[q == g] -= np.median(R[q == g], 0)
            d = R[:, 1] - R[:, 0]; a = R[:, 2] - R[:, 0]; b = R[:, 3] - R[:, 0]
            for nm, m in (("quicker 1-4%", (d < -.01) & (d > -.04)), ("slower 1-4%", (d > .01) & (d < .04))):
                for wh, v in (("15-20K", a), ("half-25K", b)): c = [np.median(v[m][s]) / np.median(d[m][s]) for s in (rng.integers(m.sum(), size=m.sum()) for _ in range(400))]; print(y, lab, nm, "n", int(m.sum()), wh, "kept (median)", round(float(np.median(v[m]) / np.median(d[m])), 2), np.percentile(c, [2.5, 97.5]).round(2))
def asym():
    """At half: finish against the median runner of the same half time. Runners within 1 min of a half time."""
    for y in YRS:
        f = F(y); C = f.select([f"t{i}" for i in range(12)]).to_numpy(); C = (C - C[:, :1]) / 60
        for i, tg in ((5, (90, 105, 120, 135)), (8, (128, 149, 171, 192))):
            for g in tg:
                m = abs(C[:, i] - g) < 1.5; r = C[m, 11] * g / C[m, i]; q = np.percentile(r, [10, 50, 90]); b = np.percentile([np.percentile(x, 90) + np.percentile(x, 10) - 2 * np.median(x) for x in (r[rng.integers(len(r), size=len(r))] for _ in range(400))], [2.5, 97.5]); print(y, "km", K[i], "at", hms(g * 60), "n", int(m.sum()), "median finish", hms(q[1] * 60), "best 10% earlier by", (q[1] - q[0]).round(1), "worst 10% later by", (q[2] - q[1]).round(1), "ratio", ((q[2] - q[1]) / (q[1] - q[0])).round(1), "skew CI min", b.round(1), "quicker 2nd half %", round(100 * (r < 2 * g).mean()) if i == 5 else "")
def train():
    """Is the 3:00 gun train real? Its excess against every other minute from 2:50 to 4:40."""
    for y in YRS:
        T = F(y).select([f"t{i}" for i in range(12)]).to_numpy()
        def ex(g, i): x = T[:, i] - g * 60 * K[i] / 42.195; sc = max(K[i] / 42.195, .25); a = abs(x) / sc; return (a < 45).sum() / max(((a > 120) & (a < 360)).sum() * 45 / 240, 1) - 1
        G = [g for g in range(170, 281) if abs(g - 180) > 4]
        for i in range(2, 12): e = np.array([ex(g, i) for g in G]); print(y, "km", K[i], "3:00 excess", round(100 * ex(180, i)), "others above it %", round(100 * (e >= ex(180, i)).mean(), 1), "best other", hms(60 * G[int(e.argmax())]), round(100 * e.max()))
        x = np.array([T[:, i] - 180 * 60 * K[i] / 42.195 for i in range(12)]).T; m = abs(x[:, 3]) < 45; print("   on board at 15K", int(m.sum()), "official under 3:00 %", round(100 * (F(y)["official"].to_numpy()[m] < 10800).mean(), 1), "still within 45 s", [(K[i], int((abs(x[m, i]) < 45).sum()), "behind", int((x[m, i] >= 45).sum()), "ahead", int((x[m, i] <= -45).sum())) for i in range(3, 12)])
def lost():
    for y in YRS:
        A, _ = adj(y); f = F(y); P = f.select([f"p{i}" for i in range(1, 12)]).to_numpy(); T = np.clip(((P - P / np.exp(A)) * L)[:, 4:].sum(1), 0, None); raw = np.clip(((P - f["base"].to_numpy()[:, None]) * L)[:, 4:].sum(1), 0, None)
        for l, v in (("course removed", T), ("own pace, no course", raw)):
            o = np.sort(v)[::-1]; k = int(.2 * len(v)); b = [np.sort(x)[::-1][:k].sum() / x.sum() for x in (v[rng.integers(len(v), size=len(v))] for _ in range(300))]; print(y, l, "hours", round(v.sum() / 3600), "days", (v.sum() / 86400).round(1), "top 20% share", (o[:k].sum() / o.sum()).round(3), np.percentile(b, [2.5, 97.5]).round(3), "bottom half share", (o[len(o) // 2:].sum() / o.sum()).round(3), "20% cut min", (o[k] / 60).round(1), "median", (np.median(v) / 60).round(1))
        top = T >= np.sort(T)[::-1][int(.2 * len(T))]; print("   who: male", round(100 * (f["sex"] == "M").to_numpy()[top].mean()), "vs", round(100 * (f["sex"] == "M").mean()), "wall", round(100 * f["wall"].to_numpy()[top].mean()), "median finish", hms(np.median(f["chip"].to_numpy()[top])), "their finish if own pace held", hms(np.median((f["chip"].to_numpy() - T)[top])))
def onset():
    """Hazard version: share that slowed >10% (for good or not) by distance and by elapsed time, two ways to line the groups up."""
    for y in YRS:
        A, _ = adj(y); f = F(y); pj = f["proj"].to_numpy(); S = np.maximum.accumulate(A[:, 4:] > np.log(1.10), axis=1); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); T = (T - T[:, :1]) / 60
        for g, lo, hi in PACE: m = (pj >= lo) & (pj < hi); print(y, g, "km:share slowed", [(float(K[5 + k]), round(100 * S[m, k].mean())) for k in range(7)], "elapsed min", np.median(T[m][:, 5:], 0).round())
        E = {}
        for a in np.arange(0, -1.55, -.1):  # best alignment: km * (pace/pace0)^-a ; compare curves on a common axis, own final level free
            X = [];
            for g, lo, hi in PACE[1:]: m = (pj >= lo) & (pj < hi); s = (np.median(pj[m]) / 240)**(-a); X.append((K[5:] * s, S[m].mean(0)))
            grid = np.linspace(max(x[0][0] for x in X), min(x[0][-1] for x in X), 30); Z = np.array([np.interp(grid, *x) for x in X]); E[round(float(a), 1)] = round(100 * float(Z.std(0).mean()), 2)
        print(y, "mean spread between groups (points) by exponent", E)
def halfshape():
    h = load("half", 2026); f = F(2026); C = (h["chip"] / 60).to_numpy(); s1 = ((h["t2"] - h["t0"]) / 10).to_numpy(); s2 = ((h["t5"] - h["t2"]) / 11.0975).to_numpy(); hp = ((f["t5"] - f["t0"])).to_numpy(); fc = f["chip"].to_numpy(); print("quicker second part: half (after 10K)", round(100 * (s2 < s1).mean(), 1), "full (after half)", round(100 * (fc < 2 * hp).mean(), 1))
    for y in (2025,): d = F(y); print("full 2025", round(100 * (d["chip"] < 2 * (d["t5"] - d["t0"])).mean(), 1))
    for g in (90, 105, 120, 135, 150): m = abs(C - g) < 1; x = ((h["t2"] - h["t0"]) / 60).to_numpy()[m]; q = np.percentile(x, [2.5, 50, 97.5]); print("half finish", g, "n", int(m.sum()), "10K split", q.round(1), "even", round(g * 10 / 21.0975, 1), "gap", (q[2] - q[0]).round(1), "quicker second part %", round(100 * (s2[m] < s1[m]).mean()))
    m1 = (h["t2"] - h["t0"]).to_numpy() / 60
    for g in (45, 50, 55, 60, 65): m = abs(m1 - g) < .75; r = C[m] * g / m1[m]; q = np.percentile(r, [10, 50, 90]); print("half at 10K", g, "n", int(m.sum()), "median", hms(60 * q[1]), "best/worst 10%", (q[1] - q[0]).round(1), (q[2] - q[1]).round(1))
def samefin():
    f = F(2026); C = f.select([f"t{i}" for i in range(12)]).to_numpy(); C = (C - C[:, :1]) / 60
    for h in (1, 2, 3):
        m = abs(C[:, 11] - 240) <= h; x = C[m, 5] * 240 / C[m, 11]; print("window", h, "n", int(m.sum()), np.percentile(x, [2.5, 10, 50, 90, 97.5]).round(1), "rank at half", np.percentile((C[:, 5][None] < C[m, 5][:, None]).sum(1), [2.5, 97.5]), "sex F early/late", round(float((f["sex"] == "F").to_numpy()[m][x < np.quantile(x, .25)].mean()), 2), round(float((f["sex"] == "F").to_numpy()[m][x > np.quantile(x, .75)].mean()), 2))
def snow():
    """After 20K: does a slowdown predict more slowdown? Legs 25-30, 30-35, 35-40 on course-free pace."""
    for y in YRS:
        A, _ = adj(y); a = A[:, 6:8] @ L[6:8] / L[6:8].sum(); b, c = A[:, 8], A[:, 9]; s = a
        for lo, hi in ((-.05, .02), (.02, .05), (.05, .1), (.1, .15), (.15, .25), (.25, .4), (.4, .8)): m = (s > lo) & (s <= hi); print(y, "slower at 25-30K by", lo, hi, "n", int(m.sum()), "then 30-35K median", round(float(np.median(b[m])), 3), "35-40K", round(float(np.median(c[m])), 3), "slower still %", round(100 * float((c[m] > s[m] + .02).mean())), "back <5% %", round(100 * float((c[m] < .05).mean())))
def flat():
    from collections import Counter
    for y in YRS:
        A, _ = adj(y); B = np.c_[A[:, :4], A[:, 4:6] @ L[4:6] / L[4:6].sum(), A[:, 6:8] @ L[6:8] / L[6:8].sum(), A[:, 8:10]]
        for th in (.02, .03, .05): D = np.diff(B, axis=1); Z = (D < -th) * 1 + (D > th) * 2; c = Counter(map(tuple, Z.tolist())); fl = c[(0,) * 7]; f = F(y); m = (Z == 0).all(1); print(y, th, "distinct", len(c), "one-runner patterns", sum(v == 1 for v in c.values()), "all flat", fl, round(100 * fl / len(Z), 1), "median finish of flat", hms(np.median(f["chip"].to_numpy()[m])), "female %", round(100 * (f["sex"] == "F").to_numpy()[m].mean()))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
