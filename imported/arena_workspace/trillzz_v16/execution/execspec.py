"""TRILLZZ v16 unified execution-cost and position-sizing specification.

Every parameter carries an evidence STATUS:
  VERIFIED_OFFICIAL  read on an official FundedNext page (URL in EVIDENCE)
  AMBIGUOUS_OFFICIAL official text exists but its unit/basis is not stated
  OBSERVED_THIRD_PARTY measured on HistData quotes (not FundedNext prices)
  HYPOTHETICAL       explicit assumption, not observed
The APPROVED P0 policy is a frozen constant; alternative policies must be built explicitly and are labelled
NOT_APPROVED.  Nothing here places orders or connects to a broker.
"""
from dataclasses import dataclass, field
from math import floor
import csv
from pathlib import Path

EVIDENCE = {
    'commission': ('AMBIGUOUS_OFFICIAL', 'https://fundednext.com/general-rules/cfds/symbols-and-conditions: Stellar Lite "$7 on Forex and Oil"; '
                   '"Commission charged per side, fixed by account model". Lot basis NOT stated.'),
    'leverage': ('VERIFIED_OFFICIAL', 'same page: Stellar Lite challenge and funded forex 1:100'),
    'triple_swap_day': ('VERIFIED_OFFICIAL', 'same page: "3x swap is charged on Wednesday for Forex"'),
    'swap_rates': ('HYPOTHETICAL', 'page: "Calculated on the interest rate difference"; per-symbol values only in MT5 symbol spec - unknown'),
    'contract_size': ('AMBIGUOUS_OFFICIAL', 'FundedNext help centre: contract size 100,000 (Opus OFFICIAL_BROKER_EVIDENCE.md); not per-symbol verified'),
    'min_lot_step': ('HYPOTHETICAL', '0.01 / 0.01 assumed; not on the official page'),
    'spreads_4pairs': ('OBSERVED_THIRD_PARTY', 'HistData 2023-24 minute-sampled medians/p90 by session (Opus EXECUTION_COST_DISTRIBUTIONS.csv)'),
    'spread_usdjpy': ('OBSERVED_THIRD_PARTY', 'HistData USDJPY 2016-01/07 sample, all-day median 0.4-0.6 pip (trillzz_x1_stage0); era-limited'),
    'slippage': ('HYPOTHETICAL', '0.1 pip per 0.01-lot market fill (base), 0.2 (stress)'),
}

@dataclass(frozen=True)
class Policy:
    name: str
    approved: bool
    max_gross_notional_usd: float
    max_nominal_stop_risk_usd: float
    daily_loss_pause_usd: float
    overall_loss_shutdown_usd: float
    initial_equity_usd: float = 5000.0

P0 = Policy('P0_APPROVED', True, 1000.0, 12.50, 50.0, 150.0)          # frozen; never modified by this module

def hypothetical_policy(name, **kw):
    base = dict(max_gross_notional_usd=1000.0, max_nominal_stop_risk_usd=12.50, daily_loss_pause_usd=50.0, overall_loss_shutdown_usd=150.0)
    base.update(kw)
    return Policy(name + '_NOT_APPROVED', False, **base)

@dataclass(frozen=True)
class SymbolSpec:
    symbol: str
    base: str
    quote: str
    pip_size: float
    contract_size: float = 100000.0
    min_lot: float = 0.01
    lot_step: float = 0.01

SYMBOLS = {s.symbol: s for s in [
    SymbolSpec('AUDUSD', 'AUD', 'USD', 0.0001), SymbolSpec('NZDUSD', 'NZD', 'USD', 0.0001),
    SymbolSpec('EURUSD', 'EUR', 'USD', 0.0001), SymbolSpec('GBPUSD', 'GBP', 'USD', 0.0001),
    SymbolSpec('USDJPY', 'USD', 'JPY', 0.01)]}

# Commission scenarios, USD per standard lot per side. Both preserved until the lot basis is confirmed.
COMMISSION = {'C07': 3.50,   # historical engines: $0.07 per 0.01-lot ROUND TRIP
              'C14': 7.00}   # official per-side reading if "$7" is per standard lot: $0.14 per 0.01-lot round trip

