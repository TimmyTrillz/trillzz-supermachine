"""Shared stdlib-only data loader (no pandas/numpy available in this workspace)."""
import csv, os, datetime as dt
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DATA = os.path.join(ROOT, 'DATA')
SYMS = ['AUDUSD', 'NZDUSD', 'EURUSD', 'GBPUSD']
FMT = '%Y.%m.%d %H:%M:%S'
PIP = 0.0001

def load(sym):
    """Returns dict of lists: t(str), dt(datetime), o,h,l,c,v,spr"""
    d = {k: [] for k in ('t', 'dt', 'o', 'h', 'l', 'c', 'v', 'spr')}
    with open(os.path.join(DATA, f'{sym}_M15_BID_DEV_ONLY.csv'), newline='') as f:
        for r in csv.DictReader(f):
            d['t'].append(r['broker_time']); d['dt'].append(dt.datetime.strptime(r['broker_time'], FMT))
            d['o'].append(float(r['open_bid'])); d['h'].append(float(r['high_bid']))
            d['l'].append(float(r['low_bid'])); d['c'].append(float(r['close_bid']))
            d['v'].append(float(r['tick_volume'])); d['spr'].append(float(r['spread_points']))
    return d
