"""Exercise real entry points for multi-pair routing and shared budgets."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from execution_offline import D
from portfolio_replay import portfolio_backtest
from test_backtest import SETTINGS


class PortfolioTests(unittest.TestCase):
    def simulate(self, budget='200', extra_strategies=0, account_overrides=None):
        with TemporaryDirectory() as directory:
            root = Path(directory)

            def write_csv(name, header, values):
                path = root / name
                path.write_text(header + '\n' + ''.join(
                    f'2026-11-19T12:00:{stamp}+00:00,{row}\n' for stamp, row in values),
                    encoding='utf-8')
                return path

            common = SETTINGS | {'latency_ms': 0, 'max_wait_ms': 1500}
            config = {
                'markets': {'AUDUSD': common, 'NZDUSD': common},
                'account_model': {'starting_equity': '5000', 'free_margin': '100',
                                  'provider_daily_budget': budget, 'stop_gap_ticks': 2,
                                  'server_zone': 'UTC'},
            }
            if account_overrides is not None:
                config['account_model'].update(account_overrides)
            settings_file = root / 'settings.json'
            settings_file.write_text(json.dumps(config), encoding='utf-8')
            aud = write_csv('aud.csv', 'timestamp,bid,ask', [
                ('00.000', '.7000,.7002'), ('00.200', '.7000,.7002'),
                ('00.400', '.7001,.7003'), ('00.600', '.7010,.7012'),
                ('01.000', '.7000,.7002'),
            ])
            nzd = write_csv('nzd.csv', 'timestamp,bid,ask', [
                ('00.000', '.6000,.6002'), ('00.100', '.6000,.6002'),
                ('00.350', '.5990,.5992'), ('00.800', '.6000,.6002'),
                ('01.000', '.6010,.6012'),
            ])
            strategies = [
                ('trend', 'AUDUSD', write_csv(
                    'trend.csv', 'timestamp,action,stop',
                    [('00.000', 'buy,.6950'), ('00.500', 'close,')])),
                ('reversal', 'NZDUSD', write_csv(
                    'reversal.csv', 'timestamp,action,stop',
                    [('00.000', 'sell,.6050'), ('00.300', 'close,'),
                     ('00.700', 'buy,.5950'), ('00.900', 'close,')])),
            ]
            for index in range(extra_strategies):
                name = f'extra{index}'
                strategies.append((name, 'NZDUSD', write_csv(
                    f'{name}.csv', 'timestamp,action,stop', [('00.000', 'sell,.6050')])))
            return portfolio_backtest([('AUDUSD', aud), ('NZDUSD', nzd)], strategies,
                                      settings_file)

    def test_ten_strategies_share_two_pairs_and_cannot_close_each_others_positions(self):
        result = self.simulate(extra_strategies=8)
        self.assertEqual(len(result['strategy_priority']), 10)
        self.assertEqual(result['signal_counts']['strategy_conflicts'], 10)
        aud, nzd = result['trades']
        self.assertEqual((aud['signal']['symbol'], aud['signal']['strategy']), ('AUDUSD', 'trend'))
        self.assertEqual((aud['entry_price'], aud['exit_price']), (D('.7003'), D('.7009')))
        self.assertEqual((nzd['signal']['symbol'], nzd['signal']['strategy']), ('NZDUSD', 'reversal'))
        self.assertEqual((nzd['entry_price'], nzd['exit_price']), (D('.6003'), D('.6009')))
        self.assertEqual(result['ending_realized_equity'], D('5001.10'))

    def test_account_budget_rejects_both_pairs(self):
        result = self.simulate(budget='1')
        self.assertEqual(result['closed_trades'], 0)
        self.assertEqual(result['signal_counts']['account_rejections'], 2)
        self.assertEqual(result['ending_realized_equity'], D('5000'))

    def test_risk_sized_account_keeps_the_accepted_volume_through_exit(self):
        result = self.simulate(account_overrides={'size_to_risk': True, 'notional_limit': '4000'})
        self.assertEqual([trade['lots'] for trade in result['trades']], [D('.02'), D('.02')])
        self.assertEqual(result['ending_realized_equity'], D('5002.20'))

    def test_usd_base_pair_uses_exit_quote_for_currency_conversion(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            market = SETTINGS | {'latency_ms': 0, 'max_wait_ms': 1500,
                                 'contract': SETTINGS['contract'] | {'tick_size': '.001'}}
            account = {'starting_equity': '5000', 'free_margin': '100',
                       'provider_daily_budget': '200', 'stop_gap_ticks': 2,
                       'server_zone': 'UTC'}
            config = root / 'settings.json'
            config.write_text(json.dumps({'markets': {'USDJPY': market}, 'account_model': account}),
                              encoding='utf-8')
            quote_path = root / 'jpy.csv'
            quote_path.write_text(
                'timestamp,bid,ask\n'
                '2026-11-19T12:00:00.000+00:00,150.000,150.002\n'
                '2026-11-19T12:00:00.100+00:00,150.000,150.002\n'
                '2026-11-19T12:00:00.300+00:00,150.300,150.302\n', encoding='utf-8')
            signals_file = root / 'signals.csv'
            signals_file.write_text('timestamp,action,stop\n'
                                    '2026-11-19T12:00:00.000+00:00,buy,149.800\n'
                                    '2026-11-19T12:00:00.200+00:00,close,\n',
                                    encoding='utf-8')
            result = portfolio_backtest([('USDJPY', quote_path)],
                                        [('gap', 'USDJPY', signals_file)], config)
            trade, = result['trades']
            self.assertEqual(trade['entry_price'], D('150.003'))
            self.assertEqual(trade['exit_price'], D('150.299'))
            self.assertEqual(trade['net_pnl'].quantize(D('.000001')),
                             (D('296') / D('150.302') - D('.05')).quantize(D('.000001')))


if __name__ == '__main__':
    unittest.main()
