# AUDUSD session study

The continuation hypothesis is that a break through a session's opening range can persist long enough to cover execution costs. The failed-break hypothesis is that checking the executable side of the quote and targeting the center of the range can capture a brief reversion without holding until the end of the window. This study uses AUDUSD to keep the tested minimum lot within the project's $1,000 gross notional ceiling.

## Rules and selection

- Test London and New York separately. Each session starts at 08:00 local time and uses the first 30 minutes to measure the midpoint range. Work only with a range of 4–25 pips. Ignore zero spreads and spreads above 1.5 pips when making decisions. Skip new entries if the gap between usable quotes exceeds 60 seconds from 08:00 through the entry window.
- From 08:30 through 09:29:59 local time, the continuation rules buy when bid is at least 1 pip above the high or sell when ask is at least 1 pip below the low. Two independent fixed stops, 6 and 10 pips from the signal-side quote, form two variants per session.
- In the failed-break variant, observe ask at least 1 pip below the low or bid at least 1 pip above the high. Enter after the midpoint returns at least 1 pip inside the breached edge while it stays on the near side of the midpoint of the range. Use an 8-pip stop. A bid reaching the midpoint for a long or an ask reaching it for a short signals a market close. A break on both sides before entry disqualifies the day.
- Each variant allows one entry per session. The time-based market exit is at 11:00 local time. Stops round outwards to the price tick. Trades use 0.01 lots, 100 ms latency and a 5 s fill window. Baseline costs are $4 per lot per side and one tick of slippage per fill. Stress doubles those two costs. The replay uses public bid/ask spreads and illustrative USD execution settings.

Develop on April–June 2026. A rule qualifies for the July–September 2026 check when it closes at least 20 trades and has positive net P&L in both cost profiles, with no overnight trades or positions left open at the end. If several qualify, choose the highest stressed net P&L, breaking a tie by rule name. Evaluate only that rule in July–September, with its parameters frozen. The MT5 evaluation comparison uses the $5,000 account's $400 and $200 targets. Closed-trade equity provides a preliminary screen. Account-specific floating equity, provider resets and native execution require separate validation.

## Reproduce

Normalize [HistData AUDUSD Generic ASCII ticks](https://www.histdata.com/f-a-q/data-files-detailed-specification/) from fixed UTC−05:00 to UTC, maintaining source row order. Retain the 08:00–11:15 weekday windows in `Europe/London` and `America/New_York`. Use the [historical quote CSV format](BACKTEST.md).

```text
python session_study.py --quotes development.csv > development.json
python session_study.py --quotes validation.csv --rule SELECTED_RULE > validation.json
```

## Development results

The April–June 2026 replay audited 1,812,024 bid/ask records. All six rules lost money in both cost profiles. The best net result was the New York 6-pip breakout at −$5.49 baseline and −$9.99 under stress. No rule qualified for selection, so the July–September validation archive remained unused for strategy evaluation.

| Rule | Closed trades | Baseline P&L | Stress P&L | Overnight trades |
|---|---:|---:|---:|---:|
| London breakout, 6 pips | 50 | −$16.40 | −$21.40 | 2 |
| London breakout, 10 pips | 50 | −$17.07 | −$22.07 | 2 |
| London fade, 8 pips | 38 | −$6.75 | −$10.55 | 0 |
| New York breakout, 6 pips | 45 | −$5.49 | −$9.99 | 0 |
| New York breakout, 10 pips | 45 | −$5.76 | −$10.26 | 0 |
| New York fade, 8 pips | 26 | −$7.01 | −$9.61 | 0 |

The highest cumulative closed-trade profit among the six development rules was $2.12 under baseline costs. The two London breakout variants also failed the no-overnight criterion. Their P&L uses only the observed session windows, which cannot reconstruct overnight stops or financing. The study remains **NO-GO** for MT5 promotion.

Normalized development CSV SHA-256 `7a5826928ebedd06381ff5c0e66af23eab49fa420a8b7d3a453cbb8fa978203a`.
