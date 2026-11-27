"""Data loading for the four development-only M15 BID CSVs.

Pure standard library (no pandas/numpy installed in this environment).
Timestamps are kept as naive broker-local datetimes exactly as encoded in the CSV;
the original string is preserved for signal output so the referee sees identical encoding.
"""
import csv
import os
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(ROOT, "DATA")
SYMBOLS = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")
PIP = 0.0001  # all four are USD-quote 5-digit pairs
TS_FMT = "%Y.%m.%d %H:%M:%S"
HOLDOUT_START = datetime(2025, 1, 1)


class Bars:
    """Column-oriented bar container for one symbol."""

    __slots__ = ("symbol", "ts", "ts_str", "o", "h", "l", "c", "tv", "spr_pts", "n")

    def __init__(self, symbol):
        self.symbol = symbol
        self.ts, self.ts_str = [], []
        self.o, self.h, self.l, self.c = [], [], [], []
        self.tv, self.spr_pts = [], []
        self.n = 0


def load(symbol):
    path = os.path.join(DATA_DIR, f"{symbol}_M15_BID_DEV_ONLY.csv")
    b = Bars(symbol)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            t = datetime.strptime(row["broker_time"], TS_FMT)
            if t >= HOLDOUT_START:
                raise RuntimeError(f"Holdout-period row found in {path}: {row['broker_time']}")
            b.ts.append(t)
            b.ts_str.append(row["broker_time"])
            b.o.append(float(row["open_bid"]))
            b.h.append(float(row["high_bid"]))
            b.l.append(float(row["low_bid"]))
            b.c.append(float(row["close_bid"]))
            b.tv.append(int(row["tick_volume"]))
            b.spr_pts.append(int(row["spread_points"]))
    for i in range(1, len(b.ts)):
        if b.ts[i] <= b.ts[i - 1]:
            raise RuntimeError(f"Non-increasing timestamp in {symbol} at row {i}")
    b.n = len(b.ts)
    return b


def load_all():
    return {s: load(s) for s in SYMBOLS}
