"""Validate saved FundedNext MT5 inputs offline without generating signals."""
import argparse
from bisect import bisect_left
import csv
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta, timezone
from decimal import ROUND_CEILING, ROUND_FLOOR
from hashlib import file_digest
import json
from pathlib import Path
import re

from backtest_offline import json_value
from execution_offline import Contract, Costs, D, Quote, market_price, require_numbers, size_for_stop
from portfolio_replay import contract_at_quote


PAIRS = ('AUDUSD', 'NZDUSD', 'USDJPY', 'USDCHF', 'USDCAD')
STARTS = (time(7, 10), time(10, 20), time(13, 30))
EVIDENCE = ('account-and-clock.pdf', 'contract-specifications.pdf', 'cost-schedule.pdf')
REQUIRED = ('pilot.json', *EVIDENCE, *(f'{pair}.csv' for pair in PAIRS))
MINUTE = timedelta(minutes=1)
LATENCY = timedelta(milliseconds=100)
GRACE = timedelta(seconds=30)


def sha256(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def load_ticks(path, day, source_zone):
    with path.open('rb') as stream:
        encoding = 'utf-16' if stream.read(2) in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'
    with path.open(encoding=encoding, newline='') as stream:
        first = stream.readline()
        delimiter = next((separator for separator in ('\t', ';', ',') if separator in first), None)
        if delimiter is None:
            raise ValueError("unrecognized MT5 delimited header")
        stream.seek(0)
        reader = csv.DictReader(stream, delimiter=delimiter)
        headers = {field.strip().strip('<>').upper(): field for field in reader.fieldnames}
        if not {'DATE', 'TIME', 'BID', 'ASK', 'FLAGS'} <= headers.keys():
            raise ValueError("MT5 DATE, TIME, BID, ASK and FLAGS columns are required")
        previous = None
        bid = ask = None
        quotes = []
        rows = ties = 0
        stamp_pattern = re.compile(r'\d{4}[.-]\d{2}[.-]\d{2} \d{2}:\d{2}:\d{2}\.\d{3}')
        for line in reader:
            def field(name):
                return line[headers[name]].strip()

            stamp = f"{field('DATE')} {field('TIME')}"
            if not stamp_pattern.fullmatch(stamp):
                raise ValueError(f"row {reader.line_num} is missing a millisecond timestamp")
            local = datetime.fromisoformat(stamp.replace('.', '-', 2) if '.' in field('DATE') else stamp)
            at = local.replace(tzinfo=source_zone).astimezone(UTC)
            if at.date() != day or (previous is not None and at < previous):
                raise ValueError(f"row {reader.line_num} is outside the pilot day or out of order")
            rows += 1
            ties += at == previous
            previous = at
            flags = int(field('FLAGS'))
            if flags < 0:
                raise ValueError(f"row {reader.line_num} has negative flags")
            for value, prior, bit in ((field('BID'), bid, 2), (field('ASK'), ask, 4)):
                if not value and flags & bit:
                    raise ValueError(f"row {reader.line_num} omitted a changed quote side")
                if value and prior is not None and D(value) != prior and not flags & bit:
                    raise ValueError(f"row {reader.line_num} changed a quote side without its flag")
            if field('BID'):
                bid = D(field('BID'))
                require_numbers(bid, positive=True)
            if field('ASK'):
                ask = D(field('ASK'))
                require_numbers(ask, positive=True)
            if bid is not None and ask is not None:
                if bid > ask:
                    raise ValueError(f"row {reader.line_num} contains a crossed quote")
                if bid < ask and flags & 6:
                    quotes.append(Quote(at, bid, ask))
    return quotes, dict(csv_rows=rows, equal_timestamp_rows=ties, executable_updates=len(quotes))


def side_report(symbol, side, mark, opening, closing, spec, financing):
    buy = side == 'buy'
    tick = D(spec['tick_size'])
    minimum = D(spec['min_lot'])
    costs = Costs(2, max(D(8), D(spec['commission_usd_per_lot_per_side'])), financing)
    base = Contract(D(spec['contract_size']), tick, minimum, D(spec['lot_step']),
                    D(spec['max_lot']), D(1), D(1), D(1),
                    D(spec['margin_usd_per_lot_upper_bound']), 'contract-specifications.pdf')
    opening_price = market_price(opening, side, base, costs)
    distance = (mark.bid + mark.ask) / 2 * D('.004')
    raw_stop = mark.ask - distance if buy else mark.bid + distance
    rounding = ROUND_FLOOR if buy else ROUND_CEILING
    stop = (raw_stop / tick).to_integral_value(rounding=rounding) * tick
    contract = contract_at_quote(symbol, base, opening)
    if symbol.startswith('USD') and buy:
        stressed_stop = stop - (20 + costs.slip_ticks) * tick
        if stressed_stop <= 0:
            raise ValueError("nonpositive stressed stop")
        contract = replace(contract, quote_loss_to_account=D(1) / min(opening.bid, stressed_stop))
    if not symbol.startswith('USD'):
        contract = replace(contract, base_to_account=max(opening.ask, opening_price))
    notional = minimum * base.units_per_lot * contract.base_to_account
    planned_move = abs(opening_price - stop) + (20 + costs.slip_ticks) * tick
    risk = minimum * (planned_move * base.units_per_lot * contract.quote_loss_to_account
                      + costs.commission_per_side_per_lot * 2 + financing)
    stop_gap = opening.bid - stop if buy else stop - opening.ask
    size = None
    if side in spec['allowed_sides'] and stop_gap > 0 and stop_gap >= D(spec['minimum_stop_distance_price']):
        size = size_for_stop(side, opening_price, stop, 20, contract, costs, risk_budget=D('12.50'),
                             notional_budget=D(1000), free_margin=D(100))
    return dict(min_lot=minimum, lot_step=base.lot_step, entry=opening.time, scheduled_close_quote=closing.time,
                stressed_entry_price=opening_price, stop=stop, notional_usd=notional, planned_loss_usd=risk,
                planned_financing_usd=minimum * financing, margin_usd=minimum * base.margin_per_lot_account,
                admissible=size is not None and risk <= D('12.50') and notional <= 1000)


def intervals(entries, day):
    return [(datetime.combine(day, time.fromisoformat(first), UTC),
             datetime.combine(day, time.fromisoformat(last), UTC)) for first, last in entries]


def pilot_windows(day, symbol, quotes, spec):
    times = [quote.time for quote in quotes]
    quote_sessions = intervals(spec['quote_sessions_utc'], day)
    trade_sessions = intervals(spec['trade_sessions_utc'], day)
    rollovers = [(datetime.combine(day, time.fromisoformat(row['utc']), UTC),
                  D(row['buy_debit_usd_per_lot']), D(row['sell_debit_usd_per_lot']))
                 for row in spec['financing_debits']]
    if any(debit < 0 or not debit.is_finite() for _, buy, sell in rollovers for debit in (buy, sell)):
        raise ValueError("financing reserves must be finite and nonnegative")
    result = {}
    for start in STARTS:
        cut = datetime.combine(day, start, UTC)
        end = cut + timedelta(hours=2)
        warm_start = cut - timedelta(hours=2)
        label = start.strftime('%H:%M')
        marks = []
        for step in range(25):
            cutoff = warm_start + timedelta(minutes=5 * step)
            first, last = bisect_left(times, cutoff - MINUTE), bisect_left(times, cutoff)
            marks.append(next((q for q in reversed(quotes[first:last])
                               if q.ask - q.bid <= (q.ask + q.bid) / 2 * D('.0004')), None))
        left = bisect_left(times, cut + LATENCY)
        right = bisect_left(times, end + LATENCY)
        row = dict(warmup_marks=sum(mark is not None for mark in marks), status='incomplete')
        result[label] = row
        if (left >= len(times) or right >= len(times) or times[left] > cut + GRACE
                or times[right] > end + GRACE):
            row['reason'] = 'missing timely executable entry or exit'
            continue
        gap = max((b - a for a, b in zip(times[left:right], times[left+1:right+1])), default=timedelta())
        row.update(entry_utc=times[left], exit_utc=times[right], longest_hold_gap_ms=gap // timedelta(milliseconds=1))
        scheduled = (any(a <= warm_start - MINUTE and times[right] <= b for a, b in quote_sessions)
                     and any(a <= times[left] and times[right] <= b for a, b in trade_sessions))
        if not scheduled or None in marks or gap > MINUTE:
            row['reason'] = 'session, warm-up mark or hold-gap check failed'
            continue
        funding = [sum((r[index] for r in rollovers if times[left] < r[0] <= times[right]), D(0))
                   for index in (1, 2)]
        row['sides'] = {side: side_report(symbol, side, marks[-1], quotes[left], quotes[right], spec, debit)
                        for side, debit in zip(('buy', 'sell'), funding)}
        row['status'] = 'admissible' if any(r['admissible'] for r in row['sides'].values()) else 'outside_limits'
    return result


def validate(directory):
    missing = [name for name in REQUIRED if not (directory / name).is_file() or not (directory / name).stat().st_size]
    if missing:
        return dict(status='BLOCKED', missing=missing)
    hashes = {name: sha256(directory / name) for name in REQUIRED}
    metadata = json.loads((directory / 'pilot.json').read_text(encoding='utf-8-sig'))
    server = metadata['server'].strip()
    basis = metadata['csv_timestamp_basis']
    if ('fundednext' not in server.lower() or metadata['currency'] != 'USD'
            or not metadata['account_type'].strip() or basis not in ('UTC', 'server')
            or type(metadata['server_utc_offset_minutes']) is not int):
        raise ValueError("FundedNext server, USD account, account type and explicit timestamp basis are required")
    day = date.fromisoformat(metadata['pilot_date_utc'])
    if day.weekday() >= 5 or day.strftime('%Y%m') in {'202201', '202202', '202207', '202208'}:
        raise ValueError("pilot requires a weekday outside both sealed periods")
    offset = metadata['server_utc_offset_minutes']
    if not -840 <= offset <= 840:
        raise ValueError("invalid server UTC offset")
    zone = timezone(timedelta(minutes=offset if basis == 'server' else 0))
    if set(metadata['symbols']) != set(PAIRS):
        raise ValueError("use precisely the five registered pairs; USD/MXN is optional and separate")
    results = {}
    exact_names = set()
    for pair in PAIRS:
        spec = metadata['symbols'][pair]
        exact = spec['exact_symbol'].strip()
        if not exact or exact in exact_names or spec['export_server'] != server:
            raise ValueError(f"{pair}: unique exact broker symbol and matching export server required")
        exact_names.add(exact)
        if spec['csv_sha256'].lower() != hashes[f'{pair}.csv']:
            raise ValueError(f"{pair}: CSV hash does not match the export record")
        if not set(spec['allowed_sides']) <= {'buy', 'sell'}:
            raise ValueError(f"{pair}: allowed_sides must contain only buy or sell")
        require_numbers(D(spec['commission_usd_per_lot_per_side']), D(spec['minimum_stop_distance_price']))
        quotes, stats = load_ticks(directory / f'{pair}.csv', day, zone)
        results[pair] = dict(**stats, windows=pilot_windows(day, pair, quotes, spec))
    shared = {start.strftime('%H:%M'): [pair for pair in PAIRS
              if results[pair]['windows'][start.strftime('%H:%M')]['status'] == 'admissible'] for start in STARTS}
    return dict(status='PILOT_CHECKS_PASS' if all(shared.values()) else 'BLOCKED', pilot_day=day.isoformat(),
                reports=results, admissible_pairs_by_window=shared, input_sha256=hashes,
                source_review_required=True, evaluation='offline data and minimum-lot admission only')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('intake', type=Path)
    args = parser.parse_args()
    try:
        result = validate(args.intake)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError, csv.Error) as err:
        result = dict(status='BLOCKED', error=str(err))
    print(json.dumps(result, default=json_value, indent=2))
    return 0 if result['status'] == 'PILOT_CHECKS_PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
