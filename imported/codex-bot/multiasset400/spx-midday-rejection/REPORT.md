# S&P lunch-range rejection and research audit

**The frozen setup failed the development screen on both profitability and frequency.** It traded more often than the original afternoon continuation, lost after stressed costs in both windows, and expired twice. The two designated validation windows stayed unopened.

## The one setup tested

Mark the 12:00–13:30 New York range. A completed five-minute candle must close at least 0.25 points or 0.20 times the median lunchtime five-minute range beyond an edge, whichever is greater. Wait for a reversal candle to close back inside by at least 0.25 points or 0.10 times that median range, whichever is greater, within 15 minutes. Trade the first such rejection against the failed break. Put the stop beyond the executable-price extreme plus a buffer and target the range midpoint. Require at least 1:1 at the modeled fill. The last entry decision is 15:00 and the final exit is 15:45. [Exact frozen rules](PROTOCOL.md)

The signal and bracket replay live in this isolated study. The two development windows used the existing verified S&P bid/ask coverage map and common account sizing, to keep results comparable. The rule uses stressed one-second entry and exit latency with adverse spread/slippage, a $50 planned-risk cap, and the established news screen. The actual FundedNext SPX500 lot step remains unverified. [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [30-day inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd)

## Replay results at the assumed 0.01 lot minimum

| S&P development window | Executed fills over full window | Net over full window | Strict account above starting cash at expiry | Longest full-period gap | Worst strict daily P&L |
|---|---:|---:|---:|---:|---:|
| 2 Jan–23 Sep 2025 | 16 | −$81.68 | +$40.56, expired 24 Apr | 43 days | −$42.17 |
| 2 Jan–21 Sep 2026 | 22 | −$183.25 | −$146.74, expired 5 Jul | 46 days | −$46.65 |

The full-window diagnostic suspended inactivity expiry and the profit stop for attribution. The rest of the risk rules stayed in force. Fixed accounts took six and 17 trades before expiry. Their lowest marked equity was $4,936.72 and $4,771.35. Both were inside the $200 daily loss and $4,600 equity boundaries. The 0.10 minimum sensitivity produced identical outcomes. There were no entries in the decisive expiry gaps. Rejections with inadequate midpoint room accounted for two missed orders in the 2025 gap and one in the 2026 gap. The sole incomplete five-minute watch bar in 2026 was on 23 April, outside the expiry gap.

Of 41 confirmed rejections in 2025, 24 failed the minimum midpoint reward check and one was news-blocked. Of 47 in 2026, 22 failed the reward check and three were news-blocked. Every eligible executed trade fit the assumed lot minimum and sizing rules at full starting risk. The model lost an average of $5.11 and $8.33 per fill. Summing only its actual winning trades gives $222.96 and $298.45 across the full observed windows, each below $400.

## What the audit found

1. **This reversal had little evidence of a price edge even with friction stripped out.** Repricing the actual entry and exit timestamps at midpoint and the same size gave +$8.07 in 2025 and −$76.41 in 2026. The $89.75 and $106.84 gaps to stressed P&L include spread, residual slippage and the limit-target fill convention. This is a mechanical attribution check using the actual exit times. The average signed 30-minute midpoint move on qualifying fills was +0.48 and −3.17 S&P points. The second year moved against the fade on this separate fixed-horizon observation.
2. **Similar variants reuse evidence.** In the previous S&P test, widening the midday filter retained all six original 2025 fills and all four original 2026 fills. Counting them as two unrelated successes would overstate the evidence. The prior afternoon impulse candidate used different fill dates. This day's reversal logic checks a different price hypothesis but still shares S&P exposure and overlapping development periods.
3. **The earlier execution model has a demonstrated data-quality bias.** In a deterministic fixture, a trade hit its target four seconds after the signal. Adding a quote gap beginning ten minutes later caused the earlier executor to discard that completed trade. The isolated replay checks the path through its actual modeled exit. This fixture establishes the defect. It does not estimate how much any archived score moved.
4. **The $50 number is a planned risk budget.** In an earlier S&P development replay on 26 March 2026, a $49.16 planned position marked and booked −$80.79. The simulated stop executed beyond its threshold. Keep that distinction when judging whether the strategy can survive a funded account's loss rules.

For another strategy, test the economic hypothesis and a predeclared same-clock control before treating a $400 crossing as a selection signal. Check directional price response, then executable net, frequency and actual stop overruns. A new idea with a separate driver is WTI response around scheduled EIA inventories. The release calendar and FundedNext's crude-oil symbol are public. Its timestamp, bid/ask coverage, spread, commission, event restrictions and control are separate feasibility checks. [EIA release schedule](https://www.eia.gov/petroleum/supply/weekly/schedule.php) · [FundedNext tradable symbols](https://help.fundednext.com/en/articles/8224087-fundednext-tradable-assets-what-can-i-trade-on-fundednext-cfd)

## Reproduction

Run `python -B multiasset400/spx-midday-rejection/run.py` for the two development screens. Run `python -B multiasset400/spx-midday-rejection/audit.py` for the independent inspection of prior overlap, stop overshoot and simulated quote gaps.

[2025 fills and replay](2025-SCREEN.json) · [2026 fills and replay](2026-SCREEN.json) · [Prior model audit](PRIOR-AUDIT.json)
