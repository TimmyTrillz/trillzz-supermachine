"""engine_v2 - versioned upgrade of engine.py (engine.py is UNCHANGED; all original results were produced by v1). See ENGINE_V2_DELTA.md.
Changes vs v1:
 D1  No look-ahead on holiday gaps: v1 flattened before ANY >1h gap using knowledge of the future gap. v2 flattens only at a CALENDAR-KNOWN time
     (Friday broker slot 95 = 23:45 bar close). Unforeseen gaps (holidays, early closes) are traded THROUGH: stop/target are evaluated at the reopening bar's open.
 D2  Favourable target gaps fill at the (better) open instead of the target level; adverse stop gaps already filled at the open (unchanged).
 D3  Unrealised P&L for daily floating equity is marked at the base (non-rollover) spread so a rollover-hour spread doubling cannot create artificial equity dips.
 D4  Multi-strategy account accounting (account_stats): combined daily floating equity, daily-loss breaches versus a limit, max concurrent open positions.
 D5  Each trade records engine='v2' and 'weekend_flat'/'gap_open_fill' flags for audit.
Unchanged on purpose: next-bar-open fill, bid/ask handling, stop-first inside a bar, slippage and cost scenarios, overlap rule (one position per strategy-symbol).
"""
import math, datetime as dt
from common import PIP, SYMS
import engine as v1
from engine import SPREAD, SCEN, USD_PER_PIP, MIN15, START_BAL, spread_pips

GAP_THRESHOLD = dt.timedelta(hours=1)


def sim_trade(d, sym, i, side, stop, target, hold, scen):
    n = len(d['t']); f = i + 1
    if f >= n: return None, 'no_next_bar'
    if d['dt'][f] - d['dt'][i] != MIN15: return None, 'gap_after_signal_bar'
    sm, slip, comm = SCEN[scen]; slipP = slip * PIP
    sp_f = spread_pips(sym, d['dt'][f], sm) * PIP
    o = d['o'][f]; buy = side == 'BUY'
    entry = o + sp_f + slipP if buy else o - slipP
    stoplvl = entry - stop * PIP if buy else entry + stop * PIP
    tgtlvl = entry + target * PIP if buy else entry - target * PIP
    end = min(f + hold - 1, n - 1); exit_px = None; reason = None; xj = end; mtm = []; flags = []
    for j in range(f, end + 1):
        spj = spread_pips(sym, d['dt'][j], sm) * PIP
        gap_bar = j > f and d['dt'][j] - d['dt'][j - 1] > GAP_THRESHOLD
        if gap_bar: flags.append('gap_open_fill')
        if buy:
            lo, hi, op = d['l'][j], d['h'][j], d['o'][j]
            if lo <= stoplvl:
                exit_px = (min(stoplvl, op) if j > f else stoplvl) - slipP; reason = 'stop'; xj = j; break
            if hi >= tgtlvl:
                exit_px = max(tgtlvl, op) if j > f else tgtlvl; reason = 'target'; xj = j; break
        else:
            hi, lo, op = d['h'][j] + spj, d['l'][j] + spj, d['o'][j] + spj
            if hi >= stoplvl:
                exit_px = (max(stoplvl, op) if j > f else stoplvl) + slipP; reason = 'stop'; xj = j; break
            if lo <= tgtlvl:
                exit_px = min(tgtlvl, op) if j > f else tgtlvl; reason = 'target'; xj = j; break
        weekend = d['dt'][j].weekday() == 4 and d['slot'][j] == 95  # calendar-known: Friday 23:45 bar
        if j == end or weekend:
            exit_px = d['c'][j] - slipP if buy else d['c'][j] + spj + slipP
            reason = 'time' if j == end else 'weekend_flat'; xj = j; break
        if d['last_of_day'][j]:
            spm = SPREAD[sym] * sm * PIP  # D3: mark at non-rollover spread
            u = (d['c'][j] - entry) / PIP if buy else (entry - (d['c'][j] + spm)) / PIP
            mtm.append((d['date'][j], u))
    pips = (exit_px - entry) / PIP if buy else (entry - exit_px) / PIP
    pips -= comm / USD_PER_PIP
    return {'sym': sym, 'sig_i': i, 'fill_i': f, 'exit_i': xj, 'side': side, 'entry': entry, 'exit': exit_px, 'reason': reason,
            'pips': pips, 'usd': pips * USD_PER_PIP, 'fill_year': d['dt'][f].year, 'fill_time': d['t'][f], 'exit_time': d['t'][xj],
            'date_exit': d['date'][xj], 'mtm': mtm, 'engine': 'v2', 'flags': flags}, None


def run_signals(ctx, signals, scen):
    trades = []; skips = {}; by = {}
    for s in signals: by.setdefault(s[0], []).append(s)
    for sym, lst in by.items():
        lst.sort(key=lambda x: x[1]); last_exit = -1
        for (_, i, side, stop, target, hold) in lst:
            if i + 1 <= last_exit: skips['overlap'] = skips.get('overlap', 0) + 1; continue
            tr, why = sim_trade(ctx[sym], sym, i, side, stop, target, hold, scen)
            if tr is None: skips[why] = skips.get(why, 0) + 1; continue
            last_exit = tr['exit_i']; trades.append(tr)
    trades.sort(key=lambda x: (x['fill_time'], x['sym']))
    return trades, skips


stats = v1.stats  # identical accounting formulas (verified by regression tests)


def account_stats(trades_by_strategy, daily_limit_usd=None, max_limit_usd=None):
    """Combined account: all strategies' trades in ONE paper account (0.01 lot each). Returns combined daily floating equity metrics."""
    real = {}; unreal = {}; events = []
    for sid, tr in trades_by_strategy.items():
        for t in tr:
            real[t['date_exit']] = real.get(t['date_exit'], 0.0) + t['usd']
            for (d, u) in t['mtm']: unreal[d] = unreal.get(d, 0.0) + u * USD_PER_PIP
            events.append((t['fill_time'], 1)); events.append((t['exit_time'], -1))
    days = sorted(set(real) | set(unreal)); cum = 0.0; prev = 0.0; peak = 0.0; mdd = 0.0; worst = 0.0; breaches = 0
    for d in days:
        cum += real.get(d, 0.0); eq = cum + unreal.get(d, 0.0); ch = eq - prev; prev = eq
        peak = max(peak, eq); mdd = max(mdd, peak - eq); worst = min(worst, ch)
        if daily_limit_usd is not None and ch < -daily_limit_usd: breaches += 1
    events.sort(); cur = 0; mx = 0
    for _, k in events: cur += k; mx = max(mx, cur)
    return {'net_usd': cum, 'maxdd_usd': mdd, 'worst_day_usd': worst, 'daily_limit_breaches': breaches, 'max_concurrent_positions': mx,
            'maxdd_breach': (max_limit_usd is not None and mdd > max_limit_usd)}
