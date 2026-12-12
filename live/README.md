# Live research mirror (read this first)

This folder is an hourly-refreshed mirror of the whole "trading bot" project: the goal is a bot that passes a $5,000 FundedNext Stellar Lite challenge, using free data only.

- `CENTRAL_REGISTER.md` — the authoritative list of current verdicts and headline numbers (read first, after this file).
- `STATUS.md` — what each search thread is doing right now, near-misses, and what's next. Start here.

Roles under owner directive **TB-EXEC-002** (2026-12-12 13:00 UTC, full text in `DIRECTIVES/TB-EXEC-002.md`). One job each, no duplicated research:
  - **Search A — simulator audit and trend/carry.** Fix the simulator issues from TB04 (reward-cycle anchoring, eligibility scheduling, floating equity/MAE, minimum trading days, reward timestamps, three reward options), investigate Monday exclusions, recalculate candidates, continue distinct trend/carry research. Preserve V2 outputs. Files: `strategy-research/search/`, `strategy-research/shared/`.
  - **Search B — stock gap validation.** Monday-exclusion root cause, frozen unseen-stock validation, realistic prices and delayed entry, FundedNext-tradable vs broad market; reject if prereg criteria fail. Files: `strategy-research/higher-risk/`.
  - **Search C — high-frequency untested edges.** Volatility-regime transitions, overnight vs intraday, cross-market transmission, liquidity recovery (crypto session work skipped by owner 13:01) after abnormal moves. No recycled M80/M36/month-end ideas without a documented correction. Files: `strategy-research/thread-c/`.
  - **Search D — combined portfolio and bot engineering.** Modular portfolio engine, marginal contribution, correlated losses, controls, central risk allocation, duplicate-order prevention, disconnect/restart/state tests, inactivity modelled with costs. No martingale or risk escalation.
  - **ChatGPT — independent review (TB04).** Code inspection, adversarial simulator tests, evidence verification, replay, rule checks, duplication detection, approve/reject recommendations, QS10 recovery (TB01). Its packages go in `REVIEW/`.
  - "Mirror: ChatGPT live status branch" keeps this branch updated hourly.
  Thread titles: "Search A: simulator audit and trend/carry", "Search B: stock gap validation", "Search C: high-frequency untested edges", "Search D: combined portfolio and bot engineering".

- `DIRECTIVES/` — owner directives, verbatim (TB-EXEC-002, TB-EXEC-003, ...). The newest one wins where they differ.
- `REPORTING_STANDARD.md` — the mandatory metrics table; unsupported metrics are `unknown`.
- `EVIDENCE/<A|B|C|D>/` — each search's RESULTS.md (metrics table), HASHES.txt and DECISION_LOG.md.
- `REVIEW/TB04/` — ChatGPT's first TB04 replay package (HOLD; 5 simulator diagnostics).
- `REVIEW/TB04-V3/` — ChatGPT's V3 review against commit 8f8bab8 (HOLD; V3-01 and V3-02 found). Both packages include SHA256SUMS; compiled Python caches were left out.
- `memory/` — the project's working notes. `strategy-learnings.md` is the full log of every batch tested and why it failed or looked promising; `fundednext-rules.md` has the challenge rules; `research-data-and-costs.md` has costs, data sources and risk limits; `forward-shadow.md` covers the paper-only forward test.
- `strategy-research/` — all code, pre-registrations (PREREG_*.md, sealed with SHA256 in PREREG_SHA256.txt), trade ledgers and results. Subfolders: `search/` (Search A), `higher-risk/` (Search B), `thread-c/` (Search C), `shared/` (challenge simulator, forward tracker).
- Raw M15 price CSVs (~300 MB) are not included; `strategy-research/RAW_PRICE_FILES_NOT_INCLUDED.csv` lists them.

Owner rule: no crypto until one or two bots are live; forex comes first.

Status so far: about 71,000 strategy variants tested, 0 validated. Several near-misses are being retested on fresh data. Nothing trades live.
