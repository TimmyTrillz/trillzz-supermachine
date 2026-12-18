"""Test three macro-informed FX strategies with two position-sizing policies."""
import argparse
from bisect import bisect_right
import csv
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import hashlib
import heapq
import json
from pathlib import Path
from statistics import mean, stdev
from zoneinfo import ZoneInfo

from backtest_offline import json_value, replay_settings
from execution_offline import D
from long_horizon_study import phase_screen
from multi_year_study import PIPS as CORE_PIPS, spread_bps
from nzd_weekly_trend import rollovers
from portfolio_replay import NamedSignal, PortfolioReplay, input_spec, quote_events
from tick_validation import audit_ticks


PIPS = {**CORE_PIPS, 'USDMXN': D('.0001'), 'USDZAR': D('.0001')}
COT_CODES = {'232741': 'AUDUSD', '112741': 'NZDUSD', '097741': 'USDJPY',
             '092741': 'USDCHF', '090741': 'USDCAD', '095741': 'USDMXN',
             '122741': 'USDZAR'}
CYCLICAL = ('AUDUSD', 'NZDUSD', 'USDMXN', 'USDZAR')
START = date(2022, 10, 1)
END = date(2026, 10, 1)
ENTRY = time(15, 30)
EXIT = time(16)
STRATEGIES = ('crowding', 'treasury-curve', 'equity-reversal')
STOP_FRACTIONS = {'crowding': D('.0025'), 'treasury-curve': D('.0020'),
                  'equity-reversal': D('.0025')}


class PersistentExitReplay(PortfolioReplay):
    def expire(self, timestamp):
        if self.pending is not None and self.pending.action == 'close' and self.position is not None:
            return
        super().expire(timestamp)

    def receive(self, signal):
        if (self.position is not None and self.pending is not None
            and self.pending.action == signal.action == 'close'
            and (self.pending.strategy, self.pending.symbol) == (signal.strategy, signal.symbol)):
            return
        super().receive(signal)

    def close(self, quote, price, reason, signal_time=None):
        super().close(quote, price, reason, signal_time)
        trade = self.trades[-1]
        units = rollovers(trade['entry_quote']['time'], quote.time)
        debit = units * 2 * self.costs.commission_per_side_per_lot * trade['lots']
        previous = trade['net_pnl']
        trade['modeled_financing'] = debit
        trade['net_pnl'] -= debit
        self.balance -= debit
        self.realized_losses += max(D(0), -trade['net_pnl']) - max(D(0), -previous)


def read_series(path, columns):
    rows = {}
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            values = [row[column].strip() for column in columns]
            if all(raw and raw != '.' for raw in values):
                numbers = tuple(map(D, values))
                if all(value.is_finite() and value > 0 for value in numbers):
                    rows[date.fromisoformat(row['observation_date'])] = numbers
    return sorted(rows.items())


def read_cot(path):
    data = {symbol: {} for symbol in COT_CODES.values()}
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            symbol = COT_CODES.get(row['cftc_contract_market_code'])
            if symbol is None:
                continue
            interest = D(row['open_interest_all'])
            if interest <= 0:
                continue
            net = D(row['noncomm_positions_long_all']) - D(row['noncomm_positions_short_all'])
            data[symbol][date.fromisoformat(row['report_date_as_yyyy_mm_dd'][:10])] = net / interest
    if any(len(rows) < 27 for rows in data.values()):
        raise ValueError("futures-positioning history is incomplete")
    return {symbol: sorted(values.items()) for symbol, values in data.items()}


def eligible_tail(day, dates, values, length, *, lag=3, max_age=8):
    end = bisect_right(dates, day - timedelta(days=lag))
    if end < length or dates[end - 1] < day - timedelta(days=max_age):
        return ()
    return values[end - length:end]


def crowding_directions(day, histories):
    ranked = []
    for symbol, (dates, values) in histories.items():
        sample = eligible_tail(day, dates, values, 27, lag=60, max_age=70)
        if not sample:
            continue
        reference = sample[:-1]
        deviation = stdev(reference)
        if deviation > 0:
            zscore = (sample[-1] - mean(reference)) / deviation
            if abs(zscore) >= D('1.75'):
                ranked.append((symbol, zscore))
    return [(symbol, zscore > 0) for symbol, zscore in
            sorted(ranked, key=lambda item: (-abs(item[1]), item[0]))]


def treasury_direction(sample):
    if len(sample) < 6:
        return None
    short_change = sample[-1][0] - sample[0][0]
    long_change = sample[-1][1] - sample[0][1]
    curve_change = short_change - long_change
    if short_change >= D('.12') and curve_change >= D('.06'):
        return True
    if short_change <= D('-.12') and curve_change <= D('-.06'):
        return False
    return None


