# VIDEO TRIAGE (48 videos, 2026-11-26)

**How these were assessed:** I could not watch the videos. YouTube refused to hand over captions to automated requests, so there were no transcripts. Each verdict is based on the title, channel, length, views, full description and chapter list of every video, fetched from YouTube, checked against what our four projects have already tested (`TRILLZZ_SHARED_REGISTRY/DO_NOT_RETEST.csv`). A verdict can change if you paste a transcript ("…" → Show transcript on YouTube). Per-video table: `VIDEO_TRIAGE.csv`.

The ChatGPT link (`chatgpt.com/s/cx_6b08…`) shows "Shared chat not found" in a browser; it needs your login or has expired. No Claude Code session on this machine is titled "autonomous trading bot". The nearest is TRUE OPUS ("backtest results", the MT5 bot project), which I reviewed.

## Bottom line
**None of the 48 shows verified, cost-inclusive, out-of-sample profit on forex pairs we can trade under your limits.** Most are tutorials, affiliate/vendor funnels, or short "live results" runs, and short live runs prove nothing. One video in the list ran 200,000 coin-flip bots for 30 days and 35% made money.

| Verdict | Count | What it means |
|---|---|---|
| USE_METHOD | 7 | Good testing discipline worth copying (null "random twin", backtest traps, walk-forward, verified live records) |
| TEST | 1 | An idea we can genuinely test on the 15-year export: multi-day trend following with ATR stops |
| CLOSED | 6 | Mechanism already tested here and rejected (RSI, EMA/Stoch combos, scalping, opening-range breakout, MA cross, stochastic fade) |
| NOT_OUR_MARKET | 4 | Crypto, US stocks or gold; not in our data, and one 0.01 gold lot exceeds your $1,000 cap |
| TOOLING | 13 | How to build a bot with ChatGPT/Claude/MQL5; useful engineering, no edge |
| HYPE | 14 | Unverifiable claims: 99% win rate, profit factor 16.57, "never fail", $3K/day, EA vendors and funnels |
| **DANGER** | **3** | "Claude/AI crypto arbitrage bot" videos with code to deploy: this matches a widely reported wallet-drainer scam pattern. **Do not run any code or contract from them.** |

## Worth using (method, not a strategy)
- **"Claude Tested 10,000 Trading Strategies"** (Miles Deutscher): each strategy is compared with a random twin that trades with no logic. We should add a random-twin null to every test.
- **"AI Trading Is a Lie: I Lost Real Money Twice"** (Creator Magic): 3 AI bots lost 21% in 30 days live, and 35% of 200,000 coin-flip bots profited. This is why we ignore short live screenshots.
- **"I Told Claude to Make Me As Much Money as Possible"** (DaviddTech): a fake 2,000,000% backtest from intrabar and trailing-stop traps, then in/out-of-sample testing. Our engine already resolves same-bar stop/target against the trader; it's a good checklist.
- **"Automated Trading Bots Explained (And Why Most Don't Work)"** (AlphaInsider): curve-fitting and verified live tracking.
- **"How To Actually Build a Trading Bot With Claude Code"** (AI Pathways): walk-forward backtesting and a separate risk layer, which matches our framework. Its HMM regime idea is close to our rejected regime switches.
- **"I Built an INSANE AI Trading Bot With Grok"** and **"I Built an INSANELY Profitable Claude AI Trading Bot"** (DaviddTech): incubation before live, and black-box bots failing in crashes.

## The one testable idea
**Multi-day trend following with ATR stops**, the core of DaviddTech's "7 bots I actually run" (on crypto). On forex, every intraday version failed here because costs eat 25-40% of a sub-day move. Over multi-day holds, costs are 1-3% of the move, and the 15-year export gives enough independent trends to test it honestly. That's the next experiment.

## Why the gold EAs don't fit
Three videos push gold EAs (one claims 1.5 years live). Gold isn't in our data, the sellers profit from selling the EA, and under your P0 policy one 0.01 lot of gold (about 1 oz, $2,000+) is over the $1,000 notional cap, so it couldn't be traded anyway.
