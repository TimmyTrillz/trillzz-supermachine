# Batch 8 pre-registration — new MT5 symbols: 6 indices, 10 FX crosses, 14 US stocks (2026-12-12)
Written before the export ran and before any file of these symbols was opened. Source: MetaQuotes-Demo M15 export
(TRILLZZ_HistoryExport_30, cutoff 2024-12-31), copied byte-exact with SHA256 to data\mt5_hist_copy2_20261212.
Data rule: a symbol-year is used only if bar spacing is genuinely M15 (>= 80% of the median full-year bar count of that
symbol's 2022-2024 years, and median bar gap 15 min). Daily bars built as in batch 1 (day ends 21:00 UTC).
Periods (fixed now, independent of results): for each basket, V = 2022-01-01..2024-12-31 (3 years); D = all usable
years before 2022, minimum 2 full years, else the basket is untestable (counts as fail, reported).
Baskets: IDX6 (AUS200 EUSTX50 HK50 JPN225 USTEC UK100), XFX10 (GBPAUD GBPCAD GBPJPY GBPNZD EURJPY AUDJPY EURAUD EURCHF
AUDNZD CADJPY), US14 (AAPL MSFT NVDA AMZN GOOG GOOGL META TSLA AMD NFLX INTC NKE KO BABA; GOOG/GOOGL counted as one name:
GOOGL dropped).
Rules: the batch-1 daily grid F1-F6 plus F9 (driver: US500 for indices and stocks, USDJPY for crosses), each run per
symbol and pooled per basket (max 2 open, one per symbol). Plus F13 cross-sectional stock momentum: each Monday rank US13
on 20/60/120-day return, long top 1-2 / short bottom 1-2 / long-top-short-bottom, hold 5 or 10 days, stop 1/2/3 ATR.
Costs: crosses use the trillzz-costs FX model with table spread 2.0 pips (JPY crosses 2.0, EURCHF 2.0) unless the export's
median spread is larger, plus $7/lot/side; indices: export median spread x1.0 (stress x1.5) + 0.3 index points slip/side,
no commission; stocks: export median spread, commission 0.004%/side, slip 0.03%/side, swap -(8%/360) long, -(3%/360) short,
triple Friday. Sizing $25 risk, size_infeasible skipped; minimum lot per the export's symbol spec if recorded, else 0.01
lot (indices, contract 10 -> 0.1 unit), 1 share (stocks); margin cap $1,250 x leverage (indices 25, stocks 2, FX 100).
Selection: D >= 100 trades pooled / >= 60 single; D mean > 0, t >= 2; V >= 60 trades; BH q=0.10 over all batch-8
D-passers; V mean > 0 at base and stress; >= 2 of 3 V years positive. 2025-2026 stays sealed.
