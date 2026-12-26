#!/usr/bin/env bash
# Unduh XAUUSD M1 (UTC) per tahun dari Dukascopy. Pemakaian: scripts/unduh_data.sh bid|ask
# Pelan (1 permintaan sekaligus) dan memakai cache, jadi aman diulang kalau terputus.
set -u
cd "$(dirname "$0")/.."
export NODE_USE_ENV_PROXY=1 NODE_NO_WARNINGS=1
side=$1; gagal=0
for y in 2020 2021 2022 2023 2024 2025; do
  f=xauusd-m1-$side-$y
  [ -s "data/raw/$f.csv" ] && continue
  for coba in 1 2 3; do
    npx dukascopy-node -s -i xauusd -from $y-01-01 -to $((y+1))-01-01 -t m1 -p "$side" -v -f csv \
      -bs 1 -bp 700 -r 3 -rp 10000 --waf-mode off -ch -chpath data/.cache-$side -dir data/raw -fn "$f"
    [ -s "data/raw/$f.csv" ] && break
    echo "$f: percobaan $coba gagal"; sleep 60
  done
  [ -s "data/raw/$f.csv" ] && echo "$f selesai: $(wc -l < "data/raw/$f.csv") baris" || { echo "$f GAGAL"; gagal=1; }
done
exit $gagal
