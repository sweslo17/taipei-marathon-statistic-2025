"""Round 8, second-order questions: earlier findings put against each other. python r8_second.py NAME ..."""
import sys
from r7_lib import *
from r7_clock import curves
def C_(y): C = F(y).select([f"t{i}" for i in range(12)]).to_numpy(); return (C - C[:, :1]) / 60
def coll(A): return A[:, 6:10].max(1) > np.log(1.25)  # collapse after 25K, up to 40K
def funnel():
    """On even pace for a goal at each mat, against who made it. Chip."""
    for y in YRS:
        C = C_(y); fin = C[:, 11]
        for g in (180, 210, 240, 270, 300):
            on = [C[:, i] * 42.195 / K[i] < g for i in range(1, 12)]; ten = on[1]; made = fin < g; print(y, hms(g * 60), "on pace at", [(float(K[i + 1]), int(o.sum())) for i, o in enumerate(on)], "| on at 10K and made it %", round(100 * made[ten].mean(), 1), "| finishers who were NOT on pace at 10K %", round(100 * (~ten[made]).mean(), 1), "n", int((made & ~ten).sum()), "| not on at 10K, within 5 min, made it %", round(100 * made[(C[:, 2] * 4.2195 >= g) & (C[:, 2] * 4.2195 < g + 5)].mean(), 1))
def tele():
    """Same legs, same minutes, other finish line: half and full runners with the same 0-5, 5-10K pace. Slower than own 5-10K at 15-20K."""
    h, f = load("half", 2026), F(2026)
    for lab, lo, hi in (("all", 0, 9999), ("<5:00/km", 0, 300), ("5:00-5:40", 300, 340), ("5:40-6:20", 340, 380), (">6:20", 380, 999)):
        a, b = h.filter(pl.col("p2").is_between(lo, hi)), f.filter(pl.col("p2").is_between(lo, hi)); i, j = twins(a, b, .01, ("p1", "p2")); o = []
        for c in ("p3", "p4"): x = (a[c] / a["p2"]).to_numpy()[i]; z = (b[c] / b["p2"]).to_numpy()[j]; o.append((c, "median ratio half/full", np.median(x).round(3), np.median(z).round(3), "slower >10% half/full", round(100 * (x > 1.1).mean(), 1), round(100 * (z > 1.1).mean(), 1), "diff CI", (100 * boot((x > 1.1) * 1. - (z > 1.1))).round(1)))
        print(lab, "pairs", len(i), "elapsed min at 20K", round(float(np.median((b["t4"] - b["t0"]).to_numpy()[j]) / 60)), *o, sep=" | ")
def hazard():
    """New slowdowns (>10%) per 15 minutes on the feet, all runners pooled by elapsed time."""
    for y in YRS:
        A, _ = adj(y); T = C_(y)
        for th in (.10, .25):
            S = A[:, 4:] > np.log(1 + th); ev = S.any(1); k = S.argmax(1); on = np.where(ev, (T[np.arange(len(T)), k + 4] + T[np.arange(len(T)), k + 5]) / 2, np.inf); end = T[:, 11]; o = []
            for a in range(90, 285, 15): risk = (np.minimum(on, end) > a) & (end >= a + 15); e = risk & (on <= a + 15); o.append((hms(a * 60)[:-3], int(risk.sum()), round(100 * e.sum() / risk.sum(), 1)))
            print(y, "slower >", th, "chance in the next 15 min", o)
        w = [np.array([100 * (np.exp(-1) * 0 + 1)])]
def clockrd():
    """Does a clock that reads just under a round time change the next leg? Local jump at the round time against jumps at other minutes."""
    for y in YRS:
        A, _ = adj(y); f = F(y)
        for clock in ("chip", "gun"):
            for i, rounds in ((3, (75, 90)), (5, (90, 105, 120, 135, 150)), (8, (120, 150, 180, 210)), (9, (150, 180, 210, 240))):
                T = C_(y)[:, i] if clock == "chip" else f[f"t{i}"].to_numpy() / 60; v = A[:, i] - A[:, i - 1] if i != 5 else A[:, 5] - A[:, 3]; v = np.clip(v, *np.quantile(v, [.02, .98]))
                def jump(c, h=4): m = abs(T - c) < h; x = T[m] - c; X = np.c_[np.ones(m.sum()), x > 0, x, x * (x > 0)]; return np.linalg.lstsq(X, v[m], rcond=None)[0][1]
                lo, hi = np.quantile(T, [.05, .95]); P = np.array([jump(c) for c in np.arange(lo, hi, 1.) if min(abs(c - r) for r in range(0, 400, 15)) > 1]); r = [(c, round(100 * jump(c), 2), round(float((abs(P) >= abs(jump(c))).mean()), 2)) for c in rounds if lo < c < hi]; print(y, clock, "km", K[i], "(round min, jump %, share of placebo as big)", r)
