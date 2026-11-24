import gzip
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from zipfile import ZipFile,ZIP_DEFLATED
import unittest

from research.h1_failed_auction_v1 import (
    Bar,Candidate,PIP,HOUR,UTC,signal,simulate,run,risk_day,
    parse_ev_bundle,sha,reservation_usd,convert_quote_pnl
)

MON=int(datetime(2018,1,8,12,tzinfo=UTC).timestamp())
FRI=int(datetime(2017,1,20,20,tzinfo=UTC).timestamp())

def b(t,price='.70000',low=None,high=None,close=None,spread='.00004'):
    p=D(price);s=D(spread)
    lo=D(low) if low is not None else p
    hi=D(high) if high is not None else p
    c=D(close) if close is not None else p
    return Bar(t,p,hi,lo,c,p+s,hi+s,lo+s,c+s)


def emitted(symbol='AUDUSD',at=MON,side=-1):
    return Candidate(at,symbol,side,at-HOUR)


def simple_books(start=MON,pair='AUDUSD',exit_bid='.69950'):
    return {pair:{
        start:b(start),
        start+HOUR:b(start+HOUR,low='.69980',high='.70004'),
        start+2*HOUR:b(start+2*HOUR,low='.69970',high='.70003'),
        start+3*HOUR:b(start+3*HOUR,exit_bid)
    }}


