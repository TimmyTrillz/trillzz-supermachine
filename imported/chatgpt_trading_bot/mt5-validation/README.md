# MT5 engineering and independent validation

Baseline v1 · 12 December 2026

## Environment and inventory

The MetaEditor MCP is authenticated on loopback port 22345. The compiler is available at build 6410. MCP reported an AVX2 default, while the actual CLI harness build used X64 Regular. MetaEditor and MT5 are installed under `C:\Program Files\MetaTrader 5`. The MQL5 data root is the connected instance’s `D0E8209F77C8CF37AD8BF550E51FF075\MQL5` folder. The Trading Bot workspace did not expose a Git repository in this session. Keep versioned source copies and manifests in the project until an authorised repository is available.

The [inventory snapshot](inventory-2026-12-12.json) lists paths, sizes and timestamps from the visible MQL5 tree. It includes vendor examples and does not attribute ownership. Within the 173 source programs, 53 are under Experts, 71 under Indicators, 48 under Scripts, and one sits at the MQL5 root. There are 250 include headers, including 237 under Include, five MetaEditor projects, and 178 EX5 binaries. A read-only search of all 173 sources found zero matches for the MQL5 `#property library` declaration. The headers include reusable library code. Binary-only programs and the top-level copy require separate provenance before use.

## Capability audit

| Capability | Live tools | Evidence |
| --- | --- | --- |
| Workspace, clock and documents | `get_workspace_info`, `get_time_information`, `list_open_documents` | Workspace metadata exercised. Clock and document listing are advertised. |
| Discovery and search | `list_directory`, `find_files_by_glob`, `find_files_by_name_keyword`, `search_text`, `search_regex` | Glob and regex exercised against the allowed MQL5 root. |
| File reads | `read_file`, `read_file_by_lines`, `read_binary_file` | Advertised. |
| File and editor changes | `create_new_folder`, `create_new_file`, `write_file`, `write_binary_file`, `delete_file`, `replace_text_in_file`, `format_source_code`, `open_file_in_editor` | Advertised. The installed workspace was inventoried without edits. |
| Build and diagnostics | `compile_file`, `build_project`, `syntax_check` | MCP reports file and project compilation available. The project harness was compiled from an isolated source copy via the MetaEditor CLI. |
| Outbound HTTP | `send_web_request` | Advertised. It has no role in this validation workflow. |

