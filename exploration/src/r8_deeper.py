"""Round 8, checks and third layer. python r8_deeper.py NAME ..."""
import sys
from r7_lib import *
from r8_second import C_
def rtm():
    """Is the last-2.2K revival only regression to the mean? Same selection one leg earlier, where no finish line is near."""
    for y in YRS:
        A, _ = adj(y)
        for l, lo, hi in (("15-30%", .15, .3), ("30-50%", .3, .5), (">50%", .5, 2)):
            o = []
            for s, n in ((8, 9), (9, 10)): e = np.expm1(A[:, s]); m = (e >= lo) & (e < hi); d = A[m, n] - A[m, s]; o.append((f"slow at leg {s+1}, change at leg {n+1}", int(m.sum()), "median %", round(100 * float(np.expm1(np.median(d))), 1), (100 * np.expm1(boot(d, np.median))).round(1), "quicker >5%", round(100 * (d < np.log(.95)).mean())))
            m = (np.expm1(A[:, 8]) >= lo) & (np.expm1(A[:, 9]) >= lo) & (np.expm1(A[:, 8]) < hi); d = A[m, 10] - A[m, 9]; print(y, l, *o, "| slow at BOTH 30-35 and 35-40K", int(m.sum()), round(100 * float(np.expm1(np.median(d))), 1), "quicker >5%", round(100 * (d < np.log(.95)).mean()))
def perkm():
    """First slowdown >10% per km and per 15 min: is there a peak?"""
    for y in YRS:
        A, _ = adj(y); S = np.maximum.accumulate(A[:, 4:] > np.log(1.1), axis=1); s = np.r_[1, 1 - S.mean(0)]; h = -np.diff(np.log(s)) / L[4:]; print(y, "chance per km by leg % (20-H, H-25, 25-26.8, 26.8-30, 30-35, 35-40, 40-F)", (100 * h).round(2))
        for l, lo, hi in PACE: m = F(y)["proj"].is_between(lo, hi).to_numpy(); s = np.r_[1, 1 - S[m].mean(0)]; print("  ", l, (100 * -np.diff(np.log(s)) / L[4:]).round(2))
def person():
    """Same person in both years. Correlation of each trait, against pairs of strangers with the same speed."""
    d = pl.read_parquet(ROOT / "cache/same_pairs.parquet"); T = {}
    for y in (2025, 2026): f = F(y); T[y] = (f["bib"].cast(str).to_list(), f)
    ix = {y: {b: k for k, b in enumerate(T[y][0])} for y in T}; best = None
    for ca, cb in ((2025, 2026), (2026, 2025)):
        P = [(ix[ca].get(str(a)), ix[cb].get(str(b))) for a, b in zip(d["a_bib"], d["b_bib"])]; P = [(a, b) for a, b in P if a is not None and b is not None]; best = (ca, cb, P) if best is None or len(P) > len(best[2]) else best
    ca, cb, P = best; i, j = np.array(P).T; print("pairs", len(P), ca, cb)
    def tr(y): A, _ = adj(y); f = F(y); q = np.digitize(f["proj"].to_numpy(), np.quantile(f["proj"], np.linspace(0, 1, 21)[1:-1])); X = {"speed 5-20K": np.log(f["base"].to_numpy()), "first 5K relative": A[:, 0], "drift 5-20K": A[:, 3] - A[:, 1], "hill half-25K": A[:, 5] - A[:, 3], "fade after 30K": A[:, 8:10].mean(1), "last 2.2K kick": A[:, 10] - A[:, 9]}; return {k: (v if k.startswith("speed") else v - np.array([np.median(v[q == g]) for g in range(20)])[q]) for k, v in X.items()}, f["proj"].to_numpy()
    (a, pa), (b, pb) = tr(ca), tr(cb); from scipy.stats import spearmanr
    for k in a:
        u, v = a[k][i], b[k][j]; r = spearmanr(u, v)[0]; ci = np.percentile([spearmanr(u[s], v[s])[0] for s in (rng.integers(len(u), size=len(u)) for _ in range(300))], [2.5, 97.5]); o = np.argsort(pb[j]); st = np.empty(len(j), int); st[o] = j[np.roll(o, 7)]; print(k, "same person r", round(float(r), 2), ci.round(2), "speed-matched stranger r", round(float(spearmanr(u, b[k][st])[0]), 2))
