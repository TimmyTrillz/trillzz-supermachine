# AUDUSD structural research and $5,000 feasibility

**Verdict: NO-GO for deployment.** The limits permit a minimum-lot AUDUSD position under the illustrated terms, but there is no measured positive after-cost expectancy or evidence that the 8% target is attainable before the account hits the internal floor. October's three rejected strategies and their results were preserved.

## Account economics

Assume a USD account, 100,000 AUD per lot and 0.01 minimum lot, pending actual contract verification. The minimum position is 1,000 AUD at $0.10 per pip. Gross notional is 1,000 times the USD price of AUD. At an illustrative AUDUSD price of 0.70 the minimum position is $700. The $1,000 cap permits one minimum position at rates at or below 1.00 and permits two minimum positions only at rates at or below 0.50. Concurrent exposure to other instruments consumes the same cap.

The $400 phase-one target requires 4,000 net pips at 0.01 lot. That is 40% of allowed peak notional or 32 times the $12.50 starting risk allowance. The $4,850 equity floor gives $150 of initial downside cushion, 12 times starting per-trade risk. The $50 daily protection can fit four reservations or losses of $12.50 if no other daily risk is present. The 0.25% equity rule lowers the per-trade allowance as equity declines. At $4,900 it is $12.25. Near the floor the projected equity constraint can be tighter than the per-trade allowance.

At minimum lot the opening per-trade allowance covers 125 pips before transaction costs and gap allowance. With an illustrative two-pip cost it leaves 123 pips for the stop. For a three-times-daily-ATR stop, this translates to a daily ATR ceiling of 41 pips, or about 34.33 pips with a further 20-pip gap allowance. Financing, adverse gaps and actual fees may tighten feasibility. The odds of breaching the floor before the target require a real trade distribution, including correlated losses.

| Hypothetical net expectancy | Trades implied by $400 divided by mean profit |
|---|---:|
| 1 pip/trade | 4,000 |
| 5 pips/trade | 800 |
| 10 pips/trade | 400 |
| 20 pips/trade | 200 |

This is arithmetic, with no probability or time-to-target inference. A monthly rule can initiate at most 12 times a year. Reaching the target with 12, 24 or 36 closed minimum-lot trades requires average net P/L of 333.33, 166.67 or 111.11 pips respectively. Several months may pass with no new position because the sign is unchanged or the risk check rejects entry. The low turnover that helps reduce friction also makes the target demanding at this size. [Machine-readable arithmetic](../evidence/audusd-account-feasibility.json)

## Candidate and data gate

I selected monthly 12-month time-series momentum because it has a published cross-asset and currency motivation, uses materially lower turnover than the rejected event rules, and can begin with a single quote stream. Cross-sectional currency momentum would need a broader universe and simultaneous exposures. Currency carry would require archived financing in addition to its rate signal and is particularly sensitive to implementation costs. The published results concern broader portfolios and do not establish an AUDUSD edge under this project's constraints. [Moskowitz, Ooi and Pedersen, 2012](https://doi.org/10.1016/j.jfineco.2011.11.003) · [Menkhoff et al., Currency Momentum Strategies](https://doi.org/10.1016/j.jfineco.2012.06.009)

The [frozen preregistration](../research/audusd_monthly_preregistration.json) was committed at `03ee4f4`. The signal code consumes only completed, contiguous sessions on the supplied calendar and schedules the decision for the next session. It emits direction and a fixed three-ATR protective distance. Tick replay, stops, margin, financing and account gate integration remain outstanding. The intended sequence is 2017–2020 development, 2021–2022 walk-forward and 2023 conditional blind, subject to contamination review. Neither the 2014–2016 sealed data nor the 2024 onward history was opened for this candidate. Short sample size may leave the single-pair result inconclusive even after obtaining data.

The only available archive is the already-inspected October 2026 MetaTrader export. Access to the prospective primary sites failed at the network proxy with CONNECT HTTP 403. The [access transcript](../evidence/audusd-source-access.txt) records the attempts. Dukascopy's historical data is the first candidate for independent research quotes, subject to confirming access terms, source time and Bid/Ask fields directly with the provider. TrueFX is a second candidate. Use HistData only after confirming that the specific format has both sides and documented clock semantics. Independent quote data cannot establish the prop broker's financing or executions.

**After-cost expectancy, profit factor, drawdown, holding periods, rule exposure and robustness are unmeasured.** The schedule implies intended holds of weeks, with potentially short stop-outs. Actual exposure to Quick Strike, high-impact news, weekend gaps, swap and daily floor calculations needs authenticated ticks, news times and provider session/reset evidence. Use the archived policy as a checklist pending account-specific verification. [FundedNext policy snapshot](FUNDEDNEXT_RULES_20261119.md)

## Verified and next

The account guard now rejects strategy IDs that cannot normalize to the allowed visible ASCII token format. It checks both proposals and the active-funded inventory. Case and full-width equivalents still resolve to the same identity. Existing numerical limits are unchanged. The test transcript includes the original-archive regression, boundary arithmetic and synthetic checks for invisible characters, missing sessions, lookahead and the sealed range.

```bash
python -B -m research.account_feasibility
TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
sha256sum -c evidence/audusd-structural-sha256.txt
```

To unblock the next run, obtain permitted AUDUSD bid/ask tick exports for 2017–2023 with documented clock and coverage. Attach through private workspace storage with the source URL, terms, checksums and export method. Provide the matching commission, daily financing by side and rollover convention, minimum lot and margin rules as separate broker evidence. Preserve 2023 unopened until contamination and development reviews are complete. Then validate the tick intake, connect the frozen signal to correct-side replay, and measure risk feasibility before opening the blind slice.
