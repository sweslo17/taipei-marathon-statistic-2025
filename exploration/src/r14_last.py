"""Round 12 (last): sides of the data that no earlier round used, and a scan of what the best model leaves. python r14_last.py NAME ..."""
from r11_deep import *
CL = lambda sec: f"{int(sec // 3600)}:{int(sec % 3600 // 60):02d}"
def places():
    """What is one minute worth, in places? By finish time, chip."""
    for r, y in (("full", 2026), ("full", 2025), ("half", 2026)):
        d = load(r, y); t = np.sort((d["t11" if r == "full" else "t5"] - d["t0"]).to_numpy() / 60); G_ = (180, 195, 210, 225, 238, 240, 255, 270, 285, 300, 330) if r == "full" else (90, 105, 118, 120, 135, 150, 165)
        print(r, y, len(t), [(hms(60 * g), "places per minute", round(((t > g - 5) & (t <= g + 5)).sum() / 10), "rank %", pct(t < g)) for g in G_], "| busiest minute", (lambda h: (hms(60 * (h.argmax() + 100 if r == 'full' else 60 * (h.argmax() + 50))), int(h.max())))(np.histogram(t, np.arange(100, 400) if r == "full" else np.arange(50, 220))[0]))
def gunchip():
    """Under the round time by chip, over it by gun."""
    for y in YRS:
        d = G(y); c, g = d["cm"].to_numpy() * 60, d["official"].to_numpy(); print(y, [(hms(m * 60), "chip under", int((c < m * 60).sum()), "gun over", int(((c < m * 60) & (g >= m * 60)).sum())) for m in (180, 195, 210, 225, 240, 270, 300)], "wait p50/90", hms(np.median(g - c)), hms(np.percentile(g - c, 90)))
    h = load("half", 2026); c = (h["t5"] - h["t0"]).to_numpy(); g = h["official"].to_numpy(); print("half", [(hms(m * 60), int((c < m * 60).sum()), int(((c < m * 60) & (g >= m * 60)).sum())) for m in (90, 105, 120, 150)], "wait p50/90", hms(np.median(g - c)), hms(np.percentile(g - c, 90)))
def clock():
    """The finish line by the clock on the wall: arrivals per minute, full and half, and who arrives."""
    f = pl.read_parquet(ROOT / "cache/full_2026.parquet").filter(pl.col("t11") > 0); h = pl.read_parquet(ROOT / "cache/half_2026.parquet").filter(pl.col("t5") > 0); a, b = f["t11"].to_numpy() + 23400, h["t5"].to_numpy() + 25200; E = np.arange(8 * 3600, 13 * 3600, 60); x, z = np.histogram(a, E)[0], np.histogram(b, E)[0]; s = x + z
    for l, v in (("full", x), ("half", z), ("both", s)): r = np.convolve(v, np.ones(5), "valid") / 5; k = r.argmax(); print(l, "busiest 5 minutes from", CL(E[k]), "per minute", round(r[k], 1))
    print("per 15 min: clock, full, half", [(CL(E[i]), int(x[i:i + 15].sum()), int(z[i:i + 15].sum())) for i in range(0, len(x) - 14, 15)])
    d = G(2026); t = d["t11"].to_numpy() + 23400; print("share of finishers with a wall by clock", [(CL(q), pct(d["wall"].to_numpy()[(t >= q) & (t < q + 900)]), int(((t >= q) & (t < q + 900)).sum())) for q in range(9 * 3600, 12 * 3600 + 900, 900)])
def settle():
    """When is the order settled? Rank correlation and places still to change, by mat (chip)."""
    from scipy.stats import rankdata
    for y in YRS:
        C = C_(y); f = rankdata(C[:, 11]); n = len(f); print(y, [(float(K[i]), "corr", round(np.corrcoef(rankdata(C[:, i]), f)[0, 1], 3), "median places still to move", int(np.median(abs(rankdata(C[:, i]) - f)))) for i in (1, 2, 4, 5, 6, 8, 9, 10)])
        g = rankdata(C[:, 5]) - f; w = G(y)["wall"].to_numpy(); print("   half -> finish: places gained, steady people (second half within 2%)", int(np.median(g[abs(C[:, 11] / C[:, 5] - 2) < .02])), "walled", int(np.median(g[w])))
