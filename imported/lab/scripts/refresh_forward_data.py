"""Refresh free daily bars for the research-only shadow forward test.

Public price data only: no trading, MT5, logins or API keys.

Usage:  python scripts/refresh_forward_data.py

Writes data/forward_daily/<SYMBOL>.csv (date,open,high,low,close,volume) and
MANIFEST.csv. Every run re-downloads the full history from START. If a symbol
fails, its previous file is kept and the exit code is 1.

Stock prices are split/dividend adjusted, so past values can shift slightly
after each dividend. Yahoo and Stooq may adjust differently; check the
manifest's source column before comparing runs.

Each run is also copied to snapshots/YYYYMMDD/ (UTC run date). Snapshots are
never overwritten: later runs on the same day go to YYYYMMDD_HHMMSS/.
"""
import csv
import hashlib
import io
import json
import math
import os
import shutil
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

START = "2025-01-01"
CRYPTO = ["BTCUSDT", "ETHUSDT", "XRPUSDT", "LTCUSDT"]
# US13 forward-test universe, then extras that are not part of the test.
STOCKS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOG", "META", "TSLA",
          "AMD", "NFLX", "INTC", "NKE", "KO", "BABA",
          "JPM", "XOM", "JNJ", "PG"]
BINANCE_HOSTS = ["api.binance.com", "data-api.binance.vision"]
OUT = Path(__file__).resolve().parent.parent / "data" / "forward_daily"
COLUMNS = ["date", "open", "high", "low", "close", "volume"]
DAY_MS = 86_400_000


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def fetch_binance(symbol, host):
    start = int(datetime.fromisoformat(START).replace(tzinfo=timezone.utc).timestamp() * 1000)
    now_ms = int(time.time() * 1000)
    rows = []
    while start < now_ms:
        query = urllib.parse.urlencode(
            {"symbol": symbol, "interval": "1d", "startTime": start, "limit": 1000})
        batch = json.loads(http_get(f"https://{host}/api/v3/klines?{query}"))
        if not batch:
            break
        for k in batch:
            if k[6] < now_ms:  # k[6] = close time: keep fully closed UTC days only
                day = datetime.fromtimestamp(k[0] / 1000, timezone.utc).strftime("%Y-%m-%d")
                rows.append([day] + k[1:6])  # exchange's own decimal strings
        start = batch[-1][0] + DAY_MS
    return rows


def last_stock_date():
    """Latest US/Eastern date whose session may be treated as finished."""
    now = datetime.now(ZoneInfo("America/New_York"))
    closed = (now.hour, now.minute) >= (16, 30)  # 30 min for late prints
    return (now if closed else now - timedelta(days=1)).strftime("%Y-%m-%d")


def fetch_yahoo(symbol):
    import yfinance as yf
    df = yf.Ticker(symbol).history(start=START, interval="1d", auto_adjust=True)
    return [[ts.strftime("%Y-%m-%d")]
            + [f"{r[c]:.6f}" for c in ("Open", "High", "Low", "Close")]
            + [f"{r['Volume']:.0f}"]
            for ts, r in df.iterrows()]


def fetch_stooq(symbol):
    text = http_get(f"https://stooq.com/q/d/l/?s={symbol.lower()}.us&i=d")
    if not text.startswith("Date,"):
        raise ValueError("Stooq did not return CSV")
    return [[r["Date"], r["Open"], r["High"], r["Low"], r["Close"], r["Volume"]]
            for r in csv.DictReader(io.StringIO(text))]


def validate(rows):
    if not rows:
        raise ValueError("no rows returned")
    dates = [r[0] for r in rows]
    if any(a >= b for a, b in zip(dates, dates[1:])):
        raise ValueError("dates not strictly increasing")
    for r in rows:
        o, h, l, c, v = map(float, r[1:])
        if not all(map(math.isfinite, (o, h, l, c, v))) or l <= 0 or v < 0:
            raise ValueError(f"bad value on {r[0]}")
        if h < max(o, c) - 1e-5 or l > min(o, c) + 1e-5:
            raise ValueError(f"inconsistent OHLC on {r[0]}")


def write_csv(path, header, rows):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    os.replace(tmp, path)


def refresh(symbol, sources, last_allowed=None):
    """Try sources in order; return the manifest row, or None if all fail."""
    for name, fetch in sources:
        try:
            rows = [r for r in fetch(symbol)
                    if r[0] >= START and (last_allowed is None or r[0] <= last_allowed)]
            validate(rows)
        except Exception as exc:
            print(f"WARN {symbol}: {name} failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            continue
        path = OUT / f"{symbol}.csv"
        write_csv(path, COLUMNS, rows)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"OK   {symbol:8} {name:24} rows={len(rows)} {rows[0][0]} -> {rows[-1][0]}")
        return [symbol, name, len(rows), rows[0][0], rows[-1][0], digest]
    print(f"FAIL {symbol}: all sources failed, previous file (if any) kept", file=sys.stderr)
    return None


def snapshot(symbols):
    """Copy this run's files and manifest into a new dated folder."""
    now = datetime.now(timezone.utc)
    dest = OUT / "snapshots" / now.strftime("%Y%m%d")
    if dest.exists():
        dest = dest.with_name(now.strftime("%Y%m%d_%H%M%S"))
    dest.mkdir(parents=True)
    for name in [*symbols, "MANIFEST"]:
        shutil.copy2(OUT / f"{name}.csv", dest)
    print(f"snapshot: {dest}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / "MANIFEST.csv"
    old = {}
    if manifest_path.exists():
        with open(manifest_path, newline="", encoding="utf-8") as f:
            old = {r[0]: r for r in list(csv.reader(f))[1:]}

    binance = [(h, lambda s, h=h: fetch_binance(s, h)) for h in BINANCE_HOSTS]
    stocks = [("yahoo", fetch_yahoo), ("stooq", fetch_stooq)]
    cutoff = last_stock_date()
    results = {s: refresh(s, binance) for s in CRYPTO}
    results.update({s: refresh(s, stocks, cutoff) for s in STOCKS})

    # A failed symbol keeps its old manifest row, which still describes its file.
    manifest = [r for r in (row or old.get(s) for s, row in results.items()) if r]
    write_csv(manifest_path, ["symbol", "source", "rows", "first_date", "last_date", "sha256"],
              manifest)
    snapshot([r[0] for r in manifest])
    failed = [s for s, row in results.items() if row is None]
    print(f"{len(results) - len(failed)}/{len(results)} refreshed" +
          (f"; FAILED: {' '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
