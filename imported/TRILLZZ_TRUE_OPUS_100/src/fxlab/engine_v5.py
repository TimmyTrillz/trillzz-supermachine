"""Engine v5 = engine v4 (clock exits, causal fills) + overnight financing (swap). v1-v4 are unchanged.

Swap rates for this broker are UNKNOWN. They are therefore an explicit, conservative assumption, never zero:
  - The swap is charged on BOTH long and short positions (a conservative assumption: real brokers credit one side
    only if the rate differential is large enough after markup).
  - A night is charged when a position is open across a broker 00:00 rollover:
      Tue/Wed/Fri 00:00 -> 1 night; Thu 00:00 (the Wed->Thu rollover) -> 3 nights (weekend roll, standard FX
      convention); Mon 00:00 -> 0 (the weekend is already charged on Wednesday). The rollover at the very start of a
      week (Mon 00:00) is never crossed by a position opened that week.
  - Charge per night per 0.01 lot = swap_pips_per_night x $0.10.
Models: SWAP_BASE 0.5 pip/night, SWAP_STRESS 1.0, SWAP_BOUND 2.0 (upper sensitivity bound).
Reference: in 2023-24 USD policy rates (about 5.25-5.50%) exceeded AUD (about 3.1-4.35%). A long AUDUSD position
would typically pay about 1-1.25% a year plus markup, about $0.02-0.04/night on $650 notional (0.2-0.4 pip). That
is general knowledge, not a broker quote. The models above deliberately exceed it.
"""
from collections import namedtuple
from datetime import datetime, timedelta

from . import engine_v4 as E4
from .engine import Signal, BASE, STRESS, ZERO

ENGINE_VERSION = "v5.0"
SWAP_MODELS = {"SWAP_NONE_DIAGNOSTIC": 0.0, "SWAP_BASE": 0.5, "SWAP_STRESS": 1.0, "SWAP_BOUND": 2.0}
TradeV5 = namedtuple("TradeV5", list(E4.TradeV4._fields) + ["swap_nights", "swap_pips", "swap_usd", "pnl_usd_all_in",
                                                            "net_pips_all_in", "crosses_weekend"])


def swap_nights(entry_time, exit_time):
    n, weekend = 0, False
    d = datetime(entry_time.year, entry_time.month, entry_time.day) + timedelta(days=1)
    while d <= exit_time:
        wd = d.weekday()
        if wd in (1, 2, 4):
            n += 1
        elif wd == 3:
            n += 3
        elif wd == 0:
            weekend = True
        d += timedelta(days=1)
    return n, weekend


def simulate_one(prep, sig, cost, strategy_id, swap_pips_per_night, exit_at=None):
    t = E4.simulate_one(prep, sig, cost, strategy_id, exit_at)
    if t is None:
        return None
    b = prep.data[sig.symbol]
    nights, weekend = swap_nights(b.ts[t.entry_i], t.exit_fill_time)
    sw_pips = nights * swap_pips_per_night
    sw_usd = sw_pips * E4.USD_PER_PIP
    all_in = t.pnl_usd - sw_usd
    return TradeV5(*t, nights, sw_pips, sw_usd, all_in, all_in / E4.USD_PER_PIP, weekend)


def simulate_fixed(prep, signals, cost, strategy_id, swap_pips_per_night, exit_at=None):
    out = []
    for g in signals:
        t = simulate_one(prep, g, cost, strategy_id, swap_pips_per_night, (exit_at or {}).get((g.symbol, g.i)))
        if t is not None:
            out.append(t)
    return out
