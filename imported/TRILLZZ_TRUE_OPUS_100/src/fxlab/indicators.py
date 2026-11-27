"""Causal indicator helpers. Every value at index i uses only bars <= i (or completed days < day(i))."""
from collections import OrderedDict

from .data import PIP


def daily_bars(b):
    """Aggregate M15 bars into broker-calendar days.

    Returns (days, day_of_bar) where days is a list of dicts with o,h,l,c,first,last and
    day_of_bar[i] is the index into days for bar i. A day is only 'complete' for bars on later days.
    """
    days, day_of_bar = [], [0] * b.n
    cur = None
    for i in range(b.n):
        d = b.ts[i].date()
        if cur is None or cur["date"] != d:
            cur = {"date": d, "o": b.o[i], "h": b.h[i], "l": b.l[i], "c": b.c[i], "first": i, "last": i, "nbars": 0}
            days.append(cur)
        cur["h"] = max(cur["h"], b.h[i]); cur["l"] = min(cur["l"], b.l[i])
        cur["c"] = b.c[i]; cur["last"] = i; cur["nbars"] += 1
        day_of_bar[i] = len(days) - 1
    return days, day_of_bar


def prev_day_atr_pips(b, n=20, min_bars=40):
    """For each bar i: mean true range (pips) of the n most recent COMPLETED days before day(i).

    Partial days (< min_bars bars, e.g. holidays) are excluded from the average. None until warm.
    """
    days, dob = daily_bars(b)
    full = []  # indices of full days
    atr_by_day = [None] * len(days)
    trs = []
    prev_close = None
    for k, d in enumerate(days):
        # value for day k uses days < k
        atr_by_day[k] = (sum(trs[-n:]) / n) if len(trs) >= n else None
        if d["nbars"] >= min_bars:
            tr = d["h"] - d["l"] if prev_close is None else max(d["h"], prev_close) - min(d["l"], prev_close)
            trs.append(tr / PIP)
        prev_close = d["c"]
    return [atr_by_day[dob[i]] for i in range(b.n)], days, dob


def rolling_mean_std(x, n):
    """Mean/std of x[i-n+1..i]. None until n values."""
    m, s = [None] * len(x), [None] * len(x)
    sx = sxx = 0.0
    for i, v in enumerate(x):
        sx += v; sxx += v * v
        if i >= n:
            u = x[i - n]; sx -= u; sxx -= u * u
        if i >= n - 1:
            mu = sx / n
            var = max(sxx / n - mu * mu, 0.0)
            m[i], s[i] = mu, var ** 0.5
    return m, s


def index_by_ts(b):
    return {t: i for i, t in enumerate(b.ts)}