class StructureGateTests(unittest.TestCase):
    def test_failed_high_uses_only_12_completed_hourly_bars(self):
        i=MON-HOUR
        data={i-k*HOUR:b(i-k*HOUR,'.7000',low='.6990',high='.7010') for k in range(1,13)}
        data[i]=b(i,'.7000',low='.6997',high='.7012',close='.7008')
        s=signal(data,'AUDUSD',i)
        self.assertEqual((s.ts,s.direction),(MON,-1))

    def test_failed_low_long(self):
        i=MON-HOUR
        data={i-k*HOUR:b(i-k*HOUR,'.7000',low='.6990',high='.7010') for k in range(1,13)}
        data[i]=b(i,'.7000',low='.6988',high='.7002',close='.6992')
        self.assertEqual(signal(data,'AUDUSD',i).direction,1)

    def test_both_sides_ambiguous_abstains(self):
        i=MON-HOUR
        data={i-k*HOUR:b(i-k*HOUR,'.7000',low='.6990',high='.7010') for k in range(1,13)}
        data[i]=b(i,'.7000',low='.6988',high='.7012',close='.7000')
        self.assertIsNone(signal(data,'AUDUSD',i))

    def test_gap_in_lookback_abstains(self):
        i=MON-HOUR
        data={i-k*HOUR:b(i-k*HOUR,'.7000',low='.6990',high='.7010') for k in range(1,12)}
        data[i]=b(i,'.7000',low='.6997',high='.7012',close='.7008')
        self.assertIsNone(signal(data,'AUDUSD',i))

    def test_shared_account_after_cost_short_and_reverse(self):
        book=simple_books()
        original=simulate(book,[emitted()],D(0))
        inverse=simulate(book,[emitted()],D(0),opposite=True)
        self.assertEqual(original['settled_trades'],1)
        self.assertEqual(D(original['net_usd']),D('.32'))
        self.assertEqual(D(inverse['net_usd']),D('-.68'))
        self.assertEqual(original['stops'],0)

    def test_slippage_both_sides(self):
        r=simulate(simple_books(),[emitted()],D(1))
        self.assertEqual(D(r['net_usd']),D('.12'))

    def test_weekend_entry_rejected_before_any_exposure(self):
        r=simulate({'AUDUSD':{FRI:b(FRI)}},[emitted(at=FRI)],D(0))
        self.assertEqual(r['settled_trades'],0)
        self.assertEqual(r['rejects']['pre_entry_weekend_blackout'],1)
        self.assertIsNone(r['unresolved_exposure'])

    def test_missing_in_session_bar_is_unresolved_no_fake_pnl(self):
        books=simple_books()
        del books['AUDUSD'][MON+2*HOUR]
        r=simulate(books,[emitted()],D(0))
        self.assertEqual(r['settled_trades'],0)
        self.assertIsNotNone(r['unresolved_exposure'])
        self.assertTrue(r['permanent_halt'])

    def test_missing_exit_bar_unresolved(self):
        books=simple_books()
        del books['AUDUSD'][MON+3*HOUR]
        r=simulate(books,[emitted()],D(0))
        self.assertEqual(r['settled_trades'],0)
        self.assertEqual(r['unresolved_exposure']['first_missing_exit_ts'],MON+3*HOUR)

    def test_stop_fills_at_adverse_H1_extreme_not_stop_price(self):
        books=simple_books()
        books['AUDUSD'][MON+HOUR]=b(MON+HOUR,'.7000',low='.6990',high='.7100')
        r=simulate(books,[emitted()],D(0))
        self.assertEqual(r['settled_trades'],1)
        self.assertEqual(r['stops'],1)
        self.assertLess(D(r['net_usd']),D('-5'))
        self.assertTrue(r['permanent_halt'])

    def test_scheduled_exit_gap_marks_equity_floor_and_halts(self):
        books=simple_books(exit_bid='.9000')
        # The short trade is stopped only by hourly observed adverse highs
        # during its hold; an unanticipated gap at the 3h exit open is settled
        # at the real worse quote, never at a fabricated fixed exit price.
        r=simulate(books,[emitted()],D(0))
        self.assertEqual(r['settled_trades'],1)
        self.assertEqual(r['stops'],0)
        self.assertTrue(r['permanent_halt'])
        self.assertLess(D(r['min_conservative_marked_equity_usd']),D(4850))
        self.assertGreaterEqual(D(r['max_conservative_intrabar_drawdown_usd']),
                                D(r['max_realized_drawdown_usd']))

    def test_same_account_overlap(self):
        books=simple_books()
        r=simulate(books,[emitted(),emitted(at=MON+HOUR)],D(0))
        self.assertEqual(r['settled_trades'],1)
        self.assertEqual(r['rejects']['shared_account_overlap'],1)

    def test_risk_day_entry_crossing_is_rejected(self):
        # 20:00 UTC = 15:00 EST, planned exit 23:00 UTC crosses 17 EST
        t=int(datetime(2018,1,8,20,tzinfo=UTC).timestamp())
        books={'AUDUSD':{t:b(t)}}
        r=simulate(books,[emitted(at=t)],D(0))
        self.assertEqual(r['rejects']['risk_day_reset_crossing'],1)

    def test_USDJPY_and_USDCHF_quote_conversion(self):
        j=b(MON,"150",low="149",high="151",spread=".004")
        c=b(MON,".9000",low=".88",high=".92",spread=".00004")
        self.assertEqual(convert_quote_pnl('USDJPY',D("150"),j),D(1))
        self.assertEqual(convert_quote_pnl('USDJPY',D("-149"),j),D(-1))
        self.assertEqual(convert_quote_pnl('USDCHF',D(".9"),c),D(1))
        self.assertGreater(reservation_usd('USDJPY',D("150"),D(2)),D(0))

    def test_wrong_slippage_scenario_refused(self):
        with self.assertRaisesRegex(ValueError,'unknown'):
            simulate(simple_books(),[emitted()],D(3))

    def test_report_6_scenarios_no_alpha(self):
        report=run(simple_books())
        self.assertEqual(len(report['runs']),6)
        self.assertEqual(report['independent_oos_days'],0)
        self.assertEqual(report['funded_deployment'],"NO_GO")

    def test_ev_bundle_sha_and_members_enforced(self):
        with TemporaryDirectory() as d:
            zipfile=Path(d)/'ev-12files.zip'
            with ZipFile(zipfile,'w',compression=ZIP_DEFLATED) as z:
                z.writestr('manifest.json',json.dumps({
                    'source':'https://evtradelabs.com/data','license':'synthetic fixture','failed':[]}))
                for pair in ('AUDUSD','USDCHF','USDJPY'):
                    for year in (2017,2018,2019,2020):
                        time_s=int(datetime(year,1,3,0,tzinfo=UTC).timestamp())
                        spread='.004' if pair=='USDJPY' else '.00004'
                        base='150' if pair=='USDJPY' else '.7000'
                        p=D(base);s=D(spread)
                        row=dict(ts=time_s,o=base,h=base,l=base,c=base,
                                 ao=str(p+s),ah=str(p+s),al=str(p+s),ac=str(p+s))
                        z.writestr(f'{pair}/H1/{year}.json.gz',
                                   gzip.compress(json.dumps([row]).encode()))
            with self.assertRaisesRegex(ValueError,'checksum'):
                parse_ev_bundle(zipfile,'0'*64)
            books,hashes=parse_ev_bundle(zipfile,sha(zipfile))
            self.assertEqual(len(hashes),12)
            self.assertEqual(len(books['USDJPY']),4)

if __name__=='__main__':unittest.main()
