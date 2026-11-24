# Issue 21 — first future three-pair tick hour, integrity gates

Status on 2026-11-24: MetaEditor 6327 native V1.01 compile and default-disabled export refusal PASSED as reported from local Windows; AUDUSD, AUDJPY, USDJPY quote/spec prechecks PASSED on same MetaQuotes-Demo terminal. No eligible first-hour source had yet been exported. Frozen V3 is unchanged.

V1.01 owner-reported MQ5 SHA256: ac60662b1ba940f7bd3a500f70db01dd9ceccb16f380032982e0e3e0a3c507cd. EX5 SHA256: b0f792fdbb7fa592d828284e811c69060da99e34e689a325ab52cc3301b57e92.

Indicative arithmetic from the three observed snapshots: implied AUDUSD Bid = 105.765 / 159.231 = approximately 0.664223675; implied AUDUSD Ask = 105.771 / 159.227 = approximately 0.664278043. Long edge = -0.46325 pip versus direct Ask 0.66427; short edge = -0.48043 pip versus direct Bid 0.66423. QUOTES WERE NOT TIME-ALIGNED; NOT AN EXECUTION SIGNAL.

## Local Codex action, only AFTER numeric server-hour completion

First authorized interval: FromServerEpochSeconds=1795564800, ToServerEpochSeconds=1795568400, end exclusive. V1.01 must see TimeCurrent() >= 1795568400. Windows Time is unsynchronized; DO NOT claim that two-hour local-clock difference establishes independent UTC mapping.

With the same existing MetaQuotes-Demo account, use the already native-compiled V1.01, explicitly EnableThreePairExport=true, and an immutable new export prefix TRZ_TRI_20261125_0000. No orders, no FundedNext account, no changes to V3. Preserve the three actual original CSVs, native agent journal, exact SHA256 and server timestamps. Stop if any symbol missing, CopyTicksRange reports an error or outputs are partial.

From repository root run the full 33-test suite:

    python -B -m unittest tests.test_aud_triangle_capacity tests.test_triangle_first_hour_integrity -v

Then run the new read-only source gate, substituting real private filenames and hashes (not examples presented as data):

    python -B -m research.triangle_first_hour_integrity --audusd 'C:\ACTUAL\TRZ_TRI_20261125_0000_AUDUSD.csv' --audusd-sha256 REAL_SHA256_1 --audjpy 'C:\ACTUAL\TRZ_TRI_20261125_0000_AUDJPY.csv' --audjpy-sha256 REAL_SHA256_2 --usdjpy 'C:\ACTUAL\TRZ_TRI_20261125_0000_USDJPY.csv' --usdjpy-sha256 REAL_SHA256_3

Source gate requires exactly three original, hash-matched exporter filenames, frozen first-hour server-epoch boundaries, chronological timestamps, positive uncrossed bid/ask, valid flags and at least one tick within 60 seconds of each boundary. It reports per-symbol first/last time, tick count, spread range and mean, duplicate millisecond count, maximum tick-to-tick gap, minute coverage, and fixed integer-second as-of availability across all three streams at <=250ms age. It does not prove complete broker source history, client receipt latency or independent UTC mapping. A quote-value change flag is not a heartbeat.

GitHub Actions 33/33 source tests passed on Python 3.11, run: https://github.com/TimmyTrillz/trillzz-supermachine/actions/runs/45455951234 . These tests used handcrafted synthetic rows, NOT real prospective market data.

If quality passes, retain the three originals and obtain the remaining contiguous future hours with private SHA manifests. Only after a full unaltered day run the frozen AUD triangulation capacity screen. One hour/day of ticks is NOT independently validated profitable alpha. FUNDED DEPLOYMENT = NO GO.