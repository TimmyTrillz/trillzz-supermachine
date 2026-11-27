# FX research sweep for BOT-3: reviewer, 2026-11-27

Owner instruction: get a winning FX strategy before any crypto work, and do ample research. Literature checked against `research/combined_attempt_register.csv` and `DO_NOT_RETEST.csv`. No returns were computed.

## 1. Why 1–2% a month is hard in FX
- Return ≈ Sharpe × volatility. The challenge's drawdown limits (internal $300, firm $400 on $5k) only allow about 4–8% a year of volatility without a high chance of busting.
- To make 12–24% a year (1–2% a month) at 4–8% volatility, a strategy needs a **Sharpe of about 2–3**.
- Single published FX strategies show Sharpe **0.4–1.0** before decay. So the target needs **several unrelated strategies combined** (roughly √N improvement), or a strategy with many independent trades.
- OPUS 1 reached the same conclusion (`REALISTIC_TIMELINE.md`).

## 2. Hidden constraint: monthly FX strategies don't fit $25 per trade on a $5k account
- Monthly FX positions need stops of about 400–500 pips (CVM: 430–520). At the 0.01-lot minimum that is $40–50 of risk, above the $25 limit.
- Stops tight enough to fit ($25 ≈ 250 pips on USD-quote pairs) get hit by ordinary monthly noise, which changes the strategy.
- `risk/RISK_POLICY.md` scales the dollar limits with account size: $10k gives $50 per trade and fits one 0.01-lot monthly position; $25k gives $125.
- **Owner decision:** monthly FX sleeves are realistic only on a $10k or $25k basis (EAs are allowed on both). The percentage target is unchanged.

## 3. Candidates screened

| ID (proposed) | Mechanism | Evidence | In register? | Reviewer screen |
|---|---|---|---|---|
| **EMOM** | **Economic momentum:** long currencies of countries whose macro fundamentals are trending up, short those trending down (Dahlquist & Hasseltoft 2020, JFE 136(1):152–167) | Published abstract (JFE 2020): annualised Sharpe **0.70** (correction 2026-11-27: the earlier "close to one" was the working-paper abstract); significant alpha after controlling for carry, momentum and value; subsumes carry's alpha. Inputs: industrial production, retail sales, unemployment (activity) and CPI, PPI (inflation) | **No** (closest: M20 rate-differential drift and M38 value, both different signals) | **TOP CANDIDATE.** Monthly; free macro data (FRED/OECD). Risks: data revisions (point-in-time vintages needed or a conservative publication lag); post-publication decay (sample ends before 2020); the §2 sizing problem. A natural partner to CVM |
| M06 | Month-end equity-hedging flow (Melvin & Prins) | ≈14 bp per 10% equity outperformance, at the month-end fix | Yes, BLOCKED (data) | **KILL on paper.** A typical ~3% monthly equity gap implies ≈4 bp (~0.4 pip) against ≈2.15 pips of FundedNext FX cost |
| — | FX time-series momentum (MOP 2012 family) | Replications: does not survive modest costs out-of-sample; weak post-2010 G10 | M01 open; S-MT1/S-MT2 failed | **DEAD** for this account |
| M36+ | Macro-surprise drift: FX responds to past surprises over weeks (CEPR DP18119; Evans & Lyons 2005) | Strong at monthly horizons in recent work | M36 BLOCKED (needs consensus forecasts) | **PARKED: needs paid consensus data** (owner decision, ≈$69 FMP check). The most promising high-frequency FX route left |
| — | Delayed overshooting after policy surprises | High-frequency identification finds immediate, not delayed, overshooting (Rüth 2020) | Close to M20/M21 | **LOW PRIORITY** |

## 4. Recommended BOT-3 plan
1. **EMOM preflight** (Chat 3), no returns:
   - exact signal definitions from the paper;
   - point-in-time handling of revisions;
   - currencies that are tradable on FundedNext;
   - trades per month, cost per trade (C14 + spread + swap);
   - stop fit at $5k and at $10k;
   - power over 2010–2024 at the paper's Sharpe;
   - which data years have already been used by CVM or other FX tests.
2. If EMOM passes preflight: seal it, get reviewer approval, run it once on 2010–2024, then combine it with CVM and measure correlation.
3. Owner decisions that unlock the most:
   - (a) $10k sizing basis for monthly FX;
   - (b) consensus-forecast data for M36.

## Sources
- [Dahlquist & Hasseltoft, Economic momentum and currency returns, JFE 2020](https://econpapers.repec.org/RePEc:eee:jfinec:v:136:y:2020:i:1:p:152-167) · [SSE summary](https://hhs.se/en/houseoffinance/outreach/news--press/news/2019/macro-fundamentals-predict-currency-returns)
- [Melvin & Prins, Equity hedging and exchange rates (ECB workshop 2013)](https://ecb.eu/events/pdf/conferences/131216/Third_FX_Workshop_MELVIN_PRINS_Equity%20hedging%20and%20exchange%20rates%20Nov%202013.pdf)
- [Menkhoff, Sarno, Schmeling & Schrimpf, Currency momentum strategies](https://faculty.washington.edu/ss1110/IF/Sarno%20Currency%20Momentum%20JFE%20(1).pdf) · [G10 momentum survivals (City, St George's)](https://www.bayes.citystgeorges.ac.uk/__data/assets/pdf_file/0006/368988/G10-momentum-paper.pdf)
- [CEPR DP18119, macro news and exchange rates](https://repec.cepr.org/repec/cpr/ceprdp/DP18119.pdf) · [Fed IFDP 823](https://www.federalreserve.gov/pubs/ifdp/2004/823/ifdp823.htm)
- [Gürkaynak, Kara, Kısacıkoğlu & Lee, Monetary policy surprises and exchange rate behavior (NBER w27819)](https://www.nber.org/papers/w27819)
