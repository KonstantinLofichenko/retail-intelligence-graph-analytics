# M1.3b — Four-day live ingestion pilot acceptance

**Final M1.4a roll-up:** [Independent SQL acceptance and confirmed Silver boundary](m1-bronze-ingestion-acceptance.md) records 63 published dates / 140,761 active sessions, no duplicate technical row identifiers, zero invalid hashes, and passed active-attempt/schema consistency. All Bronze is retained; initial Silver is June–July 2017 only (135,390 sessions). The execution measurements below remain historical acceptance snapshots.


Execution: 2026-12-21 UTC; finalized 2026-12-22. **Accepted: 9,918 sessions validated, loaded and published.** The owner separately authorized the pilot, the response-cap adjustment and the new August 8 attempt. This acceptance does not authorize July or full historical ingestion.

## Aggregate evidence

| Source date | Source / landing / ClickHouse / active rows | Downloaded body bytes, all attempts | Compressed accepted pages | Execution seconds, all attempts |
|---|---:|---:|---:|---:|
| 2017-06-30 | 2,499 / 2,499 / 2,499 / 2,499 | 219,180,105 | 8,966,730 bytes | 78.698 |
| 2017-07-01 | 2,048 / 2,048 / 2,048 / 2,048 | 161,519,030 | 6,975,647 bytes | 61.814 |
| 2016-08-08 | 2,815 / 2,815 / 2,815 / 2,815 | 825,413,946 | 17,468,109 bytes | 528.249 |
| 2017-08-01 | 2,556 / 2,556 / 2,556 / 2,556 | 243,151,804 | 10,705,625 bytes | 377.387 |
| Total | **9,918 / 9,918 / 9,918 / 9,918** | **1,449,264,885** | **44,116,111 bytes** | **1,046.148** |

Execution seconds sum recorded extraction/load/verification runs, including stopped runs; they exclude owner-review pauses and credential setup. The accepted August 8 attempt took 440.301 seconds; August 1 took 377.387 seconds. Accepted page bodies total 1,054,109,360 bytes before compression. Source metadata and rejected/truncated responses explain why charged transfers exceed accepted page bodies.

Checks passed for each accepted date:

- Source metadata count equals complete manifest, loaded occurrence count and active-view count.
- Landing gzip/file hashes and exact raw-response hashes validate. Expected logical payload hashes match stored hashes and SHA-256 recalculated from ClickHouse payloads.
- No duplicate row offsets, session keys or logical payloads were found in accepted attempts.
- Exactly one validated attempt per date is visible through `bronze.ga_sessions_active`; the private publication journal agrees with the server mapping. Previous incomplete August 8 landing is not published.

## Stops, budget and preservation

June 30 initially reached the 16 MiB response cap; the approved 64 MiB cap allowed the same attempt to resume. August 8 then reached 64 MiB with 100-row pages. The old CLI deliberately rejected changing page size within that attempt. After approval, a new August 8 attempt used 10-row pages, followed by August 1 with 10-row pages. No unrelated error was retried automatically. Earlier responses were retained and charged; the deliberately new August 8 attempt reread that day under explicit authorization.

The original shared pilot ledger remains **1,449,264,885 / 2,147,483,648 bytes (1.35 / 2 GiB)**, with **698,218,763 bytes remaining** and no pending reservation. Compressed private artifacts, including historical attempts and duplicated transfer receipts, occupy **115,794,331 bytes (110.43 MiB)**. The cap measures response bodies read, not headers/TLS, total wire traffic or monetary charges; no account billing amount was measured. No SELECT query job was submitted by this REST extraction.

Operational evidence remains under ignored `private/ingestion/`: the original run, 64 MiB continuation and 10-row run each retain their own result file, manifests, schemas, checkpoints, receipts and page bodies. Original attempt artifacts and the M0 ledger were verified unchanged. No token, visitor ID, GCLID, personal project configuration or source row is included here. No commit/push occurred.

## Scope and next gate

Transport integrity and publication are accepted; Silver/Gold business reconciliation remains outstanding. The trusted local admin, single cooperating writer, immutable published rows, metadata-not-snapshot and unresolved redistribution-rights limitations remain documented in [readiness](m1-live-pilot-readiness.md). No financial quality defect from M0 is repaired or waived by this pilot.

Next: proposed July 2017 development subset, then validate the complete end-to-end pipeline before separately approving full historical backfill. See [M1.4a preparation, estimates and commands](m1-july-development-ingestion.md).


Finalization verification (2026-12-22) reused the complete offline suite (44 passed, two opt-in skips) and both explicitly enabled local artificial-data integrations (2 passed). Five adaptive-pagination regressions are included in that suite. No further source request or pilot-ledger write was performed to finalize this report.
