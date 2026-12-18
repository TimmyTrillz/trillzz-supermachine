"""Reconstruct frozen five-year decisions from independent daily quote prefixes."""
import argparse
from collections import defaultdict
from datetime import UTC, datetime, time
import hashlib
from itertools import groupby, pairwise
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from backtest_offline import json_value
from execution_offline import D
from five_year_study import ENTRY, PIPS, calendar, collect, generate


def truncated_features(path, complete_windows):
    marks, flows = {}, {}
    digest = hashlib.sha256()
    with path.open('rb') as source, complete_windows.open('wb') as full:
        header = source.readline()
        digest.update(header)
        full.write(header)
        for _, rows in groupby(source, key=lambda line: line[:10]):
            midpoints = []
            mark = None
            day = None
            for line in rows:
                digest.update(line)
                if b'09:59' <= line[11:16] < b'10:10':
                    full.write(line)
                if not b'10:00' <= line[11:16] <= b'10:10':
                    continue
                raw_time, bid, ask = line.rstrip().split(b',')
                at = datetime.fromisoformat(raw_time.decode()).astimezone(UTC)
                if not time(15) <= at.time() < ENTRY:
                    continue
                bid, ask = D(bid.decode()), D(ask.decode())
                mid = (bid + ask) / 2
                if ask <= bid or (ask - bid) / mid * 10000 > 3:
                    continue
                midpoints.append(mid)
                day = at.date()
                if at.time() >= time(15, 9):
                    mark = bid, ask
            if mark is not None:
                marks[day] = mark
                flows[day] = PrefixFlow(midpoints)
    return marks, flows, digest.hexdigest()


class PrefixFlow:
    def __init__(self, midpoints):
        changes = [later - earlier for earlier, later in pairwise(midpoints) if later != earlier]
        self.selection = None
        if len(changes) < 20:
            return
        move = midpoints[-1] - midpoints[0]
        skew = D(sum(1 if step > 0 else -1 for step in changes)) / len(changes)
        if (abs(skew) >= D('.35') and abs(move) / sum(map(abs, changes)) >= D('.42')
            and abs(move) / midpoints[0] >= D('.0004') and move * skew > 0):
            self.selection = abs(skew), 'buy' if move > 0 else 'sell'

    def direction(self):
        return self.selection


def by_day(signals):
    groups = defaultdict(list)
    for orders in signals.values():
        for order in orders:
            groups[order.time.date()].append(order)
    return dict(groups)


def audit(directory, scratch):
    configs = json.loads((directory / 'base.json').read_bytes())['markets']
    dates = calendar(directory / 'rates.csv', directory / 'credit.csv')
    full_marks, full_flows, prefix_marks, prefix_flows, digests = {}, {}, {}, {}, {}
    for symbol in PIPS:
        feature_file = scratch / f'{symbol}-features.csv'
        prefix_marks[symbol], prefix_flows[symbol], digests[symbol] = truncated_features(
            directory / f'{symbol}.csv', feature_file)
        full_marks[symbol], full_flows[symbol], _ = collect(
            feature_file, dict(configs[symbol], symbol=symbol))
        feature_file.unlink()
    full = by_day(generate(dates, full_marks, full_flows))
    for day in dates:
        marks = {symbol: {day: history[day]} if day in history else {}
                 for symbol, history in prefix_marks.items()}
        flows = {symbol: {day: history[day]} if day in history else {}
                 for symbol, history in prefix_flows.items()}
        if by_day(generate({day: dates[day]}, marks, flows)).get(day, []) != full.get(day, []):
            raise ValueError(f"truncation changed decisions on {day}")
    return {'checked_dates': len(dates), 'source_sha256': digests,
            'schedule': [order.__dict__ for orders in full.values() for order in orders],
            'external_data': 'Frozen input vintage shared by both paths. Publication-time eligibility unverified.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        print(json.dumps(audit(args.data, Path(directory)), default=json_value, indent=2))
