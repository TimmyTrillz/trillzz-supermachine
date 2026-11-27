"""Performance statistics. All USD figures are for 0.01 lot (1,000 units) per trade on a $5,000 paper balance."""
import math
from datetime import date, timedelta
from statistics import NormalDist

from .engine import daily_equity_changes

START_BALANCE = 5000.0


def trade_stats(trades):
    n = len(trades)
    if n == 0:
        return {"n": 0, "win_pct": None, "avg_pips": None, "net_pips": 0.0, "net_usd": 0.0, "pf": None,
                "t_stat": None}
    p = [t.pnl_pips for t in trades]
    usd = [t.pnl_usd for t in trades]
    mu = sum(p) / n
    sd = (sum((x - mu) ** 2 for x in p) / (n - 1)) ** 0.5 if n > 1 else 0.0
    gw = sum(x for x in usd if x > 0); gl = -sum(x for x in usd if x < 0)
    return {"n": n, "win_pct": 100.0 * sum(1 for x in usd if x > 0) / n, "avg_pips": mu,
            "net_pips": sum(p), "net_usd": sum(usd), "pf": (gw / gl) if gl > 0 else None,
            "t_stat": (mu / (sd / math.sqrt(n))) if sd > 0 else None}


def equity_stats(data, trades, cost, start, end):
    """Daily mark-to-market equity over every weekday in [start, end] (zero-P&L days included)."""
    chg = daily_equity_changes(data, trades, cost)
    d, eq, peak, mdd, series, days = start, START_BALANCE, START_BALANCE, 0.0, [], []
    while d <= end:
        if d.weekday() < 5:
            x = chg.get(d, 0.0)
            eq += x; series.append(x); days.append(d)
            peak = max(peak, eq); mdd = max(mdd, peak - eq)
        d += timedelta(days=1)
    n = len(series)
    mu = sum(series) / n if n else 0.0
    sd = (sum((x - mu) ** 2 for x in series) / (n - 1)) ** 0.5 if n > 1 else 0.0
    return {"end_equity": eq, "max_dd_usd": mdd, "max_dd_pct": 100 * mdd / START_BALANCE,
            "sharpe_ann": (mu / sd * math.sqrt(260)) if sd > 0 else None,
            "worst_day_usd": min(series) if series else 0.0}


def bonferroni_t(n_trials, alpha=0.05):
    """Two-sided per-test t-threshold after Bonferroni correction across all parameter trials (normal approx)."""
    return NormalDist().inv_cdf(1 - alpha / (2 * max(n_trials, 1)))


def fmt(x, nd=2):
    if x is None:
        return "n/a"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)
