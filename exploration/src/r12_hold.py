"""Round 12: the 25K alarm by sex, how women hold after a slip, and the same idea for other people. python r12_hold.py NAME ..."""
from r11_deep import *
SL = [(-.2, 0), (0, .03), (.03, .06), (.06, .09), (.09, .12), (.12, .2)]
wilson = lambda p, n: tuple(round(100 * float(x)) for x in ((p + 1.92 / n - 1.96 * np.sqrt(p * (1 - p) / n + .96 / n**2)) / (1 + 3.84 / n), (p + 1.92 / n + 1.96 * np.sqrt(p * (1 - p) / n + .96 / n**2)) / (1 + 3.84 / n)))
def base(y):
    d = G(y); A, _ = adj(y); return d, A, (d["sex"] == "M").to_numpy(), d["slip"].to_numpy(), d["coll"].to_numpy(), d["proj"].to_numpy()
def table():
    """The alarm table, both sexes: chance of a collapse, and the time lost against the even-pace guess from 15-20K."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); C = C_(y); P = np.diff(C, axis=1) / L; x = C[:, 11] - C[:, 6] - 17.195 * P[:, 3]; ru = C[:, 11] - d["rule"].to_numpy()
        for z in (True, False):
            for a, b in SL: k = (m == z) & (s >= a) & (s < b); print(y, "FM"[z], f"{a:.0%}..{b:.0%}", "n", int(k.sum()), "collapse", pct(c[k]), wilson(c[k].mean(), k.sum()), "| minutes later than own 15-20K pace p10/50/90", np.percentile(x[k], [10, 50, 90]).round(1).tolist(), "| later than the 25K rule", np.percentile(ru[k], [10, 50, 90]).round(1).tolist())
def calib():
    """Learn the table on 2025, use it on 2026, and the other way round. With and without sex."""
    from sklearn.metrics import roc_auc_score as auc
    X = {}
    for y in YRS: d, A, m, s, c, pj = base(y); X[y] = (np.clip(s, -.1, .25), m, c.astype(int), pj)
    for tr, te in ((2025, 2026), (2026, 2025)):
        f = lambda z, sex, p: np.c_[z[0], np.clip(z[0], 0, None), np.clip(z[0] - .1, 0, None), *([z[1]] if sex else []), *([z[3] / 60, (z[3] / 60)**2] if p else [])]
        for sex, p in ((0, 0), (1, 0), (0, 1), (1, 1)):
            q = LR(C=100, max_iter=3000).fit(f(X[tr], sex, p), X[tr][2]).predict_proba(f(X[te], sex, p))[:, 1]; w, m = X[te][2], X[te][1]; hi = q > np.quantile(q, .85); print(f"learn {tr} test {te}", "sex" if sex else "-", "pace" if p else "-", "AUC", round(auc(w, q), 3), "log-lik", round(np.log(np.where(w, q, 1 - q)).mean(), 4), "expected/actual M", pct(q[m]), pct(w[m]), "F", pct(q[~m]), pct(w[~m]), "| top 15% flagged: hit", pct(w[hi]), "found", pct(hi[w == 1]))
def level():
    """Slip at which the chance is 1 in 4, 1 in 3, 1 in 2, by sex and by pace. Bootstrap."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); k0 = (s > -.02) & (s < .2)
        for l, k in (("M", m), ("F", ~m), ("M <3:45", m & (pj < 225)), ("M 3:45+", m & (pj >= 225)), ("F <4:00", ~m & (pj < 240)), ("F 4:00+", ~m & (pj >= 240))):
            k = k & k0; X, w = s[k][:, None] * 10, c[k].astype(int); f = lambda i: (lambda r: [(np.log(p / (1 - p)) - r.intercept_[0]) / r.coef_[0][0] * 10 for p in (.25, 1 / 3, .5)])(LR(C=100).fit(X[i], w[i])); n = len(w); b = np.array([f(rng.integers(n, size=n)) for _ in range(150)]); print(y, l, n, "slip % for 25/33/50% chance", np.round(f(np.arange(n)), 1), "CI for 50%", np.percentile(b[:, 2], [2.5, 97.5]).round(1))
