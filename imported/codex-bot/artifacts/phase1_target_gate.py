"""Early midpoint and final stressed target gates for offline research."""

import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path


def _project_target(blocks, target_usd, weekdays):
    target = Decimal(str(target_usd))
    if len(blocks) < 2 or type(weekdays) is not int or weekdays <= 0 or not target.is_finite() or target <= 0:
        raise ValueError('Require at least two development blocks and a positive target and horizon')
    frequencies = {}
    values = {}
    for name, (block_weekdays, trades) in blocks.items():
        results = [Decimal(str(value)) for value in trades]
        if (type(block_weekdays) is not int or block_weekdays <= 0 or len(results) > block_weekdays
                or any(not n.is_finite() for n in results)):
            raise ValueError(f'Invalid weekday count or trade P&L in {name}')
        frequencies[name] = Fraction(len(results), block_weekdays)
        values[name] = results

    slower = min(frequencies, key=frequencies.get)
    projection = frequencies[slower] * weekdays
    projected_count = projection.numerator // projection.denominator
    required = target / projected_count if projected_count else None
    report = {'target_usd': str(target), 'horizon_weekdays': weekdays, 'slower_block': slower,
              'projected_booked_trades': projected_count,
              'required_net_per_trade_usd': str(required) if required is not None else None}
    return report, frequencies, values


def evaluate_midpoint_target(blocks, target_usd=400, weekdays=180):
    """Score midpoint USD P&L for booked development fills at their frozen timestamps."""
    report, frequencies, values = _project_target(blocks, target_usd, weekdays)
    target = Decimal(report['target_usd'])
    projected_count = report['projected_booked_trades']
    periods = {}
    for name, results in values.items():
        count = len(results)
        gross = sum(results, Decimal(0))
        expectancy = gross / count if count else None
        periods[name] = {
            'booked_trades': count, 'weekdays': blocks[name][0],
            'trades_per_weekday': float(frequencies[name]),
            'midpoint_pnl_usd': str(gross),
            'midpoint_expectancy_usd': str(expectancy) if expectancy is not None else None,
            'passed': bool(projected_count and count and gross * projected_count >= target * count),
        }
    return {**report, 'periods': periods, 'passed': all(row['passed'] for row in periods.values())}


def run_screened_research(blocks, score_stress_and_benchmark, target_usd=400, weekdays=180):
    """Lazily run the stressed and benchmark stage only after both midpoint blocks pass."""
    midpoint = evaluate_midpoint_target(blocks, target_usd, weekdays)
    if not midpoint['passed']:
        return {'decision': 'BLOCKED_MIDPOINT_TARGET', 'midpoint_gate': midpoint, 'stressed_results': None}
    return {'decision': 'MIDPOINT_GATE_PASSED', 'midpoint_gate': midpoint,
            'stressed_results': score_stress_and_benchmark()}


def evaluate_target(blocks, target_usd=400, weekdays=180, largest_wins=3):
    """Project the slower block's booked frequency; count removed winners as zero."""
    if type(largest_wins) is not int or largest_wins < 0:
        raise ValueError('Require a nonnegative number of wins to exclude')
    report, frequencies, values = _project_target(blocks, target_usd, weekdays)
    target = Decimal(report['target_usd'])
    projected_count = report['projected_booked_trades']
    periods = {}
    for name, results in values.items():
        count = len(results)
        total = sum(results, Decimal(0))
        winners = sorted((value for value in results if value > 0), reverse=True)[:largest_wins]
        removed = sum(winners, Decimal(0))
        raw = total / count if count else None
        trimmed = (total - removed) / count if count else None
        periods[name] = {
            'booked_trades': count, 'weekdays': blocks[name][0],
            'trades_per_weekday': float(frequencies[name]),
            'stressed_net_per_trade_usd': str(raw) if raw is not None else None,
            'stressed_net_ex_largest_wins_usd': str(total - removed),
            'stressed_net_per_trade_ex_largest_wins_usd': str(trimmed) if trimmed is not None else None,
            'removed_positive_pnl_usd': str(removed),
            'full_sample_pass': bool(projected_count and count and total * projected_count >= target * count),
            'ex_largest_wins_pass': bool(projected_count and count and (total - removed) * projected_count >= target * count),
        }
    return {**report,
            'largest_wins_excluded_per_block': largest_wins, 'periods': periods,
            'passed': all(row['full_sample_pass'] and row['ex_largest_wins_pass'] for row in periods.values())}


def main():
    parser = argparse.ArgumentParser(description='Screen an offline frozen development midpoint ledger.')
    parser.add_argument('ledger', type=Path, help='JSON with a development_blocks object')
    args = parser.parse_args()
    try:
        payload = json.loads(args.ledger.read_text(encoding='utf-8-sig'), parse_float=Decimal)
        blocks = {}
        for name, block in payload['development_blocks'].items():
            trades = block['midpoint_pnl_usd']
            if not isinstance(trades, list):
                raise ValueError(f'Midpoint P&L in {name} must be a JSON array')
            blocks[name] = block['weekdays'], trades
        gate = evaluate_midpoint_target(blocks)
    except (OSError, KeyError, TypeError, AttributeError, ArithmeticError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(gate, indent=2))
    return 0 if gate['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
