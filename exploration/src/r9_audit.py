"""Round 9, audit. Every main claim gets a test that could kill it. python r9_audit.py NAME ..."""
import sys, json, re
from r7_lib import *
from r7_clock import curves, best, spread
from r8_second import C_
src = (ROOT / "src/r6_fix.py").read_text(); exec(src[src.index("raw=lambda"):src.index("def t0()")] if "raw=lambda" in src else "")
rng = np.random.default_rng(9)
def pct(x): return round(100 * float(np.mean(x)), 1)
def raw_():
    """Independent rebuild from the raw JSONL, standard library only. No shared code."""
    from statistics import median
    MID = 1797696000; km = [0, 5, 10, 15, 20, 21.0975, 25, 26.8, 30, 35, 40, 42.195]; R = []; first = True; keys = None
    for line in open(ROOT.parent / "data/2026_taipei_marathon.jsonl", encoding="utf-8"):
        r = json.loads(line); rr = r.get("raw_record") or {}; cp = rr.get("cp") or {}
        if first: print("cp keys", list(cp)[:14]); first = False
        def u(k):
            try: v = float(cp[str(k)]["unixtime"]); return v if v > MID + 60 else None
            except (KeyError, TypeError, ValueError): return None
        g = u(-1); t = [u(i) for i in range(12)]
        if g is None or None in t or r.get("finish_status") != "FINISHED" or "輪椅" in (r.get("category") or ""): continue
        p = [(b - a) / (y - x) for a, b, x, y in zip(t, t[1:], km, km[1:])]
        if min(p) <= 140 or not 0 < t[0] - g < 900: continue
        R.append(([x - g for x in t], p))
    n = len(R); chip = [t[11] - t[0] for t, _ in R]; wall = [max(p[4:]) > 1.25 * (t[4] - t[1]) / 15 for t, p in R]; rule = [abs(t[6] - t[0] + 17.195 * p[5] - c) / 60 for (t, p), c in zip(R, chip)]; av = [abs((t[6] - t[0]) * 42.195 / 25 - c) / 60 for (t, p), c in zip(R, chip)]
    big = [max(p[7:]) > 1.25 * (p[1] + p[2] + p[3]) / 3 for _, p in R]; al = [p[5] / p[3] - 1 > .093 for _, p in R]; tr = [t for t, _ in R if abs(t[3] - 10800 * 15 / 42.195) < 45]; half = [(t[5] - t[0]) / 60 for t, _ in R]; m = sorted(c / 60 * 120 / h for h, c in zip(half, chip) if abs(h - 120) < 1.5)
    print("n", n, "median chip min", round(median(chip) / 60, 2), "wall %", round(100 * sum(wall) / n, 1), "rule/average error at 25K", round(median(rule), 2), round(median(av), 2), "| alarm share", round(100 * sum(al) / n, 1), "alarm collapse rate", round(100 * sum(a and b for a, b in zip(al, big)) / sum(al), 1), "share of collapses", round(100 * sum(a and b for a, b in zip(al, big)) / sum(big), 1), "collapses", sum(big), "| train at 15K", len(tr), "| half 2:00: n", len(m), "p10/50/90", [round(m[int(len(m) * q)], 1) for q in (.1, .5, .9)], "| second half quicker %", round(100 * sum(c / 60 < 2 * h for h, c in zip(half, chip)) / n, 1))
def precision():
    """2026 has two kinds of records (whole seconds and finer). Do the headlines hold in each half of the data?"""
    f = F(2026); fine = (f["t11"] % 1 != 0).to_numpy()
    for l, m in (("whole-second records", ~fine), ("finer records", fine)):
        FULL[2026] = f.filter(pl.Series(m)); d = FULL[2026]; C = C_(2026); P = np.diff(C, axis=1) / L; g = best(curves(2026)); t = C[:, 11]; r = np.median(abs(C[:, 6] + 17.195 * P[:, 5] - t)); a = np.median(abs(C[:, 6] * 42.195 / 25 - t)); al = P[:, 5] / P[:, 3] - 1 > .093; c = P[:, 7:].max(1) > 1.25 * P[:, 1:4].mean(1); h = abs(C[:, 5] - 120) < 1.5; q = np.percentile(t[h] * 120 / C[h, 5], [10, 50, 90]); print(l, len(d), "median finish", hms(60 * np.median(t)), "clock exponent, by km, by time", g, "rule/average", r.round(1), a.round(1), "alarm share of collapses", pct(al[c]), "half 2:00 early/late", (q[1] - q[0]).round(1), (q[2] - q[1]).round(1))
    FULL[2026] = f
