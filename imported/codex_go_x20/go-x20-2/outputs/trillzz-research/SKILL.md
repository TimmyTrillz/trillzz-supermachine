---
name: trillzz-research
description: Triage, run, or review a TRILLZZ FX strategy experiment using the shared rejection registry, frozen rules, and after-cost evidence. Use for bot strategy research, candidate backtests, and research handoffs.
---

# TRILLZZ strategy research

Turn a strategy request into one evidence-backed decision. Reuse the existing experiment code and evidence. Read [the project map](references/project-map.md) when a request spans workspaces or the registry is missing from the current checkout.

## Before opening outcomes

1. Check the shared mechanism and do-not-retest registries, then check newer Codex results and the active kit's candidate evidence. Match the economic mechanism, decision-time inputs and horizon. Search aliases across projects. If the same rule has already failed, cite the deciding evidence. Revisit only with a concrete reason that changes what can be learned, such as a demonstrated execution defect or a distinct prospective test. Record the connection to the original.
2. Write a short preflight for one candidate. Record causal entry and exit rules, universe, position sizing, expected frequency, development and reserved dates, source and timestamp conventions, trading costs, drawdown and the stop or advance criteria. Assess signal count and gross movement versus costs and whether the minimum lot can fit the intended notional and loss limits. Give the earliest decisive reason if the preflight fails.
3. Check exposure across Sonnet, True Opus, Arena and Codex, including price feeds from the same market dates. Treat reused periods as development. Keep explicitly protected windows sealed until their protocol authorizes access. If exposure is unknown, report it as unknown. An independent implementation on the same data establishes reproducibility. A second feed on the same dates checks feed sensitivity.

## Run and review

- For a new test, freeze the specification before loading returns. Reuse `queue/research-specs/`, `templates/backtest-job.example.json`, and an appropriate existing replay in the kit or its original workspace. If a supported adapter is missing, implement the smallest strategy-specific change needed for the requested test.
- Use executable quote sides and explicit commission and slippage, plus financing for overnight positions. Label broker receipts, published fee benchmarks, and assumptions. Check quote coverage and time conversions for the candidate's window. Report realized and mark-to-market drawdown according to what the data can actually measure. Model shared account constraints only when the request or candidate calls for them.
- Record candidate ID and mechanism, version or spec hash, data source and dates, trade count, after-cost P&L and expectancy, base and stress costs, maximum drawdown, period stability, and the evidence file or reproduction command. Mark absent metrics unavailable and explain the decisive limitation. When useful, compare to a fixed baseline chosen before testing. For a promising result, reproduce it with a separate implementation and assess uncertainty at the level of independent observations.
- Report one decision in plain language: rejected, blocked, research-only, or ready for independent validation. Use the existing automation schema if emitting a machine-readable review. A working worker, passing tests, one good block, or positive total with a failed gate is insufficient for promotion. Reserve paper-forward and account verification for candidates with credible independent after-cost evidence.
- Record the outcome in the existing owner workflow when asked to update it. Keep original evidence and IDs. Give one next task only if it answers a named uncertainty. Keep research offline and within the requested budget and permissions.

## Example prompts

> Use $trillzz-research to reconcile the latest TRILLZZ results. Check whether the current candidate duplicates a closed mechanism. Cite the decisive evidence and return one next experiment or one named blocker.

> Use $trillzz-research to preflight this one mechanism. Check data exposure, achievable trade count, costs and minimum-lot feasibility before any return test. If it passes, freeze the rule and run the smallest existing replay that answers the question.
