"""Audit causal EUR/USD snapshots and the saved gold payoff ceiling, without direction scoring."""

from collections import Counter
from datetime import date
from decimal import Decimal as D
from fractions import Fraction
from itertools import groupby
import json

import numpy as np

from fx_development_clock_coverage import WORK
from xauusd_payoff_audit import HERE, RESULT as GOLD, clock, digest, profile, save_receipt, screen, utc


SPEC = HERE / 'xauusd-dollar-repricing-v1-preflight-spec.txt'
OUTPUT = HERE / 'xauusd-dollar-repricing-v1-preflight.json'
GOLD_HASH = '9954197beb87565a217326715357837db715907f5f0a10a9941cc37b57415adb'
FX_MANIFEST = HERE.parent / 'distinct200/SOURCES.json'
FX_QUOTES = WORK / 'go-x20/work/quotes'
FORMATION = (420, 585)


def classify(day, quotes):
    first, last = (clock(day, minute)[0] for minute in FORMATION)
    anchors = np.searchsorted(quotes.t, (first, last)) - 1
    if anchors[0] < 0 or any(anchor - int(quotes.t[i]) > 30000 for anchor, i in zip((first, last), anchors)):
        return {'status': 'missing_fresh_anchor'}
    prices = [int(quotes.bid[i]) + int(quotes.ask[i]) for i in anchors]
    delta = prices[1] - prices[0]
    if abs(delta) * 1000 < prices[0]:
        return {'status': 'within_band'}
    decision = clock(day, 600)[0]
    if quotes.t[anchors[1]] >= decision:
        raise ValueError(f'Source after decision: {day}')
    return {'status': 'signal', 'gold_side': 1 if delta > 0 else -1,
            'eurusd_move_fraction': str(D(delta) / prices[0]),
            'first_input_utc': utc(quotes.t[anchors[0]]), 'last_input_utc': utc(quotes.t[anchors[1]]),
            'decision_utc': utc(decision)}


def main():
    if OUTPUT.exists():
        raise FileExistsError('This frozen preflight already has a receipt')
    profile()
    if digest(GOLD) != GOLD_HASH:
        raise ValueError('Saved gold payoff changed')
    gold = json.loads(GOLD.read_text(encoding='utf-8'))
    known = {row['archive']: row['sha256'] for row in json.loads(FX_MANIFEST.read_text(encoding='utf-8'))
             if row['pair'] == 'EURUSD'}
    rows, stats, rates, archives = {}, {}, {}, []
    for name, gold_rows in gold['rows'].items():
        checked = rows[name] = []
        eligible = [date.fromisoformat(row['date']) for row in gold_rows if row['status'] == 'executable']
        for (year, month), selected in groupby(eligible, key=lambda day: (day.year, day.month)):
            archive = f'EURUSD_{year}{month:02}.zip'
            if archive not in known:
                checked.extend({'date': str(day), 'status': 'no_verified_archive'} for day in selected)
                continue
            quotes, meta = screen.load_month(FX_QUOTES / archive, year, month)
            if meta['sha256'] != known[archive]:
                raise ValueError(f'Source changed: {archive}')
            archives.append(meta)
            checked.extend({'date': str(day), **classify(day, quotes)} for day in selected)
            print(archive, flush=True)
        counts = Counter(row['status'] for row in checked)
        sides = Counter(row.get('gold_side') for row in checked)
        count = counts['signal']
        rates[name] = Fraction(count, len(gold_rows))
        stats[name] = {'weekdays': len(gold_rows), 'gold_executable': len(eligible), 'signals': count,
                       'longs': sides[1], 'shorts': sides[-1], 'counts': dict(counts)}
    slower = min(rates, key=rates.get)
    projected = int(180 * rates[slower])
    for name, block in stats.items():
        dates = {row['date'] for row in rows[name] if row['status'] == 'signal'}
        best = sum(max(D(0), D(row['best_direction_net_usd'])) for row in gold['rows'][name] if row['date'] in dates)
        best_at_pace = best * projected / len(dates) if dates else D(0)
        block['best_case_at_slower_pace_usd'] = str(best_at_pace)
        block['passed'] = len(dates) >= 35 and best_at_pace >= 400
    result = {'eligible_to_propose': all(block['passed'] for block in stats.values()),
              'slower_block': slower, 'projected_signal_dates_in_180_weekdays': projected,
              'hurdle_usd_per_signal_date': str(D(400) / projected) if projected else None,
              'blocks': stats, 'rows': rows, 'archives': archives,
              'spec_sha256': digest(SPEC), 'gold_audit_sha256': GOLD_HASH,
              'fx_manifest_sha256': digest(FX_MANIFEST),
              'directional_replay_run': False, 'holdout_opened': False, 'live_trading': False}
    profile()
    save_receipt(OUTPUT, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('rows', 'archives')}, indent=2))


if __name__ == '__main__':
    main()
