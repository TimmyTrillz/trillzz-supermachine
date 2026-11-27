---
name: owner-target-steady-growth
description: "Owner's success bar (2026-11-27) - steady 1-2%/yr account growth over decades (>=100% over 50 yrs); never duplicate True Opus work; backtest before asking to deploy"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 02da4306-8f8c-4deb-afab-67b72b1df916
  modified: 2026-11-27T13:40:45.108Z
---

The owner's bar for a bot (2026-11-27): it must grow the account by at least **1–2% a year**, steadily over long history ("at least 100% over 50 years"). Not every single year, but consistently over decades.

**Why:** the owner judged bot #2 (gold trend: 0.34%/yr) "not even good". They want a long-run steady grower, not a lottery.

**How to apply:**
- Report every strategy as: %/yr over the full history, the 2010–2024 split, the share of positive years / rolling 10-year windows, and the worst drawdown.
- Always show the backtest **before** asking the owner to switch anything on.
- Next prompts must never duplicate the "Bot skills organization" (True Opus) chat. Check [[trillzz-project-state]] and `trillzz-team/LANES.md`. True Opus owns new 1–3 day FX mechanisms; OPUS 1 owns the monthly CVM + gold/edge-2 portfolio work.

**Update 2026-11-27:** the owner now wants **2 different bots, each making 2% a month on a $5k account**. That is about 27% a year, which needs an annual Sharpe of about 2 inside an 8% max loss. The best edge found so far is about 0.6. Be honest about that gap with numbers; don't hype.

**Update 2026-11-27 (later):** **FOREX ONLY for now.** No gold or other markets unless the owner says so. Ask before widening the scope. The owner wants safety plus results, and accepts changing parameters, but only honestly: settings can't create an edge.
- 2026-11-27 owner clarified: target is MONTHLY: start 1-2%/month, then 2-3%+/month, built by combining several verified forex strategies in one bot. Honest math: 1%/mo ~ portfolio Sharpe 1 at ~12% vol = ~4 uncorrelated fast edges of Sharpe 0.5; 2%/mo ~ Sharpe 2 = ~16. Only CVM is proven (slow).
