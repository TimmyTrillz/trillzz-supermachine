"""Synthetic OFFLINE paper proposal guard. NO order functions, NO brokerage connectivity.

This demonstration requires independently verified risk numbers as inputs, rather
than pretending to calculate FX stop risk from a generic tick_value assumption.
It is NOT sufficient for broker use: FundedNext daily equity/rollover rules,
symbol currency conversions and 3%-at-risk must be implemented separately.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional, Tuple

D = Decimal

@dataclass(frozen=True)
class PaperAccount:
    account_id: str
    platform: str                    # "MT4" or "MT5"
    stage: str                       # "CHALLENGE" or "FUNDED"
    size_usd: Decimal
    equity_usd: Decimal
    approved_ea_addon: bool
    broker_contract_verified: bool
    firm_daily_remaining_usd: Optional[Decimal]
    cumulative_internal_day_loss_usd: Optional[Decimal]
    existing_reserved_stop_risk_usd: Optional[Decimal]
    existing_gross_notional_usd: Optional[Decimal]
    active_funded_strategy_ids: Tuple[str, ...] = ()

@dataclass(frozen=True)
class PaperOrder:
    strategy_id: str
    symbol: str
    gross_notional_usd: Optional[Decimal]
    stop_loss_usd: Optional[Decimal]
    cost_buffer_usd: Optional[Decimal]
    exact_broker_lot_grid_verified: bool
    quote_age_seconds: Optional[Decimal]
    news_permission_verified: bool
    no_cross_account_mirroring_verified: bool
    stop_attached: bool

@dataclass(frozen=True)
class PaperDecision:
    passes_offline_guard: bool
    reasons: Tuple[str, ...]


def evaluate_paper_proposal(account: PaperAccount, order: PaperOrder) -> PaperDecision:
    """Fails closed for unknown fields. A PASS is NEVER permission to send orders."""
    reasons = []
    if account.platform not in ('MT4', 'MT5'):
        reasons.append('platform_not_eligible')
    if account.stage not in ('CHALLENGE', 'FUNDED'):
        reasons.append('stage_unknown')
    if account.size_usd <= 0 or account.size_usd >= D('50000'):
        reasons.append('account_size_ineligible')
    if not account.approved_ea_addon:
        reasons.append('ea_addon_not_approved')
    if not account.broker_contract_verified:
        reasons.append('broker_contract_unknown')
    if not order.exact_broker_lot_grid_verified:
        reasons.append('broker_lot_grid_unknown')
    if not order.news_permission_verified:
        reasons.append('news_permission_unknown')
    if not order.no_cross_account_mirroring_verified:
        reasons.append('multi_account_pattern_not_cleared')
    if not order.stop_attached:
        reasons.append('stop_loss_missing')
    if account.stage == 'FUNDED' and order.strategy_id in account.active_funded_strategy_ids:
        reasons.append('same_strategy_other_funded_account')
    if not order.strategy_id.strip() or not order.symbol.strip():
        reasons.append('empty_strategy_or_symbol')
    if order.quote_age_seconds is None or order.quote_age_seconds < 0 or order.quote_age_seconds > D('2'):
        reasons.append('quote_stale_or_unknown')

    money_fields = [account.equity_usd, account.firm_daily_remaining_usd,
        account.cumulative_internal_day_loss_usd, account.existing_reserved_stop_risk_usd,
        account.existing_gross_notional_usd, order.gross_notional_usd,
        order.stop_loss_usd, order.cost_buffer_usd]
    if any(x is None or not x.is_finite() for x in money_fields):
        reasons.append('monetary_input_unverified')
        return PaperDecision(False, tuple(reasons))
    if any(x < 0 for x in money_fields[1:]) or account.equity_usd <= 0 or order.gross_notional_usd <= 0 or order.stop_loss_usd <= 0:
        reasons.append('invalid_monetary_input')
        return PaperDecision(False, tuple(reasons))

    proposed_worst_case_usd = order.stop_loss_usd + order.cost_buffer_usd
    if proposed_worst_case_usd > min(D('12.50'), account.equity_usd * D('0.0025')):
        reasons.append('per_trade_risk')
    if account.existing_gross_notional_usd + order.gross_notional_usd > D('1000'):
        reasons.append('gross_notional')
    if account.cumulative_internal_day_loss_usd + account.existing_reserved_stop_risk_usd + proposed_worst_case_usd > D('50'):
        reasons.append('internal_daily_guard')
    if account.existing_reserved_stop_risk_usd + proposed_worst_case_usd > account.firm_daily_remaining_usd:
        reasons.append('firm_remaining_guard')
    if account.equity_usd - account.existing_reserved_stop_risk_usd - proposed_worst_case_usd < D('4850'):
        reasons.append('internal_equity_floor')
    # IMPORTANT: no live order API exists. The user must also validate 3%-at-risk,
    # floating P&L, margin and rollover under their actual account's firm rules.
    return PaperDecision(not reasons, tuple(reasons))
