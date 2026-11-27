# MT5 demo-server history: availability and quality

Date: 2026-11-24. Model: claude-opus-5-5.

**Scripts:**
- `src/mt5_pilot_quality.py` (pilot) → `outputs/mt5/pilot_quality.json`;
- `src/mt5_history_quality.py` (full export) → `outputs/mt5/history_quality.json`, `HISTORY_MANIFEST.csv`;
- `outputs/mt5/weekend_edges_by_year.json`.

## 1. What the server actually provides (measured; `MT5_HISTORY_AVAILABILITY.csv`)
| Series | 2010-2024 availability |
|---|---|
| M15, H1, D1 (all 4 pairs) | **Every year present.** 24,583-24,916 M15 bars per year, 6,150-6,232 H1 and 259-261 D1. All series synchronised |
| M1 | **0 bars returned for every year** through this terminal, although the server's first-date property reports 1971-1994. Cause not established; M1 is not needed for M15/H1/D1 research. Recorded, not assumed |
| Ticks (bid and ask) | 1-hour samples: **none in 2010-2011**; present from 2012 to 2024 (742-14,469 quotes per hour). Every quote carries both bid and ask. **Not exported in full:** only one pilot week |
| Earliest server dates | EURUSD 1971-01-04, AUDUSD 1993-04-27, GBPUSD 1993-05-12, NZDUSD 1994-02-01 (server metadata; not requested before 2010) |
| Sync | Server download succeeded. The first measurement run (30 s waits per series) was stopped after 32 min; a rerun with short waits completed |

## 2. Integrity of the full export (1,487,450 bars)
| Check | Result |
|---|---|
| Records ≥ 2025-01-01 | **0** |
| Duplicates / out-of-order / off the 15-min grid | 0 / 0 / 0 |
| OHLC violations (low > open/close or high < open/close) | 0 |
| Sunday bars | 0 |
| Missing weekday bars | 0.2-1.9% of weekday slots per year. 4,181 intraweek missing bars, mostly market holidays (24-26 Dec, 1 Jan) and a 1 May 2014 outage. Listed per chunk in `history_quality.json` |
| Open vs previous close jumps > 20 pips | 102 across 60 files (event-driven moves; not removed, not filled) |

## 3. Timestamps and daylight saving
| Era | Evidence | Reading |
|---|---|---|
| **2015-2024** | Weekend edges: Monday 00:00 open; last bar Friday **23:45** (47-49 weeks a year), and Friday **22:45** in the 3-4 US/EU mismatch weeks | Server = **UTC+2 / UTC+3 on EU daylight-saving dates**, with the market closing at 17:00 New York. This matches the project's broker-clock hypothesis |
| 2019-03, 2023-02, 2024-05 | **Per-day** close alignment against HistData (UTC under the verified HISTDATA_V12 convention): the best offset equals the EU-DST offset on **every day** (21 + 20 + 23 days per pair) | Confirmed independently |
| **2010-2014** | Friday last bar mostly **22:45 / 23:00** (not 23:45), varying through the year | **Different and unverified convention** (feed or server-clock change around 2015). Time-of-day research must not use 2010-2014 until it is verified (e.g. with FOMC timing). Daily and weekly horizons are only mildly affected |

## 4. Spreads: units and reliability
- **Units:** `MqlRates.spread` is in **points**; 10 points = 1 pip on these 5-digit pairs.
- **The bar field is unusable as a cost estimate:**
  - Median by era: 2010-12 1.0-3.4 pips; 2013-20 0.1-2.1 pips; 2021-24 about **0**.
  - EURUSD bars carry spread 0 in **82-84%** of 2023-24 bars.
  - It behaves like a within-bar minimum and depends on the feed era.
- **Pilot ticks** (13-17 May 2024):
  - EURUSD: median 0.2 pip, p99 3.2; **27% of quotes have zero spread**.
  - AUDUSD: median 0.5 pip, p99 2.1.
- **Decision:** research costs stay on the conservative HistData-based model (BASE) plus the official commission
  reading. MT5 demo spreads are **narrower** than HistData for AUDUSD (0.5 vs 0.9 pip) and are not used to make costs
  more favourable.

## 5. Pilot verdict
**PASS** for structure, chronology, OHLC, clock (2015+) and cutoff. **Conditional** for spreads: they are not usable,
as above. The full export was run only after the pilot.
