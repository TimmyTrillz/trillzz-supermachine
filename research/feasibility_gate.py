"""Pre-backtest capacity screen for minimum-lot AUDUSD research."""
from decimal import Decimal as D

def capacity_gate(*, eligible_opportunities=None, net_pips_lower_estimate=None):
    """Screen supplied independent estimates over a caller-declared horizon.

    Passing means arithmetic capacity only. Dependence, risk limits, actual
    fills and chance of hitting the floor first still need evaluation.
    """
    if eligible_opportunities is None or net_pips_lower_estimate is None:
        return {'decision': 'blocked', 'reason': 'independent opportunity and net movement evidence required'}
    if type(eligible_opportunities) is not int or eligible_opportunities <= 0:
        raise ValueError('positive count of independent risk-eligible opportunities required')
    if not isinstance(net_pips_lower_estimate, D) or not net_pips_lower_estimate.is_finite():
        raise ValueError('finite net movement estimate required')
    required = D('4000') / eligible_opportunities
    return {'decision': 'capacity_only' if net_pips_lower_estimate >= required else 'reject',
            'required_net_pips_per_opportunity': required,
            'screened_net_usd': eligible_opportunities * net_pips_lower_estimate * D('.10')}
