# Alpha evidence review and source acquisition

**Verdict: blocked before preregistration.** I reviewed and incorporated the independent audit at `95d0590`. The gate now permits an explicitly provisional development submission while keeping promotion and live authorization separate. No new signal source was successfully acquired in this workspace, and no strategy-performance run was justified. [Independent audit](../audit/ALPHA_EVIDENCE_GATE_REVIEW_20261120.md)

## What changed

| Stage | Required evidence |
|---|---|
| Mechanism | A distinct economic cause and credible evidence that it can move the relevant quotes, with no claimed trading edge. |
| Provisional development | Source bytes and hashes, usage-rights review, point-in-time signal availability, matched Bid/Ask, calendar and cost assumptions labeled, economic capacity review, and one frozen rule with falsifiable controls. Conservative modeled fees, financing and slippage can support a development-only falsification. The approved caps apply. |
| Promotion | Independently authenticated venue contract, costs, financing and clock; contamination review; authorized untouched evaluation data and independently checked risk-adjusted after-cost evidence. |
| Live | Separate approval and execution work, including verified broker fills, restart and exposure reconciliation, and forward demo. |

The program reports documentary readiness for review. It cannot authenticate a reference or grant permission. An empty blocker list alone leaves the candidate blocked when required development references are missing. The regression checks cover an empty list, provisional costs without historical broker authentication, and a failed capacity screen despite populated references. [Intake output](../evidence/alpha-tiered-intake.json) · [Focused checks](../evidence/alpha-tiered-checks.txt)

The [registry](../research/strategy_registry.json) now has **24 identifiable entries**. R04, R05, D08, Phase 49 and S011 are marked as reported paths with unresolved exposure and results. No original ledger or specification was available for these five. The audit's report provides their identifiers. No return, trial count beyond those identifiable entries, or independence claim was inferred.

## Acquisition and economic decision

The audit identifies the official CFTC TFF futures-only annual archives. I queried the CFTC index and all four 2017–2020 ZIP URLs. Each request failed at the proxy with CONNECT 403. No official TFF bytes were downloaded or validated in this workspace. The report-date field would identify positions as of Tuesday, with usual Friday publication. A future candidate must use actual release times for holidays and delays.

The once-weekly schedule stays rejected regardless of data accessibility. The independent fixed-window hindsight screen chose the best direction and market after seeing outcomes, before financing. Even that screen produced only **$337.29 in 2019 with stops and $382.56 without stops**. Three other years would have required roughly **79–81%** of that stopped hindsight total to reach $400. Those audit figures describe one specified schedule. They do not measure a COT signal or rule out every application of positioning data. No weekly strategy was built. [Audit and limitations](../audit/ALPHA_EVIDENCE_GATE_REVIEW_20261120.md)

I checked the Federal Reserve meeting calendar, RBA rate decisions, San Francisco Fed monetary-policy surprise source, and BLS release archive as independent routes for higher-frequency information. The proxy denied those requests too. The private archives contain spot Bid/Ask and a provisional H1 handoff. They lack timestamped consensus vintages, first-release values, release-matched ticks and historical financing. The existence of a calendar or a price series would only satisfy part of the evidence gate. [Acquisition transcript](../evidence/alpha-signal-acquisition.txt)

**Precise blocker:** no obtainable, point-in-time signal archive joined to contemporaneous quotes has cleared the capacity screen. Historic funded-broker fees are not the reason development is blocked. If a permitted release archive can be attached, require publication timestamps, original forecast vintages, first-release values and definitions, matching quote timestamps, and documented use rights. Then count nonoverlapping risk-eligible events before building a rule. At the current cap, 100 such events would still require $4 net per close to reach $400. Mere release frequency does not establish either eligible opportunity count or price capacity.

The frozen strategies, approved limits and sealed periods were preserved. No costs were incurred, and there was no trading, deployment or merge.

```bash
python -B -m research.alpha_evidence_gate "$PRIVATE_ARCHIVE_ROOT" | cmp - evidence/alpha-tiered-intake.json
python -B -m unittest discover -s tests -p test_alpha_gate.py -v
sha256sum -c evidence/alpha-tiered-sha256.txt
```
