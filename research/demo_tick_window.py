"""Reconcile a short tick window inside a larger native MT5 calendar-date tester run.

Both inputs use time_ms;bid;ask;bid_update;ask_update;available, and
are independent extractions of the SAME demo server, not separate vendors.
Clock labels are MT5 server epochs; UTC equivalence is not asserted.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

from research.demo_tick_subsequence import FIELDS, START_MS, reconcile


def sha256_file(path):
    h = sha256()
    with Path(path).open('rb') as f:
        for piece in iter(lambda: f.read(1024 * 1024), b''):
            h.update(piece)
    return h.hexdigest()


def select_window(path, start_ms, end_ms):
    """Validate the whole input tape, returning only ticks in [start_ms, end_ms)."""
    if not START_MS <= start_ms < end_ms:
        raise ValueError('invalid prospective server-epoch time window')
    if end_ms-start_ms > 3600000:
        raise ValueError('window greater than one hour')
    picked, count, first, last = [], 0, None, None
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter=';')
        if reader.fieldnames != list(FIELDS):
            raise ValueError('wrong tick CSV schema')
        prior = None
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f'row {line}: missing/extra field')
            try:
                raw_stamp = row['time_ms']
                if raw_stamp.strip() != str(int(raw_stamp)):
                    raise ValueError()
                stamp = int(raw_stamp)
                bid, ask = Decimal(row['bid']), Decimal(row['ask'])
                flags = [int(row[k]) for k in FIELDS[3:]]
            except (ValueError, TypeError, InvalidOperation, KeyError):
                raise ValueError(f'row {line}: malformed tick') from None
            if stamp < START_MS:
                raise ValueError(f'row {line}: pre-approved tick stamp')
            if prior is not None and stamp < prior:
                raise ValueError(f'row {line}: reversed source clock')
            if not bid.is_finite() or not ask.is_finite() or any(v not in (0, 1) for v in flags):
                raise ValueError(f'row {line}: invalid quote or flags')
            prior = stamp
            count += 1
            if start_ms <= stamp < end_ms:
                first = stamp if first is None else first
                last = stamp
                picked.append((stamp, bid, ask, *flags))
    if count == 0:
        raise ValueError('empty tick tape')
    return {'all_count': count, 'window_count': len(picked), 'first_ms': first,
            'last_ms': last, 'ticks': picked}


def check_window(reference_path, callback_path, start_ms, end_ms, *,
                 expected_reference_count=None, expected_first_ms=None,
                 expected_last_ms=None, expected_reference_sha256=None):
    r = select_window(reference_path, start_ms, end_ms)
    c = select_window(callback_path, start_ms, end_ms)
    source_sha = sha256_file(reference_path)
    callback_sha = sha256_file(callback_path)
    if expected_reference_sha256 is not None and source_sha.lower() != expected_reference_sha256.lower():
        raise ValueError('reference SHA-256 differs from original native demo export')
    if expected_reference_count is not None and r['window_count'] != expected_reference_count:
        raise ValueError(f'expected {expected_reference_count} reference ticks; got {r["window_count"]}')
    if expected_first_ms is not None and r['first_ms'] != expected_first_ms:
        raise ValueError(f'first reference tick differs: {r["first_ms"]}')
    if expected_last_ms is not None and r['last_ms'] != expected_last_ms:
        raise ValueError(f'last reference tick differs: {r["last_ms"]}')
    comparison = reconcile(r['ticks'], c['ticks'])
    return dict(comparison,
        selected_window_start_ms=start_ms, selected_window_end_exclusive_ms=end_ms,
        reference_original_sha256=source_sha, callbacks_sha256=callback_sha,
        reference_total_rows=r['all_count'], reference_window_rows=r['window_count'],
        callback_total_rows=c['all_count'], callback_window_rows=c['window_count'],
        reference_first_ms=r['first_ms'], reference_last_ms=r['last_ms'],
        callback_first_ms=c['first_ms'], callback_last_ms=c['last_ms'],
        whole_day_tester_event_parity='NOT_VALIDATED_BY_THIS_WINDOW',
        separate_vendor_completeness='NOT_VERIFIED',
        server_utc_offset='NOT_INDEPENDENTLY_VERIFIED',
        original_strategy_profitability='UNVERIFIED')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', required=True, type=Path)
    p.add_argument('--callbacks', required=True, type=Path)
    p.add_argument('--start-ms', type=int, required=True)
    p.add_argument('--end-ms', type=int, required=True)
    p.add_argument('--expected-reference-count', type=int)
    p.add_argument('--expected-first-ms', type=int)
    p.add_argument('--expected-last-ms', type=int)
    p.add_argument('--expected-reference-sha256')
    a = p.parse_args()
    report = check_window(a.reference,a.callbacks,a.start_ms,a.end_ms,
                          expected_reference_count=a.expected_reference_count,
                          expected_first_ms=a.expected_first_ms,
                          expected_last_ms=a.expected_last_ms,
                          expected_reference_sha256=a.expected_reference_sha256)
    print(json.dumps(report, indent=2))
    if report['status'] != 'CALLBACK_SUBSEQUENCE_MATCH':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
