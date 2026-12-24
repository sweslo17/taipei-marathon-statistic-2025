"""Round 9, audit part two: definitions, resolution, selection. python r9_audit2.py NAME ..."""
import sys
from r7_lib import *
from r7_clock import curves, best
from r8_second import C_
def pct(x): return round(100 * float(np.mean(x)), 1)
def clocklogit():
    """Person-level test of time against distance. Chance to start slowing in each leg, given (a) km, (b) minutes. How much does own speed still add?"""
    from sklearn.linear_model import LogisticRegression as LR
    for y in YRS:
        A, _ = adj(y); T = C_(y); pj = np.log(F(y)["base"].to_numpy())
        for th in (.10, .15, .25):
            S = A[:, 4:] > np.log(1 + th); k = np.where(S.any(1), S.argmax(1), 7); R = [(i, j, j == k[i]) for i in range(len(S)) for j in range(min(k[i] + 1, 7))]; i, j, e = np.array(R).T; e = e.astype(int); mid = (K[4:11] + K[5:12]) / 2; km = mid[j]; mn = (T[i, j + 4] + T[i, j + 5]) / 2; dur = np.log(T[i, j + 5] - T[i, j + 4]); ln = np.log(L[4:][j]); v = pj[i] - pj.mean()
            def ll(x, own, off): sp = [np.clip(x - q, 0, None) for q in np.quantile(x, [.2, .4, .6, .8])]; X = np.column_stack([x, *sp, off] + ([own] if own is not None else [])); X = (X - X.mean(0)) / X.std(0); m = LR(C=1e3, max_iter=500).fit(X, e); p = np.clip(m.predict_proba(X)[:, 1], 1e-9, 1 - 1e-9); return (np.log(np.where(e, p, 1 - p))).sum(), m.coef_[0][-1]
            a, b = ll(km, None, ln)[0], ll(mn, None, dur)[0]; a2, ca = ll(km, v, ln); b2, cb = ll(mn, v, dur); print(y, "th", th, "log-lik km only", round(a), "minutes only", round(b), "| minutes better by", round(b - a), "| own speed adds: given km", round(a2 - a), "coef", round(ca, 2), "| given minutes", round(b2 - b), "coef", round(cb, 2))
def course():
    """The course estimate decides the headline. Change who counts as steady."""
    import r7_clock
    for y in YRS:
        f = F(y); p = f.select([f"p{i}" for i in range(1, 12)]).to_numpy(); r = np.log(p / f["base"].to_numpy()[:, None]); pj = f["proj"].to_numpy(); late = r[:, 5:] @ L[5:]; T = C_(y)
        for q in (.05, .1, .25, .5): 
            for pooled in (0, 1):
                G = []; cp = np.median(r[late <= np.quantile(late, q)], 0)
                for _, lo, hi in PACE: m = (pj >= lo) & (pj < hi); c = cp if pooled else np.median(r[m & (late <= np.quantile(late[m], q))], 0); S = np.maximum.accumulate((r[m] - c)[:, 4:] > np.log(1.1), axis=1); G.append((np.median(pj[m]), K[5:], np.median(T[m][:, 5:], 0), S.mean(0), int(m.sum())))
                print(y, "steadiest", q, "one course for all" if pooled else "course per speed group", "exponent, by km, by time", best(G))
def peak():
    """Could mats every 5 km hide a real wall at one place? Plant one and see what the same method shows."""
    T = C_(2026); pj = F(2026)["proj"].to_numpy(); n = len(T)
    def chance(on): S = np.maximum.accumulate(on[:, None] <= K[5:], axis=1); s = np.r_[1, 1 - S.mean(0)]; return (100 * -np.diff(np.log(np.clip(s, 1e-6, 1))) / L[4:]).round(1)
    A, _ = adj(2026); S = A[:, 4:] > np.log(1.1); print("real, % per km by leg (20-H,H-25,25-26.8,26.8-30,30-35,35-40,40-F)", (100 * -np.diff(np.log(np.r_[1, 1 - np.maximum.accumulate(S, axis=1).mean(0)])) / L[4:]).round(1))
    for sd in (1, 2, 4): on = np.where(rng.random(n) < .58, rng.normal(30.5, sd, n), 99); print("planted wall at 30.5K, sd", sd, chance(on))
    for th in (1.1, 1.15, 1.25):
        for l, lo, hi in PACE: m = (pj >= lo) & (pj < hi); s = np.r_[1, 1 - np.maximum.accumulate(A[m][:, 4:] > np.log(th), axis=1).mean(0)]; print("  th", th, l, (100 * -np.diff(np.log(s)) / L[4:]).round(1))
def dropouts():
    """Put the people who did not finish back in: asymmetry at half and the share of collapses."""
    for y in YRS:
        d = load("full", y, finishers=False).filter(pl.col("t5") > 0); T = d.select([f"t{i}" for i in range(12)]).to_numpy().astype(float); T[T <= 0] = np.nan; T = (T - T[:, :1]) / 60; h = T[:, 5]; fin = np.where(d["fin"].to_numpy(), T[:, 11], np.inf); fin = np.where(np.isnan(fin), np.inf, fin)
        for g in (90, 105, 120, 135): m = abs(h - g) < 1.5; x = np.sort(fin[m] * g / h[m]); q = [x[int(len(x) * p)] for p in (.1, .5, .9)]; print(y, g, int(m.sum()), "no finish", int(np.isinf(x).sum()), "early 10%", round(q[1] - q[0], 1), "late 10%", round(q[2] - q[1], 1), "ratio", round((q[2] - q[1]) / (q[1] - q[0]), 1))
