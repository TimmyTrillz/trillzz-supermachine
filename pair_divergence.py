"""Study one-leg AUD/USD and NZD/USD relative-value entries."""
import argparse
import csv
from datetime import UTC, datetime, time, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from backtest_offline import json_value
from execution_offline import D
from portfolio_replay import input_spec, portfolio_backtest
from tick_validation import audit_ticks


SYMBOLS = ('AUDUSD', 'NZDUSD')
MARKS = (time(0, 5), time(4))
EXIT = time(8)
MIN_DIVERGENCE = D('0.0010')
MAX_SPREAD = D('0.00015')
STOP_DISTANCE = D('0.0022')
MAX_MARK_AGE = timedelta(seconds=90)


def session_marks(path, config):
    snapshots = {}

    def observe(timestamp, bid, ask):
        if not D(0) < ask - bid <= MAX_SPREAD:
            return
        for mark in MARKS:
            boundary = datetime.combine(timestamp.date(), mark, UTC)
            if timedelta(0) < boundary - timestamp <= MAX_MARK_AGE:
                snapshots[timestamp.date(), mark] = (bid, ask)

    report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                         extreme_spread=D(config['extreme_spread']),
                         gap_seconds=config['gap_seconds'], on_quote=observe)
    if not report['structurally_valid']:
        raise ValueError(f"quote audit failed: {report}")
    return snapshots, report['sha256']


def choose(day, snapshots):
    quote_at_end = {}
    changes = {}
    for symbol in SYMBOLS:
        opening = snapshots[symbol].get((day, MARKS[0]))
        ending = snapshots[symbol].get((day, MARKS[1]))
        if opening is None or ending is None:
            return None
        changes[symbol] = sum(ending) / sum(opening) - 1
        quote_at_end[symbol] = ending
    low, high = sorted(SYMBOLS, key=changes.get)
    if changes[high] - changes[low] < MIN_DIVERGENCE:
        return None
    if changes[low] > 0:
        return low, 'buy', quote_at_end[low][1] - STOP_DISTANCE
    if changes[high] < 0:
        return high, 'sell', quote_at_end[high][0] + STOP_DISTANCE
    return None


def study(quote_paths, settings_file):
    quotes = dict(quote_paths)
    settings = json.loads(Path(settings_file).read_bytes(), parse_float=D)
    if set(quotes) != set(SYMBOLS) or len(quote_paths) != len(SYMBOLS):
        raise ValueError("supply exactly AUDUSD and NZDUSD")
    snapshots = {}
    hashes = {}
    for symbol in SYMBOLS:
        market = settings['markets'][symbol]
        if market['signal_zone'] != 'UTC' or D(market['contract']['tick_size']) != D('0.00001'):
            raise ValueError("the study requires UTC signals and a 0.00001 price tick")
        snapshots[symbol], hashes[symbol] = session_marks(quotes[symbol], market)
    dates = sorted({day for day, _ in snapshots[SYMBOLS[0]] if day.weekday() < 5})
    signals = {symbol: [] for symbol in SYMBOLS}
    for day in dates:
        action = choose(day, snapshots)
        if action is not None:
            symbol, side, stop = action
            signals[symbol].extend((
                (datetime.combine(day, MARKS[1], UTC).isoformat(), side, format(stop, 'f')),
                (datetime.combine(day, EXIT, UTC).isoformat(), 'close', ''),
            ))
    with TemporaryDirectory() as directory:
        strategies = []
        for symbol in SYMBOLS:
            path = Path(directory) / f'{symbol}.csv'
            with path.open('w', encoding='utf-8', newline='') as output:
                writer = csv.writer(output)
                writer.writerow(('timestamp', 'action', 'stop'))
                writer.writerows(signals[symbol])
            strategies.append((f'divergence-{symbol}', symbol, path))
        report = portfolio_backtest(quote_paths, strategies, settings_file)
    if any(report['quote_audit'][symbol]['sha256'] != hashes[symbol] for symbol in SYMBOLS):
        raise ValueError("quotes changed between decision and execution")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', action='append', type=input_spec, required=True)
    parser.add_argument('--settings', required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(study(args.quotes, args.settings), default=json_value, indent=2))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
