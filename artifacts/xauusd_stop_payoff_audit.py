"""Calculate the frozen-stop payoff ceiling without scoring any direction rule."""

from collections import Counter
from decimal import Decimal as D
import json

from xauusd_dollar_repricing_replay import CLOSURE, EXPECTED, RESULT as CLOSED_RESULT
from xauusd_equity_open_replay import load_windows, simulate
from xauusd_payoff_audit import CONTRACT_EXPORT, HERE, PROFILE, RESULT as GOLD, digest, profile, save_receipt


OUTPUT = HERE / 'xauusd-dollar-repricing-v1-stop-payoff-audit.json'
CLOSED_HASH = '02571d88f87a3f774511af8db6e36e32394ec649042b7cfd4b0e082cde00c262'
PACE = 38
TARGET = D(400)


def audit_date(day, windows, rules):
    alternatives = {}
    for label, side in (('long', 1), ('short', -1)):
        arm = simulate([{'date': day, 'gold_side': side}], windows, rules)
        trade = arm['trades'][0] if arm['trades'] else None
        alternatives[label] = {'trade': trade, 'account_limit_breaches': arm['breaches'],
                               'rejections': arm['rejections']}
    possible = [(D(0), 'skip')]
    for label, result in alternatives.items():
        trade = result['trade']
        if trade and not result['account_limit_breaches']:
            possible.append((D(trade['pnl_usd']), label))
    payoff, side = max(possible, key=lambda pair: pair[0])
    return {'date': day, 'best_net_usd': str(payoff), 'perfect_choice': side, 'alternatives': alternatives}


def main():
    if OUTPUT.exists():
        raise FileExistsError('This payoff audit already has a receipt')
    if json.loads(CLOSURE.read_text(encoding='utf-8'))['status'] != 'closed':
        raise ValueError('The prior strategy must be closed')
    for path, expected in {**EXPECTED, CLOSED_RESULT: CLOSED_HASH}.items():
        if digest(path) != expected:
            raise ValueError(f'Frozen input changed: {path.name}')
    previous, gold = (json.loads(path.read_text(encoding='utf-8')) for path in (CLOSED_RESULT, GOLD))
    if (previous['decision'] != 'BLOCKED_MIDPOINT_TARGET' or previous['stressed'] is not None
            or previous['midpoint_gate']['projected_booked_trades'] != PACE):
        raise ValueError('Unexpected saved decision or frequency')
    for path in (PROFILE, CONTRACT_EXPORT):
        if digest(path) != gold['inputs_sha256'][path.name]:
            raise ValueError(f'Frozen sizing input changed: {path.name}')
    blocks = {name: [{'date': trade['date']} for trade in account['trades']]
              for name, account in previous['midpoint_accounts'].items()}
    dates = [row['date'] for rows in blocks.values() for row in rows]
    if ([len(rows) for rows in blocks.values()] != [55, 42] or len(set(dates)) != 97
            or any(not '2025-05-01' <= day <= '2026-10-30' for day in dates)):
        raise ValueError('The original 97 development dates are required')
    rules = profile()
    windows = load_windows(gold, blocks)
    original = {r['date']: D(r['best_direction_net_usd']) for rows in gold['rows'].values()
                for r in rows if r['status'] == 'executable'}
    detail, blocks_out = {}, {}
    for block, rows in blocks.items():
        audited = [audit_date(row['date'], windows, rules) for row in rows]
        detail[block] = audited
        count = len(audited)
        net = sum(D(r['best_net_usd']) for r in audited)
        earlier = sum(max(D(0), original[r['date']]) for r in audited)
        selected = [r['alternatives'][r['perfect_choice']]['trade'] for r in audited
                    if r['perfect_choice'] != 'skip']
        blocks_out[block] = {
            'opportunities': count, 'choices': dict(Counter(r['perfect_choice'] for r in audited)),
            'selected_exits': dict(Counter(r['exit_reason'] for r in selected)),
            'best_net_in_block_usd': str(net), 'best_net_per_opportunity_usd': str(net / count),
            'best_net_at_38_opportunities_usd': str(net * PACE / count),
            'previous_scheduled_exit_ceiling_at_38_usd': str(earlier * PACE / count),
            'selected_late_stops': [r['date'] for r in selected if (r['stop_delay_ms'] or 0) > 5000],
            'selected_stop_overruns': [r['date'] for r in selected if r['stop_overrun']],
            'can_reach_400': net * PACE >= TARGET * count,
        }
    result = {'both_blocks_can_reach_400': all(row['can_reach_400'] for row in blocks_out.values()),
              'horizon_weekdays': 180, 'fixed_opportunity_pace': PACE, 'hurdle_usd': str(TARGET / PACE),
              'method': 'Fresh flat account per date and side; best risk-eligible result or zero; no direction signal.',
              'blocks': blocks_out, 'date_details': detail, 'directional_strategy_run': False,
              'stop_variants_run': False, 'live_trading': False, 'holdout_opened': False}
    profile()
    save_receipt(OUTPUT, result)
    print(json.dumps({key: val for key, val in result.items() if key != 'date_details'}, indent=2))


if __name__ == '__main__':
    main()
