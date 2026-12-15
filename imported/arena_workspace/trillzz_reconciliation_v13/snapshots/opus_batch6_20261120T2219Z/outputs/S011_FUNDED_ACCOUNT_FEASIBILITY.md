# S011 funded-account and internal-constraint feasibility

Date: 2026-11-20. Model: claude-opus-5-5. Numbers: `outputs/s011_audit/audit_numbers.json` and
S011_COMPLETE_EVENT_LEDGER.csv. **No constraint has been relaxed.** The research account stays $5,000 at 0.01 lot.

## 1. Historical internal constraints
Gross notional for an XXXUSD position = units x price, in USD. 0.01 lot = 1,000 units.

| Check | Limit | S011 at 0.01 lot per pair (frozen) | S011 at 0.04 lot per pair (batch-2 sizing idea) |
|---|---|---|---|
| Aggregate gross notional of simultaneous positions | **$1,000** | **$3,488-$3,722 on every one of the 16 days: BREACH (16/16)** | $13,953-$14,886: **BREACH (16/16), about 14-15x** |
| Single-position notional | (within the $1,000 aggregate) | EURUSD $1,049-$1,111 and GBPUSD $1,215-$1,316: **each breaches alone (32/64 trades)**. AUDUSD $634-$705, NZDUSD $576-$643: fit only one at a time | all breach |
| Per-trade risk budget (stop distance x pip value) | **$12.50** | stops 42-123 pips gives $4.20-$12.30: **compliant (0/64 over)** | $16.80-$49.20: **BREACH (64/64)** |

**Consequence:** the frozen S011 specification cannot be executed within the historical $1,000 aggregate notional
ceiling, even at the broker's minimum lot. EURUSD and GBPUSD cannot be held at all under it, and at most one of
AUDUSD or NZDUSD at a time. The 0.04-lot sizing suggested in BATCH2_FINAL_VERDICT.md breaches both constraints and is
withdrawn: that earlier feasibility table checked generic funded-style limits only, not these internal limits.

A compliant variant (for example a single AUDUSD or NZDUSD 0.01-lot position) would be a **new strategy** with a
different exposure and a quarter of the observations. It would need its own registration and cannot inherit S011's
evidence. It is **not** created or tested here, to avoid rescuing the result after the fact.

(Also recall CHALLENGE.md: the old project's $1,000 cap "is not a permission to trade" in this competition. Meeting
it would be necessary, not sufficient.)

## 2. FundedNext Stellar Lite: official rules vs our simulator
Sources (official help centre, fetched 2026-11-20; page modification dates as shown on the pages):
- Stellar Lite Account (main rules): https://help.fundednext.com/en/articles/17253939-stellar-lite-account (2026-11-05)
- Daily loss calculation: https://help.fundednext.com/en/articles/8019811-how-can-i-calculate-the-daily-loss-limit (2026-04-08)
- Maximum loss: https://help.fundednext.com/en/articles/8019915-what-is-the-maximum-loss-limit (2026-09-21)
- News trading: https://help.fundednext.com/en/articles/10701447-is-news-trading-allowed-at-fundednext (2026-09-08)
- Prohibited strategies: https://help.fundednext.com/en/articles/8020351-what-are-the-restricted-prohibited-trading-strategies-at-fundednext (2026-11-13)
- EAs: https://help.fundednext.com/en/articles/8020763-do-you-allow-eas-indicators (2026-09-08)

Not read: the help-centre search page (HTTP 403), the risk-limit article 14702245 and some linked articles. Rules
change over time; re-check before any real use.

| Rule (as stated on the pages) | Simulator treatment | S011 at 0.01 x 4 on a $5,000 basis | Status |
|---|---|---|---|
| Daily loss limit **4% of initial balance**; counts closed + floating P&L, swaps and commissions; resets 00:00 server time; same-day profit adds headroom | Simulator tracks daily MTM at day-end and, in this audit, **bar-by-bar combined floating** (close- and low-marked) | Worst intraday combined floating **-$15.00** (low-marked, 2023-07-26) vs $200 limit | Compliant. Simulator v2 day-end MTM alone would understate intraday floating; the audit adds bar-level marking |
| Max loss **8% of initial balance**, static, equity at any point | Daily MTM drawdown + intraday floating | Max DD $11.16; worst floating -$15.00 vs $400 | Compliant |
| Funded stage: **max 3% risk at any time** (realised + floating across all trades) | Open stop-risk is computed | Max open stop risk $37.50 (0.75%) at 0.01; **$150.00 = exactly 3.0% at 0.04** | 0.01 compliant; 0.04 at the limit (and already breaches the internal constraints) |
| Profit targets 8% (Phase 1), 4% (Phase 2); min 2 trading days per phase; no time limit | Not modelled as a gate | At 0.01: about $63/year means **~6.3 years** to reach Phase 1's $400 at the observed rate. At 0.04: ~1.6 years per phase | Impractical: 8 events per year |
| EAs allowed on MT4/MT5 for accounts below $50,000 with conditions (an EA page mentions a usage fee; the Stellar Lite page says free for some sizes; inconsistent); not on cTrader/Match-Trader; $50,000+ must be manual | Not applicable (no live trading) | An automated S011 would be an EA, possible only below $50k on MT4/MT5 | Conditional; any fee would be a paid add-on, not approved here |
| **Settlement window 00:00-02:00 server time**: strategies that consistently or disproportionately profit there may be reviewed, voided or terminated | Not modelled | S011 **enters at 01:00 broker time** on every trade. FundedNext states server GMT+2/+3 with DST; if its clock matches our inferred broker clock, every entry is inside the window. Profit is mostly earned later, but entry timing invites review | **Conflict risk** |
| **One-sided betting** ("multiple trades in the same direction", "concentrated directional exposure") is prohibited | Not modelled | Four simultaneous short-USD positions are textbook concentrated directional exposure | **Conflict risk** |
| **News rule, funded stage only**: for trades opened or closed within **5 minutes before or after** high-impact news on a correlated symbol, only **40% of the profit** counts; losses count fully. Challenge accounts are exempt | Not modelled | S011 **closes exactly at 14:00:00 ET**, the FOMC statement time. Whether FOMC is on FundedNext's list could not be confirmed (the list is an image), but FOMC is the canonical high-impact USD event. If it applies: funded-stage net at 0.01 falls from $127.11 to **$25.94** (wins x 0.4, losses x 1.0) | **Material conflict** in the funded stage |
| Quick Strike (trades under 30s), HFT, grid, martingale, arbitrage | n/a | Holds about 20 hours; no grid or martingale | Compliant |

## 3. Overall feasibility
- **Internal constraints: NOT feasible** as frozen (notional ceiling breached every day at the minimum lot).
- **FundedNext Stellar Lite:**
  - Loss limits are easily met at 0.01 lot.
  - The rule-conflict risks are the settlement-window entry, one-sided directional exposure and the funded-stage news
    window at the exit.
  - Event frequency (8 a year) makes the profit targets impractical.
  - Avoiding the conflicts would mean changing entry time, exit time and exposure, which is a new, untested strategy.
- Nothing here was executed on any broker or prop account. No account was created, connected or paid for.
