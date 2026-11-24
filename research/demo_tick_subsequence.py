"""Compare MT5 reference CopyTicksRange ticks to EA callback records.

Reference and callbacks are separate extraction paths from the SAME demo server:
this does NOT establish independent vendor feed completeness, actual broker fills,
or FundedNext parity. Extra source ticks can reflect OnTick queue coalescing.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

START_MS = 1795132800000  # 2026-11-20, prospectively permitted engineering data
FIELDS = ('time_ms', 'bid', 'ask', 'bid_update', 'ask_update', 'available')


def load(path):
    result = []
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter=';')
        if reader.fieldnames != list(FIELDS):
            raise ValueError('wrong tick CSV schema')
        previous = None
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None or v == '' for v in row.values()):
                raise ValueError(f'row {line}: missing/extra field')
            try:
                stamp = int(row['time_ms'])
                bid, ask = Decimal(row['bid']), Decimal(row['ask'])
                bu, au, available = [int(row[k]) for k in ('bid_update', 'ask_update', 'available')]
            except (InvalidOperation, ValueError):
                raise ValueError(f'row {line}: invalid numeric data') from None
            if stamp < START_MS:
                raise ValueError(f'row {line}: pre-approved tick timestamp')
            if previous is not None and stamp < previous:
                raise ValueError(f'row {line}: reversed clock')
            if not (bid.is_finite() and ask.is_finite()):
                raise ValueError(f'row {line}: invalid bid/ask')
            if any(flag not in (0, 1) for flag in (bu, au, available)):
                raise ValueError(f'row {line}: invalid update flag')
            result.append((stamp, bid, ask, bu, au, available))
            previous = stamp
    if not result:
        raise ValueError('empty tick file')
    return result


def reconcile(reference, callbacks):
    """Require every EA callback to exist in an ORDER-PRESERVING source subsequence.

    Does not require all source ticks to generate OnTick (MetaTrader coalesces callbacks).
    A match validates observed quote/flag ordering only, not execution economics.
    """
    if not reference or not callbacks:
        raise ValueError('both tapes must contain actual tick records')
    matched = 0
    source_index = 0
    first_unmatched = None
    for call_idx, item in enumerate(callbacks, 1):
        while source_index < len(reference) and reference[source_index] != item:
            source_index += 1
        if source_index == len(reference):
            first_unmatched = {'callback_number': call_idx,
                               'time_ms': item[0],
                               'reason': 'not present after previous matched tick'}
            break
        matched += 1
        source_index += 1
    success = first_unmatched is None
    return {
        'status': 'CALLBACK_SUBSEQUENCE_MATCH' if success else 'CALLBACK_MISMATCH',
        'reference_records': len(reference), 'callback_records': len(callbacks),
        'matched_callbacks': matched,
        'source_records_without_callback': len(reference)-len(callbacks) if success else None,
        'first_unmatched': first_unmatched,
        'independent_vendor_verified': False,
        'broker_fill_parity_verified': False,
        'alpha_validated': False,
        'note': 'Reference and callbacks share one demo server; gaps may be OnTick coalescing. Other source/tick completeness not proved.'
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', required=True)
    p.add_argument('--callbacks', required=True)
    args = p.parse_args()
    report = reconcile(load(args.reference), load(args.callbacks))
    print(json.dumps(report, indent=2))
    if report['status'] != 'CALLBACK_SUBSEQUENCE_MATCH':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
