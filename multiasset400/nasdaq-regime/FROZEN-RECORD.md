# Frozen Nasdaq drive/fade record

The strategy uses the original Nasdaq opening drive if trailing daily volatility is at least 1%, and the original failed-breakout fade otherwise. The prior 21 cash closes establish the 20-return volatility estimate. The rule, calendar exclusion, and repaired executable bid/ask model are unchanged. The account starts at $5,000 each quarter, with stressed costs, 0.01 assumed minimum and step, $50 planned trade risk, and 1:25 modeled challenge leverage. [Frozen rules](PROTOCOL.md)

| Quarter | Role | Fills | Stressed net | Worst marked drawdown | Longest gap | Net without own five biggest wins | Net without pooled five biggest wins |
|---|---|---:|---:|---:|---:|---:|---:|
| 2015 Q4 | Fresh to router | 9 | −$172.43 | $213.42 | 22 days | −$242.27 | −$172.43 |
| 2016 Q4 | Fresh to router | 6 | +$144.41 | $129.60 | 31 days | −$129.61 | +$144.41 |
| 2017 Q4 | Fresh to router | 6 | +$12.35 | $70.94 | 32 days | −$96.75 | −$80.34 |
| 2018 Q4 | Fresh to router | 16 | +$117.04 | $251.99 | 16 days | −$346.97 | −$164.40 |
| 2019 Q4 | Development diagnostic | 11 | −$123.69 | $246.70 | 27 days | −$325.85 | −$123.69 |
| 2020 Q4 | Development diagnostic, partial | 9 | +$276.19 | $138.30 | 38 days | −$159.50 | +$183.09 |

The six independent accounts sum to **+$253.87 across 57 fills**, falling to **−$213.36** after subtracting the five best fills across all six. Those five won $467.23. Three were 2018 drive wins on October 15, October 30 and November 7. The other two were the October 10, 2017 fade and October 29, 2020 drive. If each quarter's own best five are removed, every quarter loses. If a quarter had fewer than five winners, all of its winners were removed.

The four quarters first tested with the rule already frozen sum to **+$101.37 across 37 fills**. Remove the five biggest winners within those four alone and the total is **−$364.28**. Of the fresh quarters, only **2018 Q4** combined positive net and a gap below 30 days. Its closed profit peaked at $242.19. The 2016 and 2017 expiry dates were December 11 and November 25, respectively. All results use the full-window diagnostics, which continued to score trades following the theoretical expiry. Both $400 validation windows are still sealed.

The 2019–2020 flip motivated the 1% router and serves as a diagnostic. The missing November 30, 2020 close prevented a valid route for the final 21 sessions and left three observed December drive losses outside the routed ledger. In 2015, seven later sessions lacked enough close history for the route. The replay treats missing history as unavailable and never fills the gaps with arbitrary quotes. The observed longest gaps and net results reflect that available coverage. Earlier drive-only or fade-only cohorts are outside this frozen-router record. The 2016 duplicate in the later quiet-gap study has the same frozen fills and is counted once.

Drawdown is the largest decline from the preceding closed-balance high-water mark to the next recorded intratrade equity low, starting with $5,000. The ledgers record lows and closed balances. Intratrade peaks are unavailable. Using closed balances alone gives drawdowns of $192.25, $129.60, $55.68, $216.24, $212.19 and $117.63 respectively. Removing winners is an arithmetic sensitivity on the original realized fills, preserving their lots, with no changes to account state or later entries.

At a 0.10 modeled minimum, the four fresh-quarter records are unchanged. Across all six quarters the larger minimum yields 55 fills and +$331.50 before removing the top five, and −$135.73 after removing them. The volume specification of the eventual account remains unverified. [0.01 ledger audit](FROZEN-QUARTERS.json) · [0.10 ledger audit](FROZEN-QUARTERS-010.json)
