# M1.4a — Final Bronze ingestion acceptance

Finalized 2026-12-22. **M1.4a is complete and accepted for the authorized Bronze subset.** The owner supplied the final independent SQL validation results below. They are recorded as supplied; no validation query, source download or completed test was repeated during this documentation finalization. Earlier ingestion checks and execution measurements remain in the linked acceptance reports.

## Final independent SQL results

| Coverage / check | Result |
|---|---|
| Published daily source tables | **63** |
| Active sessions | **140,761** |
| June 2017 | **30 daily tables / 63,578 sessions** |
| July 2017 | **31 daily tables / 71,812 sessions** |
| Additional pilot dates | **2 daily tables / 5,371 sessions**: 2016-08-08 and 2017-08-01 |
| Duplicate technical row identifiers | **None** |
| Invalid payload hashes | **Zero** |
| Active-attempt consistency | **Passed** |
| Schema consistency | **Passed** |

Reconciliation: `30 + 31 + 2 = 63`; `63,578 + 71,812 = 135,390`; `135,390 + 5,371 = 140,761`. Daily-table coverage refers to source tables published through `bronze.ga_sessions_active`; it does not mean 63 physical ClickHouse Bronze tables. Bronze retains one complete source-preserving session table and its validated active view. Schema consistency does not imply identical historical source schemas: pre-July and July field differences remain preserved.

## Confirmed Silver development boundary

**Retain all existing Bronze data**, active publications, historical landing artifacts and private accounting/evidence. No deletion, filtering rewrite or replacement of Bronze is authorized by this decision.

Initial Silver development reads **only June and July 2017** from `bronze.ga_sessions_active`: **61 daily source tables / 135,390 sessions**. The intended source-date boundary is `source_date >= '2017-06-01' AND source_date < '2017-08-01'`. This is a modeling contract, not a Silver implementation in this milestone. The additional 5,371 pilot sessions remain in Bronze for source/schema regression and are excluded from the initial Silver development population.

Next implement and validate source-preserving Silver projections and Gold/business metrics within this boundary, retaining M0 visitor/purchase/monetary contracts and reconciliation flags. End-to-end subset validation precedes separately budgeted and authorized full historical backfill. Transport integrity and schema consistency do not certify audited revenue, real-person identity or causal metrics. Source-use and redistribution uncertainty remains open.

## Execution evidence and limits retained

| Scope | Used response-body bytes | Original limit | Remaining bytes |
|---|---:|---:|---:|
| Four-day pilot | 1,449,264,885 | 2,147,483,648 (2 GiB) | 698,218,763 |
| July 2017 | 8,819,543,180 | 17,179,869,184 (16 GiB) | 8,360,326,004 |
| June 2017 | 7,079,668,437 | 17,179,869,184 (16 GiB) | 10,100,200,747 |

These are previously accepted ledger totals, not new execution. Earlier receipt reconciliation passed with no pending reservation. M0 accounting remains separate and unchanged. No ledger is reset, increased, moved into Git or exposed as raw execution metadata.

- [Four-day pilot acceptance](m1-live-pilot-acceptance.md): source/landing/Bronze reconciliation, publication, retained failed responses and original pilot budget.
- [July acceptance](m1-july-ingestion-acceptance.md): 31 dates, reused July 1–5, timings, compression/storage, reductions and receipt reconciliation.
- [June acceptance](m1-june-ingestion-acceptance.md): 30 dates, reused June 30, separate approved June budget, timings and preservation of previous publications.
- [Ingestion usage](m1-offline-ingestion.md) and [monthly commands](m1-july-development-ingestion.md): existing implementation and safe reuse.

Raw payloads, schemas, source/landing files, visitor IDs, GCLIDs, credentials, personal project settings, private execution results/logs and all transfer ledgers stay outside the public Git repository. Public deliverables contain original code, artificial tests, metric contracts and aggregate acceptance findings only. The publication review and proposed commit split are recorded [separately](m1-publication-review.md). No ingestion logic or data was changed, no tests/queries were rerun, and no files were staged or committed/pushed during this finalization.