def brake():
    """Same first 25K. One eases 3-8% at 25-30K, the other holds within 2%. Who is ahead at the finish?"""
    for y in YRS:
        A, _ = adj(y); f = F(y).with_columns(e=pl.Series(A[:, 6:8] @ L[6:8] / L[6:8].sum() - (A[:, 3] + A[:, 5]) / 2), c=pl.Series(A[:, 8:10].max(1) > np.log(1.25)), s=pl.Series((A[:, 5] - A[:, 3])))
        for lab, q in (("all", pl.lit(True)), ("already >5% slower at half-25K", pl.col("s") > .05), ("steady at half-25K", pl.col("s").abs() < .02)):
            a, b = f.filter(q & pl.col("e").is_between(.03, .08)), f.filter(q & (pl.col("e").abs() < .02)); i, j = twins(a, b, .02, ("p2", "p3", "p4", "p6")); d30 = ((a["t8"] - a["t6"]).to_numpy()[i] - (b["t8"] - b["t6"]).to_numpy()[j]); d = ((a["t11"] - a["t8"]).to_numpy()[i] - (b["t11"] - b["t8"]).to_numpy()[j]); print(y, lab, "pairs", len(i), "lost at 25-30K s", np.median(d30), "lost after 30K s", np.median(d), boot(d, np.median).round(), "collapse after 30K eased/held %", round(100 * a["c"].to_numpy()[i].mean()), round(100 * b["c"].to_numpy()[j].mean()))
def reserve():
    """Runners deep in the wall at 35-40K: what happens over the last 2.2K?"""
    for y in YRS:
        A, _ = adj(y); d = A[:, 10] - A[:, 9]; f = F(y)
        for l, lo, hi in (("on own pace (<5%)", -.5, .05), ("5-15% slower", .05, .15), ("15-30%", .15, .3), ("30-50%", .3, .5), (">50%", .5, 2)): m = (np.expm1(A[:, 9]) >= lo) & (np.expm1(A[:, 9]) < hi); print(y, l, int(m.sum()), "change in last 2.2K median %", round(100 * float(np.expm1(np.median(d[m]))), 1), "quicker by >5% :", round(100 * (d[m] < np.log(.95)).mean()), " >10%:", round(100 * (d[m] < np.log(.9)).mean()), "back within 5% of own pace", round(100 * (A[m, 10] < np.log(1.05)).mean(), 1), "within 10%", round(100 * (A[m, 10] < np.log(1.1)).mean(), 1), "raw pace gain s/km", round(float(np.median((f["p10"] - f["p11"]).to_numpy()[m])), 0))
def trainwho():
    """On the 3:00 gun line at 15K: who still makes it?"""
    for y in YRS:
        f = F(y); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); x = np.array([T[:, i] - 10800 * K[i] / 42.195 for i in range(12)]).T; m = abs(x[:, 3]) < 45; ok = f["official"].to_numpy() < 10800; g = m
        for l, k in (("start lag <20 s", T[:, 0] < 20), ("20-60 s", (T[:, 0] >= 20) & (T[:, 0] < 60)), (">60 s", T[:, 0] >= 60), ("ahead of the line at 5K >15 s", x[:, 1] < -15), ("on it at 5K", abs(x[:, 1]) <= 15), ("behind at 5K >15 s", x[:, 1] > 15), ("first half chip <1:29", (T[:, 5] - T[:, 0]) < 5340), ("on the line at 20K & ahead at 25K", x[:, 6] < 0), ("behind at 25K", x[:, 6] > 0)): print(y, l, int((m & k).sum()), "made 3:00 gun %", round(100 * ok[m & k].mean()))
