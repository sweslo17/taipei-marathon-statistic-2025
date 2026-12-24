"""Round 7, the race as a crowd. python r7_crowd.py [clump|train|samefin|river|alone|freeze|halfx|simpson|asym]"""
import sys
from r7_lib import *
def clump():
    """Pair correlation of passing times: neighbours inside d seconds over the number expected from the smooth flow (times moved by a whole number of seconds up to +-45, so that whole-second records keep their ties)."""
    for race, ys in (("full", YRS), ("half", (2026,))):
        for y in ys:
            f = F(y) if race == "full" else load(race, y); n = len(KM[race])
            for i in range(n):
                t = np.sort(f[f"t{i}"].to_numpy()); o = []
                def pairs(t, d): t = np.sort(t); return (np.searchsorted(t, t + d, side="right") - np.arange(len(t)) - 1).sum()
                for d in (1, 3, 10):
                    e = [pairs(t + rng.integers(-45, 46, len(t)), d) for _ in range(12)]; r = pairs(t, d); o.append((d, round(r / np.mean(e), 3), round(float((r - np.mean(e)) / np.std(e)), 1), round(2 * (r - np.mean(e)) / len(t), 2)))
                print(race, y, "km", KM[race][i], "(sec, ratio, z, extra neighbours per runner)", o)
def train():
    """Moving crowd on the even-pace line of a round finish: runners within 45 s of the line over the smooth level 2-6 min to either side."""
    for y in YRS:
        f = F(y)
        for clock in ("gun", "chip"):
            T = f.select([f"t{i}" for i in range(12)]).to_numpy(); T = T if clock == "gun" else T - T[:, :1]
            def ex(g, i, h=45):
                x = T[:, i] - g * 60 * K[i] / 42.195; sc = max(K[i] / 42.195, .25); c = (abs(x) < h * sc).sum(); a = abs(x) / sc; s = ((a > 120) & (a < 360)).sum() * h / 240; return c / max(s, 1) - 1, c, s
            Gs = np.arange(180, 361, 5); R = np.array([[ex(g, i)[0] for i in range(1, 12)] for g in Gs]); main = {180, 210, 240, 270, 300, 330}
            pl_ = np.array([g not in main for g in Gs]); print(y, clock, "placebo sd per mat", R[pl_].std(0).round(2))
            for g in sorted(main): print("   ", hms(g * 60), "excess % at", [f"{K[i]:g}:{100*ex(g,i)[0]:+.0f}({ex(g,i)[1]})" for i in range(1, 12)])
    f = F(2026); T = f.select([f"t{i}" for i in range(12)]).to_numpy()
    for clock in ("gun", "chip"):
        X = T if clock == "gun" else T - T[:, :1]
        for g in (180, 210, 240, 270, 300, 330):
            on = [abs(X[:, i] - g * 60 * K[i] / 42.195) < 45 for i in (3, 5, 7, 8, 9, 10)]; m = on[0]; print(clock, "on the", hms(g * 60), "line at 15K", int(m.sum()), "still within 45 s at half,26.8,30,35,40", [round(100 * o[m].mean()) for o in on[1:]], "finish under goal %", round(100 * (X[m, 11] <= g * 60).mean()), "late by median min", round(float(np.median(X[m, 11]) / 60 - g), 1))
def samefin():
    """Same chip finish, how many different races?"""
    for y in YRS:
        f = F(y); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); T = T - T[:, :1]
        for g in (180, 210, 240, 270, 300, 330):
            m = abs(T[:, 11] / 60 - g) <= 2; h = T[m, 5] * g * 60 / T[m, 11] / 60; ps = T[m, 5] / T[m, 11] * 2; q = np.percentile(h, [2.5, 10, 50, 90, 97.5]); print(y, hms(g * 60), "n", int(m.sum()), "half min pct 2.5,10,50,90,97.5", q.round(1), "even is", g / 2, "gap 2.5-97.5", (q[-1] - q[0]).round(1), "negative split %", round(100 * (ps > 1).mean(), 1), "gap at 30K 2.5-97.5 min", np.subtract(*np.percentile(T[m, 8] / 60, [97.5, 2.5])).round(1))
def river():
    """Where is everybody? Positions between mats by straight-line interpolation. Clock from the gun."""
    from datetime import datetime, timezone, timedelta
    for y in YRS:
        f = F(y); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); T0 = np.maximum(T, 0); print(y, "gun", datetime.fromtimestamp(f["gun_unix"][0], timezone(timedelta(hours=8))))
        for m in range(15, 361, 15):
            c = m * 60; p = np.array([np.interp(c, r, K, left=0, right=99) for r in T0]); on = p[(p > 0) & (p < 42.195)]; 
            if len(on) < 50: continue
            h = np.histogram(on, np.arange(0, 42.7, .5))[0]; q = np.percentile(on, [5, 50, 95]); print("  min", m, "on course", len(on), "5-50-95% km", q.round(1), "length", (q[2] - q[0]).round(1), "densest half km", h.argmax() * .5, int(h.max()), "finished", int((p == 99).sum()))
        a = np.histogram(T[:, 11] / 60, np.arange(130, 361, 1))[0]; print("   busiest finish minutes", [(hms((130 + i) * 60), int(a[i])) for i in np.argsort(-a)[:6]])
