"""Replay the frozen distributed price-tail signal and same-time controls."""
import argparse
from collections import defaultdict
from datetime import UTC, datetime, time, timedelta
import json
from pathlib import Path
import re

from backtest_offline import json_value
from execution_offline import D
from supermachine_cost_window import attribute
from supermachine_intraday import calendar, collect_marks, replay_plans, stamp_at
from supermachine_oil_impulse import matched_summary
from supermachine_portfolio import Archives, raw_session_rows
from supermachine_timely_capacity import PAIRS, to_millis


FIRST = ('202205', '202206')
SECOND = ('202209', '202210')
VARIANTS = ('price-tail', 'opposite', 'always-buy')
CELL = '13:30/120m'


def absorption(returns):
    positive = [move for move in returns if move > 0]
    negative = [move for move in returns if move < 0]
    absolute = sum(map(abs, returns))
    if min(len(positive), len(negative)) < 3 or absolute < D('.002'):
        return None
    if abs(sum(returns)) > D('.30') * absolute:
        return None
    up = sum(move * move for move in positive)
    down = sum(move * move for move in negative)
    total = up + down
    if max(move * move for move in returns) * 2 >= total:
        return None
    share = max(up, down) / total
    return (share, 'sell' if up > down else 'buy') if share >= D('.65') else None


def pick(cuts, by_symbol):
    eligible = []
    complete = []
    for symbol, marks in by_symbol.items():
        if any(cut not in marks for cut in cuts):
            continue
        complete.append(symbol)
        prices = [sum(marks[cut][1:]) for cut in cuts]
        forecast = absorption([later / earlier - 1 for earlier, later in zip(prices, prices[1:])])
        if forecast is not None:
            share, direction = forecast
            eligible.append((share, symbol, direction))
    return sorted(eligible, key=lambda entry: (-entry[0], entry[1])), sorted(complete)


def opportunities(archives, months):
    weekdays = calendar(months)
    plans, decisions = [], []
    for month in months:
        dates = [day for day in weekdays if day.strftime('%Y%m') == month]
        panels = {day: [datetime.combine(day, time(13, 30), UTC) - timedelta(minutes=5 * offset)
                        for offset in range(12, -1, -1)] for day in dates}
        all_cuts = {cut for cuts in panels.values() for cut in cuts}
        decision_limit = {stamp_at(cuts[-1])[:8]: stamp_at(cuts[-1]) for cuts in panels.values()}
        pattern = re.compile(rb'(?m)^[0-9]{8} (?:07|08)[0-9]{7},[^\r\n]+\r?\n')
        observed, truncated = {}, {}
        for symbol in PAIRS:
            data = archives.read(symbol, month)
            observed[symbol] = collect_marks(data, all_cuts)
            prefix = b''.join(row[0] for row in pattern.finditer(data)
                              if row[0][:8] in decision_limit and row[0][:18] < decision_limit[row[0][:8]])
            truncated[symbol] = collect_marks(prefix, all_cuts)
            if observed[symbol] != truncated[symbol]:
                raise ValueError(f"decision marks changed after truncating {symbol} {month}")
        for day, cuts in panels.items():
            eligible, complete = pick(cuts, observed)
            if (eligible, complete) != pick(cuts, truncated):
                raise ValueError(f"pair selection changed after truncating {day}")
            decision = dict(day=day.isoformat(), complete_pairs=complete, qualifying_pairs=eligible)
            if eligible:
                share, selected, direction = eligible[0]
                cutoff = cuts[-1]
                close = cutoff + timedelta(hours=2)
                stamp, bid, ask = observed[selected][cutoff]
                for variant, side in zip(VARIANTS, (direction, 'sell' if direction == 'buy' else 'buy', 'buy')):
                    plans.append((variant, cutoff, close, selected, side, bid, ask))
                decision.update(chosen=selected, direction=direction, share=share, mark=stamp.decode())
            decisions.append(decision)
    return weekdays, plans, decisions


