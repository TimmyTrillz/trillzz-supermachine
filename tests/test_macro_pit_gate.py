import unittest
from decimal import Decimal
from research.macro_pit_gate import pre_release_gate,post_release_signal,capacity_table,EVENT_ID

F = {'event_id':EVENT_ID,'metric':'US_CORE_CPI_MOM_PERCENT_CHANGE',
     'forecast_type':'SURVEY_CONSENSUS','forecast_provider':'PROVIDER_EXAMPLE_NOT_AUTHENTICATED',
     'source_url':'https://example.com/source','capture_utc':'2026-12-10T11:00:00Z',
     'provider_published_utc':'2026-12-10T10:00:00Z','snapshot_sha256':'a'*64,
     'pre_release_archive_commit':'example-commit-not-genuine',
     'clock_to_utc_mapping_verified':True,'forecast_core_cpi_mom_pct':'0.30'}
O = {'event_id':EVENT_ID,'metric':'US_CORE_CPI_MOM_PERCENT_CHANGE',
     'official_actual_source_url':'https://www.bls.gov/news.release/cpi.htm',
     'first_publication_sha256':'b'*64,
     'first_publication_utc':'2026-12-10T13:30:00Z',
     'actual_observed_utc':'2026-12-10T13:30:05Z',
     'quote_observed_utc':'2026-12-10T13:36:05Z','source_clock_verified':True,
     'other_correlated_high_impact_news_within_holding_period':False,
     'bid':'0.7000','ask':'0.70005','actual_core_cpi_mom_pct':'0.45'}

def copy(record, **updates):return {**record,**updates}

class GateTests(unittest.TestCase):
    def test_pre_release_candidate_not_auth_pass(self):
        self.assertEqual(pre_release_gate(F)['status'],'EVIDENCE_CANDIDATE_NOT_AUTHENTICATED')
    def test_late_forecast_blocked(self):
        with self.assertRaisesRegex(ValueError,'one hour'):pre_release_gate(copy(F,capture_utc='2026-12-10T13:20:00Z'))
    def test_nowcast_not_survey(self):
        with self.assertRaisesRegex(ValueError,'nowcast'):pre_release_gate(copy(F,forecast_type='NOWCAST'))
    def test_missing_source_digest(self):
        with self.assertRaisesRegex(ValueError,'hash'):pre_release_gate(copy(F,snapshot_sha256=''))
    def test_unverified_clock_blocked(self):
        with self.assertRaisesRegex(ValueError,'clock'):pre_release_gate(copy(F,clock_to_utc_mapping_verified=False))
    def test_valid_positive_surprise_uses_short_1hour(self):
        result=post_release_signal(F,O)
        self.assertEqual(result['status'],'RESEARCH_SIGNAL_ONLY_NO_ORDER')
        self.assertEqual(result['direction'],-1)
        self.assertEqual(result['planned_exit_utc'],'2026-12-10T14:36:05+00:00')
        self.assertEqual(result['provisional_stressed_risk_reserve_usd'],'6.540')
    def test_negative_surprise_uses_long(self):
        self.assertEqual(post_release_signal(F,copy(O,actual_core_cpi_mom_pct='0.15'))['direction'],1)
    def test_minor_surprise_abstains(self):
        self.assertEqual(post_release_signal(F,copy(O,actual_core_cpi_mom_pct='0.35'))['status'],'NO_SIGNAL_SMALL_SURPRISE')
    def test_early_news_entry_blocked(self):
        with self.assertRaisesRegex(ValueError,r'T\+6'):post_release_signal(F,copy(O,quote_observed_utc='2026-12-10T13:34:59Z'))
    def test_late_entry_blocked(self):
        with self.assertRaisesRegex(ValueError,r'T\+6'):post_release_signal(F,copy(O,quote_observed_utc='2026-12-10T13:40:00Z'))
    def test_forecast_after_release_rejected(self):
        with self.assertRaisesRegex(ValueError,'one hour'):post_release_signal(copy(F,capture_utc='2026-12-10T13:31:00Z'),O)
    def test_actual_after_trade_blocks(self):
        with self.assertRaisesRegex(ValueError,'chronology'):post_release_signal(F,copy(O,actual_observed_utc='2026-12-10T13:37:00Z'))
    def test_spread_guard(self):
        self.assertEqual(post_release_signal(F,copy(O,ask='0.70010'))['status'],'NO_SIGNAL_SPREAD_FILTER')
    def test_cap_guard(self):
        self.assertEqual(post_release_signal(F,copy(O,bid='1.0100',ask='1.01005'))['status'],'NO_SIGNAL_NOTIONAL_CAP')
    def test_concurrent_news_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'correlated'):post_release_signal(F,copy(O,other_correlated_high_impact_news_within_holding_period=True))
    def test_correct_signed_threshold_inclusive(self):
        self.assertEqual(post_release_signal(F,copy(O,actual_core_cpi_mom_pct='0.40'))['direction'],-1)
    def test_expected_challenge_capacity(self):
        table=capacity_table()
        self.assertEqual(table[0]['required_mean_net_pips_per_trade'],str(Decimal('400')/(12*Decimal('.1'))))
        self.assertEqual(table[3]['eligible_trades_per_year'],96)
    def test_malformed_price_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'quotation'):post_release_signal(F,copy(O,bid='0.8000',ask='0.7000'))

if __name__=='__main__':unittest.main()
