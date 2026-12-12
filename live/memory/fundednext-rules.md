---
name: FundedNext Stellar Lite $5K rules
description: Current challenge rules and where the repo's risk guard falls short
---
Checked 2026-12-12 against help.fundednext.com article 17253939 and fundednext.com/general-rules:
- Targets: P1 8% ($400), P2 4% ($200), closed trades only. No time limit.
- Daily loss 4% of initial ($200): realized + floating + swap + commission; resets 0:00 server time (tz not stated).
- Max loss 8% static: balance or equity never below $4,600.
- Min 2 trading days per phase; a day counts only with a trade of non-zero P&L.
- Inactivity: no trade in 60 consecutive days deactivates account.
- Quick Strike (closed <30s) must stay below 30% at all times.
- EAs allowed under $50K with add-on. Funded: 3% max risk at any time; news +/-5 min profit counts 40%.

Repo state (TimmyTrillz/trillzz-supermachine, 2026-12-12): research scaffold only, no strategy/EA. Only risk code is risk_offline.py, an offline pre-trade guard with stricter internal caps ($12.50/trade, $50/day, $4,850 floor, $1,000 notional). Gaps: no live equity monitor/kill switch, no server-day rollover, no Quick Strike hold-time check, no trading-day/inactivity tracking, no weekend/gap handling, firm daily remaining is an input not computed.
