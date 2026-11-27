"""Preflight or score one frozen cross-market Nasdaq hypothesis offline."""

import argparse
from collections import Counter
from datetime import date
from decimal import Decimal as D
from fractions import Fraction
from itertools import groupby
import json

import numpy as np

from ustec_stop_payoff_audit import CONTRACT, RESULT as PAYOFF
from ustec_yen_replay import costs, load_windows
from xauusd_equity_open_replay import compare
from xauusd_payoff_audit import CACHE, HERE, PROFILE, clock, digest, profile, q, save_receipt, tape, utc


SPEC = HERE / 'ustec-europe-relative-v1-spec.txt'
PREFLIGHT = HERE / 'ustec-europe-relative-v1-preflight.json'
RESULT = HERE / 'ustec-europe-relative-v1-result.json'
CLOSURE = HERE / 'ustec-europe-relative-v1-closure.json'
PAYOFF_HASH = '089566c6632ba05bc42abb9a6e2e238074869ffc0564857815168a0c70baf05d'
INPUT_SYMBOLS = ('DE40', 'EUSTX50')
OPEN_MINUTE, FINAL_MINUTE = 245, 600


def snapshot(day, quotes):
    if quotes is None:
        return None
    times, bid, ask = quotes
    early, late = (clock(day, minute)[1] for minute in (OPEN_MINUTE, FINAL_MINUTE))
    anchors = np.searchsorted(times, (early, late)) - 1
    if anchors[0] < 0 or any(anchor - times[i] > 30000 for anchor, i in zip((early, late), anchors)):
        return None
    prices = [q(bid[i]) + q(ask[i]) for i in anchors]
    server_offset = late - clock(day, FINAL_MINUTE)[0]
    return prices, [int(times[i] - server_offset) for i in anchors]


def classify(day, inputs):
    a, b = (snapshot(day, cache.get(day)) for cache in inputs)
    if a is None or b is None:
        return {'status': 'missing_fresh_input'}
    (d0, d1), dtime = a
    (e0, e1), etime = b
    numerator, denominator = d1 * e0, d0 * e1
    delta = numerator - denominator
    if abs(delta) * 10000 < denominator * 15:
        return {'status': 'within_band'}
    decision = clock(day, 630)[0]
    latest = max(dtime[-1], etime[-1])
    if latest >= decision:
        raise ValueError(f'Input available too late: {day}')
    return {'status': 'signal', 'side': 1 if delta > 0 else -1,
            'input_utc': {'DE40': [utc(t) for t in dtime], 'EUSTX50': [utc(t) for t in etime]},
            'entry_decision_utc': utc(decision), 'lead_seconds': (decision - latest) / 1000,
            'relative_move_fraction': str(delta / denominator)}


def verify_base():
    rules = profile()
    if digest(PAYOFF) != PAYOFF_HASH:
        raise ValueError('Frozen stop payoff receipt changed')
    payoff = json.loads(PAYOFF.read_text(encoding='utf-8'))
    if digest(PROFILE) != payoff['inputs_sha256'][PROFILE.name]:
        raise ValueError('Frozen risk profile changed')
    return payoff, rules


