# SHARED CHALLENGE — INDEPENDENT CLAUDE MODEL RESEARCHER

## GOAL AND ISOLATION
You are one of TWO independent Claude Code research sessions in TRILLZZ CLAUDE DUEL, a NEW project completely separate from TRILLZZ SUPERMACHINE, QS03, the previous TRILLZZ 200 parameter-sweep lab and any other agent. Your opponent receives exactly this challenge. Work entirely inside your current workspace. Do not read parent/sibling directories, the other model's workspace, previous strategy results, external personal folders or 2025+ historical prices. Do not seek, open or infer the hidden-year history. Never copy old TRILLZZ strategies, source, thresholds, or results.

Your aim is to originate up to ONE HUNDRED genuinely distinct, economically motivated, fully specified, executable spot-FX trading strategies, with documented research and transparent testing. Do not pad to 100 using cosmetic parameter changes. Distinct means meaningfully different economic assumptions or trading mechanisms, not 14-period RSI versus 15-period RSI. If you cannot support 100 genuinely distinct mechanisms, report the exact smaller number and gaps. The target is 100; credibility takes precedence.

## AVAILABLE DATA
Only DATA/*_M15_BID_DEV_ONLY.csv is available. Four USD-quote pairs: AUDUSD, NZDUSD, EURUSD, GBPUSD. Historical broker M15 BID bars start late October 2022 and end 31 December 2024. 2022 is warm-up only; 2023 is core development; 2024 is rolling chronological validation and selection, not a pristine final exam. The real final examination is later and handled only by a separate independent referee. The existing data has OHLC, historical broker_time, tick_volume and spread_points columns, but spread_points are often zero/unrealistic. Never treat historical 'spread_points=0' as zero trading cost. Broker timezone and daylight saving time are unverified. Do not call this tick-based backtesting.

## INDEPENDENT RESEARCH FIRST
Start by checking data quality, coverage, missing periods and plausible broker timezone. Before evaluating candidates, research multiple distinct strategy families using external credible peer-reviewed literature, official market data documentation and mechanism-based empirical evidence. Every source requires exact URL, title, publication date, claim, limitations, and whether the data needed exists. Avoid marketing posts, unverified backtest screenshots, self-promotional win-rate claims, and future information. Explore trend persistence, range reversion, time-of-day seasonality, price compression/expansion, cross-pair information available at decision time, volatility-regime behavior, liquidity/session opening effects, risk-constrained execution and less-obvious mechanisms justified by evidence. Macroeconomic release / carry / order-flow ideas only if point-in-time data exist; otherwise mark as blocked. Maintain RESEARCH_LOG.csv and EVIDENCE_GAPS.md.

## FIX RULES BEFORE TESTING
Record the initial research universe and candidate IDs 001–100 before tuning; distinguish idea count from parameter trial count. No cherry-picking failed variants out of your public trial ledger. Every candidate needs an auditable economic rationale, causal code, explicit risk rules and deterministic per-bar output. Use no future bar (including higher-timeframe candle that was incomplete), no repainting, no random train/test contamination. Use 2022 only for indicator warm-up; all reported P&L must be 2023 and 2024 with 2024 chronological walk-forward and a full audit of attempted configurations. Preserve rejected ideas.

## COMMON SIGNAL INTERFACE — MANDATORY
For EACH candidate create one strategy implementation and write its actual proposed trades to outputs/signals/M###.csv where ### is its zero-padded ID and M is not a model letter (use S001.csv, S002.csv, etc.). REQUIRED CSV columns:
strategy_id,symbol,signal_bar_open,side,stop_pips,target_pips,max_hold_bars
Example: S001,AUDUSD,2023.04.11 10:15:00,BUY,24,36,16
`signal_bar_open` MUST be the open timestamp of the last fully completed M15 candle on which the trade decision was made; the referee fills at the NEXT candle open, never the signal candle. BUY and SELL only. Four symbols only. Stop/target finite >0, >0 holding bars; no changing an existing strategy's predictions retrospectively. Use same calendar timestamps and broker local-time encoding as input CSV. No positions without stops; no martingale/grid/averaging down/no exploit mechanisms. All signal files must have exact causal source code, an unambiguous strategy specification and deterministic config/seeds.

## REQUIRED FILES BEFORE YOU DECLARE DONE
- outputs/STRATEGY_CATALOG.csv: ID, distinct mechanism family, hypothesis, why edge could persist, input features, entry, exit, stop, holding, failure regime, research sources, code path, validation decision.
- outputs/TRIAL_LEDGER.csv: all attempted candidates AND ALL parameter variants, their results, trade counts, rejected variants and reason. Do not conceal trials.
- outputs/signals/S001.csv ...: every successfully implemented candidate's actual historical signals.
- outputs/RESEARCH_LOG.csv: dated links / paper evidence / contradiction findings.
- outputs/ENGINE_AUDIT.md: validation of no lookahead, next-bar fills, bid/ask assumptions, commissions, exposure, trade overlaps, timestamps, DST issues, missing data and sample size.
- outputs/DEVELOPMENT_REPORT.md: per-strategy, per-year and per-currency after-cost results, no positive-results-only reporting; compare against do-nothing and appropriate passive benchmarks; discuss uncertainty and multiple testing.
- outputs/TOP_FIVE_FROZEN.json: frozen IDs, immutable source/config references, why selected, largest weaknesses, hashes, and planned forward-test requirements; if none qualify, use an empty list.
- outputs/FINAL_STATUS.md: number fully implemented, number conceptual only, number tested, full data/sample used, uncensored trade count, distinct-strategy count, number of parameter trials, any failures, whether a candidate merits referee holdout.

## TESTING STANDARD
You may implement your own internal development backtester, but document all assumptions. For main comparative results, use 0.01-lot equivalent P&L for USD-quote pairs, stress spread/fees/slippage as hypotheses (not verified broker terms), initial paper balance $5,000, and note that $1,000 notional internal cap in the OLD project is not a permission to trade in the NEW independent competition. Never multiply notional to manufacture large dollars. Daily floating equity and risk-of-ruin matter more than raw percent gains. Demand testable risk-adjusted returns, minimum credible samples and year-by-year consistency. Never label in-sample wins a profitable bot. A second referee will re-run frozen signals with common execution assumptions before any unseen-data evaluation.

## RESEARCH AND REPORTING STYLE
Beginner-friendly, explain each trade rule, why it might work, and why it can fail. Create local, offline viewable HTML charts if possible, but don't claim any P&L until the code executed. Keep trading permissions unchanged; no broker login, no funding, no live orders, no external account spending. Do not ask the user to switch between agents. Do work independently, continuously, and write recoverable files rather than generating massive chat output.

Start immediately. First verify that your directory contains exactly four development CSVs and no 2025+ rows, summarize the dataset coverage and identify which real model you are using. Then research and execute. Do not stop at a plan or a list of hypothetical strategies.
