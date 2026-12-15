"""Per-day clock audit using tick ACTIVITY only (no prices): which stamp minute carries the Tokyo-fix surge?"""
import sys, json
from datetime import date, datetime, timedelta
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'tools'))
import x1lib as X
from stage0_metrics import load, MONTHS
days = X.fixing_days(date(2010, 1, 1), date(2017, 12, 31)); out = {}
for ym in MONTHS:
    d = load(ym); t = d.stamp.dt.floor('min').value_counts()
    rows = []
    for day in days:
        if (day.year, day.month) != divmod(ym, 100): continue
        fe = pd.Timestamp(X.utc_to_stamp(X.fix_utc(day), 'FIXED_EST')); ny = pd.Timestamp(X.utc_to_stamp(X.fix_utc(day), 'NY_LOCAL'))
        base = t[(t.index >= fe - pd.Timedelta(hours=2)) & (t.index < fe + pd.Timedelta(hours=2))].median()
        rows.append(dict(day=str(day), us_dst=bool(X.NY.dst(datetime(day.year, day.month, day.day))), fixed=t.get(fe, 0) / base, ny=t.get(ny, 0) / base))
    r = pd.DataFrame(rows); s = r[r.us_dst]
    out[ym] = dict(days=len(r), us_dst_days=len(s), median_ratio_at_fixed_1955=round(float(r.fixed.median()), 2), median_ratio_at_ny_local=round(float(r.ny.median()), 2),
                   summer_days_ny_minute_busier=int((s.ny > s.fixed).sum()) if len(s) else None)
    print(ym, out[ym])
Path(ROOT / 'outputs' / 'clock_audit.json').write_text(json.dumps(out, indent=1))