def cone():
    """How sure can you be? Best simple guess at each mat and its 80% range. Learned on 2025, tested on 2026."""
    from sklearn.ensemble import HistGradientBoostingRegressor as HR
    C5, C6 = C_(2025), C_(2026)
    def X(C, i): P = np.log(np.diff(C, axis=1) / L)[:, :i]; return np.c_[C[:, i], P[:, -1], P[:, max(0, i - 3):i].mean(1), P[:, 0]]
    for i in (1, 2, 3, 4, 5, 6, 8, 9, 10):
        a, b = X(C5, i), X(C6, i); r5, r6 = C5[:, 11] / C5[:, i], C6[:, 11] / C6[:, i]; kf = np.arange(len(b)) % 2; lo, mid, hi = (np.empty(len(b)) for _ in range(3))
        for q, o in ((.1, lo), (.5, mid), (.9, hi)):
            for z in (0, 1): o[kf == z] = HR(loss="quantile", quantile=q, max_iter=80, learning_rate=.08, max_leaf_nodes=10, min_samples_leaf=40).fit(b[kf != z], r6[kf != z]).predict(b[kf == z])
        lo, mid, hi = (v * C6[:, i] for v in (lo, mid, hi)); t = C6[:, 11]; print("at", K[i], "80% range width median min", np.median(hi - lo).round(1), "cover", pct((t >= lo) & (t <= hi)), "typical error", np.median(abs(t - mid)).round(1), "| finishers 3:50-4:10 late side/early side", np.median((hi - mid)[abs(mid - 240) < 10]).round(1), np.median((mid - lo)[abs(mid - 240) < 10]).round(1))
def halfgoal():
    """Half time against the round goals, by sex. Chip. Both years."""
    for y in YRS:
        d = G(y); h = C_(y)[:, 5]; t = d["cm"].to_numpy(); m = (d["sex"] == "M").to_numpy()
        for g in (180, 210, 240, 270, 300):
            for z in (True, False): print(y, hms(g * 60), "FM"[z], [(f"-{a}..{b}", pct(t[k] < g) if k.sum() > 14 else None, int(k.sum())) for a, b in ((0, 2), (2, 4), (4, 6), (6, 8), (8, 11), (11, 15)) for k in [(g / 2 - h >= a) & (g / 2 - h < b) & (m == z)]])
def fivehours():
    """People over 5:00 and over 4:30: what were they on course for at the half?"""
    for y in YRS:
        C = C_(y); t, e = C[:, 11], C[:, 5] * 2
        for g in (240, 270, 300): k = t > g; print(y, "finished over", hms(g * 60), int(k.sum()), "even-pace guess at half: under that time", pct(e[k] < g), "15 min under", pct(e[k] < g - 15), "30 min under", pct(e[k] < g - 30))
def countries():
    """Basic: the largest visiting groups, men and women medians, against home."""
    d = G(2026).with_columns(cc=pl.when("home").then(pl.lit("TW")).otherwise("country"))
    for s in "MF": print(s, [(c, len(v), hms(60 * np.median(v)), "sub4", pct(v < 240)) for c in ("TW", "HK", "JP", "PH", "CN", "US", "MY", "KR", "SG", "GB") for v in [d.filter((pl.col("cc") == c) & (pl.col("sex") == s))["cm"].to_numpy()] if len(v) >= 25])
def dose():
    """Ability from last year (same person). How much quicker than last year's average pace did they start, and what did it bring?"""
    p = pl.read_parquet(ROOT / "cache/same_pairs.parquet"); X = {y: G(y).select("bib", "sex", "cm", "wall", "coll", b=pl.col("proj"), neg="neg") for y in YRS}; j = p.select("a_bib", "b_bib").join(X[2025], left_on="a_bib", right_on="bib").join(X[2026], left_on="b_bib", right_on="bib", suffix="6").filter((pl.col("cm6") / pl.col("cm") - 1).abs() < .25); a = (j["b6"] / j["cm"] - 1).to_numpy(); g = (j["cm6"] / j["cm"] - 1).to_numpy(); w, u = j["coll6"].to_numpy(), j["coll"].to_numpy(); print("pairs", len(j), "start against last year's average pace, median %", round(100 * np.median(a), 1))
    for l, k0 in (("all", w == w), ("steady last year", ~u)):
        for lo, hi in ((-.25, -.12), (-.12, -.08), (-.08, -.05), (-.05, -.02), (-.02, .01), (.01, .05), (.05, .25)): k = k0 & (a >= lo) & (a < hi); print("  ", l, f"start {lo:.0%}..{hi:.0%}", int(k.sum()), "finish change %", round(100 * np.median(g[k]), 1), "best 10%", round(100 * np.percentile(g[k], 10), 1), "worst 10%", round(100 * np.percentile(g[k], 90), 1), "collapse", pct(w[k]))
    from scipy.stats import spearmanr; print("   share of the quicker start kept: slope finish on start", np.polyfit(a, g, 1).round(2), "corr", round(float(spearmanr(a, g)[0]), 2))
