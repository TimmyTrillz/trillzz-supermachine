"""Frozen offline same-clock drift screen and controlled evaluation."""
import argparse
from datetime import UTC, date, datetime, time, timedelta
import json
from pathlib import Path
import re
from statistics import median

from backtest_offline import json_value
from execution_offline import D
from supermachine_cost_window import attribute
from supermachine_intraday import calendar, collect_marks, replay_plans, stamp_at
from supermachine_portfolio import Archives
from supermachine_semivariance import audit_paths


PAIRS = ('AUDUSD', 'NZDUSD', 'USDJPY', 'USDCHF', 'USDCAD')
STARTS = (time(7, 10), time(10, 20), time(13, 30))
HOLD = timedelta(hours=2)
MINUTE = timedelta(minutes=1)
HOLIDAYS = {date(2026, 11, 26), date(2026, 11, 27)}
STUDY = {'first': ('202609', '202610'), 'second': ('202609', '202610', '202611')}
CANDIDATE = 'clock-drift'
CONTROLS = ('opposite', 'long-usd')
HURDLE = D('7.94')
MARK_ROW = re.compile(rb'(?m)^[0-9]{8} (?:0209|0409|0519|0719|0829|1029)[0-9]{5},[^\r\n]+\r?\n')


def read_marks(data, cutoffs):
    marks = collect_marks(data, cutoffs)
    bounds = {stamp_at(cut - MINUTE)[:13]: stamp_at(cut) for cut in cutoffs}
    before = b''.join(row[0] for row in MARK_ROW.finditer(data)
                      if row[0][:13] in bounds and row[0][:18] < bounds[row[0][:13]])
    reduced = collect_marks(before, cutoffs)
    if reduced != marks:
        raise ValueError("causal quote truncation changed the input marks")
    return marks


def nominate(cut, prior, marks):
    ranked = []
    for pair in PAIRS:
        observations = marks[pair]
        intervals = [(observations.get(start), observations.get(start + HOLD)) for start in prior]
        if cut not in observations or any(a is None or b is None for a, b in intervals):
            continue
        values = [(b[1] + b[2]) / (a[1] + a[2]) - 1 for a, b in intervals]
        center = median(values)
        if abs(center) < D('.0003'):
            continue
        agreeing = sum(value * center > 0 for value in values)
        if agreeing >= 13:
            ranked.append((abs(center), agreeing, pair, 'buy' if center > 0 else 'sell'))
    return min(ranked, key=lambda row: (-row[0], -row[1], row[2]), default=None)


def plans_for(archives, months):
    days = [day for day in calendar(months) if day not in HOLIDAYS]
    predictions = [day for day in days if day.strftime('%Y%m') == months[-1]]
    marks = {pair: {} for pair in PAIRS}
    for month in months:
        cutoffs = {datetime.combine(day, start, UTC) + offset
                   for day in days if day.strftime('%Y%m') == month
                   for start in STARTS for offset in (timedelta(), HOLD)}
        for pair in PAIRS:
            marks[pair].update(read_marks(archives.read(pair, month), cutoffs))
    plans, selected = [], []
    for day in predictions:
        index = days.index(day)
        for slot in STARTS:
            cut = datetime.combine(day, slot, UTC)
            past = [datetime.combine(older, slot, UTC) for older in days[index-20:index]]
            if len(past) != 20:
                raise ValueError("a registered slot lacks 20 scheduled warm-up dates")
            picked = nominate(cut, past, marks)
            used = {cut, *(prior + step for prior in past for step in (timedelta(), HOLD))}
            prefixes = {pair: {at: quotes[at] for at in used if at in quotes}
                        for pair, quotes in marks.items()}
            if any(stamp >= stamp_at(cut) for quotes in prefixes.values() for stamp, _, _ in quotes.values()):
                raise ValueError("selection used a quote at or after decision")
            if nominate(cut, past, prefixes) != picked:
                raise ValueError("prefix reconstruction changed pair or side")
            if picked is None:
                continue
            center, agreeing, pair, side = picked
            stamp, bid, ask = marks[pair][cut]
            sides = (side, 'sell' if side == 'buy' else 'buy', 'buy' if pair.startswith('USD') else 'sell')
            for name, direction in zip((CANDIDATE, *CONTROLS), sides):
                plans.append((name, cut, cut + HOLD, pair, direction, bid, ask))
            selected.append(dict(cut=cut, pair=pair, side=side, historical_median_bps=center * 10000,
                                 agreeing=agreeing, source_mark=stamp.decode()))
    return predictions, plans, selected


