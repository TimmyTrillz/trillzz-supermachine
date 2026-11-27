# ENGINE AUDIT
Code: outputs/code/engine.py (stdlib python 3.11; numpy not installed, none used).

| Check | Result / evidence |
|---|---|
| Look-ahead | `causality_test.py`: signals recomputed on data truncated at 2024.03.01 are identical to full-data signals before 2024.02.20 for all 30 candidates (S001-S030) (outputs/data_checks/causality_test.md). Rolling stats (ATR, EMA, percentile, seasonality, EWMA variance) are updated after use. |
| Fill timing | Every trade fills at OPEN of bar i+1 where i = signal bar; asserted structurally (`e=i+1`). Signals on last bar or on pre-gap bars are not emitted. |
| Bid/ask | Data are BID only. BUY pays modelled spread on entry, exits on bid; SELL enters at bid, stop/target tested on bid+spread. Spreads are hypotheses: {'EURUSD': 0.7, 'GBPUSD': 1.0, 'AUDUSD': 1.0, 'NZDUSD': 1.4} pips, x2 at 23:00-00:59 broker, stress = x1.5 plus 0.3 pip slippage per side. `spread_points` column NOT used (22%/56%/17%/20% zeros in AUD/EUR/GBP/NZD). |
| Commission | $0.07 per 0.01-lot round trip (hypothesis $7/lot). |
| Same-bar stop/target | Stop assumed first (conservative). Stop gap at fill bar open fills at open. Gaps inside holding are mostly avoided by weekend/gap flattening. |
| Exposure/overlaps | Fixed 0.01 lot; one position per symbol (cooldown in `Emitter`); up to 4 concurrent (one per pair). No martingale/grid/averaging. Every trade has stop. |
| Timestamps/DST | Broker timezone unverified. Evidence: week reopens Mon 00:00 and last Fri bar 23:45 in ~all weeks with no hour shift across US/EU DST changes, and tick-volume peaks at 15:00-17:00 broker — consistent with a NY-close-aligned server clock (GMT+2/+3 following US DST). Hence London-open/fix times in broker hours drift by 1h in the ~3 weeks per year when UK and US DST differ. Not corrected; S003/S008 flagged. |
| Missing data | ~120 gaps >15m per pair (mostly weekends, 3-4 non-weekend >1h); no duplicates/non-monotonic/bad OHLC. Pairs start 2022-10-21..27; 2022 rows = warm-up. See data_checks/. |
| Sample size | 2023: ~24.8k bars/pair, 2024: ~24.9k/pair. Trades per variant listed in ledger. |
| Daily equity | Closed P&L plus floating mark at each date's last bid close (approximate: entry reference is bid open, floating excludes entry spread). Max daily DD in DEVELOPMENT_REPORT. |
| Not done | No tick data; intrabar path unknown; no swap/rollover; no slippage beyond stress hypothesis; broker stop-level rules ignored. |