def match(A, s, pj, m, lo=.04, hi=.12, seed=1):
    """For each woman who slipped, men with nearly the same slip and pace."""
    from scipy.spatial import cKDTree
    e = np.expm1(A[:, 5]); f = np.where(~m & (e >= lo) & (e < hi))[0]; g = np.where(m & (e >= lo - .01) & (e < hi + .01))[0]; Z = np.c_[e / .01, np.log(pj) / .04]; D_, j = cKDTree(Z[g]).query(Z[f], 3); ok = D_.max(1) < 1.5; return f[ok], g[j[ok]]
def path():
    """After the same slip (course out): level, step, tail of the step, on each later leg. Women against matched men."""
    nm = ["25-26.8", "26.8-30", "30-35", "35-40", "40-F"]
    for y in YRS:
        d, A, m, s, c, pj = base(y); f, g = match(A, s, pj, m); print(y, "women", len(f), "slip F/M", (100 * np.expm1(A[f, 5]).mean()).round(2), (100 * np.expm1(A[g, 5]).mean()).round(2), "collapse", pct(c[f]), pct(c[g]))
        for i, n in zip(range(6, 11), nm):
            a, b = A[f, i], A[g, i]; prev = 5 if i == 6 else i - 1; sa, sb = A[f, i] - A[f, prev], A[g, i] - A[g, prev]; print("  ", n, "level % F/M", (100 * np.expm1(np.median(a))).round(1), (100 * np.expm1(np.median(b))).round(1), "| step median", (100 * np.median(sa)).round(1), (100 * np.median(sb)).round(1), "| step >10% worse", pct(sa > .1), pct(sb > .1), "| within 5%", pct(abs(sa) < .05), pct(abs(sb) < .05), "| >5% better", pct(sa < -.05), pct(sb < -.05))
        big = lambda k: (np.diff(A[k][..., [5, 7, 8, 9]], axis=-1) > .1).sum(-1); print("   number of jumps >10% (0,1,2+) F", [pct(big(f) == v) for v in (0, 1)], pct(big(f) > 1), "M", [pct(big(g) == v) for v in (0, 1)], pct(big(g) > 1)); nof, nog = big(f) == 0, big(g) == 0; print("   among those with no jump, final level 35-40K F/M", (100 * np.expm1(np.median(A[f, 9][nof]))).round(1), (100 * np.expm1(np.median(A[g][..., 9][nog]))).round(1), "| with a jump", (100 * np.expm1(np.median(A[f, 9][~nof]))).round(1), (100 * np.expm1(np.median(A[g][..., 9][~nog]))).round(1)); q = [25, 50, 75, 90]; print("   level at 35-40K, quartiles and 90%", q, "F", (100 * np.expm1(np.percentile(A[f, 9], q))).round(1), "M", (100 * np.expm1(np.percentile(A[g][..., 9], q))).round(1))
def jump():
    """Is it the jump? Chance of a >10% worse step on the next leg at the same present level, all legs, by sex and level."""
    J = [5, 7, 8, 9]
    for y in YRS:
        d, A, m, s, c, pj = base(y); R = []
        for a, b in zip(J, J[1:]): R.append(np.c_[np.expm1(A[:, a]), A[:, b] - A[:, a], m, pj, np.full(len(m), b)])
        R = np.concatenate(R)
        for lo, hi in ((-.05, .03), (.03, .06), (.06, .1), (.1, .15), (.15, .25), (.25, .5)): k = (R[:, 0] >= lo) & (R[:, 0] < hi); a, b = R[k & (R[:, 2] == 1)], R[k & (R[:, 2] == 0)]; print(y, f"now {lo:.0%}..{hi:.0%}", len(a), len(b), "jump >10% M/F", pct(a[:, 1] > .1), pct(b[:, 1] > .1), "ratio", round((a[:, 1] > .1).mean() / (b[:, 1] > .1).mean(), 2), "| recover >5% M/F", pct(a[:, 1] < -.05), pct(b[:, 1] < -.05), "| given level+pace", effect(a := (R[k][:, 2]), np.c_[S_(R[k][:, 0]), S_(R[k][:, 3])], (R[k][:, 1] > .1).astype(int), 30))
