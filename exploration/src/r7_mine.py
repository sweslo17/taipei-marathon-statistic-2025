"""Round 7, time-series and process methods. python r7_mine.py [shape|scale|thermo|hold|lost|wobble|patterns|tree]"""
import sys, collections
from r7_lib import *
G = np.arange(0, 42.2, .1); CELL = np.minimum(np.searchsorted(K, G + .05, side="right") - 1, 10); KN = np.arange(15, 39.6, .5)
def basis(kind):
    """Leg averages of a unit collapse that begins at each knot. step = jump to a new level. ramp = steady decline to the finish."""
    B = []
    for k in KN:
        z = (G >= k) * 1.0 if kind == "step" else np.clip((G - k) / (42.195 - k), 0, None); B.append([z[CELL == i].mean() for i in range(11)])
    return np.array(B)
def fit(Z, kind, use):
    """Weighted least squares, level + knot + size. Returns best SSE, knot, size for each row."""
    w = L[use] / L[use].sum(); B = basis(kind)[:, use]; Z = Z[:, use]; Zc = Z - (Z @ w)[:, None]; Bc = B - (B @ w)[:, None]; bb = (Bc**2) @ w; zb = (Zc * w) @ Bc.T; sse = ((Zc**2) @ w)[:, None] - np.clip(zb, 0, None)**2 / bb; j = sse.argmin(1); r = np.arange(len(Z)); return sse[r, j], KN[j], (np.clip(zb, 0, None) / bb)[r, j]
def shape():
    for y in YRS:
        A, _ = adj(y); w = F(y)["wall"].to_numpy(); Z = A[w]
        for lab, use in (("all legs", np.arange(11)), ("without last 2.2K", np.arange(10))):
            s, ks, hs = fit(Z, "step", use); r, kr, hr = fit(Z, "ramp", use); print(y, lab, "wall n", len(Z), "ramp fits better %", round(100 * (r < s).mean(), 1), "clear winner (SSE 2x) ramp/step", round(100 * (r * 2 < s).mean(), 1), round(100 * (s * 2 < r).mean(), 1), "median knot step/ramp", np.median(ks), np.median(kr), "size", np.median(hs).round(2), np.median(hr).round(2))
            # calibration: simulated pure steps / pure ramps, noise taken from the residuals of steady runners
            N = A[~w]; N = N - np.average(N, axis=1, weights=L)[:, None]; e = N[rng.integers(len(N), size=len(Z))]
            for true, k, h in (("step", ks, hs), ("ramp", kr, hr)):
                B = basis(true); X = B[np.searchsorted(KN, k)] * h[:, None] + e; a, b = fit(X, "step", use)[0], fit(X, "ramp", use)[0]; print("    simulated", true, "-> called ramp %", round(100 * (b < a).mean(), 1))
        J = np.diff(Z[:, 3:10], axis=1); up = Z[:, 4:10].max(1) - Z[:, 3]; print(y, "largest single leg-to-leg jump as share of the total rise, median", np.median(J.max(1) / up).round(2), "legs that get slower", np.median((J > .02).sum(1)))
        q = Z[:, 9] - Z[:, 8]; print(y, "wall runners: 35-40K compared with 30-35K, share still getting >3% slower", round(100 * (q > .03).mean()), "stable within 3%", round(100 * (abs(q) <= .03).mean()), "recovering >3%", round(100 * (q < -.03).mean()))
def scale():
    """Is the wall at a distance or at a time? onset km ~ pace^a. a=0 distance, a=-1 time."""
    from scipy.stats import theilslopes
    for y in YRS:
        A, _ = adj(y); b = F(y)["base"].to_numpy(); t = F(y).select([f"t{i}" for i in range(12)]).to_numpy(); t = t - t[:, :1]
        for th in (.10, .15, .22):
            S = np.maximum.accumulate((A[:, 4:10] > np.log(1 + th)), axis=1); any_ = S.any(1); k = S.argmax(1) + 4
            km = K[k]; # start of the first slow leg
            i = np.where(any_)[0]; x = np.log(b[i]); z = np.log(km[i]); s = [np.polyfit(x[j], z[j], 1)[0] for j in (rng.integers(len(i), size=len(i)) for _ in range(300))]; print(y, "threshold", th, "n", len(i), "a =", np.polyfit(x, z, 1)[0].round(3), np.percentile(s, [2.5, 97.5]).round(3), "mean onset km / elapsed min by pace", [(l, round(float(km[i][m].mean()), 1), round(float(t[i, k[i]][m].mean() / 60))) for l, lo, hi in PACE for m in [(b[i] * 42.195 / 60 >= lo) & (b[i] * 42.195 / 60 < hi)]])
        # ramp knots for wall runners
        w = F(y)["wall"].to_numpy(); _, kr, _ = fit(A[w], "ramp", np.arange(10)); x = np.log(b[w]); print(y, "ramp knot a", np.polyfit(x, np.log(kr), 1)[0].round(3), [(l, kr[m].mean().round(1)) for l, lo, hi in PACE for m in [(b[w] * 42.195 / 60 >= lo) & (b[w] * 42.195 / 60 < hi)]])
