"""Three fixed FX studies with one fit year and two out-of-sample years."""
import argparse
from bisect import bisect_right
import csv
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import hashlib
import heapq
import json
import math
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from backtest_offline import json_value, replay_settings
from execution_offline import D
from long_horizon_study import phase_screen
from portfolio_replay import NamedSignal, PortfolioReplay, input_spec, quote_events
from tick_validation import audit_ticks


PIPS = {'AUDUSD': D('.0001'), 'NZDUSD': D('.0001'), 'USDJPY': D('.01'),
        'USDCHF': D('.0001'), 'USDCAD': D('.0001'), 'USDSGD': D('.0001'),
        'USDNOK': D('.0001')}
CYCLICAL = ('AUDUSD', 'NZDUSD', 'USDCAD', 'USDNOK')
FIT_END = date(2024, 10, 1)
ENTRY = time(15, 15)
EXIT = time(16)
STRATEGIES = ('volatility-regime', 'liquidity-rebound', 'ridge-forecast')


def collect(path, symbol, config):
    observations = {}

    def observe(timestamp, bid, ask):
        clock = timestamp.time()
        market = observations.setdefault(timestamp.date(), {})
        spread = ask - bid
        if time(15) <= clock < ENTRY:
            market['max_spread'] = max(market.get('max_spread', D(0)), spread)
        if spread <= 0 or spread_bps((bid, ask)) > 3:
            return
        if time(14, 59) <= clock < time(15):
            market['before'] = bid, ask
        elif time(15, 14) <= clock < ENTRY:
            market['entry'] = bid, ask
        elif time(15, 59) <= clock < EXIT:
            market['exit'] = bid, ask

    report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                         extreme_spread=D(config['extreme_spread']),
                         gap_seconds=config['gap_seconds'], on_quote=observe)
    if not report['structurally_valid']:
        raise ValueError(f"{symbol} quote audit failed: {report}")
    return observations, report


def midpoint(quote):
    return sum(quote) / 2


def bps(first, second):
    return (midpoint(second) / midpoint(first) - 1) * 10000


def signed_usd(symbol, change):
    return change if symbol.startswith('USD') else -change