def ease():
    """Do women ease at once and then hold? Next-leg reaction against what comes after it. Only a pattern, not a cause."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); f, g = match(A, s, pj, m); g = g.ravel(); r = lambda k: A[k, 7] - A[k, 5]; late = lambda k: A[k, 9] - A[k, 7]
        for l, lo, hi in (("quicker again >3%", -1, -.03), ("about the same", -.03, .03), ("eases 3-10%", .03, .1), ("drops >10%", .1, 2)): a, b = f[(r(f) >= lo) & (r(f) < hi)], g[(r(g) >= lo) & (r(g) < hi)]; print(y, "26.8-30K after the slip:", l, "share F/M", round(100 * len(a) / len(f)), round(100 * len(b) / len(g)), "| later change to 35-40K, median %", (100 * np.median(late(a))).round(1), (100 * np.median(late(b))).round(1), "| level 35-40K", (100 * np.expm1(np.median(A[a, 9]))).round(1), (100 * np.expm1(np.median(A[b, 9]))).round(1))
def two():
    """Two skills: not slipping, and holding after a slip. For each kind of runner against men in their 40s (or own control), same pace."""
    M = pl.col("sex") == "M"; W = ~M; a = lambda x: pl.col("age") == x
    for y in YRS:
        d, A, m, s, c, pj = base(y); e = np.expm1(A[:, 5]); d = d.with_columns(e=pl.Series(e), sl=pl.Series(e > .04), early=pl.Series(e.clip(-1, 9)), hold=~pl.col("coll"))
        for l, u, v in (("women - men", W, M), ("men 20s - 40s", M & a("20"), M & a("40")), ("men 60s - 40s", M & a("60"), M & a("40")), ("HK men - home men", M & (pl.col("country") == "HK"), M & pl.col("home")), ("JP men - home men", M & (pl.col("country") == "JP"), M & pl.col("home"))):
            z = d.filter(pl.col("sl") & (pl.col("e") < .15)); n = d.filter(pl.col("e") <= .04); print(y, l, "| slips at 25K:", (r := gap(d, u, v, "sl", n=5, B=150))["gap"], r["ci"], "| collapse after a slip:", (r := gap(z, u, v, "coll", "e", n=4, B=150))["gap"], r["ci"], r["na"], "| collapse without a slip:", (r := gap(n, u, v, "coll", n=4, B=150))["gap"], r["ci"])
def when():
    """The same new slip at different places. First leg 5-12% slow, then a leg >25% slow within the next about 10 km."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); E = np.expm1(A)
        for i, nm, nx in ((2, "10-15K", (3, 5)), (3, "15-20K", (5, 7)), (5, "H-25K", (7, 8)), (7, "26.8-30K", (8, 9)), (8, "30-35K", (9, 10))):
            pr = [q for q in (1, 2, 3, 5, 7, 8) if q < i]; k = (E[:, i] >= .05) & (E[:, i] < .12) & (E[:, pr].max(1) < .05); w = E[:, list(nx)].max(1) > .25; w2 = E[:, list(nx)].max(1) > .15; b = E[:, list(nx)].min(1) < .05; print(y, "first slip at", nm, "n", int(k.sum()), "| >15% / >25% within two legs", pct(w2[k]), pct(w[k]), "| back <5%", pct(b[k]), "| M/F >15%", pct(w2[k & m]), pct(w2[k & ~m]), int((k & ~m).sum()))
