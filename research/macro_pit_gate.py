"""Prospective USD core-CPI surprise source and funded-rule feasibility gate.

This module NEVER generates orders, learns parameters, or touches price history.
Synthetic tests establish arithmetic and chronology only, not economic alpha.
"""
import argparse
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
import json
import re

UTC = timezone.utc
RELEASE_UTC = datetime(2026, 12, 10, 13, 30, tzinfo=UTC)
EVENT_ID = 'BLS-CPI-CORE-MOM-2026-11-20261210'
MIN_FORECAST_LEAD = timedelta(hours=1)
AFTER_NEWS = timedelta(minutes=6)
MAX_ENTRY_DELAY = timedelta(minutes=2)
ENTRY_SPREAD_MAX = Decimal('0.8')
SIGNAL_THRESHOLD_PP = Decimal('0.10')
STOP_PIPS = Decimal('40')
HOLD_MINUTES = 60
UNITS = Decimal('1000')
PIP = Decimal('0.0001')
COMMISSION_RT = Decimal('0.14')
USD_NOTIONAL_CAP = Decimal('1000')
ACCOUNT_RISK_CAP = Decimal('12.50')
DAILY_RISK_CAP = Decimal('50')
USD_EQUITY_FLOOR = Decimal('4850')
HEX64 = re.compile(r'^[0-9a-fA-F]{64}$')


def instant(value, field):
    if not isinstance(value, str) or not value.endswith('Z'):
        raise ValueError(f'{field}: must be ISO8601 UTC with Z')
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise ValueError(f'{field}: malformed UTC instant') from None
    if dt.tzinfo is None or dt.utcoffset() != timedelta():
        raise ValueError(f'{field}: timestamp must be UTC')
    return dt


def quantity(value, field):
    if isinstance(value, bool):
        raise ValueError(f'{field}: invalid decimal')
    try:
        x = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f'{field}: invalid decimal') from None
    if not x.is_finite():
        raise ValueError(f'{field}: nonfinite decimal')
    return x


def pre_release_gate(record):
    """A claimed forecast is NOT verified until independent archival evidence is audited."""
    if record.get('event_id') != EVENT_ID:
        raise ValueError('wrong locked release')
    if record.get('metric') != 'US_CORE_CPI_MOM_PERCENT_CHANGE':
        raise ValueError('headline/core or units substituted')
    if record.get('forecast_type') != 'SURVEY_CONSENSUS':
        raise ValueError('a nowcast or proprietary model is not survey consensus')
    if record.get('forecast_provider') in (None, ''):
        raise ValueError('missing provider')
    if not str(record.get('source_url', '')).startswith('https://'):
        raise ValueError('source URL must be HTTPS')
    for field in ('capture_utc', 'provider_published_utc'):
        if field not in record:
            raise ValueError(f'{field}: missing')
    cap = instant(record['capture_utc'], 'capture_utc')
    pub = instant(record['provider_published_utc'], 'provider_published_utc')
    if pub > cap or cap > RELEASE_UTC - MIN_FORECAST_LEAD:
        raise ValueError('forecast not demonstrably available one hour before release')
    if not HEX64.fullmatch(str(record.get('snapshot_sha256', ''))):
        raise ValueError('missing/verifiably malformed original source hash')
    if not str(record.get('pre_release_archive_commit', '')):
        raise ValueError('forecast archive needs pre-release immutable commit evidence')
    if record.get('clock_to_utc_mapping_verified') is not True:
        raise ValueError('server-to-UTC clock offset not independently verified')
    forecast = quantity(record.get('forecast_core_cpi_mom_pct'), 'forecast_core_cpi_mom_pct')
    return {'status': 'EVIDENCE_CANDIDATE_NOT_AUTHENTICATED',
            'event_id': EVENT_ID, 'forecast_pct': str(forecast),
            'capture_utc': cap.isoformat(),
            'warning': 'A recorded timestamp/hash/commit is a claim until archived source bytes and commit creation are independently inspected.'}


