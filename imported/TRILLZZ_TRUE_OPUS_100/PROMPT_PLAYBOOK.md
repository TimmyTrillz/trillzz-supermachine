# TRILLZZ prompt playbook

Copy a template, fill in the [brackets] and paste it. Each template makes Claude do the analytical engineering in the
right order: **evidence → rules → seal → power → one honest run → visual result**. Skipping that order is how
YouTube-style bots get made: they look great and lose live.

## 1. New strategy idea (from a video, a book or your own)
```
STRATEGY INTAKE — [name]
Source: [video link / book / my idea]. Market: [pairs/indices/metals]. Timeframe: [H4/D1/weekly]. Hold: [hours/days/weeks].
Rules as I understand them: entry [..], stop [..], target [..], exit [..], time filter [..].
Do this in order and stop where it fails:
1. trillzz-gate step 1: registry lookup. If it matches DO_NOT_RETEST, tell me which tests closed it and stop.
2. Write the mechanism in plain English: who is forced to trade, and why it should persist. If there isn't one, say "indicator idea" and stop.
3. Turn my rules into exact code-level rules (no vague words), with costs from trillzz-costs and my risk policy [FN25_RESEARCH / SLEEVE_C].
4. Add a random-twin control: same trade count and holding time, random direction.
5. Seal the rules + win criteria (W1 no 7% stop, W2 net > 0, W3 two-thirds of years positive, W4 >= 4%/yr), then run the power check (no returns).
6. Show me the gate result and ASK before any backtest.
```

## 2. Run a sealed backtest (only after a gate PASS or my explicit override)
```
RUN [strategy id] ONCE exactly as sealed in [prereg path] (seal [sha8]).
First: synthetic tests of any new engine code, and confirm earlier sealed results still reproduce to the cent.
Then run once on the development data, add it to the Backtest Lab page (equity curve, by year, by market, every trade, random-twin comparison), report W1-W4 plainly, and record it in the ledger. No changes after seeing the result.
```

## 3. Strategy factory (the "Claude tested 10,000 strategies" idea, done honestly)
```
STRATEGY FACTORY — [family, e.g. breakouts / pullbacks / mean reversion] on [markets], [timeframe].
Before generating anything, seal: the full grid of rule variants (list every parameter value), the training period [e.g. 2011-2018], the validation period [2019-2024], the costs, and the selection rule (e.g. top 5 by training Sharpe that also beat 95% of their random twins).
Generate and test every variant on TRAINING only; record all of them in the ledger (no hiding losers).
Pick winners by the sealed rule, then run ONLY those once on VALIDATION. Report how many survived vs how many random twins would survive by luck.
Show the Backtest Lab page. Do not touch 2025+.
```

## 4. Status when you're lost
```
Use trillzz-status: where am I on the 4-stage roadmap, what happened since last time, and the ONE next step. Plain English, no jargon.
```

## 5. Move a passed strategy to the demo
```
Use trillzz-forward-test for [strategy id] (passed: gate [sha8], backtest [sha8]). Build or verify the MT5 demo EA, preregister a 6-month demo test (mechanics + real costs vs backtest), and ASK me before any demo order. I will enable Algo Trading myself.
```

## Rules that make prompts work better
- Name the **exact** market, timeframe and hold time. "Make a profitable bot" gives Claude nothing to test.
- Always say "seal before computing" and "run once". Those two words stop accidental overfitting.
- Ask for a **random twin**. If a strategy can't beat random trades with the same timing, it has no edge.
- Ask for the **Backtest Lab** page, so you *see* every trade, good and bad.
- One idea per prompt. Ten ideas at once means ten chances for luck to look like skill.
