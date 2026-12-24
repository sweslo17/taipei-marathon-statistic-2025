"""Round 11, second layer: try to break the persona clues. python r11_deep.py NAME ..."""
from r11_persona import *
from r9_final import SC
from sklearn.linear_model import LogisticRegression as LR
from sklearn.preprocessing import SplineTransformer as ST
S_ = lambda x, n=4: ST(n, degree=3).fit_transform(np.asarray(x, float).reshape(-1, 1))
def effect(t, X, w, B=60):
    """Average difference in risk for t = 1 against 0, given X. Bootstrap interval."""
    Z = np.c_[t, X].astype(float); Z[:, 1:] = (Z[:, 1:] - Z[:, 1:].mean(0)) / (Z[:, 1:].std(0) + 1e-9)
    def g(i): m = LR(C=10, max_iter=600).fit(Z[i], w[i]); a, b = Z[i].copy(), Z[i].copy(); a[:, 0] = 1; b[:, 0] = 0; return (m.predict_proba(a)[:, 1] - m.predict_proba(b)[:, 1]).mean()
    n = len(w); return round(100 * g(np.arange(n)), 1), (100 * np.percentile([g(rng.integers(n, size=n)) for _ in range(B)], [2.5, 97.5])).round(1).tolist()
def slipsex():
    """Same slip at 25K, men against women. Add pace, the first splits, place in own sex, and other slip definitions."""
    for y in YRS:
        d = G(y); m = (d["sex"] == "M").to_numpy(); P = np.log(d.select([f"p{i}" for i in range(1, 12)]).to_numpy()); w = d["coll"].to_numpy().astype(int); A, _ = adj(y); s = d["slip"].to_numpy(); r = d.select(pl.col("base").rank().over("sex") / pl.len().over("sex")).to_series().to_numpy()
        for l, sl in (("raw 15-20K -> H-25", s), ("course out, against 5-20K", np.expm1(A[:, 5]))):
            k = (sl > .04) & (sl < .12); X = np.c_[S_(sl[k]), S_(d["proj"].to_numpy()[k])]
            print(y, l, "slip 4-12% n M/F", int(m[k].sum()), int((~m[k]).sum()), "collapse", pct(w[k & m]), pct(w[k & ~m]), "| given slip+pace", effect(m[k], X, w[k]), "| + splits to 20K", effect(m[k], np.c_[X, P[k][:, :4] - P[k][:, [2]]], w[k]), "| given slip + place in own sex", effect(m[k], np.c_[S_(sl[k]), S_(r[k])], w[k]))
        print("   collapse by slip band M/F", [(f"{a:.0%}-{b:.0%}", pct(w[m & (s >= a) & (s < b)]), pct(w[~m & (s >= a) & (s < b)]), int((m & (s >= a) & (s < b)).sum()), int((~m & (s >= a) & (s < b)).sum())) for a, b in ((-.05, 0), (0, .03), (.03, .06), (.06, .09), (.09, .12), (.12, .18), (.18, .4))])
        k = (s > .04) & (s < .12); print("   after the slip, slowdown % course out at 25-26.8..F, M", (100 * np.expm1(np.median(A[k & m][:, 6:], 0))).round(1), "F", (100 * np.expm1(np.median(A[k & ~m][:, 6:], 0))).round(1))
def slipother():
    """The same idea on the other course (30.8K) and in the half (15K)."""
    T, P, s = SC(); sl = P[:, 2] / P[:, 1] - 1; w = (P[:, 3] > 1.25 * P[:, 1]).astype(int); ok = (s == "M") | (s == "F"); k = ok & (sl > .05) & (sl < .2); m = s == "M"; print("SC slip 5-20% at 30.8K n M/F", int((k & m).sum()), int((k & ~m).sum()), "collapse", pct(w[k & m]), pct(w[k & ~m]), "given slip+pace", effect(m[k], np.c_[S_(sl[k]), S_(P[k, 1])], w[k]))
    h = load("half", 2026); p = h.select([f"p{i}" for i in range(1, 6)]).to_numpy(); m = (h["sex"] == "M").to_numpy(); sl = p[:, 2] / p[:, 1] - 1; w = (p[:, 3] > 1.15 * p[:, 1]).astype(int); k = (sl > .03) & (sl < .1); print("half slip 3-10% at 10-15K n", int((k & m).sum()), int((k & ~m).sum()), "15-20K >15% slow", pct(w[k & m]), pct(w[k & ~m]), effect(m[k], np.c_[S_(sl[k]), S_(p[k, 1])], w[k]))