def post_release_signal(prior, observed):
    """Deterministic signal gating, NOT real-time executable trade instruction.

    Requires separate authenticity audit of pre-release forecast and actual publication.
    Candidate enter window [T+6m, T+8m], fixed 60m hold from fill.
    """
    pre_release_gate(prior)
    if observed.get('event_id') != EVENT_ID:
        raise ValueError('wrong release result')
    if observed.get('metric') != 'US_CORE_CPI_MOM_PERCENT_CHANGE':
        raise ValueError('actual metric mismatch')
    if not str(observed.get('official_actual_source_url', '')).startswith('https://www.bls.gov/'):
        raise ValueError('actual must cite first official BLS publication')
    if not HEX64.fullmatch(str(observed.get('first_publication_sha256', ''))):
        raise ValueError('first public release must be archived and hashed')
    public = instant(observed['first_publication_utc'], 'first_publication_utc')
    actual_seen = instant(observed['actual_observed_utc'], 'actual_observed_utc')
    quote_seen = instant(observed['quote_observed_utc'], 'quote_observed_utc')
    if not (RELEASE_UTC <= public <= actual_seen <= quote_seen):
        raise ValueError('publication, observation, or quote chronology invalid')
    start = RELEASE_UTC + AFTER_NEWS
    if quote_seen < start or quote_seen > start + MAX_ENTRY_DELAY:
        raise ValueError('outside frozen T+6 to T+8 minute entry window')
    if observed.get('source_clock_verified') is not True:
        raise ValueError('quote server time not independently mapped to UTC')
    if observed.get('other_correlated_high_impact_news_within_holding_period') is not False:
        raise ValueError('other correlated high-impact news not excluded')
    bid = quantity(observed.get('bid'), 'bid')
    ask = quantity(observed.get('ask'), 'ask')
    if bid <= 0 or ask <= bid:
        raise ValueError('invalid executable quotation')
    spread = (ask - bid) / PIP
    if spread > ENTRY_SPREAD_MAX:
        return {'status':'NO_SIGNAL_SPREAD_FILTER','spread_pips':str(spread)}
    if ask*UNITS > USD_NOTIONAL_CAP:
        return {'status':'NO_SIGNAL_NOTIONAL_CAP','notional_usd':str(ask*UNITS)}
    forecast = quantity(prior['forecast_core_cpi_mom_pct'], 'forecast_core_cpi_mom_pct')
    surprise = quantity(observed.get('actual_core_cpi_mom_pct'), 'actual_core_cpi_mom_pct') - forecast
    # + surprise => stronger USD in preregistered hypothesis => short AUDUSD.
    if abs(surprise) < SIGNAL_THRESHOLD_PP:
        return {'status':'NO_SIGNAL_SMALL_SURPRISE','surprise_pp':str(surprise)}
    direction = -1 if surprise >= SIGNAL_THRESHOLD_PP else 1
    # Stop reserve: 40 pip stop + adverse 2-pip slippage per side, 1.4-pip fee, 20-pip gap buffer.
    max_modeled_reserve_usd = (STOP_PIPS + Decimal('4') + Decimal('1.4') + Decimal('20')) * Decimal('.10')
    if max_modeled_reserve_usd > ACCOUNT_RISK_CAP or max_modeled_reserve_usd > DAILY_RISK_CAP:
        raise ValueError('conservative risk reservation exceeds internal cap')
    return {'status':'RESEARCH_SIGNAL_ONLY_NO_ORDER', 'direction':direction,
            'surprise_pp':str(surprise), 'spread_pips':str(spread),
            'theoretical_entry_utc':quote_seen.isoformat(),
            'planned_exit_utc':(quote_seen+timedelta(minutes=HOLD_MINUTES)).isoformat(),
            'stop_pips':str(STOP_PIPS),
            'provisional_stressed_risk_reserve_usd':str(max_modeled_reserve_usd),
            'commission_roundtrip_usd':str(COMMISSION_RT),
            'independent_edge_evidence':False,
            'funded_execution_authorized':False}


def capacity_table(opportunities_per_year=(12,24,48,96), target_usd=Decimal('400')):
    """Pure arithmetic: required net pip yield if every opportunity trades."""
    target = quantity(target_usd, 'target_usd')
    if target <= 0:
        raise ValueError('target must be positive')
    return [{'eligible_trades_per_year': n,
             'required_mean_net_usd_per_trade': str(target / n),
             'required_mean_net_pips_per_trade': str(target / (n * UNITS * PIP)),
             'assumes_all_opportunities_trade':True}
            for n in opportunities_per_year if n > 0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--forecast-json', type=Path)
    ap.add_argument('--observed-json', type=Path)
    a=ap.parse_args()
    result = {'release_id':EVENT_ID,'scheduled_release_utc':RELEASE_UTC.isoformat(),
              'capacity_table':capacity_table(), 'alpha_validated':False,
              'funded_deployment':'NO_GO'}
    if a.observed_json and not a.forecast_json:
        raise SystemExit('actual requires locked pre-release forecast')
    if a.forecast_json:
        prior=json.loads(a.forecast_json.read_text(encoding='utf-8'))
        result['forecast']=pre_release_gate(prior)
        if a.observed_json:
            result['post_release']=post_release_signal(prior,json.loads(a.observed_json.read_text(encoding='utf-8')))
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__ == '__main__':
    main()
