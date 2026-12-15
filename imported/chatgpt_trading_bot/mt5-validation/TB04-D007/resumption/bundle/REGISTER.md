# TB04 Independent Replay · SENTINEL 007

15 December 2026 · **HOLD for restart safety and native parity** · Separate v4 paper reference

## Decision and provenance

I used TJ's 12 December SENTINEL 006 report, retained Directive 005 and 006 packs, pinned Search D v0.14 export, earlier independent register and the recovered trial register. The 005 file required by red.py was available here. Both inputs are included. The 005 pack is the independent adapter pack, distinct from the Windows MT5 evidence ZIP. Prior Search D and v3.1 files were left unchanged. No APEX changes. No inference about active jobs.

The original D003 CSV, event tape, Windows v3.1 mapping and output, supplemental checks and per-ID map were unavailable. D003.json transcribes the supplied JSON. Its hash differs from the original files. The user-supplied reference.py and test.py hashes match. The v3.1 logs and LOCK trace also match the retained results byte for byte. D005's two different 21-check suites remain separate. This review does not reclassify the D005 results or verify the 14,506-event trace.

## Results

- The exact pinned red.py call reproduced all four v2 failure modes. The unmodified v3.1 suite gave 25 PASS lines and one LIMIT. Separate hard process exits before reservation reproduced lost protection for both executable and non-executable crossings. A stale source time with fresh=True was accepted.
- The v2 entry was seeded using the reported D003 position and fee. Its unmodified exit adapter returned 109907 and charged 70 cents. The 66-cent loss difference comprises 1 cent worse execution and 65 cents higher exit fee. v3.1 reproduced the supported economic slice. It requires a prefilled opening position.
- v4 reconstructed the seven pasted ledger events from six quote or action inputs, including same-millisecond ordering, opening mark, the age refusal, automated protective exit and the final quote and flat refusal. The protective sale is generated, never supplied. The seven entries are in trace.json. The source and receipt clocks coincide by assumption. Prices and times after +5 seconds are synthetic. The +6-second probes below are separate from D003.
- challenge4.py returned 24 PASS lines and two LIMIT lines. These group several assertions. There were ten stop-process exits across five stages and two executability states, plus three entry exits. Four workers competing on one checkpoint produced one simulated sale. A crash before the initial observation was stored left a known source gap and a refusal. After a durable crossing with confirmed no fill and matching open position, recovery kept the stop pending. The next fresh +6s rebound produced 110018 and +2 cents. A separate adverse gap produced 109848 and −168 cents. A confirmed +5s close stayed closed after loss of acknowledgement. These prices illustrate potential outcomes of the fixture only.
- The first v4 test attempt exposed a rejected competing buy that had already entered the observation log and blocked recovery. The final version refuses competing buys before logging. It persists quotes before projecting stops. A separate change added explicit mock coverage and remaining-position certification alongside each feed or receipt transaction. Failed and intermediate code snapshots are preserved in iterations.zip. The initial failure was at the repeated recovery assertion after the competing buy. The original partial stdout is retained.
- A trusted newer execution checkpoint rejects a rewound store. Two intentional counterexamples survive. Whole-system rollback can repeat a sell. More importantly, restoring only the mock database to just after the +5s quote but before its close, then trusting a replacement certificate from that stale database, permits a second sale at +6s. The feed hash and feed watermark are identical, and time advances. The execution-history hash differs. A known newer parent commitment detects the discrepancy. Losing that commitment invalidates the safety claim.

| Synthetic D003 comparison | v2 injected open | v3.1 slice | v4 replay |
| --- | ---: | ---: | ---: |
| Entry cents charged | 5 | 5 | 5 |
| Exit price points | 109907 | 109908 | 109908 |
| Gross cents | −99 | −98 | −98 |
| Exit cents charged | 70 | 5 | 5 |
| Net cents | −174 | −108 | −108 |
| Ending cash cents | 499826 | 499892 | 499892 |

## Scope and unresolved evidence

v4 is a new isolated experiment for this one long whole-fill case. It does not patch Search D, provide a production adapter, or replace the older short-side and Quick Strike tests. The mock combines execution and record commit in one transaction. A real external effect may be asynchronous. The mock certifier is local, unsigned and rewindable. The parent must already know the latest trustworthy execution history. The caller supplies the clock, the complete upstream sequence and the correct head. The experiment cannot discover an unreported missing tick, authenticate receipt time or establish that a real venue kept protection active. Refusals require an external controller to keep exposure fenced. Recovery is observation only. Unresolved entry state stays blocked. Unknown receipts, partial fills and unsupported voluntary exits require reconciliation.

There is no evidence here of an actual broker execution, independent anti-rollback source, MT5 compile, native restart, power-failure durability, calendar eligibility or live protection. The frozen synthetic time is 29 March 2025, 12:00:00–12:00:20 UTC, a Saturday. It tests no market session. One synthetic round trip finished −$1.08 on the baseline reference. No historical or demo trades. No strategy trials registered, attempted, abandoned or spent. Market P&L, profit factor, worst daily and total trading equity loss, challenge and survival rates, 14-day receipt probability and payout remain unmeasured. Quick Strike exact boundary and rounding remain unresolved. No holdouts, terminal, account, credentials, orders, purchases or external publication.

## Reproduction

Python 3.12.16, Linux, standard library. Extract to an empty folder. SHA256SUMS covers the supplied files apart from itself. Run the following command to verify all digests and execute all six comparisons in disposable directories.

```text
python -B verify.py
```

Equivalent individual commands are below. Expected stdout files in order are red.log, old.log, lock_trace.json, legacy.log, trace.json and v4.log.

```text
python -B red.py TB04-SENTINEL-005.zip SENTINEL-Search-D-v014.zip
python -B test.py
python -B reference.py lock.json
python -B legacy.py
python -B paper4.py
python -B challenge4.py
```

Next action is the unsent SENTINEL-007.txt. The top priority is challenging recovery with genuinely separate knowledge of execution finality and observation continuity. Avoid another local digest as a substitute.
