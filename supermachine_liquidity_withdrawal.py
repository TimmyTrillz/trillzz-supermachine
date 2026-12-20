"""Screen the frozen liquidity withdrawal rule on separate unused quotes."""
import argparse
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
import json
from pathlib import Path

from backtest_offline import json_value
from execution_offline import D
from supermachine_clock_drift import PAIRS, STARTS
from supermachine_cost_window import attribute
from supermachine_costs import executable_mark_quotes
from supermachine_intraday import calendar, collect_marks, replay_plans, stamp_at
from supermachine_portfolio import Archives, at, quote_rows
from supermachine_routed_movement import path_summary, reprice
from supermachine_semivariance import audit_paths


HOLD = timedelta(hours=2)
MINUTE = timedelta(minutes=1)
RULE = 'withdrawal'
BASE = 'withdrawal-no-activity-filter'
CONTROLS = ('opposite', 'long-usd')
CONTEXT = 'same-window-long-usd'
NAMES = (RULE, BASE, *CONTROLS, CONTEXT)
HURDLE = D('7.94')
BLOCKS = {
    'fallback': (date(2021, 9, 1), date(2021, 9, 30), {date(2021, 9, 6)}),
    'december': (date(2026, 12, 1), date(2026, 12, 18), set()),
    'confirmation': (date(2027, 1, 4), date(2027, 1, 22), {date(2027, 1, 18)}),
}


def episode(rows, cut, decision, funnel=None):
    """Find the largest residual dislocation in the registered prefix."""
    start = stamp_at(cut - 10 * MINUTE)
    end = stamp_at(cut - MINUTE)
    midpoint = sum(decision[1:]) / 2
    finalists = []
    counts = Counter()
    for (old_stamp, old_bid, old_ask), (stamp, bid, ask) in pairwise(rows):
        if not start <= stamp < end:
            continue
        if at(stamp) - at(old_stamp) > timedelta(seconds=10):
            continue
        if (bid == old_bid and ask > old_ask):
            sign = 1
        elif ask == old_ask and bid < old_bid:
            sign = -1
        else:
            continue
        counts['one_sided_withdrawals'] += 1
        old_mid = (old_bid + old_ask) / 2
        old_spread = old_ask - old_bid
        spread = ask - bid
        widen = (spread - old_spread) / old_mid
        if old_spread > old_mid * D('.0004') or widen < D('.0002'):
            continue
        counts['widened_by_two_basis_points'] += 1
        if decision[2] - decision[1] > spread / 2:
            continue
        counts['spread_recovered'] += 1
        displacement = (spread - old_spread) / 2
        residual = (midpoint - old_mid) * sign
        if D('.25') * displacement <= residual <= D('1.5') * displacement:
            counts['retained_displacement'] += 1
            finalists.append((widen, stamp, 'sell' if sign > 0 else 'buy'))
    if funnel is not None:
        funnel.update(counts)
    return min(finalists, key=lambda item: (-item[0], item[1]), default=None)


def study_days(block):
    begin, end, excluded = BLOCKS[block]
    month = begin.strftime('%Y%m')
    return month, [day for day in calendar((month,)) if begin <= day <= end and day not in excluded]


def observations(data, days, symbol):
    cuts = [datetime.combine(day, start, UTC) for day in days for start in STARTS]
    cut_panel = {cut: [cut - step * MINUTE for step in range(40, 9, -5)] for cut in cuts}
    through_exit = {datetime.combine(day, STARTS[-1], UTC) + HOLD + MINUTE for day in days}
    needed = set(cuts) | {mark for frames in cut_panel.values() for mark in frames}
    marks = collect_marks(data, needed)
    if not through_exit <= executable_mark_quotes(data, through_exit).keys():
        raise ValueError(f"{symbol} is missing quotes in the final exit minute on registered dates")
    lookups = {stamp_at(cut - offset * MINUTE)[:13]: cut for cut in cuts for offset in range(2, 12)}
    minutes = b'|'.join(sorted({key[-4:] for key in lookups}))
    intraday = defaultdict(list)
    for record in quote_rows(data, rb'[0-9]{8} (?:' + minutes + rb')'):
        cut = lookups.get(record[0][:13])
        if cut is not None:
            intraday[cut].append(record)
    daily, funnel = {}, Counter()
    for cut, panel in cut_panel.items():
        if cut not in marks or any(mark not in marks for mark in panel):
            continue
        funnel['pair_slots_with_complete_marks'] += 1
        prefix = sorted(intraday[cut], key=lambda row: row[0])
        if any(row[0] >= stamp_at(cut) for row in prefix) or marks[cut][0] >= stamp_at(cut):
            raise ValueError("episode source reached the decision time")
        selected = episode(prefix, cut, marks[cut], funnel)
        midpoints = [sum(marks[mark][1:]) / 2 for mark in panel]
        activity = sum((abs(later / earlier - 1) for earlier, later in pairwise(midpoints)), D(0))
        daily[cut] = (activity, selected, marks[cut])
    return daily, funnel


