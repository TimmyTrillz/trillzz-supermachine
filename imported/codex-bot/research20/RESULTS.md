# Twenty-strategy results

**Decision on 26 November 2026: zero of 20 advance.** Every strategy failed the sample gate. Every strategy also failed to make money after both cost models in both AUDUSD years. In the EURUSD transfer check, no rule was profitable under stress in both available date blocks.

The screen read 55,487,678 source quote rows from 39 monthly HistData archives and produced 1,665 modeled fills across candidates, pairs and execution modes. Strategies can share a trading date or quote, and each cost model is a separate scenario. The replay used executable bid/ask, $14 round-trip commission per standard lot, and modeled latency and adverse slippage. All dates were used for development in this project. The prospective validation interval remained sealed.

## All candidates

P&L is net USD on 0.05 lots. AUD 2023 and 2024 were the primary chronological blocks. EUR transfer combines July–December 2025 and February–October 2026. Counts below are AUD stress fills.

| ID | Rule | AUD stress trades | AUD base net | AUD 2023 stress | AUD 2024 stress | EUR stress net | Gates / 6 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 15 | Two-sided sweep fade | 26 | +38.75 | -3.05 | +27.80 | -0.50 | 2 |
| 01 | Average snapback | 1 | +2.75 | +0.00 | +2.10 | +8.55 | 1 |
| 20 | Shock wick fade | 2 | -7.85 | -10.40 | +1.45 | +5.55 | 1 |
| 13 | Three-block recover | 26 | -29.70 | -40.45 | -4.45 | -33.80 | 1 |
| 05 | Wick pressure fade | 75 | -92.55 | -82.15 | -56.40 | -48.15 | 1 |
| 17 | Alternating overlap fade | 5 | -3.90 | +0.00 | -6.50 | -21.15 | 1 |
| 09 | Acceleration | 5 | -3.05 | -0.55 | -5.60 | -18.35 | 1 |
| 18 | Midrange migration | 84 | -115.55 | -71.35 | -89.75 | -163.70 | 1 |
| 04 | Efficient displacement | 43 | -71.20 | -51.25 | -41.85 | -62.40 | 1 |
| 08 | Outlier jump fade | 29 | -34.25 | -16.00 | -36.65 | -8.25 | 1 |
| 02 | Slope reclaim | 15 | -30.15 | -17.75 | -20.20 | -8.70 | 1 |
| 03 | Semivariance reversal | 69 | -90.10 | -44.35 | -85.50 | -134.90 | 0 |
| 19 | Hour disagreement retrace | 21 | -42.85 | -17.60 | -36.35 | -10.25 | 0 |
| 14 | Stepping extremes | 25 | -49.70 | -24.60 | -41.95 | -55.25 | 0 |
| 16 | Body impulse cluster | 19 | -37.20 | -30.70 | -16.05 | -34.65 | 0 |
| 07 | Close concentration | 14 | -15.30 | +11.90 | -34.95 | -25.75 | 0 |
| 12 | Median drift disagreement | 11 | -53.45 | -40.35 | -19.20 | +11.40 | 0 |
| 11 | Alternation fade | 13 | -24.90 | -5.70 | -26.40 | -27.15 | 0 |
| 06 | Compression release | 3 | -14.30 | +0.00 | -16.65 | -11.05 | 0 |
| 10 | Run exhaustion | 1 | -9.85 | -10.00 | +0.00 | +0.00 | 0 |

## Closest result and challenge replay

The two-sided sweep fade ranked first. It made $38.75 at base and $24.75 under stress on 26 AUDUSD trades. Stress lost $3.05 in 2023 and earned $27.80 in 2024. Removing the five largest stressed winners leaves -34.65 USD. The six EURUSD transfer trades lost $0.50 under stress. Its multiple-testing-adjusted p-value for AUDUSD 2024 was 0.9790.

Each strategy had 343 overlapping 180-weekday starts in each cost model. Across 20 strategies and two models, zero reached Phase 1 and zero passed both phases. An independent ledger check tested the 30-day research inactivity setting and a 60-day alternative because the two public FundedNext pages differ. Neither setting produced a Phase 1 pass. Overlapping windows are historical paths and should be interpreted together.

Historical quotes come from HistData and the calendar is an EUR/USD proxy. AUD-specific events and FundedNext fill quality still require direct validation. The data-coverage filter uses the scheduled window retrospectively to leave out unsupported quote paths. The common exit and risk settings limit these conclusions to the tested specifications. The twenty rules include related price-action ideas, so the test adjusts for searching across the batch.

## Reproduce

Run `python -B research20/screen.py` from the workspace with Python, NumPy and pandas. The `--codex-root` option points at the prior research folders with the 39 original ZIPs. The report records source and code hashes, candidate-level gates, base and stress results, and broker-model limitations.

[Frozen rules](PROTOCOL.md) · [Metrics and hashes](RESULTS.json) · [Trade ledger](TRADE-LEDGER.json) · [FundedNext trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Dedicated inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd)
