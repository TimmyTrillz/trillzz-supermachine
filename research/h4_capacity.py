"""Quote-only H4 capacity audit. Computes no signals, price returns or fills."""
import argparse
from collections import Counter
from decimal import Decimal as D
import json
from pathlib import Path
from statistics import median

from research.h1_local_hours import HOUR, PIP, SYMBOLS, pinned, read_bars, reserve_usd

SOURCE_SHA = '89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e'
CALENDAR_SHA = 'e787e7ab3b032ebb3b06a39f8b4b080c4d1088095e11fef2da529f2afe9de778'
CAPS = (1000, 1500, 2000)


def audit(bars):
    aligned = set.intersection(*(set(bars[symbol]) for symbol in SYMBOLS))
    starts = sorted(ts for ts in aligned if ts.hour % 4 == 0 and
                    all(ts + i * HOUR in aligned for i in range(4)))
    with_previous = [ts for ts in starts if all(ts - i * HOUR in aligned for i in range(1, 5))]
    symbols = {}
    portfolio = {cap: Counter() for cap in CAPS}
    for symbol in SYMBOLS:
        pip = PIP[symbol]
        notionals, costs, pip_values, reserves = [], [], [], []
        sizes = {cap: Counter() for cap in CAPS}
        for ts in with_previous:
            bar = bars[symbol][ts]
            if not bar.bid_open < bar.ask_open:
                continue
            # Use the higher notional and larger reserve of both directions.
            # This exercises constraints without choosing a trade direction.
            notional = (bar.ask_open + pip) * 1000 if symbol == 'AUDUSD' else D(1000)
            dollar_pip = 1000 * pip / (D(1) if symbol == 'AUDUSD' else bar.bid_open)
            cost = ((bar.ask_open - bar.bid_open) / pip + 2) * dollar_pip + D('.10')
            reserve = max(reserve_usd(symbol, bar.ask_open + pip, 1, bar.bid_open, 1, D('.10')),
                          reserve_usd(symbol, bar.bid_open - pip, -1, bar.bid_open, 1, D('.10')))
            notionals.append(notional)
            reserves.append(reserve)
            costs.append(cost)
            pip_values.append(dollar_pip)
            for cap in CAPS:
                lots = min(int(D(cap) // notional), int(D('12.50') // reserve))
                sizes[cap][lots] += 1
                portfolio[cap][ts] = max(portfolio[cap][ts], lots)
        symbols[symbol] = dict(
            quote_samples=len(notionals), usd_notional_range=[min(notionals), max(notionals)],
            usd_per_pip_loss_range=[min(pip_values), max(pip_values)],
            usd_cost_median=median(costs), usd_reserve_median=median(reserves),
            increments_by_cap={cap: dict(Counter(sizes[cap])) for cap in CAPS})
    return dict(
        classification='provisional quote-only capacity; no strategy outcomes',
        joint_complete_h4_blocks=len(starts), starts_with_complete_prior_block=len(with_previous),
        starts_by_year=dict(Counter(ts.year for ts in with_previous)),
        max_single_position_increments_by_cap={
            cap: dict(Counter(portfolio[cap].get(ts, 0) for ts in with_previous)) for cap in CAPS},
        required_average_net_usd_per_close={n: D(400)/n for n in (50, 100, 200, 400)},
        symbols=symbols)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('calendar', type=Path)
    args = parser.parse_args()
    hours = json.loads(pinned(args.calendar, CALENDAR_SHA))['expected_hours']
    bars, members = read_bars(pinned(args.archive, SOURCE_SHA), hours)
    result = audit(bars)
    result.update(archive_sha256=SOURCE_SHA, calendar_sha256=CALENDAR_SHA,
                  member_sha256=members)
    print(json.dumps(result, default=str, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
