"""Study USD momentum after scheduled U.S. inflation and jobs releases."""
import argparse
import csv
from datetime import UTC, date, datetime, time, timedelta
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from backtest_offline import json_value
from execution_offline import D
from portfolio_replay import input_spec, portfolio_backtest
from tick_validation import audit_ticks
from weekend_gap import PIPS


NEW_YORK = ZoneInfo('America/New_York')
RELEASES = tuple(date.fromisoformat(day) for day in (
    '2026-04-03', '2026-04-10', '2026-05-08', '2026-05-12', '2026-06-05',
    '2026-06-10', '2026-07-02', '2026-07-14', '2026-08-07', '2026-08-12',
    '2026-09-04', '2026-09-11',
))
RELEASE = time(8, 30)
ENTRY = time(8, 45)
EXIT = time(10, 45)


def choose_release(prices):
    changes = {}
    for symbol, (before, after) in prices.items():
        first = sum(before)
        last = sum(after)
        ratio = last / first if symbol.startswith('USD') else first / last
        changes[symbol] = ratio - 1
    if len(changes) < 3:
        return None
    consensus = median(changes.values())
    if abs(consensus) < D('.0010'):
        return None
    aligned = [symbol for symbol, change in changes.items() if change * consensus > 0]
    if len(aligned) < 3:
        return None

    def relative_spread(symbol):
        bid, ask = prices[symbol][1]
        return (ask - bid) / (ask + bid), symbol

    symbol = min(aligned, key=relative_spread)
    buy_pair = (consensus > 0) == symbol.startswith('USD')
    bid, ask = prices[symbol][1]
    distance = 35 * PIPS[symbol]
    return symbol, 'buy' if buy_pair else 'sell', ask - distance if buy_pair else bid + distance


def marks(path, symbol, config):
    observed = {}
    dates = set(RELEASES)
    pip = PIPS[symbol]

    def observe(timestamp, bid, ask):
        local = timestamp.astimezone(NEW_YORK)
        clock = local.time()
        if local.date() not in dates or not D(0) < ask - bid <= D('2.5') * pip:
            return
        if time(8, 29, 30) <= clock < RELEASE:
            observed[local.date(), RELEASE] = bid, ask
        elif time(8, 44, 30) <= clock < ENTRY:
            observed[local.date(), ENTRY] = bid, ask

    report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                         extreme_spread=D(config['extreme_spread']),
                         gap_seconds=config['gap_seconds'], on_quote=observe)
    if not report['structurally_valid']:
        raise ValueError(f"{symbol} quote audit failed: {report}")
    return observed, report['sha256']


def study(quote_paths, settings_path):
    paths = dict(quote_paths)
    if paths.keys() != PIPS.keys() or len(quote_paths) != len(PIPS):
        raise ValueError("supply exactly AUDUSD, NZDUSD, USDJPY and USDCHF")
    settings = json.loads(Path(settings_path).read_bytes())
    snapshots = {}
    hashes = {}
    for symbol, pip in PIPS.items():
        config = settings['markets'][symbol]
        if config['signal_zone'] != 'UTC' or D(config['contract']['tick_size']) != pip / 10:
            raise ValueError(f"{symbol} requires UTC signals and a tenth-pip tick size")
        snapshots[symbol], hashes[symbol] = marks(paths[symbol], symbol, config)

    signals = {symbol: [] for symbol in PIPS}
    for day in RELEASES:
        prices = {symbol: (values[day, RELEASE], values[day, ENTRY])
                  for symbol, values in snapshots.items()
                  if (day, RELEASE) in values and (day, ENTRY) in values}
        decision = choose_release(prices)
        if decision is None:
            continue
        symbol, side, stop = decision
        start = datetime.combine(day, ENTRY, NEW_YORK).astimezone(UTC)
        end = datetime.combine(day, EXIT, NEW_YORK).astimezone(UTC)
        signals[symbol].extend(((start.isoformat(), side, format(stop, 'f')),
                                (end.isoformat(), 'close', '')))
    with TemporaryDirectory() as directory:
        strategies = []
        for symbol in PIPS:
            path = Path(directory) / f'{symbol}.csv'
            with path.open('w', encoding='ascii', newline='') as output:
                writer = csv.writer(output)
                writer.writerow(('timestamp', 'action', 'stop'))
                writer.writerows(signals[symbol])
            strategies.append((f'release-{symbol}', symbol, path))
        result = portfolio_backtest(quote_paths, strategies, settings_path)
    if any(result['quote_audit'][symbol]['sha256'] != hashes[symbol] for symbol in PIPS):
        raise ValueError("quotes changed between decision and execution")
    return result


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
