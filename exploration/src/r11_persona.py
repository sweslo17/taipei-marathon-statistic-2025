"""Round 11: who the runner is, crossed with every main pattern. python r11_persona.py NAME ..."""
import sys
from r7_lib import *
from r5_lib import twins
from r8_second import C_
pct = lambda x: round(100 * float(np.mean(x)), 1)
AG = ["20", "30", "40", "50", "60"]
def G(y):
    """2026 finishers plus persona columns. blk = bib thousand."""
    f = F(y).with_columns(blk=pl.col("bib").cast(pl.Utf8).str.replace_all(r"\D", "").cast(pl.Int64) // 1000, home=pl.col("country").is_in(["TW", "TPE"]))
    P = np.diff(C_(y), axis=1) / L; b = P[:, 1:4].mean(1)
    return f.with_columns(coll=pl.Series(P[:, 7:].max(1) > 1.25 * b), slip=pl.Series(P[:, 5] / P[:, 3] - 1), neg=pl.col("h2") < pl.col("h1"), cm=pl.Series(C_(y)[:, 11]), rule=pl.Series(C_(y)[:, 6] + 17.195 * P[:, 5]))
def gap(d, a, b, col="wall", key="proj", n=8, B=300):
    """Share in a minus share in b, inside equal bands of key (bands from a). With bootstrap interval."""
    x, y = d.filter(a), d.filter(b); kx, ky = x[key].to_numpy(), y[key].to_numpy(); e = np.quantile(kx, np.linspace(0, 1, n + 1)); e[0] -= 1e-9; ok = (ky >= e[0]) & (ky <= e[-1]); vx, vy = x[col].to_numpy().astype(float), y[col].to_numpy().astype(float)[ok]; qx, qy = np.digitize(kx, e[1:-1]), np.digitize(ky[ok], e[1:-1])
    def g(i, j):
        r = [(vx[i][qx[i] == k].mean() - vy[j][qy[j] == k].mean()) for k in range(n) if (qy[j] == k).sum() > 4 and (qx[i] == k).sum() > 4]; return np.mean(r) if r else np.nan
    s = [g(rng.integers(len(vx), size=len(vx)), rng.integers(len(vy), size=len(vy))) for _ in range(B)]; return dict(na=len(vx), nb=len(vy), gap=round(100 * g(slice(None), slice(None)), 1), ci=(100 * np.nanpercentile(s, [2.5, 97.5])).round(1).tolist())
def portrait():
    for y in YRS:
        d = G(y); print(y, len(d))
        for s in "MF":
            for a in AG: x = d.filter((pl.col("sex") == s) & (pl.col("age") == a)); c = x["cm"].to_numpy(); print("  ", s, a, len(x), "chip p10/25/50/75/90", [hms(60 * q) for q in np.percentile(c, [10, 25, 50, 75, 90])], "sub3", pct(c < 180), "sub4", pct(c < 240), "wall", pct(x["wall"].to_numpy()), "neg", pct(x["neg"].to_numpy()), "foreign", pct(~x["home"].to_numpy()))
    h = load("half", 2026); [print("half", s, len(x), [hms(60 * q) for q in np.percentile(((x["t5"] - x["t0"]) / 60).to_numpy(), [10, 25, 50, 75, 90])]) for s in "MF" for x in [h.filter(pl.col("sex") == s)]]
def bibs():
    for y in YRS:
        with pl.Config(tbl_rows=40, tbl_cols=20, tbl_width_chars=200): print(y, G(y).group_by("blk").agg(n=pl.len(), F=(pl.col("sex") == "F").mean().round(2), home=pl.col("home").mean().round(2), p10=(pl.col("cm").quantile(.1)).round(), med=pl.col("cm").median().round(), p90=pl.col("cm").quantile(.9).round(), t0=pl.col("t0").median().round(), wall=pl.col("wall").mean().round(3), a20=(pl.col("age") == "20").mean().round(2), a60=(pl.col("age") == "60").mean().round(2)).sort("blk"))
SEED = {2026: dict(M=[10, 11], F=[4])}
def seed():
    d = G(2026)
    for s in "MF":
        S = (pl.col("sex") == s) & pl.col("home"); a, b = S & pl.col("blk").is_in(SEED[2026][s]), S & ~pl.col("blk").is_in(SEED[2026][s] + [12, 0, 1])
        for c in ("wall", "coll", "neg"): print(s, "seed - general, same pace,", c, gap(d, a, b, c))
        for lo, hi in ((180, 195), (195, 210), (210, 225), (225, 240), (240, 255)): m = pl.col("proj").is_between(lo, hi); x, z = d.filter(a & m), d.filter(b & m); print("   proj", lo, "seed", len(x), pct(x["wall"].to_numpy()) if len(x) else None, "general", len(z), pct(z["wall"].to_numpy()) if len(z) else None, "median finish", x["cm"].median(), z["cm"].median())
        from r5_lib import compare
        print("   same first 20K:", compare(d.filter(a), d.filter(b), rng))
def who():
    """Who you are, against how you run. Out-of-sample."""
    from sklearn.ensemble import HistGradientBoostingClassifier as HC, HistGradientBoostingRegressor as HR
    from sklearn.model_selection import cross_val_predict as cv
    from sklearn.metrics import roc_auc_score as auc
    from sklearn.model_selection import KFold
    for y in YRS:
        d = G(y); per = np.column_stack([(d["sex"] == "F").to_numpy(), d["age"].cast(pl.Float64, strict=False).fill_null(20).to_numpy(), d["home"].to_numpy(), (d["country"] == "HK").to_numpy(), (d["country"] == "JP").to_numpy()]).astype(float); bl = d["blk"].to_numpy()[:, None].astype(float); P = d.select([f"p{i}" for i in range(1, 12)]).to_numpy(); w = d["coll"].to_numpy().astype(int); fin = d["cm"].to_numpy(); KF = KFold(5, shuffle=True, random_state=1)
        S = dict(persona=per, persona_bib=np.c_[per, bl], pace=P[:, 1:4].mean(1)[:, None], pace_persona=np.c_[P[:, 1:4].mean(1), per], pace_persona_bib=np.c_[P[:, 1:4].mean(1), per, bl], split20=P[:, :4], split20_persona_bib=np.c_[P[:, :4], per, bl], split25=P[:, :6], split25_persona_bib=np.c_[P[:, :6], per, bl])
        for k, X in S.items(): p = cv(HC(max_iter=80, learning_rate=.05, max_leaf_nodes=8), X, w, cv=KF, method="predict_proba")[:, 1]; e = cv(HR(max_iter=120, learning_rate=.06, max_leaf_nodes=12, loss="absolute_error"), X, fin, cv=KF); print(y, k, "collapse AUC", round(auc(w, p), 3), "finish error min", round(float(np.median(abs(fin - e))), 2))
def sexage():
    for y in YRS:
        d = G(y)
        for a in AG: print(y, "men - women, same pace, age", a, gap(d, (pl.col("sex") == "F") & (pl.col("age") == a), (pl.col("sex") == "M") & (pl.col("age") == a), n=5))
        for s in "MF":
            for a in ("20", "30", "50", "60"): print(y, s, a, "minus 40s", gap(d, (pl.col("sex") == s) & (pl.col("age") == a), (pl.col("sex") == s) & (pl.col("age") == "40"), n=5))
def cells():
    """Wall by sex x age x pace, shrunk to a logistic main-effect model. Does the 2025 map predict the 2026 map?"""
    R = {}
    for y in YRS:
        d = G(y).filter(pl.col("age").is_in(AG)).with_columns(q=pl.col("proj").cut([195, 225, 255, 285], labels=["<3:15", "3:15-3:45", "3:45-4:15", "4:15-4:45", ">4:45"])); R[y] = d.group_by("sex", "age", "q").agg(n=pl.len(), w=pl.col("wall").mean(), c=pl.col("coll").mean())
    m = R[2026].join(R[2025], on=["sex", "age", "q"], suffix="_25").filter((pl.col("n") >= 30) & (pl.col("n_25") >= 30)); from scipy.stats import spearmanr; print("cells", len(m), "rank correlation 2025/2026", spearmanr(m["w"], m["w_25"]))
    with pl.Config(tbl_rows=60): print(m.sort("w").with_columns(pl.selectors.float().round(3)))
def mediate():
    """How much of the gap comes from the way of running before 20K? Logistic, average difference in risk after adding controls."""
    from sklearn.linear_model import LogisticRegression as LR
    from sklearn.preprocessing import StandardScaler as SS, SplineTransformer as ST
    from sklearn.pipeline import make_pipeline as mp
    for y in YRS:
        d = G(y).filter(pl.col("age").is_in(AG)); P = d.select([f"p{i}" for i in range(1, 7)]).to_numpy(); b = d["proj"].to_numpy(); r = np.log(P[:, :6] / d["base"].to_numpy()[:, None]); w = d["wall"].to_numpy().astype(int); sex = (d["sex"] == "M").to_numpy().astype(float); yng = (d["age"] == "20").to_numpy().astype(float); blk = d["blk"].to_numpy(); B = (blk[:, None] == np.unique(blk)[None]).astype(float); sp = ST(5, degree=3).fit_transform(b[:, None])
        for nm, t, sub in (("men vs women", sex, np.ones(len(d), bool)), ("men 20s vs 40s", yng, (sex == 1) & d["age"].is_in(["20", "40"]).to_numpy())):
            for l, X in (("nothing", np.zeros((len(d), 1))), ("pace", sp), ("+ splits to 20K", np.c_[sp, r[:, :4], r[:, :4]**2]), ("+ half-25K leg", np.c_[sp, r, r**2]), ("pace + bib block", np.c_[sp, B])):
                if nm == "men vs women" and "bib" in l: continue
                Z = np.c_[t, X][sub]; m = mp(SS(), LR(C=10, max_iter=2000)).fit(Z, w[sub]); a, c = Z.copy(), Z.copy(); a[:, 0] = 1; c[:, 0] = 0; print(y, nm, l, "extra wall points", round(100 * (m.predict_proba(a)[:, 1] - m.predict_proba(c)[:, 1]).mean(), 1))
def country():
    """Actual minus expected (pace, sex, age model fitted on the home runners)."""
    from sklearn.ensemble import HistGradientBoostingClassifier as HC
    for y in YRS:
        d = G(y).with_columns(cc=pl.when("home").then(pl.lit("TW")).otherwise("country")); X = np.c_[d["proj"], (d["sex"] == "F"), d["age"].cast(pl.Float64, strict=False).fill_null(20)].astype(float); h = d["home"].to_numpy()
        for col in ("wall", "neg"):
            v = d[col].to_numpy().astype(int); m = HC(max_iter=60, learning_rate=.05, max_leaf_nodes=6, min_samples_leaf=60).fit(X[h], v[h]); e = v - m.predict_proba(X)[:, 1]; o = []
            for c in ("HK", "JP", "PH", "CN", "US", "MY", "KR", "SG"): k = (d["cc"] == c).to_numpy(); o.append((c, int(k.sum()), "actual", pct(v[k]), "extra", round(100 * e[k].mean(), 1), "+-", round(196 * e[k].std() / np.sqrt(max(k.sum(), 1)), 1)))
            print(y, col, o)
def fair():
    """The 25K rule and the 25K alarm, by persona."""
    for y in YRS:
        d = G(y)
        for nm, m in [(f"{s}{a}", (pl.col("sex") == s) & (pl.col("age") == a)) for s in "MF" for a in AG] + [("HK", pl.col("country") == "HK"), ("JP", pl.col("country") == "JP")]:
            x = d.filter(m); e = (x["cm"] - x["rule"]).to_numpy(); z = x.filter(pl.col("slip").is_between(.05, .12)); print(y, nm, len(x), "rule: median miss", np.median(e).round(1), "typical error", np.median(abs(e)).round(1), "| slip 5-12% at 25K:", len(z), "collapse", pct(z["coll"].to_numpy()), "| slip >5% share", pct(x["slip"].to_numpy() > .05))
        for l, a, b in (("men - women", pl.col("sex") == "M", pl.col("sex") == "F"), ("men 20s - 40s", (pl.col("sex") == "M") & (pl.col("age") == "20"), (pl.col("sex") == "M") & (pl.col("age") == "40"))): x = d.filter(pl.col("slip").is_between(-.02, .15)); print(y, "same slip at 25K, collapse,", l, gap(x, b if l == "men - women" else a, a if l == "men - women" else b, "coll", "slip"))
def start():
    """Who stands too far in front? Start delay against the pace, and the first 5K."""
    d = G(2026); d = d.with_columns(r0=pl.col("t0").rank() / len(d), rp=pl.col("proj").rank() / len(d), fast=pl.col("p1") < .94 * pl.col("base"), early=pl.col("p2") < .97 * pl.col("p4"))
    for s in "MF":
        for a in AG: x = d.filter((pl.col("sex") == s) & (pl.col("age") == a)); print(s, a, len(x), "start place minus speed place", round(100 * float((x["r0"] - x["rp"]).mean()), 1), "first 5K >6% quicker than 5-20K", pct(x["fast"].to_numpy()))
    for y in YRS:
        d = G(y).with_columns(fast=pl.col("p2") < .95 * pl.col("p4")); [print(y, "5-10K >5% quicker than 15-20K", l, gap(d, a, b, "fast")) for l, a, b in (("women - men", pl.col("sex") == "F", pl.col("sex") == "M"), ("men 20s - 40s", (pl.col("sex") == "M") & (pl.col("age") == "20"), (pl.col("sex") == "M") & (pl.col("age") == "40")))]
def stop():
    """One slow leg at 5-10K, back to pace after it."""
    for y in YRS:
        d = G(y).with_columns(s=((pl.col("p2") - (pl.col("p1") + pl.col("p3")) / 2) * 5 > 60) & ((pl.col("p1") / pl.col("p3") - 1).abs() < .06)); x = d.filter((pl.col("p1") / pl.col("p3") - 1).abs() < .06)
        print(y, "women - men", gap(x, pl.col("sex") == "F", pl.col("sex") == "M", "s"), "men 60 - 40", gap(x, (pl.col("sex") == "M") & (pl.col("age") == "60"), (pl.col("sex") == "M") & (pl.col("age") == "40"), "s", n=5), "men 20 - 40", gap(x, (pl.col("sex") == "M") & (pl.col("age") == "20"), (pl.col("sex") == "M") & (pl.col("age") == "40"), "s", n=5), "raw M/F", pct(x.filter(pl.col("sex") == "M")["s"].to_numpy()), pct(x.filter(pl.col("sex") == "F")["s"].to_numpy()))
def onset():
    """Minutes on the road until the first >10% slow leg, same pace: sex and age."""
    for y in YRS:
        A, _ = adj(y); d = G(y); T = C_(y); S = A[:, 4:] > np.log(1.1)
        for lo, hi in ((195, 225), (225, 255), (255, 285)):
            o = []
            for nm, m in (("M20", (pl.col("sex") == "M") & (pl.col("age") == "20")), ("M40", (pl.col("sex") == "M") & (pl.col("age") == "40")), ("M60", (pl.col("sex") == "M") & (pl.col("age") == "60")), ("F", pl.col("sex") == "F")):
                k = d.select(m & pl.col("proj").is_between(lo, hi)).to_series().fill_null(False).to_numpy().astype(bool); s = np.maximum.accumulate(S[k], axis=1).mean(0); o.append((nm, int(k.sum()), "slow by 25K/30K/35K/40K", (100 * s[[1, 3, 4, 5]]).round().tolist()))
            print(y, lo, o)
def noshow():
    from sklearn.linear_model import LogisticRegression as LR
    for r, y in (("full", 2026), ("half", 2026)):
        d = pl.read_parquet(ROOT / f"cache/{r}_{y}.parquet").filter(~pl.col("category").str.contains("輪椅|視障|國際")).with_columns(ns=pl.col("n_mats") == 0, home=pl.col("country").is_in(["TW", "TPE"]), blk=pl.col("bib").cast(pl.Utf8).str.replace_all(r"\D", "").cast(pl.Int64) // 1000)
        for c in ("sex", "age", "home", "country", "blk"):
            t = d.group_by(c).agg(n=pl.len(), ns=(100 * pl.col("ns").mean()).round(1)).filter(pl.col("n") > 60).sort("ns"); print(r, c, t.rows())
def dnf():
    d = load("full", 2026, finishers=False); d = d.filter((pl.col("t4") > 0) & (pl.col("t1") > 0)).with_columns(proj=pl.col("base") * 42.195 / 60, out=~pl.col("fin")).filter(pl.col("proj").is_between(100, 500))
    print("after 20K, women - men", gap(d, pl.col("sex") == "F", pl.col("sex") == "M", "out")); [print("men", a, "- 40s", gap(d, (pl.col("sex") == "M") & (pl.col("age") == a), (pl.col("sex") == "M") & (pl.col("age") == "40"), "out", n=5)) for a in ("20", "30", "50", "60")]
def pairs():
    """Two people within 5 s at every mat to 20K: who runs with whom, against random pairs of the same pace."""
    from scipy.spatial import cKDTree
    d = G(2026).filter(pl.col("age").is_in(AG)); T = d.select([f"t{i}" for i in range(0, 5)]).to_numpy(); p = np.array(sorted(cKDTree(T).query_pairs(5, p=np.inf))); s, a, h, b = d["sex"].to_numpy(), d["age"].cast(pl.Int64).to_numpy(), d["home"].to_numpy(), d["blk"].to_numpy(); T4 = T[:, 4]; o = np.argsort(T4); pos = np.empty(len(o), int); pos[o] = np.arange(len(o)); cc = d["country"].to_numpy(); fin = d["t11"].to_numpy(); cm = d["proj"].to_numpy()
    q = np.c_[p[:, 0], o[np.clip(pos[p[:, 0]] + rng.integers(20, 60, len(p)) * rng.choice([-1, 1], len(p)), 0, len(o) - 1)]]
    for l, z in (("real", p), ("neighbours at 20K only", q)): i, j = z.T; print(l, len(z), "mixed sex", pct(s[i] != s[j]), "both women", pct((s[i] == "F") & (s[j] == "F")), "same decade", pct(a[i] == a[j]), "2+ decades apart", pct(abs(a[i] - a[j]) >= 20), "both foreign same country", pct(~h[i] & (cc[i] == cc[j])), "together at finish (10 s)", pct(abs(fin[i] - fin[j]) < 10))
    i, j = p.T
    for l, m in (("mixed", s[i] != s[j]), ("two women", (s[i] == "F") & (s[j] == "F")), ("two men", (s[i] == "M") & (s[j] == "M")), ("2+ decades apart", abs(a[i] - a[j]) >= 20), ("same decade", a[i] == a[j])): print("  ", l, int(m.sum()), "together at finish", pct(abs(fin[i] - fin[j])[m] < 10), "median pace", np.median(cm[i][m]).round())
def groupplace():
    """Place inside own sex-age group against the wall, both years."""
    for y in YRS:
        d = G(y).filter(pl.col("age").is_in(AG)).with_columns(r=pl.col("base").rank().over("sex", "age") / pl.len().over("sex", "age")); [print(y, s, a, "wall by fifth of own group", [pct(d.filter((pl.col("sex") == s) & (pl.col("age") == a) & (pl.col("r") > k / 5) & (pl.col("r") <= (k + 1) / 5))["wall"].to_numpy()) for k in range(5)]) for s in "MF" for a in AG]
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
