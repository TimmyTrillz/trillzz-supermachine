# PREREG Batch 15 (lane A, near-miss 1 fix): US stock long trend on an out-of-universe stock set
Date: 2026-12-12 (UTC). Research risk $37.50/trade. Sealed before the data is opened.

## Why
Near-miss 1: US13 long trend passed discovery in batches 11-13 (D t 2-3.5) with V +0.1..0.5 R on only 20-70 trades,
and US13 is today's mega-caps (survivorship). Fix: run the SAME frozen rules on every other US stock CFD on
MetaQuotes-Demo, which were not used to choose the rules, and compare to a plain always-long control.

## Data
Out-of-universe (OOU) set = the US stock CFDs that thread B exports for HR batch 9 (MetaQuotes-Demo, M15 -> daily
via the batch-8 loader), excluding US13, GOOGL and ETFs; a symbol needs >= 2 full years. Window 2015-01-01..2024-12-31.
Known residual bias: the broker lists only stocks that still trade today. The control below absorbs most of it.
Costs: batch-8 stock pack (0.05% RT spread assumption, 0.004%/side commission, swaps), stress pack; $2,500 notional
cap per position (1:2 leverage on $5K), skip infeasible.

## Frozen rules (no new parameters; exactly the batch 11/13 code)
R1 T1 long, N=60,  T=20, k=3      R2 T1 long, N=120, T=20, k=3      R3 T1 long, N=250, T=20, k=3
R4 T2 long, N=100, T=20, k=3      R5 T2 long, N=200, T=20, k=3      R6 E1 long, N=100, k=3, trail m=3 (no cap)
CONTROL C: long every Monday (T1 with sign forced +1), T=20, k=3.

## Units
U-all: every signal per stock, one position per stock (edge measurement, max power).
U-2 and U-5: pooled portfolio, max 2 / max 5 open (what an account can hold; 5 x $37.50 < $200 daily limit).

## Gates (all must hold for a rule to count)
1. U-all mean R > 0 under base AND stress, t >= 2.0 (stock-clustered by year: also >= 7/10 positive years).
2. Beats the control: U-all mean R(rule) - mean R(C) > 0 with Welch t >= 2.0.
3. Holm correction across the 6 rules on gate 2.
4. U-5 portfolio scored with shared/challenge_sim.py at $25 and $37.50; report pass/breach odds.
A rule that passes goes into the shadow forward test as a new sealed candidate. 2025-26 stays sealed.
