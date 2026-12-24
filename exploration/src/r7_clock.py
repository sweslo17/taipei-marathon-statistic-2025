"""Round 7: does slowing down follow the distance or the hours on the legs? python r7_clock.py [align|same|dnf|half|null|clumpwho]"""
import sys
from r7_lib import *
def curves(y, th=.10, base=(2, 3, 4), course=True, minleg=5, fine=None, sub=None):
    """Share that has slowed by more than th, at the end of each leg. Baseline legs can change. Outcome legs start after the baseline."""
    f = F(y); 
    if sub is not None: f = f.filter(sub)
    p = f.select([f"p{i}" for i in range(1, 12)]).to_numpy(); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); T = (T - T[:, :1]) / 60; b = np.array(base) - 1; own = (p[:, b] @ L[b]) / L[b].sum(); pj = own * 42.195 / 60; r = np.log(p / own[:, None])
    edges = [0, 195, 225, 255, 285, 999] if fine is None else fine; G = []
    late = r[:, 5:] @ L[5:]
    for lo, hi in zip(edges, edges[1:]):
        m = (pj >= lo) & (pj < hi); s = m & (late <= np.quantile(late[m], .25)); c = np.median(r[s], 0) if course else 0; S = np.maximum.accumulate((r[m] - c)[:, minleg - 1:] > np.log(1 + th), axis=1); G.append((np.median(pj[m]), K[minleg:], np.median(T[m][:, minleg:], 0), S.mean(0), int(m.sum())))
    return G
def spread(G, a):
    X = [(km * (p / 240)**(-a), s) for p, km, _, s, _ in G]; lo, hi = max(x[0][0] for x in X), min(x[0][-1] for x in X); g = np.linspace(lo, hi, 25); return 100 * np.mean(np.std([np.interp(g, *x) for x in X], axis=0))
def best(G): A = np.arange(.5, -2.01, -.05); s = [spread(G, a) for a in A]; return round(float(A[int(np.argmin(s))]), 2), round(spread(G, 0), 1), round(spread(G, -1), 1)
def align():
    """best exponent, spread by distance (a=0), spread by time (a=-1)"""
    for y in YRS:
        for lab, k in (("main", {}), ("slower >5%", dict(th=.05)), ("slower >15%", dict(th=.15)), ("slower >25%", dict(th=.25)), ("baseline 5-10K, outcome after 20K", dict(base=(2,))), ("baseline 0-5K", dict(base=(1,))), ("baseline 5-15K", dict(base=(2, 3))), ("no course correction", dict(course=False)), ("men", dict(sub=pl.col("sex") == "M")), ("women", dict(sub=pl.col("sex") == "F")), ("ages 40-59", dict(sub=pl.col("age").is_in(["40", "50"]))), ("ten narrow groups", dict(fine=[0, 180, 195, 210, 225, 240, 255, 270, 285, 300, 999])), ("only faster than 4:15", dict(fine=[0, 180, 195, 210, 225, 240, 255])), ("only slower than 3:45", dict(fine=[225, 240, 255, 270, 285, 300, 330]))): G = curves(y, **k); print(y, lab, "exponent, by km, by time", best(G), "n", [g[4] for g in G])
        f = F(y); b = []
        for _ in range(100): FULL[y] = f[rng.integers(len(f), size=len(f))]; b.append(best(curves(y))[0])
        FULL[y] = f; print(y, "bootstrap exponent 95%", np.percentile(b, [2.5, 50, 97.5]).round(2))
def same():
    """The two readings side by side."""
    for y in YRS:
        G = curves(y); print(y, "at km 25/30/35", [[round(100 * float(np.interp(k, km, s))) for _, km, _, s, _ in G] for k in (25, 30, 35)]); print("   at minute 120/150/180/210", [[round(100 * float(np.interp(t, tt, s, left=np.nan, right=np.nan))) if tt[0] <= t <= tt[-1] else None for _, _, tt, s, _ in G] for t in (120, 135, 150, 165, 180, 210)])
