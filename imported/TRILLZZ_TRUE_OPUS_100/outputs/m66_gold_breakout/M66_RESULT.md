# M66 gold multi-day breakout (owner's video pick): NOT A WIN at sealed costs; label OWNER_OVERRIDE_DESCRIPTIVE

Date 2026-11-27 · model claude-opus-5-5 · sealed 061e82bd, run once · `src/m66_gold_breakout.py` → `result.json`,
`trades.csv`, Backtest Lab v8.

**Gate (counted):** N = 305, cost/RMS 0.236, K 4.199 (M = 127), so S_req = **0.477**. P1 FAIL, P2 pass. That makes the
result OWNER_OVERRIDE_DESCRIPTIVE: it cannot be validated or go to demo on its own.

| | Trades | /month | Before costs | Costs | After costs | Win % | Worst drop | Years + |
|---|---|---|---|---|---|---|---|---|
| 2010-2024 | 305 | 1.7 | +$2,382 | -$3,694 | **-$1,312** | 43% | -$1,676 | 7/15 |
| 2010-2017 | 165 | 1.7 | +$1,947 | -$2,145 | -$198 | 45% | -$788 | 5/8 |
| 2018-2024 | 140 | 1.7 | +$435 | -$1,550 | **-$1,115** | 41% | -$1,165 | 2/7 |
| Info: spread $0.35 | 305 | 1.7 | +$2,701 | -$864 | +$1,837 (2010-17 +$1,678; **2018-24 +$158**) | 50% | -$449 | 9/15 |

**Win rules:**
- W1 (net > 0): no.
- **W2 (beats random twins): YES**, p = 0.002; twin median -$3,623.
- W3 (2018-2024 net > 0): no.
- W4 (9+ years positive): no.

**Challenge math:**
- **Frequency:** 1.7 trades/month, not 2-3 a week. Breakouts and one-at-a-time limit it.
- **Pass odds at 0.5% risk:** about 0% within 6 or 24 months, even at the $0.35-spread Sharpe of 0.47. The luck
  baseline at this frequency is also about 0%: too few trades to reach +8%.

**What it means:**
- The breakout direction carries some information: it beat random directions by a wide margin before costs.
- But the edge is smaller than gold's trading costs at the sealed spread, and it **faded after 2017** even at a cheap
  spread.
- The real FundedNext gold spread and commission decide the cost line. They must be measured on the real account
  spec before any further gold work.
- Closed as sealed. No re-tuning of lookback, ATR multiples or exits.

**Bot body:**
- `mql5_ea/TRILLZZ_FN_SafeBody.mq5` compiled 0/0. Not installed or attached.
- **Rules:** demo-only guard; 0.5% risk via tick value; 2% daily loss lock; max 3 entries/week; one position; no
  Friday entries; flat Friday 21:45; no entry 120 min before high-importance USD news.
- **Signal slot v1 = M66,** labelled FAILED, for demo learning only.
