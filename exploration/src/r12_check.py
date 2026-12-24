"""Round 12, attempts to break the 'two skills' result. python r12_check.py NAME ..."""
from r12_hold import *
M, W = pl.col("sex") == "M", pl.col("sex") == "F"
def slips():
    """Equal slip rate for women: other cut-offs, raw slip, rank inside own sex, other course."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); d = d.with_columns(e=pl.Series(np.expm1(A[:, 5])), r=pl.col("base").rank().over("sex") / pl.len().over("sex"))
        for l, x in (("course out", "e"), ("raw", "slip")):
            for t in (.03, .04, .06, .08): q = d.with_columns(z=pl.col(x) > t); g, h = gap(q, W, M, "z", B=150), gap(q, W, M, "z", "r", B=150); print(y, l, f">{t:.0%}", "all", pct(q["z"].to_numpy()), "women - men same pace", g["gap"], g["ci"], "| same rank in own sex", h["gap"], h["ci"])
        hk = pl.col("country") == "HK"
        for t in (.03, .04, .06, .08): q = d.with_columns(z=pl.col("e") > t); g = gap(q, M & hk, M & pl.col("home"), "z", B=150); h = gap(q, W & hk, W & pl.col("home"), "z", n=4, B=150); print("   HK - home", f">{t:.0%}", "men", g["gap"], g["ci"], "women", h["gap"], h["ci"])
    T, P, s = SC(); d = pl.DataFrame(dict(sex=s, proj=P[:, 1], e=P[:, 2] / P[:, 1] - 1, coll=P[:, 3] > 1.25 * P[:, 1])).filter(pl.col("sex").is_not_null())
    for t in (.03, .05, .08): print("SC slips at 30.8K", t, gap(d.with_columns(z=pl.col("e") > t), W, M, "z", n=5, B=150))
    print("SC collapse after a 5-20% slip", gap(d.filter(pl.col("e").is_between(.05, .2)), W, M, "coll", "e", n=4, B=150))
def out():
    """Did the men who slipped just stay in the race, and the women leave? Put the dropouts back."""
    for y in YRS:
        d = load("full", y, finishers=False).filter((pl.col("t1") > 0) & (pl.col("t4") > 0) & (pl.col("t5") > 0) & (pl.col("t6") > 0)).with_columns(proj=pl.col("base") * 42.195 / 60, sl=((pl.col("t6") - pl.col("t5")) / 3.9025) / ((pl.col("t4") - pl.col("t3")) / 5) - 1).filter(pl.col("sl").is_between(.04, .12) & pl.col("proj").is_between(100, 500)); late = pl.max_horizontal(*[pl.when(pl.col(f"p{i}") > 0).then(pl.col(f"p{i}")) for i in range(8, 12)]) > 1.25 * pl.col("base"); d = d.with_columns(o=~pl.col("fin"), bad=~pl.col("fin") | late.fill_null(False)); print(y, "slipped 4-12%: did not finish F/M", [pct(d.filter(q)["o"].to_numpy()) for q in (W, M)], "collapse or out F/M", [pct(d.filter(q)["bad"].to_numpy()) for q in (W, M)], [d.filter(q).height for q in (W, M)])
def size():
    """What is a jump? Size, absolute pace, walking pace, and the time it costs."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); f, g = match(A, s, pj, m); g = g.ravel(); P = np.diff(C_(y), axis=1) / L; J = [5, 7, 8, 9]
        for l, k in (("F", f), ("M", g)):
            D = np.diff(A[k][:, J], axis=1); a = D > .1; big = P[k][:, [7, 8, 9]][a]; b = pj[k] / 42.195; first = a.argmax(1)[a.any(1)]; ln = np.array([3.2, 5, 5]); lost = ((P[k][:, 6:] - b[:, None]) * L[6:]).sum(1); print(y, l, "had a jump", pct(a.any(1)), "size median %", round(100 * np.expm1(np.median(D[a])), 1), "pace in that leg median min/km", round(float(np.median(big)), 2), "legs slower than 9:00", pct(P[k][:, [7, 8, 9]] > 9), "| where 26.8-30/30-35/35-40", [pct(first == i) for i in range(3)], "| minutes lost after 25K: jump", round(float(np.median(lost[a.any(1)])), 1), "no jump", round(float(np.median(lost[~a.any(1)])), 1))
        for t in (.05, .08, .15, .2): print("   any step >", t, "F/M", pct((np.diff(A[f][:, J], axis=1) > t).any(1)), pct((np.diff(A[g][:, J], axis=1) > t).any(1)))
