"""Running example: a data pipeline (chapter 10/14). pure Python vs pandas vs Polars on 2M synthetic orders."""
import time, cProfile, pstats, io, random
import numpy as np, pandas as pd, polars as pl
N = 2_000_000
rng = np.random.default_rng(0)
cities = np.array(["Berlin", "Munich", "Hamburg", "Cologne", "Leipzig"])
df = pd.DataFrame({"city": cities[rng.integers(0, 5, N)], "qty": rng.integers(1, 10, N),
                   "price": rng.random(N) * 100})
rows = list(zip(df.city.tolist(), df.qty.tolist(), df.price.tolist()))
def py_agg(rows):
    tot = {}
    for city, q, p in rows:
        if q >= 3:
            tot[city] = tot.get(city, 0.0) + q * p
    return tot
def pd_agg(df):
    d = df[df.qty >= 3]
    return (d.qty * d.price).groupby(d.city).sum()
pdf = pl.from_pandas(df)
def pl_agg(pdf):
    return (pdf.lazy().filter(pl.col("qty") >= 3).group_by("city")
            .agg((pl.col("qty") * pl.col("price")).sum().alias("rev")).collect())
for name, fn, arg in [("pure python", py_agg, rows), ("pandas", pd_agg, df), ("polars lazy", pl_agg, pdf)]:
    fn(arg); t = time.perf_counter(); fn(arg); print(f"{name:12s} {(time.perf_counter()-t)*1e3:7.0f} ms")
print("memory: pandas", round(df.memory_usage(deep=True).sum()/1e6), "MB, polars", round(pdf.estimated_size()/1e6), "MB")
print(pl.from_pandas(df).lazy().filter(pl.col("qty") >= 3).group_by("city").agg(pl.col("price").sum()).explain())
pr = cProfile.Profile(); pr.enable(); py_agg(rows[:300_000]); [r for r in map(str, range(200_000))]; pr.disable()
s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(4); print(s.getvalue()[:1200])
