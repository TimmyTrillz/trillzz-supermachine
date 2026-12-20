"""Reproduce the registered multi-session reversal decisions on quote prefixes."""
import argparse
from collections import Counter
from datetime import date
from hashlib import file_digest, sha256
import json
from pathlib import Path
from zipfile import ZipFile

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


def raw_coverage(directory, result):
    """Verify entry/exit quote availability and count gaps in full vendor archives."""
    planned = {}
    by_archive = {}
    dates = result['dates']
    for order in result['orders']:
        pair, entry = order['symbol'], order['date']
        entry_index = dates.index(entry)
        if entry_index + 1 == len(dates):
            raise ValueError("coverage run needs the next scheduled mark")
        first_day, last_day = (date.fromisoformat(day)
                               for day in (entry, dates[entry_index + 1]))
        start, end = first_day.strftime('%Y%m%d').encode(), last_day.strftime('%Y%m%d').encode()
        planned[pair, entry] = (start, end, [])
        for key in {start[:6], end[:6]}:
            by_archive.setdefault((pair, key.decode()), []).append(planned[pair, entry])
    hashes = {}
    for (pair, month), windows in by_archive.items():
        path = directory / f'histdata-{pair.lower()}-{month}.zip'
        with path.open('rb') as raw:
            hashes[path.name] = file_digest(raw, 'sha256').hexdigest()
        bounds = [(start + b' 101000100', end + b' 103500000', records)
                  for start, end, records in windows]
        lower = min(start for start, _, _ in bounds)
        upper = max(end for _, end, _ in bounds)
        with ZipFile(path) as archive:
            with archive.open(f'DAT_ASCII_{pair}_T_{month}.csv') as ticks:
                for line in ticks:
                    stamp = line[:18]
                    if not lower <= stamp <= upper:
                        continue
                    for start, end, records in bounds:
                        if start <= stamp <= end:
                            _, bid, ask, _ = line.strip().split(b',')
                            if 0 < float(bid) < float(ask):
                                records.append(stamp)
    reports = []
    for (symbol, day), (start, end, ticks) in planned.items():
        ticks.sort()
        first = next((stamp for stamp in ticks if stamp <= start + b' 101030000'), None)
        close = next((stamp for stamp in ticks if stamp >= end + b' 103000100'), None)
        elapsed = close is not None and first is not None
        reports.append(dict(symbol=symbol, date=day, scheduled_exit_local=end.decode(),
                            entry_quote_time_local=first.decode() if first else None,
                            timed_close_quote_time_local=close.decode() if close else None,
                            positive_spread_quotes_in_window=len(ticks),
                            largest_observed_gap_seconds=largest_gap(ticks) if elapsed else None))
    return dict(vendor='HistData', source_offset='UTC-05:00', archive_sha256=hashes,
                windows=reports, broker_fill_replay=False)


def largest_gap(ticks):
    previous = None
    highest = 0
    day = None
    for stamp in ticks:
        if stamp[:8] != day:
            day = stamp[:8]
            midnight = date.fromisoformat(day.decode()).toordinal() * 86400000
        timestamp = (midnight + int(stamp[9:11]) * 3600000 + int(stamp[11:13]) * 60000
                     + int(stamp[13:15]) * 1000 + int(stamp[15:18]))
        if previous is not None:
            highest = max(highest, timestamp - previous)
        previous = timestamp
    return D(highest) / 1000


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('--raw-coverage-from', type=Path)
    args = parser.parse_args()
    result = (raw_coverage(args.data, json.loads(args.raw_coverage_from.read_bytes()))
              if args.raw_coverage_from else screen(args.data))
    print(json.dumps(result, default=json_value, indent=2))
