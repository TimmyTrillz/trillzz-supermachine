# ACCOUNT_C v4: account-wide risk policy (owner decision, 2026-11-26)

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Replaces:** ACCOUNT_C v3 (sealed `80b34726`). v1 (`fc979d9f`), v2 (`52c78fa0`) and v3 are kept unchanged on record.
- **Sealed:** see `ACCOUNT_C_V4_SEAL_SHA256.txt`.

## Owner decision (in chat, 2026-11-26)
The second audit pass (`audit_20261126/PROJECT_AUDIT_20261126.md`, finding M) found the problem:
- In v3, halving per-trade risk also halves the stop distance.
- For a monthly strategy, that raises the chance of the stop being touched within a month from 12.5% to 40% (one brake) or 69% (both brakes).

The owner was offered two choices, "cut positions instead" or "keep v3", and answered **"option 1"** (cut positions).

## The only change from v3: how the brakes work for slow strategies
A strategy is **slow** if its pre-registration sets a planned holding period of **5 trading days or longer**. Every other strategy is **fast**.

| Brake state | Fast strategies (unchanged from v3) | Slow strategies (new in v4) |
|---|---|---|
| No brake | per-trade cap 40, up to 3 positions and pending orders | per-trade cap 40, up to 3 |
| Drawdown brake (equity 200 or more below the initial balance) **or** finish-line brake (realised profit within 50 of the phase target) | per-trade cap 20, up to 3 | per-trade cap **40**, up to **2** |
| Both brakes | per-trade cap 10, up to 3 | per-trade cap **40**, up to **1** |

- **Already-open slow positions** are not closed when a brake turns on. The lower count only blocks new entries until positions close.
- **A mixed book** (fast and slow strategies at once) uses the stricter limit of each. The position count is the slow rule; a fast trade's cap is the fast rule.

## Everything else is exactly v3
- **Amounts:** shares of the initial balance, in the account currency.
- **Danger total:** 120 (open stop risk + pending + floating + realised losses this cycle).
- **Per trade:** at most 40.
- **Loss stops:** daily 100 and total 300 on floating equity.
- **Notional:** 5,000 (open + pending).
- **Every entry** must fit the smallest remaining budget (daily, total and danger total). This still applies with brakes on, so a slow trade is **skipped** if its full stop doesn't fit.
- **Lots:** sized from the stop and rounded down; the trade is skipped if 0.01 lot is too big.
- **Timing:** settlement window 00:00–02:00 blocked; target lock; at least 2 trading days per phase.
- **Take-profit:** 4R default.
- **Banned:** no martingale or grid.
- **Scope:** demo and research only.
- **Frozen:** limits are never changed after results are seen.
- **Disclosure:** limits protect the account; they do not create an edge.