def sc():
    """Another course: Standard Chartered 2026-01-11, mats at 0, 10, 20, 30.8, 42.195."""
    MID = 1768060800; R = []
    for l in open(ROOT.parent / "data/2026_standard_marathon.jsonl", encoding="utf-8"):
        r = json.loads(l); cp = (r.get("raw_record") or {}).get("cp") or {}
        try: t = [float(cp[str(k)]["unixtime"]) for k in (-1, 0, 1, 2, 3, 4)]
        except (KeyError, TypeError, ValueError): continue
        if min(t) > MID + 60 and r["finish_status"] == "FINISHED": R.append((t[1:], {"男": "M", "女": "F"}.get(r.get("gender"))))
    T = np.array([x for x, _ in R]); sex = np.array([s for _, s in R]); T = (T - T[:, :1]) / 60; k = np.array([0, 10, 20, 30.8, 42.195]); P = np.diff(T, axis=1) / np.diff(k); ok = (P.min(1) > 2.4) & (P.max(1) < 15); T, P, sex = T[ok], P[ok], sex[ok]; t = T[:, 4]; print("n", len(T), "median", hms(60 * np.median(t)), "median legs min/km", np.median(P, 0).round(2))
    print("rule at 30.8K: last leg held", np.median(abs(T[:, 3] + 11.395 * P[:, 2] - t)).round(2), "average", np.median(abs(T[:, 3] * 42.195 / 30.8 - t)).round(2), "| at 20K: last leg", np.median(abs(T[:, 2] + 22.195 * P[:, 1] - t)).round(2), "average", np.median(abs(T[:, 2] * 42.195 / 20 - t)).round(2))
    C = C_(2026); Q = np.diff(C[:, [0, 2, 4, 8, 11]], axis=1) / np.diff(K[[0, 2, 4, 8, 11]]); tt = C[:, 11]; print("Taipei with the same coarse mats: at 30K last leg", np.median(abs(C[:, 8] + 12.195 * Q[:, 2] - tt)).round(2), "average", np.median(abs(C[:, 8] * 42.195 / 30 - tt)).round(2), "| at 20K", np.median(abs(C[:, 4] + 22.195 * Q[:, 1] - tt)).round(2), np.median(abs(C[:, 4] * 42.195 / 20 - tt)).round(2))
    for l, X in (("SC", np.log(P)), ("Taipei coarse", np.log(Q))): I = np.linalg.inv(np.cov(X.T)); d = np.sqrt(np.diag(I)); print(l, "partial corr legs 1-2,1-3,1-4,2-3,2-4,3-4", [(-I / np.outer(d, d))[a, b].round(2) for a, b in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))])
    pj = P[:, 1] * 42.195; s2, s3 = P[:, 2] / P[:, 1] > 1.1, np.maximum(P[:, 2], P[:, 3]) / P[:, 1] > 1.1
    for lo, hi in ((0, 210), (210, 240), (240, 270), (270, 300), (300, 999)): m = (pj >= lo) & (pj < hi); print("  SC group", lo, int(m.sum()), "elapsed at 30.8/finish", np.median(T[m][:, 3:], 0).round(), "slowed >10% by then", pct(s2[m]), pct(s3[m]))
    h = T[:, 2]; 
    for g in (95, 105, 115, 125): m = abs(h - g) < 1.5; q = np.percentile(t[m] * g / h[m], [10, 50, 90]); print("  SC same 20K time", g, int(m.sum()), "best/worst 10% from median", (q[1] - q[0]).round(1), (q[2] - q[1]).round(1))
    a, b = np.log(P[sex == "F"][:, :2]), np.log(P[sex == "M"][:, :2]); from scipy.spatial import cKDTree; dd, j = cKDTree(b).query(a, p=np.inf); o = dd < .01; z = (t[sex == "F"] - T[sex == "F"][:, 2])[o] - (t[sex == "M"] - T[sex == "M"][:, 2])[j[o]]; print("  SC women minus men after same 20K: n", int(o.sum()), "mean min", z.mean().round(2), boot(z).round(2), "median", np.median(z).round(2))
