"""Build one clean parquet table per race. The raw JSONL files are read only.

Columns: t0..tN = seconds from the gun at each mat (null = no reading), on10ms = all mats after
the start fall on a 10 ms grid (records from a different source).
"""
import json
from pathlib import Path
import polars as pl

RAW = Path(__file__).parents[2] / "data"
OUT = Path(__file__).parents[1] / "cache"
MIDNIGHT = {2025: 1766246400, 2026: 1797696000}
RACES = {"full": ("taipei_marathon", 11), "half": ("taipei_half_marathon", 5)}


def hms(s):
    try:
        h, m, x = s.split(":")
        v = int(h) * 3600 + int(m) * 60 + int(x)
        return v or None
    except (AttributeError, ValueError):
        return None


def rows(year, race):
    stem, n = RACES[race]
    for line in open(RAW / f"{year}_{stem}.jsonl", encoding="utf-8"):
        r = json.loads(line)
        cp = (r.get("raw_record") or {}).get("cp") or {}
        def unix(k):
            try:
                v = float(cp[str(k)]["unixtime"])
            except (KeyError, TypeError, ValueError):
                return None
            return v if v > MIDNIGHT[year] + 60 else None
        gun = unix(-1)
        u = [unix(k) for k in range(n + 1)]
        after = [round(x * 1000) for x in u[1:] if x]
        yield {
            "bib": r.get("bib"), "name": r.get("name"), "sex": {"男": "M", "女": "F"}.get(r.get("gender")),
            "country": r.get("country"), "category": r.get("category"), "gun_unix": gun,
            "official": hms(r.get("official_time_str")), "net_site": hms(r.get("net_time_str")),
            "on10ms": bool(after) and all(x % 10 == 0 for x in after), "n_mats": len(after),
            **{f"t{i}": (x - gun if x and gun else None) for i, x in enumerate(u)},
        }


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for race, (_, n) in RACES.items():
        for year in MIDNIGHT:
            df = pl.DataFrame(list(rows(year, race)), infer_schema_length=None)
            df = df.with_columns(chip=pl.col(f"t{n}") - pl.col("t0"), age=pl.col("category").str.extract(r"(\d{2})"))
            df.write_parquet(OUT / f"{race}_{year}.parquet")
            f = df.filter(pl.col("official").is_not_null())
            print(f"\n== {race} {year}: rows {len(df)}, gun values {df['gun_unix'].n_unique()}, official finish {len(f)}, on10ms {df['on10ms'].sum()} (official finish {f['on10ms'].sum()})")
            print("  no start", df["t0"].null_count(), "| start<=0", (df["t0"] <= 0).sum(), "| start>30min", (df["t0"] > 1800).sum(), "| finish without mat", f[f"t{n}"].null_count(), "| mat finish, no official", len(df.filter(pl.col("official").is_null() & pl.col(f"t{n}").is_not_null())))
            for lab, g in (("all", f), ("not on10ms", f.filter(~pl.col("on10ms")))):
                c = g["chip"].drop_nulls()
                k = 14400 if race == "full" else 7200
                print(f"  {lab}: n {len(g)} M {(g['sex']=='M').sum()} F {(g['sex']=='F').sum()} chip median {c.median()/60:.2f} min, chip<{k//3600}h {(c<k).mean():.3f}, official<3h {(g['official']<10800).sum()}, chip min {c.min()/60:.1f}")
            print("  |official - t_finish| median", (f["official"] - f[f"t{n}"]).abs().median(), "| net vs chip", (f["net_site"] - f["chip"]).abs().median())
            print("  null by mat", [df[f"t{i}"].null_count() for i in range(n + 1)])
            print("  non-monotone", sum(1 for r in df.select([f"t{i}" for i in range(n+1)]).iter_rows() if (v:=[x for x in r if x is not None]) != sorted(v)))
