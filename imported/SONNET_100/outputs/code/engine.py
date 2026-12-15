"""Internal development backtester (stdlib only). Assumptions are documented in ENGINE_AUDIT.md.
Costs are MODELLED HYPOTHESES, not verified broker terms. Data are M15 BID bars (not tick data).
Per 0.01 lot on USD-quote pairs: 1 pip = USD 0.10.
"""
import math, datetime as dt
from common import PIP, SYMS

SPREAD = {'EURUSD': 0.8, 'GBPUSD': 1.1, 'AUDUSD': 1.1, 'NZDUSD': 1.6}  # modelled typical retail spread, pips
# scenario: (spread multiplier, slippage pips per side, commission USD round trip per 0.01 lot)
SCEN = {'base': (1.0, 0.1, 0.0), 's15': (1.5, 0.3, 0.07), 's20': (2.0, 0.5, 0.14)}
USD_PER_PIP = 0.10
MIN15 = dt.timedelta(minutes=15)
GAP_EXIT = dt.timedelta(hours=1)
START_BAL = 5000.0


def spread_pips(sym, t, mult):
    s = SPREAD[sym] * mult
    if t.hour in (23, 0):  # rollover / thin hours widen
        s *= 2.0
    return s


def sim_trade(d, sym, i, side, stop, target, hold, scen):
    """Signal bar i (completed). Fill at open of bar i+1. Returns (trade_dict or None, skip_reason)."""
    n = len(d['t'])
    f = i + 1
    if f >= n:
        return None, 'no_next_bar'
    if d['dt'][f] - d['dt'][i] != MIN15:
        return None, 'gap_after_signal_bar'
    sm, slip, comm = SCEN[scen]
    slipP = slip * PIP
    sp_f = spread_pips(sym, d['dt'][f], sm) * PIP
    o = d['o'][f]
    buy = side == 'BUY'
    entry = o + sp_f + slipP if buy else o - slipP
    stoplvl = entry - stop * PIP if buy else entry + stop * PIP
    tgtlvl = entry + target * PIP if buy else entry - target * PIP
    end = min(f + hold - 1, n - 1)
    exit_px = None; reason = None; xj = end
    mtm = []
    for j in range(f, end + 1):
        if j > f and d['dt'][j] - d['dt'][j - 1] > GAP_EXIT:
            # flat before any gap longer than 1h (weekend/holiday); exit at close of previous bar
            pj = j - 1
            spp = spread_pips(sym, d['dt'][pj], sm) * PIP
            exit_px = d['c'][pj] - slipP if buy else d['c'][pj] + spp + slipP
            reason = 'gap_flat'; xj = pj
            break
        spj = spread_pips(sym, d['dt'][j], sm) * PIP
        if buy:
            lo, hi, op = d['l'][j], d['h'][j], d['o'][j]
            if lo <= stoplvl:
                px = min(stoplvl, op) if j > f else stoplvl
                exit_px = px - slipP; reason = 'stop'; xj = j; break
            if hi >= tgtlvl:
                exit_px = tgtlvl; reason = 'target'; xj = j; break
        else:
            hi, lo, op = d['h'][j] + spj, d['l'][j] + spj, d['o'][j] + spj
            if hi >= stoplvl:
                px = max(stoplvl, op) if j > f else stoplvl
                exit_px = px + slipP; reason = 'stop'; xj = j; break
            if lo <= tgtlvl:
                exit_px = tgtlvl; reason = 'target'; xj = j; break
        if j == end:
            exit_px = d['c'][j] - slipP if buy else d['c'][j] + spj + slipP
            reason = 'time'; xj = j; break
        if d['last_of_day'][j]:
            u = (d['c'][j] - entry) / PIP if buy else (entry - (d['c'][j] + spj)) / PIP
            mtm.append((d['date'][j], u))
    pips = (exit_px - entry) / PIP if buy else (entry - exit_px) / PIP
    pips -= comm / USD_PER_PIP
    return {'sym': sym, 'sig_i': i, 'fill_i': f, 'exit_i': xj, 'side': side, 'entry': entry, 'exit': exit_px,
            'reason': reason, 'pips': pips, 'usd': pips * USD_PER_PIP, 'fill_year': d['dt'][f].year,
            'fill_time': d['t'][f], 'exit_time': d['t'][xj], 'date_exit': d['date'][xj], 'mtm': mtm}, None


def run_signals(ctx, signals, scen):
    """signals: list of (sym,i,side,stop,target,hold). One open position per symbol (overlaps skipped). Returns trades, skips."""
    trades = []; skips = {}
    by = {}
    for s in signals:
        by.setdefault(s[0], []).append(s)
    for sym, lst in by.items():
        lst.sort(key=lambda x: x[1])
        last_exit = -1
        for (_, i, side, stop, target, hold) in lst:
            if i + 1 <= last_exit:
                skips['overlap'] = skips.get('overlap', 0) + 1; continue
            tr, why = sim_trade(ctx[sym], sym, i, side, stop, target, hold, scen)
            if tr is None:
                skips[why] = skips.get(why, 0) + 1; continue
            last_exit = tr['exit_i']
            trades.append(tr)
    trades.sort(key=lambda x: (x['fill_time'], x['sym']))
    return trades, skips


def stats(ctx, trades, year=None, quarter=None, sym=None):
    tr = [t for t in trades if (year is None or t['fill_year'] == year) and (sym is None or t['sym'] == sym)
          and (quarter is None or ((int(t['fill_time'][5:7]) - 1) // 3 + 1) == quarter)]
    n = len(tr)
    out = {'n': n, 'pips': 0.0, 'usd': 0.0, 'exp_pips': 0.0, 'win': 0.0, 'pf': 0.0, 't': 0.0, 'maxdd_usd': 0.0,
           'maxdd_pct': 0.0, 'sharpe_daily': 0.0}
    if n == 0:
        return out
    pl = [t['pips'] for t in tr]
    out['pips'] = sum(pl); out['usd'] = out['pips'] * USD_PER_PIP; out['exp_pips'] = out['pips'] / n
    out['win'] = sum(1 for x in pl if x > 0) / n
    gw = sum(x for x in pl if x > 0); gl = -sum(x for x in pl if x < 0)
    out['pf'] = gw / gl if gl > 0 else float('inf')
    if n > 1:
        m = out['exp_pips']; sd = math.sqrt(sum((x - m) ** 2 for x in pl) / (n - 1))
        out['t'] = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    # daily floating equity: realised by exit date + unrealised of open trades at each day end
    real = {}; unreal = {}
    for t in tr:
        real[t['date_exit']] = real.get(t['date_exit'], 0.0) + t['usd']
        for (dte, u) in t['mtm']:
            unreal[dte] = unreal.get(dte, 0.0) + u * USD_PER_PIP
    days = sorted(set(real) | set(unreal))
    cum = 0.0; peak = 0.0; mdd = 0.0; prev = 0.0; dr = []
    for dte in days:
        cum += real.get(dte, 0.0)
        eq = cum + unreal.get(dte, 0.0)
        peak = max(peak, eq); mdd = max(mdd, peak - eq)
        dr.append(eq - prev); prev = eq
    out['maxdd_usd'] = mdd; out['maxdd_pct'] = 100 * mdd / START_BAL
    if len(dr) > 2:
        mm = sum(dr) / len(dr); sd = math.sqrt(sum((x - mm) ** 2 for x in dr) / (len(dr) - 1))
        out['sharpe_daily'] = mm / sd * math.sqrt(252) if sd > 0 else 0.0
    return out