def thresholds():
    """Alarm level against share of collapses found. And the wall counted after 25K or 30K."""
    for y in YRS:
        P = np.diff(C_(y), axis=1) / L; s = P[:, 5] / P[:, 3] - 1
        for big in (1.15, 1.25, 1.4): c = P[:, 7:].max(1) > big * P[:, 1:4].mean(1); print(y, "collapse >", big, int(c.sum()), [(t, "flagged %", pct(s > t), "of them", pct(c[s > t]), "share of collapses", pct(s[c] > t)) for t in (.05, .07, .093, .12)])
def clumps():
    """Are quick runners really more clumped, or only less diluted? Thin every group to the same number of runners."""
    f = F(2026); c = f["chip"].to_numpy() / 60; r8 = np.random.default_rng(3); pr = lambda t: (np.searchsorted(np.sort(t), np.sort(t) + 3, side="right") - np.arange(len(t)) - 1).sum()
    for l, lo, hi in (("<3:00", 0, 180), ("3:00-3:30", 180, 210), ("3:45-4:00", 225, 240), ("4:30-5:00", 270, 300)):
        m = (c >= lo) & (c < hi); o = []
        for i in (4, 6, 8, 11): t = f[f"t{i}"].to_numpy()[m]; e = np.mean([pr(t + r8.integers(-45, 46, len(t))) for _ in range(30)]); x = pr(t); o.append((float(K[i]), "ratio", round(x / e, 2), "extra companions per runner", round(2 * (x - e) / len(t), 2)))
        print(l, int(m.sum()), o)
def linewidth():
    """The 3:00 train with other widths and another boarding point."""
    for y in YRS:
        f = F(y); T = f.select([f"t{i}" for i in range(12)]).to_numpy(); ok = f["official"].to_numpy() < 10800
        for i in (2, 3, 5):
            for w in (20, 45, 90): m = abs(T[:, i] - 10800 * K[i] / 42.195) < w; print(y, "board at", K[i], "+-", w, "s", int(m.sum()), "made it %", pct(ok[m]), "on the line at 40K", pct(abs(T[m, 10] - 10800 * 40 / 42.195) < w))
def lostdef():
    for y in YRS:
        P = np.diff(C_(y), axis=1) / L
        for l, b in (("5-20K", P[:, 1:4].mean(1)), ("5-15K", P[:, 1:3].mean(1)), ("0-20K", P[:, :4].mean(1)), ("half", C_(y)[:, 5] / K[5])): x = np.clip(((P - b[:, None]) * L)[:, 5:].sum(1), 0, None); o = np.sort(x)[::-1]; print(y, l, "days", (x.sum() / 1440).round(1), "top fifth", (o[:len(o) // 5].sum() / o.sum()).round(3), "median min", np.median(x).round(1))
def equalcut():
    """Half against full cut at the same share of the race: 10 of 21.1K and 20 of 42.2K (47.4% each)."""
    h = load("half", 2026); a = ((h["t5"] - h["t2"]) / 11.0975 < (h["t2"] - h["t0"]) / 10).to_numpy()
    for y in YRS: C = C_(y); b = (C[:, 11] - C[:, 4]) / 22.195 < C[:, 4] / 20; c = (C[:, 10] - C[:, 4]) / 20 < C[:, 4] / 20; print("half 2026", pct(a), "full", y, pct(b), "| without the last kick: half to 20K", pct(((h["t4"] - h["t2"]) < (h["t2"] - h["t0"])).to_numpy()), "full to 40K", pct(c))
def markovtest():
    """Do older legs add anything once the last leg is known? Cross-validated error of the next leg."""
    from sklearn.ensemble import HistGradientBoostingRegressor as HB
    from sklearn.model_selection import cross_val_predict
    from sklearn.linear_model import LinearRegression as LN
    from sklearn.preprocessing import PolynomialFeatures as PF
    from sklearn.pipeline import make_pipeline as mp
    for y in YRS:
        P = np.log(np.diff(C_(y), axis=1) / L); LEG = [0, 1, 2, 3, 5, 7, 8, 9, 10]; nm = ["0-5", "5-10", "10-15", "15-20", "H-25", "26.8-30", "30-35", "35-40", "40-F"]
        for t in range(2, 9):
            o = []
            for mem in (1, 2, t): X = P[:, LEG[t - mem:t]]; e = P[:, LEG[t]] - cross_val_predict(mp(PF(2), LN()), X, P[:, LEG[t]], cv=5); o.append(100 * float(np.sqrt(np.mean(e**2))))
            print(y, nm[t], "error % with 1, 2, all earlier legs", np.round(o, 2), "variance removed by legs older than the last", round(100 * (1 - (o[2] / o[0])**2), 1), "%")
def reliab():
    """Trait correlation, corrected for about 11% wrong matches, and for speed bands. Permutation p."""
    d = pl.read_parquet(ROOT / "cache/same_pairs.parquet"); a, b = d["late"] / d["base"], d["late6"] / d["base6"]; from scipy.stats import spearmanr, rankdata
    def res(v, s): q = np.digitize(s, np.quantile(s, np.linspace(0, 1, 11)[1:-1])); return np.concatenate([[0]])if 0 else np.array([x - np.median(v[q == k]) for x, k in zip(v, q)])
    u, v = res(a.to_numpy(), d["base"].to_numpy()), res(b.to_numpy(), d["base6"].to_numpy()); r = spearmanr(u, v)[0]; p = np.array([spearmanr(u, rng.permutation(v))[0] for _ in range(1000)]); print("n", len(u), "fade r", round(float(r), 3), "permutation max", p.max().round(3), "corrected for 11% wrong pairs", round(float(r) / .89, 2)); w = (d["wall"].to_numpy(), d["wall6"].to_numpy()); print("wall in 2026 if wall in 2025", pct(w[1][w[0]]), "if not", pct(w[1][~w[0]]))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
