# Mandatory reporting standard (TB-EXEC-002, 2026-12-12)

Every search must return the following where supported by evidence. **Unsupported metrics must be marked `unknown`** (never estimated or left blank).

| Metric | Required |
|---|---|
| Net profitability after costs | Yes |
| Profit factor | Yes |
| Trades per month and year | Yes |
| Maximum daily equity loss | Yes |
| Maximum total equity loss | Yes |
| Phase 1 pass probability | Yes |
| Phase 2 conditional pass probability | Yes |
| Combined pass probability | Yes |
| Financial breach probability | Yes |
| Inactivity failure probability | Yes |
| Unresolved probability | Yes |
| Median time to funding | Yes |
| First payout within 14 days | Yes |
| Expected net cash after fees | Yes |
| Statistical uncertainty and denominators | Yes |
| Independent reproducibility | Yes |

Research only. No purchases, live orders, account changes or deployment.

## Where evidence goes
Each search files its results under `EVIDENCE/<lane>/` in this mirror (source of truth stays in `strategy-research/`):
- `EVIDENCE/<lane>/RESULTS.md` — one row per candidate using the table above, with simulator version and git SHA used.
- `EVIDENCE/<lane>/HASHES.txt` — SHA256 of every prereg, code file, ledger and data manifest the result depends on.
- `EVIDENCE/<lane>/DECISION_LOG.md` — dated decisions (GO / NO-GO / HOLD / REJECTED / ABANDONED) with reason. Rejected and abandoned rows are never deleted.
- Independent review packages from ChatGPT go under `REVIEW/TB04/` (and later TB-numbered folders).
