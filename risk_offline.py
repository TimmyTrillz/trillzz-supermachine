"""Synthetic OFFLINE paper proposal guard. NO order functions, NO brokerage connectivity.

This demonstration requires independently verified risk numbers as inputs, rather
than pretending to calculate FX stop risk from a generic tick_value assumption.
It is NOT sufficient for broker use: FundedNext daily equity/rollover rules,
symbol currency conversions and 3%-at-risk must be implemented separately.
"""
from dataclasses import dataclass
from decimal import Decimal
import re
from typing import Optional, Tuple
from unicodedata import normalize

D = Decimal
ELIGIBLE_SIZES_USD = (D('5000'), D('10000'), D('25000'))
EQUITY_FLOOR_FRACTION = D('0.97')


def canonical_id(value):
    if not isinstance(value, str):
        return ""
    canonical = normalize("NFKC", value).strip().casefold()
    # The identifier namespace uses ASCII tokens. Invisible Unicode must not
    # create another identity or silently pass through a persisted ledger.
    return canonical if re.fullmatch(r'[a-z0-9][a-z0-9._-]*', canonical) else ""


def finite_decimal(value):
    return isinstance(value, D) and value.is_finite()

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
    if not finite_decimal(account.size_usd) or account.size_usd not in ELIGIBLE_SIZES_USD:
        reasons.append('account_size_ineligible')
    if account.approved_ea_addon is not True:
        reasons.append('ea_addon_not_approved')
    if account.broker_contract_verified is not True:
        reasons.append('broker_contract_unknown')
    if order.exact_broker_lot_grid_verified is not True:
        reasons.append('broker_lot_grid_unknown')
    if order.news_permission_verified is not True:
        reasons.append('news_permission_unknown')
    if order.no_cross_account_mirroring_verified is not True:
        reasons.append('multi_account_pattern_not_cleared')
    if order.stop_attached is not True:
        reasons.append('stop_loss_missing')
    strategy = canonical_id(order.strategy_id)
    if not strategy or not isinstance(order.symbol, str) or not order.symbol.strip():
        reasons.append('empty_strategy_or_symbol')
    if account.stage == 'FUNDED':
        ids = account.active_funded_strategy_ids
        if not isinstance(ids, tuple) or any(not canonical_id(item) for item in ids):
            reasons.append('funded_strategy_inventory_unknown')
        elif strategy in {canonical_id(item) for item in ids}:
            reasons.append('same_strategy_other_funded_account')
    if not finite_decimal(order.quote_age_seconds) or not 0 <= order.quote_age_seconds <= D('2'):
        reasons.append('quote_stale_or_unknown')

    money_fields = [account.equity_usd, account.firm_daily_remaining_usd,
        account.cumulative_internal_day_loss_usd, account.existing_reserved_stop_risk_usd,
        account.existing_gross_notional_usd, order.gross_notional_usd,
        order.stop_loss_usd, order.cost_buffer_usd]
    if not all(finite_decimal(x) for x in money_fields):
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
    if ('account_size_ineligible' not in reasons
            and account.equity_usd - account.existing_reserved_stop_risk_usd - proposed_worst_case_usd
            < account.size_usd * EQUITY_FLOOR_FRACTION):
        reasons.append('internal_equity_floor')
    # IMPORTANT: no live order API exists. The user must also validate 3%-at-risk,
    # floating P&L, margin and rollover under their actual account's firm rules.
    return PaperDecision(not reasons, tuple(reasons))