def equity_direction(sample):
    if len(sample) < 7:
        return None
    previous = sample[-2][0] / sample[0][0] - 1
    latest = sample[-1][0] / sample[-2][0] - 1
    if previous <= D('-.03') and latest >= D('.005'):
        return False
    if previous >= D('.03') and latest <= D('-.005'):
        return True
    return None


def schedule(rates_path, equity_path, cot_path):
    rates_days, rates = zip(*read_series(rates_path, ('DGS2', 'DGS10')))
    equity_days, equity = zip(*read_series(equity_path, ('SP500',)))
    histories = {symbol: tuple(zip(*values)) for symbol, values in read_cot(cot_path).items()}
    calendar = {}
    day = START
    while day < END:
        rules = {}
        if day.weekday() < 5:
            if day.weekday() == 0:
                crowding = crowding_directions(day, histories)
                if crowding:
                    rules['crowding'] = crowding
            treasury = treasury_direction(eligible_tail(day, rates_days, rates, 6))
            if treasury is not None:
                rules['treasury-curve'] = [(symbol, treasury) for symbol in PIPS]
            reversal = equity_direction(eligible_tail(day, equity_days, equity, 7))
            if reversal is not None:
                rules['equity-reversal'] = [(symbol, reversal) for symbol in CYCLICAL]
        if rules:
            calendar[day] = rules
        day += timedelta(days=1)
    return calendar


def choose(name, candidates, quotes):
    usable = [(symbol, long_usd) for symbol, long_usd in candidates if symbol in quotes]
    if not usable:
        return None
    if name == 'crowding':
        symbol, long_usd = usable[0]
    else:
        symbol, long_usd = min(usable, key=lambda item: (spread_bps(quotes[item[0]]), item[0]))
    return symbol, 'buy' if long_usd == symbol.startswith('USD') else 'sell'


def generate(calendar, observed):
    signals = {name: [] for name in STRATEGIES}
    for day, scheduled in calendar.items():
        quotes = {symbol: marks[day] for symbol, marks in observed.items() if day in marks}
        for name, candidates in scheduled.items():
            decision = choose(name, candidates, quotes)
            if decision is None:
                continue
            symbol, side = decision
            bid, ask = quotes[symbol]
            distance = max(15 * PIPS[symbol], STOP_FRACTIONS[name] * (bid + ask) / 2)
            raw = ask - distance if side == 'buy' else bid + distance
            tick = PIPS[symbol] / 10
            rounding = ROUND_FLOOR if side == 'buy' else ROUND_CEILING
            stop = (raw / tick).to_integral_value(rounding=rounding) * tick
            signals[name].extend((NamedSignal(datetime.combine(day, ENTRY, UTC),
                                             side, stop, name, symbol),
                                  NamedSignal(datetime.combine(day, EXIT, UTC),
                                             'close', None, name, symbol)))
    return signals


def fill_quotes(quote_paths, market_settings, replays, after=None, *, server_zone=UTC):
    streams = [quote_events(path, symbol, ZoneInfo(market_settings[symbol][0]['quote_zone']))
               for symbol, path in quote_paths]
    for timestamp, symbol, bid, ask in heapq.merge(*streams, key=lambda tick: (tick[0], tick[1])):
        if after is not None and timestamp.astimezone(server_zone).date() <= after:
            continue
        for replay in replays:
            owner = replay.position.signal if replay.position is not None else replay.pending
            if (symbol not in replay.coverage or (owner is not None and owner.symbol == symbol)
                or (replay.signals and replay.signals[0].time < timestamp)):
                replay.on_market_quote(timestamp, symbol, bid, ask)


def second_phase(quote_paths, group, markets, names, account, first_phase_date,
                 replay_type=None):
    reset_day = date.fromisoformat(first_phase_date)
    server_zone = ZoneInfo(account['server_zone'])
    remaining = [signal for signal in group if signal.time.astimezone(server_zone).date() > reset_day]
    replay = (replay_type or PortfolioReplay)(remaining, markets, names=names, account=account)
    fill_quotes(quote_paths, markets, (replay,), after=reset_day, server_zone=server_zone)
    balance = D(0)
    dates = set()
    for trade in replay.trades:
        day = trade['exit_quote']['time'].astimezone(server_zone).date()
        dates.add(trade['entry_quote']['time'].astimezone(server_zone).date())
        balance += trade['net_pnl']
        if len(dates) >= 2 and balance >= D(200):
            return day.isoformat()
    return None


