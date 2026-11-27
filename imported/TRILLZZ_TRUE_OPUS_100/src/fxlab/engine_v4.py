"""Engine v4: clock-based time exits. v1, v2 and v3 are preserved unchanged.

Defect fixed (found by the independent referee, reproduced 2026-11-20):
  v1-v3 located the time exit by counting AVAILABLE bars (`exit = entry_index + max_hold - 1`). When a candle is
  missing inside the holding window, the count runs past the intended clock time. Frozen S011 on 2024-03-20 (broker
  05:00 bar missing on all four pairs) therefore exited at the close of the 20:00 bar, i.e. 14:15 New York, 15 minutes
  AFTER the 14:00 FOMC statement, instead of at 14:00. v2/v3 'hole' detection (> 60 min) did not see a single
  missing 15-minute candle.

v4 rules (all causal: no fill uses a price that was not observable at the fill time):
  C1  Holding time is measured on the market CLOCK, never by counting printed candles. The scheduled entry time is
      signal_bar_open + 15 min. The exit deadline D = scheduled entry time advanced by `max_hold` regular
      15-minute market slots (Mon 00:00 - Fri 23:45 broker; weekend slots are not counted; holiday and outage slots
      ARE counted because the clock keeps running). A signal may instead carry an explicit event deadline
      (`exit_at`), e.g. the FOMC statement time from the public calendar; it then overrides max_hold.
  C2  Time exit at D: if the bar that ends exactly at D (open = D - 15 min) exists, exit at its CLOSE (the last
      observed price before D). If it is missing, the last pre-D price is unobservable, so exit at the OPEN of the
      first bar with open >= D (reason TIME_LATE_MISSING_BAR, flagged). Never fill at an earlier bar's close
      (that price existed before the exit order).
  C3  Entry: fill at the OPEN of the first printed bar after the signal bar (its open is the first observable price
      after the decision). If that is later than the scheduled entry time, flag entry_late. No pre-gap price is used.
  C4  Stops and targets are evaluated only on printed bars with open < D. A bar opening beyond a level fills at that
      open (gap-through). Same-bar stop and target: stop first (unchanged).
  C5  Stale signal bars (O=H=L=C, tick volume <= 3) are rejected (knowable at decision time). Nothing is rejected
      on information from after the decision.
  C6  No bar at or after D before the end of data: closed at the last close, flagged UNRESOLVED_END_OF_DATA.
Costs, sizing, spreads, slippage and commission are identical to v1-v3.
"""
from collections import namedtuple
from datetime import timedelta

from .data import PIP
from .engine import Signal, CostModel, BASE, STRESS, ZERO
from .engine_v2 import stale, USD_PER_PIP, START_BALANCE

ENGINE_VERSION = "v4.0"
SLOT = timedelta(minutes=15)

TradeV4 = namedtuple("TradeV4", "strategy_id symbol sig_i entry_i exit_i side entry exit stop_pips target_pips max_hold "
                                "reason gross_pips pnl_pips net_pips_incl_comm pnl_usd spread_entry_pips spread_exit_pips "
                                "slip_pips commission_usd truncated entry_late exit_deadline exit_fill_time "
                                "missing_slots_in_window")


def add_market_slots(t, n):
    """Advance broker time t by n regular 15-minute market slots (weekend slots skipped)."""
    while n > 0:
        t += SLOT
        if t.weekday() < 5:
            n -= 1
    return t


def market_slots_between(a, b):
    n, t = 0, a
    while t < b:
        if t.weekday() < 5:
            n += 1
        t += SLOT
    return n


class PreparedV4:
    def __init__(self, data):
        self.data = data
        self.idx = {s: {t: i for i, t in enumerate(b.ts)} for s, b in data.items()}