def dnf():
    """Same with dropouts counted as slowed from the first mat they miss."""
    for y in YRS:
        d = load("full", y, finishers=False); d = d.filter(pl.all_horizontal(pl.col(f"t{i}") > 0 for i in range(1, 6))); T = d.select([f"t{i}" for i in range(12)]).to_numpy().astype(float); T[T <= 0] = np.nan; T = (T - T[:, :1]) / 60; p = np.diff(T, axis=1) / L; own = p[:, 1:4].mean(1); pj = own * 42.195; r = np.log(p / own[:, None]); G = []
        fin = np.isfinite(T[:, 11])
        for l, lo, hi in PACE:
            m = (pj >= lo) & (pj < hi); q = m & np.isfinite(r).all(1); late = r[:, 5:] @ L[5:]; s = q & (late <= np.nanquantile(late[q], .25)); c = np.median(r[s], 0); lastseen = np.array([np.where(np.isfinite(t))[0].max() for t in T[m]]); Z = (r[m] - c)[:, 4:] > np.log(1.1); Z |= np.arange(5, 12)[None] > lastseen[:, None]; S = np.maximum.accumulate(Z, axis=1); G.append((np.median(pj[m]), K[5:], np.nanmedian(T[m][:, 5:], 0), S.mean(0), int(m.sum())))
        print(y, "with dropouts", best(G), [(g[4], (100 * g[3]).round()) for g in G], "no finish", int((~fin).sum()))
def null():
    """What a pure distance rule, or a pure time rule, would show with the same runners: checks the method can tell them apart."""
    y = 2026; f = F(y); pj = f["proj"].to_numpy(); ed = [195, 225, 255, 285]
    for true in (0., -.5, -1.):
        o = []
        for _ in range(10):
            on = 38 * rng.weibull(3.0, len(pj)) * 1.12 * (pj / 240)**true; g = np.digitize(pj, ed); G = [(np.median(pj[g == k]), K[5:], None, (on[g == k][:, None] <= K[5:]).mean(0), 0) for k in range(5)]; o.append(best(G)[0])
        print("planted exponent", true, "recovered", np.mean(o).round(2), "+-", np.std(o).round(2))
def half():
    """The 2026 half: slower than own 5-10K by >10% at 10-15, 15-20, 20-21.1."""
    h = load("half", 2026); p = h.select([f"p{i}" for i in range(1, 6)]).to_numpy(); T = h.select([f"t{i}" for i in range(6)]).to_numpy(); T = (T - T[:, :1]) / 60; pj = p[:, 1] * 21.0975 / 60; ed = [0, 105, 120, 135, 150, 165, 999]
    for lo, hi in zip(ed, ed[1:]): m = (pj >= lo) & (pj < hi); r = p[m] / p[m][:, 1:2]; print("half", lo, int(m.sum()), "min at 15/20/end", np.median(T[m][:, 3:], 0).round(), "slowed %", (100 * np.maximum.accumulate(r[:, 2:] > 1.10, axis=1).mean(0)).round(1))
def clumpwho():
    """Extra neighbours within 3 s, by speed group and by mat."""
    for race, y in (("full", 2026), ("full", 2025), ("half", 2026)):
        f = F(y) if race == "full" else load("half", y); c = f["chip"].to_numpy() / 60; n = len(KM[race]); ed = (0, 180, 195, 210, 225, 240, 270, 400) if race == "full" else (0, 95, 105, 120, 135, 150, 250)
        for lo, hi in zip(ed, ed[1:]):
            m = (c >= lo) & (c < hi); o = []
            for i in range(1, n):
                t = np.sort(f[f"t{i}"].to_numpy()[m]); pr = lambda t: (lambda t: (np.searchsorted(t, t + 3, side="right") - np.arange(len(t)) - 1).sum())(np.sort(t)); e = np.mean([pr(t + rng.integers(-45, 46, len(t))) for _ in range(12)]); o.append((KM[race][i], round(pr(t) / e, 2)))
            print(race, y, lo, hi, int(m.sum()), o)
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
