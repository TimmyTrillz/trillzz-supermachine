"""Extract one UTC date from an actual FXCM weekly AUDUSD tick .csv.gz.

Writes canonical CSV compatible with research.dukascopy_mt5_bridge.
Never fabricates quotes or silently rounds times more precise than a millisecond.
Input week must be independently downloaded and its source URI recorded.
"""
import argparse
import csv
from datetime import date, datetime, timedelta, UTC
from decimal import Decimal, InvalidOperation
import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil

FORMAT = '%Y%m%d %H:%M:%S.%f'
START = date(2019, 1, 1)
END = date(2021, 1, 1)
EXPECTED_COLUMNS = ['DateTime', 'Bid', 'Ask']


def digest(path):
    h = sha256()
    with Path(path).open('rb') as f:
        for piece in iter(lambda: f.read(1024 * 1024), b''):
            h.update(piece)
    return h.hexdigest()


def parse_quote(raw, column, row):
    try:
        value = Decimal(raw)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f'row {row}: invalid {column}') from None
    if not value.is_finite() or value <= 0:
        raise ValueError(f'row {row}: invalid {column}')
    return value


def convert_week(archive, dest, day, *, source_uri):
    archive, dest = Path(archive), Path(dest)
    if not archive.is_file() or archive.suffix != '.gz':
        raise ValueError('real FXCM source .csv.gz required')
    if dest.exists():
        raise FileExistsError('immutable output folder already exists')
    if not START <= day < END:
        raise ValueError('out of authorised 2019-2020 development period')
    if not source_uri.startswith('https://tickdata.fxcorporate.com/AUDUSD/'):
        raise ValueError('original FXCM download URL required')
    week = day.isocalendar()
    if source_uri != f'https://tickdata.fxcorporate.com/AUDUSD/{week.year}/{week.week}.csv.gz':
        raise ValueError('FXCM archive URL does not match the requested ISO week')
    dest.mkdir(parents=True, exist_ok=False)
    outfile = dest / 'dukascopy_schema_AUDUSD.csv'
    total = kept = duplicate_ms = 0
    prior_ms = None
    first_ms = last_ms = None
    try:
        with gzip.open(archive, mode='rt', encoding='utf-8-sig', newline='') as fin, \
             outfile.open('w', newline='', encoding='utf-8') as fout:
            reader = csv.DictReader(fin)
            if reader.fieldnames != EXPECTED_COLUMNS:
                raise ValueError(f'actual FXCM header differs: {reader.fieldnames}')
            writer = csv.writer(fout)
            writer.writerow(['timestamp', 'askPrice', 'bidPrice'])
            for line, row in enumerate(reader, start=2):
                total += 1
                if None in row or any(v is None or not v.strip() for v in row.values()):
                    raise ValueError(f'row {line}: incomplete tick data')
                try:
                    stamp = datetime.strptime(row['DateTime'], FORMAT).replace(tzinfo=UTC)
                except ValueError:
                    raise ValueError(f'row {line}: unknown FXCM DateTime format') from None
                if stamp.date() != day:
                    continue
                if stamp.microsecond % 1000:
                    raise ValueError(f'row {line}: sub-millisecond timestamp; cannot losslessly convert')
                bid = parse_quote(row['Bid'], 'Bid', line)
                ask = parse_quote(row['Ask'], 'Ask', line)
                if ask <= bid:
                    raise ValueError(f'row {line}: crossed FXCM quote')
                ms = int(stamp.timestamp()) * 1000 + stamp.microsecond // 1000
                if prior_ms is not None and ms < prior_ms:
                    raise ValueError(f'row {line}: backward source tick timestamp')
                if prior_ms == ms:
                    duplicate_ms += 1
                prior_ms = ms
                first_ms = ms if first_ms is None else first_ms
                last_ms = ms
                writer.writerow([ms, str(ask), str(bid)])
                kept += 1
        if kept == 0:
            raise ValueError('requested UTC day absent from source archive')
        manifest = dict(status='FXCM_CSV_NORMALISED_NOT_MT5_IMPORTED',
                        provider='FXCM', symbol='AUDUSD', utc_day=day.isoformat(),
                        source_uri=source_uri, source_sha256=digest(archive),
                        normalized_sha256=digest(outfile), records_scanned=total,
                        selected_day_rows=kept, duplicate_millisecond_timestamps=duplicate_ms,
                        first_utc_ms=first_ms, last_utc_ms=last_ms,
                        original_source_retained_unchanged=True,
                        broker_equivalence=False, native_tick_parity_verified=False)
        (dest / 'manifest.json').write_text(json.dumps(manifest, sort_keys=True, indent=2) + '\n', encoding='utf-8')
        return manifest
    except Exception:
        shutil.rmtree(dest)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--week-gz', type=Path, required=True)
    parser.add_argument('--day', type=date.fromisoformat, required=True)
    parser.add_argument('--source-uri', required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    print(json.dumps(convert_week(a.week_gz, a.out, a.day, source_uri=a.source_uri), indent=2))


if __name__ == '__main__':
    main()