def jam():
    """Standing far back: first 5K against own 5-15K pace, by start delay. Within pace bands, full and half."""
    for r, y in (("full", 2026), ("full", 2025), ("half", 2026)):
        d = load(r, y); b = ((d["t3"] - d["t1"]) / 10).to_numpy(); e = (d["p1"].to_numpy() / b - 1) * 5 * b; t0 = d["t0"].to_numpy(); o = []
        for lo, hi in ((240, 300), (300, 340), (340, 380), (380, 440)): k = (b >= lo) & (b < hi); q = np.quantile(t0[k], [0, .25, .5, .75, 1]); o.append((lo, int(k.sum()), "first 5K cost s by quarter of start delay", [round(float(np.median(e[k & (t0 >= q[i]) & (t0 <= q[i + 1])]))) for i in range(4)], "delay s", q[1:4].round().tolist()))
        print(r, y, o)
def scan():
    """What does the best model leave? Residual of the time after 25K, against 20 facts it did not see. Both years, permutation limit."""
    from sklearn.ensemble import HistGradientBoostingRegressor as HR
    from sklearn.model_selection import cross_val_predict as cv, KFold
    Z = {}
    for y in YRS:
        d = G(y); C = C_(y); P = np.log(np.diff(C, axis=1) / L); r = np.log((C[:, 11] - C[:, 6]) / 17.195) - P[:, 1:4].mean(1); X = np.c_[P[:, :6], (d["sex"] == "M"), d["age"].cast(pl.Float64, strict=False).fill_null(20)]; e = r - cv(HR(max_iter=150, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=30, loss="absolute_error"), X, r, cv=KFold(5, shuffle=True, random_state=2)); t4 = d["t4"].to_numpy(); s = np.sort(t4); near = lambda w: np.searchsorted(s, t4 + w) - np.searchsorted(s, t4 - w); o = np.argsort(t4); f = (d["sex"] == "F").to_numpy().astype(float); fs = np.empty(len(t4)); fs[o] = np.convolve(f[o], np.ones(41) / 41, "same"); bib = d["bib"].cast(pl.Utf8).str.replace_all(r"\D", "").cast(pl.Int64).to_numpy(); pj = C[:, 4] * 42.195 / 20; g = d["official"].to_numpy(); V = {"start delay": d["t0"].to_numpy(), "bib": bib, "bib odd": bib % 2, "bib last digit": bib % 10, "bib has 4": np.array(["4" in str(b) for b in bib]), "bib has 8": np.array(["8" in str(b) for b in bib]), "visitor": (~d["home"]).to_numpy(), "Hong Kong": (d["country"] == "HK").to_numpy(), "Japan": (d["country"] == "JP").to_numpy(), "crowd +-5 s at 20K": near(5), "crowd +-30 s at 20K": near(30), "women nearby": fs, "start second": d["t0"].to_numpy() % 60, "name length": d["name"].str.len_chars().fill_null(3).to_numpy()}
        for q in (180, 210, 240, 270): V[f"just under {q} min"] = (pj > q - 6) & (pj <= q)
        V["5-10K stop"] = ((P[:, 1] - (P[:, 0] + P[:, 2]) / 2) > .05); V["2026 fine clock"] = (d["t11"].to_numpy() % 1 != 0); from scipy.stats import rankdata; R = rankdata(e); R = (R - R.mean()) / R.std(); n = len(e); M = np.column_stack([rankdata(v.astype(float)) for v in V.values()]); M = (M - M.mean(0)) / (M.std(0) + 1e-9); Z[y] = (M.T @ R / n, np.percentile([abs(M.T @ rng.permutation(R) / n).max() for _ in range(300)], 95)); print(y, "error left, median %", round(100 * float(np.median(abs(e))), 2), "limit for the largest of all by chance", Z[y][1].round(3))
    for i, k in enumerate(V): a, b = Z[2026][0][i], Z[2025][0][i]; print("  ", k, a.round(3), b.round(3), "BOTH" if abs(a) > Z[2026][1] and abs(b) > Z[2025][1] and a * b > 0 else "")
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
