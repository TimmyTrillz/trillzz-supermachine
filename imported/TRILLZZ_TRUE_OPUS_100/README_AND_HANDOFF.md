# TRILLZZ — Owner MT5 demo specifications

**Source:** 15 owner-provided MetaTrader 5 iPhone symbol-specification screenshots, supplied 21 November 2026.

**Evidence category:** `C_OWNER_MT5_DEMO`. This is **not** a FundedNext account or verified FundedNext server. Account/server name and deposit currency were not shown.

## Confirmed demo specification fields

| Field | EURUSD | AUDUSD | GBPUSD | NZDUSD |
|---|---:|---:|---:|---:|
| Contract (units of base currency / lot) | 100,000 EUR | 100,000 AUD | 100,000 GBP | 100,000 NZD |
| Digits | 5 | 5 | 5 | 5 |
| Minimum lots | 0.01 | 0.01 | 0.01 | 0.01 |
| Maximum lots | 500 | 500 | 500 | 500 |
| Lot step | 0.01 | 0.01 | 0.01 | 0.01 |
| Spread mode | Floating | Floating | Floating | Floating |
| Stops level (points) | 0 | 0 | 0 | 0 |
| Execution | Market | Market | Market | Market |
| Trading access | Full | Full | Full | Full |
| Fill modes visible | FOK | FOK | FOK | FOK; IOC (truncated screen label) |
| Chart mode | Bid | Bid | Bid | Bid |
| Swap unit | Points | Points | Points | Points |
| Swap long (points) | −0.7 | +6.3 | −0.2 | +2.8 |
| Swap short (points) | −1.0 | −14.8 | −2.2 | −6.7 |
| Wednesday rollover multiplier | 3× | 3× | 3× | 3× |

`FOK` = Fill or Kill. `IOC` = Immediate or Cancel. NZDUSD text is visually truncated after 'Immediate or…'.

## Approximate swap effect for one 0.01-lot position

For these five-decimal, USD-quoted major FX pairs, **1 point = 0.1 pip**, and **1 point on 0.01 lot = $0.01** in quote-currency P&L. This is arithmetic derived from contract size, not independently observed deal charges.

| Pair | Long in pips / ordinary rollover | Long $ | Short in pips | Short $ |
|---|---:|---:|---:|---:|
| EURUSD | -0.070 | $-0.007 | -0.100 | $-0.010 |
| AUDUSD | +0.630 | $+0.063 | -1.480 | $-0.148 |
| GBPUSD | -0.020 | $-0.002 | -0.220 | $-0.022 |
| NZDUSD | +0.280 | $+0.028 | -0.670 | $-0.067 |

On Wednesdays the screenshots show a **3× rollover multiplier**. Swap values may vary with the demo provider and date. Do not transfer them to historic FundedNext tests.

## Margin display (incomplete and not a proof of account leverage)

The screenshots show a mobile **GBP / lot** display and tiered notional-value bands. At the first displayed band: EURUSD buy about **£838.06 per lot**, sell **£838.02**; GBPUSD buy/sell **£1,000 per lot**; NZDUSD buy **£418.13 per lot**, sell **£418.12**. AUDUSD first-band margin is **not visible** in the 15 images. Divide one-lot amounts by 100 only as a rough view of a 0.01-lot amount under the same band; margin can be dynamic and must be checked in the actual account/order calculator. `Hedged margin 100000` is a separate symbol property and should not be interpreted as a £100,000 cash requirement.

## Fields not established by the screenshots

- Exact demo broker/server name, account deposit denomination and account leverage.
- Demo commission rate or commission basis, live spread, historic spread distribution and realised slippage.
- Actual observed swap debit/credit from completed demo deals, historical swaps and FundedNext swaps.
- Tick value in the deposit currency (USD quote calculations can be derived, but account-currency conversion is unknown).
- Server UTC offset, freeze level, margin-call and stop-out percentage.
- FundedNext programme, actual trading-server conditions, purchase date, EA permissions.

## Model/data handling rules for Opus

1. Ingest `DEMO_SPECIFICATIONS.json` as `C_OWNER_MT5_DEMO`, never as `B_FUNDEDNEXT_SERVER`.
2. Update demo-mode specifications without changing prior frozen FX strategy results.
3. Run read-only validation of lot steps, pip/point conversion, swap Wednesday multiplier and derived cash risk.
4. Log differences between current assumptions and demo observations, but DO NOT call them verified FundedNext execution costs.
5. Maintain `B_FUNDEDNEXT_SERVER=UNKNOWN`, and do not unlock live order placement or the protected 2025–2026 holdout.
6. Do not infer commission from the `Spread floating` label or margin leverage from the `GBP/lot` display.

## Screenshot evidence inventory

- EURUSD: IMG_4180.png, IMG_4181.png, IMG_4182.png, IMG_4183.png
- AUDUSD: IMG_4184.png, IMG_4185.png, IMG_4186.png
- GBPUSD: IMG_4187.png, IMG_4188.png, IMG_4189.png, IMG_4190.png
- NZDUSD: IMG_4191.png, IMG_4192.png, IMG_4193.png, IMG_4194.png
