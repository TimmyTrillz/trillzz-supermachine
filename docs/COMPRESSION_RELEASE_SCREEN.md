# Compression release development screen

The rule was [registered before screening](COMPRESSION_RELEASE_REGISTRATION.md). The October–December 2021 feature screen selected 11 orders over 40 scheduled sessions, clearing the ten-order floor. Physically removing observations at and after 15:15 UTC reproduced the decisions and eligible-pair coverage. This was feature evidence with no position sizing or fills.

## Price movement capacity test

Before estimating the returns of any trading rule, run one diagnostic on the 11 frozen decisions. This is an optimistic bound on recorded intraday opportunity under the planned exit window, without creating or scoring a trade ledger. Use the most favorable observed entry side from 15:15:00.100 through 15:15:30 UTC and the most favorable opposing side between 15:15:00.100 and 15:35 UTC. Check that a positive-spread quote is available in the timed close window from 15:30:00.100 through 15:35 UTC. If a selected session lacks entry or timed close coverage, flag it as inconclusive. For a USD-base pair, value gains using the lower positive observed bid in the hold window for an optimistic USD conversion. Use exact dollar conversion at entry for USD-quote pairs. Cap hypothetical entry USD exposure at $1,000, allow fractional sizing, ignore the stop, ignore fees and slippage, and let the hypothetical trade be skipped if its bound is negative. Actual spread enters through the quoted ask and bid sides. These deliberately favorable assumptions isolate whether movement is anywhere near the required scale before broker-specific costs.

At the observed opportunity rate, 252 scheduled sessions extrapolate to 69.3 orders. The $400 Phase 1 target would require about $5.77 net per order. Compare the quarter's optimistic mean with that budget. If the diagnostic is complete and still falls short, close this candidate for the registered 252-session study. This extrapolation describes the observed quarter, with no claim about future range or eligibility. A favorable diagnostic would still require a verified broker grid, fee and swap schedule, full quote coverage and timing before any scored replay.

Read-only access to a FundedNext free-trial quote feed may support data inspection where available. The provider prohibits EA use on the free trial and publishes trading terms different from Stellar Lite. The open local terminal was MetaQuotes-Demo. [Free Trial rules](https://help.fundednext.com/en/articles/8902893-fundednext-free-trial-rules) · [FundedNext commissions](https://help.fundednext.com/en/articles/10701368-what-are-the-commission-charges-for-stellar-challenges-and-fundednext-accounts)

## Decision

The 11 selected sessions all had entry and timed-close quote coverage. The favorable movement bound averaged $0.48 per order. At the observed frequency this projects to $33.27 on 252 scheduled sessions, compared with the $400 budget. The candidate fails this development screen and is closed. No trades, Phase 1 ledger, or Phase 2 replay were created.

```powershell
python compression_screen.py "$data" | Set-Content -Encoding utf8NoBOM compression-development-screen.json
python compression_screen.py "$data" --capacity-from compression-development-screen.json |
    Set-Content -Encoding utf8NoBOM compression-movement-capacity.json
```
