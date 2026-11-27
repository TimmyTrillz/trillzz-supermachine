# M22-OIL-CAD gate result: PASS (the test is strong enough to be worth running; this is NOT a profit result)

Date 2026-11-27 · model claude-opus-5-5 · prereg sealed 0b6cedf8 (before any number) · oil file sha 01371ed8 (owner
browser download, 0 rows after 2024) · script `src/m22_oil_cad_gate.py` · output `m22_oil_cad_gate.json`.

## Numbers (unconditional only)

| Quantity | Value |
|---|---|
| Weeks with both fills, 1986-2024 | 2,028 |
| Weeks with an oil signal | 2,020 (training 1,240, validation 780) |
| Lag-1 autocorrelation of weekly USDCAD | -0.012, so N_eff = 1,971 |
| RMS of weekly P&L at 0.01 lot | $10.09 (1.01% of notional) |
| Cost per trade (spread, slippage, C14, avg swap x7) | $0.34, so cost/RMS = 0.034 |
| K (39 tests) | 3.857 |
| MDE = K/sqrt(N_eff) | 0.087 |
| **S_req** | **0.121 <= 0.150: P1 PASS** |
| N_eff >= 300 | **P2 PASS** |
| P($50 stop within a week) | 0.17%: **P3 PASS** |

**Verdict: PASS.**
- The sample is big enough, and costs small enough, that a real edge of about 0.09% per week could be told apart
  from luck.
- **Nothing here says the edge exists.** No return was computed.

## Smallest provable net edge in money, $25k account (information only)

| Position size | $/week |
|---|---|
| 1x account ($25k) | $21.92 |
| 3x ($75k) | $65.77 |
| 5x ($125k) | $109.62 |

If the replay later shows the edge is much bigger than this minimum, the money scales up with it; if smaller, it
would not be provable.

## Next
- The replay rules (W1-W4) are frozen in the preregistration.
- They run **only after the owner says yes in chat.**
