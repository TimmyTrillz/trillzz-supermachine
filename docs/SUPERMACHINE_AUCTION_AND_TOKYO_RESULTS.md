# Treasury auction and Tokyo settlement feasibility

**Both candidates are closed.** No replay, paper fill, or deployment recommendation was admitted. The [auction demand rule](SUPERMACHINE_AUCTION_DEMAND_REGISTRATION.md) and the [Tokyo calendar fallback](SUPERMACHINE_TOKYO_SETTLEMENT_REGISTRATION.md) were frozen before their respective inputs were measured.

| Test | Development | Raw candidate dates | Admissible quote windows | Windows/week | Required net per fill | Optimistic net per window | Optimistic ceiling over 252 weekdays |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Treasury bill demand | March–April 2023 | 18 | 10 | 1.16 | $6.83 | $4.55 | $266.80 |
| Tokyo settlement pre-fix | April–June 2022 | 14 | 14 | 1.08 | $7.37 | $0.54 | $29.39 |

The auction run verified bid-to-cover ratio, printed result date and CUSIP in 156 original Treasury releases, including the warm-up. The ratio came from the dated release PDFs. Fiscal Data only located files. Eight eligible auction signals lacked a fresh decision quote. Of the remaining ten, five had no executable quote near the intended 15:00 UTC exit. Checking the complete source date recovered all five at approximately 16:00 UTC. Keeping those timed exits pending aligns with the router. Even the resulting optimistic ceiling was $5.29 per week, below the $7.94 requirement. Neither input timing nor the actual exchange-rate path inside those source gaps can be treated as independently verified live evidence. [Treasury results archive](https://www.treasurydirect.gov/auctions/announcements-data-results/announcement-results-press-releases/)

The calendar fallback examined dated Tokyo settlement windows before the fixing. It was a different customer-liquidity hypothesis. All 14 scheduled dates were usable under the stress-model fee and planned risk checks. Even favorable hindsight averaged $0.54 per window, or $0.58 per week, before any actual directional rule was scored. [Research on Tokyo fixing dates](https://www.nber.org/papers/w22820)

Both screens start a hypothetical round trip at the observed entry quote. They grant the best later quote and may ignore losses and intervening stop-outs. These deliberately favorable calculations measure capacity only. Neither candidate reached matched controls, untouched historical data, forward paper fills, or account-specific FundedNext checks.

The $5,000 router and limits remain unchanged. The persistent-window audit added no change to admission or strategy rules. The 107 offline tests passed. Raw data and date-level evidence remain private. January–February 2022 and the reserved independent blocks stayed sealed.

## Reproduction commands

Use PowerShell 7, Python 3.11 or later, IANA time-zone data, and `pypdf==6.4.0` for the original dated release text. Use the existing private quote archive and `five-year/base.json` under `$work`. Set `$releases` to a private directory outside the repository. If using the pinned wheel directly, append `--pypdf-wheel` and its path.

```powershell
./fetch_supermachine_auction_releases.ps1 -Destination "$releases" -Start 2022-10-01 -End 2023-04-30
python supermachine_auction_demand.py "$work" "$releases" > supermachine-auction-demand-inventory.json
python supermachine_tokyo_fix.py "$work" > supermachine-tokyo-fix-inventory.json
python -m unittest discover -s tests
```

The auction runner's `--inventory-file` gate refuses the failing inventory before any strategy replay.
