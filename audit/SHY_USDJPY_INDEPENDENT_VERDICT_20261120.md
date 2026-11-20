# Independent SHY → USDJPY 2017–20 evaluation review (2026-11-20)

**Result: rejected, independently reproduced.** Separate research-only branch starts from Codex published commit `7a48882bab3e60e4e6485227a346d02c719ff5d4`. **Original Codex SHY implementation was NOT imported into the independent Python runner.** No actual trading, MQL4 EA, broker terms or sealed years touched.

## Source evidence
- Original owner-private EV 2017–20 H1 USDJPY Bid/Ask archive exact SHA256 `89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e`: fetched/validated and fully parsed in the owner-side independent container.
- SHY adjusted daily closes publicly sourced from `manisahni/marketdata` at Git commit `4621dfc553a5fa52a2e7d6093072f292f0ec47fa`, CSV Git blob `0caa31eb4e35edf6e8cb94a71624ec94582381a9`. Independently read the **full public Git blob** through connected GitHub tool and derived exact SHY directional-index bytes. The offline Python runner consumes these derived dates (182/170/190/170 by year), not an original broker-grade point-in-time SHY feed; don't claim vendor publication validation.
- Codex's actual source `research/shy_usdjpy.py`, preregistration `research/shy_usdjpy_preregistration.json`, 3 tests, evidence transcript and SHA manifest were inspected directly on GitHub. Builder's source was frozen at earlier `a1c034c` prereg and the published final code is recorded at `7a48882`. Reported 126/127 pass and 1 expected calendar failure is **GitHub transcript evidence**, not an independently rerun full suite.

## Independent reproduction (same assumptions, separate code)
We implemented 40pip stop + 20pip reserve, USDJPY 0.01pip, exactly 1000 USD base units, quoted-side prices at next-day 00 UTC, 1pip/side ordinary (2pip stress), $0.10/$0.20 roundtrip commissions, 12 H1 hours, stop threshold/observed adverse H1 extremes, side-correct JPY/USD conversions, separately initialized $5000 accounts per development split, $1000 aggregate notional, $12.50 or 0.25% equity risk, $50/day, $4850 fixed floor, durable halt state logic.

| Development replay | Closes | Independent net USD | Independent PF | Verified consequence |
|---|---:|---:|---:|---|
| 2017–18 ordinary adverse | **13** | **−10.27790** | **0.67891** | 27 Jan 2017 reserve breach |
| 2017–18 stress adverse | 13 | −12.68017 | 0.61820 | same breach day |
| 2017–18 ordinary threshold | **304** | **−145.54306** | **0.66313** | future entries blocked by floor cushion |
| 2019–20 ordinary adverse | **2** | **−10.10517** | **0.00000** | 4 Jan 2019 reserve breach |
| 2019–20 stress adverse | 2 | −10.67634 | 0.00000 | same breach |
| 2019–20 ordinary threshold | **186** | **−82.75233** | **0.55566** | 25 Dec 2019 08UTC held bar absent |

All agree with Codex's published verdict to displayed precision. The second split includes **one missing 1 Jan 2019 00UTC entry** and the threshold position opened **25 Dec 2019** whose 08UTC future held hour is missing; account fails closed and blocks later entries. A future strategy should have a **public-holiday pre-entry no-trade calendar**, but do NOT retrofit that calendar to this permanently rejected candidate and call it a new out-of-sample success.

## Additional economic attribution NOT in builder's published verdict

Evaluate all **712 source-selected signals** outside account halt mechanics, **without protective stops** and *only for diagnostic attribution*. Five signal windows lack a complete 00–12UTC quote path: 25 Dec 2018, 1 Jan 2019, 25 Dec 2019, 1 Jan 2020, 25 Dec 2020. The **707 fully quoted** windows yielded:

