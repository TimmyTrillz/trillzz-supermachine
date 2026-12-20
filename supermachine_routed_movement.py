"""Reprice the observed path of already routed fills through their actual exit."""
from collections import defaultdict
from statistics import median

from execution_offline import D, Quote, market_price
from supermachine_costs import components
from supermachine_portfolio import at, raw_session_rows, settings
from supermachine_rotation import financing_units
from supermachine_semivariance import path_clock


def path_summary(rows):
    values = sorted(row['bound'] for row in rows)
    ranked = sorted(rows, key=lambda row: (-row['bound'], row['entry_time']))
    total = sum(values, D(0))
    return dict(count=len(values), total=total, median=median(values) if values else D(0),
                percentiles={str(p): values[max(0, (len(values) * p + 99) // 100 - 1)]
                             for p in (10, 25, 50, 75, 90, 95, 100)} if values else {},
                zero_count=values.count(D(0)),
                largest_three=sum((row['bound'] for row in ranked[:3]), D(0)),
                component_medians={key: median(row['best'][key] for row in rows)
                                   for key in ('gross_movement', 'spread', 'slippage', 'commission',
                                               'financing', 'friction', 'net')} if rows else {},
                median_midpoint_excursion=median(row['midpoint_excursion'] for row in rows) if rows else D(0),
                distribution=values)


def reprice(archives, config, trades):
    by_symbol = defaultdict(lambda: defaultdict(list))
    for trade in trades:
        entry, close = trade['entry_quote'], trade['exit_quote']
        day = entry['time'].date()
        if close['time'].date() != day:
            raise ValueError("same-day path audit cannot price a carried position")
        by_symbol[trade['signal']['symbol'], day.strftime('%Y%m')][day].append(trade)
    markets = settings(config, True, {symbol for symbol, _ in by_symbol})
    output = []
    for (symbol, month), days in by_symbol.items():
        _, contract, costs, lots, *_ = markets[symbol]
        units = lots * contract.units_per_lot
        fee = costs.commission_per_side_per_lot * lots * 2
        windows = {}
        for day, records in days.items():
            states = []
            for trade in records:
                entry, exit_quote = trade['entry_quote'], trade['exit_quote']
                opening = Quote(entry['time'], entry['bid'], entry['ask'])
                side = trade['signal']['action']
                states.append(dict(trade=trade, opening=opening, closing=exit_quote, side=side,
                                   start=path_clock(opening.time), end=path_clock(exit_quote['time']),
                                   price=market_price(opening, side, contract, costs),
                                   open_seen=False, close_seen=False, best=None, excursion=D(0)))
            windows[day.strftime('%Y%m%d').encode()] = states
        for raw in raw_session_rows(archives.read(symbol, month), days):
            stamp = raw[:18]
            active = [row for row in windows[stamp[:8]]
                      if row['start'] <= stamp <= row['end'] and not row['close_seen']]
            if not active:
                continue
            _, bid, ask, _ = raw.split(b',')
            bid, ask = D(bid.decode()), D(ask.decode())
            if not 0 < bid < ask:
                continue
            quote = Quote(at(stamp), bid, ask)
            for row in active:
                opening, closing = row['opening'], row['closing']
                row['open_seen'] |= quote == opening
                if not row['open_seen']:
                    continue
                row['close_seen'] = (quote.time, bid, ask) == (closing['time'], closing['bid'], closing['ask'])
                side = row['side']
                buy = side == 'buy'
                exited = market_price(quote, 'sell' if buy else 'buy', contract, costs)
                delta = exited - row['price'] if buy else row['price'] - exited
                fx = (ask if delta >= 0 else bid) if symbol.startswith('USD') else D(1)
                financing = (D(16) * lots * financing_units(opening.time, quote.time)
                             if quote.time.hour >= 20 else D(0))
                bound = delta * units / fx - fee - financing
                mid_diff = abs(bid + ask - opening.bid - opening.ask) / 2
                row['excursion'] = max(row['excursion'], mid_diff * units / fx)
                if row['best'] is None or bound > row['best']['net']:
                    best = components(symbol, side, (opening.bid, opening.ask), (bid, ask),
                                      row['price'], exited, units, fee, financing)
                    best['at'] = quote.time
                    best['friction'] = sum(best[key] for key in ('spread', 'slippage', 'commission', 'financing'))
                    row['best'] = best
        for states in windows.values():
            for row in states:
                if not row['close_seen']:
                    raise ValueError(f"{symbol} missing exact routed endpoint {row['closing']['time']}")
                output.append(dict(symbol=symbol, side=row['side'], entry_time=row['opening'].time,
                                   exit_time=row['closing']['time'], bound=max(D(0), row['best']['net']),
                                   midpoint_excursion=row['excursion'], best=row['best'],
                                   path_audit=row['trade'].get('path_audit')))
    return sorted(output, key=lambda row: (row['entry_time'], row['symbol']))