def read_vix(path):
    values = {}
    with Path(path).open(encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            raw = row['VIXCLS'].strip()
            if raw not in ('', '.'):
                value = D(raw)
                if value.is_finite() and value > 0:
                    values[date.fromisoformat(row['observation_date'])] = value
    return sorted(values.items())


def vix_decision(day, eligible, vix_days, vix_values):
    end = bisect_right(vix_days, day - timedelta(days=3))
    if end < 21 or vix_days[end - 1] < day - timedelta(days=8):
        return None
    level = vix_values[end - 1]
    reference = median(vix_values[end - 21:end - 1])
    if level >= max(D(20), D('1.20') * reference):
        long_usd = True
    elif level <= D('.85') * reference:
        long_usd = False
    else:
        return None
    available = [symbol for symbol in CYCLICAL if symbol in eligible]
    if not available:
        return None
    symbol = min(available, key=lambda name: (spread_bps(eligible[name]['entry']), name))
    return symbol, 'buy' if long_usd == symbol.startswith('USD') else 'sell'


def spread_bps(quote):
    return (quote[1] - quote[0]) / midpoint(quote) * 10000


def liquidity_decision(eligible):
    candidates = {}
    for symbol, ticks in eligible.items():
        before, entry = ticks['before'], ticks['entry']
        baseline = before[1] - before[0]
        reference = midpoint(before)
        if ticks.get('max_spread', D(0)) < max(3 * baseline, 3 * PIPS[symbol],
                                               D('.0003') * reference):
            continue
        if entry[1] - entry[0] > D('1.5') * baseline:
            continue
        if abs(midpoint(entry) - reference) >= max(8 * PIPS[symbol], D('.0008') * reference):
            candidates[symbol] = bps(before, entry)
    if not candidates:
        return None
    symbol = min(candidates, key=lambda name: (-abs(candidates[name]), name))
    return symbol, 'sell' if candidates[symbol] > 0 else 'buy'


def features(observations):
    days = sorted({day for market in observations.values() for day in market})
    snapshots = {}
    examples = {}
    last = {}
    for day in days:
        eligible = {symbol: market[day] for symbol, market in observations.items()
                    if day in market and {'before', 'entry'} <= market[day].keys()}
        moves = {symbol: bps(ticks['before'], ticks['entry']) for symbol, ticks in eligible.items()}
        snapshots[day] = eligible
        if len(moves) < 4:
            continue
        broad = median(signed_usd(symbol, move) for symbol, move in moves.items())
        for symbol, ticks in eligible.items():
            prior = last.get(symbol)
            last[symbol] = (day, ticks['entry'])
            if prior is None or not 0 < (day - prior[0]).days <= 4:
                continue
            lag = bps(prior[1], ticks['entry'])
            values = (moves[symbol], lag, signed_usd(symbol, broad))
            x = (1.0, *(float(max(D(-50), min(D(50), value))) / 10 for value in values))
            examples[day, symbol] = x
    return snapshots, examples


def ridge(rows):
    terms = 4
    matrix = [[sum(x[i] * x[j] for x, _ in rows) for j in range(terms)]
              + [sum(x[i] * y for x, y in rows)] for i in range(terms)]
    for index in range(1, terms):
        matrix[index][index] += 25
    for col in range(terms):
        pivot = max(range(col, terms), key=lambda row: abs(matrix[row][col]))
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        scale = matrix[col][col]
        matrix[col] = [value / scale for value in matrix[col]]
        for row in range(terms):
            if row != col:
                scale = matrix[row][col]
                matrix[row] = [a - scale * b for a, b in zip(matrix[row], matrix[col])]
    return tuple(row[-1] for row in matrix)


def fitted_models(snapshots, examples):
    output = {}
    for symbol in PIPS:
        rows = [(x, float(bps(snapshots[day][symbol]['entry'], snapshots[day][symbol]['exit'])))
                for (day, pair), x in examples.items()
                if pair == symbol and day < FIT_END and 'exit' in snapshots[day][symbol]]
        if len(rows) >= 100:
            output[symbol] = ridge(rows)
    return output


def forecast_decision(day, eligible, examples, fitted):
    candidates = {}
    for symbol, coefficients in fitted.items():
        key = day, symbol
        if key not in examples:
            continue
        forecast = math.fsum(a * b for a, b in zip(coefficients, examples[key]))
        quote = eligible[symbol]['entry']
        notional = D(1000) if symbol.startswith('USD') else D(1000) * midpoint(quote)
        friction = spread_bps(quote) + D('.08') / notional * 10000
        friction += (PIPS[symbol] / 5) / midpoint(quote) * 10000
        edge = abs(forecast) - float(friction)
        if edge >= 1.0:
            candidates[symbol] = edge, forecast
    if not candidates:
        return None
    symbol = min(candidates, key=lambda name: (-candidates[name][0], name))
    return symbol, 'buy' if candidates[symbol][1] > 0 else 'sell'


def generate(observations, vix):
    snapshots, examples = features(observations)
    models = fitted_models(snapshots, examples)
    signals = {name: [] for name in STRATEGIES}
    vix_days, vix_values = zip(*vix)
    for day, eligible in sorted(snapshots.items()):
        if day < FIT_END:
            continue
        decisions = (vix_decision(day, eligible, vix_days, vix_values),
                     liquidity_decision(eligible),
                     forecast_decision(day, eligible, examples, models))
        for name, decision, stop_pips in zip(STRATEGIES, decisions, (35, 25, 30)):
            if decision is None:
                continue
            symbol, side = decision
            bid, ask = eligible[symbol]['entry']
            distance = max(stop_pips * PIPS[symbol], D('.0025') * midpoint((bid, ask)))
            tick = PIPS[symbol] / 10
            raw = ask - distance if side == 'buy' else bid + distance
            mode = ROUND_FLOOR if side == 'buy' else ROUND_CEILING
            stop = (raw / tick).to_integral_value(rounding=mode) * tick
            signals[name].append(NamedSignal(datetime.combine(day, ENTRY, UTC),
                                             side, stop, name, symbol))
            signals[name].append(NamedSignal(datetime.combine(day, EXIT, UTC),
                                             'close', None, name, symbol))
    return signals, models


def copy_window(path, destination, include):
    digest = hashlib.sha256()
    with Path(path).open('rb') as raw, destination.open('wb') as output:
        header = raw.readline()
        digest.update(header)
        output.write(header)
        for line in raw:
            digest.update(line)
            if include(line[:10], line[11:16]):
                output.write(line)
    return digest.hexdigest()


def feature_window(day, clock):
    return b'09:59' <= clock < b'10:15' or clock == b'10:59'


def study(quote_paths, settings_path, vix_path):
    with TemporaryDirectory() as directory:
        return run_study(quote_paths, settings_path, vix_path, Path(directory))


def run_study(quote_paths, settings_path, vix_path, scratch):
    settings = json.loads(Path(settings_path).read_bytes())
    symbols = dict(quote_paths).keys()
    if symbols != PIPS.keys() or len(quote_paths) != len(PIPS) or settings['markets'].keys() != symbols:
        raise ValueError("supply the seven configured quote feeds")
    market_configs = {symbol: dict(value, symbol=symbol, account_currency='USD')
                      for symbol, value in settings['markets'].items()}
    if any(config['quote_zone'] != 'Etc/GMT+5' for config in market_configs.values()):
        raise ValueError("the study's window extraction requires the fixed HistData UTC−05:00 clock")
    baseline = {symbol: replay_settings(json.dumps(config).encode())
                for symbol, config in market_configs.items()}
    stress = {}
    for symbol, config in market_configs.items():
        costs = config['costs']
        doubled = dict(costs, slip_ticks=2 * costs['slip_ticks'],
                       commission_per_side_per_lot=str(2 * D(costs['commission_per_side_per_lot'])))
        stress[symbol] = replay_settings(json.dumps(dict(config, costs=doubled)).encode())
    observations = {}
    reports = {}
    fingerprints = {}
    for symbol, path in quote_paths:
        feature_path = scratch / f'{symbol}-features.csv'
        fingerprints[symbol] = copy_window(path, feature_path, feature_window)
        observations[symbol], reports[symbol] = collect(feature_path, symbol, market_configs[symbol])
    vix = read_vix(vix_path)
    if len(vix) < 21:
        raise ValueError("the VIX series is too short")
    signals, models = generate(observations, vix)
    combined = sorted((signal for group in signals.values() for signal in group),
                      key=lambda signal: signal.time)
    execution_dates = {symbol: {signal.time.date().isoformat().encode() for signal in combined
                                if signal.symbol == symbol} for symbol in symbols}
    execution_paths = {}
    execution_reports = {}
    for symbol, path in quote_paths:
        dates = execution_dates[symbol]
        if not dates:
            continue
        execution_path = scratch / f'{symbol}-execution.csv'
        fingerprint = copy_window(path, execution_path,
                                  lambda day, clock: day in dates and b'10:14' <= clock < b'11:05')
        if fingerprint != fingerprints[symbol]:
            raise ValueError(f"{symbol} quotes changed between signals and execution")
        config = market_configs[symbol]
        report = audit_ticks(execution_path, source=config['source'], zone_name=config['quote_zone'],
                             extreme_spread=D(config['extreme_spread']),
                             gap_seconds=config['gap_seconds'])
        if not report['structurally_valid']:
            raise ValueError(f"{symbol} selected execution dates failed quote audit: {report}")
        execution_paths[symbol] = execution_path
        execution_reports[symbol] = report
    replays = {}
    for profile, markets in (('baseline', baseline), ('stress', stress)):
        for name in STRATEGIES:
            replays[name, profile] = PortfolioReplay(
                signals[name], markets, names=[name], account=settings['account_model'])
        replays['combined', profile] = PortfolioReplay(
            combined, markets, names=STRATEGIES, account=settings['account_model'])

    streams = [quote_events(path, symbol, ZoneInfo(market_configs[symbol]['quote_zone']))
               for symbol, path in execution_paths.items()]
    for timestamp, symbol, bid, ask in heapq.merge(*streams, key=lambda quote: (quote[0], quote[1])):
        for replay in replays.values():
            if (symbol not in replay.coverage or replay.pending is not None
                or replay.position is not None or (replay.signals and replay.signals[0].time < timestamp)):
                replay.on_market_quote(timestamp, symbol, bid, ask)
    results = {}
    for (name, profile), replay in replays.items():
        status = replay.result()
        results.setdefault(name, {})[profile] = {
            **status, **phase_screen(status['trades'], server_zone=replay.server_zone)}
    return {'feature_quote_audit': reports, 'execution_quote_audit': execution_reports,
            'normalized_source_sha256': fingerprints, 'fitted_coefficients': models, 'runs': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', action='append', type=input_spec, required=True)
    parser.add_argument('--settings', required=True)
    parser.add_argument('--vix', required=True)
    args = parser.parse_args()
    try:
        result = study(args.quotes, args.settings, args.vix)
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