def preflight(payoff):
    rows, stats, frequencies, sources = {}, {}, {}, []
    for name, original in payoff['dates'].items():
        audited = {r['date']: r for r in original if r['status'] == 'executable'}
        checked = rows[name] = []
        for (year, month), selected in groupby(map(date.fromisoformat, audited), key=lambda d: (d.year, d.month)):
            dates = list(selected)
            intervals = {day: (clock(day, OPEN_MINUTE)[1] - 30000, clock(day, FINAL_MINUTE)[1]) for day in dates}
            inputs = []
            for symbol in INPUT_SYMBOLS:
                path = CACHE.parent / symbol / f'{year}{month:02}.tkc'
                if path.is_file():
                    raw, record = tape(path, symbol, intervals)
                else:
                    raw, record = {}, {'symbol': symbol, 'file': path.name, 'missing': True}
                inputs.append(raw)
                sources.append(record)
            checked.extend({'date': str(d), **classify(d, inputs)} for d in dates)
            print(f'{year}-{month:02d} quote timing checked', flush=True)
        signals = [r for r in checked if r['status'] == 'signal']
        count = len(signals)
        if len({r['date'] for r in signals}) != count:
            raise ValueError('Repeated signal date')
        net = sum((D(audited[r['date']]['best_net_usd']) for r in signals), D(0))
        frequencies[name] = Fraction(count, len(original))
        stats[name] = {'weekdays': len(original), 'signals': count,
                       'longs': sum(r['side'] == 1 for r in signals),
                       'counts': dict(Counter(r['status'] for r in checked)),
                       'best_net_per_opportunity_usd': str(net / count) if count else None,
                       'min_input_lead_seconds': min((r['lead_seconds'] for r in signals), default=None)}
    slower = min(frequencies, key=frequencies.get)
    pace = int(180 * frequencies[slower])
    for block in stats.values():
        ceiling = D(block['best_net_per_opportunity_usd'] or 0) * pace
        block['ceiling_net_in_180_weekdays_usd'] = str(ceiling)
        block['pass'] = ceiling >= 400
    return {'both_could_reach_400': all(block['pass'] for block in stats.values()),
            'slower_block': slower, 'opportunities_in_180_weekdays': pace,
            'hurdle_usd_per_opportunity': str(D(400) / pace) if pace else None,
            'blocks': stats, 'rows': rows, 'input_sources': sources, 'spec_sha256': digest(SPEC),
            'payoff_sha256': PAYOFF_HASH, 'live_trading': False, 'holdout_opened': False,
            'directional_replay_run': False}


def score(payoff, rules, receipt):
    if (not receipt['both_could_reach_400'] or receipt['spec_sha256'] != digest(SPEC)
            or receipt['payoff_sha256'] != PAYOFF_HASH):
        raise ValueError('Scoring requires a matching passing preflight')
    blocks = {name: [{'date': r['date'], 'gold_side': r['side']} for r in items if r['status'] == 'signal']
              for name, items in receipt['rows'].items()}
    counts = {name: stats['weekdays'] for name, stats in receipt['blocks'].items()}
    if any(len(items) != receipt['blocks'][name]['signals'] for name, items in blocks.items()):
        raise ValueError('Frozen signal count changed')
    windows, stops = load_windows(payoff, blocks)
    reports = compare(blocks, counts, windows, rules, stop_distances=stops, contract=CONTRACT,
                      fee=D(0), slip_floor=D('0.30'), minimum=D('0.01'), step=D('0.01'))
    qualified = {}
    for name, report in reports['blocks'].items():
        a, b = report['candidate'], report['benchmark']
        a['costs'] = costs(a)
        b['costs'] = costs(b)
        qualified[name] = (bool(report['common_dates']) and not a['breaches']
                           and all(D(report[k]) > 0 for k in ('candidate_ex_top_five_usd', 'same_date_uplift_usd',
                                                             'same_date_uplift_ex_top_five_usd')))
    return {**reports, 'both_blocks_show_robust_uplift': all(qualified.values()),
            'per_block_qualified': qualified, 'preflight_sha256': digest(PREFLIGHT),
            'lot_minimum_and_step_assumed': '0.01/0.01', 'deployment_eligible': False,
            'directional_replay_run': True, 'holdout_opened': False, 'live_trading': False}


def main():
    if CLOSURE.exists():
        raise RuntimeError('The frozen European relative-strength rule is closed')
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--score', action='store_true')
    scoring = args.parse_args().score
    output = RESULT if scoring else PREFLIGHT
    if output.exists():
        raise FileExistsError('This frozen stage already has a receipt')
    payoff, rules = verify_base()
    if scoring:
        result = score(payoff, rules, json.loads(PREFLIGHT.read_text(encoding='utf-8')))
        keep = ('both_blocks_show_robust_uplift', 'target_gate')
    else:
        result = preflight(payoff)
        keep = ('both_could_reach_400', 'opportunities_in_180_weekdays', 'hurdle_usd_per_opportunity', 'blocks')
    profile()
    save_receipt(output, result)
    print(json.dumps({key: result[key] for key in keep}, indent=2))


if __name__ == '__main__':
    main()
