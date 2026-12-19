# Completed oil impulse — matched development results

**NO-GO.** The direct cross-rate repricing rule remains closed. The [new oil rule and both controls](SUPERMACHINE_OIL_IMPULSE_REGISTRATION.md) were frozen before obtaining the March and April 2022 oil quotes. They use the same USD/CAD decisions at 12:20 UTC and timed exit at 15:00 UTC. The oil signal uses a completed 11:10-to-12:10 UTC WTI midpoint move. Only the selected USD/CAD direction changes across versions. The same stop distance, one-position router, $5,000 limits, $1,000 modeled notional and stressed cost assumptions apply.

Of 44 weekdays, 43 had both completed oil marks. Seventeen passed the oil threshold and had a USD/CAD entry mark. Each version filled on all 17 days, so the whole ledgers and the matched set use the same entry dates and timestamps. All dollar figures below are model USD amounts after matching.

| Rule | Signals | Fills | Gross midpoint payoff | Friction | Stressed net | Net per fill |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Oil-conditioned direction | 17 | 17 | +$5.56 | $4.81 | **+$0.75** | **+$0.044** |
| Always buy USD/CAD | 17 | 17 | +$3.28 | $4.85 | −$1.57 | −$0.092 |
| Always sell USD/CAD | 17 | 17 | −$0.42 | $4.85 | −$5.27 | −$0.310 |

For the oil rule, friction was $1.55 spread, $0.54 slippage and $2.72 commissions, with no financing. The oil-directed version beat both controls in this development sample. It earned $0.09 per week on 1.93 fills per week. That frequency needs approximately $4.11 net per fill to support $7.94 per week. The measured $0.044 per fill is insufficient. Close this candidate without varying its thresholds or directions.

The candidate's largest observed floating drawdown was $10.66. Peak realized progress was $5.70 on April 12, 42 days after the first fill. It finished with $0.75 of the $400 target. Two fills gapped beyond their stops. No daily pause or equity floor shutdown fired. The gates kept May–June 2022 and January–February 2022 unopened. No broker parity or Phase 2 is claimed.

## Exact commands

Use Python 3.11 or later with IANA time-zone data. Point `$work` to the private archive tree with the existing `five-year/base.json` and original USD/CAD tick archives. Place `histdata-wtiusd-202203.zip` and `histdata-wtiusd-202204.zip` under its `oil-impulse` directory. The private manifest records the exact input digests.

```powershell
python supermachine_oil_impulse.py "$work" > supermachine-oil-impulse-ledger.json
python -m unittest discover -s tests
```

Use `--screen-file` only for a passing saved first block. The CLI checks the gate before loading second-block data. HistData spread and timestamps are observed; its quotes and the illustrative fee, financing and volume grid do not establish FundedNext account terms.