SESSIONS = [('Asia', 22, 7), ('London', 7, 12), ('London-NY overlap', 12, 16), ('New York', 16, 21), ('Rollover', 21, 22)]
_SPREAD_FILE = Path(__file__).resolve().parents[2] / 'trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/outputs/EXECUTION_COST_DISTRIBUTIONS.csv'

def _load_spreads():
    tab = {}
    if _SPREAD_FILE.exists():
        for r in csv.DictReader(open(_SPREAD_FILE)):
            if r['sample_era'] == '2023-24':
                tab[(r['pair'], r['session_utc'].split(' (')[0])] = (float(r['spread_median_pips']), float(r['spread_p90_pips']))
    for sess, *_ in SESSIONS:   # USDJPY: HYPOTHETICAL session-flat values from the 2016 sample, rollover widened x3
        tab[('USDJPY', sess)] = (1.5, 4.0) if sess == 'Rollover' else (0.5, 0.9)
    return tab
SPREADS = _load_spreads()

def session_of(hour_utc):
    for name, a, b in SESSIONS:
        if (a <= hour_utc < b) if a < b else (hour_utc >= a or hour_utc < b):
            return name
    raise ValueError(hour_utc)

def spread_pips(symbol, hour_utc, mode='median', constant=None):
    if constant is not None:
        return float(constant)                      # caller-supplied value; caller must label it
    med, p90 = SPREADS[(symbol, session_of(hour_utc))]
    return med if mode == 'median' else p90

def usd_per_pip(symbol, price, lots):
    s = SYMBOLS[symbol]
    per = lots * s.contract_size * s.pip_size        # in quote currency
    return per if s.quote == 'USD' else per / price  # USDJPY: JPY -> USD at the current price

def notional_usd(symbol, price, lots):
    s = SYMBOLS[symbol]
    units = lots * s.contract_size
    return units * price if s.base != 'USD' else units

def round_lots_down(symbol, lots):
    s = SYMBOLS[symbol]
    n = floor(lots / s.lot_step + 1e-9) * s.lot_step
    return round(n, 2) if n >= s.min_lot - 1e-12 else 0.0

def commission_usd(lots, scenario, sides=2):
    return COMMISSION[scenario] * lots * sides

def round_trip_cost(symbol, price, lots, hour_utc, scenario='C14', spread_mode='median', slip_pips=0.1, spread_constant=None):
    """Itemised cost of one open+close (both at market).  Spread is paid once per round trip."""
    pv = usd_per_pip(symbol, price, lots)
    sp = spread_pips(symbol, hour_utc, spread_mode, spread_constant)
    items = dict(spread_usd=sp * pv, slippage_usd=2 * slip_pips * pv * 1.0, commission_usd=commission_usd(lots, scenario))
    items['total_usd'] = sum(items.values()); items['total_pips'] = items['total_usd'] / pv
    items.update(spread_pips=sp, usd_per_pip=pv, scenario=scenario)
    return items

def nominal_stop_risk_usd(symbol, price, lots, stop_pips, hour_utc, scenario='C14', spread_mode='median', slip_entry=0.1, slip_stop=0.3, gap_allowance_pips=0.0):
    pv = usd_per_pip(symbol, price, lots)
    sp = spread_pips(symbol, hour_utc, spread_mode)
    return pv * (stop_pips + sp + slip_entry + slip_stop + gap_allowance_pips) + commission_usd(lots, scenario)

def max_lots(symbol, price, stop_pips, hour_utc, open_gross_notional_usd=0.0, policy=P0, scenario='C14', spread_mode='median'):
    """Largest lot size satisfying the per-trade risk cap AND the remaining gross-notional headroom."""
    s = SYMBOLS[symbol]; best = 0.0; lots = s.min_lot
    while lots <= 50:
        if nominal_stop_risk_usd(symbol, price, lots, stop_pips, hour_utc, scenario, spread_mode) > policy.max_nominal_stop_risk_usd + 1e-9:
            break
        if open_gross_notional_usd + notional_usd(symbol, price, lots) > policy.max_gross_notional_usd + 1e-9:
            break
        best = lots; lots = round(lots + s.lot_step, 2)
    return best

def swap_usd(symbol, price, lots, nights, points_per_night):
    """HYPOTHETICAL swap in pips per night (negative = charge); multiply nights by 3 for Wednesday rollovers upstream."""
    return points_per_night * nights * usd_per_pip(symbol, price, lots)
