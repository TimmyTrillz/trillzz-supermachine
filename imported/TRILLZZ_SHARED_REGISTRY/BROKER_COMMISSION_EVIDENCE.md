# FundedNext commission evidence (added 2026-11-26)

**Source:** the owner pasted the FundedNext help article "What are the commission charges for Stellar Challenges and FundedNext Accounts?" (help.fundednext.com article 10701368, dated 8 Sep 2026, effective from 12 Jan 2026 for all Stellar models). The owner also supplied a screenshot of its rate table.

| Model | Forex & Oil | Metals | Crypto | Stock |
|---|---|---|---|---|
| Stellar 1-Step | $5 | 0.0016% | 0.04% | 0.004% |
| Stellar 2-Step | $5 | 0.0016% | 0.04% | 0.004% |
| Stellar Instant | $7 | 0.0016% | 0.04% | 0.004% |
| **Stellar Lite** | **$7** | 0.0016% | 0.04% | 0.004% |

## What it settles
- **Lot basis (strong inference):** the article's metals example charges $7.14 for opening one 1.00-lot XAU trade (1 x 100 x 4466.22 x 0.0016%). That puts the forex $7 on the same per-1.00-lot scale, so it is about **$0.07 at 0.01 lot**.
- **Per side:** the separate official Symbols & Conditions page (quoted in the Arena v15/v16 work) says "Commission charged per side". The article's examples are all charged when a trade is opened, which is consistent with that.
- **Conclusion:** Stellar Lite forex costs **$7 per 1.00 lot per side, i.e. $0.14 per 0.01-lot round trip = C14 (1.4 pips on USD-quote pairs)**. C14 is now the evidence-backed primary scenario. C07 stays only as a historical sensitivity.

## What it does not settle
- Neither page explicitly states "per 1.00 lot". This is still published evidence, not a reading from a real account. A trade confirmation or account statement would make it certain.
- **1-Step and 2-Step accounts charge $5**, i.e. $0.10 per 0.01-lot round trip (1.0 pip). The owner has not chosen a model; Stellar Lite remains the planning assumption.
- Spreads, swaps and slippage are not covered by this article.

## Effect on research
- No verdict changes. Every past result only gets worse at C14 than at C07, and the Arena v15 correction already applied that.
- The M59 frozen spec (`SONNET_100/outputs/M59_FROZEN_SPEC.md`) already uses C14 as its primary cost, so it is unchanged.
