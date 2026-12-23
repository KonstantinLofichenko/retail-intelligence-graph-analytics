# M1.3b–M1.4a publication review and proposed commits

Review date: 2026-12-22. **Proposal only: nothing staged, committed or pushed.** The working tree includes earlier uncommitted M1.3b readiness and M1.4a ingestion changes. This finalization changes documentation only; ingestion logic and completed tests were not modified/repeated. No data download or validation query was run. The [final acceptance](m1-bronze-ingestion-acceptance.md) records the owner's independent SQL results and June–July Silver decision.

## Publication boundary review

- Reviewed tracked diff, untracked public files, existing ignore rules and the empty index.
- Git's tracked/public-untracked file inventory contains no private directory, source dataset/export, compressed landing artifact, credential file or transfer ledger.
- Explicit `git check-ignore` checks pass for pilot/June/July ledgers, publication JSON, private monthly execution results, Google token file, local ClickHouse client XML and the M0 evidence ledger.
- Targeted private-key/Google credential-pattern checks of pending public files found no matches. Pending test fixtures are artificial; actual source payloads and private schemas/manifests remain excluded.
- Existing `/private/`, `/data/`, `/exports/`, `/extracts/`, `/logs/` and M0 evidence ignore rules require no change. Ignore rules are not a substitute for reviewing each future explicit staging list; never use `git add .`.
- Only reviewed aggregates, original implementation and artificial tests are proposed for publication. Preserve all existing data, credentials, historical execution evidence and ledgers locally. No ledger content is staged.
- Whitespace checks pass. Previously completed test results remain linked in the acceptance reports; no completed test was rerun for this review.

## Proposed dependency-ordered split

Shared files require selected hunks or milestone-specific snapshots. Do not assign their full current contents to an earlier commit: final scope/acceptance statements and links to later documents belong only after those documents exist. The final approved commit must reproduce the complete current implementation/documentation without discarding earlier work.

### 1. `feat(m1.3b): validate live ingestion adapters and publication recovery`

Publish the readiness and successful four-day pilot baseline:

- `ingestion/cli.py`: only REST response bounds, schema compatibility, fail-closed journal/recovery, publication acknowledgement and local HTTP readiness changes. Monthly scopes, adaptive reductions and later logging/default/resume changes wait for commit 2.
- `tests/test_ingestion.py`: mocked sink contract additions.
- `tests/test_ingestion_integration.py`: dedicated test-database routing for schema checks.
- `tests/test_readiness.py`, `tests/test_readiness_integration.py`.
- `docs/m1-live-pilot-readiness.md`, `docs/m1-live-pilot-acceptance.md`: pilot milestone snapshots without later roll-up links or monthly completion claims.
- Selected readiness/pilot hunks in `docs/m1-offline-ingestion.md`, `docs/m1-offline-ingestion-acceptance.md`, `docs/m1-architecture-and-ingestion-design.md`, `README.md`, `PROJECT_CONTEXT.md`.

This commit depends on existing M1.3a and describes only readiness/pilot behavior implemented in its own snapshot.

### 2. `feat(m1.4a): add adaptive monthly ingestion and execution logging`

Publish the remaining tested ingestion functionality, depending on commit 1:

- Remaining `ingestion/cli.py` hunks: 500-row default; cap-only adaptive ladder; persisted initial/current page sizes; completed-day reuse; explicit June/July scopes and separate fixed budgets; standard-library stderr logging.
- `tests/test_adaptive_pagination.py`: existing artificial-response regressions, including smaller-attempt resume, ladder/override, logging and monthly accounting/reuse protection.
- `docs/m1-july-development-ingestion.md`: implementation/usage snapshot; omit final acceptance references until commit 3.
- Remaining implementation/usage hunks in `docs/m1-offline-ingestion.md`, `README.md` and `PROJECT_CONTEXT.md`.

Do not include raw receipt files, private run helpers/logs/results, ledger JSON or credentials. No infrastructure change is required.

### 3. `docs(m1.4a): accept Bronze validation and scope initial Silver development`

Publish the final aggregate evidence and confirmed analytical boundary, depending on commit 2:

- `docs/m1-bronze-ingestion-acceptance.md`.
- `docs/m1-july-ingestion-acceptance.md`, `docs/m1-june-ingestion-acceptance.md`.
- `docs/m1-publication-review.md` (this review).
- Final state of `README.md`, `PROJECT_CONTEXT.md`, `docs/m1-architecture-and-ingestion-design.md`.
- Final scope/acceptance cross-links and historical-status clarification in `docs/m1-live-pilot-acceptance.md`, `docs/m1-live-pilot-readiness.md`, `docs/m1-july-development-ingestion.md`, `docs/m1-offline-ingestion.md`, `docs/m1-offline-ingestion-acceptance.md`.

This commit records 63 dates / 140,761 active sessions, retains every Bronze record and restricts initial Silver to June–July 2017 (135,390 sessions). It makes no claim that Silver models already exist or that full backfill is authorized.

## Approval gate

Owner approval is required before preparing the index or creating these commits. After approval, use explicit paths/hunks, review each staged diff for scope/dependencies and publication boundaries, then preserve the complete final working tree. Do not push without separate authorization.
