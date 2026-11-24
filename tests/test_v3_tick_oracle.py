import csv
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from research.v3_tick_oracle import run, parse_ticks, compare, TICK_FIELDS, LEDGER_FIELDS, START

BASE=1795428000000

def tick(s=0,bid='.7000',ask='.7001',bu=1,au=1,available=1):
    return BASE+s*1000,D(bid),D(ask),bu,au,available

class V3TickSemanticsTests(unittest.TestCase):
    def test_unchanged_quote_after_two_seconds_remains_valid(self):
        result=run([tick(),tick(3,bu=0,au=0),tick(4,bu=0,au=0),tick(3600,bu=0,au=0)],[(BASE//1000,1)])
        self.assertEqual([r['event'] for r in result['ledger']],['open','close'])
        self.assertEqual(result['diagnostics']['invalid_quote_callbacks'],0)
        self.assertEqual(result['diagnostics']['valid_quotes_with_old_change_flag'],3)
        self.assertEqual(result['ledger'][-1]['pnl_usd'],str(D('-.4000')))

    def test_invalid_crossed_halts_once_but_position_retained(self):
        result=run([tick(),tick(3,bid='.7002',ask='.7001'),tick(4,bid='0',ask='.7001'),tick(5,available=0),tick(3600)],[(BASE//1000,1)])
        self.assertEqual([r['event'] for r in result['ledger']],['open','quote_halt','close_halt'])
        self.assertEqual(result['diagnostics']['invalid_quote_callbacks'],3)
        self.assertEqual(result['diagnostics']['repeated_fault_warnings_suppressed'],2)
        self.assertEqual(result['ledger'][1]['equity_usd'],str(D(5000)))
        self.assertEqual(result['diagnostics']['exposure_open'],0)

    def test_no_tick_heartbeat_cannot_be_inferred_from_gaps(self):
        result=run([tick(),tick(60),tick(3600)],[(BASE//1000,1)])
        self.assertEqual(result['diagnostics']['max_observed_source_gap_ms'],3540000)
        self.assertEqual([x['event'] for x in result['ledger']],['open','close'])

    def test_backward_clock_halts_and_does_not_reopen(self):
        result=run([tick(),tick(3),tick(2),tick(1),tick(3600)],[(BASE//1000,1),(BASE//1000+3610,1)])
        self.assertEqual([x['event'] for x in result['ledger']],['open','clock_halt','close_halt'])
        self.assertEqual(result['diagnostics']['backward_clock_callbacks'],2)
        self.assertEqual(result['diagnostics']['repeated_fault_warnings_suppressed'],1)

    def test_single_float_risk_halt_then_close(self):
        result=run([tick(),tick(2,bid='.6400',ask='.6401')],[(BASE//1000,1)])
        self.assertEqual([x['event'] for x in result['ledger']],['open','float_halt','close_halt'])
        self.assertEqual(D(result['ledger'][-1]['equity_usd']),D('4939.6'))

    def test_no_invalid_price_settlement(self):
        result=run([tick(),tick(3,bid='0',ask='0')],[(BASE//1000,1)])
        self.assertEqual([x['event'] for x in result['ledger']],['open','quote_halt','unresolved'])
        self.assertEqual(D(result['ledger'][-1]['equity_usd']),D('5000'))
        self.assertEqual(result['diagnostics']['pending_virtual_reserve_usd'],'6.20')

    def test_preentry_crossed_quote_stops_entries(self):
        result=run([tick(bid='.7002',ask='.7001'),tick(1)],[(BASE//1000,1)])
        self.assertEqual([x['event'] for x in result['ledger']],['quote_halt'])

    def test_notional_over_cap_is_rejected(self):
        result=run([tick(0,bid='1.1000',ask='1.1001')],[(BASE//1000,1)])
        self.assertEqual([x['event'] for x in result['ledger']],['rejected'])

    def test_unordered_signals_rejected(self):
        with self.assertRaisesRegex(ValueError,'signal sequence'):
            run([tick()],[(BASE//1000,1),(BASE//1000,-1)])

    def test_invalid_hold_rejected(self):
        with self.assertRaisesRegex(ValueError,'invalid hold'):
            run([tick()],[],hold=13)

    def test_no_signal_means_no_trade(self):
        result=run([tick(),tick(3600)],[])
        self.assertEqual(result['ledger'],[])

    def test_native_csv_comparator_roundtrip_and_detects_changes(self):
        expected=run([tick(),tick(3600)],[(BASE//1000,1)])['ledger']
        with TemporaryDirectory() as d:
            p=Path(d)/'native.csv'
            with p.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=LEDGER_FIELDS,delimiter=';');w.writeheader();w.writerows(expected)
            self.assertEqual(compare(expected,p),2)
            bad=[dict(x) for x in expected];bad[-1]['pnl_usd']='0'
            with self.assertRaisesRegex(ValueError,'pnl_usd differs'):compare(bad,p)

    def test_no_2021_holdout_tick_replay(self):
        with self.assertRaisesRegex(ValueError,'predates prospective'):
            run([(1609459200000,D('.7'),D('.8'),1,1,1)],[])

    def test_parser_rejects_bad_raw_csv(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'ticks.csv'
            p.write_text(';'.join(TICK_FIELDS)+'\n'+ ';'.join([str(BASE),'.7','.8','1','1','1'])+'\n')
            self.assertEqual(len(list(parse_ticks(p))),1)
            p.write_text('bad;header\n1;2\n')
            with self.assertRaisesRegex(ValueError,'header'):list(parse_ticks(p))

if __name__=='__main__':unittest.main()
