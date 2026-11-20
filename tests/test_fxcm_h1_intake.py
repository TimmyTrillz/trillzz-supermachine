import gzip
import json
import tempfile
import unittest
from pathlib import Path
from research.fxcm_h1_intake import weeks, source_url, parse_week, stage


HEADER='DateTime,BidOpen,BidHigh,BidLow,BidClose,AskOpen,AskHigh,AskLow,AskClose\n'
DATA='2017-01-02 00:00:00,112,113,111,112.5,112.02,113.02,111.02,112.52\n2017-01-02 01:00:00,112.5,113,112,112.4,112.52,113.02,112.02,112.42\n'


def blob(txt=HEADER+DATA):return gzip.compress(txt.encode())


class FXCMIntakeTests(unittest.TestCase):
    def test_allowed_url_and_week_count(self):
        self.assertIn('/H1/USDJPY/2020/53.csv.gz',source_url('USDJPY',2020,53))
        self.assertEqual(len(weeks(2020)),53)
    def test_sealed_holdouts_fail_closed(self):
        for year in (2015,2016,2021,2024):
            with self.assertRaises(ValueError): source_url('USDJPY',year,1)
        with self.assertRaises(ValueError): source_url('AUDUSD',2017,1)
    def test_quote_side_and_order(self):
        rows=parse_week(blob(),'unit')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['AskClose'],112.52)
        self.assertEqual(rows[0]['utc_open'],'2017-01-02T00:00:00+00:00')
    def test_refuses_crossed_and_zero_quotes(self):
        for changed in [DATA.replace('112.02,113.02','112,113.02'),DATA.replace('112.02,113.02,111.02','112.02,113.02,110.02')]:
            with self.assertRaises(ValueError):parse_week(blob(HEADER+changed),'unit')
    def test_refuses_duplicate_candle(self):
        with self.assertRaises(ValueError):parse_week(blob(HEADER+DATA+DATA.splitlines()[0]+'\n'),'unit')
    def test_refuses_unexpected_timezone(self):
        with self.assertRaises(ValueError):parse_week(blob(HEADER+DATA.replace('2017-01-02 00:00:00','2017-01-02T00:00:00+01:00')),'unit')
    def test_stage_manifest_and_data_offline(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'private'
            rep=stage(['USDJPY'],[2017],out,loader=lambda url:blob(),max_weeks=1)
            self.assertEqual(rep['status'],'indicative_development_only')
            self.assertFalse(rep['execution_grade'])
            self.assertEqual(rep['outputs'][0]['bars'],2)
            self.assertEqual(len((out/'USDJPY_H1_2017.jsonl').read_text().splitlines()),2)
    def test_no_lookahead_across_iso_week_year_boundary(self):
        header=HEADER
        txt=header+DATA.replace('2017-01-02 00:00:00','2019-12-30 00:00:00').replace('2017-01-02 01:00:00','2020-01-02 01:00:00')
        with tempfile.TemporaryDirectory() as d:
            rep=stage(['USDJPY'],[2020],Path(d),loader=lambda _:blob(txt),max_weeks=1)
            self.assertEqual(rep['outputs'][0]['bars'],1)
            self.assertIn('2020-01-02', (Path(d)/'USDJPY_H1_2020.jsonl').read_text())
            self.assertNotIn('2019-12-30', (Path(d)/'USDJPY_H1_2020.jsonl').read_text())

    def test_network_failure_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'private'
            def explode(_):raise RuntimeError('blocked')
            with self.assertRaises(RuntimeError):stage(['USDJPY'],[2017],out,loader=explode,max_weeks=1)
            self.assertFalse(out.exists())
    def test_dry_run_no_network(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'private'
            r=stage(['USDCHF'],[2017],out,loader=lambda _:self.fail('called network'),dry_run=True,max_weeks=2)
            self.assertEqual(r['attempted'],2)
            self.assertFalse(out.exists())

if __name__=='__main__':unittest.main()
