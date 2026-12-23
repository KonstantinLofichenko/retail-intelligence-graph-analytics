# M1.4a — July 2017 ingestion acceptance

**Final M1.4a roll-up:** [Independent SQL acceptance and confirmed Silver boundary](m1-bronze-ingestion-acceptance.md) records 63 published dates / 140,761 active sessions, no duplicate technical row identifiers, zero invalid hashes, and passed active-attempt/schema consistency. All Bronze is retained; initial Silver is June–July 2017 only (135,390 sessions). The execution measurements below remain historical acceptance snapshots.


Completed 2026-12-22. **Accepted: all 31 July daily tables, 71,812 complete sessions, validated and published in ClickHouse Bronze.** This is the approved development subset; it does not authorize full historical ingestion or certify Silver/Gold metrics.

## Execution and reuse

The default initial page size was already 500; the existing reduction ladder is **500 → 250 → 100 → 50 → 25 → 10 → 5 → 1**, at a fixed 64 MiB response cap. Explicit new-attempt overrides remain supported; incomplete attempts preserve their saved initial/current sizes. Logging, accounting, checkpoints and publication logic were retained without new implementation or dependencies.

July 1–5 were found COMPLETE locally and already published. Their source/landing/Bronze/hash/uniqueness checks were rerun locally, with no redownload or replacement of their manifests/pages. There were no completed unpublished attempts requiring a load. July 6–31 were then extracted, loaded, validated and published sequentially before the next date started, all using the existing July ledger. Short-lived tokens were obtained through the existing authenticated account/project; token values and project configuration remain private. No source requests outside July or BigQuery analytical query jobs were submitted.

## Results and resources

| Measure | Verified result |
|---|---|
| July daily tables / sessions | **31 / 71,812** |
| Reused dates / newly extracted and loaded dates | **5 / 26** |
| Completion-run wall time | **1,897.732 seconds — 31m 37.7s**, including local validation and receipt reconciliation |
| Completion-run extraction / loading time | **1,646.097 / 149.728 seconds**; combined **1,795.825 seconds — 29m 55.8s** for July 6–31 |
| Historical extraction time across accepted July manifests | **1,859.256 seconds — 30m 59.3s**, including previously completed July 1–5. Prior loading durations for July 2–5 were not recorded; no complete cumulative historical loading time is claimed |
| July ledger, cumulative response bodies | **8,819,543,180 / 17,179,869,184 bytes (8.214 / 16 GiB)** |
| Remaining July transfer allowance | **8,360,326,004 bytes (7.786 GiB)** |
| New response-body transfer during this completion run | **8,091,909,477 bytes**; the ledger already held 727,633,703 bytes |
| Adaptive reductions | **41 across accepted July attempts; 40 during this completion run**. July 5 retains its historical initial-1,000 → 100 reduction from the older ladder |
| Accepted July gzip page bodies | **268,435,660 bytes (256.00 MiB)** |
| Accepted July attempt directories, all files | **269,971,942 bytes (257.47 MiB)** |
| July ledger/receipt directory | **371,929,846 bytes (354.70 MiB)** |
| All private ingestion storage, including pilot/history/receipts/logs | **751,334,064 bytes (716.53 MiB)** at completion measurement |
| ClickHouse Bronze July partition | **176,050,934 bytes on disk (167.90 MiB), 71,812 rows** |
| Complete ClickHouse Bronze raw table | **202,138,895 bytes on disk (192.77 MiB), 79,682 rows**, including retained non-July pilot days |

Times are measured subprocess/manifest durations, not estimates of billable cloud execution. Storage is a point-in-time measurement; local logs/manifests and ClickHouse background merges can change byte totals. Budget bytes are raw response bodies read, including metadata and capped/rejected responses, not compressed bytes, headers/TLS or monetary charges. July 1 was charged to the original pilot ledger and is reused without charging the July ledger again.

## Validation

- Exact July 1–31 continuity: 31 published tables, one active attempt per date.
- Captured source metadata `numRows`, complete landing counts, raw Bronze attempt counts and active-view counts agree for every date. Existing days use their retained extraction-time metadata; no fresh cross-day source snapshot is implied.
- No duplicate occurrence identifiers, session keys or logical payloads were found within active July attempts.
- Landing gzip/file/raw-response hashes validate. Expected logical payload hashes, stored hashes and SHA-256 recalculated inside ClickHouse agree; **zero invalid active payload hashes**.
- Private publication journal agrees with the active view. Failed/partial attempts are not visible through the active view.
- Original four pilot dates have unchanged counts and aggregate content fingerprints over payloads, wire rows and provenance/load columns; their recomputed payload hashes remain valid. All previously existing manifests are byte-for-byte unchanged.
- Both transfer ledgers reconcile exactly to their SHA-256-verified response receipts: **628 pilot receipts = 1,449,264,885 bytes**, **536 July receipts = 8,819,543,180 bytes**. Both have no pending reservation and remain below their original limits. The pilot ledger and M0 ledger hashes are unchanged; neither ledger was reset or increased.
- No unexpected failure occurred. Only the existing response-ceiling mechanism reduced page sizes; unrelated errors were not retried.