def orders(archives, month, days):
    nominations = defaultdict(list)
    context = defaultdict(list)
    funnels = {}
    for symbol in PAIRS:
        observed, funnels[symbol] = observations(archives.read(symbol, month), days, symbol)
        for cut, (activity, selected, mark) in observed.items():
            context[cut].append(((mark[2] - mark[1]) * 2 / (mark[1] + mark[2]), symbol, mark))
            if selected is None:
                continue
            widen, event, side = selected
            nominations[cut].append((widen, symbol, side, activity, event, mark))
    plans, selected = [], []
    for cut, available in sorted(nominations.items()):
        priority = sorted(available, key=lambda row: (-row[0], row[1]))
        for name, pool in ((RULE, [row for row in priority if row[3] >= D('.0012')]), (BASE, priority)):
            if not pool:
                continue
            widen, symbol, side, activity, event, (_, bid, ask) = pool[0]
            selected.append(dict(name=name, cut=cut, symbol=symbol, side=side, activity_bps=activity * 10000,
                                 widening_bps=widen * 10000, quote_event=event.decode()))
            sides = {name: side}
            if name == RULE:
                sides.update(zip(CONTROLS, ('sell' if side == 'buy' else 'buy',
                                            'buy' if symbol.startswith('USD') else 'sell')))
            plans.extend((variant, cut, cut + HOLD, symbol, direction, bid, ask)
                         for variant, direction in sides.items())
    for cut, observed in sorted(context.items()):
        _, symbol, (_, bid, ask) = min(observed)
        side = 'buy' if symbol.startswith('USD') else 'sell'
        plans.append((CONTEXT, cut, cut + HOLD, symbol, side, bid, ask))
    return plans, selected, funnels


def replay(archives, config, month, days, plans, names):
    result = replay_plans(archives, config, (month,), {name: (name,) for name in names}, days, plans,
                          screen=True, stop_fractions=dict.fromkeys(names, D('.004')),
                          priority=NAMES, pairs=PAIRS)
    audit_paths(archives, result)
    return result


def screened(archives, config, results, days):
    output = {}
    for name, profiles in results['runs'].items():
        ledger = profiles['stress']
        rows = reprice(archives, config, ledger['trades'])
        profile = path_summary(rows)
        timely = [row for row in rows if row['path_audit']['timely']]
        timely_only = path_summary(timely)
        rate = D(len(rows)) * 5 / len(days)
        output[name] = dict(**profile, paths=rows, fills_per_week=rate,
                            required_net_per_fill=HURDLE / rate if rate else None,
                            stop_aware_bound_per_week=profile['total'] * 5 / len(days),
                            timely_paths=len(timely), timely_only=timely_only,
                            timely_bound_per_week=timely_only['total'] * 5 / len(days),
                            gap_losses=ledger['gap_losses'])
    return output


def scored(result):
    compared = (RULE, *CONTROLS)
    groups = {name: {(row['signal']['symbol'], row['entry_quote']['time']): row['net_pnl']
                     for row in result['runs'][name]['stress']['trades']} for name in compared}
    common = set.intersection(*(set(value) for value in groups.values()))
    nets = {name: sum((value[key] for key in sorted(common)), D(0)) for name, value in groups.items()}
    own = result['runs'][RULE]['stress']
    failure = any(own[key] for key in ('daily_pause_days', 'shutdown', 'equity_floor_breached',
                                       'observed_provider_daily_breach_days', 'observed_provider_equity_breach'))
    timely = all(trade['path_audit']['timely'] for name in compared
                 for trade in result['runs'][name]['stress']['trades'])
    qualified = (len(common) >= 8 and all(nets[RULE] > nets[name] for name in CONTROLS)
                 and own['measured_net_per_week'] > HURDLE and own['net_without_top_three'] > 0
                 and not failure and timely)
    return dict(matched_fills=len(common), matched_net=nets, cash_net=D(0), qualified=qualified)


def run(work, block, context=False):
    month, days = study_days(block)
    archives = Archives(work)
    archives.paths.update({path.name: path for path in (work / 'liquidity-withdrawal').glob('histdata-*.zip')})
    config = json.loads((work / 'five-year/base.json').read_bytes())
    plans, selected, funnels = orders(archives, month, days)
    group = (RULE, BASE, CONTEXT) if context else (RULE, BASE)
    result = replay(archives, config, month, days, plans, group)
    screens = screened(archives, config, result, days)
    gate = screens[RULE]
    passes = (gate['count'] >= 8 and gate['timely_paths'] == gate['count']
              and gate['stop_aware_bound_per_week'] > HURDLE)
    report = dict(block=block, month=month, weekdays=len(days), screens=screens, screen_passed=passes,
                  decision_funnel=funnels,
                  nominations=selected, confirmation_eligible=False)
    if passes:
        controls = replay(archives, config, month, days, plans, CONTROLS)
        result['runs'].update(controls['runs'])
        attribute(result, config)
        metrics = scored(result)
        report.update(**metrics, runs=result['runs'],
                      confirmation_eligible=block != 'confirmation' and metrics['qualified'])
    report['archive_sha256'] = archives.hashes
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    stage = parser.add_mutually_exclusive_group()
    stage.add_argument('--fallback', action='store_true')
    stage.add_argument('--first-ledger', type=Path)
    parser.add_argument('--context', action='store_true', help='include the descriptive unconditional path screen')
    args = parser.parse_args()
    block = 'fallback' if args.fallback else 'december'
    if args.first_ledger:
        first = json.loads(args.first_ledger.read_text(encoding='utf-8-sig'))
        if first.get('block') not in ('fallback', 'december') or first.get('confirmation_eligible') is not True:
            parser.error('initial score must qualify before opening the confirmation block')
        block = 'confirmation'
    print(json.dumps(run(args.work, block, args.context), default=json_value, indent=2))