def women():
    """'Same pace is a higher level for women.' Match on rank inside own sex instead of on pace."""
    for y in YRS:
        A, _ = adj(y); f = F(y); s = (f["sex"] == "F").to_numpy(); b = f["base"].to_numpy(); r = np.empty(len(f)); 
        for g in (s, ~s): r[g] = (np.argsort(np.argsort(b[g])) + .5) / g.sum()
        c = f["wall"].to_numpy(); fade = A[:, 8:10].mean(1); q = np.digitize(r, np.linspace(0, 1, 11)[1:-1]); d = [(c[s & (q == k)].mean() - c[~s & (q == k)].mean()) for k in range(10)]; print(y, "same rank in own sex: wall women - men, points", round(100 * np.mean(d), 1), "by decile", (100 * np.array(d)).round().tolist(), "fade % after 30K F/M", round(100 * np.median(fade[s]), 1), round(100 * np.median(fade[~s]), 1))
        for l, k in (("same pace", b), ("pace x0.90 for men (about the world-record gap)", np.where(s, b, b / .9))):
            e = np.quantile(k[s], np.linspace(0, 1, 11)); qq = np.digitize(k, e[1:-1]); w = [c[s & (qq == v)].mean() - c[~s & (qq == v) & (k >= e[0]) & (k <= e[-1])].mean() for v in range(10)]; print("   ", l, round(100 * np.mean(w), 1))
def halffull():
    """Half runners fade first at the same pace. Kill tests: 2025, other baselines, course taken out by each race's steadiest quarter, waves, crowd."""
    for y in YRS:
        h = H(y); f = F(y); g = f.with_columns(q0=pl.col("p2")); h = h.with_columns(q0=pl.col("p2"))
        for lo, hi in ((0, 300), (300, 340), (340, 380), (380, 999)):
            a, b = (d.filter(pl.col("p2").is_between(lo, hi)) for d in (h, g)); r = [(d["p4"] / d["p2"]).to_numpy() for d in (a, b)]; cs = [np.median(v[v <= np.quantile(v, .25)]) for v in r]; w = [np.quantile(b["p2"].to_numpy(), np.linspace(0, 1, 6))]; e = w[0]; o = []
            for adjc in (0, 1): z = [v / (c if adjc else 1) for v, c in zip(r, cs)]; qa, qb = np.digitize(a["p2"].to_numpy(), e[1:-1]), np.digitize(b["p2"].to_numpy(), e[1:-1]); o.append((round(100 * np.mean([(z[0][qa == k] > 1.1).mean() for k in range(5)]), 1), round(100 * np.mean([(z[1][qb == k] > 1.1).mean() for k in range(5)]), 1)))
            print(y, "5-10K pace", lo, "n", len(a), len(b), "slower >10% at 15-20K half/full raw", o[0], "| course out", o[1], "steady-quarter ratio", np.round(cs, 3))
    h = load("half", 2026)
    for l, m in (("half, first third over the start", pl.col("t0") <= pl.col("t0").quantile(.33)), ("last third", pl.col("t0") >= pl.col("t0").quantile(.67))): a = h.filter(m & pl.col("p2").is_between(340, 380)); print(l, "pace 5:40-6:20", len(a), "slower >10% at 15-20K", pct((a["p4"] / a["p2"] > 1.1).to_numpy()))
