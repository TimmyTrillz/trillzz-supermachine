# Batch 3 research evidence: liquidity stress and AUDUSD reversal (S017)

Compiled 2026-11-20 by claude-opus-5-5 **before** any batch-3 return was computed. How each source was read: the
three PDFs were fetched by web-fetch helpers (which could not decode them) and their text was then decoded locally
from the saved files with a standard-library script in the session scratchpad. The methods below come from the
papers' own text, not abstracts.

## 1. What each paper actually did

| | Nagel (2012), "Evaporating Liquidity", RFS 25(7); NBER WP 17653 (Dec 2011) read | Mancini, Ranaldo & Wrampelmeyer (2013), JF 68(5); Dec 2011 version read | Corwin & Schultz (2012), JF 67(2); NBER conference version read |
|---|---|---|---|
| Market | **US equities** (daily CRSP closing prices, also quote midpoints) | **Spot FX**, EBS interdealer platform | **US equities** (validated against TAQ intraday spreads) |
| Sample | 1998-2010 (starts 1998 because of the 1997 Nasdaq order-handling reform) | Jan 2007-Dec 2009 (financial crisis), intraday | Equity stock-months over decades |
| Core construction | Each day, average of 5 reversal strategies weighting stocks by the negative of market-adjusted returns on days t-1 ... t-5, $1 long / $1 short, hedged for market exposure | Several liquidity measures: **price impact**, **return reversal** (coefficient from intraday regressions, aggregated from 1-second data), **trading cost** (spreads) and **price dispersion**; market-wide FX liquidity via averages / principal components | High-low estimator: daily highs assumed **buyer-initiated (at the ask)**, lows **seller-initiated (at the bid)**; the volatility part of the range scales with the interval, the spread part does not, so 1-day vs 2-day ranges separate them; negative estimates set to 0; overnight adjustment |
| Key result | Reversal (liquidity-provision) returns are strongly time-varying and **predicted by VIX**; they rise sharply in turmoil | Strong **commonality** of FX liquidity across currencies; less liquid pairs (**AUD/USD**, USD/CAD) are **more sensitive** to market-wide liquidity; a liquidity-risk factor explains carry returns 2007-09 | Monthly estimates correlate about 0.85 with TAQ effective spreads in equities |
| What it does NOT show | Anything about FX | That a trader profits from **reversals after FX liquidity shocks**; the paper prices liquidity *risk* in carry portfolios, it does not test a reversal trading rule | Validity on **bid-only quotes**, or on 15-minute FX bars |

## 2. Equity evidence vs FX evidence
- **Established in equities (not FX):** liquidity-provision returns (short-term reversal) are higher when market
  stress is high (Nagel); range-based spread estimation works on equity transaction prices (Corwin-Schultz).
- **Established in FX:** liquidity co-moves across currencies; AUD/USD is among the most sensitive; liquidity risk
  is priced in carry returns, all in 2007-09 EBS interdealer data (Mancini et al.).
- **Not established anywhere we read:** that stress measured from retail-broker FX price data predicts a
  profitable multi-day AUDUSD reversal. That was S017's hypothesis.

## 3. The proxy problem
- **Our data are BID-only M15 OHLC.** Corwin-Schultz relies on the high being an ask and the low being a bid. With
  bid-only quotes both are bids, so **no bid-ask spread can enter the estimator**. What remains is the relationship
  between one-bar and two-bar ranges, i.e. short-horizon price noise / transient reversal within bars.
- The pre-freeze check showed the cross-pair CS-proxy stress correlates **0.52 with realised-volatility stress**,
  confirming that much of it is volatility.
- The broker's `spread_points` field is a recorded quoted spread, but it is a bar snapshot, often 0, and was
  flagged as unreliable in CHALLENGE.md. It is used only as a descriptive alternative.
- **Conclusion:** any batch-3 stress measure is a **PROXY**. None of them measures market depth, executable spread or
  institutional liquidity withdrawal, and nothing in batch 3 can establish that liquidity was actually withdrawn.
  That is why the register compares the proxy against realised-volatility and large-move benchmarks.

## 4. Testability assessment (before results)
- Shock frequency: about 2-3% of days, giving only **10 independent events** in 2023-24 (4 in 2023, 6 in 2024).
- 2023-24 had few true liquidity crises (August 2024 carry unwind aside).
- Daily-horizon moves (AUDUSD ATR about 42-79 pips) are large relative to costs (about 3-6 pips incl. swap), so
  costs are not the binding problem. **Sample size is.**
- Pre-registered consequence: with fewer than 20 independent events the hypothesis cannot be accepted on 2023-24
  data, whatever the returns.

Research-log rows R039-R041 record these method readings.