def conditions():
    """Same slip at 25K: cooler 2026 against 2025, quick against slow, ages."""
    D = []
    for y in YRS: d, A, m, s, c, pj = base(y); D.append(d.select("sex", "age", "proj", "coll", "year").with_columns(e=pl.Series(np.expm1(A[:, 5]))))
    D = pl.concat(D).filter(pl.col("e").is_between(.04, .12)); M = pl.col("sex") == "M"
    for l, q in (("M", M), ("F", ~M)): z = D.filter(q); print(l, "2026 - 2025 given slip+pace", effect((z["year"] == 2026).to_numpy(), np.c_[S_(z["e"]), S_(z["proj"])], z["coll"].to_numpy().astype(int)))
    for l, q in (("M", M), ("F", ~M)):
        for lo, hi in PACE and [(0, 195), (195, 225), (225, 255), (255, 285), (285, 999)]: z = D.filter(q & pl.col("proj").is_between(lo, hi)); print("  ", l, lo, len(z), "collapse after a 4-12% slip", pct(z["coll"].to_numpy()) if len(z) else None)
    for a in ("20", "30", "50", "60"): z = D.filter(M & pl.col("age").is_in([a, "40"])); print("men", a, "- 40s given slip+pace+year", effect((z["age"] == a).to_numpy(), np.c_[S_(z["e"]), S_(z["proj"]), z["year"] == 2026], z["coll"].to_numpy().astype(int)))
def surge():
    """The other way: people who are quicker than the course at half-25K. Later price, by sex."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); e = np.expm1(A[:, 5]); D = d.with_columns(e=pl.Series(e))
        for lo, hi in ((-.1, -.05), (-.05, -.02), (-.02, .02)): k = (e >= lo) & (e < hi); print(y, f"{lo:.0%}..{hi:.0%}", "n M/F", int((k & m).sum()), int((k & ~m).sum()), "collapse", pct(c[k & m]), pct(c[k & ~m]), "level 35-40K %", (100 * np.expm1(np.median(A[k & m, 9]))).round(1), (100 * np.expm1(np.median(A[k & ~m, 9]))).round(1))
        D = D.with_columns(z=(pl.col("e") > -.05) & (pl.col("e") < -.02)); x = D.filter((pl.col("e") > -.05) & (pl.col("e") < .02)); print("   quicker 2-5% against steady, same pace", gap(x, pl.col("z"), ~pl.col("z"), "coll", B=150))
def trait():
    """Is holding a skill? Same people in both years: hold after a slip, and slip itself."""
    from scipy.stats import spearmanr
    p = pl.read_parquet(ROOT / "cache/same_pairs.parquet"); X = {}
    for y in YRS: d, A, m, s, c, pj = base(y); X[y] = d.select("bib", "sex").with_columns(e=pl.Series(A[:, 5]), l=pl.Series(A[:, 8:10].mean(1) - A[:, 5]), c=pl.Series(c), pj=pl.Series(pj))
    b5, b6 = "a_bib", "b_bib"
    j = p.select(b5, b6).join(X[2025], left_on=b5, right_on="bib").join(X[2026], left_on=b6, right_on="bib", suffix="6"); r = lambda a, b: (lambda u, v: (round(float(spearmanr(u, v)[0]), 3), round(1 / np.sqrt(len(u)) * 1.96, 3)))(a, b); print("pairs", len(j), "slip r", r(j["e"], j["e6"]), "later drop after 25K r", r(j["l"], j["l6"])); k = j.filter((pl.col("e") > .03) & (pl.col("e6") > .03)); print("slipped in both years", len(k), "later drop r", r(k["l"], k["l6"])); q = j.filter(pl.col("e6") > .04); print("slipped 2026: collapse if 2025 collapse", pct(q.filter("c")["c6"].to_numpy()), q.filter("c").height, "if not", pct(q.filter(~pl.col("c"))["c6"].to_numpy()), q.filter(~pl.col("c")).height)
def halfsex():
    """Half marathon: slip at 10-15K, then 15-20K. Two skills by sex."""
    h = load("half", 2026).with_columns(sl=pl.col("p3") / pl.col("p2") - 1); h = h.with_columns(proj=pl.col("p2"), slp=pl.col("sl") > .03, coll=pl.col("p4") > 1.15 * pl.col("p2")); W, M = pl.col("sex") == "F", pl.col("sex") == "M"; print("slips", gap(h, W, M, "slp", B=150), "after a slip", gap(h.filter(pl.col("sl").is_between(.03, .1)), W, M, "coll", "sl", n=4, B=150), "no slip", gap(h.filter(pl.col("sl") <= .03), W, M, "coll", B=150))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
