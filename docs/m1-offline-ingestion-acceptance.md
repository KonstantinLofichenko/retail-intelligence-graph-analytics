# M1.3a — Offline Ingestion Pipeline: final acceptance

**Current status (2026-12-22):** the separately authorized [M1.3b live pilot is accepted](m1-live-pilot-acceptance.md). [July development preparation](m1-july-development-ingestion.md) supersedes historical page-size defaults, the pilot-only date restriction and the no-automatic-retry statement below: only response-cap events now trigger bounded adaptive reduction. This document otherwise retains the historical M1.3a acceptance baseline; its then-open live gates are not current blockers.


**Later readiness review:** [Single-user pilot readiness](m1-live-pilot-readiness.md) resolves the REST/HTTP and journal-loss gates and explicitly defers separate reader-role hardening for the single-user pilot. This document retains the earlier M1.3a acceptance baseline; it is not the latest list of mandatory pilot blockers.


Review date: 2026-12-21. **Disposition: completed and accepted for the defined offline scope.** This does not approve a live extraction or certify a production ingestion service. No BigQuery access, Google credentials, live source data transfer, commit or push occurred during finalization.

## Reviewed scope and architecture alignment

Reviewed the working implementation, mocked tests, opt-in integration, CLI usage documentation, [project context](../PROJECT_CONTEXT.md), [README](../README.md), [M1.1 design](m1-architecture-and-ingestion-design.md), [M0 source decision](../reports/m0-source-selection.md) and accepted metric contracts. The existing uncommitted M1.1/M1.2 work is retained; this finalization does not stage or commit that broader working tree.

| Acceptance area | Implemented evidence / result |
|---|---|
| Complete session source | Single `bronze.ga_sessions_raw` design; complete logical payload plus wire row, source/schema fingerprints, attempt/row/page identity, hash and load timestamp. No early purchase filtering or Silver child-table ingestion |
| Pagination and resume | Explicit daily pilot allowlist, token chain, atomic private checkpoints, source stability checks, orphan-response reuse and exclusive locks |
| Pilot-wide budget | One private ledger across four dates, attempts, retries and metadata/data bodies; 2 GiB default; uncertain transfers reserve remaining capacity and block new requests |
| Raw evidence | Deterministic gzip JSON envelopes with original response bytes encoded in base64 and checked by SHA-256; compressed artifacts and schemas are private and ignored |
| Idempotent Bronze loading | Existing rows inspected before inserts; expected, stored and server-recomputed payload hashes compared; exact attempt row count required; uncertain insert acknowledgement verified on resume |
| Active-attempt publication | Atomic ClickHouse `ga_sessions_active` view replacement only after validation; private pending/committed mapping journal; failed replacement load leaves prior attempt visible |
| Source semantics | Pseudonymous visitors, nested arrays, empty arrays, missing/NULL fields and large integer strings preserved. Ingestion integrity does not claim financial reconciliation or real-person identity |
| No live source operation | Only artificial fixtures and temporary test databases used. Business Bronze was not loaded. No Airflow/dbt/graph/BI installation added |

Private-use/redistribution conditions, M0 financial limitations and the single-writer/immutable-published-row assumptions remain in force. Silver/Gold metrics, cross-day atomic snapshots and business-quality publication are not delivered by this submilestone.

## Verification performed

```sh
RETAIL_CLICKHOUSE_INTEGRATION=0 PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests -v
RETAIL_CLICKHOUSE_INTEGRATION=1 PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests -p test_ingestion_integration.py -v
bash -n scripts/clickhouse.sh scripts/profile_google_merchandise.sh
git diff --check
```

- Complete default discovery: **35 tests, 34 passed, one intentional integration skip**.
- Explicit local integration: **one test passed** against the existing ClickHouse service.
- Shell syntax and whitespace checks passed.
- CLI-invalid-input messages in test output are expected negative-test evidence, not test failures.

Mocked coverage includes interrupted pagination, orphan checkpoint recovery, source changes, corrupt artifacts, shared cross-date/cross-attempt budget exhaustion, budget deletion protection, gzip byte-exact recovery, source-field fidelity, conflicting rows, lost insert acknowledgement, stored-payload tampering, publication-journal recovery and exclusive locks.