def rulesex():
    """Does a women/men version of the 25K rule help? Fit the last-leg weight on 2025, test on 2026."""
    z = {}
    for y in YRS: d = G(y); C = C_(y); P = np.diff(C, axis=1) / L; z[y] = (d["sex"].to_numpy(), C[:, 6], P[:, 5], C[:, 11], P[:, 1:4].mean(1))
    s, t, p, f, b = z[2026]; print("one rule, median error F/M", [np.median(abs(f - t - 17.195 * p)[s == x]).round(2) for x in "FM"], "bias", [np.median((f - t - 17.195 * p)[s == x]).round(2) for x in "FM"])
    for x in "FM":
        for tr in (2025, 2026): g = z[tr]; k = g[0] == x; print("  ", x, "extra factor on the rest, median, from", tr, np.median((g[3] - g[1])[k] / (17.195 * g[2][k])).round(3))
    c = {x: np.median((z[2025][3] - z[2025][1])[z[2025][0] == x] / (17.195 * z[2025][2][z[2025][0] == x])) for x in "FM"}; q = np.array([c[x] for x in s]); print("fit on 2025: error F/M", [np.median(abs(f - t - q * 17.195 * p)[s == x]).round(2) for x in "FM"])
def agesex():
    """Is 'young runners wall more' only true for men? Interaction, both years pooled, several cut-offs."""
    D = pl.concat([G(y).select("sex", "age", "proj", "wall", "coll", "year", "home", "h1", "h2") for y in YRS]).filter(pl.col("age").is_in(["20", "40"])).with_columns(big=pl.col("h2") > 1.15 * pl.col("h1"))
    for c in ("wall", "coll", "big"):
        for s in "MF": d = D.filter(pl.col("sex") == s); print(c, s, len(d), "20s minus 40s given pace+year+home", effect((d["age"] == "20").to_numpy(), np.c_[S_(d["proj"]), d["year"] == 2025, d["home"]], d[c].to_numpy().astype(int), 100))
    d = D; y20 = (d["age"] == "20").to_numpy().astype(float); m = (d["sex"] == "M").to_numpy().astype(float); X = np.c_[y20 * m, y20, m, S_(d["proj"]), d["year"] == 2025]; w = d["wall"].to_numpy().astype(int); f = lambda i: LR(C=100, max_iter=1000).fit(X[i], w[i]).coef_[0][0]; n = len(w); b = [f(rng.integers(n, size=n)) for _ in range(150)]; print("interaction log-odds", round(f(np.arange(n)), 2), np.percentile(b, [2.5, 97.5]).round(2))
def stopplacebo():
    """Men lose more single minutes at 5-10K. Same measure at 10-15K, other cut-offs, and by speed."""
    for y in YRS:
        d = G(y)
        for i, km in ((2, "5-10K"), (3, "10-15K"), (4, "15-20K")):
            nx = "p6" if i == 4 else f"p{i+1}"; q = d.with_columns(o=(pl.col(f"p{i-1}") / pl.col(nx) - 1).abs() < .06, x=(pl.col(f"p{i}") - (pl.col(f"p{i-1}") + pl.col(nx)) / 2) * 5).filter("o")
            for c in (45, 60, 90): v = q.with_columns(s=pl.col("x") > c); g = gap(v, pl.col("sex") == "F", pl.col("sex") == "M", "s", B=150); print(y, km, f">{c}s", "all", pct(v["s"].to_numpy()), "women - men same pace", g["gap"], g["ci"])
        q = d.filter((pl.col("p1") / pl.col("p3") - 1).abs() < .06).with_columns(s=(pl.col("p2") - (pl.col("p1") + pl.col("p3")) / 2) * 5 > 60); print("   by pace M/F", [(l, pct(q.filter((pl.col("sex") == "M") & pl.col("proj").is_between(a, b))["s"].to_numpy()), pct(q.filter((pl.col("sex") == "F") & pl.col("proj").is_between(a, b))["s"].to_numpy())) for l, a, b in PACE])
def couples():
    """Companions by kind, inside pace bands. And do men who run with a woman hold better than men with the same first 20K?"""
    from scipy.spatial import cKDTree
    from r5_lib import compare
    for y in YRS:
        d = G(y).with_row_index("i"); T = d.select([f"t{i}" for i in range(0, 5)]).to_numpy(); s = d["sex"].to_numpy(); fin = d["t11"].to_numpy(); pj = d["proj"].to_numpy(); a = d["age"].cast(pl.Float64, strict=False).to_numpy(); p = np.array(sorted(cKDTree(T).query_pairs(5, p=np.inf))); i, j = p.T; mix = s[i] != s[j]; mm = (s[i] == "M") & (s[j] == "M"); ww = ~mix & ~mm; near = abs(fin[i] - fin[j]) < 10
        for lo, hi in ((0, 195), (195, 225), (225, 255), (255, 999)): b = (pj[i] >= lo) & (pj[i] < hi); print(y, lo, "n mixed/MM/FF", int((b & mix).sum()), int((b & mm).sum()), int((b & ww).sum()), "still together", pct(near[b & mix]), pct(near[b & mm]), pct(near[b & ww]) if (b & ww).any() else None)
        q = mix & (abs(a[i] - a[j]) <= 10); men = np.unique(np.where(s[i] == "M", i, j)[mix]); wom = np.unique(np.where(s[i] == "F", i, j)[mix]); anyp = np.unique(p); g = d.with_columns(m=pl.Series(np.isin(np.arange(len(d)), men)), w=pl.Series(np.isin(np.arange(len(d)), wom)), any=pl.Series(np.isin(np.arange(len(d)), anyp)))
        M = pl.col("sex") == "M"; W = pl.col("sex") == "F"; print("   men with a woman vs men alone:", compare(g.filter(M & pl.col("m")), g.filter(M & ~pl.col("any")), rng)); print("   women with a man vs women alone:", compare(g.filter(W & pl.col("w")), g.filter(W & ~pl.col("any")), rng, tol=.015)); print("   mixed pairs, same or next decade", pct(abs(a[i] - a[j])[mix] <= 10), "same", pct((a[i] == a[j])[mix]))
