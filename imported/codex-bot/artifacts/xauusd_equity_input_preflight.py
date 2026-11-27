"""Verify a point-in-time US500 input, with no directional gold scoring."""

from collections import Counter
from datetime import date
from decimal import Decimal as D
from fractions import Fraction
from itertools import groupby
import json

import numpy as np

from xauusd_payoff_audit import CACHE, HERE, MANIFEST, RESULT, clock, digest, profile, save_receipt, tape, utc


OUTPUT = HERE / 'xauusd-us500-open-input-preflight.json'
CLOSURES = HERE.parent / 'cash-open-study/nyse-closures.csv'
SOURCE_SYMBOL = 'US500'
# Fix the cash-open move before checking quote coverage or reading any gold daily outcomes.
INPUT_CLOCKS = (570, 595)
MOVE_FLOOR = D('0.001')


def inspect(day, ticks):
    if ticks is None:
        return {'status': 'no_index_quotes'}
    times, bid, ask = ticks
    anchors = [clock(day, minute)[1] for minute in INPUT_CLOCKS]
    a, b = map(int, np.searchsorted(times, anchors))
    if b >= len(times) or times[a] > anchors[0] + 5000 or times[b] > anchors[1] + 5000:
        return {'status': 'missing_punctual_anchor'}
    entry, entry_server = clock(day, 600)
    offset = entry_server - entry
    if times[b] - offset >= entry:
        raise ValueError('Index quote would be unavailable at gold decision')
    early, late = (D(str(round(float(bid[i] + ask[i]), 4))) for i in (a, b))
    change = (late - early) / early
    if abs(change) < MOVE_FLOOR:
        return {'status': 'within_band'}
    return {'status': 'signal', 'gold_side': 1 if change < 0 else -1,
            'first_index_utc': utc(times[a] - offset), 'final_index_utc': utc(times[b] - offset),
            'decision_utc': utc(entry), 'index_move_fraction': str(change)}


def main():
    if OUTPUT.exists():
        raise FileExistsError('The frozen input preflight already has a receipt')
    profile()
    gold = json.loads(RESULT.read_text())
    if not gold['both_blocks_payoff_pass']:
        raise ValueError('Gold payoff gate failed')
    closed = {line.split(',', 1)[0] for line in CLOSURES.read_text(encoding='utf-8-sig').splitlines()[1:]}
    known = {r['file']: r for r in json.loads(MANIFEST.read_text())['files'] if r['symbol'] == SOURCE_SYMBOL}
    rows, sources, stats, rates = {}, [], {}, {}
    for block, gold_rows in gold['rows'].items():
        eligible = [date.fromisoformat(r['date']) for r in gold_rows if r['status'] == 'executable']
        output = rows[block] = []
        for (year, month), month_dates in groupby(eligible, key=lambda day: (day.year, day.month)):
            dates = list(month_dates)
            intervals = {day: (clock(day, INPUT_CLOCKS[0])[1], clock(day, INPUT_CLOCKS[1])[1] + 5001)
                         for day in dates if day.isoformat() not in closed}
            path = CACHE.parent / SOURCE_SYMBOL / f'{year}{month:02}.tkc'
            if intervals and not known[path.name].get('missing'):
                found, source = tape(path, SOURCE_SYMBOL, intervals)
                if source['sha256'] != known[path.name]['sha256']:
                    raise ValueError(f'Index cache differs from original manifest: {path.name}')
                sources.append(source)
            elif intervals:
                sources.append({'file': path.name, 'symbol': SOURCE_SYMBOL, 'missing': True})
            for day in dates:
                detail = inspect(day, found.get(day)) if day in intervals else {'status': 'index_cash_closed'}
                output.append({'date': day.isoformat(), **detail})
            print(path.name, flush=True)
        counts = Counter(r['status'] for r in output)
        sides = Counter(r.get('gold_side') for r in output)
        rates[block] = Fraction(counts['signal'], len(gold_rows))
        stats[block] = {'weekdays': len(gold_rows), 'counts': dict(counts),
                        'signals': counts['signal'], 'longs': sides[1], 'shorts': sides[-1]}

    projected = int(180 * min(rates.values()))
    for block, metrics in stats.items():
        in_scope = {r['date'] for r in rows[block] if r['status'] == 'signal'}
        # Apply perfect-direction/skips to these dates only. The signal's side is unused.
        ceiling = sum(max(D(0), D(r['best_direction_net_usd']))
                      for r in gold['rows'][block] if r['date'] in in_scope)
        metrics['best_case_at_slower_pace_usd'] = (
            str(ceiling * projected / len(in_scope)) if in_scope else '0')
    report = {'signal': 'Follow risk-off: long gold on US500 falling >=0.10%, short on rising >=0.10%.',
              'source': 'MetaQuotes-Demo US500 CFD proxy', 'formation_new_york': '09:30–09:55',
              'gold_decision_new_york': '10:00', 'projected_signal_dates_in_180_weekdays': projected,
              'hurdle_usd_per_signal_date': str(D(400) / projected) if projected else None,
              'eligible_to_propose': all(row['signals'] >= 35 and D(row['best_case_at_slower_pace_usd']) >= 400
                                         for row in stats.values()),
              'blocks': stats, 'rows': rows, 'quote_sources': sources, 'gold_audit_sha256': digest(RESULT),
              'directional_replay_run': False, 'holdout_opened': False, 'live_trading': False}
    profile()
    save_receipt(OUTPUT, report)
    print(json.dumps({key: value for key, value in report.items() if key not in ('rows', 'quote_sources')}, indent=2))


if __name__ == '__main__':
    main()
