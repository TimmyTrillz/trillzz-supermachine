"""Independent verification of the X3 ledger (does NOT import the Opus engine or strategy code).

Re-derives from the V18 bars: previous-day ATR (Opus definition: broker-date days, full day = >=40 bars, TR with the
previous day's close, mean of the 20 most recent full days before the signal day), stop = target = max(1, round(0.75 ATR)),
SELL at 01:00 open, stop-first / gap-aware path, clock deadline D = entry + 32 slots (= 09:00 same day), exit at the close of
the bar ending at D (else open of first bar >= D).  Compares every ZERO-cost trade, checks spec invariants, reconciles totals.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]; PIP = 1e-4
out = {}

def bars(sym):
    d = pd.read_csv(ROOT / 'data' / 'bars' / f'{sym}_M15_BID_2010_2017.csv.gz', parse_dates=['broker_time']).set_index('broker_time')
    return d

def atr_by_day(b):
    g = b.groupby(b.index.normalize())
    day = pd.DataFrame({'h': g.high_bid.max(), 'l': g.low_bid.min(), 'c': g.close_bid.last(), 'n': g.size()})
    prev_c = day.c.shift(1)
    tr = np.maximum(day.h, prev_c.fillna(day.h)) - np.minimum(day.l, prev_c.fillna(day.l))
    tr = tr.where(prev_c.notna(), day.h - day.l) / PIP
    full = day.n >= 40
    vals, hist = [], []
    for d, t, f in zip(day.index, tr, full):
        vals.append(np.mean(hist[-20:]) if len(hist) >= 20 else np.nan)
        if f: hist.append(t)
    return pd.Series(vals, index=day.index)

def sim(b, entry_t, stop_p, tgt_p):
    seg = b.loc[entry_t: entry_t + pd.Timedelta(hours=8)]
    D = entry_t + pd.Timedelta(hours=8)
    e = float(b.at[entry_t, 'open_bid']); stop = e + stop_p * PIP; tgt = e - tgt_p * PIP
    for t, r in seg.iterrows():
        if t >= D: break
        if t > entry_t and r.open_bid >= stop: return r.open_bid, 'STOP_GAP'
        if t > entry_t and r.open_bid <= tgt: return r.open_bid, 'TARGET_GAP'
        hs, ht = r.high_bid >= stop, r.low_bid <= tgt
        if hs: return stop, 'STOP'
        if ht: return tgt, 'TARGET'
    last = D - pd.Timedelta(minutes=15)
    if last in b.index: return float(b.at[last, 'close_bid']), 'TIME'
    nxt = b.index[b.index >= D]
    return float(b.at[nxt[0], 'open_bid']), 'TIME_LATE'

led = {k: pd.read_csv(ROOT / 'x3' / f'X3_trades_{k}.csv', parse_dates=['entry_time', 'exit_deadline']) for k in ('ZERO', 'BASE_C07', 'BASE_C14', 'STRESS_C14')}
z = led['ZERO']; res = []
B = {s: bars(s) for s in ('AUDUSD', 'NZDUSD')}; A = {s: atr_by_day(B[s]) for s in B}
for r in z.itertuples():
    b = B[r.symbol]; et = r.entry_time
    atr = A[r.symbol].get(et.normalize(), np.nan)
    exp_stop = max(1, int(round(0.75 * atr))) if not np.isnan(atr) else None
    px, why = sim(b, et, r.stop_pips, r.target_pips)
    res.append(dict(symbol=r.symbol, entry_time=et, spec_side=r.side == 'SELL', spec_entry_0100=(et.hour, et.minute) == (1, 0),
                    spec_signal_bar_0045=(et - pd.Timedelta(minutes=15)) in b.index, spec_hold32=r.max_hold == 32,
                    spec_deadline_0900=r.exit_deadline == et + pd.Timedelta(hours=8), stop_eq_target=r.stop_pips == r.target_pips,
                    stop_matches_independent_atr=exp_stop == r.stop_pips, entry_matches_open=abs(r.entry - b.at[et, 'open_bid']) < 1e-9,
                    exit_matches_independent=abs(r.exit - px) < 1e-9, pnl_pips_ledger=r.pnl_pips, pnl_pips_indep=(r.entry - px) / PIP))
v = pd.DataFrame(res)
chk = [c for c in v.columns if c.startswith('spec_') or c.endswith('_matches_open') or c.startswith('stop_') or c.startswith('exit_')]
out['trades'] = len(v)
out['invariant_pass_counts'] = {c: int(v[c].sum()) for c in chk}
out['pnl_pips_max_abs_diff'] = float((v.pnl_pips_ledger - v.pnl_pips_indep).abs().max())
mis = v[~(v.exit_matches_independent & v.stop_matches_independent_atr)]
out['mismatches'] = mis.head(20).astype(str).to_dict(orient='records'); out['mismatch_count'] = len(mis)
# eligible-day completeness: weekdays with a 00:45 bar and warm ATR, 2010-02-01..2017-12-29
elig = 0
for s, b in B.items():
    t045 = b.index[(b.index.hour == 0) & (b.index.minute == 45) & (b.index >= '2010-02-01') & (b.index.dayofweek < 5)]
    elig += sum(1 for t in t045 if not np.isnan(A[s].get(t.normalize(), np.nan)))
out['eligible_signal_bars'] = elig
out['totals'] = {k: dict(trades=len(d), total_usd=round(float(d.pnl_usd.sum()), 2), mean_pips=round(float(d.pnl_pips.mean()), 4)) for k, d in led.items()}
claimed = {'ZERO': -486.83, 'BASE_C07': -1388.58, 'BASE_C14': -1674.88, 'STRESS_C14': -2143.49}
out['claims_confirmed'] = {k: abs(out['totals'][k]['total_usd'] - c) < 0.01 for k, c in claimed.items()}
out['gross_expectancy_pips_confirmed'] = abs(out['totals']['ZERO']['mean_pips'] + 1.19) < 0.005
out['same_trade_set_all_costs'] = all(len(d) == len(z) and (d.entry_time.values == z.entry_time.values).all() for d in led.values())
(ROOT / 'closure' / 'ledger_verification.json').write_text(json.dumps(out, indent=1, default=str))
v.to_csv(ROOT / 'closure' / 'ledger_verification_per_trade.csv', index=False)
print(json.dumps({k: out[k] for k in out if k != 'mismatches'}, indent=1, default=str)); print(out['mismatches'][:5])
