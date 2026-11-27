# S004 data-access incident log

## Incident 1 (2026-11-20, during source discovery): 2026 equity index values returned by a metadata probe
- **What:** an ECB Data Portal probe used `lastNObservations=1` **without an `endPeriod`**:
  - `FM/M....EI..HSTA` and `FM/M.U2.EUR.DS.EI.DJES50I.HSTA`.
- **What it returned:** the most recent observation of each matching series, i.e. **monthly-average** equity index
  levels for **2026-10**: Euro Stoxx 50, Euro Stoxx and sector indices, S&P 500 and Nikkei 225.
- **Seen by:** the model, in tool output.
- **Not involved:** no FX prices; no daily data; nothing written to disk.
- **Use:** none. These values are not used in any computation, file or decision.
- **Why it happened:** the probe was meant to list series keys. It should have carried `endPeriod=2024-12-31`.
- **Fix:** every later request in `src/s004_equity_sources.py` sets `endPeriod` / `coed` ≤ 2024-12-31 server-side. The
  script refuses a URL without one (tested).
- **Effect on the protected holdout:** the FX holdout (2025-26 FX prices) was not touched. S004's power gate does not
  depend on equity values at all (see S004_POWER_GATE.md).

## Incident 2 (2026-11-24, currency audit v1.00): present-day FX levels inferable from relative errors
- **What:** `TRILLZZ_CurrencyAudit` v1.00 compared OrderCalcProfit on FIXED HYPOTHETICAL prices with tick-value/hand
  conversions made at the terminal's current (2026) quotes. The written relative errors therefore encoded the ratio
  between today's rates and the hypothetical prices.
- **Consequence:** approximate present-day levels of USDJPY, USDCHF, USDCAD and GBPUSD became inferable. They were seen
  once in tool output.
- **Use:** none in any computation or decision.
- **Mitigation:**
  - numeric relative errors and pass/fail flags redacted in both the project copy (renamed
    `currency_audit_v100_REDACTED.csv`) and the terminal copy;
  - v1.01 sets the test price to the terminal's current mid *inside the terminal* and writes only errors that do not
    depend on the price level.
- **Protected FX holdout (2025-26 historical bars):** still never requested.

## Incident 3 (2026-11-24): account-currency tick values and margins reveal present-day rates
- **What:** TRILLZZ_SpecExport v1.00/v1.01 wrote SYMBOL_TRADE_TICK_VALUE and OrderCalcMargin results in the account
  currency (GBP). For USD-, JPY- and EUR-margined symbols these encode today's GBPUSD / GBPJPY / EURGBP levels. The
  first export (original four pairs) fed two deliverables; the second (new symbols) was seen in tool output.
- **Mitigation:**
  - all 48 such values are REDACTED in every project and terminal copy;
  - the two report lines quoting them are rewritten;
  - SpecExport v1.02 no longer writes them;
  - a test enforces their absence.
- **Use:** none in any research computation. The FX holdout (2025-26 historical bars) was never requested.
