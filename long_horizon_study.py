"""Compare three fixed FX hypotheses on one year of public bid/ask data."""
import argparse
from bisect import bisect_right
import calendar
import csv
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import hashlib
import heapq
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from backtest_offline import json_value, replay_settings
from execution_offline import D
from portfolio_replay import NamedSignal, PortfolioReplay, input_spec, quote_events
from tick_validation import audit_ticks


PIPS = {'AUDUSD': D('.0001'), 'NZDUSD': D('.0001'), 'USDJPY': D('.01'),
        'USDCHF': D('.0001'), 'USDCAD': D('.0001')}
LONDON = ZoneInfo('Europe/London')
SEASON_MARK = time(15, 20)
FIX_BEFORE = time(15, 30)
FIX_AFTER = time(16, 5)
OIL_MARK = time(14, 45)
MARKS = (OIL_MARK, SEASON_MARK, FIX_BEFORE, FIX_AFTER)
STRATEGIES = ('fix-reversal', 'month-end', 'oil-cad')
PORTFOLIO_PRIORITY = ('month-end', 'oil-cad', 'fix-reversal')


def month_end(day):
    last = day.replace(day=calendar.monthrange(day.year, day.month)[1])
    return last - timedelta(days=max(0, last.weekday() - 4))


def read_oil(path):
    series = {}
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            value = row['DCOILWTICO'].strip()
            if value not in ('', '.'):
                price = D(value)
                if price.is_finite() and price > 0:
                    series[date.fromisoformat(row['observation_date'])] = price
    return sorted(series.items())


def oil_signal(day, days, prices):
    cutoff = bisect_right(days, day - timedelta(days=10))
    if cutoff < 21 or days[cutoff - 1] < day - timedelta(days=17):
        return None
    latest = prices[cutoff - 1]
    mean = sum(prices[cutoff - 21:cutoff - 1]) / 20
    if latest >= D('1.05') * mean:
        return 'sell'
    if latest <= D('0.95') * mean:
        return 'buy'
    return None


def collect_marks(quote_paths, markets):
    quotes = {}
    reports = {}
    for symbol, path in quote_paths:
        observed = {}
        config = markets[symbol][0]
        pip = PIPS[symbol]

        def observe(timestamp, bid, ask):
            local = timestamp.astimezone(LONDON)
            clock = local.time()
            for boundary in MARKS:
                if (clock.hour == boundary.hour and clock.minute == boundary.minute - 1
                    and D(0) < ask - bid <= D('2.5') * pip):
                    observed[local.date(), boundary] = bid, ask
                    break

        report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                             extreme_spread=D(config['extreme_spread']),
                             gap_seconds=config['gap_seconds'], on_quote=observe)
        if not report['structurally_valid']:
            raise ValueError(f"{symbol} quote audit failed: {report}")
        quotes[symbol] = observed
        reports[symbol] = report
    return quotes, reports


def fade(before, after, threshold):
    changes = {symbol: sum(current) / sum(before[symbol]) - 1
               for symbol, current in after.items() if symbol in before}
    if not changes:
        return None
    symbol = min(changes, key=lambda name: (-abs(changes[name]), name))
    change = changes[symbol]
    if abs(change) < threshold:
        return None
    return symbol, 'sell' if change > 0 else 'buy'


def generate_signals(observed, oil):
    def at(day, mark):
        return {symbol: dates[day, mark] for symbol, dates in observed.items()
                if (day, mark) in dates}

    def append(name, day, decision, mark, exit_time, stop_pips):
        symbol, action = decision
        bid, ask = observed[symbol][day, mark]
        distance = stop_pips * PIPS[symbol]
        raw_stop = ask - distance if action == 'buy' else bid + distance
        tick = PIPS[symbol] / 10
        rounding = ROUND_FLOOR if action == 'buy' else ROUND_CEILING
        stop = (raw_stop / tick).to_integral_value(rounding=rounding) * tick
        entry_time = datetime.combine(day, mark, LONDON).astimezone(UTC)
        close_time = datetime.combine(day, exit_time, LONDON).astimezone(UTC)
        signals[name].extend((NamedSignal(entry_time, action, stop, name, symbol),
                              NamedSignal(close_time, 'close', None, name, symbol)))

    signals = {name: [] for name in STRATEGIES}
    days = sorted({day for quotes in observed.values() for day, _ in quotes})
    oil_days = [day for day, _ in oil]
    oil_prices = [price for _, price in oil]
    prior_month_end = None
    prior_month = {}
    for day in days:
        if day.weekday() == 4:
            decision = fade(at(day, FIX_BEFORE), at(day, FIX_AFTER), D('.0010'))
            if decision is not None:
                append('fix-reversal', day, decision, FIX_AFTER, time(16, 50), 28)
        if day == month_end(day):
            current = at(day, SEASON_MARK)
            if prior_month_end == month_end(day.replace(day=1) - timedelta(days=1)):
                decision = fade(prior_month, current, D('.0080'))
                if decision is not None:
                    append('month-end', day, decision, SEASON_MARK, time(16, 40), 45)
            prior_month_end = day
            prior_month = current
        if day.weekday() == 2 and (day, OIL_MARK) in observed['USDCAD']:
            action = oil_signal(day, oil_days, oil_prices)
            if action is not None:
                append('oil-cad', day, ('USDCAD', action), OIL_MARK, time(16, 45), 35)
    return signals


