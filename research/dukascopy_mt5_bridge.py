"""Convert an independently retained Dukascopy CSV into an MT5 custom-symbol tick import.

This is a TEST-ENGINEERING fixture, not broker tick history or evidence of alpha.
Only fully authored 2017-2020 observations are accepted; source is never changed.
"""
import argparse
import csv
from datetime import datetime, UTC
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import shutil

HEADERS = (('timestamp', 'askPrice', 'bidPrice'),
           ('timestamp', 'askPrice', 'bidPrice', 'askVolume', 'bidVolume'))
START = int(datetime(2017, 1, 1, tzinfo=UTC).timestamp() * 1000)
END = int(datetime(2021, 1, 1, tzinfo=UTC).timestamp() * 1000)


def file_sha(path):
    h = sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def clean_price(raw, key, line):
    try:
        p = Decimal(raw)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f'line {line}: invalid {key}') from None
    if not p.is_finite() or p <= 0 or p.as_tuple().exponent < -8:
        raise ValueError(f'line {line}: nonpositive, nonfinite or overprecision {key}')
    return p


def prepare(input_csv, destination):
    """Write MT5 import and separately retained reference in a NEW destination only."""
    input_csv, destination = Path(input_csv), Path(destination)
    if not input_csv.is_file():
        raise ValueError('source file not found')
    if destination.exists():
        raise FileExistsError('output directory exists, refusing to overwrite')
    destination.mkdir(parents=True, exist_ok=False)
    rows, first, last, prev_ms = 0, None, None, None
    try:
        with input_csv.open('r', newline='', encoding='utf-8-sig') as src, \
             (destination / 'mt5_custom_ticks.csv').open('w', newline='', encoding='utf-8') as import_file, \
             (destination / 'independent_reference.csv').open('w', newline='', encoding='utf-8') as reference_file:
            reader = csv.DictReader(src)
            if tuple(reader.fieldnames or ()) not in HEADERS:
                raise ValueError('unexpected Dukascopy tick CSV header')
            mt = csv.writer(import_file)
            rf = csv.writer(reference_file, delimiter=';')
            rf.writerow(['time_ms', 'bid', 'ask', 'bid_update', 'ask_update', 'available'])
            prev_bid = prev_ask = None
            for line, rec in enumerate(reader, 2):
                if None in rec or any(v is None or v == '' for v in rec.values()):
                    raise ValueError(f'line {line}: absent/extra column')
                raw = rec['timestamp']
                if not raw.isdigit():
                    raise ValueError(f'line {line}: malformed millisecond epoch')
                ms = int(raw)
                if ms < START or ms >= END:
                    raise ValueError(f'line {line}: protected/outside development period')
                if prev_ms is not None and ms < prev_ms:
                    raise ValueError(f'line {line}: backward or unsorted tick')
                bid = clean_price(rec['bidPrice'], 'bid', line)
                ask = clean_price(rec['askPrice'], 'ask', line)
                if ask <= bid:
                    raise ValueError(f'line {line}: invalid or crossed spread')
                stamp = datetime.fromtimestamp(ms // 1000, tz=UTC)
                # Official MT5 import layout: Date, Time, Bid, Ask, Last, Volume.
                # Import dialog: CSV separator, skip 0 rows, Shift = 0, no flags.
                mt.writerow([stamp.strftime('%Y.%m.%d'), stamp.strftime('%H:%M:%S') + f'.{ms % 1000:03d}',
                             str(bid), str(ask), '0.00000', '0'])
                # Independent source-side bid/ask change markers. MT5 recalculates flags on import;
                # these are hypotheses to reconcile, not guaranteed imported terminal flags.
                rf.writerow([ms, str(bid), str(ask), int(prev_bid is None or bid != prev_bid),
                             int(prev_ask is None or ask != prev_ask), 1])
                prev_ms, prev_bid, prev_ask = ms, bid, ask
                if first is None:
                    first = ms
                last = ms
                rows += 1
        if not rows:
            raise ValueError('empty tick source')
        result = {
            'status': 'EXTERNAL_TICKS_PREPARED_NOT_BROKER_VERIFIED',
            'origin': 'Dukascopy CSV supplied externally; downloader/version and license must be recorded separately',
            'symbol': 'AUDUSD', 'time_convention': 'UTC; import Shift=0; verify tester clock',
            'input_sha256': file_sha(input_csv),
            'mt5_csv_sha256': file_sha(destination / 'mt5_custom_ticks.csv'),
            'reference_sha256': file_sha(destination / 'independent_reference.csv'),
            'rows': rows, 'first_utc_ms': first, 'last_utc_ms': last,
            'prices_modified': False, 'flags_supplied_to_mt5': False,
            'actual_broker_quotes': False, 'after_cost_alpha_validated': False,
            'source_clock_verified_against_mt5': False,
        }
        (destination / 'manifest.json').write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
        return result
    except Exception:
        shutil.rmtree(destination)
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(prepare(a.input, a.out), indent=2))


if __name__ == '__main__':
    main()
