# Gold London pullback and S&P afternoon continuation

**No account passed either untouched $400 trial.** The separate development screen selected the frozen Nasdaq fade as the only eligible leg. Gold and S&P stayed outside the account. The closest standalone candidate by lowest of its two fixed-start peak gains was gold. Its best booked gain was $48.78 in 2014 and $0.19 in 2015.

## Standalone screen and holdout results

I froze the two entry rules and evaluated them on a separate January–September 2026 MetaQuotes-Demo development sample. The selection diagnostic kept the sizing and loss controls and observed the full date window without a profit cap or inactivity expiry. That gives real but sparse signals a chance to qualify for a shared account. The portfolio was fixed before reading the following holdout outcomes. The new-to-study historical bid/ask samples started on 2 January 2014 and 2 January 2015 and ended on the 180th full US cash session, 19 September and 18 September respectively. The historical dates run backwards from development, so these are historical transfer tests. [Frozen protocol](PORTFOLIO-PROTOCOL.md) · [HistData instrument and quote reference](https://www.histdata.com/f-a-q/) · [2014–15 US exchange calendar](https://ir.theice.com/press/news-details/2013/NYSE-Euronext-Announces-2015-Holiday-Calendar-and-Early-Closings/default.aspx)

| Leg | 2026 standalone selection | 2014 strict holdout | 2015 strict holdout |
|---|---|---|---|
| Gold London trend pullback | −$36.70, 15 trades through the window | −$69.02, 5 trades, expired 21 Mar | −$145.12, 10 trades, expired 4 Jun |
| S&P 500 afternoon continuation | −$82.39, internal daily stop on 26 Mar | −$1.08, 3 trades, expired 5 Mar | −$75.20, 2 trades, expired 7 Feb |
| Frozen Nasdaq fade, also the eligible account | +$61.64, 23 trades through the window | −$299.36, 14 trades, expired 22 May | $0, zero trades, expired 1 Feb |

Gold reached its $48.78 gain on 2 January 2014. After its last fill on 19 February, it went 30 calendar days without an entry and expired on 21 March, down $69.02. Its 2015 peak was $0.19 on 5 February before it expired on 4 June, down $145.12. Both fixed runs cleared the loss limits. Gold's diagnostic P&L through the full windows, with the inactivity cutoff and profit cap disabled, was −$145.44 and −$191.76. S&P's corresponding diagnostic P&L was −$8.30 and −$75.20.

The 2014 eligible account had a $4,700.64 marked equity low, a $46.02 worst intraday loss, and no booked profit above the starting balance. In 2015 it had no fills before expiry. Both stayed within the $200 daily and $4,600 static limits. Changing the simulated minimum volume from 0.01 to 0.10 lots did not create a pass. In the S&P development screening, the 26 March trade had a marked and booked loss of $80.79. It exceeded the model's $75 internal daily stop and remained inside the firm's $200 limit.

## Which genuine signals appeared during the longest gaps

The following dates come from standalone account replays with inactivity expiry disabled for attribution. The only eligible shared-account fills were Nasdaq. Gold and S&P dates show which genuine setups appeared without using them to reset the account clock.

- **2014 Nasdaq, 150 days from 22 April to the end of the observation window.** The strict account expired on 22 May. Gold generated standalone fills on 12 and 20 May. Their modeled minimum-lot risk was $3.17 and $3.06. The shared account had only about $0.63 available above its own sizing floor, so those setups could not have been sized in that account at the loss level it reached. Seven later Nasdaq signals also fell below minimum volume in the full-window diagnostic. Part of the extended observation interval had incomplete quote bars.
- **2015 Nasdaq, 62 days from account start on 2 January to first standalone fill on 5 March.** S&P traded on 5 and 8 January, and gold traded on 12 and 13 January before the Nasdaq-only account's 1 February expiry. Gold also traded on 5 February, 25 February and 4 March. Those were genuine separate setups, but both legs failed the profitability screen. The Nasdaq gap was mostly covered by the quote archive, with one incomplete signal session.
- **Gold and S&P gaps.** Gold's longest diagnostic gap was 122 days in 2014 with no other standalone fills. Its 65-day 2015 gap contained four standalone Nasdaq fills, all after the actual eligible account had expired. S&P's 183-day 2014 gap contained three actual Nasdaq account fills in April, but they arrived after S&P's standalone expiry. The longest 2015 S&P gap contained standalone gold and Nasdaq opportunities and no fills in the strict eligible account.

## Execution and coverage

The historical series are proxies. HistData identifies the index series and supplies actual bid/ask fields without naming an underlying broker CFD or listed contract. For S&P, only 36 of 180 full cash sessions in 2014 and 98 of 180 in 2015 had the required opening, consolidation and exit-window quotes. That sparse coverage weakens the stand-alone S&P conclusions for the historical windows. Its development run used the denser MetaQuotes-Demo series. The experiment confirms no qualifying account on the available tapes. [HistData tick specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

The model uses 1:25 published challenge leverage, actual bid and ask, stressed one-second latency and residual slippage, and gold commission of 0.0018% per side. The assumed minimum lot and step are 0.01 and remain unverified on the user's FundedNext account. A prior Nasdaq position takes precedence over any simultaneous S&P entry. Shared-account sizing used current equity and the same daily budget. The account cutoff was 30 calendar days without an actual modeled entry. [Instrument conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives)

## Reproduction

Run `python -B multiasset400/portfolio_tape.py COHORT LEG` for each pairing of `development`, `2014`, and `2015` with `gold`, `sp500`, and `nasdaq`. Then run `python -B multiasset400/portfolio_score.py`. The results record the development-only selection, strict account histories, and actual standalone fills inside each gap. The Nasdaq development fill dates, prices, outcomes and risk matched the existing frozen-fade ledger. The shared replay verifies aggregate daily losses and prevents concurrent positions.

[Account results and complete gap attribution](PORTFOLIO-RESULTS.json) · [Selection record](PORTFOLIO-SELECTION.json)