## Offline checks, files and publication boundary

Existing ingestion tests: **16 passed, one intentional opt-in integration skip**. Existing adaptive tests: **6 passed**, including the 500-row default, explicit 1,000-row override ladder and older initial-100/current-10 resume. No additional tests or infrastructure were added for completion; the pagination code was already correct. Whitespace checks pass.

This finalization updates README, PROJECT_CONTEXT, the July ingestion guide and this acceptance report. Original code, earlier tests and other uncommitted milestone work are preserved. Nothing is staged, committed or pushed. Private operational results/logs remain under the ignored ingestion execution directory; no raw source rows, visitor IDs, GCLIDs, credentials, personal project IDs or private manifests are copied into public documentation.

## Next step and limitations

Develop and validate Bronze → Silver → Gold and representative analytics/graph/BI/governed-answer paths on this real subset, respecting the M0 purchase/visitor/financial contracts and SQLFluff evaluation. **Full historical backfill follows successful end-to-end validation and separate authorization/budgeting.** One month does not establish 52-week forecast/XYZ/ADI performance, annual seasonality or complete pre-July marketing journeys. Source-use/redistribution uncertainty, single-user administration and immutable-published-row assumptions remain unchanged. See [pilot acceptance](m1-live-pilot-acceptance.md) and [ingestion usage](m1-july-development-ingestion.md).

## Per-day aggregate acceptance

All rows below passed source/landing/Bronze/active equality and hash/uniqueness checks. Page sizes record original/current manifest values; existing smaller attempts were deliberately retained.

| Date | Sessions | Accepted pages | Initial → final page size | Reductions |
|---|---:|---:|---:|---:|
| 2017-07-01 | 2,048 | 21 | 100 → 100 | 0 |
| 2017-07-02 | 1,895 | 19 | 100 → 100 | 0 |
| 2017-07-03 | 2,046 | 11 | 200 → 200 | 0 |
| 2017-07-04 | 1,938 | 4 | 500 → 500 | 0 |
| 2017-07-05 | 2,885 | 29 | 1000 → 100 | 1 |
| 2017-07-06 | 2,658 | 7 | 500 → 250 | 1 |
| 2017-07-07 | 2,450 | 17 | 500 → 100 | 2 |
| 2017-07-08 | 1,859 | 7 | 500 → 250 | 1 |
| 2017-07-09 | 1,921 | 4 | 500 → 500 | 0 |
| 2017-07-10 | 2,769 | 8 | 500 → 100 | 2 |
| 2017-07-11 | 2,635 | 6 | 500 → 500 | 0 |
| 2017-07-12 | 2,554 | 18 | 500 → 100 | 2 |
| 2017-07-13 | 2,741 | 9 | 500 → 100 | 2 |
| 2017-07-14 | 2,382 | 7 | 500 → 100 | 2 |
| 2017-07-15 | 1,721 | 7 | 500 → 250 | 1 |
| 2017-07-16 | 1,766 | 6 | 500 → 100 | 2 |
| 2017-07-17 | 2,671 | 24 | 500 → 100 | 2 |
| 2017-07-18 | 2,804 | 29 | 500 → 100 | 2 |
| 2017-07-19 | 2,514 | 8 | 500 → 100 | 2 |
| 2017-07-20 | 2,668 | 19 | 500 → 100 | 2 |
| 2017-07-21 | 2,427 | 25 | 500 → 100 | 2 |
| 2017-07-22 | 1,724 | 4 | 500 → 500 | 0 |
| 2017-07-23 | 1,966 | 7 | 500 → 100 | 2 |
| 2017-07-24 | 2,436 | 25 | 500 → 100 | 2 |
| 2017-07-25 | 2,631 | 27 | 500 → 100 | 2 |
| 2017-07-26 | 2,725 | 28 | 500 → 100 | 2 |
| 2017-07-27 | 2,529 | 26 | 500 → 100 | 2 |
| 2017-07-28 | 2,433 | 7 | 500 → 100 | 2 |
| 2017-07-29 | 1,597 | 4 | 500 → 500 | 0 |
| 2017-07-30 | 1,799 | 5 | 500 → 250 | 1 |
| 2017-07-31 | 2,620 | 8 | 500 → 100 | 2 |
