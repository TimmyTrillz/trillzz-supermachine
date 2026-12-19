"""Run the frozen cost-window candidates through the existing SUPERMACHINE router."""
import argparse
from datetime import UTC, datetime, time, timedelta
import json
from pathlib import Path

from backtest_offline import json_value
from execution_offline import D
from supermachine_costs import DEVELOPMENT, components
from supermachine_intraday import calendar, collect_marks, orders, replay_plans
from supermachine_portfolio import Archives
from supermachine_rotation import TEST, TRADED


PAIRS = ('USDJPY', 'USDCHF', 'USDCAD', 'AUDUSD', 'NZDUSD', 'USDMXN')
NAMES = ('quiet-fade', 'pullback')
PRIORITY = (*NAMES, 'weekday-cycle', 'weekend')
STOPS = {'quiet-fade': D('.0035'), 'pullback': D('.0055'), 'weekend': D('.006'),
         'weekday-cycle': D('.0035')}
TIMES = (time(7, 10), time(15, 10), time(19, 10))


def clock(day, index):
    return datetime.combine(day, TIMES[index], UTC)


def direction(name, day_index, days, observed):
    day = days[day_index]
    if name == 'quiet-fade':
        if day_index == 0 or day.weekday() == 0:
            return None
        previous = days[day_index - 1]
        marked = (clock(previous, 1), clock(previous, 2), clock(day, 0))
        exit_at = clock(day, 2)
    else:
        if day_index < 8 or day_index + 3 >= len(days):
            return None
        marked = tuple(clock(prior, 1) for prior in days[day_index - 8:day_index + 1])
        exit_at = datetime.combine(days[day_index + 3], time(15, 30), UTC)
    selected = []
    for symbol, quotes in observed.items():
        if any(mark not in quotes for mark in marked):
            continue
        levels = [(quotes[mark][1] + quotes[mark][2]) / 2 for mark in marked]
        if name == 'quiet-fade':
            earlier, late, morning = levels
            prior_move = late / earlier - 1
            overnight = morning / late - 1
            if abs(prior_move) > D('.0015') or abs(overnight) < D('.003'):
                continue
            score, buy = abs(overnight), overnight < 0
        else:
            reference, trend_mark, now = levels[0], levels[-3], levels[-1]
            trend = trend_mark / reference - 1
            rebound = now / trend_mark - 1
            if abs(trend) < D('.01') or trend * rebound >= 0 or not D('.002') <= abs(rebound) <= D('.006'):
                continue
            score, buy = abs(trend), trend > 0
        selected.append((score, symbol, 'buy' if buy else 'sell', *quotes[marked[-1]][1:]))
    if not selected:
        return None
    _, symbol, side, bid, ask = min(selected, key=lambda row: (-row[0], row[1]))
    return name, marked[-1], exit_at, symbol, side, bid, ask


def generate(archives, months, names):
    days = calendar(months)
    observed = {symbol: {} for symbol in PAIRS}
    for month in months:
        cuts = {datetime.combine(day, mark, UTC) for day in days
                if day.strftime('%Y%m') == month for mark in TIMES}
        for symbol in PAIRS:
            observed[symbol].update(collect_marks(archives.read(symbol, month), cuts))
    chosen = []
    for name in names:
        if name == 'weekday-cycle':
            chosen.extend(weekday_cycles(days, observed))
            continue
        for i in range(len(days)):
            plan = direction(name, i, days, observed)
            if plan is not None:
                chosen.append(plan)
    return days, chosen


def weekday_cycles(days, observed):
    for i, day in enumerate(days[:-1]):
        if day.weekday() not in (1, 2, 3):
            continue
        cut = clock(day, 2)
        available = {symbol: observed[symbol].get(cut) for symbol in ('USDJPY', 'USDCHF', 'USDCAD')
                     if observed[symbol].get(cut) is not None}
        if available:
            symbol, (_, bid, ask) = min(
                available.items(), key=lambda item: ((item[1][2] - item[1][1]) / sum(item[1][1:]), item[0]))
            yield 'weekday-cycle', cut, clock(days[i + 1], 0), symbol, 'buy', bid, ask


def attribute(report, config):
    for profiles in report['runs'].values():
        for profile, ledger in profiles.items():
            totals = {key: D(0) for key in ('gross_movement', 'spread', 'slippage', 'commission', 'financing', 'net')}
            mark = D(0)
            high = D(0)
            high_at = None
            for trade in ledger['trades']:
                signal = trade['signal']
                symbol = signal['symbol']
                entry, exit_quote = trade['entry_quote'], trade['exit_quote']
                market = config['markets'][symbol]
                units = trade['lots'] * D(market['contract']['units_per_lot'])
                commission = 2 * D(market['costs']['commission_per_side_per_lot']) * trade['lots']
                if profile == 'stress':
                    commission *= 2
                row = components(symbol, signal['action'], (entry['bid'], entry['ask']),
                                 (exit_quote['bid'], exit_quote['ask']), trade['entry_price'],
                                 trade['exit_price'], units, commission, trade['financing_debit'])
                if abs(row['net'] - trade['net_pnl']) > D('1e-20'):
                    raise ValueError("spread and cost attribution did not reconcile")
                trade['attribution'] = row
                for key in totals:
                    totals[key] += row[key]
                mark += trade['net_pnl']
                if mark > high:
                    high, high_at = mark, exit_quote['time']
            ledger['cost_attribution'] = totals
            ledger['peak_exit_utc'] = high_at
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--screen-file', type=Path)
    parser.add_argument('--cycle', action='store_true')
    args = parser.parse_args()
    config = json.loads((args.work / 'five-year/base.json').read_bytes())
    names = ('weekday-cycle',) if args.cycle else NAMES
    archives = Archives(args.work)
    if args.screen_file:
        screen = json.loads(args.screen_file.read_bytes())
        survivors = [name for name in names if screen['runs'][name]['stress']['pass_screen']]
        if not survivors:
            parser.error("no candidate cleared the frozen stress gate; comparison remains sealed")
        name = max(survivors, key=lambda candidate: D(screen['runs'][candidate]['stress']['measured_net_per_week']))
        days, plans = generate(archives, TEST, (name,))
        plans.extend(orders(archives, TEST, days, ('weekend',)))
        report = replay_plans(archives, config, TEST, {name: (name,), 'weekend': ('weekend',)}, days,
                              plans, screen=False, stop_fractions=STOPS, priority=PRIORITY,
                              pairs=tuple(dict.fromkeys((*PAIRS, *TRADED))))
    else:
        days, plans = generate(archives, DEVELOPMENT, names)
        report = replay_plans(archives, config, DEVELOPMENT, {name: (name,) for name in names},
                              days, plans, screen=True, stop_fractions=STOPS, priority=PRIORITY,
                              pairs=PAIRS)
    print(json.dumps(attribute(report, config), default=json_value, indent=2))