def thermo():
    """Lag-1 autocorrelation of leg-to-leg changes. -0.5 = a slip is undone at once. 0 = every change stays. >0 = momentum."""
    for y in YRS:
        f = F(y); P = np.log(f.select([f"p{i}" for i in range(1, 12)]).to_numpy()); q = np.digitize(f["proj"].to_numpy(), np.quantile(f["proj"], np.linspace(0, 1, 21)[1:-1])); R = P.copy()
        for g in range(20): R[q == g] -= np.median(R[q == g], 0)
        for lab, c in (("0-20K", (0, 1, 2, 3)), ("5-25K", (1, 2, 3, 5)), ("20-40K", (3, 7, 8, 9))):
            D = np.diff(R[:, c], axis=1); D = np.clip(D, *np.quantile(D, [.01, .99])); a, b = D[:, :-1].ravel(), D[:, 1:].ravel(); print(y, lab, "autocorr of changes", np.corrcoef(a, b)[0, 1].round(3), "each pair", [np.corrcoef(D[:, i], D[:, i + 1])[0, 1].round(2) for i in range(D.shape[1] - 1)], "permanent share of a change", round(1 + 2 * float(np.cov(a, b)[0, 1] / D.var()), 2))
            if lab == "0-20K":
                for nm, m in [(l, (f["proj"] >= lo).to_numpy() & (f["proj"] < hi).to_numpy()) for l, lo, hi in PACE] + [(s, (f["sex"] == s).to_numpy()) for s in "MF"]: print("     ", nm, int(m.sum()), np.corrcoef(D[m][:, :-1].ravel(), D[m][:, 1:].ravel())[0, 1].round(2))
        # response: a runner who ran leg 2 x% quicker than leg 1
        d1 = R[:, 2] - R[:, 1]; d2 = R[:, 3] - R[:, 1]
        for lo, hi in ((-.1, -.04), (-.04, -.02), (-.02, -.01), (.01, .02), (.02, .04), (.04, .1)): m = (d1 > lo) & (d1 <= hi); print("   10-15K vs 5-10K", lo, hi, "n", int(m.sum()), "change kept at 15-20K (share)", round(float(d2[m].mean() / d1[m].mean()), 2))
def hold():
    for y in YRS:
        A, _ = adj(y); f = F(y); S = np.minimum.accumulate(A[:, 4:] < np.log(1.05), axis=1); S10 = np.minimum.accumulate(A[:, 4:] < np.log(1.10), axis=1); print(y, "still never >5% slower after leg end km", K[5:].tolist(), S.mean(0).round(3), ">10%", S10.mean(0).round(3))
        for l, lo, hi in PACE: m = f["proj"].is_between(lo, hi).to_numpy(); print("  ", l, int(m.sum()), S[m].mean(0).round(2), S10[m].mean(0).round(2))
        for s in "MF": m = (f["sex"] == s).to_numpy(); print("  ", s, S[m].mean(0).round(2))
def lost():
    """Minutes lost against own 5-20K pace on this course."""
    for y in YRS:
        A, C = adj(y); f = F(y); b = f["base"].to_numpy(); P = f.select([f"p{i}" for i in range(1, 12)]).to_numpy(); X = (P - P / np.exp(A)) * L; X = X[:, 4:]; T = X.sum(1); pos = np.clip(T, 0, None); o = np.sort(pos)[::-1]; c = o.cumsum() / o.sum()
        print(y, "n", len(T), "total hours lost after 20K", round(pos.sum() / 3600), "median min", (np.median(T) / 60).round(1), "mean", (T.mean() / 60).round(1), "top 10/20/50% hold", [c[int(len(o) * q) - 1].round(3) for q in (.1, .2, .5)], "leg share", (X.sum(0) / X.sum()).round(3), "per km", (X.sum(0) / L[4:] / len(T)).round(1), "lost <2min %", round(100 * (T < 120).mean()), ">30min %", round(100 * (T > 1800).mean(), 1))
        r = f["chip"].to_numpy(); V = np.cov(np.c_[P * L, r].T)[-1, :-1]; print("   share of finish-time variance by leg", (V / V.sum()).round(3), "per km vs even", (V / V.sum() / (L / L.sum())).round(2))
        for l, lo, hi in PACE: m = f["proj"].is_between(lo, hi).to_numpy(); print("   ", l, "median lost", (np.median(T[m]) / 60).round(1), "p90", (np.quantile(T[m], .9) / 60).round(1))
