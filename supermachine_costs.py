"""Quote-side cost fixtures and ledger attribution for SUPERMACHINE."""
import argparse
from collections import defaultdict
from datetime import UTC, datetime, time, timedelta
import json
from pathlib import Path
from statistics import median

from backtest_offline import json_value
from execution_offline import D, Quote, market_price
from supermachine_intraday import calendar, stamp_at
from supermachine_portfolio import Archives, quote_rows, settings
from supermachine_rotation import financing_units


DEVELOPMENT = ('202110', '202111', '202112')
CLOCKS = tuple(time(hour, 10) for hour in (7, 10, 15, 19))
PAIRS = ('AUDUSD', 'NZDUSD', 'USDJPY', 'USDCHF', 'USDCAD',
         'USDSGD', 'USDNOK', 'USDMXN', 'USDZAR')


def executable_mark_quotes(data, cuts):
    """Collect a last positive-spread quote in each minute without a spread filter."""
    lookup = {stamp_at(cut - timedelta(minutes=1))[:13]: cut for cut in cuts}
    pattern = b'|'.join(sorted({minute[-4:] for minute in lookup}))
    result = {}
    for stamp, bid, ask in quote_rows(data, rb'[0-9]{8} (?:' + pattern + rb')'):
        cut = lookup.get(stamp[:13])
        if cut is not None and stamp < stamp_at(cut):
            prior = result.get(cut)
            if prior is None or stamp >= prior[0]:
                result[cut] = stamp, bid, ask
    return result


def components(symbol, side, opened, closed, entry_fill, exit_fill, units, commission, financing):
    bid_in, ask_in = opened
    bid_out, ask_out = closed
    mid_in, mid_out = (bid_in + ask_in) / 2, (bid_out + ask_out) / 2
    direction = 1 if side == 'buy' else -1
    fill_move = direction * (exit_fill - entry_fill)
    conversion = (ask_out if fill_move >= 0 else bid_out) if symbol.startswith('USD') else D(1)
    quote_in, quote_out = (ask_in, bid_out) if side == 'buy' else (bid_in, ask_out)
    gross = direction * (mid_out - mid_in) * units / conversion
    spread = ((ask_in - bid_in) + (ask_out - bid_out)) / 2 * units / conversion
    slip = direction * ((entry_fill - quote_in) + (quote_out - exit_fill)) * units / conversion
    return dict(gross_movement=gross, spread=spread, slippage=slip, commission=commission,
                financing=financing, net=gross - spread - slip - commission - financing)


def cost_map(archives, config):
    dates = calendar(DEVELOPMENT)
    markets = settings(config, stress=True, symbols=PAIRS)
    report = {}
    for symbol in PAIRS:
        quote_marks = {}
        for month in DEVELOPMENT:
            cuts = {datetime.combine(day, clock, UTC) for day in dates
                    if day.strftime('%Y%m') == month for clock in CLOCKS}
            quote_marks.update(executable_mark_quotes(archives.read(symbol, month), cuts))
        _, contract, costs, lots, *_ = markets[symbol]
        units = lots * contract.units_per_lot
        rows = defaultdict(list)
        for index, day in enumerate(dates):
            for clock in CLOCKS:
                start = datetime.combine(day, clock, UTC)
                if start not in quote_marks:
                    continue
                pairs = []
                if clock != CLOCKS[-1]:
                    pairs.append(('later_same_day', datetime.combine(day, CLOCKS[-1], UTC)))
                for shift in (1, 3):
                    if index + shift < len(dates):
                        pairs.append((f'{shift}_weekday_hold', datetime.combine(dates[index + shift], clock, UTC)))
                for label, end in pairs:
                    if end not in quote_marks:
                        continue
                    _, bid, ask = quote_marks[start]
                    _, xbid, xask = quote_marks[end]
                    if units * (D(1) if symbol.startswith('USD') else
                                market_price(Quote(start, bid, ask), 'buy', contract, costs)) > 1000:
                        continue
                    commission = 2 * costs.commission_per_side_per_lot * lots
                    financing = D(16) * lots * financing_units(start, end)
                    row = components(symbol, 'buy', (bid, ask), (xbid, xask),
                                     market_price(Quote(start, bid, ask), 'buy', contract, costs),
                                     market_price(Quote(end, xbid, xask), 'sell', contract, costs),
                                     units, commission, financing)
                    rows[clock.isoformat(), label].append(row)
        summary = []
        for (clock, hold), sample in sorted(rows.items()):
            costs = sorted(sum(row[key] for key in ('spread', 'slippage', 'commission', 'financing'))
                           for row in sample)
            summary.append(dict(time_utc=clock, hold=hold, samples=len(sample), median_usd=median(costs),
                                p90_usd=costs[(len(costs) * 9 - 1) // 10],
                                median_components={key: median(row[key] for row in sample)
                                                   for key in ('spread', 'slippage', 'commission', 'financing')}))
        report[symbol] = summary
    return dict(weekdays=len(dates), markets=report, archive_sha256=dict(archives.hashes),
                source='HistData bid/ask; illustrative market grid, fees, and financing')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    config = json.loads((args.work / 'five-year/base.json').read_bytes())
    print(json.dumps(cost_map(Archives(args.work), config), default=json_value, indent=2))