def phase_screen(trades, *, server_zone=UTC):
    """Screen sequential realized targets with separate phase balances."""
    phase = 1
    value = peak = D(0)
    trading_days = set()
    phase_one_date = None
    phase_two_date = None
    for trade in trades:
        entry_day = trade['entry_quote']['time'].astimezone(server_zone).date()
        day = trade['exit_quote']['time'].astimezone(server_zone).date()
        if phase_one_date is not None and entry_day <= phase_one_date:
            continue
        value += trade['net_pnl']
        peak = max(peak, value)
        trading_days.add(entry_day)
        if len(trading_days) >= 2 and value >= (D(400) if phase == 1 else D(200)):
            if phase == 1:
                phase_one_date = day
                phase = 2
                value = D(0)
                trading_days.clear()
            else:
                phase_two_date = day
                break
    return {'realized_peak': peak, 'phase_one_hit': str(phase_one_date) if phase_one_date else None,
            'phase_two_hit': str(phase_two_date) if phase_two_date else None}


def study(quote_paths, settings_path, oil_path):
    if dict(quote_paths).keys() != PIPS.keys() or len(quote_paths) != len(PIPS):
        raise ValueError("supply AUDUSD, NZDUSD, USDJPY, USDCHF and USDCAD")
    settings = json.loads(Path(settings_path).read_bytes())
    market_configs = {
        name: dict(market, symbol=name, account_currency='USD')
        for name, market in settings['markets'].items()
    }
    if market_configs.keys() != PIPS.keys():
        raise ValueError("settings must contain the five supplied markets")
    baseline = {symbol: replay_settings(json.dumps(config).encode())
                for symbol, config in market_configs.items()}
    stress = {}
    for symbol, config in market_configs.items():
        costs = config['costs']
        doubled = dict(costs, slip_ticks=2 * costs['slip_ticks'],
                       commission_per_side_per_lot=str(2 * D(costs['commission_per_side_per_lot'])))
        stress[symbol] = replay_settings(json.dumps(dict(config, costs=doubled)).encode())
    observed, reports = collect_marks(quote_paths, baseline)
    signals = generate_signals(observed, read_oil(oil_path))
    account = settings['account_model']
    combined = sorted((signal for group in signals.values() for signal in group),
                      key=lambda signal: signal.time)
    replays = {
        (name, profile): PortfolioReplay(signals[name], markets, names=[name], account=account)
        for name in STRATEGIES for profile, markets in (('baseline', baseline), ('stress', stress))
    }
    for profile, markets in (('baseline', baseline), ('stress', stress)):
        replays['combined', profile] = PortfolioReplay(combined, markets,
                                                      names=PORTFOLIO_PRIORITY, account=account)
    events = [quote_events(path, symbol, ZoneInfo(market_configs[symbol]['quote_zone']))
              for symbol, path in quote_paths]
    for timestamp, symbol, bid, ask in heapq.merge(*events, key=lambda event: (event[0], event[1])):
        for replay in replays.values():
            if (symbol not in replay.coverage or replay.pending is not None
                or replay.position is not None or (replay.signals and replay.signals[0].time < timestamp)):
                replay.on_market_quote(timestamp, symbol, bid, ask)
    for symbol, path in quote_paths:
        with Path(path).open('rb') as raw:
            if hashlib.file_digest(raw, 'sha256').hexdigest() != reports[symbol]['sha256']:
                raise ValueError(f"{symbol} quotes changed during replay")
    result = {}
    for name in (*STRATEGIES, 'combined'):
        result[name] = {}
        for profile in ('baseline', 'stress'):
            replay = replays[name, profile]
            report = replay.result()
            result[name][profile] = {**report, **phase_screen(report['trades'],
                                                            server_zone=replay.server_zone)}
    return {'quote_audit': reports, 'runs': result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', action='append', type=input_spec, required=True)
    parser.add_argument('--settings', required=True)
    parser.add_argument('--oil', required=True)
    args = parser.parse_args()
    try:
        result = study(args.quotes, args.settings, args.oil)
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
