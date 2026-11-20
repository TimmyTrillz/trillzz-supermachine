"""Stage FXCM historical H1 Bid/Ask candles for DEVELOPMENT-ONLY research.

Public provider documentation: https://github.com/fxcm/MarketData/blob/master/CandleData/README.md
Do not commit raw/provider-copyright data; not a FundedNext price, swap, or session feed.
The only permitted development ISO week-years here are 2017-2020. 2014-2016
R21 and all 2021+ observations are blocked, including boundary-week rows.

Usage:
  python -m research.fxcm_h1_intake --symbols USDJPY USDCHF --years 2017 2018 --out PRIVATE_DATA
  python -m research.fxcm_h1_intake --symbols USDJPY --years 2017 --dry-run
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://candledata.fxcorporate.com/H1"
YEARS = frozenset(range(2017, 2021))
SYMBOLS = frozenset({"USDJPY", "USDCHF"})  # Verified as listed in FXCM source; add only with provenance review.
COLUMNS = ("BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose")
MAX_GZIP = 3_000_000
MAX_CSV = 12_000_000


def weeks(year: int):
    if year not in YEARS:
        raise ValueError(f"year {year} outside inspected development partition; holdout CLOSED")
    return range(1, dt.date(year, 12, 28).isocalendar().week + 1)


def source_url(symbol: str, year: int, week: int):
    if symbol not in SYMBOLS or week not in weeks(year):
        raise ValueError("unknown instrument or calendar week; fail closed")
    return f"{BASE}/{symbol}/{year}/{week}.csv.gz"


def parse_time(s: str):
    s = s.strip()
    formats = ("%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M")
    parsed = None
    for f in formats:
        try:
            parsed = dt.datetime.strptime(s, f)
            break
        except ValueError:
            continue
    if parsed is None:
        try:
            parsed = dt.datetime.fromisoformat(s.replace('Z','+00:00'))
        except ValueError as e:
            raise ValueError(f"unrecognized timestamp: {s!r}") from e
    if parsed.utcoffset() not in (None, dt.timedelta(0)):
        raise ValueError("unexpected non-UTC timezone")
    if parsed.minute or parsed.second or parsed.microsecond:
        raise ValueError("bar timestamp not aligned to H1 open")
    # Provider documents UTC without DST. This is NOT an independently verified broker clock.
    return parsed.replace(tzinfo=dt.timezone.utc).isoformat()


def parse_week(blob: bytes, source: str):
    if len(blob) > MAX_GZIP:
        raise ValueError(f"compressed file too large: {source}")
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(blob), mode='rb') as gf:
            raw = gf.read(MAX_CSV + 1)
    except (OSError, EOFError) as e:
        raise ValueError(f"damaged gzip {source}") from e
    if len(raw) > MAX_CSV:
        raise ValueError("decompressed file too large")
    try:
        rows = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
        if not rows.fieldnames or not {'DateTime', *COLUMNS}.issubset(set(rows.fieldnames)):
            raise ValueError(f"wrong FXCM header {rows.fieldnames}")
        result = []
        prev = None
        for n, row in enumerate(rows, 2):
            stamp = parse_time(row['DateTime'])
            if prev is not None and stamp <= prev:
                raise ValueError(f"{source} row {n} non-chronological or duplicate")
            prev = stamp
            prices = {k: float(row[k]) for k in COLUMNS}
            if not all(0 < v < 10_000 and v == v and abs(v) != float('inf') for v in prices.values()):
                raise ValueError(f"{source} row {n} invalid quote")
            for side in ('Bid','Ask'):
                o,h,l,c = (prices[side+s] for s in ('Open','High','Low','Close'))
                if not (l <= min(o,c) <= max(o,c) <= h):
                    raise ValueError(f"{source} row {n} malformed {side} OHLC")
            for side in ('Open','Close'):
                if prices['Bid'+side] >= prices['Ask'+side]:
                    raise ValueError(f"{source} row {n} zero/crossed quote")
            if prices['BidHigh'] > prices['AskHigh'] or prices['BidLow'] > prices['AskLow']:
                raise ValueError(f"{source} row {n} crossed extrema")
            result.append({'utc_open':stamp, **prices})
        if not result:
            raise ValueError(f"{source} empty weekly file")
        return result
    except (UnicodeDecodeError, TypeError, KeyError, OverflowError) as e:
        raise ValueError(f"{source} unreadable CSV") from e


def fetch(url: str):
    try:
        with urlopen(Request(url, headers={'User-Agent':'TrillzzResearch/1.0 (historical research)'}), timeout=18) as r:
            # Guard before reading into memory.
            b = r.read(MAX_GZIP + 1)
            if len(b) > MAX_GZIP:
                raise ValueError(f"remote file too large: {url}")
            return b
    except HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} on {url}; no missing-file substitution") from e
    except URLError as e:
        raise RuntimeError(f"network blocked/unavailable for {url}: {e.reason}") from e


def stage(symbols, years, output: Path, *, loader=fetch, dry_run=False, max_weeks=None):
    if any(s not in SYMBOLS for s in symbols) or any(y not in YEARS for y in years):
        raise ValueError("dataset outside approved 2017-2020 USDJPY/USDCHF development only")
    if not symbols or not years:
        raise ValueError("at least one instrument and year required")
    entries, accepted, attempted = [], {}, 0
    for s in sorted(set(symbols)):
        for y in sorted(set(years)):
            prev_stamp = None
            accepted_rows = []
            for w in list(weeks(y))[:max_weeks]:
                url = source_url(s,y,w)
                attempted += 1
                if dry_run:
                    entries.append({'source':url, 'status':'planned_only'})
                    continue
                blob = loader(url)
                quote_rows = parse_week(blob, url)
                # Calendar-year filtering only: ISO weeks may contain next-year sealed bars.
                permitted = [v for v in quote_rows if int(v['utc_open'][:4]) == y]
                dropped = len(quote_rows)-len(permitted)
                if dropped:
                    entries.append({'source':url,'status':'boundary_bar_excluded','count':dropped})
                for row in permitted:
                    if prev_stamp and row['utc_open'] <= prev_stamp:
                        raise ValueError(f"duplicate/descending H1 timestamp spanning weeks: {url}")
                    prev_stamp = row['utc_open']
                    accepted_rows.append(row)
                entries.append({'source':url,'sha256_gzip':hashlib.sha256(blob).hexdigest(),
                                'bars':len(permitted),'first':permitted[0]['utc_open'] if permitted else None,
                                'last':permitted[-1]['utc_open'] if permitted else None,
                                'status':'validated_week'} )
            if not dry_run:
                if not accepted_rows:
                    raise ValueError(f"no approved H1 bars for {s}/{y}")
                accepted[(s,y)] = accepted_rows
    if dry_run:
        return {'status':'dry_run_no_data_downloaded','attempted':attempted,'sources':entries}
    # Validate everything prior to writing; no partial datasets on network/QA failure.
    output.mkdir(parents=True,exist_ok=True)
    for (s,y), rows in accepted.items():
        dest = output / f'{s}_H1_{y}.jsonl'
        with dest.open('w',encoding='utf-8') as f:
            for row in rows:
                f.write(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n')
    report = {'status':'indicative_development_only','provider':'FXCM historical H1 candles',
              'provider_timezone_claim':'UTC (not independently broker authenticated)',
              'execution_grade':False,'fee_swap_and_account_terms':'UNVERIFIED',
              'independent_session_calendar':False,'full_years_requested':max_weeks is None,'untouched_years':'2014-2016 R21, all 2021+',
              'attempted':attempted,'sources':entries,
              'outputs':[{'file':f'{s}_H1_{y}.jsonl','bars':len(rows)} for (s,y),rows in sorted(accepted.items())]}
    (output/'fxcm_h1_source_manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--symbols',nargs='+',choices=sorted(SYMBOLS),required=True)
    p.add_argument('--years',nargs='+',type=int,required=True)
    p.add_argument('--out',type=Path,default=Path('PRIVATE_DATA/fxcm'))
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--max-weeks',type=int,help='diagnostic: limit weekly file count')
    a=p.parse_args()
    if a.max_weeks is not None and a.max_weeks<1:
        p.error('max-weeks must be >=1')
    print(json.dumps(stage(a.symbols,a.years,a.out,dry_run=a.dry_run,max_weeks=a.max_weeks),indent=2))

if __name__=='__main__':
    main()
