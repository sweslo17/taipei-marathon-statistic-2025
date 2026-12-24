"""Checks on the last round. python r14_check.py [back|left|goal]"""
from r14_last import *
def qmeans(v, q, B=300): return [(round(float(np.median(v[q == i])), 1), (lambda b: [round(float(x), 1) for x in np.percentile(b, [2.5, 97.5])])([np.median(rng.choice(v[q == i], (q == i).sum())) for _ in range(B)])) for i in range(4)]
def back():
    """Start far back: seconds lost in the first 5K, then what happens after it? Fair pace = 10-15K. Quarters inside narrow pace bands."""
    for r, y in (("full", 2026), ("full", 2025), ("half", 2026)):
        d = load(r, y); p3 = d["p3"].to_numpy(); t0 = d["t0"].to_numpy(); lo, hi = np.percentile(p3, [2, 95]); e = np.arange(lo, hi, 6); b = np.digitize(p3, e); q = np.full(len(d), -1)
        for i in range(1, len(e)): k = b == i; q[k] = np.minimum((np.argsort(np.argsort(t0[k])) * 4) // max(k.sum(), 1), 3)
        end = d["t11" if r == "full" else "t5"].to_numpy(); med = np.zeros((4, len(d))); V = dict(first5=d["p1"].to_numpy() * 5, next5=d["p2"].to_numpy() * 5, after15=end - d["t3"].to_numpy(), chip=end - t0, gun=end)
        o = {}
        for n, v in V.items():
            x = v.astype(float).copy()
            for i in range(1, len(e)): k = b == i; x[k] -= np.median(v[k & (q == 0)]) if (k & (q == 0)).any() else np.nan
            ok = (q >= 0) & np.isfinite(x); o[n] = [m for m in qmeans(x[ok], q[ok])]
        print(r, y, int((q >= 0).sum()), "seconds against the front quarter, same 10-15K pace"); [print("   ", n, m) for n, m in o.items()]; print("    start delay medians", [round(float(np.median(t0[q == i]))) for i in range(4)]); 
        if r == "full": w = d["wall"].to_numpy(); print("    wall", [pct(w[q == i]) for i in range(4)])
def left():
    """Size of what the scan found, home men only, pace taken out again by narrow bands."""
    for y in YRS:
        d, C = G(y), C_(y); t4 = d["t4"].to_numpy(); s = np.sort(t4); n30 = np.searchsorted(s, t4 + 30) - np.searchsorted(s, t4 - 30); f = (d["sex"] == "F").to_numpy().astype(float); o = np.argsort(t4); fs = np.empty(len(t4)); fs[o] = np.convolve(f[o], np.ones(41) / 41, "same"); late = (C[:, 11] - C[:, 4]); pj = C[:, 4]; k = ((d["sex"] == "M") & d["home"]).to_numpy(); b = np.digitize(pj, np.quantile(pj[k], np.linspace(0, 1, 41)[1:-1]))
        for l, v in (("crowd +-30 s", n30), ("women nearby", fs)):
            hi, lo, w = [], [], []
            for i in range(40): j = np.where(k & (b == i))[0]; z = v[j] - np.polyval(np.polyfit(pj[j], v[j], 1), pj[j]); r = late[j] - np.polyval(np.polyfit(pj[j], late[j], 1), pj[j]); a = np.argsort(z); m = len(j) // 3; lo += list(r[a[:m]]); hi += list(r[a[-m:]])
            hi, lo = np.array(hi), np.array(lo); bb = [np.mean(rng.choice(hi, len(hi))) - np.mean(rng.choice(lo, len(lo))) for _ in range(400)]; print(y, l, "home men, top third - bottom third, minutes after 20K", round(hi.mean() - lo.mean(), 2), np.percentile(bb, [2.5, 97.5]).round(2), len(hi))
def goal():
    """Half cushion needed for an 80% chance of the goal, by sex, logistic, both years."""
    for y in YRS:
        d = G(y); h = C_(y)[:, 5]; t = d["cm"].to_numpy(); m = (d["sex"] == "M").to_numpy()
        for g in (180, 210, 240, 270, 300):
            for z in (True, False):
                x = g / 2 - h; k = (m == z) & (x > -1) & (x < 16); 
                if k.sum() < 150: continue
                w = (t[k] < g).astype(int); f = lambda i: (lambda r: [(np.log(p / (1 - p)) - r.intercept_[0]) / r.coef_[0][0] for p in (.5, .8)])(LR(C=100).fit(x[k][i][:, None], w[i])); n = len(w); b = np.array([f(rng.integers(n, size=n)) for _ in range(100)]); print(y, hms(g * 60), "FM"[z], n, "cushion min for 50/80%", np.round(f(np.arange(n)), 1), "CI 80%", np.percentile(b[:, 1], [2.5, 97.5]).round(1))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