The connected MetaEditor catalog exposes 23 tools. Workspace metadata reports backtest and journal support, while MetaQuotes assigns tester and journal tools to the separate terminal MCP. A terminal process was listening on loopback port 22346, but host Codex had no enabled registration for that endpoint. Terminal MCP authentication is unverified. APEX’s research task was active, so the shared terminal was left alone. [MetaQuotes MCP capabilities](https://www.metatrader5.com/en/metaeditor/help/mcp_and_ai/capabilities)

MetaEditor permits reads under its MQL5, Tester, Logs and Common directories. Its write and execute roots are MQL5 and Common. The clock tool returned local and UTC timestamps, offset zero and local DST false. It returned no broker-clock sample, so the broker’s day boundary and DST convention remain unverified.

## Reproducible runs

From this directory, use PowerShell 7:

```powershell
./Compile-Harness.ps1
./Test-Harness.ps1 -BuildManifest <path-to-compile-manifest>
./Test-Harness.ps1 -BuildManifest <path-to-compile-manifest> -RealTickSmoke
```

Compilation writes a uniquely named run directory with input snapshots, compiler output, EX5 and hashes. A successful run requires a fresh binary and a compiler record with zero errors and warnings. The synthetic runner stages only the two installed MT5 executables and the verified harness binary in a fresh portable directory. It uses local agents and Math calculations mode. The harness rejects execution outside the tester and has no order API. Its journal marker is required for a successful synthetic run.

| Evidence level | Result |
| --- | --- |
| Compilation | [Build 6410 manifest](evidence/compile-20261212T133441368Z-03b789c1/manifest.json) records 0 errors, 0 warnings and the EX5 hash. |
| Native synthetic execution | [Tester manifest](evidence/synthetic_mql5-20261212T133501405Z-7fdd5eba/manifest.json) records 21 checks, 0 failures, and a native report for that same EX5 hash. |
| Native real-tick smoke attempt | [Model 4 manifest](evidence/real_tick_smoke-20261212T133355011Z-56e6d879/manifest.json) records an earlier harness build. The isolated terminal journal states that the tester did not start because an account was not specified. There were no ticks or report. |
| Offline replay of archived demo data | [Model 4 retry](evidence/real_tick_smoke-20261212T133952240Z-68325109/manifest.json) staged MetaQuotes-Demo EURUSD bars, symbol data, and January 2025 tick history in a fresh portable directory. MT5 still stopped before the test because an account was not specified. The prior portable research launchers referenced the account store of the running shared installation. Checked portable profiles had no separate saved accounts. |
| Historical performance and demo forward | Pending an isolated research account or authenticated terminal MCP, the exact broker symbol and tick feed, and a frozen candidate from APEX. |

The historical route is the native Strategy Tester using the terminal MCP’s `tester_prepare_config`, `tester_run_backtest`, `tester_get_status`, `tester_get_report` and `get_tester_journal`, once an authenticated dedicated research endpoint is available. The documented alternative is a separate portable MT5 instance launched with `/config` and a `[Tester]` section. Use `Model=4`, one frozen configuration per run, and local agents only. Archive the INI, SET, compiled binary hash, report, tester journal and complete deal ledger. Record actual tick coverage and identify periods where MT5 substitutes generated ticks. Confirm commission, spread, swap, slippage and delay from fill and journal evidence. [MT5 command-line configuration](https://www.metatrader5.com/en/terminal/help/start_advanced/start), [MT5 tick generation](https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation)

## Risk gate v1

The [gate](src/RiskGate.mqh) is a pure pre-trade decision function. It rejects invalid inputs, unknown reconciliation, stale or crossed bid/ask, duplicate intents, insufficient risk-adjusted equity or balance headroom, and excess total or correlated-group exposure. Its currency-unit calculations use cents. Drawdown checks reserve projected downside of existing and proposed exposure against the tighter buffered daily or absolute floor.

The [execution estimator](src/ExecutionRisk.mqh) uses the bid/ask side appropriate for the buy or sell, adds adverse slippage at entry and exit, calls the native account-currency profit calculator, and adds commission and a swap reserve. The synthetic suite verifies price-side math and cost rounding with fixtures. The broker-specific account-currency conversion path still needs a symbol-backed run.

The account adapter is still required. It must reconstruct the verified broker-day starting balance using deal history, including booked costs and cash-flow adjustments, and preserve fail-closed behavior while server time or history is incomplete. It must build risk estimates from actual bid/ask, account-currency stop-loss valuation, conservative costs, and exposure across all open positions and pending orders. An adapter must own durable intent reservation and reconcile uncertain submissions and partial fills on restart. The gate takes those facts as inputs. It has no order sender, persistence, active-position liquidation or DST conversion. Intratick gaps and broker fills can exceed a pre-trade risk estimate.

## FundedNext rule baseline

Public Stellar Lite terms show phase targets of $400 and $200 on $5,000, a $200 daily loss limit and a $400 maximum loss limit with an unmodified $4,600 floor. The current help page distinguishes two trading days per phase from five under the older cohort. FundedNext publishes a daily reset at server midnight, a Quick Strike threshold, and reward options with different timing. Verify TJ’s purchase or reset date, EA entitlement, payout option, add-ons and the exact dashboard rules before freezing a profile. The current standard reward cycle is 10 business days from the funded stage, while older standard accounts have a 21-day first cycle. Both phases, verification and reward approval must fit the 14-calendar-day objective for it to be feasible. [Stellar Lite terms](https://help.fundednext.com/en/articles/17253939-stellar-lite-account), [Daily reset](https://help.fundednext.com/en/articles/9941519-daily-loss-limit-vs-maximum-loss-limit)

Use the [APEX handoff](APEX-handoff.md) for candidate intake. A historical run requires a frozen candidate, broker symbol and tick source, an independent date range, costs and fill assumptions, and an isolated testing route. Demo-forward evidence requires separate authorisation and remains out of this baseline.