The local integration creates a unique disposable database; it verifies artificial nested/large-integer data, repeat loading, recomputed-hash tampering rejection, prior active-attempt visibility after failure and valid replacement publication. Cleanup drops that database. It reuses the already mounted local client config without reading or printing credentials. The sink's query transport is overridden to invoke the native client inside the container: **the HTTP adapter and BigQuery REST adapter have not been independently integration-certified**. No real source values or execution identifiers appear in this report.

## Publication and Git review

The public candidate set is code, SQL, documentation and tests. `.gitignore` excludes `private/`, `data/`, raw/extract directories, Google profiling results/history/ledger, local configuration and credential files. Explicit ignore checks cover ClickHouse credentials and the ingestion budget, publication journal and compressed page paths. No restricted file is tracked or staged; the staging index is empty. Private artifacts are retained locally, not deleted or committed.

A scoped content scan checks nonignored text files for credential signatures and known private project/job identifiers without printing those values. This is a practical publication check, not a proof against every possible secret format. M0's 31-job cumulative ledger and original historical prefix are preserved. No new query accounting is created by these offline/artificial tests.

`git diff` and `git status` were reviewed. M1.1/M1.2 documentation, Compose/configuration and helper/test files remain pending review alongside M1.3a. Untracked files are not visible in ordinary `git diff --stat`; their code and docs were read explicitly. No staging, commit or push was performed.

## M1.3b blockers and remaining limitations

Treat M1.3b as a separately authorized controlled four-day source pilot, not automatic permission for full-source extraction. The following gates must be resolved before a live run:

| Priority | Gate / limitation | Required disposition |
|---|---|---|
| Blocker | No live authorization, approved private-use decision or monetary transfer ceiling | Confirm terms, selected route, four dates, source access, local retention and spending limits. Redistribution rights remain unresolved; private processing approval must not be presented as publication clearance |
| Blocker | BigQuery REST and ClickHouse HTTP adapter interoperability not integration-certified | Review real API schema contracts and HTTP adapter behavior with sanitized/artificial fixtures first; plan explicit approved pilot validation rather than assuming native-client integration proves HTTP transport |
| Blocker | Missing publication journal can silently lose the multi-day active mapping | Current `load()` starts an empty mapping when `publication.json` is absent, even if a server view exists. Before a live multi-day pilot, add fail-closed missing/corrupt-journal handling with explicit server-state reconciliation/restore tests. Keep journal/view backups; do not casually delete the file |
| Blocker | No enforced least-privilege reader boundary or immutable published rows | Establish local writer/read-only permissions and require consumers to use the active view. External modifications after validation are not detected by every read; raw-table admin access is outside the guarantee |
| Preflight | Existing-table DDL compatibility and peak memory not validated | Check actual columns/types before loading, add a per-response memory ceiling distinct from the total pilot budget and exercise a realistically sized artificial response. CREATE IF NOT EXISTS is not a migration mechanism |
| Preflight | Response-body budget is not total network/cloud billing | Keep the shared ledger; define handling of headers/TLS, retries and uncertain reservations. No automatic budget reset, increase or assumption that failed calls cost zero |
| Limitation | Metadata checks are not a frozen cross-table snapshot | Require stable before/after fingerprints, retain immutable landing evidence; stop and review changes/expired tokens rather than silently restarting |
| Limitation | Integrity presently verifies logical payload, not every stored provenance/wire column | Source page checksums protect landing evidence; decide which stored metadata/wire hashes need additional independent validation before relying on them for audit |
| Deferred | Distributed writers, replication, full Silver reconciliation, retention/backups | Not implied by cooperating single-host idempotency or successful offline acceptance; scope separately |

These are **M1.3b entry gates**, not claims that M1.3a has already executed or certified a real pilot. M1.3a acceptance records what passed and makes these boundaries explicit. No hidden live-run acceptance is granted.

## Reviewed deliverables and proposed commit

- `ingestion/__init__.py`, `ingestion/cli.py`
- `tests/test_ingestion.py`, `tests/test_ingestion_integration.py`
- `docs/m1-offline-ingestion.md`, this acceptance report and architecture status alignment
- README/project-context status and scope updates

Proposed scoped commit message (not executed):

```text
feat(m1.3a): add offline ingestion with shared budget and validated publication
```

Review whether to commit pending M1.1/M1.2 infrastructure separately before assembling the final index. No broad `git add .` is recommended because private evidence must stay outside the commit and the working tree spans multiple submilestones.
