# External signal intake and VIX rejection

The tiered gate was published and verified at `657e7cf863c02eb472977304bc136ea066b52fae`. This follow-up incorporates the untouched preregistration and decision from the independent audit through `ddf7f4a`. [Independent verdict](../audit/VIX_EXTERNAL_SIGNAL_FREQUENCY_VERDICT_20261120.md)

## Acquired and independently reproduced

The downloaded public [VIX mirror](https://raw.githubusercontent.com/datasets/finance-vix/main/data/vix-daily.csv) matches Git blob SHA-1 `c05e0d9c28ddf3b98d0531017ef5b5180df05ae1` and SHA-256 `570e05630c9a5e7350d0c3dbe3acc58e793cb5248181ab0e949c121cc082fb83`. Its data package advertises PDDL and cites Cboe. That statement describes the mirror packaging. The original Cboe bytes were not acquired and upstream rights or revisions were not independently established. No raw CSV was committed. [Mirror metadata](https://raw.githubusercontent.com/datasets/finance-vix/main/datapackage.json) · [Cboe official source](https://www.cboe.com/tradable_products/vix/vix_historical_data)

The CSV contains dates attached to daily closes. They are observation labels and do not establish the exact publication instant for each row. The frozen screen assumes availability at the next calendar day at 00:00 UTC. It filters on positive AUDUSD spread and conditional notional for a 1,000 AUD opening, using the original hash-pinned H1 archive. A passing count would still have required authenticated timing or a conservatively justified availability envelope before any performance calculation.

| Year | Mirrored ±10% shocks | Eligible opening anchors | Net USD per close needed for $400 |
|---|---:|---:|---:|
| 2017 | 21 | 17 | 23.53 |
| 2018 | 53 | 42 | 9.52 |
| 2019 | 35 | 27 | 14.81 |
| 2020 | 34 | 27 | 14.81 |

The independently reproduced count covers 1,007 development-date closes. Three years fail the preregistered minimum of 40 anchors. This is an opening capacity screen and does not establish stop or cost feasibility. The strategy remains **frozen and rejected**. No FX outcomes, fees, stop fills or returns were evaluated. The [registry](../research/strategy_registry.json) and [tiered intake](../evidence/external-signal-intake.json) now treat it as capacity-only evidence distinct from a strategy result. [Verification JSON](../evidence/vix-capacity-verified.json)

## Higher-frequency acquisition decision

The official daily Cboe CSV and prospective intraday Cboe and CME historical-data routes returned proxy 403. The Federal Reserve, ECB, BLS and BEA publication routes also failed. A product page would establish a vendor route, not prove free use, historical completeness or immutable publication vintages. No higher-frequency source cleared acquisition, timing, rights, matched quotes and opportunity capacity together. The existing EV archive consists of hourly Bid/Ask aggregates, which cannot resolve event-time spreads or stop sequence. [Acquisition transcript](../evidence/higher-frequency-source-access.txt)

The most actionable separate mechanism remains scheduled information repricing after releases. Evidence must identify the forecast known before release and the first value published, with timezone-aware arrival and revisions resolved. It needs matched authentic Bid/Ask tick intervals after the restricted window. Count distinct, risk-eligible, nonoverlapping events by year before committing to a performance experiment. Acquiring a calendar alone, or counting every intraday index observation, supplies neither independent opportunities nor dollar capacity. Under the existing $1,000 cap, 100 qualifying closes still imply $4 net per trade to reach $400. No evidence yet supports that expectancy or even the qualifying count. No new rule or threshold was selected.

## Reproduce

Use the pinned mirror bytes as `VIX_MIRROR` and the original private EV archive as `EV_H1`.

```bash
python -B -m research.vix_capacity_evidence "$VIX_MIRROR" "$EV_H1" | cmp - evidence/vix-capacity-verified.json
python -B -m research.alpha_evidence_gate "$PRIVATE_ARCHIVE_ROOT" | cmp - evidence/external-signal-intake.json
sha256sum -c evidence/external-signal-sha256.txt
```

Approved limits and sealed evaluation periods were preserved. No trading, deployment, payments or merges occurred.
