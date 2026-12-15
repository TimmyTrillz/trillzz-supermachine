"""Guarded coverage scan of the R01 MT5 export. Reads ONLY the timestamp field, line by line, and STOPS at the
first timestamp after 2024-12-31 (that single line's prices are never parsed or printed). No price is output."""
import csv, json, hashlib
from pathlib import Path
from datetime import datetime
U = Path(__file__).resolve().parents[2] / 'uploads'; LIMIT = datetime(2024, 12, 31, 23, 59, 59); out = {}
for sym in ('AUDUSD', 'EURUSD', 'GBPUSD', 'NZDUSD'):
    parts = sorted(U.glob(f'R01_MARKET_DATA__TRZ_RESEARCH_R01_{sym}_M15_BID*PART_*.csv'))
    expected = int(parts[0].name.split('_OF_')[1][:3]) if parts else 0
    rec = dict(parts_present=[p.name.split('PART_')[1][:3] for p in parts], parts_expected=expected, first=None, last_pre2025=None,
               rows_pre2025=0, reached_post2024=False, stopped_in_part=None, header=None, part_sha256={})
    for p in parts:
        rec['part_sha256'][p.name.split('PART_')[1][:3]] = hashlib.sha256(p.read_bytes()).hexdigest()
    for p in parts:
        if rec['reached_post2024']: break
        with open(p, encoding='utf-8-sig') as f:
            for i, line in enumerate(f):
                ts = line.split(',', 1)[0].strip()
                try: t = datetime.strptime(ts, '%Y.%m.%d %H:%M:%S')
                except ValueError:
                    try: t = datetime.strptime(ts, '%Y-%m-%d %H:%M:%S')
                    except ValueError:
                        if rec['header'] is None: rec['header'] = line.strip()[:200]
                        continue
                if t > LIMIT: rec['reached_post2024'] = True; rec['stopped_in_part'] = p.name.split('PART_')[1][:3]; break
                rec['first'] = rec['first'] or str(t); rec['last_pre2025'] = str(t); rec['rows_pre2025'] += 1
    rec['complete_parts'] = len(parts) == expected
    out[sym] = rec
Path(__file__).with_name('r01_coverage.json').write_text(json.dumps(out, indent=1))
for s, r in out.items(): print(s, r['first'], '->', r['last_pre2025'], 'rows', r['rows_pre2025'], 'post2024:', r['reached_post2024'], 'parts', len(r['parts_present']), '/', r['parts_expected'], 'header', r['header'])
