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
    return dict(development_start=START, development_end_exclusive=END, dates_checked=len(dates),
                market_eligible_dates=coverage, market_prefix_sha256=source_prefixes,
                asof_prefix_sha256=asof_prefixes, orders=orders, order_count=len(orders),
                order_floor=MIN_ORDERS, frequency_gate_passed=len(orders) >= MIN_ORDERS,
                broker_fill_replay=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    args = parser.parse_args()
    print(json.dumps(screen(args.data), default=json_value, indent=2))
