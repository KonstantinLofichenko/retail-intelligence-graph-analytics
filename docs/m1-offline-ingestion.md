# M1.3a — Offline-first session extraction and Bronze loading

**Current status (2026-12-22):** the separately authorized [M1.3b live pilot is accepted](m1-live-pilot-acceptance.md). [July development preparation](m1-july-development-ingestion.md) supersedes historical page-size defaults, the pilot-only date restriction and the no-automatic-retry statement below: only response-cap events now trigger bounded adaptive reduction. This document otherwise retains the historical M1.3a acceptance baseline; its then-open live gates are not current blockers.


**Later readiness review:** [Single-user pilot readiness](m1-live-pilot-readiness.md) resolves the REST/HTTP and journal-loss gates and explicitly defers separate reader-role hardening for the single-user pilot. This document retains the earlier M1.3a acceptance baseline; it is not the latest list of mandatory pilot blockers.


**Milestone M1.3a completed within offline scope.** Implementation is mock-tested plus local artificial-data integration tested. See the [final acceptance report](m1-offline-ingestion-acceptance.md) for verified evidence and M1.3b blockers. No BigQuery access, Google credentials or live source transfers were used. The integration test uses the existing mounted local ClickHouse client config without reading/exposing its credentials and removes its isolated temporary test database. Live pilot execution requires separate approval. No commit was made. Existing M0 ledger and private artifacts remain unchanged.

## Files and interfaces

`ingestion/cli.py` provides a standard-library CLI with `extract` and `load` commands and injectable `metadata/page` source and `ensure/existing/insert/total/publish` sink interfaces. `tests/test_ingestion.py` supplies in-memory mocks; it does not require Google SDKs, Docker or credentials. Existing infrastructure is not changed.

```sh
python3 -m ingestion.cli --help
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
# Offline replay only, once a private API-format fixture directory exists:
python3 -m ingestion.cli extract \
  --attempt aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa \
  --table ga_sessions_20170630 \
  --fixture-dir /private/tmp/ga360-fixture
```

Fixture format: `metadata.json` contains the exact source `id`, `etag`, `lastModifiedTime`, `numRows`, and complete BigQuery `schema.fields`; `page-0.json` contains the initial REST tabledata response (`totalRows`, `rows` with BigQuery `f/v` cells and optional `pageToken`). Subsequent fixture filenames use numeric page tokens, e.g. `page-1.json`. Fixtures with artificial unit-test values are generated inside temporary test directories, not extracted or committed source data.

Each attempt is 32 lowercase hexadecimal characters, supplied explicitly and reused for resume. One exact daily table is allowed, never a wildcard. Private artifacts remain under `private/ingestion/<attempt>/`. Current defaults are **500 rows** and a **64 MiB response cap**, with adaptive reductions through 250, 100, 50, 25, 10, 5 and 1 only when a page body reaches the cap. The committed token/pages are retained; initial and current page sizes are separate manifest fields. Metadata limits, budget boundaries and unrelated errors never trigger automatic retries. See [current adaptive semantics and July commands](m1-july-development-ingestion.md).

The default pilot scope retains its four dates and original shared **2 GiB** ledger at `private/ingestion/transfer-budget.json`. The optional `--budget-scope june2017` permits June 1–30 with its separate `private/ingestion/budget-june2017/transfer-budget.json` and receipts; `--budget-scope july2017` permits July 1–31 and uses a separate `private/ingestion/budget-july2017/transfer-budget.json` plus receipts, sharing the existing publication journal and attempt files. Each monthly 16 GiB limit requires separate explicit authorization; monthly support does not authorize additional transfers or claim final acceptance. Completed validated days are reused without source rereads, including pilot July 1; new monthly attempts cannot switch scope. The root lock serializes accounting and attempt operations. Neither saved budget may change on resume or be deleted to reset consumption. Headers/TLS and monetary billing are outside the measured response-body ceiling. Fixture sources obey the same byte bounds.

