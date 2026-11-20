# Calendar source acquisition and provenance audit

**Decision: reject both sources for use in the current replay.** This is an acquisition and evidence decision. No dataset rows were obtained, so their intrinsic data quality was not adjudicated. The authorized audit scope was 2017–2020. No other years or substitute forecast data were inspected.

The previous external-signal milestone was pushed at `ae652136abfb26797827faa33c4d90b6db18ffd5`. A remote reference lookup and a separate Git fetch both returned that exact commit. The latest Issue #7 comment could not be read: the comments API returned Forbidden and the issue web route returned 404. The remote audit branch list contained the earlier VIX and alpha-evidence audits, with no accessible calendar-source handoff. The workspace contained the four previously supplied market and handoff archives, with neither calendar export attached.

| Source | Observed acquisition result | Replay decision |
|---|---|---|
| Hugging Face Forex Factory historical calendar | Hugging Face dataset discovery and dataset-server checks failed at the proxy with CONNECT HTTP 403. The Forex Factory upstream calendar was also blocked. The inaccessible issue contained the dataset lead, so the exact dataset ID and revision could not be confirmed. | Reject for this replay due to unavailable source bytes and missing point-in-time provenance. |
| FRED/Investing.com consensus dataset | The issue comment did not resolve. GitHub repository discovery produced no verified exact artifact and then returned HTTP 429. Investing.com, FRED and ALFRED endpoints failed at the proxy with CONNECT HTTP 403. | Reject for this replay due to unidentified dataset revision and unavailable source bytes, forecast provenance and underlying rights. |

For each source, the file digest, 2017–2020 event count, field missingness, timezone/DST convention, release-time accuracy, forecast vintage, revision treatment and redistribution permissions are **unmeasured or unverified**. A count of zero would misrepresent the access failure as an empty dataset. There are no verified events eligible for delayed FX execution. [Acquisition evidence](../evidence/calendar-provenance-access.txt)

A scheduled calendar time would not by itself establish the actual release time. A forecast column without a pre-release capture timestamp and revision history would not establish what was available before the announcement. A vintage of a published FRED actual would not authenticate when an Investing.com forecast was collected. Public accessibility or a wrapper's license label would not establish redistribution rights for the underlying rows. These are the provenance questions to check once a revision is available; they are not inferred defects in either unseen dataset.

**To resolve the blocker:** supply the exact dataset URLs and revisions from Issue #7 or attach permitted original exports with their source documentation. For a row-level 2017–2020 audit, include timezone-aware actual publication times, forecast collection timestamps or original pre-release snapshots, first-release and revised values, and terms covering the underlying data. Only then can the rows be matched to contemporaneous Bid/Ask and evaluated for delayed execution. Scheduled times and retrospective consensus values will not be substituted.

No backtest or new strategy was created. Approved limits, rejected rules and sealed periods were preserved. There was no account activity, trading, spending, deployment or merge.