def alone():
    """Runners who pass the same mat within 10 s of you, by finish time."""
    for y in YRS:
        f = F(y); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); c = f["chip"].to_numpy() / 60; print(y, "median number within +-10 s at km", K[[1, 3, 5, 8, 10, 11]])
        for lo, hi in ((140, 165), (165, 175), (175, 180), (180, 195), (195, 210), (210, 225), (225, 240), (240, 255), (255, 270), (270, 285), (285, 300), (300, 315), (315, 330), (330, 360)):
            m = (c >= lo) & (c < hi); o = []
            for i in (1, 3, 5, 8, 10, 11): t = np.sort(T[:, i]); o.append(int(np.median(np.searchsorted(t, T[m, i] + 10, side="right") - np.searchsorted(t, T[m, i] - 10) - 1)))
            print("  ", hms(lo * 60), int(m.sum()), o)
def freeze():
    from scipy.stats import spearmanr, rankdata
    for y in YRS:
        f = F(y); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); C = T - T[:, :1]; r = rankdata(C[:, 11])
        for i in range(1, 11): x = rankdata(C[:, i]); d = r - x; print(y, "km", K[i], "rank corr", spearmanr(x, r)[0].round(3), "median |move|", int(np.median(abs(d))), "p10/p90", np.percentile(d, [10, 90]).astype(int), "within 100 places %", round(100 * (abs(d) <= 100).mean(), 1))
        x = rankdata(C[:, 5]); g = np.digitize(x, np.linspace(0, len(x), 11)[1:-1]); print("   by decile of rank at half: median move, p10, p90", [(int(np.median((r - x)[g == k])), *np.percentile((r - x)[g == k], [10, 90]).astype(int)) for k in range(10)])
def halfx():
    h, f = load("half", 2026), F(2026)
    for lab, d, n in (("half", h, 5), ("full", f, 5)): print(lab, len(d), "median leg pace over own 5-15K", [round(float((d[f"p{i}"] / ((d["p2"] + d["p3"]) / 2)).median()), 3) for i in range(1, 6)], "start gun", d["gun_unix"][0])
    for s in ("M", "F", None):
        a, b = (d if s is None else d.filter(pl.col("sex") == s) for d in (h, f)); i, j = twins(a, b, .01, ("p1", "p2", "p3")); o = []
        for c in ("p4", "p5"): v = np.log(a[c].to_numpy()[i] / b[c].to_numpy()[j]); o.append((c, round(100 * float(np.median(v)), 2), (100 * boot(v, np.median)).round(2)))
        print("same first 15K, half minus full, %", s, "n", len(i), o)
    r = (h["p5"] / ((h["p2"] + h["p3"]) / 2)).to_numpy(); s2 = ((h["t5"] - h["t2"]) / 11.0975 / ((h["t2"] - h["t0"]) / 10)).to_numpy(); print("half: second 11.1K quicker than first 10K %", round(100 * (s2 < 1).mean(), 1), "slow >15% / >25% at 15-20K", [round(100 * float((h["p4"] / ((h["p2"] + h["p3"]) / 2) > z).mean()), 1) for z in (1.15, 1.25)])
    c = (h["chip"] / 60).to_numpy()
    for lo, hi in ((60, 90), (90, 105), (105, 120), (120, 135), (135, 150), (150, 200)): m = (c >= lo) & (c < hi); print("   half", lo, int(m.sum()), "last 1.1K vs own 5-15K %", round(100 * float(np.median(r[m]) - 1), 1), "2nd half quicker %", round(100 * (s2[m] < 1).mean()))
def simpson():
    """Scan for reversals: a group's raw wall rate / finish against the same comparison inside 20 speed bands."""
    for y in YRS:
        f = F(y).with_columns(foreign=pl.col("country").fill_null("") .is_in(["TW", "TPE"]).not_()); q = np.digitize(f["proj"].to_numpy(), np.quantile(f["proj"], np.linspace(0, 1, 21)[1:-1])); w = f["wall"].to_numpy() * 100.; fade = 100 * np.log((f["late"] / f["base"]).to_numpy()); t0 = f["t0"].to_numpy(); med = np.array([np.median(t0[q == g]) for g in range(20)])[q]
        A = dict(female=(f["sex"] == "F").to_numpy(), foreign=f["foreign"].to_numpy(), age20=(f["age"].fill_null("") == "20").to_numpy(), age50=(f["age"].fill_null("") == "50").to_numpy(), age60=(f["age"].fill_null("") == "60").to_numpy(), late_start=t0 > np.median(t0), first5_slow=(f["p1"] > f["base"]).to_numpy())
        for k, g in A.items():
            o = []
            for v in (w, fade): raw = v[g].mean() - v[~g].mean(); wt = [min((g & (q == s)).sum(), (~g & (q == s)).sum()) for s in range(20)]; o.append((round(raw, 1), round(float(np.average([v[g & (q == s)].mean() - v[~g & (q == s)].mean() if wt[s] else 0 for s in range(20)], weights=wt)), 1)))
            print(y, k, int(g.sum()), "wall raw/adjusted", o[0], "fade % raw/adjusted", o[1], "<<< REVERSED" if o[0][0] * o[0][1] < 0 else "")
def asym():
    """How much better or worse can it still get? Finish against the median runner with the same average pace so far."""
    for y in YRS:
        f = F(y); C = f.select([f"t{i}" for i in range(12)]).to_numpy(); C = C - C[:, :1]
        for i in (1, 3, 5, 6, 8, 9, 10):
            x = C[:, i]; o = np.argsort(x); r = (C[:, 11] / x)[o]; n = 150; s = [(np.percentile(r[max(0, a - n):a + n], [10, 50, 90])) for a in range(0, len(r), 20)]; s = np.array(s) * x[o][::20][:, None] / 60; print(y, "km", K[i], "upside p10 / downside p90, minutes, by position of runner", [(hms(60 * s[a, 1]), (s[a, 0] - s[a, 1]).round(1), (s[a, 2] - s[a, 1]).round(1)) for a in (20, len(s) // 4, len(s) // 2, 3 * len(s) // 4)])
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
