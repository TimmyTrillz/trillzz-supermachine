# What it takes to pass, and to get regular payouts (2026-11-27)

**Owner's goal (in chat):** from the 5K account, "at least a 5K payout … minimum of 5K continuous payouts", with a 95% split.

## The maths every strategy has to live with
- **The two numbers that matter:** a strategy's **Sharpe**, meaning how steady its profit is compared with its swings, and how much **risk** (yearly swing) we let it take.
- **FundedNext's fixed limits:** the challenge needs +8% and then +4%, and you fail at −8% total. Our own stop is −6%.
- **Pass odds** below use a random-walk model with that profit, those limits and our −6% stop.

| Strategy quality (Sharpe) | Yearly swing | Passes both phases | Typical time | Average profit per year |
|---|---|---|---|---|
| **0.5** (our CVM bot) | 4% | 68% | 46 months | 2% |
| 0.5 | 8% | 47% | 13 months | 4% |
| 1.0 (very good) | 8% | 68% | 12 months | 8% |
| 2.0 (excellent; rare) | 8% | 91% | 8 months | 16% |
| 3.0 (world-class) | 8% | 98% | 6 months | 24% |

**What this means:**
1. **A 5K payout from a 5K account means +100% in a payout period.** With an 8% maximum loss, that is impossible for any real strategy: even a world-class one (Sharpe 3) makes about 24% a year at 8% swing. Anyone promising 100% with under 8% drawdown is selling something, and the 200,000 coin-flip-bot study shows why short "live results" fool people.
2. **Payouts come from account size × a steady edge.** At a realistic 8–16% a year:

   | Payout target (before the 95% split) | Account needed at 16%/yr | at 8%/yr |
   |---|---|---|
   | $5,000 a **year** | ~$31k | ~$62k |
   | $5,000 a **month** | ~$375k | ~$750k |

   FundedNext accounts and scaling plans are how traders reach that size. Every step needs the edge first.
3. **Adding the strategies we already rejected would *lower* profits.** Every one of them lost money after costs, so more trades of a losing kind means more losses.
4. **The real way to raise Sharpe is to combine several independent edges.**
   - Four unrelated edges of Sharpe 0.5 together give about **1.0**; sixteen give about 2.0.
   - That is how professional funds get steady returns. It is the plan below.

## Plan (realistic, in order)
1. **Leave the CVM bot running untouched.** It is our first proven edge (Sharpe about 0.5) and the live proof that the whole machine works. Changing it now would wipe out its test.
2. **Find edge #2, #3… in places unrelated to currency carry.** Your demo has 26 stock-index CFDs and 14 metals. **Trend-following across stock indices and gold** has decades of published evidence across asset classes, behaves differently from FX carry (it often makes money in crashes), and fits slow trades. Each new edge goes through the same gate → sealed test → demo steps.
3. **Combine the edges into one portfolio bot** with the same v5 safety rules. Then work out the account size and risk level that give a realistic pass and payout target, using the table above with the combined Sharpe.
4. **Only then talk about buying a challenge,** sized for the payout you want.

## Live bot check (2026-11-27, read-only)
- **Positions:** 3 open, all 0.01 lot with stops (USDCHF buy, EURUSD sell, AUDUSD buy).
- **Checks:** the replay shows 0 mismatches.
- **Next action:** the rebalance on 2026-12-01 at 02:00.
- **Data refresh:** November data is published in mid-December, so the December input refresh is best done around 20–28 December (the deadline is the last weekday of December).