A durable reservation precedes every request and conservatively occupies all remaining bytes until resolved. Compressed transfer receipts include metadata and data bodies. A receipt durable before budget update is checked and charged on resume. A crash/timeout without a complete receipt leaves an uncertain reservation; no new request is allowed until explicit private review reconciles it. Never clear a real reservation on assumption of zero bytes. Unit tests clear only a mocked pre-transfer failure. A new attempt or another day does not reset consumed bytes. Successful responses rejected for parsing/count issues still consume budget.

Future live adapters are present but fail closed without `--allow-network` plus a private token file for extraction or a private ClickHouse client XML for loading. Token contents are read only at actual request time. No ADC discovery, GCP SDK initialization, API enabling, credential generation or shell token acquisition occurs on import, help, fixture replay or tests. Do not execute live forms during M1.3a. The REST adapter reads the public source table via tabledata pagination; it submits no SELECT/query job. BigQuery permissions, private-use terms, route cost/quotas, transfer ceilings and token provisioning remain pilot approval gates. The M0 query budget must not be reset or used to imply REST transfer is free.

After separate approval, adapter options are `extract --allow-network --token-file <private-file>` or `load --allow-network --client-config <private-client.xml>`, with the same `--attempt`. No secrets belong in arguments themselves. The ClickHouse destination is fixed by the CLI to the dedicated local HTTP endpoint; the adapter additionally permits service DNS `http://clickhouse:8123`. No alternate project/server discovery occurs.

## Private evidence and source fidelity

- `metadata.json` and `schema.json` preserve source metadata/schema, including nested fields and modes. The source fingerprint covers id, etag, lastModifiedTime, row count and schema; comparison occurs before resumed reads and after landing.
- `page-NNNNNN.json.gz` is a deterministic gzip-compressed immutable JSON response envelope (`gzip.compress(..., mtime=0)`): request token, SHA-256 and base64 of the original response bytes. It retains complete raw response content without lossy typed conversion. Nothing is flattened or filtered to purchases during landing. Decompress with `gzip.decompress`, parse JSON, base64-decode `response`, then verify its `sha256` to recover **the exact original response bytes**, including whitespace and integer strings. The manifest also hashes compressed file bytes. `transfer-<request-id>.json.gz` receipts at pilot root use the same response/base64/SHA-256 encoding; neither receipts nor page bodies are published. Compression is lossless storage optimization and never reduces charged transfer-body bytes.
- `manifest.json` binds table, schema/source fingerprints, attempt, page specification, request-token chain, per-file hashes, total records/bytes and extraction/completion timestamps. `load-checkpoint.json` records verified row coverage and load state.
- Logical session payloads decode RECORD/REPEATED recursively. INT64 and monetary wire strings, leading-zero identifiers, custom fields, empty arrays, array ordering, explicit NULL and missing cells are retained. The complete wire row and complete raw page remain authoritative alongside the decoded logical payload. Unexpected float wire values fail rather than silently round. Older absent fields are not imputed from July's schema.

All artifacts are private (new files 0600, attempt directory 0700), including tokens and row-level values in raw responses. Errors print only safe exception types, not response bodies, headers, credential-bearing URLs or source rows. Do not publish manifests or successful task stdout containing row-level data. A corrupt file is preserved and blocks progress; the CLI never automatically replaces it with a new cloud extraction.

## Resume and crash semantics

A per-attempt nonblocking exclusive file lock covers both extraction and loading. Atomic fsync/rename writes protect response envelopes, manifests and checkpoints. Landing transitions are EXTRACTING → LANDING_COMPLETE → COMPLETE. All pages must finish, row counts must match source metadata and metadata must remain stable before COMPLETE. A completed attempt validates local artifacts and returns without any source reread.

A response durable before a failed checkpoint is adopted on resume after checking token/checksum; it is not downloaded twice. A failed request retains its reservation; after explicit accounting review, it can resume at the last durable token. Expired tokens, source changes, repeated tokens, partial counts or corrupt artifacts stop the attempt; restart-as-new must be a deliberate separately approved decision. Metadata stability does not establish a cross-table snapshot or immutable source release. Only the bounded page-size reduction described above is automatic; all other errors stop for deliberate review. No unlimited backoff loop is implemented.