def leak():
    """Model-free: the leg just before the first leg >25% slow. And the same after breaking the order of the steps (independent steps)."""
    for y in YRS:
        A, _ = adj(y); X = np.expm1(A[:, [3, 5, 7, 8, 9]])
        def before(X): o = []; [o.append(r[k - 1]) for r in X for k in [int((r > .25).argmax())] if (r > .25).any() and k > 0]; o = np.array(o); return dict(n=len(o), on_pace=pct(o < .05), leaking_5_25=pct(o >= .05))
        D = np.diff(A[:, [3, 5, 7, 8, 9]], axis=1); Z = D.copy(); [rng.shuffle(Z[:, k]) for k in range(Z.shape[1])]; N_ = np.expm1(np.c_[A[:, 3], A[:, [3]] + np.cumsum(Z, 1)]); print(y, "real", before(X), "| steps shuffled between runners", before(N_))
        b = {}
        for lo, hi in ((-.2, .05), (.05, .1), (.1, .15), (.15, .25)): m = (X[:, :-1] >= lo) & (X[:, :-1] < hi) & (np.maximum.accumulate(X[:, :-1], axis=1) <= .25); b[(lo, hi)] = (int(m.sum()), "next leg >25% slow", pct(X[:, 1:][m] > .25), "next leg back <5%", pct(X[:, 1:][m] < .05))
        print("   ", b)
def states():
    """How many hidden states? BIC for 1-5 states, and the share who go straight from the best to the worst."""
    from scipy.stats import norm
    for y in YRS:
        A, _ = adj(y); X = np.clip(A[:, [4, 5, 7, 8, 9, 10]], -.2, 1); n, T = X.shape
        for S in (2, 3, 4, 5):
            mu = np.quantile(X, np.linspace(.2, .97, S)); sd = np.full(S, .05); Pi = np.full(S, 1 / S); M = np.full((S, S), .2 / S) + np.eye(S) * .8; M /= M.sum(1, keepdims=True)
            for _ in range(80):
                B = np.stack([norm.pdf(X, mu[s], sd[s]) for s in range(S)], 2) + 1e-300; a = np.zeros((n, T, S)); c = np.zeros((n, T)); a[:, 0] = Pi * B[:, 0]; c[:, 0] = a[:, 0].sum(1); a[:, 0] /= c[:, :1]
                for t in range(1, T): a[:, t] = (a[:, t - 1] @ M) * B[:, t]; c[:, t] = a[:, t].sum(1); a[:, t] /= c[:, t:t + 1]
                b = np.ones((n, T, S)); xi = np.zeros((S, S))
                for t in range(T - 2, -1, -1): z = B[:, t + 1] * b[:, t + 1] / c[:, t + 1:t + 2]; b[:, t] = z @ M.T; xi += (a[:, t][:, :, None] * M * z[:, None, :]).sum(0)
                g = a * b; g /= g.sum(2, keepdims=True); Pi = g[:, 0].mean(0); M = xi / xi.sum(1, keepdims=True); w = g.sum((0, 1)); mu = (g * X[:, :, None]).sum((0, 1)) / w; sd = np.maximum(np.sqrt((g * (X[:, :, None] - mu)**2).sum((0, 1)) / w), .005)
            k = S * (S - 1) + S - 1 + 2 * S; print(y, "states", S, "BIC", round(-2 * np.log(c).sum() + k * np.log(n * T)), "slowdown %", (100 * np.expm1(mu)).round(1), "best->worst direct %", round(100 * M[0, -1], 1), "stay in worst %", round(100 * M[-1, -1], 1))
def kick():
    """Is the revival at the finish only the noise of a short leg? Look at both directions, and at another short leg (25-26.8K)."""
    for y in YRS:
        A, _ = adj(y)
        for l, s, n in (("35-40K -> last 2.2K", 9, 10), ("half-25K -> 25-26.8K (short, no finish)", 5, 6), ("30-35K -> 35-40K", 8, 9)):
            for lo, hi in ((.15, .3), (.3, 9)): e = np.expm1(A[:, s]); m = (e >= lo) & (e < hi); d = A[m, n] - A[m, s]; print(y, l, f"slow {lo}-{hi}", int(m.sum()), "quicker >5%", pct(d < np.log(.95)), "slower >5%", pct(d > np.log(1.05)), "median %", round(100 * float(np.expm1(np.median(d))), 1))
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
