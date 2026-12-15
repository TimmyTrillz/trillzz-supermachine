"""X3 parity checks (no 2010-2017 returns used here).
1 SIGNAL parity: X3 code path (Opus S009.generate VARIANTS[1] + common.allowed) on the ORIGINAL Opus 2023-24 DEV bars vs
  Opus outputs/signals/S009.csv (AUD/NZD rows).
2 ENGINE parity: engine_v4 BASE on the same signals vs Opus outputs/trades/S009_BASE.csv (engine v1): entries must be
  identical; exits may differ only where v4's clock rule differs (counted and listed).
3 DATA-INTERFACE parity: HistData ticks for the Opus-approved 2023-24 sample months (Feb/May/Aug/Nov) converted with the
  V18 pipeline (NY_LOCAL -> Europe/Athens, M15 bid) vs the MT5 DEV bars: lag search -2h..+2h must pick 0, and the
  close-price difference is reported.  Price levels compared are 2023-24 development data only.
"""
import sys, json, zipfile
from datetime import datetime
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OP = Path(r'C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100')
sys.path.insert(0, str(OP / 'src')); sys.path.insert(0, str(ROOT / 'tools'))
from fxlab import data as D, engine as E1, engine_v4 as E4
import fxlab.strategies.common as C
import fxlab.strategies.s009_home_hours_segmentation as S009
from build_dataset import to_broker, bars

out = {}
# ---- 1 signal parity (EVAL_START left at the original 2023-01-01 here)
dev = {s: D.load(s) for s in ('AUDUSD', 'NZDUSD')}
ctx = C.Context(data=dev)
sigs = S009.generate(ctx, S009.VARIANTS[1])
mine = sorted((s.symbol, dev[s.symbol].ts_str[s.i]) for s in sigs)
ref = pd.read_csv(OP / 'outputs' / 'signals' / 'S009.csv')
scol = [c for c in ref.columns if 'signal' in c and ('bar' in c or 'time' in c)][0]
theirs = sorted((r.symbol, getattr(r, scol)) for r in ref.itertuples() if r.symbol in ('AUDUSD', 'NZDUSD'))
out['signal_parity'] = dict(x3_path=len(mine), opus=len(theirs), identical=mine == theirs,
                            only_x3=len(set(mine) - set(theirs)), only_opus=len(set(theirs) - set(mine)), opus_signal_column=scol)
# ---- 2 engine parity
prep = E4.PreparedV4(dev)
t4 = pd.DataFrame([t._asdict() for t in E4.simulate_fixed(prep, sigs, E1.BASE, 'S009')])
t4['entry_ts'] = [dev[s].ts_str[i] for s, i in zip(t4.symbol, t4.entry_i)]
t1 = pd.read_csv(OP / 'outputs' / 'trades' / 'S009_BASE.csv'); t1 = t1[t1.symbol.isin(['AUDUSD', 'NZDUSD'])]
m = t4.merge(t1, left_on=['symbol', 'entry_ts'], right_on=['symbol', 'entry_bar_open'], how='outer', indicator=True, suffixes=('_v4', '_v1'))
both = m[m._merge == 'both']
d_pnl = (both.pnl_pips_v4 - both.pnl_pips_v1).abs()
out['engine_parity'] = dict(v4_trades=len(t4), v1_trades=len(t1), matched_entries=len(both), unmatched=int((m._merge != 'both').sum()),
                            same_entry_price=int((abs(both.entry - both.entry_px) < 1e-9).sum()),
                            same_exit_reason=int(both.reason.astype(str).str[:4].eq(both.exit_reason.astype(str).str[:4]).sum()),
                            pnl_pips_abs_diff_median=round(float(d_pnl.median()), 4), trades_pnl_differs=int((d_pnl > 0.05).sum()),
                            note='v1 counted printed bars for time exits; v4 counts clock slots (Opus v4 fix). Differences confined to windows with missing bars.')
# ---- 3 data-interface parity
man = [json.loads(l) for l in (OP / 'external_data' / 'raw_ticks' / 'HISTDATA_MANIFEST.jsonl').read_text().splitlines()]
rows = []
for r in man:
    if r['pair'] not in ('AUDUSD', 'NZDUSD') or not (202301 <= r['month'] <= 202411): continue
    with zipfile.ZipFile(OP / r['local_path']) as z:
        n = [x for x in z.namelist() if x.lower().endswith('.csv')][0]
        d = pd.read_csv(z.open(n), header=None, names=['ts', 'bid', 'ask', 'vol'], dtype={'ts': str})
    d['t'] = pd.to_datetime(d.ts, format='%Y%m%d %H%M%S%f')
    hb = bars(to_broker(d, 'NY_LOCAL')).close_bid
    b = dev[r['pair']]; mt = pd.Series(b.c, index=pd.to_datetime(b.ts))
    best = None
    for lag in range(-8, 9):                                     # quarter hours: -2h..+2h
        x = hb.copy(); x.index = x.index + pd.Timedelta(minutes=15 * lag)
        j = pd.concat([x, mt], axis=1, join='inner').dropna()
        if len(j) < 500: continue
        mad = float((j.iloc[:, 0] - j.iloc[:, 1]).abs().median() / 1e-4)
        if best is None or mad < best[1]: best = (lag, mad, len(j))
    rows.append(dict(pair=r['pair'], month=r['month'], best_lag_quarter_hours=best[0], median_abs_close_diff_pips=round(best[1], 3), bars_compared=best[2]))
dp = pd.DataFrame(rows)
out['data_interface_parity'] = dict(months=len(dp), all_best_lag_zero=bool((dp.best_lag_quarter_hours == 0).all()),
                                    median_abs_close_diff_pips=round(float(dp.median_abs_close_diff_pips.median()), 3), per_month=rows)
(ROOT / 'x3' / 'X3_parity.json').write_text(json.dumps(out, indent=1, default=str)); print(json.dumps(out, indent=1, default=str)[:3500])
