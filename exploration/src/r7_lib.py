"""Shared pieces of round 7: 2026 full marathon first, 2025 only as a second witness."""
from r5_lib import *
K = np.array(KM["full"], float); L = np.diff(K); YRS = (2026, 2025); rng = np.random.default_rng(7)
PACE = [("<3:15", 0, 195), ("3:15-3:45", 195, 225), ("3:45-4:15", 225, 255), ("4:15-4:45", 255, 285), (">4:45", 285, 999)]
FULL = {}


def F(y):
    if y not in FULL: FULL[y] = load("full", y).with_columns(proj=pl.col("base") * 42.195 / 60)
    return FULL[y]


def adj(y):
    """Log leg pace over own 5-20K pace, minus the course. The course is the median leg profile of the steadiest quarter,
    taken inside each speed group. What is left is the runner. Column i = leg i+1."""
    f = F(y); r = np.log(f.select([f"p{i}" for i in range(1, 12)]).to_numpy() / f["base"].to_numpy()[:, None]); pj = f["proj"].to_numpy(); late = r[:, 5:] @ L[5:]; out = r.copy(); C = []
    for _, lo, hi in PACE:
        m = (pj >= lo) & (pj < hi); s = m & (late <= np.quantile(late[m], .25)); c = np.median(r[s], 0); C.append(c); out[m] -= c
    return out, np.array(C)


def boot(v, fn=np.mean, B=500):
    v = np.asarray(v); return np.percentile([fn(v[rng.integers(len(v), size=len(v))]) for _ in range(B)], [2.5, 97.5])
