"""Inventory the registered equity-session handoff on original bid/ask data."""
import argparse
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import json
from pathlib import Path

from backtest_offline import json_value
from execution_offline import D, Quote, market_price, size_for_stop
from portfolio_replay import contract_at_quote
from supermachine_cost_window import attribute
from supermachine_intraday import calendar, replay_plans, stamp_at
from supermachine_oil_impulse import matched_summary, observed_cuts
from supermachine_portfolio import Archives, at, raw_session_rows, settings


DEV = ('202205', '202206')
SECOND = ('202207', '202208')
FX = 'USDJPY'
US = 'SPXUSD'
JP = 'JPXJPY'
STOP_FRACTION = D('.004')
VARIANTS = ('handoff', 'opposite', 'always-buy')
US_HOLIDAYS = {date(2022, 5, 30), date(2022, 6, 20), date(2022, 7, 4)}
JP_HOLIDAYS = {date(2022, 5, 3), date(2022, 5, 4), date(2022, 5, 5),
               date(2022, 7, 18), date(2022, 8, 11)}


def minute(day, hour, minute):
    return datetime.combine(day, time(hour, minute), UTC)


def completed_signals(archives, months):
    days = calendar(months)
    values = {US: {}, JP: {}, FX: {}}
    times = {
        US: {minute(day, h, 0) for day in days if day not in US_HOLIDAYS for h in (14, 19)},
        JP: {minute(day, h, 30) for day in days if day not in JP_HOLIDAYS for h in (0, 5)},
        FX: {minute(day, 10, 20) for day in days},
    }
    for month in months:
        for symbol, cuts in times.items():
            partial = {cut for cut in cuts if stamp_at(cut - timedelta(minutes=1))[:6].decode() == month}
            if partial:
                values[symbol].update(observed_cuts(archives.read(symbol, month), partial))
    selected = {}
    paired = 0
    for prior, day in zip(days, days[1:]):
        prior_us = [values[US].get(minute(prior, hour, 0)) for hour in (14, 19)]
        now_jp = [values[JP].get(minute(day, hour, 30)) for hour in (0, 5)]
        if any(mark is None for mark in (*prior_us, *now_jp)):
            continue
        paired += 1
        usd_move = sum(prior_us[1][1:]) / sum(prior_us[0][1:]) - 1
        jpy_move = sum(now_jp[1][1:]) / sum(now_jp[0][1:]) - 1
        cut = minute(day, 10, 20)
        mark = values[FX].get(cut)
        if mark is None or usd_move == jpy_move:
            continue
        selected[day] = dict(side='buy' if usd_move > jpy_move else 'sell', cut=cut, end=minute(day, 15, 0),
                             bid=mark[1], ask=mark[2], us_return=usd_move, japan_return=jpy_move,
                             quote_times=[row[0].decode() for row in (*prior_us, *now_jp, mark)])
    return days, paired, selected


def allowed(side, entry, signal, market, account):
    _, contract, costs, lots, *_ = market
    tick = contract.tick_size
    buy = side == 'buy'
    distance = (signal['bid'] + signal['ask']) / 2 * STOP_FRACTION
    raw = signal['ask'] - distance if buy else signal['bid'] + distance
    stop = (raw / tick).to_integral_value(rounding=ROUND_FLOOR if buy else ROUND_CEILING) * tick
    if (entry.bid <= stop if buy else entry.ask >= stop):
        return False
    fill = market_price(entry, side, contract, costs)
    contract = contract_at_quote(FX, contract, entry)
    if buy:
        stressed = stop - (account['stop_gap_ticks'] + costs.slip_ticks) * tick
        if stressed <= 0:
            return False
        contract = replace(contract, quote_loss_to_account=D(1) / min(stressed, entry.bid))
    size = size_for_stop(side, fill, stop, account['stop_gap_ticks'], contract, costs,
                         risk_budget=D('12.50'), notional_budget=D(1000),
                         free_margin=D(account['free_margin']))
    return size is not None and size.lots == lots


def inventory(archives, config, months=DEV):
    weekdays, paired, selected = completed_signals(archives, months)
    return dict(**inventory_from_marks(archives, config, months, weekdays, selected),
                paired_completed_sessions=paired)


