"""Shared definitions. Every script takes its clean sample from here."""
from pathlib import Path
import numpy as np
import polars as pl

ROOT = Path(__file__).parents[1]
KM = {"full": [0, 5, 10, 15, 20, 21.0975, 25, 26.8, 30, 35, 40, 42.195], "half": [0, 5, 10, 15, 20, 21.0975]}


def load(race, year, finishers=True, complete=True):
    """Clean runners. chip = finish mat - start mat. gun = official basis (from the gun).

    full 2025: records on the 10 ms grid are out (unknown source). Both years: a start reading
    in the first 15 minutes. complete: a reading at every mat, in order, no split under 2:20/km.
    """
    d = pl.read_parquet(ROOT / "cache" / f"{race}_{year}.parquet")
    k = KM[race]; n = len(k) - 1
    d = d.filter(~pl.col("category").fill_null("").str.contains("輪椅"))
    if (race, year) == ("full", 2025):
        d = d.filter(~pl.col("on10ms"))
    lim = 900 if race == "full" else 1800
    d = d.filter((pl.col("t0") > 0) & (pl.col("t0") < lim))
    d = d.with_columns(*[((pl.col(f"t{i}") - pl.col(f"t{i-1}")) / (k[i] - k[i - 1])).alias(f"p{i}") for i in range(1, n + 1)])
    d = d.with_columns(gun=pl.col(f"t{n}"), year=pl.lit(year), fin=pl.col("official").is_not_null())
    if finishers:
        d = d.filter("fin")
        if complete:
            d = d.filter((pl.col("n_mats") == n) & pl.all_horizontal(pl.col(f"p{i}") > 140 for i in range(1, n + 1)))
    if race == "full":  # base = pace over 5-20K
        d = d.with_columns(base=(pl.col("t4") - pl.col("t1")) / 15, late=(pl.col("t11") - pl.col("t8")) / 12.195,
                           h1=pl.col("t5") - pl.col("t0"), h2=pl.col("t11") - pl.col("t5"))
        d = d.with_columns(wall=pl.max_horizontal(*[pl.col(f"p{i}") for i in range(5, 12)]) > 1.25 * pl.col("base"))
    else:
        d = d.with_columns(base=(pl.col("t3") - pl.col("t1")) / 10)
    return d


def hms(s):
    s = int(round(s)); sign = "-" if s < 0 else ""; s = abs(s)
    return f"{sign}{s//3600}:{s%3600//60:02d}:{s%60:02d}" if s >= 3600 else f"{sign}{s//60}:{s%60:02d}"


def ci(p, n):
    return 1.96 * np.sqrt(p * (1 - p) / n)
