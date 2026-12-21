# Read-only GA360 profiling

Run from the repository root:

```sh
scripts/profile_google_merchandise.sh              # dry runs only
scripts/profile_google_merchandise.sh --execute    # dry run + bounded execution
scripts/profile_google_merchandise.sh --execute --only '17_*'
```

Uses the existing bq project/configuration and US location. Requires bq and Python 3; no Python dependencies. SQL is SELECT-only. The runner verifies BigQuery's dry-run statement type before execution, disables cache, sets a maximum billed-byte cap, and conservatively accounts for the greater of estimated/processed/billed bytes against 50 GiB. Maximum per query is 10 GiB. Execution stops before exceeding either limit. Query output is aggregate only; the mismatch query emits dates/hit details but no visitor, transaction IDs or GCLIDs.

Results and a cumulative ledger live in `reports/google-merchandise-profile-results/`. Do not delete the ledger during a task. Completed identical query hashes are skipped; edited queries consume additional budget. Failed/unresolved jobs retain the reserved billed cap and require inspection before resuming; never reduce that reservation without checking job statistics. Run only one profiler process at a time. Metadata uses the source dataset; query jobs and temporary anonymous results use the existing configured project. No persistent destination tables are specified.

Queries 05–20 independently test the provisional action=6 + non-NULL transaction revenue rule; downstream metrics remain conditional on that rule. Monday weeks 2016-08-01 through 2017-07-30 give 52 complete weeks; the remaining two days are excluded only for complete-week analyses. Journey windows are inclusive, 30 days before the purchase timestamp through the purchase timestamp, using observed session starts. Identifiers are joined inside BigQuery and never returned.

## Durable profiler behavior (final robustness pass)

The profiler now uses a nonblocking exclusive `budget.lock` for the whole run,
including metadata calls, execution, recovery and local writes. Ledger/results use
fsync + atomic replacement. Never delete the lock or ledger to bypass another run.
Each new job records an explicit project resolved from `--project` or the existing
gcloud configuration, and every bq command pins that project. No project is created.

Job completion (`state=DONE`, `job_validated=true`) is recorded separately from
`result_state=PERSISTED`. Reservations survive failed/uncertain submissions or
unvalidated job metadata. Only successful DONE SELECT jobs with matching
project/location/job/SQL and complete nonnegative billing statistics release the
reservation in favor of actual accounting. Completed jobs whose result writes fail
retain completed billing evidence and require recovery, never a new paid query.

Authoritative results are immutable by query hash and job ID under `history/`.
Their checksum is verified before skipping execution. Convenience flat JSON files
are not used as proof. Legacy flat evidence is retained under
`legacy-before-robustness/`; old ledger entries remain unchanged and require explicit
recovery before they can qualify for checksum-based skipping. Corrupt historical
result bytes are preserved under `quarantine/` when recovered.

```sh
# No query submission: read existing job metadata and anonymous result table only.
scripts/profile_google_merchandise.sh --execute --recover-results --only '03_*' --project EXISTING_PROJECT
# Offline tests; bq and gcloud subprocess responses are mocked.
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Recovery uses `bq show` and `bq head` (not a query job), checks row counts and rejects
partial extracts. If anonymous results have expired, recovery fails with historical
costs preserved; it never resubmits SQL. An unmatched `--only` filter is an error.
Changing SQL creates a new hash/job/result, consumes additional budget and retains
the old evidence. Preserve the ledger across all hardening passes: the budget is
cumulative, not per invocation. Missing/unparseable ledgers and missing/inconsistent
billing statistics must be resolved rather than reset.