def inventory_from_marks(archives, config, months, weekdays, selected, *, persistent_exit=False):
    market = settings(config, stress=True, symbols=(FX,))[FX]
    _, contract, costs, lots, *_ = market
    units = lots * contract.units_per_lot
    fee = 2 * costs.commission_per_side_per_lot * lots
    rows = {}
    for month in months:
        eligible = {day: mark for day, mark in selected.items()
                    if stamp_at(mark['cut'])[:6].decode() == month}
        boundaries = {}
        states = {}
        for day, mark in eligible.items():
            start = stamp_at(mark['cut'])[:-3] + b'100'
            deadline = stamp_at(mark['cut'] + timedelta(seconds=30))
            end = stamp_at(mark['end'])[:-3] + b'100'
            key = start[:8]
            if end[:8] != key or key in boundaries:
                raise ValueError("inventory requires one intended round trip per source date")
            latest = key + b' 235959999' if persistent_exit else stamp_at(mark['end'] + timedelta(minutes=5))
            boundaries[key] = day, start, deadline, end, latest
            states[key] = {'entry': None, 'exit': None, 'max_bid': None, 'min_ask': None, 'min_bid': None}
        source_days = [date.fromisoformat(key.decode()) for key in boundaries]
        for row in raw_session_rows(archives.read(FX, month), source_days):
            stamp = row[:18]
            key = stamp[:8]
            _, start, deadline, end, latest = boundaries[key]
            state = states[key]
            if not start <= stamp <= latest or state['exit'] is not None:
                continue
            _, raw_bid, raw_ask, _ = row.split(b',')
            bid, ask = D(raw_bid.decode()), D(raw_ask.decode())
            if not D(0) < bid < ask:
                continue
            if state['entry'] is None:
                if stamp <= deadline:
                    state['entry'] = Quote(at(stamp), bid, ask)
                continue
            state['max_bid'] = max(state['max_bid'] or bid, bid)
            state['min_bid'] = min(state['min_bid'] or bid, bid)
            state['min_ask'] = min(state['min_ask'] or ask, ask)
            if stamp >= end:
                state['exit'] = stamp.decode()
        for key, state in states.items():
            day = boundaries[key][0]
            entry = state['entry']
            if entry is None or state['exit'] is None:
                rows[day.isoformat()] = dict(**selected[day], quote_covered=False,
                                             missing_entry=entry is None, missing_exit=state['exit'] is None)
                continue
            bounds = []
            for side in ('buy', 'sell'):
                if allowed(side, entry, selected[day], market, config['account_model']):
                    fill = market_price(entry, side, contract, costs)
                    # Ignore adverse exit rounding to retain a conservative upper bound.
                    delta = (state['max_bid'] - fill if side == 'buy' else fill - state['min_ask'])
                    delta -= costs.slip_ticks * contract.tick_size
                    bounds.append(max(D(0), delta * units / state['min_bid'] - fee))
            rows[day.isoformat()] = dict(**selected[day], quote_covered=True, risk_admitted=bool(bounds),
                                        ceiling=max(bounds, default=D(0)), entry=entry.__dict__, exit=state['exit'])
    usable = [item for item in rows.values() if item.get('risk_admitted')]
    rate = D(5) * len(usable) / len(weekdays)
    ceiling = sum((item['ceiling'] for item in usable), D(0)) * 252 / len(weekdays)
    return dict(weekdays=len(weekdays), selected_dates=len(selected),
                covered_windows=sum(item['quote_covered'] for item in rows.values()), eligible_windows=len(usable),
                feasible_fills_per_week=rate, required_net_per_fill=D(400) * len(weekdays) / 252 / len(usable)
                if usable else None, optimistic_capacity_252=ceiling,
                pass_inventory=len(usable) >= 12 and ceiling >= 400, windows=rows,
                archive_sha256=dict(archives.hashes))


def source_tree(work):
    archives = Archives(work)
    archives.paths.update((path.name, path) for path in (work / 'equity-handoff').glob('histdata-*.zip'))
    return archives


def replay(archives, config, months, evidence=None):
    weekdays, paired, selected = completed_signals(archives, months)
    if evidence is not None:
        frozen_marks = {day.isoformat(): record['quote_times'] for day, record in selected.items()}
        recorded = {day: item['quote_times'] for day, item in evidence['windows'].items()}
        if (frozen_marks != recorded or evidence['archive_sha256'] != archives.hashes):
            raise ValueError("the inventory and replay did not read the same decision data")
    plans = []
    for signal in selected.values():
        side = signal['side']
        for name, bias in zip(VARIANTS, (side, 'sell' if side == 'buy' else 'buy', 'buy')):
            plans.append((name, signal['cut'], signal['end'], FX, bias, signal['bid'], signal['ask']))
    result = replay_plans(archives, config, months, {name: (name,) for name in VARIANTS}, weekdays, plans,
                          screen=True, stop_fractions=dict.fromkeys(VARIANTS, STOP_FRACTION),
                          priority=VARIANTS, pairs=(FX,))
    attribute(result, config)
    matched = matched_summary(result, VARIANTS)
    handoff = result['runs']['handoff']['stress']
    matched['pass_screen'] &= handoff['net_without_top_three'] > 0
    result.update(matched=matched, paired_completed_sessions=paired, signal_count=len(selected),
                  cash=dict(fills=0, stressed_net=D(0), stressed_net_per_week=D(0), floating_drawdown=D(0)),
                  source='HistData equity proxies and USD/JPY; modeled lot grid and stress costs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    gates = parser.add_mutually_exclusive_group()
    gates.add_argument('--inventory-file', type=Path)
    gates.add_argument('--first-block', type=Path)
    args = parser.parse_args()
    config = json.loads((args.work / 'five-year/base.json').read_bytes())
    if args.inventory_file:
        evidence = json.loads(args.inventory_file.read_bytes())
        if not evidence['pass_inventory']:
            parser.error("insufficient executable quote capacity for the first replay")
        report = replay(source_tree(args.work), config, DEV, evidence=evidence)
    elif args.first_block:
        first = json.loads(args.first_block.read_bytes())
        if not first['matched']['pass_screen']:
            parser.error("the first stressed block did not qualify for independent development")
        report = replay(source_tree(args.work), config, SECOND)
    else:
        report = inventory(source_tree(args.work), config)
    print(json.dumps(report, default=json_value, indent=2))