## Bronze contract and idempotency boundary

The loader uses one future `bronze.ga_sessions_raw` MergeTree table, monthly source-date partitions. It stores source table/date/fingerprint, schema hash, attempt ID, zero-based global row number, page/row offsets, complete decoded session JSON, original wire row JSON, payload hash and UTC loaded timestamp. No Silver/Gold projection or purchase reconstruction is created. Publication uses the atomic reader view described below. The loader DDL was exercised only in a disposable local integration database, not in the business Bronze database. It assumes the empty `bronze` database from M1.2 exists. Existing table schema compatibility needs review before live loading; CREATE IF NOT EXISTS is not a migration mechanism.

Attempt + row number identifies a source occurrence. Repeated business keys or identical payloads at different offsets are preserved. For each page the loader reads existing row hashes/counts **and recalculates lower(hex(SHA256(payload))) inside ClickHouse**, inserts only absent rows, then rechecks all row hashes/counts before marking progress; an attempt-wide final row count must also match landing coverage. A lost acknowledgement after a successful insert leaves the checkpoint behind; resume inspects server state and avoids re-inserting accepted rows. Stored hash, recomputed hash and expected landing hash must agree. Payload tampering with an unchanged stored hash therefore fails. Conflicting hashes or duplicates stop without deletion. Checkpoints never override ClickHouse evidence, even on a previously completed load; all pages are reverified on repeat calls.

This guarantees idempotency for **cooperating single-host CLI writers sharing the same attempt lock and retained landing artifacts**. It does not claim distributed exactly-once inserts or a uniqueness constraint in MergeTree. External writers, the same attempt ID loaded from an independent filesystem, async inserts, replication, or source reordering across independent extraction attempts are outside the current guarantee. Business readers must use `bronze.ga_sessions_active`, never unfiltered raw rows. After all page hash checks and the exact attempt row count pass, the loader publishes at most one attempt per source table with atomic `CREATE OR REPLACE VIEW`. All previously published days remain in its predicate. Failed loads never replace that day’s active attempt. Old raw attempts remain for audit.

`publication.json` at pilot root records the committed mapping and durable pending replacement before view DDL. If DDL acknowledgement is lost, the next load replays that validated pending mapping idempotently before moving on. Readers treat the ClickHouse view as authoritative and see the old or the complete validated mapping, never a partial file-to-server transaction. Local JSON may temporarily lag the server until recovery. This is not distributed publication or a full analytical quality certification. Published raw data must remain immutable; mutation by external writers after validation is outside the guarantee. Read-only roles must be added before real readers are granted access. Unknown insert outcomes require inspection/reverification, never a blind whole-attempt append or destructive database reset.

## Verification and remaining decisions

Mocked tests cover pagination, NULL/absent/schema-added fields, integer precision, resume/orphan adoption, shared cross-date/cross-attempt budget exhaustion, budget deletion protection, gzip byte-exact recovery, corrupted payloads with unchanged hashes, lost insert acknowledgement and publication-journal recovery. The standard suite has **35 tests: 34 pass and the opt-in integration test is skipped**.

Run the artificial-data integration explicitly (existing local ClickHouse must be healthy):

```sh
RETAIL_CLICKHOUSE_INTEGRATION=1 PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests -p test_ingestion_integration.py -v
```

The integration test passes against the local digest-pinned ClickHouse: it checks nested/large-integer round trips, repeat loading, recomputed-hash tampering rejection, old-attempt visibility after failure and valid replacement publication. It uses a unique disposable database, not business Bronze; cleanup removes that test database. No source data or Google credentials are used. Standard discovery never starts integration automatically.

Remaining risks: live REST interoperability, terms and pilot approval remain open; the budget covers response-body bytes rather than total network/cost; uncertain transfers require explicit accounting review; metadata stability is not a frozen source snapshot. Publication and idempotency assume one cooperating local writer domain and immutable published rows. Read-only roles, existing-schema compatibility, row-level metadata/wire hashing beyond the logical payload, retention/backups and full Silver reconciliation remain future review items. No proprietary Tie code or models are used. No commits or live source extraction occurred.