def relay():
    """A synthetic race. Every leg is drawn from a real runner with a similar pace on the leg before, and nothing older. Then with two legs of memory."""
    from scipy.spatial import cKDTree
    for y in YRS:
        P = np.log(F(y).select([f"p{i}" for i in range(1, 12)]).to_numpy()); n = len(P); real = np.exp(P)
        def stat(Z): X = np.exp(Z); t = X @ L / 60; b = X[:, 1:4].mean(1); return dict(wall=round(100 * (X[:, 4:].max(1) > 1.25 * b).mean(), 1), median=hms(60 * np.median(t)), p10=hms(60 * np.quantile(t, .1)), p90=hms(60 * np.quantile(t, .9)), sub3=int((t < 180).sum()), sub4=int((t < 240).sum()), neg=round(100 * float((X[:, 5:] @ L[5:] / L[5:].sum() < X[:, :5] @ L[:5] / L[:5].sum()).mean()), 1))
        print(y, "real", stat(P))
        for mem in (1, 2, 3):
            Z = np.empty_like(P); s = rng.integers(n, size=n); Z[:, 0] = P[s, 0]
            for k in range(1, 11): c = list(range(max(0, k - mem), k)); _, nb = cKDTree(P[:, c]).query(Z[:, c], 25); pick = nb[np.arange(n), rng.integers(25, size=n)]; Z[:, k] = P[pick, k] + (Z[:, k - 1] - P[pick, k - 1])
            print(y, "synthetic, memory of", mem, "legs", stat(Z))
def floor():
    """Error floor: two runners with the same legs so far. Their typical gap bounds what pace alone can predict."""
    from scipy.spatial import cKDTree
    for y in YRS:
        P = np.log(F(y).select([f"p{i}" for i in range(1, 12)]).to_numpy()); C = C_(y)
        for i in (5, 6, 8, 9): use = [k for k in range(1, i) if L[k] > 1.5]; q, nb = cKDTree(P[:, use]).query(P[:, use], 2, p=np.inf); m = q[:, 1] < .015; r = (C[:, 11] - C[:, i]) / (C[:, i]); g = abs(r[m] - r[nb[m, 1]]) * C[m, i]; last = C[:, i] + (42.195 - K[i]) * np.exp(P[:, i - 1]) / 60; print(y, "km", K[i], "twins", int(m.sum()), "median gap min", round(float(np.median(g)), 2), "so best possible median error about", round(float(np.median(g)) / 2**.5, 2), "| last-leg rule on the same runners", round(float(np.median(abs(last - C[:, 11])[m])), 2))
def rule():
    """The one-line rule at 25K by speed and sex, both years. Rule: finish = time at 25K + 17.2 km at the pace of half-25K."""
    for y in YRS:
        C = C_(y); f = F(y); pj = f["proj"].to_numpy(); p6 = (C[:, 6] - C[:, 5]) / (K[6] - K[5]); a = C[:, 6] + 17.195 * p6; e = C[:, 6] * 42.195 / 25; t = C[:, 11]
        for l, m in [("all", pj > 0)] + [(l, (pj >= lo) & (pj < hi)) for l, lo, hi in PACE] + [("women", (f["sex"] == "F").to_numpy()), ("men", (f["sex"] == "M").to_numpy())]: print(y, l, int(m.sum()), "rule error median", np.median(abs(a - t)[m]).round(1), "bias (real - rule)", np.median((t - a)[m]).round(1), "| average pace error", np.median(abs(e - t)[m]).round(1), "bias", np.median((t - e)[m]).round(1), "| rule within 5 min %", round(100 * (abs(a - t)[m] < 5).mean()), "average", round(100 * (abs(e - t)[m] < 5).mean()))
