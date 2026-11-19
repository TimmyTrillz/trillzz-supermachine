# P0 offline regression report

## What was done

The review branch starts from PR #1 head `109f82c`. It imports Claude's red-team and research-tool tests and their support code from PR #2 head `088af6d`. It also includes the restored `.gitignore` from `main` at `0a5c212`.

- The legacy paper guard rejects malformed numeric values, requires explicit true permissions, limits nominal accounts to $5,000, $10,000 and $25,000, applies the 97% nominal equity floor, and checks funded strategy identifiers after trimming whitespace and folding case.
- Reservations require verified nominal account size and gross floating losses. The internal daily-loss measure uses the greater of realized losses plus gross floating losses, or the decline from opening equity. Pending stop risk is added to that measure. The equity floor scales with nominal account size and remains $4,850 for $5,000. The $12.50 per-trade cap, $1,000 gross notional cap, $50 daily cap and other existing checks retain their thresholds.
- Quote construction rejects malformed and crossed prices. Simulated market and stop pricing reject zero spreads. Entry replay skips zero-spread observations and can use the next valid quote within the existing latency window. The tick audit still records zero-spread observations.

## Verified

Run from the checkout with Python 3.12.14.

```bash
python -B -m unittest discover -s tests -v
sha256sum -c evidence/p0-sha256.txt
```

[Before fixes](../evidence/p0-before.txt), 43 tests ran, with six failures corresponding to Claude's RT1–RT6. The [reservation reproduction](../evidence/p0-reservation-reproduction.txt) records two approvals by the original Codex implementation using synthetic inputs. The corrected regression suite checks those inputs, the exact allowed boundaries and malformed input. [After fixes](../evidence/p0-after.txt), all 48 tests passed with zero failures, errors, skips or expected failures.

## Blocked

Git supplied both draft PR heads. GitHub denied API access to Issue #3 and the PR discussions, and the web endpoints returned 404 in this environment. Reviewers should compare this branch with the issue text. The fixtures are synthetic. Provider rollover accounting, authentic broker fills and deployment approval remain unverified.

## Next

Review the P0 changes against Issue #3 and both original PR discussions. Keep trading disabled and the R21 holdout sealed.
