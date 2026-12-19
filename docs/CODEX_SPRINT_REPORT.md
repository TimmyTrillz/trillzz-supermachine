# Codex sprint report

## What was done

Branch `codex/offline-research-foundation` starts from `3b0855b40b7ef308dceffe094696de1094c9017e`. The tracked scaffold inventory and SHA-256 hashes are in [baseline-sha256.txt](../evidence/baseline-sha256.txt). Those files come from the existing Git checkout. A recursive inventory under the checkout, `/workspace/library-files`, `/workspace/shared` and `/workspace/scratch` found no original R21 archive, trade ledger, historical ticks or broker contract specifications. The reported R21 replay and earlier recovery audit refer to different evidence and remain unresolved. R21 failed its promotion gate. Its sealed 2014–2016 holdout was left sealed.

- `tick_validation.py` audits UTF-8 CSV with the exact header `timestamp,bid,ask`. It reads the file without writing to it, records the SHA-256, checks explicit offsets against the vendor's IANA time zone, and evaluates chronological order in UTC. It reports missing values, malformed rows, crossed quotes, exact zero spreads, spread tails, repeated timestamps and time gaps. Repeated timestamps retain source order. The caller must establish whether the vendor preserves event order.
- `execution_offline.py` models market entry using the first eligible observed quote after signal time. Buys pay ask and sells receive bid. Long stops trigger on bid and short stops on ask. Gap-through stops use the triggering quote with adverse tick rounding and slippage. P&L uses explicit gain/loss conversions, commissions and financing. Sizing floors to the supplied broker grid and returns no size when the minimum lot exceeds a budget. The grid starts at the supplied minimum volume. Contract inputs must come from independently verified, time-relevant specifications.
- `research_risk.py` checks fresh, reconciled USD account snapshots and reserves risk against account-wide exposure, equity, losses and margin. It carries existing reservations into the check after rollover and rejects duplicate IDs. It applies the scaffold's $1,000 notional cap, $50 internal daily loss cap, $4,850 equity floor and per-trade limits. It also checks a caller-supplied provider daily allowance and a conservative aggregate 3% equity ceiling. Provider-day reconciliation, permission verification, durable atomic ledger updates and release on confirmed close remain integration requirements. The legacy policy guard is available independently and remains intact.
- [Platform adapters](PLATFORM_ADAPTERS.md) defines separate future MT4 and MT5 read-only boundaries.

## Verified

| Command | Observed result |
|---|---|
| `python -m unittest discover -s tests -v` | 20 passed, 0 failures or errors. First run 0.002 s and recorded rerun 0.001 s. Python 3.12.14. [Baseline transcript](../evidence/baseline.txt) |
| `python -B -m unittest discover -s tests -v` | 30 passed, 0 failures or errors. [Final transcript](../evidence/sprint-tests.txt) |
| Synthetic CLI smoke test below | Exit 0, one valid quote, SHA-256 included. [JSON result](../evidence/synthetic-cli.json) |

The [first expanded run](../evidence/initial-sprint-tests.txt) had one failing fixture. The fixture used a legitimate London fall-back offset in the row intended to exercise invalid offsets. Changing the fixture to an offset London did not observe at that instant exercised the intended rejection.

```bash
fixture=$(mktemp)
printf 'timestamp,bid,ask\n2026-11-19T12:00:00+00:00,1.0000,1.0002\n' > "$fixture"
python -B tick_validation.py "$fixture" --source synthetic-cli-smoke --zone UTC --extreme-spread 0.01 --gap-seconds 60
rm "$fixture"
```

## Blocked

Historical replay, hypothesis testing, trade ledgers, stress tables and profitability evaluation require authentic inputs. Structural CSV success leaves provenance, licensing, coverage, quote authenticity and interpretation of gaps for independent review. The fill model assumes executable top-of-book prices with explicit adverse slippage. It does not model available depth, partial fills or broker rejection. The stop-gap allowance used for sizing is a configured stress assumption. Native MetaEditor was unavailable and no MQL was compiled. Status is **NO-GO** for promotion.

## Next

1. Locate one original development-period bid/ask export and its matching broker symbol specification. Use files you already have.
2. In the Codex workspace, attach the originals through your approved private storage or upload controls. Keep them out of Git and omit account logins, passwords and the sealed R21 holdout.
3. In your message, give the exact filenames, source, symbol, export date range, vendor time zone, and any known missing periods. Include only information you can verify. Confirm you have permission to share the files.
4. Ask Codex to hash the originals, validate the development quotes, and reconcile the symbol's minimum volume, tick economics, conversion rates, fees and margin. That evidence determines whether to preregister a new hypothesis.
