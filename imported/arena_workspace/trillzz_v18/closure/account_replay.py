"""X3 account-risk replay on the v16 shared-account simulator (read-only import of trillzz_v16/execution).

Policy: APPROVED P0 ($1,000 gross notional incl. the open book, $12.50 nominal stop risk, $50 daily pause, $150 shutdown).
Equity is ONE chronological series from 2010-02-01 to 2017-12-29 (no yearly reset). Floating P&L is marked every M15 bar at
the adverse extreme; gap-through stops fill at the bar open; slippage and per-side commission are applied.
Books: A) AUD leg only (pre-declared P0 leg)   B) both legs, shared cap (AUD submitted first at the same timestamp).
Also an UNGUARDED diagnostic (huge caps) to measure the raw daily-loss distribution, labelled NOT A POLICY.
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]; WS = ROOT.parent
sys.path.insert(0, str(WS / 'trillzz_v16' / 'execution'))
import execspec as E, accountsim as A

SCEN = {'BASE_C14': dict(spread={'AUDUSD': 1.2, 'NZDUSD': 1.6}, slip=0.1, stop_slip=0.3, comm='C14'),
        'STRESS_C14': dict(spread={'AUDUSD': 2.0, 'NZDUSD': 2.6}, slip=0.3, stop_slip=1.0, comm='C14'),
        'BASE_C07': dict(spread={'AUDUSD': 1.2, 'NZDUSD': 1.6}, slip=0.1, stop_slip=0.3, comm='C07')}

def load(sym, spread):
    d = pd.read_csv(ROOT / 'data' / 'bars' / f'{sym}_M15_BID_2010_2017.csv.gz', parse_dates=['broker_time']).set_index('broker_time')
    d = d.rename(columns={'open_bid': 'open', 'high_bid': 'high', 'low_bid': 'low', 'close_bid': 'close'})
    d = d[(d.index >= '2010-02-01')]
    return d.assign(spread_pips=spread)[['open', 'high', 'low', 'close', 'spread_pips']]

def run(book, sc, policy):
    s = SCEN[sc]; led = pd.read_csv(ROOT / 'x3' / 'X3_trades_ZERO.csv', parse_dates=['entry_time', 'exit_deadline'])
    syms = ['AUDUSD'] if book == 'A_AUD_only' else ['AUDUSD', 'NZDUSD']
    led = led[led.symbol.isin(syms)].sort_values(['entry_time', 'symbol'])
    bars = {x: load(x, s['spread'][x]) for x in syms}
    its = [A.Intent(f'{r.symbol}_{r.entry_time:%Y%m%d}', r.symbol, -1, 0.01, r.entry_time, r.exit_deadline, float(r.stop_pips), float(r.target_pips)) for r in led.itertuples()]
    log, curve, ev = A.simulate(bars, its, policy=policy, scenario=s['comm'], slip_pips=s['slip'], stop_slip_pips=s['stop_slip'])
    curve['day'] = pd.to_datetime(curve.time).dt.normalize()
    eq_day = curve.groupby('day').equity_worst.min(); start = curve.groupby('day').equity_worst.first()
    daily_float_loss = (eq_day - start.shift(1).fillna(policy.initial_equity_usd))           # worst intraday equity vs previous day open mark
    cnt = ev.event.value_counts().to_dict()
    yr = curve.groupby(pd.to_datetime(curve.time).dt.year).agg(first_eq=('equity_worst', 'first'), last_eq=('equity_worst', 'last'))
    shut = ev[ev.event == 'shutdown']
    after = int(((ev.event == 'admitted') & (pd.to_datetime(ev.time) > pd.to_datetime(shut.time.iloc[0]))).sum()) if len(shut) else 0
    return dict(book=book, scenario=sc, policy=policy.name, intents=len(its), events=cnt,
                trades_closed=len(log), net_usd=round(float(log.net_usd.sum()), 2) if len(log) else 0.0,
                worst_trade_usd=round(float(log.net_usd.min()), 2) if len(log) else None,
                stop_gap_exits=int((log.exit_reason == 'stop_gap').sum()) if len(log) else 0,
                worst_gap_exit_usd=round(float(log[log.exit_reason == 'stop_gap'].net_usd.min()), 2) if len(log) and (log.exit_reason == 'stop_gap').any() else None,
                worst_intraday_floating_drawdown_from_day_start_usd=round(float(daily_float_loss.min()), 2),
                days_breaching_minus50_worst_case=int((daily_float_loss <= -50).sum()),
                shutdown_time=str(shut.time.iloc[0]) if len(shut) else None, admissions_after_shutdown=after,
                min_equity_worst=round(float(curve.equity_worst.min()), 2), year_boundary_equity=yr.round(2).to_dict(orient='index')), log, curve

def main():
    res = []
    big = E.hypothetical_policy('UNGUARDED_DIAGNOSTIC', daily_loss_pause_usd=1e9, overall_loss_shutdown_usd=1e9)
    for book in ('A_AUD_only', 'B_both_legs_shared_cap'):
        for sc in SCEN:
            r, log, curve = run(book, sc, E.P0); res.append(r)
            log.to_csv(ROOT / 'closure' / f'replay_{book}_{sc}_P0_fills.csv', index=False)
            curve.iloc[::4].to_csv(ROOT / 'closure' / f'replay_{book}_{sc}_P0_equity_hourly.csv', index=False)
    for sc in ('BASE_C14', 'STRESS_C14'):
        r, log, _ = run('A_AUD_only', sc, big); res.append(r)
        log.to_csv(ROOT / 'closure' / f'replay_A_AUD_only_{sc}_UNGUARDED_fills.csv', index=False)
    (ROOT / 'closure' / 'account_replay.json').write_text(json.dumps(res, indent=1, default=str))
    for r in res:
        print({k: r[k] for k in r if k != 'year_boundary_equity'})

if __name__ == '__main__':
    main()
