"""Engine v3: corrects v2's data-hole (outage) handling. v1 and v2 are preserved unchanged.

The problem with v2: at an intraweek data hole (e.g. 2024-07-02 11:45 -> 07-03 00:00), v2 closed open trades at the CLOSE
of the last bar BEFORE the hole (GAP_EXIT). A trader at 11:59 could not know an outage was about to start, so that
fill uses information only available afterwards. v2 also rejected trades whose fill bar was "stale", which is only
knowable once the fill bar has printed. Both are retrospective.

v3 rules (all causal):
  H1  No exit is ever made at a pre-gap price because a gap follows. A position open when a hole starts stays open.
  H2  The first observable price after a hole is the OPEN of the first bar after it. At that open, stop and target are
      evaluated gap-through style: if the open is beyond the stop, fill at the open minus stop slippage (STOP_GAP);
      if beyond the target, fill at the open (TARGET_GAP).
  H3  gap_policy="BAR_COUNT" (default, referee-like): holes contain no bars, so max_hold counts bars that exist.
      gap_policy="CONSERVATIVE": any position still open at the first bar after a hole is closed at that bar's OPEN
      (minus extra gap_slip_pips adverse slippage) with reason GAP_FIRST_AVAILABLE. Nothing is held past a
      discontinuity it was not planned for.
  H4  Entries: the order is sent after the signal bar closes and fills at the next bar that exists. If a hole lies
      between, it fills at the first open after the hole (flag entry_after_gap). It is NOT rejected (rejection would
      need knowledge of the hole) and NOT filled at a pre-gap price. CONSERVATIVE adds gap_slip_pips to such fills.
  H5  Stale quotes: signals on a stale signal bar are still rejected (knowable at decision time). The v2 rejection
      based on a stale FILL bar is removed.
  H6  A trade still open at the end of the data is closed at the last close and flagged UNRESOLVED (truncated=True).
Costs, sizing, stop-first rule and next-bar-open timing are unchanged from v1/v2.
"""
from collections import namedtuple, defaultdict

from .data import PIP
from .engine import Signal, CostModel, BASE, STRESS, ZERO
from .engine_v2 import hole_after, stale, USD_PER_PIP, START_BALANCE, Prepared

ENGINE_VERSION = "v3.0"

TradeV3 = namedtuple("TradeV3", "strategy_id symbol sig_i entry_i exit_i side entry exit stop_pips target_pips max_hold "
                                "reason gross_pips pnl_pips net_pips_incl_comm pnl_usd spread_entry_pips spread_exit_pips "
                                "slip_pips commission_usd truncated entry_after_gap crossed_gap")


def simulate_one(prep, sig, cost, strategy_id, gap_policy="BAR_COUNT", gap_slip_pips=1.0):
    b = prep.data[sig.symbol]
    hole = prep.hole[sig.symbol]
    j = sig.i + 1
    if j >= b.n or stale(b, sig.i):
        return None
    entry_after_gap = hole[sig.i]
    cons = gap_policy == "CONSERVATIVE"
    slip_e = (cost.entry_slip_pips + (gap_slip_pips if (cons and entry_after_gap) else 0.0)) * PIP
    slip_s = cost.stop_slip_pips * PIP
    gslip = gap_slip_pips * PIP
    last = min(j + sig.max_hold - 1, b.n - 1)
    truncated = (j + sig.max_hold - 1) > b.n - 1
    sp_e = cost.spread(b, j)
    exit_px = reason = None
    k_exit, stop_hit, crossed, sp_x = last, False, False, 0.0
    extra_slip = 0.0
    if sig.side == "BUY":
        entry = b.o[j] + sp_e + slip_e
        stop, tgt = entry - sig.stop_pips * PIP, entry + sig.target_pips * PIP
        for k in range(j, last + 1):
            o, h, l = b.o[k], b.h[k], b.l[k]
            after_hole = k > j and hole[k - 1]
            crossed = crossed or after_hole
            if k > j and o <= stop:
                exit_px, reason, k_exit, stop_hit = o - slip_s, "STOP_GAP", k, True; break
            if k > j and o >= tgt:
                exit_px, reason, k_exit = o, "TARGET_GAP", k; break
            if after_hole and cons:
                exit_px, reason, k_exit, extra_slip = o - gslip, "GAP_FIRST_AVAILABLE", k, gap_slip_pips; break
            if l <= stop:
                exit_px, reason, k_exit, stop_hit = stop - slip_s, "STOP", k, True; break
            if h >= tgt:
                exit_px, reason, k_exit = tgt, "TARGET", k; break
        if exit_px is None:
            exit_px, reason = b.c[last], ("UNRESOLVED_END_OF_DATA" if truncated else "TIME")
        pips = (exit_px - entry) / PIP
        gross = (exit_px + (slip_s if stop_hit else 0.0) + extra_slip * PIP - b.o[j]) / PIP
    else:
        entry = b.o[j] - slip_e
        stop, tgt = entry + sig.stop_pips * PIP, entry - sig.target_pips * PIP
        for k in range(j, last + 1):
            s = cost.spread(b, k)
            o, h, l = b.o[k] + s, b.h[k] + s, b.l[k] + s
            after_hole = k > j and hole[k - 1]
            crossed = crossed or after_hole
            if k > j and o >= stop:
                exit_px, reason, k_exit, stop_hit, sp_x = o + slip_s, "STOP_GAP", k, True, s; break
            if k > j and o <= tgt:
                exit_px, reason, k_exit, sp_x = o, "TARGET_GAP", k, s; break
            if after_hole and cons:
                exit_px, reason, k_exit, sp_x, extra_slip = o + gslip, "GAP_FIRST_AVAILABLE", k, s, gap_slip_pips; break
            if h >= stop:
                exit_px, reason, k_exit, stop_hit, sp_x = stop + slip_s, "STOP", k, True, s; break
            if l <= tgt:
                exit_px, reason, k_exit, sp_x = tgt, "TARGET", k, s; break
        if exit_px is None:
            sp_x = cost.spread(b, last)
            exit_px, reason = b.c[last] + sp_x, ("UNRESOLVED_END_OF_DATA" if truncated else "TIME")
        pips = (entry - exit_px) / PIP
        gross = (b.o[j] - (exit_px - sp_x - (slip_s if stop_hit else 0.0) - extra_slip * PIP)) / PIP
    usd = pips * USD_PER_PIP - cost.commission_usd_rt
    slip_total = (slip_e / PIP) + (cost.stop_slip_pips if stop_hit else 0.0) + extra_slip
    return TradeV3(strategy_id, b.symbol, sig.i, j, k_exit, sig.side, entry, exit_px, sig.stop_pips, sig.target_pips,
                   sig.max_hold, reason, gross, pips, pips - cost.commission_usd_rt / USD_PER_PIP, usd,
                   (sp_e / PIP) if sig.side == "BUY" else 0.0, (sp_x / PIP) if sig.side == "SELL" else 0.0,
                   slip_total, cost.commission_usd_rt, truncated, entry_after_gap, crossed)


def simulate_fixed(prep, signals, cost, strategy_id, gap_policy="BAR_COUNT"):
    out = []
    for sig in signals:
        t = simulate_one(prep, sig, cost, strategy_id, gap_policy)
        if t is not None:
            out.append(t)
    return out
