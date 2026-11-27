# Data access history and scientific split (Phase 5)

Date: 2026-11-24. Model: claude-opus-5-5.

## Periods previously accessed by this project
| Period | Data | Provider | How it was used | Status now |
|---|---|---|---|---|
| 1999-01 .. 2022-09 | Daily noon FX (H.10) | Federal Reserve (public domain) | Carry (S019), value power, horizon arithmetic | Examined |
| 1994 .. 2024-12 | Monthly REER, policy rates, US CPI, OECD monthly share prices | BIS, FRED, central banks | Rate/carry/value studies | Examined |
| 2018-03, 2019-03, 2020-03, 2021-03, 2022-03 | Bid/ask ticks (4 pairs) | HistData | Spreads, time-zone and FOMC clock tests | Examined |
| 2022-10-27 .. 2024-12-31 | M15 bid candles (project development data) | Project-supplied broker export (provider identity not documented) | **Every strategy S001-S019, H1, S004 gates** | **Heavily examined: development, not a holdout** |
| 2023-02/05/08/11, 2024-02/05/08/11; EURUSD 2023-03/10, 2024-03/10 | Bid/ask ticks | HistData | Spread and cost regression, weekend gate, time-zone audit | Examined |

## Split for research using MT5 demo-server history
| Period | Role | Caveat |
|---|---|---|
| **2010-01 .. 2022-12** | **Additional development research** | Partly examined (H.10 dailies 1999-2022; HistData March samples). Not pristine. Any strategy must be preregistered before its returns on this period are computed |
| **2023-01 .. 2024-12** | Previously examined evaluation/development material | **Not a holdout.** Every earlier hypothesis used it, so a result on it cannot count as independent confirmation |
| **2025-01-01 .. 2026** | **Protected holdout. Never accessed** | All exporters stop at 2024-12-31 23:59:59 server time (hard constant), and the Python checks reject any later record |

## Provider labelling
- **Labelled sources:** MT5 demo-server bars are labelled `provider=MetaQuotes-Demo (MetaQuotes Ltd.)`. They are never
  merged with HistData or the project candles without an explicit provider column.
- **Bar spread field:** MT5's `MqlRates.spread` is a stored bar-level value (points), **not** an execution tape and
  not proof of historical fills.

## Promotion rule
- **No re-promotion:** strategies already rejected (S001-S003, S005-S010, S012, S013, S017, S018, H1, value) are
  **not** re-tested on the new history to look for a green result.
- **Variants:** any variant would be new exploratory research, registered as such.