def hk():
    """Hong Kong runners: twins with the same first 20K, by sex, and Japan and the rest as control."""
    from r5_lib import compare
    for y in YRS:
        d = G(y); h = d.filter("home")
        for c, m in (("HK", pl.col("country") == "HK"), ("JP", pl.col("country") == "JP"), ("other foreign", ~pl.col("home") & ~pl.col("country").is_in(["HK", "JP"]))):
            for s in "MF": r = compare(d.filter(m & (pl.col("sex") == s)), h.filter(pl.col("sex") == s), rng); print(y, c, s, {k: r[k] for k in ("n", "median_s", "ci", "wall_a", "wall_b", "wall_ci")})
def seat():
    """Start place against speed inside the same bib block and sex. Does age still matter?"""
    d = G(2026).filter(pl.col("age").is_in(AG) & pl.col("blk").is_between(1, 13)); t = np.log(d["t0"].to_numpy() + 1); X = np.c_[S_(d["proj"]), *[(d["blk"] == b).to_numpy() for b in range(2, 14)]].astype(float); from sklearn.linear_model import LinearRegression as LN; e = d["t0"].to_numpy() - LN().fit(X, d["t0"].to_numpy()).predict(X); s = d["sex"].to_numpy(); a = d["age"].to_numpy(); print("start delay s, more than same pace and same block:", [(f"{x}{g}", round(float(e[(s == x) & (a == g)].mean())), "+-", round(1.96 * float(e[(s == x) & (a == g)].std()) / np.sqrt(((s == x) & (a == g)).sum()))) for x in "MF" for g in AG])
def yearsex():
    """2025 to 2026: did the cooler race help men or women more? Same pace, same sex."""
    D = pl.concat([G(y).select("sex", "age", "proj", "wall", "coll", "year") for y in YRS])
    for l, m in [("M", pl.col("sex") == "M"), ("F", pl.col("sex") == "F")] + [("M" + a, (pl.col("sex") == "M") & (pl.col("age") == a)) for a in AG]: print(l, "2026 minus 2025", gap(D, m & (pl.col("year") == 2026), m & (pl.col("year") == 2025)))
def spread():
    """Men in their 20s: the most sub-3 and the most very slow? Width of the middle 80%, home runners only as control."""
    for y in YRS:
        for h in (0, 1):
            d = G(y).filter(pl.col("home") | (h == 0)); o = []
            for a in AG: c = d.filter((pl.col("sex") == "M") & (pl.col("age") == a))["cm"].to_numpy(); f = lambda v: np.subtract(*np.percentile(v, [90, 10])); o.append((a, len(c), "width", round(f(c)), boot(c, f).round().tolist(), "median", hms(60 * np.median(c)), "under 3:00", pct(c < 180), "over 5:00", pct(c > 300)))
            print(y, "home only" if h else "all", o)
def ratio():
    """Is the slip a different signal for women, or is every risk simply halved? Interaction and equal-risk slip."""
    for y in YRS:
        d = G(y); m = (d["sex"] == "M").to_numpy().astype(float); s = d["slip"].to_numpy(); w0 = d["coll"].to_numpy().astype(int); k = (s > -.03) & (s < .2); X = np.c_[m * s * 10, s * 10, m, S_(d["proj"])][k]; w = w0[k]; f = lambda i: LR(C=100, max_iter=1000).fit(X[i], w[i]).coef_[0]; n = len(w); c = f(np.arange(n)); b = [f(rng.integers(n, size=n))[0] for _ in range(100)]; print(y, "all runners collapse M/F", pct(w0[m == 1]), pct(w0[m == 0]), "log-odds: sex", c[2].round(2), "slip x sex", c[0].round(2), np.percentile(b, [2.5, 97.5]).round(2))
        for z in (0, 1): print("   ", "FM"[z], [(round(float(c0), 2), pct(w0[(m == z) & (abs(s - c0) < .015)])) for c0 in np.arange(0, .2, .02)])
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
