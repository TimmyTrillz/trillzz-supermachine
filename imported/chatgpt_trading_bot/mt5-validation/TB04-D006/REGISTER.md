# SENTINEL 006 decision register

12 December 2026 · **HOLD**

| ID | Decision | Evidence |
| --- | --- | --- |
| 006-01 | Preserve all original 003–005 evidence and the supplied v3.1 code. | Prior ZIP hashes unchanged. Archive and nested SHA lists verified. |
| 006-02 | Reproduce the attached v3.1 controls without assuming safety of the mock witness. | The local 25 PASS lines and one LIMIT match the attached transcript. The LOCK trace matches by lines. |
| 006-03 | Retain the direct v2 negative-control failure and rerun from retained verified sources. | The original downloaded 005 ZIP was unavailable. D005 sources and Search D baseline remain pinned and reproduced all four defects. The D005 per-ID evidence remains intact. |
| 006-04 | Recognize D003 economic agreement only on representable events. | Original opening BBO and fill share a timestamp. v3.1 takes a prefilled entry, does not model open equity or accept the full event stream, and refuses same-time quote events. |
| 006-05 | Treat a pre-reservation stop observation as a new loss-of-protection finding. | Both executable and unexecutable crossed-stop input were lost at an injected process exit before the reservation commit. A 6-second recovered quote marked the still-open position with no pending stop. Another entry was blocked by the occupied position. |
| 006-06 | Treat recovery safety as conditional on the mock stores. | Missing and coherently conflicting receipts failed closed. Lost acknowledgement did not reissue, competing writers produced one effect per operation, and a lost witness or two-store rewind failed closed. Coherent rollback of all three duplicated the close. |
| 006-07 | Require independently anchored quote and execution evidence. | No previously sanitized archive contains a matching, authenticated receipt or complete audited position state. Tick mark traces and imported deal counts cannot fill the gap. |

The minimum restart proof is an authority-owned, integrity-verifiable ordered receipt stream and resulting position snapshot. Bind the stable intent and execution IDs, operation, exact time basis and milliseconds, symbol, side, size, fill prices/size, each fee, resulting position and remaining quantity, and final status or a complete watermark proving absence. The durable watermark must be outside all locally rewindable files. A separate authoritative or durable quote/protection record must bridge the stop-observation gap. Quote age and future-time checks require the source timestamp and a trusted clock; an asserted fresh flag alone is insufficient.

No native compile, terminal access, orders, account change, holdout use, or external publication occurred.