def path_clock(instant):
    return (instant - timedelta(hours=5)).strftime('%Y%m%d %H%M%S%f')[:-3].encode()


def audit_paths(archives, report):
    groups = defaultdict(lambda: defaultdict(list))
    for profiles in report['runs'].values():
        for trade in profiles['stress']['trades']:
            entry = trade['entry_quote']['time']
            key = (trade['signal']['symbol'], entry.strftime('%Y%m'))
            groups[key][entry.date()].append((trade, path_clock(entry), path_clock(trade['exit_quote']['time'])))
    for (symbol, month), days in groups.items():
        windows = {(start, end) for rows in days.values() for _, start, end in rows}
        states = {bounds: [None, None, 0] for bounds in windows}
        by_stamp = {day.strftime('%Y%m%d').encode(): [(start, end) for _, start, end in rows]
                    for day, rows in days.items()}
        by_stamp = {day: sorted(set(bounds)) for day, bounds in by_stamp.items()}
        for raw in raw_session_rows(archives.read(symbol, month), days):
            stamp = raw[:18]
            bounds_here = by_stamp[stamp[:8]]
            if stamp < bounds_here[0][0] or stamp > max(end for _, end in bounds_here):
                continue
            _, bid, ask, _ = raw.split(b',')
            if not 0 < float(bid) < float(ask):
                continue
            for bounds in bounds_here:
                start, end = bounds
                if not start <= stamp <= end:
                    continue
                state = states[bounds]
                if state[1] is None:
                    state[0] = stamp
                else:
                    state[2] = max(state[2], to_millis(stamp) - to_millis(state[1]))
                state[1] = stamp
        for rows in days.values():
            for trade, start, end in rows:
                first, last, gap = states[start, end]
                delay = None
                if trade['exit_reason'] == 'signal':
                    due = trade['signal']['time'] + timedelta(hours=2)
                    delay = (trade['exit_quote']['time'] - due).total_seconds()
                trade['path_audit'] = dict(gap_ms=gap, entry_seen=first == start, exit_seen=last == end,
                                           timed_delay_seconds=delay,
                                           timely=first == start and last == end and gap <= 60_000
                                           and (delay is None or delay <= 30))


def run(work, months):
    config = json.loads((work / 'five-year/base.json').read_bytes())
    archives = Archives(work)
    weekdays, plans, decisions = opportunities(archives, months)
    result = replay_plans(archives, config, months, {name: (name,) for name in VARIANTS}, weekdays, plans,
                          screen=True, stop_fractions=dict.fromkeys(VARIANTS, D('.004')),
                          priority=VARIANTS, pairs=PAIRS)
    attribute(result, config)
    audit_paths(archives, result)
    match = matched_summary(result, VARIANTS)
    common = set(match['matched_dates'])
    quotes = [{(trade['signal']['symbol'], trade['entry_quote']['time'])
               for trade in profiles['stress']['trades'] if trade['signal']['time'].date().isoformat() in common}
              for profiles in result['runs'].values()]
    if any(window != quotes[0] for window in quotes):
        raise ValueError("matched controls entered at different symbols or times")
    candidate = result['runs'][VARIANTS[0]]['stress']
    match['pass_screen'] = match['pass_screen'] and candidate['net_without_top_three'] > 0
    result.update(matched=match, months=months, decisions=decisions, archive_sha256=archives.hashes,
                  cash_net=D(0), source='HistData bid/ask and illustrative stressed USD account terms')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--capacity-file', type=Path, required=True)
    parser.add_argument('--first-block', type=Path)
    args = parser.parse_args()
    capacity = json.loads(args.capacity_file.read_bytes())
    if CELL not in capacity['survivors']:
        parser.error('the registered cell did not clear both stressed capacity blocks')
    months = FIRST
    if args.first_block:
        first = json.loads(args.first_block.read_bytes())
        if first['months'] != list(FIRST) or not first['matched']['pass_screen']:
            parser.error('the registered first development block did not pass')
        months = SECOND
    print(json.dumps(run(args.work, months), default=json_value, indent=2))
