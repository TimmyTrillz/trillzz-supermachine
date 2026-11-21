import csv
from datetime import UTC, datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.dukascopy_mt5_bridge import prepare

BASE = int(datetime(2018,1,8,9,30,tzinfo=UTC).timestamp()*1000)

class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.src = self.root/'source.csv'
        self.out = self.root/'converted'
        self.write([{'timestamp':BASE+123,'askPrice':'0.78512','bidPrice':'0.78501'},
                    {'timestamp':BASE+456,'askPrice':'0.78512','bidPrice':'0.78504'}])

    def write(self, data, header=('timestamp','askPrice','bidPrice')):
        with self.src.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=header)
            writer.writeheader()
            writer.writerows(data)

    def test_valid_format_and_reference(self):
        report=prepare(self.src,self.out)
        self.assertEqual(report['rows'],2)
        self.assertFalse(report['actual_broker_quotes'])
        self.assertEqual((self.out/'mt5_custom_ticks.csv').read_text().splitlines()[0],
                         '2018.01.08,09:30:00.123,0.78501,0.78512,0.00000,0')
        self.assertEqual((self.out/'independent_reference.csv').read_text().splitlines()[2],
                         f'{BASE+456};0.78504;0.78512;1;0;1')
        self.assertEqual(json.loads((self.out/'manifest.json').read_text())['rows'],2)

    def test_no_overwrite(self):
        prepare(self.src,self.out)
        with self.assertRaises(FileExistsError):
            prepare(self.src,self.out)

    def test_protected_2021_rejected(self):
        self.write([{'timestamp':int(datetime(2021,1,1,tzinfo=UTC).timestamp()*1000),
                     'askPrice':'0.78512','bidPrice':'0.78501'}])
        with self.assertRaisesRegex(ValueError,'outside'):
            prepare(self.src,self.out)
        self.assertFalse(self.out.exists())

    def test_2016_rejected(self):
        self.write([{'timestamp':int(datetime(2016,12,31,tzinfo=UTC).timestamp()*1000),
                     'askPrice':'0.78512','bidPrice':'0.78501'}])
        with self.assertRaisesRegex(ValueError,'outside'):
            prepare(self.src,self.out)

    def test_backward_ticks_rejected(self):
        self.write([{'timestamp':BASE+456,'askPrice':'.78512','bidPrice':'.78501'},
                    {'timestamp':BASE+123,'askPrice':'.78512','bidPrice':'.78501'}])
        with self.assertRaisesRegex(ValueError,'backward'):
            prepare(self.src,self.out)

    def test_duplicate_timestamps_preserved(self):
        self.write([{'timestamp':BASE+123,'askPrice':'.78512','bidPrice':'.78501'},
                    {'timestamp':BASE+123,'askPrice':'.78513','bidPrice':'.78501'}])
        self.assertEqual(prepare(self.src,self.out)['rows'],2)

    def test_crossed_quote_rejected(self):
        self.write([{'timestamp':BASE+123,'askPrice':'.78500','bidPrice':'.78501'}])
        with self.assertRaisesRegex(ValueError,'crossed'):
            prepare(self.src,self.out)

    def test_nonfinite_rejected(self):
        self.write([{'timestamp':BASE+123,'askPrice':'NaN','bidPrice':'.78501'}])
        with self.assertRaisesRegex(ValueError,'nonpositive'):
            prepare(self.src,self.out)

    def test_wrong_header_rejected(self):
        self.src.write_text('date,ask,bid\na,b,c\n')
        with self.assertRaisesRegex(ValueError,'header'):
            prepare(self.src,self.out)

    def test_empty_rejected(self):
        self.write([])
        with self.assertRaisesRegex(ValueError,'empty'):
            prepare(self.src,self.out)

    def test_volume_columns_supported(self):
        self.write([{'timestamp':BASE,'askPrice':'.78512','bidPrice':'.78501',
                     'askVolume':'0.8','bidVolume':'0.4'}],
                   ('timestamp','askPrice','bidPrice','askVolume','bidVolume'))
        self.assertEqual(prepare(self.src,self.out)['rows'],1)

if __name__=='__main__': unittest.main()
