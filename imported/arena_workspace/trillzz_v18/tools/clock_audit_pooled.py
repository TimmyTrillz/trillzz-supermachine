"""Pooled clock audit per pair-year (tick ACTIVITY only, no prices used).

US 08:30 ET data releases create a tick surge.  Pool, per pair-year and regime, the ticks stamped in minutes
07:30-07:34 vs 08:30-08:34:
  US summer & EU summer : NY_LOCAL / EU_DST_SHIFT -> 08:30 busier ; FIXED_EST -> 07:30 busier
  US summer & EU winter (mismatch weeks): NY_LOCAL -> 08:30 busier ; EU_DST_SHIFT and FIXED_EST -> 07:30 busier
  US winter : all conventions -> 08:30 busier (control)
Also: every weekend boundary check (DST changes occur Sunday ~02:00 NY while FX is closed) and tz-localize NaT count.
"""
import json, zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NY, LON = ZoneInfo('America/New_York'), ZoneInfo('Europe/London')
man = [json.loads(l) for l in (ROOT / 'raw' / 'HISTDATA_V18_MANIFEST.jsonl').read_text().splitlines()]

def regime(day):
    noon = datetime(day.year, day.month, day.day, 12)
    us, eu = bool(noon.replace(tzinfo=NY).dst()), bool(noon.replace(tzinfo=LON).dst())
    return 'US_summer_EU_summer' if us and eu else 'MISMATCH_US_summer_EU_winter' if us else 'MISMATCH_US_winter_EU_summer' if eu else 'winter'

acc = {}; nat = {}
for r in man:
    with zipfile.ZipFile(ROOT / r['local_path']) as z:
        n = [x for x in z.namelist() if x.lower().endswith('.csv')][0]
        t = pd.to_datetime(pd.read_csv(z.open(n), header=None, usecols=[0], dtype=str)[0], format='%Y%m%d %H%M%S%f')
    loc = t.dt.tz_localize(NY, ambiguous='NaT', nonexistent='NaT')
    nat[f"{r['pair']}|{r['month']}"] = int(loc.isna().sum())
    m = t.dt.hour * 60 + t.dt.minute; wk = t.dt.dayofweek < 5
    for lab, lo in (('0730', 7 * 60 + 30), ('0830', 8 * 60 + 30)):
        sel = t[wk & (m >= lo) & (m < lo + 5)]
        for day, c in sel.dt.date.value_counts().items():
            k = (r['pair'], day.year, regime(day), lab); acc[k] = acc.get(k, 0) + int(c)
rows = []
for (p, y, reg, lab), c in acc.items():
    rows.append(dict(pair=p, year=y, regime=reg, window=lab, ticks=c))
df = pd.DataFrame(rows).pivot_table(index=['pair', 'year', 'regime'], columns='window', values='ticks', fill_value=0).reset_index()
df['ratio_0830_to_0730'] = (df['0830'] / df['0730'].clip(lower=1)).round(2)
def verdict(g):
    s = g.set_index('regime').ratio_0830_to_0730
    summer = s.get('US_summer_EU_summer'); mism = s.get('MISMATCH_US_summer_EU_winter')
    if summer is None: return 'UNDETERMINED'
    if summer > 1.2 and (mism is None or mism > 1.2): return 'NY_LOCAL' + ('' if mism is not None else ' (no mismatch-week data)')
    if summer > 1.2 and mism is not None and mism < 0.83: return 'EU_DST_SHIFT'
    if summer < 0.83: return 'FIXED_EST'
    return 'UNDETERMINED'
ver = {f'{p}|{y}': verdict(g) for (p, y), g in df.groupby(['pair', 'year'])}
df.to_csv(ROOT / 'outputs' / 'clock_pooled_activity.csv', index=False)
(ROOT / 'outputs' / 'clock_pooled_verdict.json').write_text(json.dumps(dict(verdict=ver, tz_localize_NaT_ticks=nat, total_NaT=sum(nat.values())), indent=1))
print(df.to_string(index=False)); print(ver); print('NaT ticks total', sum(nat.values()))
