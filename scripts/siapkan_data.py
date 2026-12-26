"""Periksa data M1 Bid/Ask, lalu gabungkan menjadi M15 (UTC, waktu = awal candle)."""
import json
import numpy as np, pandas as pd

O = ["open", "high", "low", "close"]
rep = {}

def muat(sisi):
    d = pd.concat([pd.read_csv(f"data/raw/xauusd-m1-{sisi}-{y}.csv") for y in range(2020, 2026)])
    rep[sisi] = {
        "baris": len(d), "duplikat": int(d.timestamp.duplicated().sum()),
        "urut": bool(d.timestamp.is_monotonic_increasing), "kosong": int(d.isna().sum().sum()),
        "bukan_kelipatan_menit": int((d.timestamp % 60000 != 0).sum()),
        "ohlc_salah": int(((d.low > d[O].min(axis=1)) | (d.high < d[O].max(axis=1)) | (d[O] <= 0).any(axis=1)).sum())}
    d["waktu"] = pd.to_datetime(d.timestamp, unit="ms", utc=True)
    return d.drop_duplicates("timestamp").set_index("waktu").sort_index()[O + ["volume"]]

b, a = muat("bid"), muat("ask")
rep["menit_hanya_bid"], rep["menit_hanya_ask"] = len(b.index.difference(a.index)), len(a.index.difference(b.index))
m = b.join(a.drop(columns="volume"), rsuffix="_ask", how="inner")
sp = m.close_ask - m.close
rep["spread_usd"] = {k: round(float(v), 3) for k, v in dict(median=sp.median(), rata2=sp.mean(), p95=sp.quantile(.95), p99=sp.quantile(.99), maks=sp.max(), min=sp.min()).items()}
rep["spread_median_per_tahun"] = {int(k): round(float(v), 3) for k, v in sp.groupby(sp.index.year).median().items()}
rep["spread_negatif"] = int((sp < 0).sum())
r = m.close.pct_change().abs()
rep["lonjakan_1menit_terbesar"] = {str(k): round(float(v) * 100, 2) for k, v in r.nlargest(6).items()}

# Celah
s = m.index.to_series(); g = s.diff().dt.total_seconds() / 60; aw = s.shift()
c = pd.DataFrame({"dari": aw, "sampai": s, "menit": g})[g > 15]
akhir_pekan = (c.dari.dt.dayofweek == 4) & (c.sampai.dt.dayofweek >= 6) & (c.menit < 3100)
harian = (c.menit <= 75) & c.dari.dt.hour.isin([20, 21, 22])
lain = c[~akhir_pekan & ~harian]
rep["celah"] = {"akhir_pekan": int(akhir_pekan.sum()), "istirahat_harian": int(harian.sum()), "lainnya": len(lain)}
rep["celah_lainnya"] = [f"{x.dari:%Y-%m-%d %H:%M %a} -> {x.sampai:%Y-%m-%d %H:%M %a} ({x.menit:.0f} mnt)" for x in lain.itertuples()]
# Zona waktu: istirahat harian New York 17:00 = 21 UTC (musim panas) / 22 UTC (musim dingin)
h = c[harian]
rep["jam_utc_mulai_istirahat"] = {n: {int(k): int(v) for k, v in h[h.dari.dt.month.isin(bl)].dari.dt.ceil("h").dt.hour.value_counts().items()} for n, bl in {"Jun-Agu": [6, 7, 8], "Des-Feb": [12, 1, 2]}.items()}
rep["menit_per_tahun"] = {int(k): int(v) for k, v in m.groupby(m.index.year).size().items()}

ag = {"open": "first", "high": "max", "low": "min", "close": "last"}
q = m.resample("15min").agg({**ag, "volume": "sum", **{k + "_ask": v for k, v in ag.items()}}).dropna()
rep["m15"] = {"candle": len(q), "awal": str(q.index[0]), "akhir": str(q.index[-1])}
m.to_parquet("data/xauusd_m1.parquet"); q.to_parquet("data/xauusd_m15.parquet")
json.dump(rep, open("data/pemeriksaan.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
