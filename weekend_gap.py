"""Study one weekly gap reversion across four USD currency pairs."""
import argparse
import csv
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from backtest_offline import json_value
from execution_offline import D
from portfolio_replay import input_spec, portfolio_backtest, quote_events
from tick_validation import audit_ticks


PIPS = {'AUDUSD': D('.0001'), 'NZDUSD': D('.0001'),
        'USDJPY': D('.01'), 'USDCHF': D('.0001')}
FRIDAY_MARK = time(20)
MONDAY_MARK = time(0, 20)
TIME_EXIT = time(7)


@dataclass(frozen=True)
class Candidate:
    symbol: str
    action: str
    stop: D
    target: D
    gap: D


def choose_gap(friday, monday):
    candidates = []
    for symbol, pip in PIPS.items():
        if symbol not in friday or symbol not in monday:
            continue
        midpoint = sum(friday[symbol]) / 2
        bid, ask = monday[symbol]
        if midpoint - ask >= 8 * pip:
            candidates.append(Candidate(symbol, 'buy', ask - 25 * pip,
                                        midpoint, (midpoint - ask) / midpoint))
        elif bid - midpoint >= 8 * pip:
            candidates.append(Candidate(symbol, 'sell', bid + 25 * pip,
                                        midpoint, (bid - midpoint) / midpoint))
    return min(candidates, key=lambda c: (-c.gap, c.symbol), default=None)


def marks(path, symbol, config):
    by_week = {}
    pip = PIPS[symbol]
    friday_first = time(19, 57)
    monday_first = time(0, 19)

    def observe(timestamp, bid, ask):
        weekday = timestamp.weekday()
        clock = timestamp.time()
        if weekday == 4 and friday_first <= clock < FRIDAY_MARK:
            week_date = timestamp.date() + timedelta(days=3)
            label = 'friday'
        elif weekday == 0 and monday_first <= clock < MONDAY_MARK:
            week_date = timestamp.date()
            label = 'monday'
        else:
            return
        if D(0) < ask - bid <= D('2.5') * pip:
            by_week.setdefault(week_date, {})[label] = (bid, ask)

    report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                         extreme_spread=D(config['extreme_spread']),
                         gap_seconds=config['gap_seconds'], on_quote=observe)
    if not report['structurally_valid']:
        raise ValueError(f"{symbol} quote audit failed: {report}")
    return by_week, report['sha256']


def exits(path, symbol, zone, candidates):
    target_times = {}
    for stamp, _, bid, ask in quote_events(path, symbol, zone):
        day = stamp.date()
        candidate = candidates.get(day)
        if candidate is None or day in target_times or not MONDAY_MARK < stamp.time() < TIME_EXIT:
            continue
        if bid == ask:
            continue
        reached = bid >= candidate.target if candidate.action == 'buy' else ask <= candidate.target
        if reached:
            target_times[day] = stamp
    return target_times


def study(quote_paths, settings_path):
    paths = dict(quote_paths)
    if paths.keys() != PIPS.keys() or len(quote_paths) != len(PIPS):
        raise ValueError("supply exactly AUDUSD, NZDUSD, USDJPY and USDCHF")
    settings = json.loads(Path(settings_path).read_bytes(), parse_float=D)
    weekend_marks = {}
    hashes = {}
    days = set()
    for symbol, pip in PIPS.items():
        config = settings['markets'][symbol]
        if config['signal_zone'] != 'UTC' or D(config['contract']['tick_size']) != pip / 10:
            raise ValueError(f"{symbol} requires UTC signals and a tenth-pip tick size")
        weekend_marks[symbol], hashes[symbol] = marks(paths[symbol], symbol, config)
        days.update(weekend_marks[symbol])

    selected = {symbol: {} for symbol in PIPS}
    for day in sorted(days):
        values = {key: {symbol: by_week[day][key] for symbol, by_week in weekend_marks.items()
                        if day in by_week and key in by_week[day]}
                  for key in ('friday', 'monday')}
        candidate = choose_gap(values['friday'], values['monday'])
        if candidate is not None:
            selected[candidate.symbol][day] = candidate

    with TemporaryDirectory() as directory:
        strategies = []
        for symbol in PIPS:
            path = Path(directory) / f'{symbol}.csv'
            candidates = selected[symbol]
            zone = ZoneInfo(settings['markets'][symbol]['quote_zone'])
            target_times = exits(paths[symbol], symbol, zone, candidates) if candidates else {}
            with path.open('w', encoding='ascii', newline='') as output:
                writer = csv.writer(output)
                writer.writerow(('timestamp', 'action', 'stop'))
                for day, candidate in candidates.items():
                    start = datetime.combine(day, MONDAY_MARK, UTC)
                    end = target_times.get(day, datetime.combine(day, TIME_EXIT, UTC))
                    writer.writerow((start.isoformat(), candidate.action, format(candidate.stop, 'f')))
                    writer.writerow((end.isoformat(), 'close', ''))
            strategies.append((f'gap-{symbol}', symbol, path))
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