def wobble():
    """Unevenness before 20K beyond level and trend: does it foretell the collapse?"""
    from sklearn.linear_model import LogisticRegression
    for y in YRS:
        A, _ = adj(y); f = F(y); w = f["wall"].to_numpy() * 1; u = np.abs(A[:, 1] - 2 * A[:, 2] + A[:, 3]); tr = A[:, 3] - A[:, 1]; first = A[:, 0]; ok = (u < .15) & (abs(tr) < .15) & (abs(first) < .3)
        q = np.quantile(u[ok], [.2, .4, .6, .8]); g = np.digitize(u, q); print(y, "wall by unevenness fifth", [(round(100 * w[ok & (g == i)].mean(), 1)) for i in range(5)], "only flat trend (<1%)", [(round(100 * w[m].mean(), 1), int(m.sum())) for i in range(5) for m in [ok & (g == i) & (abs(tr) < .01)]], "cuts %", (100 * q).round(1))
        X = np.c_[u, tr, first, np.log(f["base"].to_numpy()), (f["sex"] == "F").to_numpy()][ok]; X = (X - X.mean(0)) / X.std(0); X = np.c_[X, X[:, 3]**2, X[:, 1]**2]; print("   logit per SD: uneven, trend, first5, speed, female", LogisticRegression(C=100).fit(X, w[ok]).coef_[0][:5].round(2))
def patterns():
    for y in YRS:
        A, _ = adj(y); I = [0, 1, 2, 3, 7, 8, 9]; w = L; B = np.c_[A[:, :4], (A[:, 4:6] @ L[4:6]) / L[4:6].sum(), (A[:, 6:8] @ L[6:8]) / L[6:8].sum(), A[:, 8:10]]; D = np.diff(B, axis=1)
        s = ["".join("升" if v < -.02 else "降" if v > .02 else "平" for v in r) for r in D]; c = collections.Counter(s); print(y, "distinct", len(c), "of", 3**7, "singletons", sum(v == 1 for v in c.values()), "top", [(k, v, round(100 * v / len(s), 1)) for k, v in c.most_common(12)], "top20 cover", round(100 * sum(v for _, v in c.most_common(20)) / len(s)))
        Z = np.where(A[:, 4:10] > np.log(1.10), 1, 0); full_back = [(r[:-1].any() and r[-1] == 0) for r in Z]; print("   slowed >10% somewhere 20-35K, back within 10% at 35-40K: % of slowed", round(100 * sum(full_back) / max(1, (Z[:, :-1].any(1)).sum()), 1), "n slowed", int(Z[:, :-1].any(1).sum()))
def tree():
    from sklearn.tree import DecisionTreeClassifier, export_text
    from sklearn.ensemble import HistGradientBoostingClassifier as HB
    from sklearn.metrics import roc_auc_score as auc
    def XY(y):
        f = F(y); P = f.select([f"p{i}" for i in range(1, 12)]).to_numpy(); b = f["base"].to_numpy(); X = np.c_[P[:, 5] / P[:, 3] - 1, P[:, 3] / P[:, 1] - 1, P[:, 0] / b - 1, f["proj"].to_numpy(), (f["sex"] == "F").to_numpy(), f["age"].fill_null("40").cast(int).to_numpy(), P[:, 4] / P[:, 3] - 1]; ref = P[:, 1:4].mean(1); return X, (P[:, 7:].max(1) > 1.25 * ref) * 1
    N = ["half-25K vs 15-20K", "15-20K vs 5-10K", "first5 vs base", "proj min", "female", "age", "20K-half vs 15-20K"]; X, w = XY(2026); X2, w2 = XY(2025)
    for d in (2, 3): t = DecisionTreeClassifier(max_depth=d, min_samples_leaf=150).fit(X, w); print("depth", d, "AUC on 2025", round(auc(w2, t.predict_proba(X2)[:, 1]), 3)); print(export_text(t, feature_names=N, show_weights=True, decimals=3))
    lf, l2 = t.apply(X), t.apply(X2); print("leaf: rate 2026, n, rate 2025, n", [(int(k), round(100 * w[lf == k].mean()), int((lf == k).sum()), round(100 * w2[l2 == k].mean()), int((l2 == k).sum())) for k in np.unique(lf)])
    h = HB(max_iter=150, learning_rate=.05).fit(X, w); print("boosting AUC on 2025", round(auc(w2, h.predict_proba(X2)[:, 1]), 3), "one feature", [(n, round(max(auc(w2, X2[:, i]), 1 - auc(w2, X2[:, i])), 3)) for i, n in enumerate(N)])
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
