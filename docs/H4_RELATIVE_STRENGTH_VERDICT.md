# H4 single-leg relative strength development verdict

**Reject the frozen candidate.** The rule had negative expectancy in both development splits under ordinary and stressed costs, with either stop execution assumption. Its adverse paths breached the reserve in each split and did not trade in 2018 or 2020. Ordinary adverse expectancy failed to beat any same-clock control in either split. No settings were changed to improve these results.

The [exact preregistration](../research/h4_relative_strength_preregistration.json) was committed at `d8f160a` before measuring returns. The benchmark ranks foreign-currency returns against USD from the last 20 complete, jointly aligned H4 blocks at 00:00 UTC on weekdays. A positive winner initiates a single directional USD exposure. The replay holds it for up to 12 hours or to the 40-pip stop. It compares the opposite side of the same winner and a fixed foreign-long control for each pair at the same positive-winner clocks. Every split and case starts at $5,000 with its own loss state. The 2019 split may warm up with earlier permitted development bars. These are previously inspected development archives. [EV Trading Labs](https://evtradelabs.com/data)

## Frozen rule results

| Development slice | Cost / stop | Closed trades | Net USD | Expectancy USD | PF | Win rate | Closed USD drawdown |
|---|---|---:|---:|---:|---:|---:|---:|
| 2017–2018 | Ordinary / adverse | 97 | −68.70 | −0.708 | 0.564 | 37.11% | 81.66 |
| 2017–2018 | Stress / adverse | 97 | −99.63 | −1.027 | 0.442 | 30.93% | 110.24 |
| 2017–2018 | Ordinary / threshold | 260 | −147.61 | −0.568 | 0.637 | 39.23% | 161.54 |
| 2017–2018 | Stress / threshold | 155 | −147.11 | −0.949 | 0.468 | 31.61% | 158.31 |
| 2019–2020 | Ordinary / adverse | 3 | −5.27 | −1.755 | 0.479 | 33.33% | 10.11 |
| 2019–2020 | Stress / adverse | 3 | −6.12 | −2.040 | 0.427 | 33.33% | 10.68 |
| 2019–2020 | Ordinary / threshold | 409 | −127.60 | −0.312 | 0.743 | 42.79% | 145.82 |
| 2019–2020 | Stress / threshold | 176 | −144.83 | −0.823 | 0.409 | 34.09% | 149.38 |

The ordinary adverse rule halted on 15 June 2017 and 4 January 2019, both on USDJPY reserve overruns. Loss versus reservation was $6.85 versus $5.68 and $5.83 versus $5.77, respectively. The paths blocked 302 of 399 and 406 of 409 positive-winner signals after halting. The ordinary threshold path cleared neither annual stability nor expectancy: annual net P/L was −$118.94, −$28.66, −$103.59 and −$24.01 for 2017–2020. Later-year zero trades under adverse paths reflect the halt, with no annual expectancy estimate. The 2019 ordinary adverse rule tied its fixed-USDJPY control after three trades and underperformed the other controls. All year-level metrics and rejected-signal rows are included.

The best closed equity in any rule path was about $5,013.93. The rule reached neither the $5,400 target nor a booked equity floor breach. At 97 completed trades, the $400 target would have required about $4.12 net per close. The observed ordinary adverse expectancy was negative, and the replay lost access to the remaining signals after the halt. At minimum-lot AUDUSD the target is 4,000 net pips, conditional on $0.10/pip. More clocks do not create eligible trade capacity after protection fires.

## Execution and reproducibility

The replay uses the archived Bid/Ask opens and closing proxies with one pip adverse slippage per side and $0.10 round-trip commission. Stress uses two pips and $0.20. Stop-extreme settlement is an adverse sampled-price diagnostic; the bars do not reconstruct intrahour fills. USDJPY and USDCHF P/L use side-specific USD conversion. The simulated protection keeps one position, $1,000 gross notional, $12.50/0.25% max trade risk, a 20-pip gap reserve, $50 daily loss and $4,850 equity floor. It books the full modeled P/L before latching the halt. Closed drawdown is peak-to-trough on realized equity, so it can exceed $150 if the path first moved above $5,000. The floor is a fixed equity level, and a stop reserve is not a price guarantee.

The source-derived provisional calendar is used to exclude dates without complete common coverage from 00:00 to 11:00. Full window availability is retrospective. This limits the replay's causal execution claim even though the ranking uses preceding bars only. Broker fee history, clock and rollover remain provisional. There is no funding approval or unseen validation.

The [compressed ledger](../evidence/h4-relative-strength-ledgers.json.gz) contains all **7,050** modeled closes and all skipped positive signals across 40 paths, with annual metrics, ordered signal and exit times, risk outcomes and SHA-256 input identities. The raw data, derived source calendar and terms files remain private. The full suite ran 121 tests with both previous private archives supplied, with 120 passes, one known calendar expected failure and zero skips. [Test transcript](../evidence/h4-relative-strength-tests.txt)

Extract the H1 handoff's calendar and provisional terms to private files `CALENDAR` and `TERMS`. Set `H1_ZIP` to the original private archive.

```bash
set -o pipefail
python -B -m research.h4_relative_strength "$H1_ZIP" "$CALENDAR" "$TERMS" \
  | gzip -n | cmp - evidence/h4-relative-strength-ledgers.json.gz
sha256sum -c evidence/h4-relative-strength-sha256.txt
```

No reserved years, purchases, broker activity, deployment, risk setting changes or merges occurred.