| Directional rule | Gross mid-to-mid USD, all 707 windows | After modeled observed-side costs USD, no-stop | Average after-cost USD |
|---|---:|---:|---:|
| **SHY sign → USDJPY frozen rule** | **−71.4249** | **−291.3298** | **−0.412065** |
| Reverse signal, same clocks | +71.4249 | **−148.4801** | −0.210014 |
| Fixed long, same clocks | −20.8152 | −240.7202 | −0.340481 |
| Fixed short, same clocks | +20.8152 | −199.0897 | −0.281598 |

Frozen SHY rule by development year: gross −$35.75 (2017), −$62.60 (2018), −$21.32 (2019), +$48.24 (2020); modeled after cost respectively **−$91.50, −$114.89, −$79.46, −$5.48**. Source quoted 00UTC opening spread median **0.3 pip**, 90th percentile 0.5pip, 99th 0.9pip; the larger full execution friction in this model comes from 1 pip slippage on **each side** plus commission. These are source-modelled, **NOT broker fills or actual broker spreads**.

**Critical conclusion:** The underlying predicted USDJPY direction is gross-negative across 2017–19, before trading costs; the rare 2020 gross-positive period is insufficient to overcome costs. This is not merely an execution guard making a good strategy appear unprofitable. The opposite signal's gross-positive does NOT equal profitable trading: it too is after-cost negative in aggregate. No retuning, reverse-direction promotion or cherry-picked calendar windows authorized.

## Research reproducibility

The independently executed owner package `TRILLZZ_SHY_USDJPY_INDEPENDENT_REVIEW_20261120.zip`, SHA256 `9b59e21f8de1cda4b59a4da0485f9c9604556332e52fe70cd7743cd90a61cfa1`, contains:
- `independent_shy_usdjpy_audit_20261120.py` original implementation using separate derived SHY signal date encoding, direct EV ZIP SHA verification, exact 32 modeled paths and full simulated close records
- `SHY_USDJPY_INDEPENDENT_REPLAY_20261120.json` full output from actual run
- `shy_full_signal_forensics_20261120.py` descriptive all-clocks economic attribution
- `SHY_USDJPY_FULL_SIGNAL_FORENSICS_20261120.json` economic attribution including five source-coverage exceptions.

No original owner-private H1 raw quotes or third-party raw ETF CSV were included in the package or repository. The owner may attach package to Codex.

**Decision:** Permanent rejection is the right technical decision. 2017–20 remain extensively inspected development; H1 stop extrema do not prove intrahour fills; ETF dividends/adjusted prices are retrospective; actual funded account contract/reset/financing restrictions unverified. No funded-executable candidate exists yet.

**Next engineering priority:** Stop revisiting SHY and other same-data cross-asset sign variants. Find a distinct mechanism with a defensible economic advantage large enough to survive at least ordinary and stressed modeled friction **before** investing in a full EA. Existing approved internal notional / trade / daily / equity restrictions unchanged. No merge, owner funds, 2014–16 R21 holdout or 2021+ access.

## Post-rejection statistical diagnostic (separate from preregistered gate)

Independently executed a **20,000-replicate week-cluster bootstrap** over **209 nonempty ISO weeks** of the same 707 complete-source-clock signals, seeded `20261120`. A cluster samples whole weeks with replacement to preserve some near-term dependence. The *point estimate and descriptive, unadjusted* percentile confidence interval for SHY-direction gross midpoint is **−$0.1010 per signal**, interval **[−$0.3078, +$0.1078]**. Hence the gross directional signal is *not reliably negative* under this limited uncertainty calculation; it is also **not validated positive**. The corresponding modeled *net* after-cost mean **−$0.4121/signal**, interval **[−$0.6185, −$0.2036]** remains negative. **This analysis is post-rejection and not corrected for repeated hypothesis testing or market regime dependence; do not call it independent statistical significance**. New owner-side audit package includes `shy_week_bootstrap_20261120.py` and `SHY_USDJPY_WEEK_CLUSTER_BOOTSTRAP_20261120.json`. Updated owner ZIP digest is `9b59e21f8de1cda4b59a4da0485f9c9604556332e52fe70cd7743cd90a61cfa1`.
