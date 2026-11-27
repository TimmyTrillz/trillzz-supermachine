# Nasdaq opening-drive confirmation test

27 November 2026 · $5,000 Stellar Lite Phase 1 replay

**The revised entry produced zero $400 passes in two predeclared trials.** It reduced the 2021 development loss. It still lost on both unseen historical samples, and one account expired as mounting losses restricted its position size.

## Why the original lost in 2021

The original January–September 2021 trial took 53 trades and closed down $185.51 after stressed costs. Its 36 stops lost $886.27. The 13 target exits earned $560.69 and four timed exits earned $140.06. Shorts lost $286.86 across 28 trades and had eight winners. Longs earned $101.35 across 25 trades and had nine winners. Shorts lost money at all three decision times in this trial.

Among the 36 stopped trades, 25 stopped within 30 minutes of entry. On 22, the best executable quote before exit never reached half of the original stop distance in the trade's favor. This is consistent with a break being triggered without enough follow-through.

| Original signal time in New York | Trades | Net after stressed costs |
|---|---:|---:|
| 10:00 | 20 | −$55.66 |
| 10:15 | 11 | +$3.97 |
| 10:30 | 22 | −$133.83 |

The run was down $156.57 even under the base fill assumptions. Stressed execution added $28.94 to the loss. The 21-day maximum trade gap, $4,763.88 equity low and $48.73 worst intraday loss all cleared the applicable cutoffs. The failure came from a poor payoff across executed breaks. The direction and entry-time splits describe this sample.

## Revised entry

Keep the first qualifying 15-minute opening-range break and wait up to 15 minutes. Enter on the first completed five-minute candle that still closes beyond the original breakout threshold and closes in the breakout direction relative to its own open. Cancel as soon as one closes back into the opening range. Use the original direction, stop based on the signal's volatility, 2.2R target, 14:30 New York cutoff and news screen. The news window is measured from the actual entry opportunity for each variant. [Frozen protocol](CONFIRMED-PROTOCOL.md)

On the 2021 development window, this changed the stressed result from −$185.51 to −$46.43. The revised rule took 42 trades with a 22-day maximum gap and 28 stops. Its base-cost result was +$93.99. The wider difference between base and stress outcomes makes execution quality material to this version. The original 2021 replay reproduced exactly at both cost settings.

## Fresh historical results

The two predeclared cohorts supplied 48.8 million bid/ask observations across 374 exchange sessions. The fixed trials used the first 180 sessions of each cohort. Both variants saw the same tape. [2019 exchange schedule](https://ir.theice.com/files/doc_news/archive/15638cee-2935-4422-bcb4-a3733587eb8b.pdf) · [2022 exchange schedule](https://ir.theice.com/press/news-details/2021/NYSE-Group-Announces-2022-2023-and-2024-Holiday-and-Early-Closings-Calendar/default.aspx)

| Fixed trial at 0.01 lot minimum and 1:10 | Original stressed net | Revised stressed net | Revised trades | Revised lowest equity | Revised worst intraday P&L | Revised outcome |
|---|---:|---:|---:|---:|---:|---|
| 2 Jan–19 Sep 2019 | −$123.44 | **−$153.56** | 45 | $4,774.71 | −$43.17 | Below target with a 22-day maximum gap |
| 1 Oct 2021–21 Jun 2022 | −$297.41 | **−$297.97** | 46 | $4,702.03 | −$47.21 | Expired after the last fill on 19 May |

In the second window, setups kept arriving. After the last trade, the $4,700 internal equity floor limited the remaining modeled risk budget to $2.02. The next five qualifying trades needed $4.37 to $5.81 at the assumed minimum lot, so the account could size none of them and hit the 30-day cutoff. The stressed trade ledger had a maximum gap of 14 days under a constant $50 budget. Equity and daily P&L stayed within the firm's limits in both fixed tests.

At 1:25 and a 0.01 lot minimum, the revised trial finished at −$147.92 in 2019 and expired at −$296.30 in the later window. Across all 187 candidate starts per window, no revised run reached the target under any tested cost, leverage, or lot setting. At the headline stress settings, the best booked gains across those rolling starts were +$187.47 and +$157.33. The direction of the losses changed by cohort. In the later holdout, the original longs lost $305.49 while shorts gained $8.08.

## Replay and acceptance

The two dates were set in advance on previously unused historical HistData Nasdaq CFD bid and ask ticks. Each trial starts at $5,000 on its first eligible exchange date and runs for up to 180 cash-market weekdays. The model checks $400 booked profit, $200 daily loss, a $4,600 hard equity floor, two nonzero-P&L trading days under current terms, Quick Strike below 30%, and expiry at 30 calendar days without a trade. It caps planned risk at $50 and estimated margin at $1,250. The stressed fill model uses bid/ask, a one-second delay and extra slippage. The index commission assumption is zero. [HistData file format](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [FundedNext inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Minimum trading days](https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges) · [Quick Strike rule](https://help.fundednext.com/en/articles/14702484-understanding-the-quick-strike-parameter-on-fundednext)

The conservative baseline uses 1:10 leverage and the challenge sizing sensitivity uses FundedNext's published 1:25. Both evaluate 0.01 and 0.10 minimum lot sizes in 0.01 steps. FundedNext’s public NDX100 quote fields do not specify the account’s minimum volume or volume step. These remain sizing assumptions. The general rules page gives 60 days of inactivity and the dedicated FAQ gives 30. The replay enforces 30. [Symbol conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Contract specification instructions](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments)

## Reproduction

- With the saved high-impact news snapshots, use `python -B multiasset400/opening-range/confirmed.py development` and repeat with `2019` and `2021Q4-2022H1`. The JSON records setup and fill dates, execution and account summaries, exact month files and hashes.
- Retrieve the two unseen quote datasets with `python -B multiasset400/opening-range/download_histdata.py --window 2019-01-01 2019-10-01` and `python -B multiasset400/opening-range/download_histdata.py --window 2021-10-01 2022-07-01`. The replay converts HistData's fixed UTC−05 timestamps to the study's trading-session times.
- [2021 development replay](CONFIRMED-development-RESULTS.json) · [2019 fresh replay](CONFIRMED-2019-RESULTS.json) · [October 2021–June 2022 fresh replay](CONFIRMED-2021Q4-2022H1-RESULTS.json)