def study(quote_paths, settings_path, rates_path, equity_path, cot_path, *,
          execution_paths=(), persistent_exit=False, only=None):
    calendar = schedule(rates_path, equity_path, cot_path)
    settings = json.loads(Path(settings_path).read_bytes())
    paths = dict(quote_paths)
    if paths.keys() != PIPS.keys() or len(quote_paths) != len(PIPS):
        raise ValueError("supply exactly the nine quote feeds")
    base = {}
    stressed = {}
    reports = {}
    execution_reports = {}
    observed = {}
    for symbol, path in quote_paths:
        config = dict(settings['markets'][symbol], symbol=symbol, account_currency='USD')
        base[symbol] = replay_settings(json.dumps(config).encode())
        costs = config['costs']
        doubled = dict(costs, slip_ticks=2 * costs['slip_ticks'],
                       commission_per_side_per_lot=str(2 * D(costs['commission_per_side_per_lot'])))
        stressed[symbol] = replay_settings(json.dumps(dict(config, costs=doubled)).encode())
        observed[symbol] = {}

        def observe(timestamp, bid, ask):
            if (timestamp.date() in calendar and time(15, 29) <= timestamp.time() < ENTRY
                and bid < ask and spread_bps((bid, ask)) <= 4):
                observed[symbol][timestamp.date()] = bid, ask

        report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                             extreme_spread=D(config['extreme_spread']),
                             gap_seconds=config['gap_seconds'], on_quote=observe)
        if not report['structurally_valid']:
            raise ValueError(f"{symbol} quote audit failed: {report}")
        reports[symbol] = report
    supplements = dict(execution_paths)
    if len(supplements) != len(execution_paths) or not supplements.keys() <= paths.keys():
        raise ValueError("execution quote overrides must be unique configured markets")
    signals = generate(calendar, observed)
    combined = sorted((signal for group in signals.values() for signal in group),
                      key=lambda signal: signal.time)
    groups = {only: signals[only]} if only else {**signals, 'combined': combined}
    traded_symbols = {signal.symbol for group in groups.values() for signal in group}
    for symbol, path in execution_paths:
        if symbol not in traded_symbols:
            continue
        config = base[symbol][0]
        report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                             extreme_spread=D(config['extreme_spread']),
                             gap_seconds=config['gap_seconds'])
        if not report['structurally_valid']:
            raise ValueError(f"{symbol} execution quote audit failed: {report}")
        execution_reports[symbol] = report
    real_execution = [(symbol, supplements.get(symbol, path)) for symbol, path in quote_paths
                      if symbol in traded_symbols]
    accounts = {
        'fixed': settings['account_model'],
        'risk-sized': dict(settings['account_model'], notional_limit='4000', size_to_risk=True,
                           free_margin='300'),
    }
    replay_type = PersistentExitReplay if persistent_exit else PortfolioReplay
    replays = {
        (name, size, cost): replay_type(
            group, markets, names=STRATEGIES if name == 'combined' else [name], account=account)
        for name, group in groups.items() for size, account in accounts.items()
        for cost, markets in (('baseline', base), ('stress', stressed))
    }
    fill_quotes(real_execution, base, replays.values())
    runs = {}
    for (name, size, cost), replay in replays.items():
        status = replay.result()
        phases = phase_screen(status['trades'], server_zone=replay.server_zone)
        if phases['phase_one_hit'] is not None:
            phases['phase_two_hit'] = second_phase(
                real_execution, groups[name], base if cost == 'baseline' else stressed,
                STRATEGIES if name == 'combined' else [name], accounts[size],
                phases['phase_one_hit'], replay_type)
        runs.setdefault(name, {}).setdefault(size, {})[cost] = {**status, **phases}
    for symbol, path in quote_paths:
        with Path(path).open('rb') as raw:
            if hashlib.file_digest(raw, 'sha256').hexdigest() != reports[symbol]['sha256']:
                raise ValueError(f"{symbol} quotes changed during replay")
    for symbol, path in execution_paths:
        if symbol not in execution_reports:
            continue
        with Path(path).open('rb') as raw:
            if hashlib.file_digest(raw, 'sha256').hexdigest() != execution_reports[symbol]['sha256']:
                raise ValueError(f"{symbol} supplemental execution quotes changed during replay")
    return {'quote_audit': reports, 'execution_quote_audit': execution_reports,
            'persistent_exit': persistent_exit, 'scheduled_days': len(calendar), 'runs': runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', action='append', type=input_spec, required=True)
    parser.add_argument('--execution-quotes', action='append', type=input_spec, default=[])
    parser.add_argument('--persistent-exit', action='store_true')
    parser.add_argument('--only', choices=STRATEGIES)
    for field in ('settings', 'rates', 'equity', 'cot'):
        parser.add_argument(f'--{field}', required=True)
    args = parser.parse_args()
    try:
        result = study(args.quotes, args.settings, args.rates, args.equity, args.cot,
                       execution_paths=args.execution_quotes, persistent_exit=args.persistent_exit,
                       only=args.only)
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
