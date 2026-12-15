"""Per-month data quality + per-day clock convention audit (unsigned spread/activity statistics only; no returns).

Clock marker: the daily rollover spread spike at 17:00 New York.  For each weekday we take the stamp hour (14..20) with the
largest mean spread (minute-sampled last quote) and compare it with each convention's expectation:
  FIXED_EST     : 17 in US winter, 16 in US summer
  NY_LOCAL      : 17 all year
  EU_DST_SHIFT  : stamps = UTC-4 during EU summer else UTC-5  -> 16 only in US-summer/EU-winter mismatch weeks, else 17
Usage: python -I quality_clock.py PAIR YYYYMM [...]   (writes outputs/quality/<pair>_<ym>.json)
"""
import json, sys, zipfile, hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NY = ZoneInfo('America/New_York'); LON = ZoneInfo('Europe/London')
PIP = 0.0001

def load(pair, ym):
    p = ROOT / 'raw' / 'histdata' / pair / f'{pair}_{ym}_T.zip'
    with zipfile.ZipFile(p) as z:
        n = [x for x in z.namelist() if x.lower().endswith('.csv')][0]
        d = pd.read_csv(z.open(n), header=None, names=['ts', 'bid', 'ask', 'vol'], dtype={'ts': str})
    d['t'] = pd.to_datetime(d.ts, format='%Y%m%d %H%M%S%f')
    return d, hashlib.sha256(p.read_bytes()).hexdigest()

def expected(day):
    noon = datetime(day.year, day.month, day.day, 12)
    us = bool(NY.localize(noon).dst()) if hasattr(NY, 'localize') else bool(noon.replace(tzinfo=NY).dst())
    eu = bool(noon.replace(tzinfo=LON).dst())
    return {'FIXED_EST': 16 if us else 17, 'NY_LOCAL': 17, 'EU_DST_SHIFT': 16 if (us and not eu) else 17}, us, eu

def audit(pair, ym):
    d, sha = load(pair, ym)
    d['sp'] = (d.ask - d.bid) / PIP
    q = dict(pair=pair, month=ym, sha256=sha, rows=len(d), first=str(d.t.min()), last=str(d.t.max()),
             non_monotonic=int((d.t.diff() < pd.Timedelta(0)).sum()), duplicate_stamps=int(d.t.duplicated().sum()),
             ask_le_bid=int((d.ask <= d.bid).sum()), negative_or_zero_price=int(((d.bid <= 0) | (d.ask <= 0)).sum()),
             spread_pips=dict(zip(['p1', 'p50', 'p90', 'p99', 'max'], [round(float(x), 2) for x in np.percentile(d.sp, [1, 50, 90, 99, 100])])),
             share_spread_constant_mode=round(float((d.sp.round(1) == d.sp.round(1).mode()[0]).mean()), 3),
             abnormal_spread_gt20pips=int((d.sp > 20).sum()), volume_all_zero=bool((d.vol == 0).all()))
    wk = d[d.t.dt.dayofweek < 5]
    per_day = wk.groupby(wk.t.dt.date).size()
    q['ticks_per_weekday'] = dict(min=int(per_day.min()), median=int(per_day.median()), max=int(per_day.max()), days=int(len(per_day)))
    # gaps > 5 min inside the most liquid stamp hours 02:00-11:00 (covers London + NY morning under any convention)
    liq = wk[(wk.t.dt.hour >= 2) & (wk.t.dt.hour < 11)]
    gaps = liq.t.diff().dt.total_seconds()
    q['gaps_gt_5min_in_liquid_hours'] = int(((gaps > 300) & (gaps < 6 * 3600)).sum())
    # minute-sampled last quote spread -> per day, stamp hour of max mean spread within 14..20
    m = wk.set_index('t').sp.resample('1min').last().dropna()
    dfm = m.to_frame('sp'); dfm['day'] = dfm.index.date; dfm['h'] = dfm.index.hour
    rows = []
    for day, g in dfm[(dfm.h >= 14) & (dfm.h <= 20)].groupby('day'):
        hm = g.groupby('h').sp.mean()
        if len(hm) < 5: continue
        e, us, eu = expected(day)
        peak = int(hm.idxmax()); ratio = float(hm.max() / max(hm.median(), 1e-9))
        rows.append(dict(day=str(day), us_dst=us, eu_dst=eu, peak_hour=peak, peak_ratio=round(ratio, 2), **{f'match_{k}': peak == v for k, v in e.items()}))
    c = pd.DataFrame(rows)
    informative = c[c.peak_ratio >= 1.5]
    q['clock_days'] = len(c); q['clock_informative_days(peak>=1.5x median)'] = len(informative)
    q['clock_match_share'] = {k: round(float(informative[f'match_{k}'].mean()), 3) if len(informative) else None for k in ('FIXED_EST', 'NY_LOCAL', 'EU_DST_SHIFT')}
    q['clock_by_regime'] = {f'us{int(a)}_eu{int(b)}': {k: round(float(g[f'match_{k}'].mean()), 2) for k in ('FIXED_EST', 'NY_LOCAL', 'EU_DST_SHIFT')} | {'days': len(g)}
                            for (a, b), g in informative.groupby(['us_dst', 'eu_dst'])}
    out = ROOT / 'outputs' / 'quality'; out.mkdir(parents=True, exist_ok=True)
    (out / f'{pair}_{ym}.json').write_text(json.dumps(q, indent=1, default=str)); c.to_csv(out / f'{pair}_{ym}_clock_days.csv', index=False)
    return q

if __name__ == '__main__':
    a = sys.argv[1:]
    for i in range(0, len(a), 2):
        q = audit(a[i], int(a[i + 1]))
        print(json.dumps({k: q[k] for k in ('pair', 'month', 'rows', 'ticks_per_weekday', 'spread_pips', 'share_spread_constant_mode', 'abnormal_spread_gt20pips',
                                             'gaps_gt_5min_in_liquid_hours', 'duplicate_stamps', 'ask_le_bid', 'clock_informative_days(peak>=1.5x median)', 'clock_match_share', 'clock_by_regime')}, default=str))