def replay(archives, config, month, dates, plans, names):
    report = replay_plans(archives, config, (month,), {name: (name,) for name in names}, dates, plans,
                          screen=True, stop_fractions=dict.fromkeys(names, D('.004')),
                          priority=(CANDIDATE, *CONTROLS), pairs=PAIRS)
    audit_paths(archives, report)
    return report


def matched(report):
    trades = {name: {(trade['signal']['symbol'], trade['entry_quote']['time']): trade
                     for trade in row['stress']['trades']} for name, row in report['runs'].items()}
    common = set.intersection(*(set(rows) for rows in trades.values()))
    values = {name: sum((rows[key]['net_pnl'] for key in sorted(common)), D(0)) for name, rows in trades.items()}
    return dict(fills=len(common), net=values,
                net_per_fill={name: total / len(common) if common else None for name, total in values.items()},
                beats_controls=bool(common) and all(values[CANDIDATE] > values[name] for name in CONTROLS))


def run(work, block, screen_audit=None):
    months = STUDY[block]
    archives = Archives(work)
    warmup = work / 'nzd-trend/histdata-nzdusd-202609.zip'
    if warmup.is_file():
        archives.paths.setdefault(warmup.name, warmup)
    archives.paths.update({path.name: path for path in (work / 'clock-drift').glob('histdata-*.zip')})
    config = json.loads((work / 'five-year/base.json').read_bytes())
    dates, plans, selected = plans_for(archives, months)
    result = replay(archives, config, months[-1], dates, plans, (CANDIDATE,))
    ledger = result['runs'][CANDIDATE]['stress']
    rate = ledger['executed_fills_per_week']
    favorable = ledger['median_favorable_net_per_fill']
    timely = sum(trade['path_audit']['timely'] for trade in ledger['trades'])
    gate = dict(fills=ledger['closed_trades'], timely=timely, fills_per_week=rate,
                required_net_per_fill=HURDLE / rate if rate else None, favorable_median=favorable,
                favorable_per_week=favorable * rate)
    gate['passes'] = gate['fills'] >= 12 and timely == gate['fills'] and gate['favorable_per_week'] > HURDLE
    if screen_audit is not None:
        paths = [dict(signal=trade['signal'], entry_quote=trade['entry_quote'], exit_quote=trade['exit_quote'],
                      entry_usd_notional=trade['entry_usd_notional'], exit_reason=trade['exit_reason'],
                      path_audit=trade['path_audit']) for trade in ledger['trades']]
        evidence = dict(block=block, screen=gate, paths=paths, gap_losses=ledger['gap_losses'])
        screen_audit.write_text(json.dumps(evidence, default=json_value, indent=2) + '\n', encoding='utf-8')
    output = dict(block=block, month=months[-1], weekdays=len(dates), opportunities=selected, screen=gate,
                  quote_source='HistData bid/ask with provisional stressed account terms', pass_first=False)
    if gate['passes']:
        controls = replay(archives, config, months[-1], dates, plans, CONTROLS)
        result['runs'].update(controls['runs'])
        attribute(result, config)
        ordering = matched(result)
        guard = ('daily_pause_days', 'shutdown', 'equity_floor_breached',
                 'observed_provider_daily_breach_days', 'observed_provider_equity_breach')
        control_paths = all(trade['path_audit']['timely'] for row in result['runs'].values()
                            for trade in row['stress']['trades'])
        qualified = (ordering['fills'] >= 12 and ordering['beats_controls'] and control_paths
                     and ledger['measured_net_per_week'] > HURDLE and ledger['net_without_top_three'] > 0
                     and not any(ledger[key] for key in guard))
        output.update(runs=result['runs'], matched=ordering, qualified=qualified,
                      pass_first=qualified and block == 'first', cash_net=D(0))
    output['archive_sha256'] = archives.hashes
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--first-ledger', type=Path)
    parser.add_argument('--screen-audit', type=Path)
    args = parser.parse_args()
    block = 'first'
    if args.first_ledger:
        evidence = json.loads(args.first_ledger.read_text(encoding='utf-8-sig'))
        if (evidence.get('block'), evidence.get('month'), evidence.get('pass_first')) != ('first', '202610', True):
            parser.error('the frozen first block must qualify before opening November')
        block = 'second'
    print(json.dumps(run(args.work, block, args.screen_audit), default=json_value, indent=2))
