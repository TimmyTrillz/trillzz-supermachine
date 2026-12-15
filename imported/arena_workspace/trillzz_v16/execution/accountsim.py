"""Shared-account simulator (v16). One account, many symbols, chronological M15 bars.

* Floating equity is marked EVERY bar at the adverse extreme (long: bid low; short: bid high + spread).
* Admission: account not shut; day not paused; open gross notional + new <= cap; per-trade nominal stop risk <= cap.
* Daily pause: if worst-case equity - start-of-broker-day equity <= -daily cap, every open position is liquidated at its
  adverse extreme on that bar and no entries are accepted until the next broker day.
* Shutdown: if worst-case equity - initial <= -overall cap, liquidate everything at adverse extremes; no more entries.
* Fills: entry at bar open (buy = bid+spread, sell = bid) +/- slippage; stop-first when a bar touches both; gap-through
  stops fill at the open; time exits at bar open.  Commission per side per lot (scenario).  Swap (HYPOTHETICAL
  pips/night) when a position is held across broker midnight, x3 for the Wednesday->Thursday rollover.
Bars: dict symbol -> DataFrame indexed by broker time with open/high/low/close (bid) and 'spread_pips' column.
"""
from dataclasses import dataclass, field
import pandas as pd
from execspec import P0, SYMBOLS, usd_per_pip, notional_usd, commission_usd, nominal_stop_risk_usd

@dataclass
class Intent:
    id: str
    symbol: str
    side: int           # +1 buy, -1 sell
    lots: float
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    stop_pips: float
    target_pips: float