def simulate_one(prep, sig, cost, strategy_id, exit_at=None):
    b = prep.data[sig.symbol]
    i = sig.i
    if i + 1 >= b.n or stale(b, i):
        return None
    sched_entry = b.ts[i] + SLOT
    D = exit_at if exit_at is not None else add_market_slots(sched_entry, sig.max_hold)
    j = i + 1                                   # first printed bar after the signal bar
    if b.ts[j] >= D:                            # nothing printed before the deadline: no trade can be opened
        return None
    entry_late = b.ts[j] > sched_entry
    slip_e, slip_s = cost.entry_slip_pips * PIP, cost.stop_slip_pips * PIP
    sp_e = cost.spread(b, j)
    exit_px = reason = None
    stop_hit, sp_x, k_exit = False, 0.0, None
    k = j
    if sig.side == "BUY":
        entry = b.o[j] + sp_e + slip_e
        stop, tgt = entry - sig.stop_pips * PIP, entry + sig.target_pips * PIP
        while k < b.n and b.ts[k] < D:
            o, h, l = b.o[k], b.h[k], b.l[k]
            if k > j and o <= stop:
                exit_px, reason, stop_hit = o - slip_s, "STOP_GAP", True; break
            if k > j and o >= tgt:
                exit_px, reason = o, "TARGET_GAP"; break
            if l <= stop:
                exit_px, reason, stop_hit = stop - slip_s, "STOP", True; break
            if h >= tgt:
                exit_px, reason = tgt, "TARGET"; break
            k += 1
        if exit_px is not None:
            k_exit = k
        else:
            last_pre = k - 1                     # last printed bar with open < D
            if b.ts[last_pre] + SLOT == D:
                k_exit, exit_px, reason = last_pre, b.c[last_pre], "TIME"
            elif k < b.n:                        # bar ending at D missing: first observable price at/after D
                k_exit = k
                o = b.o[k]
                if o <= stop:
                    exit_px, reason, stop_hit = o - slip_s, "TIME_LATE_MISSING_BAR", True
                else:
                    exit_px, reason = o, "TIME_LATE_MISSING_BAR"
            else:
                k_exit, exit_px, reason = b.n - 1, b.c[b.n - 1], "UNRESOLVED_END_OF_DATA"
        pips = (exit_px - entry) / PIP
        gross = (exit_px + (slip_s if stop_hit else 0.0) - b.o[j]) / PIP
    else:
        entry = b.o[j] - slip_e
        stop, tgt = entry + sig.stop_pips * PIP, entry - sig.target_pips * PIP
        while k < b.n and b.ts[k] < D:
            s = cost.spread(b, k)
            o, h, l = b.o[k] + s, b.h[k] + s, b.l[k] + s
            if k > j and o >= stop:
                exit_px, reason, stop_hit, sp_x = o + slip_s, "STOP_GAP", True, s; break
            if k > j and o <= tgt:
                exit_px, reason, sp_x = o, "TARGET_GAP", s; break
            if h >= stop:
                exit_px, reason, stop_hit, sp_x = stop + slip_s, "STOP", True, s; break
            if l <= tgt:
                exit_px, reason, sp_x = tgt, "TARGET", s; break
            k += 1
        if exit_px is not None:
            k_exit = k
        else:
            last_pre = k - 1
            if b.ts[last_pre] + SLOT == D:
                sp_x = cost.spread(b, last_pre)
                k_exit, exit_px, reason = last_pre, b.c[last_pre] + sp_x, "TIME"
            elif k < b.n:
                sp_x = cost.spread(b, k)
                k_exit = k
                o = b.o[k] + sp_x
                if o >= stop:
                    exit_px, reason, stop_hit = o + slip_s, "TIME_LATE_MISSING_BAR", True
                else:
                    exit_px, reason = o, "TIME_LATE_MISSING_BAR"
            else:
                sp_x = cost.spread(b, b.n - 1)
                k_exit, exit_px, reason = b.n - 1, b.c[b.n - 1] + sp_x, "UNRESOLVED_END_OF_DATA"
        pips = (entry - exit_px) / PIP
        gross = (b.o[j] - (exit_px - sp_x - (slip_s if stop_hit else 0.0))) / PIP
    usd = pips * USD_PER_PIP - cost.commission_usd_rt
    fill_time = (b.ts[k_exit] + SLOT) if reason == "TIME" or (reason == "UNRESOLVED_END_OF_DATA") else b.ts[k_exit]
    if reason in ("STOP", "TARGET"):
        fill_time = b.ts[k_exit]  # intrabar; bar-open timestamp recorded (exact intrabar time unknown)
    missing = market_slots_between(sched_entry, D) - sum(1 for kk in range(j, (k_exit + 1)) if b.ts[kk] < D)
    return TradeV4(strategy_id, b.symbol, i, j, k_exit, sig.side, entry, exit_px, sig.stop_pips, sig.target_pips,
                   sig.max_hold, reason, gross, pips, pips - cost.commission_usd_rt / USD_PER_PIP, usd,
                   (sp_e / PIP) if sig.side == "BUY" else 0.0, (sp_x / PIP) if sig.side == "SELL" else 0.0,
                   cost.entry_slip_pips + (cost.stop_slip_pips if stop_hit else 0.0), cost.commission_usd_rt,
                   reason == "UNRESOLVED_END_OF_DATA", entry_late, D, fill_time,
                   max(0, missing) if reason in ("TIME", "TIME_LATE_MISSING_BAR") else None)


def simulate_fixed(prep, signals, cost, strategy_id, exit_at=None):
    """exit_at: optional dict {(symbol, sig_i): broker datetime} of explicit event deadlines."""
    out = []
    for sig in signals:
        t = simulate_one(prep, sig, cost, strategy_id, (exit_at or {}).get((sig.symbol, sig.i)))
        if t is not None:
            out.append(t)
    return out
