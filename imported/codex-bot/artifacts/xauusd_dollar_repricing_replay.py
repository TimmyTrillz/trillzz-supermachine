"""Run the frozen dollar-repricing gate with the shared gold execution model."""

from collections import Counter
from decimal import Decimal as D
import json

from phase1_target_gate import evaluate_midpoint_target
from xauusd_dollar_repricing_preflight import GOLD_HASH, OUTPUT as PREFLIGHT
from xauusd_equity_open_replay import compare, load_windows, simulate
from xauusd_payoff_audit import (
    CONTRACT_EXPORT, HERE, PROFILE, RESULT as GOLD, digest, profile, save_receipt,
)


SPEC = HERE / 'xauusd-dollar-repricing-v1-spec.txt'
RESULT = HERE / 'xauusd-dollar-repricing-v1-result.json'
CLOSURE = HERE / 'xauusd-dollar-repricing-v1-closure.json'
EXPECTED = {
    SPEC: 'ce8bfe2195297cbd9955e6da93787eb52fd5c9f7a93bd88008fee62501497eb9',
    PREFLIGHT: 'db91eccf838d7c4dc5e4ec4a5683b9f1efbe5408ac360626a6c312161f70da99',
    GOLD: GOLD_HASH,
}


def main():
    if CLOSURE.exists():
        raise RuntimeError('The frozen gold dollar-repricing rule is closed')
    if RESULT.exists():
        raise FileExistsError('This frozen rule already has a saved result')
    for path, expected in EXPECTED.items():
        if digest(path) != expected:
            raise ValueError(f'Frozen input changed: {path.name}')
    inputs, gold = (json.loads(path.read_text(encoding='utf-8')) for path in (PREFLIGHT, GOLD))
    if inputs['gold_audit_sha256'] != GOLD_HASH or not inputs['eligible_to_propose']:
        raise ValueError('The frozen payoff and input gates must pass before scoring')
    for path in (PROFILE, CONTRACT_EXPORT):
        if digest(path) != gold['inputs_sha256'][path.name]:
            raise ValueError(f'Frozen sizing input changed: {path.name}')
    rules = profile()
    blocks = {name: [row for row in rows if row['status'] == 'signal'] for name, rows in inputs['rows'].items()}
    counts = {name: stats['weekdays'] for name, stats in inputs['blocks'].items()}
    dates = [row['date'] for rows in blocks.values() for row in rows]
    if ([len(rows) for rows in blocks.values()] != [55, 42] or len(set(dates)) != len(dates)
            or any(not '2025-05-01' <= day <= '2026-10-30' for day in dates)):
        raise ValueError('The frozen development date set changed')
    initial = D(inputs['hurdle_usd_per_signal_date'])
    print(f'Frozen midpoint hurdle: ${initial:.2f} per trade', flush=True)

    windows = load_windows(gold, blocks)
    midpoint = {name: simulate(rows, windows, rules, midpoint=True) for name, rows in blocks.items()}
    values = {name: (counts[name], [row['pnl_usd'] for row in account['trades']])
              for name, account in midpoint.items()}
    gate = evaluate_midpoint_target(values)
    actual = gate['required_net_per_trade_usd']
    if actual is not None and D(actual) < initial:
        raise ValueError('Actual booking cannot lower the frozen hurdle')
    stressed = compare(blocks, counts, windows, rules) if gate['passed'] else None
    result = {'decision': 'MIDPOINT_GATE_PASSED' if gate['passed'] else 'BLOCKED_MIDPOINT_TARGET',
              'initial_hurdle_usd': str(initial), 'booking_raised_hurdle': actual is None or D(actual) > initial,
              'midpoint_gate': gate, 'midpoint_accounts': midpoint, 'stressed': stressed,
              'inputs_sha256': {path.name: expected for path, expected in EXPECTED.items()},
              'live_trading': False, 'holdout_opened': False}
    profile()
    save_receipt(RESULT, result)
    print(json.dumps({key: result[key] for key in ('decision', 'booking_raised_hurdle', 'midpoint_gate')}, indent=2))
    for name, account in midpoint.items():
        print(name, {key: account[key] for key in ('drawdown_usd', 'breaches', 'late_stop_fills', 'stop_overruns')},
              dict(Counter(row['reason'] for row in account['rejections'])))


if __name__ == '__main__':
    main()
