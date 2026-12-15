"""Verify, compress and manifest the US stock M15 export. Usage: finish_usstocks.py SRC_DIR OUT_DIR"""
import csv, gzip, hashlib, io, sys
from collections import Counter
from datetime import datetime
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
HEAD = "server_time,open,high,low,close,tick_volume,spread_points,real_volume"
best = {}  # MT5 was restarted: later OK results replace earlier failures
for part in ("LIST_RESULT_a.csv", "LIST_RESULT_b.csv", "LIST_RESULT.csv"):
    for r in csv.DictReader(open(src / part, encoding="utf-8-sig")):
        if r["mode"] == "E" and (r["status"] == "OK" or r["symbol"] not in best):
            best[r["symbol"]] = r
res = [best[k] for k in sorted(best)]
man, problems = [], []
for r in res:
    s = r["symbol"]
    if r["mode"] != "E":
        continue
    if r["status"] != "OK":
        problems.append(f"{s}: status {r['status']} failed years {r['failed_years']}")
        continue
    raw = (src / "pool" / f"{s}_M15_2015_2024.csv").read_bytes()
    lines = raw.decode("ascii").splitlines()
    if lines[0] != HEAD:
        problems.append(f"{s}: bad header")
    prev, years, bad, zero_spread = None, Counter(), 0, 0
    for ln in lines[1:]:
        t, o, h, l, c, tv, sp, rv = ln.split(",")
        d = datetime.strptime(t, "%Y.%m.%d %H:%M")
        if not 2015 <= d.year <= 2024:
            sys.exit(f"STOP {s}: row outside 2015-2024: {t}")
        if prev and d <= prev:
            problems.append(f"{s}: not increasing at {t}")
        prev = d
        years[d.year] += 1
        o, h, l, c = map(float, (o, h, l, c))
        bad += not (0 < l <= min(o, c) and h >= max(o, c))
        zero_spread += sp == "0"
    n = len(lines) - 1
    if n != int(r["bar_count"]):
        problems.append(f"{s}: {n} rows, log says {r['bar_count']}")
    if bad:
        problems.append(f"{s}: {bad} bars with bad OHLC")
    first = int(lines[1][:4])
    for y in range(first + 1, 2025):
        if years[y] < 6000:
            problems.append(f"{s}: only {years[y]} bars in {y}")
    with open(out / f"{s}_M15_2015_2024.csv.gz", "wb") as f, gzip.GzipFile("", "wb", 9, f, mtime=0) as g:
        g.write(raw)
    man.append([s, r["description"], r["path"], r["exchange"], lines[1][:16], lines[-1][:16], n,
                r["contract_size"], r["digits"], r["trade_mode"], r["currency_profit"], f"{zero_spread / n:.3f}"])
with open(out / "MANIFEST.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow("symbol description path exchange first_bar_time last_bar_time bar_count contract_size digits trade_mode currency zero_spread_share".split())
    w.writerows(man)
files = sorted(p for p in out.iterdir() if p.name != "SHA256.txt")
(out / "SHA256.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files), newline="\n")
# read back what was written
maxd = max(gzip.open(p, "rt").read().splitlines()[-1][:16] for p in out.glob("*.gz"))
print("symbols", len(man), "rows", sum(m[6] for m in man), "bytes", sum(p.stat().st_size for p in out.iterdir()), "latest row", maxd)
print("late starts", [(m[0], m[4]) for m in man if m[4] >= "2015.01.06"])
print("zero spread share min/max", min(m[11] for m in man), max(m[11] for m in man))
print("problems", *problems, sep="\n  ")
