"""Reproduce the registered multi-session reversal decisions on quote prefixes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from backtest_offline import json_value
from compression_screen import END, scheduled_dates
from execution_offline import D


SYMBOLS = ('USDCHF', 'USDJPY', 'USDCAD')
MIN_SIGNALS = 8


def marks(path, dates, *, asof):
    cutoff = END.isoformat().encode()
    trading_dates = {day.encode() for day in dates}
    observed = {}
    with path.open('rb') as source:
        header = source.readline()
        if header.strip() != b'timestamp,bid,ask':
            raise ValueError(f"unexpected quote schema in {path.name}")
        digest = sha256(header)
        for row in source:
            day, clock = row[:10], row[11:19]
            if day >= cutoff:
                break
            if asof and clock >= b'10:10:00':
                continue
            digest.update(row)
            if day not in trading_dates or not b'10:09:00' <= clock < b'10:10:00':
                continue
            stamp, raw_bid, raw_ask = row.strip().split(b',')
            if not stamp.endswith(b'-05:00'):
                raise ValueError(f"unexpected quote clock in {path.name}")
            bid, ask = D(raw_bid.decode()), D(raw_ask.decode())
            mid = (bid + ask) / 2
            if D(0) < bid < ask and ask - bid <= mid * D('.0003'):
                observed[day.decode()] = mid
    return observed, digest.hexdigest()


def select(dates, observations):
    orders, coverage = [], Counter()
    for index in range(3, len(dates)):
        day = dates[index]
        choices = []
        for pair, quotes in observations.items():
            values = [quotes.get(previous) for previous in dates[index - 3:index + 1]]
            if None in values:
                continue
            first, second, third, current = values
            coverage[pair] += 1
            move = (current - first) / first
            if move >= D('.0075') and first < second < third < current:
                choices.append((move, pair, 'sell'))
            elif move <= D('-.0075') and first > second > third > current:
                choices.append((-move, pair, 'buy'))
        if choices:
            move, pair, side = min(choices, key=lambda c: (-c[0], c[1]))
            orders.append(dict(date=day, symbol=pair, side=side, absolute_proportional_move=move))
    return orders, dict(coverage)


def screen(directory):
    dates = sorted(scheduled_dates())
    full, prefixes, hashes, prefix_hashes = {}, {}, {}, {}
    for pair in SYMBOLS:
        path = directory / f'{pair}.csv'
        full[pair], hashes[pair] = marks(path, dates, asof=False)
        prefixes[pair], prefix_hashes[pair] = marks(path, dates, asof=True)
    orders, coverage = select(dates, full)
    if (orders, coverage) != select(dates, prefixes):
        raise ValueError("cutoff changed the selected orders")
    projected = D(252) * len(orders) / len(dates)
    return dict(dates=dates, dates_checked=len(dates), market_eligible_dates=coverage,
                order_count=len(orders), minimum_raw_signals=MIN_SIGNALS, orders=orders,
                frequency_gate_passed=len(orders) >= MIN_SIGNALS,
                projected_raw_signals=projected, minimum_net_usd_per_raw_signal=D(400) / projected
                if projected else None, market_prefix_sha256=hashes, asof_prefix_sha256=prefix_hashes,
                broker_fill_replay=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    args = parser.parse_args()
    print(json.dumps(screen(args.data), default=json_value, indent=2))
