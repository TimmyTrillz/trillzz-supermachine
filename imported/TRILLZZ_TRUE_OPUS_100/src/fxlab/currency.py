"""Currency conversion for multi-currency research (fail-closed). Never uses present-day rates for historical trades.

Conventions (MT5-consistent, checked against OrderCalcProfit in TRILLZZ_CurrencyAudit v1.01: all 8 symbols within 1%):
  * A symbol BASEQUOTE has P&L in the QUOTE (profit) currency: pnl_quote = side * (close - open) * contract * lots.
  * pip size: 0.01 for JPY-quoted pairs, else 0.0001. point = 10^-digits.
  * Converting quote-currency P&L into a target currency T at time t uses a RATE TABLE of historical prices
    {symbol: price at t}. Rules, in order:
      1. quote == T                          -> unchanged
      2. base == T (e.g. GBPUSD into GBP)    -> divide by the trade's own close price (MT5 convention)
      3. direct cross T+quote (GBPUSD for USD->GBP) -> divide;  quote+T (USDJPY... for JPY->USD use 'USDJPY': divide) handled
      4. one explicit hop via USD
    A missing rate raises MissingConversion (fail closed). Rates must carry a timestamp <= the trade time and within
    `max_staleness` (default 1 day); a rate stamped after the trade time is refused (no look-ahead).
Research limits are USD (the FundedNext-target model: $12.50 / $25 / $50 / $150). A GBP demo scenario is reported in GBP
but its risk checks are made on the USD-equivalent at the trade's own time. $12.50 is never treated as GBP 12.50.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta


class MissingConversion(Exception):
    pass


USD_LIMITS = {"per_trade": 12.50, "aggregate": 25.0, "daily": 50.0, "overall": 150.0}


def parse_symbol(sym):
    return sym[:3], sym[3:6]


def pip_size(sym):
    return 0.01 if parse_symbol(sym)[1] == "JPY" else 0.0001


def pnl_quote(sym, side, open_px, close_px, lots, contract=100000):
    """side +1 buy, -1 sell. Result in the quote (profit) currency."""
    return side * (close_px - open_px) * contract * lots


@dataclass
class RateTable:
    """Historical prices {symbol: [(time, price), ...]} (any order). Lookup returns the latest price at or before t
    within max_staleness; never a later price."""
    series: dict
    max_staleness: timedelta = timedelta(days=1)

    def price(self, sym, t):
        best = None
        for ts, px in self.series.get(sym, ()):
            if ts <= t and (best is None or ts > best[0]):
                best = (ts, px)
        if best is None:
            raise MissingConversion(f"no {sym} rate at or before {t}")
        if t - best[0] > self.max_staleness:
            raise MissingConversion(f"{sym} rate at {best[0]} is stale for {t}")
        return best[1]


def convert(amount, from_ccy, to_ccy, t, rates, own_symbol=None, own_close=None):
    if from_ccy == to_ccy:
        return amount
    if own_symbol:
        b, q = parse_symbol(own_symbol)
        if q == from_ccy and b == to_ccy and own_close:
            return amount / own_close                                   # e.g. GBPUSD P&L (USD) into GBP
        if b == from_ccy and q == to_ccy and own_close:
            return amount * own_close
    for sym, op in ((to_ccy + from_ccy, "div"), (from_ccy + to_ccy, "mul")):
        if sym in rates.series:
            px = rates.price(sym, t)
            return amount / px if op == "div" else amount * px
    if "USD" not in (from_ccy, to_ccy):
        # the first leg reuses the trade's own price when it is the USD cross (e.g. USDJPY: JPY->USD at its close),
        # so the account-currency and USD-equivalent figures share the same JPY->USD step
        usd = convert(amount, from_ccy, "USD", t, rates, own_symbol=own_symbol, own_close=own_close)
        return convert(usd, "USD", to_ccy, t, rates)
    raise MissingConversion(f"no route {from_ccy}->{to_ccy} at {t}")


def trade_pnl(sym, side, open_px, close_px, lots, t_close, rates, account_ccy, contract=100000):
    """Returns dict with P&L in quote currency, USD research-equivalent and account currency (both at t_close)."""
    b, q = parse_symbol(sym)
    pq = pnl_quote(sym, side, open_px, close_px, lots, contract)
    usd = convert(pq, q, "USD", t_close, rates, own_symbol=sym, own_close=close_px)
    acc = convert(pq, q, account_ccy, t_close, rates, own_symbol=sym, own_close=close_px)
    return {"quote_ccy": q, "pnl_quote": pq, "pnl_usd": usd, "pnl_account": acc, "account_ccy": account_ccy}


def usd_risk_ok(loss_usd, kind="per_trade"):
    """Risk limits are USD. Pass the USD-equivalent loss; GBP or other account amounts must be converted first."""
    return loss_usd <= USD_LIMITS[kind] + 1e-9


def limit_in_account_ccy(kind, account_ccy, t, rates):
    """The USD research limit expressed in the account currency at time t (e.g. $12.50 -> GBP at GBPUSD(t))."""
    return convert(USD_LIMITS[kind], "USD", account_ccy, t, rates)
