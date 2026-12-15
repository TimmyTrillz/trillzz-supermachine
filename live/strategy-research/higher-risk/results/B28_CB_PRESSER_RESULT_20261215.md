# B28 result: intraday follow/fade after non-US CB statement + press-conference windows (prereg sha 4054d1d6)
Events 2010-24: ECB 139, BoE 148, RBA 163, SNB 60 scheduled meetings with exact M15 bars. Costs fx_costs v3 tiers via rp.py, $37.50.
| variant | D n | D mean R | D t | V n | V mean R | V t | V yrs+ | stress V | +15 min entry V |
|---|---|---|---|---|---|---|---|---|---|
| F q0.15 H2 | 166 | +0.077 | 1.68 | 153 | +0.082 | 1.62 | 5/7 | +0.053 | +0.049 |
| F q0.15 H6 | 166 | +0.153 | 2.38 | 153 | +0.111 | 1.62 | 5/7 | +0.068 | +0.073 |
| F q0.30 H2 | 113 | +0.145 | 2.45 | 112 | +0.003 | 0.04 | 4/7 | -0.024 | +0.002 |
| F q0.30 H6 | 113 | +0.234 | 2.90 | 112 | +0.003 | 0.04 | 5/7 | -0.041 | -0.017 |
| R (fade), all 4 | 113-166 | -0.14..-0.24 | -3.7..-4.2 | 112-153 | -0.08..-0.18 | -0.9..-3.1 | 0-2/7 | | |
Gates: 3 D-passers (all follow). BH q 0.10 on V: best one-sided p = 0.054 > 0.033 needed. VERDICT: NO-GO (prereg).
Lead B-NM8: following the move over the statement + press-conference window is positive in D for all 4 follow variants
(q0.15 H6: 8/8 D years), and the fade mirror loses in both periods (gross continuation ~+0.1 R). It is driven by the ECB
(+0.24 R/trade over 108 trades); BoE +0.12, RBA +0.06, SNB +0.04. Larger moves (q0.30) did NOT continue in V. Only ~21 trades/yr.
Not validated; not optimised. No 2025-26 data opened.

## B29 confirmation on minutes releases (prereg sha 63985845, fx29.py): FAILED
Frozen B28 rule (follow, q0.15, 90-min window) on RBA minutes 2010-24 and BoE minutes 2010-15 (229 events, 83 trades):
H6 -0.025 R (t -0.5, 7/15 years), H2 -0.020 R; stress -0.04 R. The lead does not carry over to minutes releases.
B-NM8 stays an unconfirmed, ECB-driven near-miss; no further variants of it will be run on 2010-24 data.

## Adversarial checks on B-NM8 (F q0.15 H6, pooled 2010-24, v3 base; no new variants)
Pooled 319 trades +0.133 R (t 2.83). Drop top 3/5/10 trades: +0.104 (t 2.34) / +0.090 (2.08) / +0.061 (1.45).
ECB: +0.391 R in 2010-17 (62) but only +0.033 R in 2018-24 (46); the V result comes from BoE/RBA/SNB (ex-ECB pooled +0.079, t 1.5).
The "ECB-driven" effect did not persist after 2017. Event times verified against entry times (ECB 13:30/14:30 UTC by DST,
14:00/15:00 UTC after the July 2022 schedule change). Verdict unchanged: NO-GO, fragile lead, keep only as a forward shadow idea.
## B30 (IMM expiry, sha 3d2d6f2c): NO-GO. Fade -0.03 R (t -1.2), follow -0.08 R (t -3.3), 179 trades.