def simulate(bars, intents, policy=P0, scenario='C14', slip_pips=0.1, stop_slip_pips=0.3, swap_pips_per_night=0.0):
    times = sorted(set().union(*[set(b.index) for b in bars.values()]))
    by_time = {}
    for it in intents:
        by_time.setdefault(pd.Timestamp(it.entry_time), []).append(it)
    realized = 0.0; open_ = []; log = []; events = []; curve = []
    shut = False; paused_day = None; day = None; day_start_eq = policy.initial_equity_usd

    def pip(sym): return SYMBOLS[sym].pip_size

    def close(p, t, px, reason):
        nonlocal realized
        pv = usd_per_pip(p['symbol'], px, p['lots'])
        gross = p['side'] * (px - p['entry_px']) / pip(p['symbol']) * pv
        comm = commission_usd(p['lots'], scenario, sides=1)
        net = gross - comm + p['swap_usd'] - p['comm_open']
        realized += gross - comm + p['swap_usd']           # open commission was booked at entry
        log.append(dict(id=p['id'], symbol=p['symbol'], side=p['side'], lots=p['lots'], entry_time=p['entry_time'], entry_px=p['entry_px'],
                        exit_time=t, exit_px=px, exit_reason=reason, gross_usd=round(gross, 4), commission_usd=round(comm + p['comm_open'], 4),
                        swap_usd=round(p['swap_usd'], 4), net_usd=round(net, 4), notional_usd=round(p['notional'], 2),
                        nominal_risk_usd=round(p['risk'], 4)))

    for t in times:
        bday = t.date()
        if bday != day:                                   # broker midnight: swap on held positions, new day start
            if day is not None:
                nights = 3 if pd.Timestamp(day).weekday() == 2 else 1
                for p in open_:
                    p['swap_usd'] += swap_pips_per_night * nights * usd_per_pip(p['symbol'], p['entry_px'], p['lots'])
            day = bday
            float_open = 0.0
            for p in open_:
                b = bars[p['symbol']]
                if t in b.index:
                    px = b.at[t, 'open'] + (b.at[t, 'spread_pips'] * pip(p['symbol']) if p['side'] < 0 else 0)
                    float_open += p['side'] * (px - p['entry_px']) / pip(p['symbol']) * usd_per_pip(p['symbol'], px, p['lots'])
            day_start_eq = policy.initial_equity_usd + realized + float_open
        # 1) entries at bar open
        for it in by_time.get(t, []):
            b = bars[it.symbol]
            if t not in b.index: events.append((t, it.id, 'no_bar')); continue
            if shut: events.append((t, it.id, 'rejected_shutdown')); continue
            if paused_day == bday: events.append((t, it.id, 'rejected_daily_pause')); continue
            sp = b.at[t, 'spread_pips']; o = b.at[t, 'open']
            px = o + (sp * pip(it.symbol) if it.side > 0 else 0) + it.side * slip_pips * pip(it.symbol)
            notl = notional_usd(it.symbol, px, it.lots)
            risk = usd_per_pip(it.symbol, px, it.lots) * (it.stop_pips + sp + slip_pips + stop_slip_pips) + commission_usd(it.lots, scenario)
            if risk > policy.max_nominal_stop_risk_usd + 1e-9: events.append((t, it.id, 'rejected_risk_cap')); continue
            if sum(p['notional'] for p in open_) + notl > policy.max_gross_notional_usd + 1e-9: events.append((t, it.id, 'rejected_notional_cap')); continue
            comm_open = commission_usd(it.lots, scenario, sides=1); realized -= comm_open
            open_.append(dict(id=it.id, symbol=it.symbol, side=it.side, lots=it.lots, entry_time=t, entry_px=px, exit_time=pd.Timestamp(it.exit_time),
                              stop=px - it.side * it.stop_pips * pip(it.symbol), target=px + it.side * it.target_pips * pip(it.symbol),
                              notional=notl, risk=risk, comm_open=comm_open, swap_usd=0.0))
            events.append((t, it.id, 'admitted'))
        # 2) exits on this bar
        for p in list(open_):
            b = bars[p['symbol']]
            if t not in b.index or t < p['entry_time']: continue
            sp = b.at[t, 'spread_pips'] * pip(p['symbol']); adj = sp if p['side'] < 0 else 0.0
            o, h, l = b.at[t, 'open'] + adj, b.at[t, 'high'] + adj, b.at[t, 'low'] + adj
            s = p['side']; ss = stop_slip_pips * pip(p['symbol'])
            if t >= p['exit_time'] and t > p['entry_time']:
                open_.remove(p); close(p, t, o - s * slip_pips * pip(p['symbol']), 'time'); continue
            if (s > 0 and o <= p['stop']) or (s < 0 and o >= p['stop']):
                open_.remove(p); close(p, t, o - s * ss, 'stop_gap'); continue
            hit_stop = (l <= p['stop']) if s > 0 else (h >= p['stop'])
            hit_tgt = (h >= p['target']) if s > 0 else (l <= p['target'])
            if hit_stop:
                open_.remove(p); close(p, t, p['stop'] - s * ss, 'stop' if not hit_tgt else 'stop_ambiguous'); continue
            if hit_tgt:
                open_.remove(p); close(p, t, p['target'], 'target')
        # 3) worst-case floating mark and account guards
        worst = 0.0; marks = {}
        for p in open_:
            b = bars[p['symbol']]
            if t not in b.index: continue
            sp = b.at[t, 'spread_pips'] * pip(p['symbol'])
            px = b.at[t, 'low'] if p['side'] > 0 else b.at[t, 'high'] + sp
            marks[id(p)] = px
            worst += p['side'] * (px - p['entry_px']) / pip(p['symbol']) * usd_per_pip(p['symbol'], px, p['lots'])
        eq_worst = policy.initial_equity_usd + realized + worst
        curve.append(dict(time=t, realized=round(realized, 4), floating_worst=round(worst, 4), equity_worst=round(eq_worst, 4), open_positions=len(open_),
                          open_gross_notional=round(sum(p['notional'] for p in open_), 2)))
        breach = None
        if not shut and eq_worst - policy.initial_equity_usd <= -policy.overall_loss_shutdown_usd: breach = 'shutdown'
        elif paused_day != bday and eq_worst - day_start_eq <= -policy.daily_loss_pause_usd: breach = 'daily_pause'
        if breach:
            for p in list(open_):
                if id(p) in marks:
                    open_.remove(p); close(p, t, marks[id(p)], 'liquidated_' + breach)
            events.append((t, '-', breach))
            if breach == 'shutdown': shut = True
            paused_day = bday
    for p in list(open_):
        events.append((times[-1], p['id'], 'open_at_end_unclosed'))
    return pd.DataFrame(log), pd.DataFrame(curve), pd.DataFrame(events, columns=['time', 'id', 'event'])
