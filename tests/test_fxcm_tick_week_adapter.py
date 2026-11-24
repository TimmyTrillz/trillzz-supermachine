import csv
from datetime import date
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.fxcm_tick_week_adapter import convert_week

DAY = date(2019, 1, 8)
URL = 'https://tickdata.fxcorporate.com/AUDUSD/2019/2.csv.gz'

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.gz = self.dir / '2.csv.gz'
        self.out = self.dir / 'stage'
        self.write([
            ['20190107 23:00:00.0000', '.71101', '.71112'],
            ['20190108 09:00:00.0010', '.71231', '.71244'],
            ['20190108 09:00:00.0010', '.71232', '.71244'],
            ['20190108 09:00:00.1250', '.71234', '.71249'],
            ['20190109 09:00:00.0000', '.71300', '.71310']
        ])

    def write(self, rows, header=('DateTime','Bid','Ask')):
        with gzip.open(self.gz, 'wt', newline='', encoding='utf-8') as f:
            w=csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    def convert(self, **kwargs):
        return convert_week(self.gz, self.out, DAY, source_uri=kwargs.get('source_uri',URL))

    def test_extracts_day_and_integrity(self):
        x=self.convert()
        self.assertEqual(x['records_scanned'],5)
        self.assertEqual(x['selected_day_rows'],3)
        self.assertEqual(x['duplicate_millisecond_timestamps'],1)
        self.assertEqual(len((self.out/'dukascopy_schema_AUDUSD.csv').read_text().splitlines()),4)
        self.assertEqual(json.loads((self.out/'manifest.json').read_text())['source_sha256'],x['source_sha256'])
        self.assertFalse(x['broker_equivalence'])

    def test_out_folder_refused(self):
        self.convert()
        with self.assertRaises(FileExistsError):self.convert()

    def test_pre2019_rejected(self):
        with self.assertRaisesRegex(ValueError,'authorised'):
            convert_week(self.gz,self.out,date(2018,1,8),source_uri='https://tickdata.fxcorporate.com/AUDUSD/2018/2.csv.gz')

    def test_post2020_rejected(self):
        with self.assertRaisesRegex(ValueError,'authorised'):
            convert_week(self.gz,self.out,date(2021,1,8),source_uri='https://tickdata.fxcorporate.com/AUDUSD/2021/1.csv.gz')

    def test_wrong_archive_week_rejected(self):
        with self.assertRaisesRegex(ValueError,'ISO week'):self.convert(source_uri='https://tickdata.fxcorporate.com/AUDUSD/2019/3.csv.gz')

    def test_submillisecond_fails_closed(self):
        self.write([['20190108 09:00:00.0012','.71231','.71244']])
        with self.assertRaisesRegex(ValueError,'sub-millisecond'):self.convert()
        self.assertFalse(self.out.exists())

    def test_reverse_clock_fails_closed(self):
        self.write([['20190108 09:00:00.0020','.71231','.71244'],['20190108 09:00:00.0010','.71231','.71244']])
        with self.assertRaisesRegex(ValueError,'backward'):self.convert()

    def test_crossed_fails_closed(self):
        self.write([['20190108 09:00:00.0010','.71244','.71231']])
        with self.assertRaisesRegex(ValueError,'crossed'):self.convert()

    def test_nan_fails_closed(self):
        self.write([['20190108 09:00:00.0010','NaN','.71244']])
        with self.assertRaisesRegex(ValueError,'invalid Bid'):self.convert()

    def test_empty_selected_day_fails_closed(self):
        self.write([['20190109 09:00:00.0010','.71231','.71244']])
        with self.assertRaisesRegex(ValueError,'absent'):self.convert()

    def test_bad_header_fails_closed(self):
        self.write([['20190108 09:00:00.0010','.71231','.71244']],header=('timestamp','bid','ask'))
        with self.assertRaisesRegex(ValueError,'header differs'):self.convert()

    def test_wrong_format_fails_closed(self):
        self.write([['2019-01-08 09:00:00','.71231','.71244']])
        with self.assertRaisesRegex(ValueError,'unknown FXCM'):self.convert()

if __name__=='__main__':unittest.main()