def meta():
    """Do findings repeat? 600 random two- and three-way groups: effect on wall rate in 2026 against 2025, and the winner's curse."""
    def feats(y): f = F(y); P = f.select([f"p{i}" for i in range(1, 5)]).to_numpy(); b = f["base"].to_numpy(); cut = lambda v: [v <= np.quantile(v, .33), v >= np.quantile(v, .67)]; t0 = f["t0"].to_numpy(); X = [(f["sex"] == "F").to_numpy(), (f["sex"] == "M").to_numpy(), f["age"].is_in(["20", "30"]).fill_null(False).to_numpy(), f["age"].is_in(["50", "60"]).fill_null(False).to_numpy(), f["country"].is_in(["TW", "TPE"]).fill_null(False).to_numpy(), (~f["country"].is_in(["TW", "TPE"]).fill_null(False)).to_numpy()] + cut(P[:, 0] / b) + cut(P[:, 3] / P[:, 1]) + cut(b) + cut(t0) + cut(f["bib"].cast(int).to_numpy() % 10); return X, f["wall"].to_numpy() * 1.
    import itertools
    (Xa, wa), (Xb, wb) = feats(2026), feats(2025); R = []
    for r in (1, 2, 3):
        for c in itertools.combinations(range(len(Xa)), r):
            m, n = (np.logical_and.reduce([X[k] for k in c]) for X in (Xa, Xb))
            if m.sum() >= 80 and n.sum() >= 80: R.append((wa[m].mean() / wa.mean(), wb[n].mean() / wb.mean(), m.sum()))
    R = np.array(R); print("groups", len(R), "correlation of relative risk", np.corrcoef(R[:, 0], R[:, 1])[0, 1].round(2), "same direction %", round(100 * ((R[:, 0] > 1) == (R[:, 1] > 1)).mean())); o = np.argsort(-R[:, 0])[:20]; print("top 20 of 2026: risk ratio 2026", R[o, 0].mean().round(2), "same groups 2025", R[o, 1].mean().round(2)); o = np.argsort(R[:, 0])[:20]; print("safest 20 of 2026", R[o, 0].mean().round(2), "2025", R[o, 1].mean().round(2))
def hmm():
    """Three hidden states on course-free pace, fitted by EM on 2026. Where do runners sit, and for how long?"""
    from scipy.stats import norm
    for y in YRS:
        A, _ = adj(y); X = A[:, [4, 5, 7, 8, 9, 10]]; X = np.clip(X, -.2, 1); n, T = X.shape; S = 3; mu = np.array([0., .1, .3]); sd = np.array([.03, .05, .15]); Pi = np.array([.9, .08, .02]); M = np.full((3, 3), .1) + np.eye(3) * .7
        for _ in range(60):
            B = np.stack([norm.pdf(X, mu[s], sd[s]) for s in range(S)], 2) + 1e-300; a = np.zeros((n, T, S)); c = np.zeros((n, T)); a[:, 0] = Pi * B[:, 0]; c[:, 0] = a[:, 0].sum(1); a[:, 0] /= c[:, :1]
            for t in range(1, T): a[:, t] = (a[:, t - 1] @ M) * B[:, t]; c[:, t] = a[:, t].sum(1); a[:, t] /= c[:, t:t + 1]
            b = np.ones((n, T, S)); xi = np.zeros((3, 3))
            for t in range(T - 2, -1, -1): z = B[:, t + 1] * b[:, t + 1] / c[:, t + 1:t + 2]; b[:, t] = z @ M.T; xi += (a[:, t][:, :, None] * M * z[:, None, :]).sum(0)
            g = a * b; g /= g.sum(2, keepdims=True); Pi = g[:, 0].mean(0); M = xi / xi.sum(1, keepdims=True); w = g.sum((0, 1)); mu = (g * X[:, :, None]).sum((0, 1)) / w; sd = np.sqrt((g * (X[:, :, None] - mu)**2).sum((0, 1)) / w)
        print(y, "states mean slowdown", np.expm1(mu).round(3), "sd", sd.round(3), "\n transitions\n", M.round(3), "\n share by leg\n", g.mean(0).round(2).T, "never left state 1 %", round(100 * float((g.argmax(2) == 0).all(1).mean()), 1))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
