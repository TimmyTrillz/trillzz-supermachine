"""Check completed oil moves against matched unconditional USD/CAD controls."""
import argparse
from datetime import UTC, datetime, time, timedelta
import json
from pathlib import Path
import re

from backtest_offline import json_value
from execution_offline import D
from supermachine_cost_window import attribute
from supermachine_costs import executable_mark_quotes
from supermachine_intraday import calendar, replay_plans, stamp_at
from supermachine_portfolio import Archives


FIRST = ('202203', '202204')
SECOND = ('202205', '202206')
NAMES = ('oil-impulse', 'always-buy', 'always-sell')
FX = 'USDCAD'
OIL = 'WTIUSD'
STOP = D('.004')


def observed_cuts(data, cuts):
    original = executable_mark_quotes(data, cuts)
    minutes = {stamp_at(cut - timedelta(minutes=1))[-9:-5] for cut in cuts}
    pattern = rb'(?m)^[0-9]{8} (?:' + b'|'.join(sorted(minutes)) + rb')[0-9]{5},[^\r\n]+\r?\n'
    prefix = b''.join(match[0] for match in re.finditer(pattern, data))
    if executable_mark_quotes(prefix, cuts) != original:
        raise ValueError("truncation altered a decision quote")
    return original


def oil_direction(early, late):
    change = (late[1] + late[2]) / (early[1] + early[2]) - 1
    if abs(change) < D('.005'):
        return None
    return 'sell' if change > 0 else 'buy'


def opportunities(archives, months):
    weekdays = calendar(months)
    plans, used = [], []
    oil_covered = oil_signals = 0
    for month in months:
        dates = [d for d in weekdays if d.strftime('%Y%m') == month]
        oil_cuts = {datetime.combine(d, mark, UTC) for d in dates for mark in (time(11, 10), time(12, 10))}
        fx_cuts = {datetime.combine(d, time(12, 20), UTC) for d in dates}
        samples = observed_cuts(archives.read(OIL, month), oil_cuts)
        eligible = observed_cuts(archives.read(FX, month), fx_cuts)
        for day in dates:
            early = samples.get(datetime.combine(day, time(11, 10), UTC))
            late = samples.get(datetime.combine(day, time(12, 10), UTC))
            if early is None or late is None:
                continue
            oil_covered += 1
            side = oil_direction(early, late)
            if side is None:
                continue
            oil_signals += 1
            entry_at = datetime.combine(day, time(12, 20), UTC)
            mark = eligible.get(entry_at)
            if mark is None:
                continue
            close_at = datetime.combine(day, time(15), UTC)
            for name, bias in zip(NAMES, (side, 'buy', 'sell')):
                plans.append((name, entry_at, close_at, FX, bias, *mark[1:]))
            used.append(dict(date=day.isoformat(), direction=side, early=early[0].decode(),
                             late=late[0].decode(), entry_mark=mark[0].decode()))
    return weekdays, plans, dict(scheduled_days=len(weekdays), completed_oil_pairs=oil_covered,
                                oil_signals=oil_signals, paired_entry_marks=len(used), opportunity_dates=used)


def matched_summary(report, names=NAMES):
    trades = {name: {trade['signal']['time'].date(): trade for trade in profiles['stress']['trades']}
              for name, profiles in report['runs'].items()}
    common = set.intersection(*(set(rows) for rows in trades.values()))
    fields = ('gross_movement', 'spread', 'slippage', 'commission', 'financing', 'net')
    matched = {}
    for name, rows in trades.items():
        fills = len(common)
        totals = {field: sum((rows[day]['attribution'][field] for day in sorted(common)), D(0))
                  for field in fields}
        matched[name] = dict(fills=fills, **totals, total_friction=sum(totals[f] for f in fields[1:-1]),
                             net_per_fill=totals['net'] / fills if fills else None)
    candidate = report['runs'][names[0]]['stress']
    beats_both = bool(common) and all(matched[names[0]]['net'] > matched[name]['net'] for name in names[1:])
    return dict(matched_dates=[d.isoformat() for d in sorted(common)], variants=matched,
                beats_both=beats_both, pass_screen=(len(common) >= 12 and beats_both
                                                   and candidate['measured_net_per_week'] >= D('7.94')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--screen-file', type=Path)
    args = parser.parse_args()
    months = FIRST
    if args.screen_file:
        original = json.loads(args.screen_file.read_bytes())
        if not original['matched']['pass_screen']:
            parser.error("the first matched development block did not pass")
        months = SECOND
    cfg = json.loads((args.work / 'five-year/base.json').read_bytes())
    catalog = Archives(args.work)
    for path in (args.work / 'oil-impulse').glob('histdata-wtiusd-*.zip'):
        catalog.paths[path.name] = path
    dates, plans, decisions = opportunities(catalog, months)
    result = replay_plans(catalog, cfg, months, {name: (name,) for name in NAMES}, dates, plans,
                          screen=True, stop_fractions=dict.fromkeys(NAMES, STOP), priority=NAMES, pairs=(FX,))
    attribute(result, cfg)
    result.update(coverage=decisions, matched=matched_summary(result),
                  months=months, source='HistData WTI and USD/CAD, illustrative stressed costs')
    print(json.dumps(result, default=json_value, indent=2))
