# S004 frozen register: NO HYPOTHESIS FROZEN

Date: 2026-11-20. Model: claude-opus-5-5.

The preregistered power gate failed: Q1 has 24 independent month-ends where at least 60 are required, and Q3 has no free daily equity data for EUR, GBP, AUD or NZD (S004_POWER_GATE.md). Under the gate's decision rule, **no event-study hypothesis was frozen or hashed, and no S004 strategy file exists.**

The only frozen artefact for S004 in this batch is the power-gate preregistration:
- file: `outputs/s004/S004_POWER_GATE_PREREGISTRATION.md`
- sha256: `19229553199680799b7ef4599329d6422e10bdbbc32ff3e53eb9872b39a6a4f2`
- sealed: 2026-11-20T22:14:11Z

**If the blockers are ever removed** (≥ 60 month-ends of intraday FX with bid/ask, and daily equity closes for all five blocks under a usable licence), the single hypothesis to freeze is the paper's own panel specification. It must be written and hashed before any return is computed:
- **Signal:** the 15:00-16:00 London currency return on the last UK business day, regressed on the cross-sectionally demeaned equity return from the first to the second-last day of the month.
- **Test:** whether the sign is negative.
- **Constraints:** no choice of index, currency or holding time after seeing returns.
