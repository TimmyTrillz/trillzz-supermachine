"""V18 full-data pass: per-month quality inventory, per-year clock audit, and M15 bid bars on the broker clock.

Clock audit (unsigned statistics only):
  A. spread marker (floating-spread months): stamp hour 14..20 with the largest minute-sampled mean spread per weekday
     (17:00 New York rollover) -> matches per convention as in quality_clock.py;
  B. activity marker (all months): stamp minute 06:00..10:59 with the most ticks per weekday; US 08:30 ET releases
     put the mode at 08:30 under NY_LOCAL all year, at 07:30 under FIXED_EST during US summer.
Bars: stamps -> UTC with the convention chosen per year -> broker clock Europe/Athens (EU-DST UTC+2/+3, the project
convention) -> M15 bid OHLC + tick count; spread_points = 0 (costs come from the cost model).
Outputs: outputs/inventory.csv, outputs/clock_by_year.json, data/bars/<PAIR>_M15_BID_2010_2017.csv.gz
"""
import json, zipfile, hashlib, sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MAN = {(r['pair'], r['month']): r for r in (json.loads(l) for l in (ROOT / 'raw' / 'HISTDATA_V18_MANIFEST.jsonl').read_text().splitlines())}
PIP = 0.0001
NY, LON = ZoneInfo('America/New_York'), ZoneInfo('Europe/London')

def ticks(pair, ym):
    p = ROOT / 'raw' / 'histdata' / pair / f'{pair}_{ym}_T.zip'
    b = p.read_bytes(); sha = hashlib.sha256(b).hexdigest()
    if sha != MAN[(pair, ym)]['sha256']: raise RuntimeError(f'hash mismatch {pair} {ym}')
    with zipfile.ZipFile(p) as z:
        n = [x for x in z.namelist() if x.lower().endswith('.csv')][0]
        d = pd.read_csv(z.open(n), header=None, names=['ts', 'bid', 'ask', 'vol'], dtype={'ts': str})
    d['t'] = pd.to_datetime(d.ts, format='%Y%m%d %H%M%S%f')
    return d.drop(columns=['ts', 'vol']), sha, len(b)

def us_eu(day):
    noon = datetime(day.year, day.month, day.day, 12)
    return bool(noon.replace(tzinfo=NY).dst()), bool(noon.replace(tzinfo=LON).dst())

def month_pass(pair, ym):
    d, sha, nbytes = ticks(pair, ym)
    sp = (d.ask - d.bid) / PIP
    wk = d[d.t.dt.dayofweek < 5]; perday = wk.groupby(wk.t.dt.date).size()
    const_share = float((sp.round(1) == sp.round(1).mode()[0]).mean())
    liq = wk[(wk.t.dt.hour >= 2) & (wk.t.dt.hour < 11)]; gaps = liq.t.diff().dt.total_seconds()
    inv = dict(pair=pair, month=ym, sha256=sha, bytes=nbytes, rows=len(d), first=str(d.t.min()), last=str(d.t.max()),
               weekdays=int(len(perday)), ticks_per_weekday_median=int(perday.median()), ticks_per_weekday_min=int(perday.min()),
               non_monotonic=int((d.t.diff() < pd.Timedelta(0)).sum()), duplicate_stamps=int(d.t.duplicated().sum()),
               ask_le_bid=int((d.ask <= d.bid).sum()), spread_median_pips=round(float(sp.median()), 2), spread_p99_pips=round(float(sp.quantile(.99)), 2),
               spread_max_pips=round(float(sp.max()), 2), spread_constant_share=round(const_share, 3), spread_floating=const_share < 0.6,
               abnormal_spread_gt20pips=int((sp > 20).sum()), gaps_gt_5min_liquid_hours=int(((gaps > 300) & (gaps < 6 * 3600)).sum()))
    # clock markers
    rows = []
    m = wk.assign(sp=sp).set_index('t').sp.resample('1min').last().dropna()
    cnt = wk.set_index('t').bid.resample('1min').count()
    for day in sorted(set(wk.t.dt.date)):
        us, eu = us_eu(day); r = dict(day=str(day), us_dst=us, eu_dst=eu)
        if inv['spread_floating']:
            g = m[(m.index.date == day) & (m.index.hour >= 14) & (m.index.hour <= 20)]
            hm = g.groupby(g.index.hour).mean()
            if len(hm) >= 5 and hm.max() >= 1.5 * hm.median(): r['spread_peak_hour'] = int(hm.idxmax())
        c = cnt[(cnt.index.date == day) & (cnt.index.hour >= 6) & (cnt.index.hour < 11)]
        if len(c) and c.max() >= 3 * max(c.median(), 1): r['activity_peak'] = c.idxmax().strftime('%H:%M')
        rows.append(r)
    return inv, d, rows

def to_broker(d, conv):
    t = d.t
    if conv == 'NY_LOCAL':
        loc = t.dt.tz_localize(NY, ambiguous='NaT', nonexistent='NaT')
    elif conv == 'FIXED_EST':
        loc = t.dt.tz_localize('Etc/GMT+5')
    else:
        raise ValueError(conv)
    d = d.assign(bt=loc.dt.tz_convert('Europe/Athens').dt.tz_localize(None)).dropna(subset=['bt'])
    return d