def second():
    """Second check at 30K for those who slipped at 25K. The chance of a collapse after 30K."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); P = np.diff(C_(y), axis=1) / L; b = P[:, 1:4].mean(1); late = P[:, 8:].max(1) > 1.25 * b; e5, e8 = np.expm1(A[:, 5]), np.expm1(A[:, 7]); sl = (e5 > .04) & (e5 < .12)
        for l, k in (("better by >3 points", e8 - e5 < -.03), ("held, +-3", abs(e8 - e5) <= .03), ("worse by 3-10", (e8 - e5 > .03) & (e8 - e5 <= .1)), ("worse by >10", e8 - e5 > .1)): print(y, l, [(z, int((sl & k & (m == (z == "M"))).sum()), "collapse after 30K", pct(late[sl & k & (m == (z == "M"))])) for z in "MF"])
def whoholds():
    """Among people who slipped, who holds? Which facts help, out of sample."""
    from sklearn.ensemble import HistGradientBoostingClassifier as HC
    from sklearn.model_selection import cross_val_predict as cv, KFold
    from sklearn.metrics import roc_auc_score as auc
    for y in YRS:
        d, A, m, s, c, pj = base(y); e = np.expm1(A[:, 5]); k = (e > .04) & (e < .12); P = np.log(d.select([f"p{i}" for i in range(1, 7)]).to_numpy())[k]; w = c[k].astype(int); a = d["age"].cast(pl.Float64, strict=False).fill_null(20).to_numpy()[k]; sh = P[:, :4] - P[:, [2]]
        for l, X in (("slip size", e[k][:, None]), ("+ pace", np.c_[e[k], pj[k]]), ("+ shape of first 20K", np.c_[e[k], pj[k], sh]), ("slip + pace + sex", np.c_[e[k], pj[k], m[k]]), ("slip + pace + sex + age", np.c_[e[k], pj[k], m[k], a]), ("everything", np.c_[e[k], pj[k], sh, m[k], a, d["t0"].to_numpy()[k]])): p = np.mean([cv(HC(max_iter=50, learning_rate=.05, max_leaf_nodes=6, min_samples_leaf=30), X, w, cv=KFold(5, shuffle=True, random_state=r), method="predict_proba")[:, 1] for r in (1, 2, 3)], 0); print(y, int(k.sum()), l, "AUC", round(auc(w, p), 3))
def quartet():
    """Share of runners: slipped or not, held or not, by kind of runner. Same-pace weights from women."""
    for y in YRS:
        d, A, m, s, c, pj = base(y); e = np.expm1(A[:, 5]); q = np.quantile(pj[~m], np.linspace(0, 1, 9)); q[0], q[-1] = 0, 999; b = np.digitize(pj, q[1:-1]); a = d["age"].to_numpy(); hk = (d["country"] == "HK").to_numpy(); hm = d["home"].to_numpy(); rate = lambda v, k: float(np.mean([v[k & (b == i)].mean() for i in range(8) if (k & (b == i)).sum() > 4]))
        for l, k in (("women", ~m), ("men", m), ("men 20s", m & (a == "20")), ("men 40s", m & (a == "40")), ("men 60+", m & (a == "60")), ("HK men", m & hk), ("home men", m & hm)): print(y, l, int(k.sum()), "slips %", round(100 * rate(e > .04, k), 1), "collapse after slip %", round(100 * rate(c, k & (e > .04) & (e < .15)), 1), int((k & (e > .04) & (e < .15)).sum()), "without slip %", round(100 * rate(c, k & (e <= .04)), 1))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
