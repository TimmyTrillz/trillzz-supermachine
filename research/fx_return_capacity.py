"""Carry-only sensitivity arithmetic, independent of strategy performance."""
from decimal import Decimal as D
import json


def capacity():
    target = D(400)
    cap = D(1000)
    occupied = (D(1), D('.5'), D('.25'))
    # USD cost per round trip is an illustration, not a broker observation.
    trade_cost = D(1)
    rounds = D(12)
    return {
        'target_usd': target,
        'approved_cap_usd': cap,
        'assumed_occupied_notional_usd': cap,
        'illustrative_round_trips': rounds,
        'illustrative_cost_usd_per_round_trip': trade_cost,
        'scenarios': [
            dict(utilization=share,
                 gross_cash_at_annual_yields_usd={
                     str(yield_pct): cap * share * yield_pct / 100 for yield_pct in map(D, (1, 3, 5))},
                 required_cash_yield_pct_before_execution_cost=target / (cap * share) * 100,
                 required_cash_yield_pct_with_execution_cost=(target + rounds * trade_cost)
                 / (cap * share) * 100)
            for share in occupied],
        'minimum_lot_audusd_example': {
            'illustrative_usd_per_aud': D('.70'),
            'notional_usd': D(700),
            'gross_cash_usd_at_annual_5pct_full_occupancy': D(35),
            'required_cash_yield_pct_at_full_occupancy': target / D(700) * 100,
            'net_pips_to_target_at_usd_0_10_per_pip': target / D('.10'),
        },
    }


if __name__ == '__main__':
    print(json.dumps(capacity(), default=str, sort_keys=True, indent=2))
