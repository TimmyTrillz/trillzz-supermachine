> **SUPERSEDED (risk figures only), 2026-11-26:** the risk policy is now ACCOUNT_C v3 (sealed 80b34726): a danger total of 120 that includes realised losses and pending orders, and at most 40 per trade. See CURRENT_STATUS.md. The ranked list of changes below still stands.

# What needs to change to make this work (2026-11-26)

**Done today:** the account now runs one policy, ACCOUNT_C (sealed `fc979d9f`; see `account_policy/`):
- $50 risk per trade, 3 positions open, $150 total at risk
- $100 daily loss limit, $300 overall shutdown
- $5,000 notional cap, 0.01 lot
- no minimum hold
- take-profit defaults to 4×, fixed per strategy before testing

All 8 pairs can now be traded; under P0, EURUSD, GBPUSD and EURGBP never fitted.

## First, an honest correction
The strict statistics are **not** why nothing passed. Almost every idea **lost money outright** after costs, before any statistical test was applied:
- trend following: −$3,210 over 15 years
- S040: lost in 6 of 8 years

Loosening the statistics would only have let us trade losers. You are right that we spent too long testing ideas that had no reason to work. The fix is to change *what goes in*, not to lower the bar for what comes out.

## Changes, ranked by how much they matter
**1. Only test ideas with a reason to work (no more indicator ideas).**
- Most of the 200+ tests were patterns: breakouts, RSI, session moves, YouTube bots. Nobody is forced to make those trades, so there is no reason they should keep paying.
- What does pay, in decades of published research, is being paid for taking a risk:
  - **carry:** earn the interest gap
  - **value:** cheap currencies drift back
  - **long-horizon momentum**
- From now on, only test ideas like these. *Effect: stops wasting tests, and keeps the multiple-testing penalty from growing.*

**2. Combine several of those ideas instead of betting on one.**
- A single slow strategy on 7–8 pairs gives about 2–3 truly independent bets a month, which is why proving one needs 80+ years.
- Carry, value and momentum tend to win at different times, so a combined portfolio is steadier and needs far less data to judge.
- *Effect: the only realistic way past the "too few trades" problem.*

**3. Allow more, smaller positions within the same total risk (your decision).**
- ACCOUNT_C caps open positions at 3. Allowing 5–6 positions at about $25 risk each keeps the same $150 total at risk and the same $5,000 notional, but doubles the diversification.
- *Not changed.* It needs your yes, a ledger row and a new seal.

**4. Use the real inputs these ideas need.**
- **Carry needs real swap rates** (what the broker pays or charges overnight). Today's rates can be exported read-only from your MT5 demo. Historical interest rates are free from central banks, but only with your approval to download, file by file.
- **More markets:** your MT5 demo has crosses, gold and indices. Gold (0.01 lot ≈ 1 oz, about $2,000–2,700) now fits the $5,000 cap, where under P0 it never did. Contract sizes must be checked with the read-only spec export first.

**5. Change how a slow strategy earns its way to the demo (your decision).**
- Today a slow idea has to prove itself on 15 years of our own data, which the arithmetic says can't happen.
- The alternative, already offered in True Opus, is to accept the published out-of-sample evidence. A strategy could then go to the demo once our data shows:
  1. costs and swaps are small;
  2. the mechanics work;
  3. our history doesn't **contradict** the published effect.

  The demo then provides the truly unseen data.
- **Trade-off:** weaker proof up front, so the demo must run long and untouched. Six months of monthly trades proves almost nothing about profit, only about mechanics.

**6. Set realistic money expectations.**
- At 0.01 lot with 3 positions, you hold about $3,000 notional. Currencies typically move about 8% a year, so the swing is about ±$240 a year.
- Even a good premium portfolio (annual Sharpe 0.5, which means earning half its swing) makes **about $100–150 a year on demo**.
- Typical prop-firm challenges ask for 5–10% in a month or two, which slow premia cannot deliver. The goal needs to be "a steady, verified demo record" first, not "pass a challenge fast".
- **Sizing up** (more than 0.01 lot, within the $50 risk and $5,000 notional caps) only makes sense after something works on demo. It multiplies losses just as fast.

## What stays the same
- No live money, no paid data, 2025–26 data unopened, every test pre-registered and logged, and past verdicts stand.
- The True Opus project still has the old Sleeve C rules. Give it the same instruction if you want both projects to match; I don't write into other projects.
