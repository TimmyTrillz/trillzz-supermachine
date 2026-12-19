"""Compare quote imbalance, policy-rate divergence, and credit stress in FX."""
import argparse
from bisect import bisect_right
import csv
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from backtest_offline import json_value, replay_settings
from execution_offline import D
from four_year_study import (PIPS as PRIOR_PIPS, PersistentExitReplay, eligible_tail,
                             fill_quotes, read_series, second_phase)
from long_horizon_study import phase_screen
from multi_year_study import copy_window, midpoint, spread_bps
from portfolio_replay import NamedSignal, input_spec
from tick_validation import audit_ticks


PIPS = {**PRIOR_PIPS, 'EURUSD': D('.0001')}
CCY = {'AUDUSD': 'AU', 'NZDUSD': 'NZ', 'USDJPY': 'JP', 'USDCHF': 'CH',
       'USDCAD': 'CA', 'USDNOK': 'NO', 'USDMXN': 'MX', 'USDZAR': 'ZA', 'EURUSD': 'XM'}
START = date(2021, 10, 1)
END = date(2026, 10, 1)
ENTRY = time(15, 10)
EXIT = time(15, 30)
STRATEGIES = ('quote-imbalance', 'policy-divergence', 'credit-spread')


@dataclass
class QuoteFlow:
    last: D | None = None
    start: D | None = None
    changes: int = 0
    signed_updates: int = 0
    travel: D = D(0)

    def observe(self, price):
        if self.last is None:
            self.start = self.last = price
        elif price != self.last:
            self.signed_updates += 1 if price > self.last else -1
            self.changes += 1
            self.travel += abs(price - self.last)
            self.last = price

    def direction(self):
        if self.changes < 20 or self.travel == 0:
            return None
        move = self.last - self.start
        skew = D(self.signed_updates) / self.changes
        if (abs(skew) < D('.35') or abs(move) / self.travel < D('.42')
            or abs(move) / self.start < D('.0004') or move * skew <= 0):
            return None
        return abs(skew), 'buy' if move > 0 else 'sell'


def read_rates(path):
    markets = {}
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            raw = row['rate'].strip()
            if not raw or raw == '.':
                continue
            value = D(raw)
            if value.is_finite():
                markets.setdefault(row['currency'], {})[date.fromisoformat(row['date'])] = value
    if not {'US', *CCY.values()} <= markets.keys():
        raise ValueError("central bank data are missing one or more required areas")
    return {currency: tuple(zip(*sorted(values.items()))) for currency, values in markets.items()}


def last_rate(history, day):
    dates, values = history
    index = bisect_right(dates, day) - 1
    if index < 0 or dates[index] < day - timedelta(days=31):
        return None
    return values[index]


def policy_choices(day, histories):
    now = day - timedelta(days=10)
    prior = day - timedelta(days=100)
    usd_now, usd_before = (last_rate(histories['US'], mark) for mark in (now, prior))
    candidates = []
    if usd_now is None or usd_before is None:
        return candidates
    for symbol, region in CCY.items():
        foreign_now, foreign_before = (last_rate(histories[region], mark) for mark in (now, prior))
        if foreign_now is None or foreign_before is None:
            continue
        diff = foreign_now - usd_now
        earlier = foreign_before - usd_before
        if abs(diff) >= 1 and abs(diff) - abs(earlier) >= D('.25') and diff * earlier >= 0:
            buy_pair = (diff > 0) == symbol.endswith('USD')
            candidates.append((symbol, abs(diff), 'buy' if buy_pair else 'sell'))
    return sorted(candidates, key=lambda candidate: (-candidate[1], candidate[0]))


def calendar(rates_path, credit_path):
    histories = read_rates(rates_path)
    credit_days, credit = zip(*read_series(credit_path, ('BAA10Y',)))
    dates = {}
    day = START
    while day < END:
        flow = day.weekday() in (0, 2, 4)
        policy = policy_choices(day, histories) if day.weekday() == 2 and day.day <= 7 else []
        credit_choices = []
        if day.weekday() in (1, 3):
            sample = eligible_tail(day, credit_days, credit, 11)
            if sample:
                change = sample[-1][0] - sample[0][0]
                if change >= D('.20'):
                    credit_choices = [('USDJPY', 'sell'), ('USDCHF', 'sell')]
                elif change <= D('-.20'):
                    credit_choices = [('AUDUSD', 'buy'), ('NZDUSD', 'buy'),
                                      ('USDMXN', 'sell'), ('USDZAR', 'sell')]
        if flow or policy or credit_choices:
            dates[day] = flow, policy, credit_choices
        day += timedelta(days=1)
    return dates


def feature_cut(day, clock):
    return b'09:59' <= clock < b'10:10'


def collect(path, config):
    quotes = {}
    flows = {}

    def observe(timestamp, bid, ask):
        if bid >= ask or spread_bps((bid, ask)) > 3:
            return
        day = timestamp.date()
        clock = timestamp.time()
        if time(15) <= clock < ENTRY:
            flows.setdefault(day, QuoteFlow()).observe(midpoint((bid, ask)))
        if time(15, 9) <= clock < ENTRY:
            quotes[day] = bid, ask

    report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                         extreme_spread=D(config['extreme_spread']),
                         gap_seconds=config['gap_seconds'], on_quote=observe)
    if not report['structurally_valid']:
        raise ValueError(f"{config['symbol']} decision quote audit failed: {report}")
    return quotes, flows, report