def paradox():
    """Where do the collapses come from? Risk is judged at 25K."""
    for y in YRS:
        A, _ = adj(y); f = F(y); P = f.select([f"p{i}" for i in range(1, 12)]).to_numpy(); c = P[:, 7:].max(1) > 1.25 * P[:, 1:4].mean(1); s = P[:, 5] / P[:, 3] - 1; t = P[:, 3] / P[:, 1] - 1
        G = [("calm", (s <= .032) & (t <= .024)), ("small signs", ~((s <= .032) & (t <= .024)) & (s <= .093)), ("alarm", s > .093)]
        for l, m in G: print(y, l, "runners", int(m.sum()), round(100 * m.mean()), "% | collapse rate", round(100 * c[m].mean(), 1), "| share of all collapses", round(100 * (c & m).sum() / c.sum()), "| first bad leg", [int(((P[m & c][:, 7:] > 1.25 * P[m & c][:, 1:4].mean(1)[:, None]).argmax(1) == k).sum()) for k in range(4)])
        m = G[2][1]; fe = {"female": (f["sex"] == "F").to_numpy(), "faster than 3:45": (f["proj"] < 225).to_numpy(), "eased or steady 15-20K vs 5-10K quicker": t < 0, "25-26.8K already back to <5% of 15-20K": P[:, 6] / P[:, 3] < 1.05, "age 50+": f["age"].is_in(["50", "60"]).fill_null(False).to_numpy(), "slow first 5K": P[:, 0] > P[:, 1:4].mean(1)}
        print("   alarm runners: collapse rate with / without", {k: (round(100 * c[m & v].mean()), round(100 * c[m & ~v].mean()), int((m & v).sum())) for k, v in fe.items()})
def icc():
    """Which parts of a race belong to the person? Same people in 2025 and 2026 against speed-matched strangers."""
    d = pl.read_parquet(ROOT / "cache/same_full.parquet"); print(d.columns[:80])
def formula():
    """The shortest formula at half, 25K, 30K. Trained on one year, tested on the other. Minutes."""
    from sklearn.ensemble import HistGradientBoostingRegressor as HB
    for a, b in ((2026, 2025), (2025, 2026)):
        Ca, Cb = C_(a), C_(b)
        for i in (5, 6, 8):
            leg = lambda C: (C[:, i] - C[:, 4 if i == 5 else 5 if i == 6 else 6]) / (K[i] - K[4 if i == 5 else 5 if i == 6 else 6]); av = lambda C: C[:, i] / K[i]; R = 42.195 - K[i]; ya, yb = Ca[:, 11], Cb[:, 11]; o = [("even", np.median(abs(av(Cb) * 42.195 - yb))), ("last leg pace held", np.median(abs(Cb[:, i] + R * leg(Cb) - yb)))]
            ra = (ya - Ca[:, i]) / R; best = min(((np.median(abs(k * (w * leg(Ca) + (1 - w) * av(Ca)) - ra)), w, k) for w in np.arange(0, 1.6, .1) for k in np.arange(1, 1.15, .01))); _, w, k = best; o.append((f"rest pace = {k:.2f} x ({w:.1f} last leg + {1-w:.1f} average)", np.median(abs(Cb[:, i] + R * k * (w * leg(Cb) + (1 - w) * av(Cb)) - yb)))); X = lambda C: np.diff(C[:, :i + 1], axis=1) / L[:i]; o.append(("boosting", np.median(abs(HB(loss="absolute_error", max_iter=200, learning_rate=.05).fit(X(Ca), ra).predict(X(Cb)) * R + Cb[:, i] - yb)))); print("train", a, "test", b, "km", K[i], [(n, round(float(v), 2)) for n, v in o])
def partial():
    """What each leg still tells once every other leg is known: partial correlations of log pace."""
    for y in YRS: P = np.log(F(y).select([f"p{i}" for i in (1, 2, 3, 4, 6, 8, 9, 10, 11)]).to_numpy()); Q = np.linalg.inv(np.cov(P.T)); d = np.sqrt(np.diag(Q)); R = -Q / np.outer(d, d); print(y, "legs 0-5,5-10,10-15,15-20,H-25,26.8-30,30-35,35-40,40-F\n", R.round(2))
def mediate():
    """Women against men with the same pace up to 15K, 20K, 25K, 30K, 35K: how much advantage is still to come?"""
    for y in YRS:
        a, b = F(y).filter(pl.col("sex") == "F"), F(y).filter(pl.col("sex") == "M")
        for lab, c, k in (("15K", ("p2", "p3"), 3), ("20K", ("p2", "p3", "p4"), 4), ("25K", ("p2", "p3", "p4", "p6"), 6), ("30K", ("p3", "p4", "p6", "p8"), 8), ("35K", ("p4", "p6", "p8", "p9"), 9)):
            i, j = twins(a, b, .02, c); z = ((a["t11"] - a[f"t{k}"]).to_numpy()[i] - (b["t11"] - b[f"t{k}"]).to_numpy()[j]) / 60; print(y, "same to", lab, "pairs", len(i), "women minus men after it: mean min", z.mean().round(2), boot(z).round(2), "median", np.median(z).round(2), "per km s", (60 * z.mean() / (42.195 - K[k])).round(1))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
