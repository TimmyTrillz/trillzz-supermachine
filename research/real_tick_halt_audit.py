"""Audit V2Parity's per-side change-age halt using original OnTick tape and ledger.

Read-only, source-preserving, single-position engineering diagnostic. These flags
mean a Bid/Ask CHANGED, not that the unchanged price has become unusable.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal as D, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

TICK_HEADER = ['time_ms', 'bid', 'ask', 'bid_update', 'ask_update', 'available']
LEDGER_HEADER = ['event', 'tester_time', 'direction', 'price', 'pnl_usd',
                 'equity_usd', 'gross_daily_loss', 'bid', 'ask']
START_MS = 1795132800000


def digest(path):
    hashobj = sha256()
    with Path(path).open('rb') as f:
        for piece in iter(lambda: f.read(1048576), b''):
            hashobj.update(piece)
    return hashobj.hexdigest()


def ledger_events(path):
    with Path(path).open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter=';')
        if reader.fieldnames != LEDGER_HEADER:
            raise ValueError('native ledger header mismatch')
        rows = list(reader)
    if not rows or rows[0]['event'] != 'open' or rows[-1]['event'] not in ('close', 'close_halt'):
        raise ValueError('expected a single completed virtual position')
    if not all(row['event'] == 'quote_halt' for row in rows[1:-1]):
        raise ValueError('unexpected intervening event; inspect ledger separately')
    for row in rows:
        try:
            row['tester_time'] = int(row['tester_time'])
            row['bid'] = D(row['bid'])
            row['ask'] = D(row['ask'])
            row['pnl_usd'] = D(row['pnl_usd'])
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError('malformed ledger numeric field') from None
    if rows[0]['tester_time'] > rows[-1]['tester_time']:
        raise ValueError('trade closes before open')
    return rows


def as_tick(row, lineno):
    if None in row or any(v is None or not v.strip() for v in row.values()):
        raise ValueError(f'callback row {lineno}: malformed row')
    try:
        raw = row['time_ms']
        if raw != str(int(raw)):
            raise ValueError()
        t = int(raw)
        bid = D(row['bid'])
        ask = D(row['ask'])
        flags = [int(row[k]) for k in ('bid_update', 'ask_update', 'available')]
    except (ValueError, TypeError, InvalidOperation, KeyError):
        raise ValueError(f'callback row {lineno}: invalid numeric values') from None
    if t < START_MS or any(v not in (0, 1) for v in flags):
        raise ValueError(f'callback row {lineno}: protected time or invalid flags')
    if not (bid.is_finite() and ask.is_finite()):
        raise ValueError(f'callback row {lineno}: nonfinite prices')
    return t, bid, ask, *flags


def matches(row, tick):
    t, bid, ask = tick[:3]
    return row['tester_time'] == t // 1000 and row['bid'] == bid and row['ask'] == ask


def audit(tick_path, ledger_path):
    ledger = ledger_events(ledger_path)
    open_row, close_row = ledger[0], ledger[-1]
    expected_halts = ledger[1:-1]
    started = finished = False
    last_tick = last_bid = last_ask = None
    total_ticks = active_ticks = bad_tuples = bad_price_tuples = 0
    repeated_warnings = 0
    causes = Counter()
    quote_states = Counter()
    episodes = 0
    ongoing = False
    first_halt_ms = last_halt_ms = None
    max_bid_age = max_ask_age = 0
    matched_halts = 0
    max_invalid_run = invalid_run = 0

    with Path(tick_path).open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter=';')
        if reader.fieldnames != TICK_HEADER:
            raise ValueError('native callback header mismatch')
        for line, row in enumerate(reader, 2):
            tick = as_tick(row, line)
            t, bid, ask, bu, au, available = tick
            total_ticks += 1
            if last_tick is not None and t < last_tick:
                raise ValueError(f'callback row {line}: backward source time')
            last_tick = t
            good_price = bool(available and bid > 0 and ask > bid)
            if not good_price:
                last_bid = last_ask = None
            else:
                if bu:
                    last_bid = t
                if au:
                    last_ask = t
            age_bid = t - last_bid if last_bid is not None else None
            age_ask = t - last_ask if last_ask is not None else None
            fresh = (good_price and age_bid is not None and age_ask is not None
                     and age_bid <= 2000 and age_ask <= 2000)
            # Exactly match the native ledger's row-timestamp and snapshot Bid/Ask.
            if not started:
                if matches(open_row, tick):
                    if not fresh:
                        raise ValueError('virtual entry occurred on a quote classified stale')
                    started = True
                continue
            if matches(close_row, tick) and fresh:
                finished = True
                break
            active_ticks += 1
            quote_states['bid_changed' if bu else 'bid_unchanged'] += 1
            quote_states['ask_changed' if au else 'ask_unchanged'] += 1
            if fresh:
                ongoing = False
                invalid_run = 0
                quote_states['fresh_both_by_change_age'] += 1
                continue
            if matched_halts >= len(expected_halts) or not matches(expected_halts[matched_halts], tick):
                raise ValueError(f'callback row {line}: quote_halt missing or mismatched in original ledger')
            matched_halts += 1
            bad_tuples += 1
            if matched_halts > 1:
                repeated_warnings += 1
            if not ongoing:
                episodes += 1
                ongoing = True
            invalid_run += 1
            max_invalid_run = max(max_invalid_run, invalid_run)
            first_halt_ms = t if first_halt_ms is None else first_halt_ms
            last_halt_ms = t
            if not good_price:
                bad_price_tuples += 1
                causes['invalid_bid_ask_spread_or_unavailable'] += 1
            else:
                if age_bid is None:
                    causes['bid_never_observed_changed'] += 1
                elif age_bid > 2000:
                    causes['bid_unchanged_over_2000ms'] += 1
                    max_bid_age = max(max_bid_age, age_bid)
                if age_ask is None:
                    causes['ask_never_observed_changed'] += 1
                elif age_ask > 2000:
                    causes['ask_unchanged_over_2000ms'] += 1
                    max_ask_age = max(max_ask_age, age_ask)
                causes['positive_uncrossed_quote_but_change_age_unacceptable'] += 1
    if not started or not finished:
        raise ValueError('could not locate actual entry and closing callback in native source tape')
    if matched_halts != len(expected_halts):
        raise ValueError(f'quote_halt event count mismatch: {matched_halts} source ticks vs {len(expected_halts)} ledger rows')
    if expected_halts and close_row['event'] != 'close_halt':
        raise ValueError('halt did not remain latched through virtual close')
    return {
        'status': 'ORIGINAL_HALT_EVENTS_RECONCILED',
        'callback_sha256': digest(tick_path),
        'ledger_sha256': digest(ledger_path),
        'scanned_callbacks_until_close': total_ticks,
        'callbacks_between_entry_and_close': active_ticks,
        'ledger_rows': len(ledger),
        'quote_halt_rows': len(expected_halts),
        'halt_warnings_after_first_latch': repeated_warnings,
        'distinct_invalid_callback_runs': episodes,
        'longest_consecutive_invalid_callback_run': max_invalid_run,
        'invalid_or_crossed_price_events': bad_price_tuples,
        'positive_uncrossed_price_with_old_change_flags': bad_tuples - bad_price_tuples,
        'reason_counts_nonexclusive': dict(causes),
        'callback_flag_counts': dict(quote_states),
        'maximum_bid_change_age_ms_over_2000': max_bid_age,
        'maximum_ask_change_age_ms_over_2000': max_ask_age,
        'first_halt_time_ms': first_halt_ms,
        'last_halt_time_ms': last_halt_ms,
        'open_time_sec': open_row['tester_time'],
        'close_time_sec': close_row['tester_time'],
        'close_pnl_usd': str(close_row['pnl_usd']),
        'quote_change_flags_are_not_feed_freshness': True,
        'quote_validity_inferred_from_change_age_is_not_verified': True,
        'virtual_position_remained_open_after_halt': bool(expected_halts),
        'real_broker_execution_verified': False,
        'alpha_validated': False,
        'not_checked': 'Independent provider completeness, network latency, source clock offset, live stop execution and FundedNext economics',
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--callbacks', type=Path, required=True)
    p.add_argument('--ledger', type=Path, required=True)
    p.add_argument('--expected-halts', type=int)
    args = p.parse_args()
    result = audit(args.callbacks, args.ledger)
    if args.expected_halts is not None and result['quote_halt_rows'] != args.expected_halts:
        raise SystemExit(f'halt count differs: {result["quote_halt_rows"]} vs {args.expected_halts}')
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
