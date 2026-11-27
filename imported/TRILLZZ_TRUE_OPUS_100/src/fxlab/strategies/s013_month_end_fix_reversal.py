"""S013: reversal of the pre-fix move at the month-end London 4pm WM/R fix (price-pressure reversal)."""
import calendar
from datetime import date

from .common import allowed, mk, day_bar

SPEC = {
    "id": "S013", "name": "Month-end London-fix pre-move reversal", "family": "Benchmark fixing / temporary price pressure",
    "hypothesis": "On the last trading day of the month, the move in the hour before the 4pm London fix is partly "
                  "reversed in the hour after the fix starts.",
    "rationale": "Evans (2018, JBF) reports strong negative serial correlation between pre- and post-Fix price changes, "
                 "particularly on the last trading day of the month, when hedging/rebalancing fix orders are largest. "
                 "Marsh-Panagiotou-Payne (2017 WP) find pre-Fix positions are unwound during the Fix. Mechanism: "
                 "predictable, price-insensitive month-end flow creates temporary price pressure that dealers "
                 "pre-position for and then unwind. Related to S003 (same fix) but conditional on month-end and on the "
                 "pre-fix move's sign, a different mechanism from S003's unconditional daily dealer-hedging pattern.",
    "features": "Calendar (last Mon-Fri of the month, excluding 25 Dec and 1 Jan); bars broker 17:00-17:45 "
                "(London 15:00-16:00, fixed under the EU-DST broker clock); daily ATR.",
    "entry": "pre = close(17:45 bar) - open(17:00 bar). If |pre| >= min_pre_atr*ATRd (primary 0, i.e. pre != 0), trade "
             "AGAINST pre. Decision on the completed "
             "17:45 bar; fill at the 18:00 open (= 16:00:00 London, inside the 15:57:30-16:02:30 window).",
    "exit": "Time exit after hold_bars (1 hour); stop 0.5*ATRd, target 0.5*ATRd.",
    "failure_regime": "Post-2015 fix reform (wider window) diluting price pressure; month-ends where flows continue "
                      "after the fix; only 24 month-ends.",
    "sources": "R023;R024;R005",
    "falsifier": "Zero-cost post-fix return against the pre-fix move not positive; or month-end not better than the "
                 "all-days variant.",
    "support": "DIRECT for the sign pattern (Evans 2018, abstract and working-paper excerpts only: the PDF body could "
               "not be text-extracted, so the windows and magnitudes were NOT verified). The 1-hour windows are our choice.",
}

# Pre-registration note: the first draft used min_pre_atr=0.10 as primary. A signal-COUNT check (no P&L computed)
# showed 26 signals in 2024, below the 30-trade gate, so the primary trades every month-end (as Evans measures the
# correlation over all month-ends) and the filtered rule is kept as variant 1.
PARAMS = {"hold_bars": 4, "k_stop": 0.5, "k_tgt": 0.5, "min_pre_atr": 0.0, "month_end_only": True}
VARIANTS = [
    {"hold_bars": 4, "k_stop": 0.5, "k_tgt": 0.5, "min_pre_atr": 0.10, "month_end_only": True},
    {"hold_bars": 4, "k_stop": 0.5, "k_tgt": 0.5, "min_pre_atr": 0.0, "month_end_only": False},
]


def last_trading_day(y, m):
    d = date(y, m, calendar.monthrange(y, m)[1])
    while d.weekday() >= 5 or (d.month, d.day) in ((12, 25), (1, 1)):
        d = date.fromordinal(d.toordinal() - 1)
    return d


def generate(ctx, p):
    out = []
    for s, b in ctx.data.items():
        for i in range(b.n):
            t = b.ts[i]
            if not (t.hour == 17 and t.minute == 45):
                continue
            if p["month_end_only"] and t.date() != last_trading_day(t.year, t.month):
                continue
            if not allowed(ctx, s, i):
                continue
            a = day_bar(ctx, s, i, 17, 0)
            if a is None or i - a != 3:
                continue
            pre = (b.c[i] - b.o[a]) / 0.0001
            atr = ctx.atrd[s][i]
            if pre == 0 or abs(pre) < p["min_pre_atr"] * atr:
                continue
            out.append(mk(s, i, "SELL" if pre > 0 else "BUY", p["k_stop"] * atr, p["k_tgt"] * atr, p["hold_bars"]))
    return out
