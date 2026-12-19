"""Count registered compression-release orders from quote prefixes without placing fills."""
import argparse
from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path

from backtest_offline import json_value
from execution_offline import D
from five_year_study import PIPS


START = date(2021, 10, 1)
END = date(2022, 1, 1)
MIN_ORDERS = 10
BUILD_START = b'10:00:00'
BUILD_END = b'10:10:00'
FRESH_MARK = b'10:14:58'
DECISION = b'10:15:00'
PROPORTION = D('.0002')


def scheduled_dates():
    return {(START + timedelta(days=i)).isoformat() for i in range((END - START).days)
            if (START + timedelta(days=i)).weekday() in (0, 2, 4)}


def pair_features(path, dates, *, truncate):
    """Read the HistData UTC-05:00 archive and retain eligible midpoint observations."""
    by_date, digest = {}, sha256()
    selected_dates = {day.encode() for day in dates}
    end = END.isoformat().encode()
    with path.open('rb') as raw:
        header = raw.readline()
        if header.strip() != b'timestamp,bid,ask':
            raise ValueError(f"unexpected quote schema in {path.name}")
        digest.update(header)
        for line in raw:
            if line[:10] >= end:
                break
            clock = line[11:19]
            if truncate and clock >= DECISION:
                continue
            digest.update(line)
            if line[:10] not in selected_dates or not (
                BUILD_START <= clock < BUILD_END or FRESH_MARK <= clock < DECISION
            ):
                continue
            stamp, raw_bid, raw_ask = line.strip().split(b',')
            if not stamp.endswith(b'-05:00'):
                raise ValueError(f"unexpected quote clock in {path.name}")
            bid, ask = D(raw_bid.decode()), D(raw_ask.decode())
            midpoint = (bid + ask) / 2
            if not D(0) < bid < ask or ask - bid > midpoint * PROPORTION:
                continue
            ranges, marks = by_date.setdefault(stamp[:10].decode(), ({}, []))
            if clock < BUILD_END:
                ranges.setdefault(stamp, []).append(midpoint)
            else:
                marks.append(midpoint)
    return by_date, digest.hexdigest()


def choose_orders(dates, features):
    orders, coverage = [], Counter()
    for day in sorted(dates):
        choices = []
        for symbol, by_date in features.items():
            quotes, marks = by_date.get(day, ({}, []))
            if len(quotes) < 20 or not marks:
                continue
            coverage[symbol] += 1
            midpoints = [mid for group in quotes.values() for mid in group]
            reference, mark = midpoints[-1], marks[-1]
            low, high = min(midpoints), max(midpoints)
            if high - low > reference * D('.0008'):
                continue
            if mark - high > reference * PROPORTION:
                choices.append(((mark - high) / reference, symbol, 'buy', mark))
            elif low - mark > reference * PROPORTION:
                choices.append(((low - mark) / reference, symbol, 'sell', mark))
        if choices:
            score, symbol, side, mark = min(choices, key=lambda c: (-c[0], c[1]))
            orders.append(dict(date=day, symbol=symbol, side=side, decision_midpoint=mark,
                               displacement=score))
    return orders, dict(coverage)


def screen(directory):
    dates = scheduled_dates()
    full, truncated, source_prefixes, asof_prefixes = {}, {}, {}, {}
    for symbol in PIPS:
        path = directory / f'{symbol}.csv'
        full[symbol], source_prefixes[symbol] = pair_features(path, dates, truncate=False)
        truncated[symbol], asof_prefixes[symbol] = pair_features(path, dates, truncate=True)
    result = choose_orders(dates, full)
    if result != choose_orders(dates, truncated):
        raise ValueError("truncation changed coverage or selected orders")
    orders, coverage = result
    return dict(development_start=START.isoformat(), development_end_exclusive=END.isoformat(),
                dates_checked=len(dates),
                market_eligible_dates=coverage, market_prefix_sha256=source_prefixes,
                asof_prefix_sha256=asof_prefixes, orders=orders, order_count=len(orders),
                order_floor=MIN_ORDERS, frequency_gate_passed=len(orders) >= MIN_ORDERS,
                broker_fill_replay=False)


def quote_capacity(directory, result):
    """Measure the frozen best-case movement bound without manufacturing trades."""
    windows = {(order['symbol'], order['date']): [] for order in result['orders']}
    end = END.isoformat().encode()
    for symbol in sorted({symbol for symbol, _ in windows}):
        with (directory / f'{symbol}.csv').open('rb') as raw:
            digest = sha256(raw.readline())
            for line in raw:
                raw_date = line[:10]
                if raw_date >= end:
                    break
                digest.update(line)
                clock = line[11:23]
                if not b'10:15:00.100' <= clock <= b'10:35:00.000':
                    continue
                key = symbol, raw_date.decode()
                if key in windows:
                    _, raw_bid, raw_ask = line.strip().split(b',')
                    bid, ask = D(raw_bid.decode()), D(raw_ask.decode())
                    if D(0) < bid < ask:
                        windows[key].append((clock, bid, ask))
            if digest.hexdigest() != result['market_prefix_sha256'][symbol]:
                raise ValueError(f"{symbol} development quotes changed after selection")
    outcomes = []
    for order in result['orders']:
        symbol, day, buy = order['symbol'], order['date'], order['side'] == 'buy'
        hold = windows[symbol, day]
        entry = [quote for quote in hold if quote[0] <= b'10:15:30.000']
        optimistic = None
        if entry and any(quote[0] >= b'10:30:00.100' for quote in hold):
            min_bid = min(quote[1] for quote in hold)
            if buy:
                entry_price = min(quote[2] for quote in entry)
                movement = max(quote[1] for quote in hold) - entry_price
            else:
                entry_price = max(quote[1] for quote in entry)
                movement = entry_price - min(quote[2] for quote in hold)
            valuation = min_bid if symbol.startswith('USD') else entry_price
            optimistic = max(D(0), D(1000) * movement / valuation)
        outcomes.append(dict(date=day, symbol=symbol, side=order['side'], optimistic_usd=optimistic))
    observed = [row['optimistic_usd'] for row in outcomes if row['optimistic_usd'] is not None]
    complete = len(observed) == len(outcomes) and bool(outcomes)
    if not complete:
        return dict(complete=False, sessions=outcomes, broker_fill_replay=False)
    projected_orders = D(252) * len(observed) / result['dates_checked']
    required_per_order = D(400) / projected_orders
    mean_bound = sum(observed, D(0)) / len(observed)
    return dict(complete=True, sessions=outcomes, broker_fill_replay=False, projected_orders=projected_orders,
                required_per_order_usd=required_per_order, mean_optimistic_usd=mean_bound,
                projected_optimistic_usd=mean_bound * projected_orders,
                meets_movement_budget=mean_bound >= required_per_order)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('--capacity-from', type=Path)
    args = parser.parse_args()
    result = (quote_capacity(args.data, json.loads(args.capacity_from.read_bytes()))
              if args.capacity_from else screen(args.data))
    print(json.dumps(result, default=json_value, indent=2))
