# Account-size scenarios for the sealed CVM bot (+ edge #2 fit). DESCRIPTIVE ONLY, 2026-11-27

- **Inputs:**
  - sealed CVM results (`99d60a5a` + RA1);
  - ACCOUNT_C v5 logic in the challenge reading (realised losses not counted);
  - FundedNext pages read today: Stellar Lite page and contract-size page.
- **This is not a new trial and changes no verdict.** Code: `outputs/code/cvm_account_sizes.py`; numbers: `cvm_long/account_size_scenarios.json`.

## FundedNext facts (read 2026-11-27)
- **Sizes and prices:** Stellar Lite $5k ($32.99), $10k ($59.99), $25k ($139.99), $50k ($229.99), $100k ($399.99), $200k ($798.99).
- **The fee is refunded with the 3rd payout.**
- **Rules are the same percentages for every size:** 8% then 4% to pass, 4% daily loss, 8% max loss, 2 trading days per phase, 3% funded risk.
- **Bots are only allowed below $50k**, with the EA add-on. **$25k is the largest size a bot can run on.**
- **Contract sizes:** indices 10, gold 100 oz, silver 5,000 oz.
  - **Not published:** minimum lot and step, swap rates, trading hours.
  - **Commission:** metals 0.0018% per side; index commission not stated. Leverage for indices and commodities is 1:25 (1:15 funded).

## CVM bot at each size (v5 challenge reading; lots scale with size, so every % is the same)
| Size | CVM lots | Profit per year, 1976–2009 | Profit per year, 2010–2024 | Worst drawdown (1976–2009 / 2010–2024) | Bot allowed? |
|---|---|---|---|---|---|
| $5k | 0.01 | $85 (1.7%) | $15 (0.3%) | $465 / $367 | yes |
| $10k | 0.02 | $170 | $29 | $930 / $734 | yes |
| $25k | 0.05 | $424 | $73 | $2,324 / $1,834 | yes |
| $50k | 0.10 | $848 | $146 | $4,649 / $3,668 | **no** (no bots at $50k+) |

- **Drawdown is peak-to-trough.** FundedNext's 8% limit counts from the *starting* balance, and this replay never breached it.
- **Pass odds are the same at every size**, because every limit is a percentage:

  | Period | Pass both phases | Typical time |
  |---|---|---|
  | 1976–2009 | **64%** | about 9 years |
  | 2010–2024 | **0%** within 15 years | — |

- **Diagnostic, owner information only:** if the danger total were **3%** (exactly FundedNext's funded limit) instead of 2.4%, returns would rise to 1.04% a year in 2010–2024 (from 0.29%) and 2.15% a year in 1976–2009, with worst drawdowns of 5.6% and 10.4%.
  - **Why it matters:** the 2.4% cap usually blocks the third trade.
  - **Live bot unaffected:** it stays on v5; changing that would be a future owner decision.

## Would a monthly gold or index trade fit next to CVM?
- **Rule assumed:** CVM usually holds 2 positions, using about 1.6% of the 2.4% danger total. That leaves **one slot of up to 0.8% risk**.
- **Stop assumed:** a "proper" monthly stop of about 2× monthly volatility.

| Size | Gold (0.01 lot = 1 oz, ~$2,600) | Index CFD (contract 10; *if* min lot 0.01 = 0.1 units) | 3-position cap |
|---|---|---|---|
| $5k (slot $40) | **no**: stop only 1.5% away, touched in ~73% of months | US500 (~$600 notional): stop ~6.7%, borderline; others no | full when CVM holds 3 |
| $10k (slot $80) | **no**: stop 3% away, touched in ~50% of months | US500 yes; NDX/GER30 borderline | same |
| $25k (slot $200) | **yes**: stop ~7.6% away, touched in ~9% of months | US500, NDX, GER30 likely yes; US30 no (notional ~$4,500) | same: a 4th position needs the cap raised |

## Plain-English answer
- **At $25k, the largest account a bot is allowed on, a two-strategy bot (currency + gold/index trend) becomes mechanically possible.** The index part depends on FundedNext's minimum lot, which isn't published.
- **But the currency edge alone earns only about $73–424 a year there,** and needs about 9 years to pass, or doesn't pass at all on 2010–2024 data. A bigger account does not make passing quicker; only a **stronger combined edge** does.
- **Edge #2 has NOT passed a gate** (it failed on the published effect size). Until an edge #2 is proven, buying a bigger challenge only scales up the fee and the risk, not the payout.