def bars(d):
    g = d.set_index('bt').bid.resample('15min')
    b = pd.DataFrame({'open_bid': g.first(), 'high_bid': g.max(), 'low_bid': g.min(), 'close_bid': g.last(), 'tick_volume': g.count()}).dropna()
    b = b[b.tick_volume > 0]
    return b

def main():
    months = sorted(MAN)
    if '--bars-only' in sys.argv:
        return bars_pass(months, pd.read_csv(ROOT / 'outputs' / 'inventory.csv'),
                         {k: {'chosen': v.split(' ')[0]} for k, v in json.loads((ROOT / 'outputs' / 'clock_pooled_verdict.json').read_text())['verdict'].items()})
    inv_rows, clock_rows, kept = [], [], {}
    for pair, ym in months:
        inv, d, rows = month_pass(pair, ym)
        inv_rows.append(inv); clock_rows += [dict(r, pair=pair, month=ym) for r in rows]
        del d
        print(pair, ym, inv['rows'], 'floating' if inv['spread_floating'] else 'FIXED-SPREAD', flush=True)
    inv = pd.DataFrame(inv_rows); inv.to_csv(ROOT / 'outputs' / 'inventory.csv', index=False)
    cl = pd.DataFrame(clock_rows); cl['year'] = cl.month // 100
    exp = {'FIXED_EST': lambda r: 16 if r.us_dst else 17, 'NY_LOCAL': lambda r: 17, 'EU_DST_SHIFT': lambda r: 16 if (r.us_dst and not r.eu_dst) else 17}
    expa = {'FIXED_EST': lambda r: '07:30' if r.us_dst else '08:30', 'NY_LOCAL': lambda r: '08:30', 'EU_DST_SHIFT': lambda r: '07:30' if (r.us_dst and not r.eu_dst) else '08:30'}
    clock = {}
    for (pair, y), g in cl.groupby(['pair', 'year']):
        res = {}
        s = g.dropna(subset=['spread_peak_hour']) if 'spread_peak_hour' in g else g.iloc[0:0]
        a = g[g.get('activity_peak').isin(['07:30', '08:30'])] if 'activity_peak' in g else g.iloc[0:0]
        summer_s = s[s.us_dst]; summer_a = a[a.us_dst]
        for k in exp:
            res[k] = dict(spread_summer_match=round(float((summer_s.spread_peak_hour == summer_s.apply(exp[k], axis=1)).mean()), 3) if len(summer_s) else None,
                          activity_summer_match=round(float((summer_a.activity_peak == summer_a.apply(expa[k], axis=1)).mean()), 3) if len(summer_a) else None)
        mism = s[s.us_dst & ~s.eu_dst]
        res['mismatch_week_spread_days'] = int(len(mism)); res['summer_spread_days'] = int(len(summer_s)); res['summer_activity_days'] = int(len(summer_a))
        score = {k: np.nanmean([v for v in (res[k]['spread_summer_match'], res[k]['activity_summer_match']) if v is not None] or [np.nan]) for k in exp}
        res['chosen'] = max(score, key=lambda k: -1 if np.isnan(score[k]) else score[k]); res['score'] = {k: round(float(v), 3) for k, v in score.items()}
        clock[f'{pair}|{y}'] = res
    (ROOT / 'outputs' / 'clock_by_year.json').write_text(json.dumps(clock, indent=1))
    return bars_pass(months, inv, clock)

def bars_pass(months, inv, clock):
    outb = ROOT / 'data' / 'bars'; outb.mkdir(parents=True, exist_ok=True); spread_rows = []
    for pair in ('AUDUSD', 'NZDUSD'):
        parts = []
        for (p, ym) in months:
            if p != pair: continue
            conv = clock[f'{pair}|{ym // 100}']['chosen']
            if conv == 'EU_DST_SHIFT': raise SystemExit('EU_DST_SHIFT convention found; extend to_broker before building bars')
            d, _, _ = ticks(pair, ym)
            db = to_broker(d, conv)
            parts.append(bars(db))                            # NY-midnight file boundaries fall on quarter hours: no straddling bucket
            if inv.set_index(['pair', 'month']).loc[(pair, ym), 'spread_floating']:
                db = db.assign(sp=(db.ask - db.bid) / PIP, h=db.bt.dt.hour)
                hs = db.groupby('h').sp.median()
                spread_rows.append(dict(pair=pair, month=ym, **{f'h{h:02d}': round(float(v), 2) for h, v in hs.items()}))
            del d, db
        b = pd.concat(parts).sort_index()
        b = b[~b.index.duplicated(keep='first')]
        assert b.index.max() < pd.Timestamp('2018-01-01 12:00'), 'reserved data leak'
        b.index.name = 'broker_time'; b.to_csv(outb / f'{pair}_M15_BID_2010_2017.csv.gz', compression='gzip')
        print(pair, 'bars', len(b), b.index.min(), b.index.max())
    pd.DataFrame(spread_rows).to_csv(ROOT / 'outputs' / 'observed_spread_by_broker_hour_floating_months.csv', index=False)

if __name__ == '__main__':
    main()
