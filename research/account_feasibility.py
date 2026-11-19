"""Deterministic USD/AUDUSD feasibility arithmetic, conditional on stated lot terms."""
from decimal import Decimal as D, ROUND_CEILING
import json

from risk_offline import EQUITY_FLOOR_FRACTION


def feasibility():
    account = D('5000')
    cap = D('1000')
    min_lot = D('.01')
    units = D('100000') * min_lot
    pip_value = units * D('.0001')
    target = account * D('.08')
    floor = account * EQUITY_FLOOR_FRACTION

    def ceiling(value):
        return int(value.to_integral_value(rounding=ROUND_CEILING))

    return {
        'assumptions': 'USD account, 100,000 AUD/lot, .01 minimum; broker evidence pending',
        'target_usd': target, 'minimum_aud_units': units, 'pip_value_usd': pip_value,
        'max_usd_per_aud_for_min_lot': cap / units,
        'max_usd_per_aud_for_two_min_lots': cap / (2 * units),
        'target_net_pips_at_min_lot': (target / pip_value).quantize(D(1)),
        'net_pips_per_trade_for_target_at_12_24_36_closes': {
            str(trades): (target / (pip_value * trades)).quantize(D('.01'))
            for trades in (12, 24, 36)},
        'max_daily_atr_pips_for_3atr_stop_with_2pip_cost': (D('125') - 2) / 3,
        'max_daily_atr_pips_with_2pip_cost_and_20pip_gap': ((D('125') - 22) / 3).quantize(D('.01')),
        'target_multiple_of_opening_trade_risk': target / D('12.50'),
        'target_fraction_of_notional_cap': target / cap,
        'floor_usd': floor, 'opening_floor_cushion_usd': account - floor,
        'daily_cap_usd': D('50'), 'opening_trade_cap_usd': D('12.50'),
        'trade_cap_at_4900_usd': D('4900') * D('.0025'),
        'full_12_50_risk_losses_that_fit_daily_cap': int(D('50') / D('12.50')),
        'stop_budget_pips_at_min_lot_by_round_trip_cost_pips': {
            str(cost): D('12.50') / pip_value - cost for cost in map(D, ['0', '2', '5'])},
        'illustrative_trades_for_target_by_net_expectancy_pips': {
            str(pips): ceiling(target / (pip_value * pips)) for pips in map(D, ['1', '5', '10', '20'])},
        'illustrative_gross_notional_at_0_70_usd': units * D('.70'),
        'floor_cushion_in_opening_risk_units': (account - floor) / D('12.50'),
    }


if __name__ == '__main__':
    print(json.dumps(feasibility(), default=str, indent=2, sort_keys=True))
