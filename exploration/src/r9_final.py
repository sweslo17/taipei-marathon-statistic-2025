"""Round 9, closing checks. python r9_final.py NAME ..."""
import sys, json
from r7_lib import *
from r8_second import C_
def pct(x): return round(100 * float(np.mean(x)), 1)
def SC():
    """Standard Chartered 2026 finishers with every mat: minutes at 0, 10, 20, 30.8, 42.195 and sex."""
    MID = 1768060800; R = []
    for l in open(ROOT.parent / "data/2026_standard_marathon.jsonl", encoding="utf-8"):
        r = json.loads(l); cp = (r.get("raw_record") or {}).get("cp") or {}
        try: t = [float(cp[str(k)]["unixtime"]) for k in range(-1, 5)]
        except (KeyError, TypeError, ValueError): continue
        if min(t) > MID + 60 and r["finish_status"] == "FINISHED": R.append((t[1:], {"男": "M", "女": "F"}.get(r.get("gender"))))
    T = np.array([x for x, _ in R]); s = np.array([x for _, x in R]); T = (T - T[:, :1]) / 60; P = np.diff(T, axis=1) / np.diff(SCK); ok = (P.min(1) > 2.4) & (P.max(1) < 15); return T[ok], P[ok], s[ok]
SCK = np.array([0, 10, 20, 30.8, 42.195])
def sctime():
    """Time against distance on another course, same coarse mats in Taipei. Baseline 10-20K."""
    from sklearn.linear_model import LogisticRegression as LR
    T, P, _ = SC(); C = C_(2026)[:, [0, 2, 4, 8, 11]]; Q = np.diff(C, axis=1) / np.diff(K[[0, 2, 4, 8, 11]]); C5 = C_(2025)[:, [0, 2, 4, 8, 11]]; Q5 = np.diff(C5, axis=1) / np.diff(K[[0, 2, 4, 8, 11]])
    for l, T_, P_ in (("SC", T, P), ("Taipei 2026", C, Q), ("Taipei 2025", C5, Q5)):
        for th in (1.1, 1.15, 1.25):
            a = P_[:, 2] / P_[:, 1] > th; b = a | (P_[:, 3] / P_[:, 1] > th); y = np.r_[a, b[~a]].astype(int); km = np.r_[np.zeros(len(a)), np.ones((~a).sum())]; mn = np.r_[T_[:, 3], T_[~a, 4]]; v = np.log(np.r_[P_[:, 1], P_[~a, 1]])
            def ll(*c): X = np.column_stack(c); X = (X - X.mean(0)) / X.std(0); m = LR(C=1e3).fit(X, y); p = m.predict_proba(X)[:, 1]; return np.log(np.where(y, p, 1 - p)).sum()
            print(l, th, "n", len(T_), "log-lik: km", round(ll(km)), "minutes", round(ll(np.log(mn))), "km+speed", round(ll(km, v)), "minutes+speed", round(ll(np.log(mn), v)))
def sprint():
    """End effect, against an equally short leg with no finish line. Both years together, bootstrap."""
    R = {}
    for y in YRS:
        A, _ = adj(y)
        for nm, s, n in (("finish", 9, 10), ("control", 5, 6)):
            for g, lo, hi in (("15-30", .15, .3), (">30", .3, 9)): e = np.expm1(A[:, s]); m = (e >= lo) & (e < hi); R.setdefault((nm, g), []).append(A[m, n] - A[m, s])
    for g in ("15-30", ">30"):
        a, b = (np.concatenate(R[(k, g)]) for k in ("finish", "control"))
        for l, f in (("quicker >5%", lambda x: (x < np.log(.95)).mean()), ("slower >5%", lambda x: (x > np.log(1.05)).mean())): d = [f(a[rng.integers(len(a), size=len(a))]) - f(b[rng.integers(len(b), size=len(b))]) for _ in range(800)]; print(g, l, "finish", pct(f(a)), len(a), "control", pct(f(b)), len(b), "difference CI", (100 * np.percentile(d, [2.5, 97.5])).round(1))
def memory():
    """'A small slip grows, a small gain does not': other windows, other cut-offs, and reversed labels as control."""
    for y in YRS:
        P = np.log(np.diff(C_(y), axis=1) / L); pj = F(y)["proj"].to_numpy(); q = np.digitize(pj, np.quantile(pj, np.linspace(0, 1, 21)[1:-1])); R = P.copy()
        for g in range(20): R[q == g] -= np.median(R[q == g], 0)
        for l, a, b, c in (("5-10 -> 10-15, seen at H-25", 1, 2, 5), ("0-5 -> 5-10, seen at 15-20", 0, 1, 3), ("0-5 -> 5-10, seen at H-25", 0, 1, 5), ("10-15 -> 15-20, seen at H-25", 2, 3, 5), ("10-15 -> 15-20, seen at 26.8-30", 2, 3, 7)):
            d = R[:, b] - R[:, a]; e = R[:, c] - R[:, a]; o = []
            for lo, hi in ((.01, .04), (.02, .06)): s, k = ((d > lo) & (d < hi)), ((d < -lo) & (d > -hi)); o.append((round(float(np.median(e[s]) / np.median(d[s])), 2), round(float(np.median(e[k]) / np.median(d[k])), 2)))
            print(y, l, "share kept (slower, quicker) at 1-4% and 2-6%", o)
def back():
    """After a leg 5-15% slow, course out: back within 5% on the next leg."""
    for y in YRS:
        A, _ = adj(y); X = np.expm1(A[:, [5, 7, 8, 9]]); m = (X[:, :-1] >= .05) & (X[:, :-1] < .15); print(y, "n", int(m.sum()), pct(X[:, 1:][m] < .05), "10-leg split 5-10, 10-15", [pct(X[:, 1:][(X[:, :-1] >= a) & (X[:, :-1] < b)] < .05) for a, b in ((.05, .1), (.1, .15))])
def young():
    """Men in their 20s against 40s: same pace, and same rank inside own age group."""
    for y in YRS:
        f = F(y).filter(pl.col("sex") == "M"); a, b = f.filter(pl.col("age") == "20"), f.filter(pl.col("age") == "40"); o = []
        for l in ("pace", "rank"):
            u, v = a["base"].to_numpy(), b["base"].to_numpy()
            if l == "rank": u, v = (np.argsort(np.argsort(z)) / len(z) for z in (u, v))
            e = np.quantile(u, np.linspace(0, 1, 9)[1:-1]); qa, qb = np.digitize(u, e), np.digitize(v, e); wa, wb = a["wall"].to_numpy(), b["wall"].to_numpy(); d = lambda i, j: np.mean([wa[i][qa[i] == k].mean() - wb[j][qb[j] == k].mean() for k in range(8)]); s = [d(rng.integers(len(u), size=len(u)), rng.integers(len(v), size=len(v))) for _ in range(300)]; o.append((l, round(100 * d(slice(None), slice(None)), 1), (100 * np.percentile(s, [2.5, 97.5])).round(1)))
        print(y, len(a), len(b), o)
if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