def generate(dates, marks, flows):
    signals = {name: [] for name in STRATEGIES}
    for day, (flow, policy, credit) in dates.items():
        available = {symbol: history[day] for symbol, history in marks.items() if day in history}
        orders = {}
        if flow:
            flow_signals = {symbol: flows[symbol][day].direction()
                            for symbol in available if day in flows[symbol]}
            qualified = [symbol for symbol, signal in flow_signals.items() if signal is not None]
            if qualified:
                pair = min(qualified, key=lambda symbol: (-flow_signals[symbol][0], symbol))
                orders['quote-imbalance'] = pair, flow_signals[pair][1]
        for symbol, _, action in policy:
            if symbol in available:
                orders['policy-divergence'] = symbol, action
                break
        credit_candidates = [(symbol, action) for symbol, action in credit if symbol in available]
        if credit_candidates:
            orders['credit-spread'] = min(
                credit_candidates, key=lambda pair: (spread_bps(available[pair[0]]), pair[0]))
        for name, (symbol, action) in orders.items():
            bid, ask = available[symbol]
            distance = max(15 * PIPS[symbol], D('.0025') * midpoint((bid, ask)))
            raw = ask - distance if action == 'buy' else bid + distance
            tick = PIPS[symbol] / 10
            rounding = ROUND_FLOOR if action == 'buy' else ROUND_CEILING
            stop = (raw / tick).to_integral_value(rounding=rounding) * tick
            signals[name].extend((NamedSignal(datetime.combine(day, ENTRY, UTC),
                                             action, stop, name, symbol),
                                  NamedSignal(datetime.combine(day, EXIT, UTC),
                                             'close', None, name, symbol)))
    return signals


def run(paths, config, rates_path, credit_path, scratch):
    dates = calendar(rates_path, credit_path)
    marks, flows, audits, fingerprints = {}, {}, {}, {}
    markets = config['markets']
    for symbol, path in paths:
        market = dict(markets[symbol], symbol=symbol)
        feature_path = scratch / f'{symbol}-features.csv'
        fingerprints[symbol] = copy_window(path, feature_path, feature_cut)
        marks[symbol], flows[symbol], audits[symbol] = collect(feature_path, market)
    signals = generate(dates, marks, flows)
    combined = sorted((signal for group in signals.values() for signal in group),
                      key=lambda signal: signal.time)
    groups = {**signals, 'combined': combined}
    execution_days = {symbol: {signal.time.date().isoformat().encode()
                               for signal in combined if signal.symbol == symbol}
                      for symbol in PIPS}
    execution_paths, execution_reports = [], {}
    for symbol, path in paths:
        eligible = execution_days[symbol]
        if not eligible:
            continue
        destination = scratch / f'{symbol}-execution.csv'
        digest = copy_window(path, destination,
                             lambda day, clock: day in eligible and clock >= b'10:09')
        if digest != fingerprints[symbol]:
            raise ValueError(f"{symbol} source changed between decisions and fills")
        market = markets[symbol]
        report = audit_ticks(destination, source=market['source'], zone_name=market['quote_zone'],
                             extreme_spread=D(market['extreme_spread']),
                             gap_seconds=market['gap_seconds'])
        if not report['structurally_valid']:
            raise ValueError(f"{symbol} execution quote audit failed: {report}")
        execution_paths.append((symbol, destination))
        execution_reports[symbol] = report
    baseline = {symbol: replay_settings(json.dumps(dict(market, symbol=symbol,
                                                        account_currency='USD')).encode())
                for symbol, market in markets.items()}
    stress = {}
    for name, market in markets.items():
        costs = market['costs']
        doubled = dict(costs, slip_ticks=costs['slip_ticks'] * 2,
                       commission_per_side_per_lot=str(D(costs['commission_per_side_per_lot']) * 2))
        stress[name] = replay_settings(json.dumps(dict(
            market, symbol=name, account_currency='USD', costs=doubled)).encode())
    accounts = {
        'fixed': config['account_model'],
        'risk-sized': dict(config['account_model'], notional_limit='4000', size_to_risk=True,
                           free_margin='300'),
    }
    profiles = {'baseline': baseline, 'stress': stress}
    replays = {}
    for name, group in groups.items():
        names = STRATEGIES if name == 'combined' else [name]
        for account_name, account in accounts.items():
            for profile, settings in profiles.items():
                replays[name, account_name, profile] = PersistentExitReplay(
                    group, settings, names=names, account=account)
    fill_quotes(execution_paths, baseline, replays.values())
    results = {}
    for (name, account_name, profile), replay in replays.items():
        record = replay.result()
        phase = phase_screen(record['trades'], server_zone=replay.server_zone)
        if phase['phase_one_hit']:
            phase['phase_two_hit'] = second_phase(
                execution_paths, groups[name], profiles[profile],
                STRATEGIES if name == 'combined' else [name], accounts[account_name],
                phase['phase_one_hit'], PersistentExitReplay)
        results.setdefault(name, {}).setdefault(account_name, {})[profile] = {**record, **phase}
    return {'scheduled_dates': len(dates), 'feature_quote_audit': audits,
            'execution_quote_audit': execution_reports, 'source_sha256': fingerprints,
            'runs': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', action='append', type=input_spec, required=True)
    for field in ('settings', 'rates', 'credit'):
        parser.add_argument(f'--{field}', required=True)
    args = parser.parse_args()
    try:
        config = json.loads(Path(args.settings).read_bytes())
        if dict(args.quotes).keys() != PIPS.keys() or len(args.quotes) != len(PIPS):
            raise ValueError("supply all ten distinct currency-pair files")
        if config['markets'].keys() != PIPS.keys() or any(
            market['quote_zone'] != 'Etc/GMT+5' for market in config['markets'].values()
        ):
            raise ValueError("configure all markets with the HistData fixed UTC−05:00 clock")
        with TemporaryDirectory() as directory:
            result = run(args.quotes, config, args.rates, args.credit, Path(directory))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
