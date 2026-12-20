"""Conditional one-slot capacity bounds with strict venue-quote coverage."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import json
from pathlib import Path

from backtest_offline import json_value
from execution_offline import D, Quote, market_price, size_for_stop
from portfolio_replay import contract_at_quote
from supermachine_intraday import calendar
from supermachine_portfolio import Archives, at, raw_session_rows, settings


BLOCKS = {'oct–nov-2021': ('202110', '202111'), 'mar–apr-2022': ('202203', '202204')}
PAIRS = ('AUDUSD', 'NZDUSD', 'USDJPY', 'USDCHF', 'USDCAD', 'USDMXN')
STARTS = (130, 320, 510)  # minutes in the fixed UTC-05:00 source clock
HORIZONS = (45, 120)
EXCLUDED = {date(2021, 11, 25), date(2021, 11, 26), date(2022, 4, 15)}
MICRO = 1_000_000
SECOND = 1000
MINUTE = 60 * SECOND
EXTRA_COST = D('.25')


def to_millis(stamp):
    return ((int(stamp[9:11]) * 60 + int(stamp[11:13])) * 60 + int(stamp[13:15])) * SECOND + int(stamp[15:18])


def price_in_micro(raw):
    return round(float(raw) * MICRO)


@dataclass
class Direction:
    sign: int
    entry: int
    stop: int
    tick: int
    slip: int
    usd_base: bool
    units: D
    fee: D
    net_before_fee: float = 0
    stopped: bool = False
    delta: int = 0
    divisor: int = MICRO

    def mark(self, bid, ask):
        if self.stopped:
            return
        if self.sign > 0:
            exited = (bid // self.tick - self.slip) * self.tick
            self.stopped = bid <= self.stop
        else:
            exited = ((ask + self.tick - 1) // self.tick + self.slip) * self.tick
            self.stopped = ask >= self.stop
        delta = self.sign * (exited - self.entry)
        divisor = ask if self.usd_base else MICRO
        value = delta / divisor
        if value > self.net_before_fee:
            self.net_before_fee, self.delta, self.divisor = value, delta, divisor

    def net(self):
        return max(D(0), self.units * self.delta / self.divisor - self.fee)


def admit(symbol, mark, entry, market, account):
    _, contract, costs, lots, *_ = market
    units = lots * contract.units_per_lot
    proposed = []
    for side, sign in (('buy', 1), ('sell', -1)):
        buy = sign > 0
        price = market_price(entry, side, contract, costs)
        notional = units if symbol.startswith('USD') else units * max(entry.ask, price)
        distance = (mark.bid + mark.ask) / 2 * D('.004')
        level = mark.ask - distance if buy else mark.bid + distance
        rounding = ROUND_FLOOR if buy else ROUND_CEILING
        tick = contract.tick_size
        stop = (level / tick).to_integral_value(rounding=rounding) * tick
        if (notional > 1000 or (entry.bid <= stop if buy else entry.ask >= stop)):
            continue
        conversion = contract_at_quote(symbol, contract, entry)
        if buy and symbol.startswith('USD'):
            stressed = stop - (account['stop_gap_ticks'] + costs.slip_ticks) * tick
            if stressed <= 0:
                continue
            conversion = replace(conversion, quote_loss_to_account=D(1) / min(stressed, entry.bid))
        size = size_for_stop(side, price, stop, account['stop_gap_ticks'], conversion, costs,
                             risk_budget=D('12.50'), notional_budget=D(1000),
                             free_margin=D(account['free_margin']))
        if size is None or size.lots != lots or notional <= 0:
            continue
        if tick * MICRO != (tick * MICRO).to_integral_value():
            raise ValueError("unsupported source price precision")
        proposed.append((Direction(sign, int(price * MICRO), int(stop * MICRO), int(tick * MICRO),
                                   costs.slip_ticks, symbol.startswith('USD'), units,
                                   2 * costs.commission_per_side_per_lot * lots), notional, size.stop_risk))
    return proposed


class Slot:
    def __init__(self, start):
        self.start = start * MINUTE
        self.mark = None
        self.entry = None
        self.sides = []
        self.previous = None
        self.gap = 0
        self.outcome = {}

    def observe(self, stamp, clock, bid, ask, symbol, market, account):
        if clock < self.start:
            self.mark = Quote(at(stamp), D(bid) / MICRO, D(ask) / MICRO)
            return
        if self.entry is None:
            if self.mark is not None and self.start + 100 <= clock <= self.start + 30 * SECOND:
                self.entry = Quote(at(stamp), D(bid) / MICRO, D(ask) / MICRO)
                self.sides = admit(symbol, self.mark, self.entry, market, account)
                self.previous = clock
            return
        self.gap = max(self.gap, clock - self.previous)
        self.previous = clock
        for side, _, _ in self.sides:
            side.mark(bid, ask)
        for horizon in HORIZONS:
            end = self.start + horizon * MINUTE
            if horizon not in self.outcome and clock >= end + 100:
                if not self.sides:
                    record = dict(status='cannot_enter_on_grid_or_stop')
                elif clock > end + 30 * SECOND:
                    record = dict(status='late_exit', delay_ms=clock - end)
                elif self.gap > 60 * SECOND:
                    record = dict(status='intragap', longest_gap_ms=self.gap)
                else:
                    side, notional, risk = max(self.sides, key=lambda item: item[0].net())
                    record = dict(status='timely', pair=symbol, ceiling=side.net(),
                                  notional=notional, planned_risk=risk, exit_delay_ms=clock-end,
                                  longest_gap_ms=self.gap)
                self.outcome[horizon] = record

    def finish(self, horizon):
        if horizon in self.outcome:
            return self.outcome[horizon]
        code = 'no_predecision_mark' if self.mark is None else 'entry_unavailable' if self.entry is None else (
            'cannot_enter_on_grid_or_stop' if not self.sides else 'exit_unavailable')
        return dict(status=code)


def scan_pair(data, days, symbol, market, account):
    all_days = {day.strftime('%Y%m%d').encode(): [Slot(start) for start in STARTS] for day in days}
    selectors = [(f'{(start-1)//60:02}{(start-1)%60:02}'.encode(),
                  f'{(start+max(HORIZONS)+1)//60:02}{(start+max(HORIZONS)+1)%60:02}'.encode())
                 for start in STARTS]
    for row in raw_session_rows(data, days):
        stamp = row[:18]
        minute = stamp[9:13]
        index = next((idx for idx, (low, high) in enumerate(selectors) if low <= minute < high), None)
        if index is None:
            continue
        slot = all_days[stamp[:8]][index]
        if len(slot.outcome) == len(HORIZONS):
            continue
        _, raw_bid, raw_ask, _ = row.split(b',')
        bid, ask = price_in_micro(raw_bid), price_in_micro(raw_ask)
        if 0 < bid < ask:
            slot.observe(stamp, to_millis(stamp), bid, ask, symbol, market, account)
    return {date.fromisoformat(day.decode()).isoformat(): slots for day, slots in all_days.items()}


def cull_best_sessions(rows):
    net_by_day = defaultdict(lambda: D(0))
    for day, _, amount in rows:
        net_by_day[day] += amount
    best = set(sorted(net_by_day, key=lambda day: (-net_by_day[day], day))[:3])
    return [row for row in rows if row[0] not in best]


def miss_highest(rows):
    return sorted(rows, key=lambda row: (-row[2], row[0], row[1]))[(len(rows) + 4) // 5:]


def totals(table, weekdays):
    total = sum((amount for _, _, amount in table), D(0))
    scale = D(252) / weekdays
    rate = D(5) * len(table) / weekdays
    by_pair = defaultdict(lambda: D(0))
    by_month = defaultdict(lambda: D(0))
    for day, pair, amount in table:
        by_pair[pair] += amount
        by_month[day[:7]] += amount
    def dominance(tally):
        if not tally or not total:
            return None
        name = min(tally, key=lambda key: (-tally[key], key))
        return dict(name=name, share=tally[name] / total, flagged=tally[name] * 2 > total,
                    ceiling_without=(total - tally[name]) * scale)
    def net(rows, cost=D(0)):
        return sum((max(D(0), amount - cost) for _, _, amount in rows), D(0)) * scale
    reduced = cull_best_sessions(table)
    return dict(viable_slots=len(table), positive_slots=sum(amount > 0 for _, _, amount in table),
                feasible_fills_per_week=rate, required_net_per_fill=D(400) * weekdays / 252 / len(table) if table else None,
                favorable_capacity_252=total * scale,
                capture_fraction_needed=D(400) / (total * scale) if total else None,
                miss_best_20pct=net(miss_highest(table)), added_cost=net(table, EXTRA_COST),
                remove_best_three_sessions=net(reduced), joint_stress=net(miss_highest(reduced), EXTRA_COST),
                by_pair=dict(by_pair), by_month=dict(by_month), dominant_pair=dominance(by_pair),
                dominant_month=dominance(by_month))


def choose_slots(pair_map, cell, excluded_pair=None):
    chosen = []
    for day, markets_on_day in sorted(pair_map.items()):
        values = [data[cell] for pair, data in markets_on_day.items()
                  if pair != excluded_pair and data[cell]['status'] == 'timely']
        if values:
            best = min(values, key=lambda value: (-D(value['ceiling']), value['pair']))
            chosen.append((day, best['pair'], D(best['ceiling'])))
    return chosen


def routed_cells(pair_map, weekdays):
    cells, by_horizon = {}, defaultdict(list)
    for start in STARTS:
        for horizon in HORIZONS:
            name = cell_name(start, horizon)
            chosen = choose_slots(pair_map, name)
            row = totals(chosen, weekdays)
            if row['dominant_pair'] is not None:
                substitute = choose_slots(pair_map, name, row['dominant_pair']['name'])
                row['routed_without_dominant_pair'] = totals(substitute, weekdays)
            cells[name] = row
            by_horizon[horizon].extend(chosen)
    return cells, {str(h): totals(rows, weekdays) for h, rows in by_horizon.items()}


def study_block(archives, config, months):
    days = [day for day in calendar(months) if day not in EXCLUDED]
    markets = settings(config, stress=True, symbols=PAIRS)
    pair_map = defaultdict(dict)
    for month in months:
        block = [day for day in days if day.strftime('%Y%m') == month]
        for symbol in PAIRS:
            scanned = scan_pair(archives.read(symbol, month), block, symbol, markets[symbol],
                                config['account_model'])
            for day, slots in scanned.items():
                pair_map[day][symbol] = {
                    cell_name(start, horizon): slot.finish(horizon)
                    for start, slot in zip(STARTS, slots) for horizon in HORIZONS}
    cells, period_account = routed_cells(pair_map, len(days))
    report = dict(weekdays=len(days), cells=cells, period_account=period_account, paired_details=dict(pair_map))
    report['pair_cells'] = pair_grid(report)
    return report


def pair_grid(block):
    matrix = {}
    for pair in PAIRS:
        matrix[pair] = {}
        for cell in block['cells']:
            observations = [(day, pairs[pair][cell]) for day, pairs in sorted(block['paired_details'].items())
                            if pair in pairs]
            rows = [(day, pair, D(result['ceiling'])) for day, result in observations if result['status'] == 'timely']
            matrix[pair][cell] = dict(**totals(rows, block['weekdays']),
                                      statuses=dict(Counter(result['status'] for _, result in observations)))
    return matrix


def cell_name(source_start, horizon):
    utc = source_start + 5 * 60
    return f'{utc//60:02d}:{utc%60:02d}/{horizon}m'


def auction_close_audit(path, archives):
    original = json.loads(path.read_bytes())
    expected = defaultdict(dict)
    for day, row in original['windows'].items():
        if not row.get('risk_admitted'):
            continue
        entry = datetime.fromisoformat(row['entry']['time']) - timedelta(hours=5)
        start = entry.strftime('%Y%m%d %H%M%S%f')[:-3].encode()
        end = row['exit'].encode()
        scheduled = (day.replace('-', '') + ' 100000100').encode()
        delay = (at(end) - at(scheduled)).total_seconds()
        expected[day[:7].replace('-', '')][start[:8]] = [day, start, end, delay]
    covered, gaps, late = {}, {}, {}
    for month, windows in expected.items():
        states = {key: [None, None, 0] for key in windows}
        dates = [date.fromisoformat(key.decode()) for key in windows]
        for raw in raw_session_rows(archives.read('USDJPY', month), dates):
            stamp = raw[:18]
            _, start, end, _ = windows[stamp[:8]]
            if not start <= stamp <= end:
                continue
            _, bid, ask, _ = raw.split(b',')
            if not 0 < float(bid) < float(ask):
                continue
            state = states[stamp[:8]]
            if state[1] is not None:
                state[2] = max(state[2], to_millis(stamp) - to_millis(state[1]))
            if state[0] is None:
                state[0] = stamp
            state[1] = stamp
        for key, (day, start, end, delay) in windows.items():
            first, last, gap = states[key]
            row = dict(delay_seconds=delay, longest_gap_ms=gap, entry_endpoint_seen=first == start,
                       exit_endpoint_seen=last == end)
            category = late if delay > 30 else covered if first == start and last == end and gap <= 60*SECOND else gaps
            category[day] = row
    return dict(timely_continuous=covered, timely_exit_but_intragap=gaps, late=late,
                unknown_market_path_in_late_windows=True, statement='quote coverage audit, no executed trades')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--auction-inventory', type=Path, required=True)
    args = parser.parse_args()
    cfg = json.loads((args.work / 'five-year/base.json').read_bytes())
    source = Archives(args.work)
    blocks = {name: study_block(source, cfg, months) for name, months in BLOCKS.items()}
    survivors = sorted(name for name in next(iter(blocks.values()))['cells']
                       if all(block['cells'][name]['joint_stress'] > 400 for block in blocks.values()))
    prior_auction = Archives(args.work)
    audit = auction_close_audit(args.auction_inventory, prior_auction)
    print(json.dumps(dict(blocks=blocks, survivors=survivors, archive_sha256=source.hashes,
                          auction_audit=audit, auction_source_sha256=prior_auction.hashes,
                          account_model='HistData and illustrative stressed USD account terms'),
                     default=json_value, indent=2))
