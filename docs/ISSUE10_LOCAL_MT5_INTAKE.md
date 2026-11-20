# Local MT5 validation and prospective data intake

This milestone adds executable local tooling. Issue #10 was inaccessible through the GitHub API and web route. The official MetaTrader configuration page also returned 403 in this environment. Follow the application's own server configuration for exact menu labels and endpoint details. [Issue #10](https://github.com/TimmyTrillz/trillzz-supermachine/issues/10) · [MetaTrader MCP configuration](https://www.metatrader5.com/en/terminal/help/mcp_and_ai/configuration)

## Minimum Windows setup

1. On the Windows machine with MT5, open **MetaEditor** from MT5 with **F4**. In MetaEditor's MCP settings, enable the local server and copy the HTTP server URL shown by the application. Keep it bound to loopback. If the MCP setting is absent, update the local MetaTrader installation and consult the official configuration page. Never expose the port publicly.
2. In Windows PowerShell on that same machine, with the local Codex CLI installed, register the displayed HTTP MCP URL and check the registration.

   ```powershell
   codex mcp add metaeditor --url "<paste-the-displayed-local-HTTP-MCP-URL>"
   codex mcp list
   codex
   ```

   In that Codex session, inspect the connected tools and verify a harmless editor operation before compilation. If the application supplies a generated Codex configuration or uses different transport settings, use the generated configuration instead. Do not copy tokens into this repository. The cloud workspace cannot reach this Windows loopback service. MetaEditor MCP is sufficient to start. Leave Terminal MCP off unless the available tools and configured permissions restrict it to read-only or tester work. Run the tester from its GUI if there is no verified tester tool.
3. Compile `TrillzzPaperReplayV2Parity.mq5` using local MetaEditor or the PowerShell helper with paths appropriate for that installation. Use the existing [parity procedure](../mt5/README.md) for one authorized real-tick local Strategy Tester pass. Keep the native compiler log, terminal journal, input tick export, callback tape and virtual ledger. Submit the two tapes and ledger to the independent oracle. Use a demo-only environment or cached tester data, with no funded login and no live attachment of the paper replay EA.

   ```powershell
   .\mt5\Compile-PaperReplay.ps1 -MetaEditor "C:\PATH\TO\metaeditor64.exe" -OutputDirectory "$env:TEMP\trillzz-parity-compile"
   ```

The helper creates a fresh compile directory, calls native MetaEditor, checks for a new EX5 and a zero-errors, zero-warnings summary, and hashes source, binary and log. If a localized compiler uses a different summary format, the helper blocks; retain and review the original log. It never launches the terminal or initiates activity.

## Read-only forward evidence

The separate `TrillzzReadOnlyQuoteRecorder.mq5` defaults off and admits only an existing local demo environment. It makes no connection itself and exposes no order interface. When enabled for a future authorized run, it writes ordered quote observations, bid/ask update flags, source milliseconds, local UTC receipt seconds and a monotonic clock to a fresh local file. The capture includes no account credentials. Native compilation of this recorder is also pending. Do not attach it to a funded account. Local receipt is different from broker timestamp and does not establish that the terminal delivered every tick.

The Python intake captures preserved source bytes and a locally observed timestamp for each forecast and first actual. It refuses a forecast captured after the scheduled release, an actual captured before it, mismatched event metadata, replacement records and source checksum mismatches. Match event data only to a later receipt window after the actual document was observed. The quote join requires strictly ordered tape sequence, coherent receipt and monotonic clocks, positive spread, and separate bid and ask freshness. It reports an observed difference and a usable quote or no match. It places no orders, prices no strategy and reads no historical holdout.

```bash
python -B -m research.pit_intake capture private-captures event-id forecast forecast-original.pdf "Source revision URL" 2026-12-01T13:30:00Z percent 2.1
python -B -m research.pit_intake capture private-captures event-id actual release-original.pdf "Issuer URL" 2026-12-01T13:30:00Z percent 2.2
python -B -m research.pit_intake inspect private-captures/event-id-forecast.json private-captures/event-id-actual.json private-quotes.csv AUDUSD --delay-seconds 300 --window-seconds 60
```

The commands show syntax with illustrative values. For real observations use legally held original documents, record the forecast contemporaneously before release, and record the issuer's first actual on receipt. The timestamp proves local receipt only under a verified local clock. Values and source references are operator-supplied; a hash does not authenticate upstream publication timing, first-print status or rights. Maintain an independently checked, synchronized local clock, source rights and explicit release provenance. Keep captures outside Git.

This enables a prospective acquisition and feasibility phase instead of recycling the prior ETF sample. It produces no new alpha claim. Once a sufficient prospective batch has verified event semantics and fresh matched quotes, assess cost coverage and nonoverlapping eligible opportunities before freezing a strategy. No approved risk setting or frozen strategy was changed.

## Executed evidence

No MT5 or MetaEditor connector was exposed to this cloud task. No MetaEditor or Wine executable was found. No native compile, tick replay or terminal journal was produced. The existing deterministic parity fixture still reproduces in Python. New synthetic checks cover forecast timing, immutable source bytes, quote side age, clock ordering and absence of trading calls. No broker connection, funded login, historical holdout access, order, deployment or merge occurred.
