# M1.1 — Architecture and ingestion design

Design date: 2026-12-21. **Status: M1.4a Bronze finalized with 63 source dates / 140,761 active sessions. All Bronze is retained; initial Silver scope is June–July 2017 (135,390 sessions). No full backfill authorized.** Inputs: [project context](../PROJECT_CONTEXT.md), [README](../README.md), [accepted M0 source decision](../reports/m0-source-selection.md) and [final assessment](../reports/google-merchandise-m0-assessment.md). Decisions below are recommendations unless already accepted at M0. No proprietary Tie code or models are used.

## 1. Design boundaries and decisions

Use the selected `bigquery-public-data.google_analytics_sample.ga_sessions_*` legacy UA dataset, 2016-08-01–2017-08-01. Preserve source sessions and nested payloads before making analytical projections. ClickHouse is the analytical store; dbt owns Silver/Gold transformations; Python owns extraction, serialization and load verification; Airflow schedules the same idempotent commands after a manual pilot succeeds. PostgreSQL is only Airflow metadata, not a second analytical warehouse. No Kafka, Redis, Celery, MinIO or persistent GCP staging is justified for this volume.

M0 is the semantic contract: visitor is pseudonymous; session key is `(fullVisitorId, visitId, date)`; hit key adds hitNumber. Purchase events require action type `6` and non-NULL transactionRevenue. Transaction IDs are not unique order keys. Preserve NULLs and integer monetary micros; calculate with NUMERIC/Decimal, never FLOAT64. Do not repair the 42 missing reconstructed transactions, 350 session revenue mismatches or product/transaction differences with invented records or balancing adjustments.

Private analytical processing and publication are distinct. [Google Terms](https://policies.google.com/terms), [Marketplace terms](https://cloud.google.com/terms/marketplace/launcher) and listing/service conditions remain relevant; unresolved redistribution rights are not cleared by this design. Future extraction needs explicit approval and confirmation of applicable private-use conditions. Source rows, pseudonymous identifiers, GCLIDs, manifests, project IDs, job metadata and credentials remain outside version control. Preserve the ignored M0 evidence and cumulative ledger. No source data, GCP metadata requests or data transfers were performed during M1.1; documentation/package/registry metadata research is not source extraction.

## 2. Verified local environment

Read-only checks used `uname -m`, `sw_vers`, `python3 --version`, `sysctl`, `df`, `lsof`, Docker version/info/ps/network/system-df and narrowly selected port bindings. Sandbox restrictions initially blocked Docker/sysctl; permitted read-only checks then succeeded. No containers were started, stopped or changed, and no networks were created. Do not publish complete Docker/config dumps or personal local paths.

| Item | Observed result | Design implication |
|---|---|---|
| OS / CPU | macOS 27.3, ARM64; 18 logical CPUs | Use native `linux/arm64`; no amd64 emulation assumption |
| Host RAM | 137,438,953,472 bytes = 128 GiB | Host capacity is ample; Docker allocation is the actual container ceiling |
| Default host Python | 3.9.6 | Keep M0 stdlib tests working; do not install modern Airflow/dbt into system Python |
| Docker Engine/client | 29.9.3, engine aarch64; Compose v5.7.1 | Verify Compose behavior/limits during M1.2; no install performed here |
| Docker resources | 18 CPUs; 33,596,157,952 bytes (~31.3 GiB) reported by engine; Desktop setting 32,768 MiB | Start with bounded memory/concurrency; no allocation change needed |
| Desktop disk setting | 524,288 MiB (512 GiB maximum virtual disk) | Capacity setting is not measured remaining VM filesystem space |
| Host data volume | ~1.8 TiB total; ~1.4 TiB available | Enough for pilot and bounded full snapshot; compression remains unmeasured |
| Existing Docker usage | 53 images (~51.38 GB), 35 stopped containers (~3.77 GB), 47 volumes (~97.8 GB), build cache (~24.01 GB) | No cleanup authorized; usage categories do not equal exact physical VM occupancy/free space |
| Runtime/network state | Zero running containers; several existing project networks; requested network absent | Existing projects may restart; isolation must cover stopped configurations too |

Host listeners include AirPlay on 5000/7000 and application ephemeral ports. Existing container host bindings, including stopped containers, include 3000, 7474, 7687, 8000, 8080–8083, 8088, 8090, 8123, 8181, 9000–9003, 9009, 9092, 13000, 15432, 18123, 19000 and 65149. Avoid these; a stopped container's binding is a potential future conflict even when no socket currently listens. Remaining VM free space, sustained I/O throughput and peak memory were not benchmarked. Recheck resources and all proposed ports immediately before M1.2; snapshots are not reservations.

### Estimated resource envelope (not measured load-test results)

| Component | Initial cap / concurrency proposal |
|---|---|
| ClickHouse | 4 CPUs, 8 GiB container limit; query memory <=4 GiB; max_threads 4 |
| Python extraction/load or dbt runner | One job initially, 2 CPUs, 3 GiB; stream batches, no full-source DataFrame |
| Airflow processes combined | ~4 CPUs / 6 GiB total; LocalExecutor parallelism 2, extraction pool 1 |
| Airflow PostgreSQL | 1 CPU / 1 GiB |
| Optional later BI/graph | Reserve 6–8 GiB; not part of M1 pilot startup |

Core configured envelope is ~18 GiB plus Docker/OS and merge overhead, leaving headroom within the current VM allocation. Start ClickHouse and a one-shot runner first, then add Airflow profile. Do not run dbt, extraction, large merges and graph projections concurrently by default. Allow 10 GiB working disk for the pilot, initially reserve 50–100 GiB for full raw/compressed artifacts, Bronze duplication, temporary staging, parts/merges and backups; these are conservative planning allowances, not extrapolated measured export sizes. M0 logical source size is 5,766,802,686 bytes (~5.37 GiB), not a prediction of JSON or ClickHouse storage. Stop ingestion below a proposed 20 GiB VM-free-space floor and size the real reserve from pilot measurements.

## 3. Version and ARM64 compatibility proposal

The following exact tags were inspected remotely with `docker buildx imagetools inspect` (manifests only; no image pulls/builds/runs). Each index advertises Linux ARM64. These are **reproducible evaluation baselines**, not a claim that they are the latest patches, vulnerability-free or integration-tested together. Before implementation, review upstream patch/support/security status and either approve these pins or record replacement exact tags/digests. Never silently float `latest`, minor tags or transitive Python dependencies.

| Role | Candidate exact image | Multi-platform index digest |
|---|---|---|
| Analytical store (M1.2 current patch) | `clickhouse/clickhouse-server:26.3.81.11` | `sha256:3ac485974445bce0c173af84e4b32b8b5d86ba8c7f20daa0ded1ecd44184b8d8` |
| Orchestrator | `apache/airflow:3.1.5-python3.12` | `sha256:129e6538bbf7e786dce6a8475422aef8c51914cff2011fb8ea3db5433142fa76` |
| Custom Python/dbt base | `python:3.12.12-slim-bookworm` | `sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c` |
| Airflow metadata only | `postgres:17.7-bookworm` | `sha256:86e0b703649d7a792bd9243ee28afc9d8f7c6b2b5638077c9d6882d4d472bbfd` |

Use tag + index digest + explicit ARM64 platform; record resolved platform digest in the private environment manifest. ARM64 child digests observed: ClickHouse `015a0fb4cf4b2a693af5b8a1b5593faaee19be85f86e5a0f47e0198b67e85b4a`; Airflow `7b706d3354e9a19cc2fdda234259d303816caa87428d18cd2c4ea7d9ea9e7d3d`; Python `228390eced221ad2986a3dd77e10b1accca6ba8ceb36f1572de1b346a337cc1a`; PostgreSQL `7f64658eac6a7cbdad5ee9d52799b8fe137e2dd60e76368401924ab670495073` (each with `sha256:` prefix). Registry attestations with unknown platform are not ARM variants.

Propose dbt Core **1.10.23** + **dbt-clickhouse 1.10.4**, in a separate Python 3.12 image. Public PyPI metadata confirms adapter Python >=3.10, dbt-core >=1.9,<2; core requires Python >=3.9. Shared constraints have nonempty intersections: dbt-adapters >=1.22.10,<1.25.0; dbt-common >=1.36,<2 excluding core's prohibited 1.36.* and 1.37.0–1.37.2. This is a declared-bound check, **not a resolved lockfile**. Native clickhouse-driver, dbt-extractor and other binary wheels must resolve/install on ARM64. See [adapter metadata](https://pypi.org/pypi/dbt-clickhouse/1.10.4/json), [core metadata](https://pypi.org/pypi/dbt-core/1.10.23/json) and [ClickHouse dbt integration](https://clickhouse.com/docs/integrations/dbt).

Airflow 3.1.5 documents Python 3.10–3.13 and PostgreSQL 13–17 support; the candidate Python 3.12 and PostgreSQL 17 pairing fits that matrix. Use official Airflow constraints matching its exact version/Python minor when adding providers; pin Airflow itself during pip installs to prevent resolver upgrades. Keep dbt/extractor dependencies isolated from Airflow's environment. Proposed deployment: API server/UI, scheduler with LocalExecutor, DAG processor and PostgreSQL; add triggerer only for deferrable work. Airflow is not just a single webserver container. See [versioned prerequisites](https://airflow.apache.org/docs/apache-airflow/3.1.5/installation/prerequisites.html) and [image guidance](https://airflow.apache.org/docs/docker-stack/build.html).

Manifest evidence can be repeated without pulling layers using `docker buildx imagetools inspect <exact-tag> --format '{{json .Manifest}}'`; inspect the platform entries rather than assuming a tag implies ARM64 support. Public package bounds came from version-specific PyPI JSON endpoints (not a local installed environment).

M1.1 installed no dependencies. M1.2 implements only digest-pinned ClickHouse; Python locks, dbt parse/debug/build, SQLFluff and Airflow DAG tests are deferred until those tools are separately authorized. A custom dbt image is preferable to assuming an upstream dbt image includes the ClickHouse adapter or native ARM dependencies.

## 4. Network, ports and service boundaries

**M1.2 implemented network:** Compose project `retail-intelligence`; dedicated user-defined bridge network with exact runtime name **`retail-intelligence-network`**. Every project service, including one-shot runners and later BI/graph services, attaches to it. It is created in M1.2 through this project's Compose lifecycle; it is not external, not the default bridge and not shared with Urban Mobility or other projects. Let Docker allocate a nonoverlapping subnet; do not hardcode a subnet without checking VPNs and existing networks. No host networking or Docker socket mounts.

| Service DNS name | Internal destination | Proposed host exposure |
|---|---|---|
| `clickhouse` | HTTP 8123; native 9000 | `127.0.0.1:28123 → 8123`; `127.0.0.1:29000 → 9000` (both required ports implemented in M1.2) |
| `airflow-api-server` | HTTP 8080 | `127.0.0.1:28080 → 8080` |
| `airflow-postgres` | PostgreSQL 5432 | None; do not reuse host 15432 |
| `ingestion`, `dbt` | One-shot clients | None |
| `airflow-scheduler`, `airflow-dag-processor`, optional `airflow-triggerer` | Internal Airflow services | None |
| Later `metabase`, `neo4j` | BI 3000; graph 7474/7687 | Reserve candidates 23000, 27474, 27687 for later review, not M1.2 startup |

The proposed host ports were absent from both observed listeners and existing container bindings. Inside containers use `http://clickhouse:8123`, `clickhouse:9000`, `airflow-postgres:5432` and `http://airflow-api-server:8080`; never localhost, published host ports or another project's DNS aliases. Later connections such as Metabase's ClickHouse endpoint use the same service DNS. DNS naming does not replace authentication.

Use project-specific named volumes (`retail-intelligence-*`) and database/users with scoped roles. ClickHouse data/metadata and PostgreSQL data use named Linux volumes; source artifacts use a private host bind mount read-only for loaders. Do not mount Docker internals or another project's data. No default anonymous/default-password accounts; secrets mounted privately, no credentials in image layers, Git or task logs. Bridge is not `internal: true` initially because an explicitly approved extractor may need outbound HTTPS; only that component receives GCP credentials. Offline warehouse/dbt services do not need GCP credentials. Recheck DNS, loopback binding, external exposure and network membership in M1.2.

## 5. BigQuery extraction alternatives

No extraction mechanism is executed or authorized by this design. All approaches must preserve nested RECORD/REPEATED values, string identifiers, field presence, NULLs, repeated order and monetary micros. Use one explicit daily source table per attempt; avoid wildcard schema inference across July's boundary.

| Approach | Benefits | Costs, limitations and reproducibility | Recommendation |
|---|---|---|---|
| Python REST `tabledata.list` / client `list_rows` on each source table | Direct local streaming, all columns/nesting; no SELECT or persistent cloud staging | Paginated row-oriented transport, no guaranteed stable row ordering or global snapshot; metadata before/after and schema-aware decode required. API quota/rate limits still apply | **Preferred pilot**: one source day at a time, bounded pages, raw schema + payload preservation |
| Dry-run SELECT per day, page query results via REST | Deterministic projection/serialization and optional ORDER BY; query job stats/caps; snapshot within job | Query processing charge; ordered full-row queries scan all selected fields; anonymous results expire. A row LIMIT is not a scan cap; do not flatten arrays for raw extraction | Fallback when pilot proves REST fidelity/snapshot behavior inadequate; private job recovery before resubmitting |
| Storage Read API (Arrow/Avro) | Nested typed streaming, snapshot read session, multiple streams | Read/transfer pricing, extra API/permissions and binary ARM dependencies; resume by stream offset within session, not arbitrary line index | Full-source alternative if pilot indicates REST throughput inadequate; require separate approval |
| Extract job → GCS Avro/Parquet/JSON → local | Convenient bulk snapshots and file-based transport | Requires approved bucket/permissions, lifecycle, location and egress management. Extract quota vs SQL EXPORT DATA query billing differ | Defer: no persistent cloud resources approved; no bucket creation in M1.2 by default |
| CLI `bq head`/console download/manual CSV | Fast inspection | Row limits, truncation/manual state, weak restartability; CSV cannot retain nested source | Not canonical ingestion; retain M0 profiler for aggregates, do not repurpose its 10,000-row cap as extractor |

REST page tokens and `totalRows` are documented in [tabledata.list](https://docs.cloud.google.com/bigquery/docs/reference/rest/v2/tabledata/list). Do not assume requesting N rows returns N rows; continue until no token, count received records and compare source row count. Prefer API raw structured responses + archived schema over lossy generic object serialization. Source metadata stability checks detect changes but cannot guarantee a cross-day atomic snapshot. If immutable publication is required, seek an authorized snapshot/export method rather than claiming reproducibility from table names alone.

[Storage Read API](https://docs.cloud.google.com/bigquery/docs/reference/storage) supports typed binary data and parallel streams; pilot it separately if chosen. [Quota documentation](https://docs.cloud.google.com/bigquery/quotas) distinguishes the shared-pool extract allowance (50 TiB/day and 100,000 jobs/day) from query exports and Storage reads. Those defaults are not this project's budget or verified account quotas. Honor 429/5xx backoff and Retry-After; begin with one reader, no quota changes. Storage session expiration requires an explicit restart policy.

[Export documentation](https://docs.cloud.google.com/bigquery/docs/exporting-data) supports nested data in Avro/JSON/Parquet, not CSV; JSON exports encode INT64 as strings. Extract jobs write to Cloud Storage rather than direct local files. Avro/Parquet preserve nested schema, but missing older fields must not silently become indistinguishable from explicit NULL after schema union. [Pricing](https://cloud.google.com/bigquery/pricing) distinguishes query processing, Storage reads, extract jobs and transfer paths: no processing charge for a standard table extract does not make GCS storage/download or all read methods free. Verify the selected route's current billing/location terms before extraction; do not assume public data means free transfer.

**Access control:** use the existing authorized project and private credential mechanism; REST needs source metadata/read-data permissions, query fallback also needs permission to create query jobs, and Storage reads need read-session permissions/API availability. Do not grant roles, enable APIs or mint new keys automatically; if the selected route lacks permissions, stop for review. No GCP configuration or token contents belong in logs or Git.

**Cost control:** M0 ledger remains immutable historical accounting: 34.8936 GiB conservatively accounted, ~15.1064 GiB remaining if the existing 50 GiB query ceiling is carried forward. Recommend retaining 10 GiB/query and that cumulative ceiling for any pilot SELECT/reconciliation jobs unless the owner explicitly approves a separate budget. Acquire its lock and reserve before submission; no duplicate private ledgers or resets. Direct REST reads have no query estimate/job, so mark query bytes *not applicable*, not zero-cost extraction; separately track returned bytes, requests, route and any transfer charges. Storage reads also require a distinct read/transfer ceiling. A future query-based fallback must dry-run exact SQL, cap billed bytes, record actuals, and seek approval before exceeding the ceiling. No new query estimates are claimed here.

## 6. Bronze representation and source fidelity

Use a private immutable landing layer plus append-only Bronze projections. Prefer compressed newline-delimited envelopes for the initial REST pilot; evaluate schema-preserving Parquet as an additional artifact after a round-trip test. Do not replace the only raw copy with normalized tables. Keep original API page bytes or schema-bound wire values, a decoded logical session object, complete source schema and decoder/version metadata. This preserves logical source information, not unknowable original HTTP/client instrumentation bytes.

| Proposed structure | Grain / identity | Content |
|---|---|---|
| Private landing pages | source table + schema hash + attempt + page ordinal | Untouched response/schema artifacts, response checksum, row count; tokens/private metadata access-controlled |
| `bronze.ga_sessions_raw` | one source session occurrence in an ingestion attempt | Complete session payload string, full schema reference, source table/date, visitor/visit/date fields, field-presence metadata, raw checksum, batch/attempt/file/row locator |
| Future `silver.ga_sessions` | validated session key + active attempt | Typed session fields and explicit quality flags derived from the Bronze payload |
| Future `silver.ga_hits` | session occurrence + zero-based hit_offset, source hitNumber retained | Reproducible hit projection preserving complete hit/transaction/item/refund/action payloads |
| Future `silver.ga_products` | hit occurrence + zero-based product_offset | Reproducible product occurrence projection, including full attributes/refund payload and parent locator |
| Future `silver.ga_transaction_payloads` | one per hit, including missing/empty payload | Transaction payload/presence flags without using transaction ID as an order key |
| Private local manifest / publication catalog | one attempt or publication transition | State, schema/content fingerprints, validation summary and active snapshot reference; not a second Bronze business table |

**Simplified Bronze decision (M1.2):** initially one source-preserving session table, `bronze.ga_sessions_raw`, retaining the complete nested payload and provenance. Do not separately ingest raw hit, product or transaction Bronze tables. Reproduce child projections deterministically in Silver from the selected Bronze attempt, preserving array offsets, empty arrays and absent-vs-NULL information. M1.2 creates no tables: Bronze, Silver and Gold databases remain empty. Immutable private landing artifacts/manifests remain part of the future ingestion design.

Raw physical keys are occurrence locators, not deduplication rules: duplicate/malformed source rows must remain inspectable. Store the validated session/hit *business candidates* separately for testing. A source transaction ID or repeated productSKU is never the product occurrence key. Empty product arrays yield no product rows but retain the parent hit and zero length. Keep transaction payload presence separately from NULL members and from action-6 classification. Preserve all nested/custom fields, even those not modeled into convenience columns; a string payload is safer than making ClickHouse typed JSON inference the sole source of truth.

July schema change: older schemas lack clientId and hits.product.productCouponCode; new schemas contain them, potentially with NULL/placeholder values. Retain per-table schema JSON + hash and absent-vs-present flags. Schema additions are logged and can be preserved automatically; type/mode/removal changes quarantine the attempt for review. No silent `skip_unknown_fields`, NULL→default coercion or unlogged parse rejection. Retain strings/UTF-8, numeric strings/INT64 exactly, custom-dimension arrays and array order. Typed nullable timestamps plus raw date/start fields preserve Pacific semantics; never overwrite source session date with an ingestion-time UTC date.

ClickHouse convenience fields: String visitor/transaction/SKU identifiers, Nullable(Int64) source integers/micros, Nullable(Date)/DateTime64 for parsed values, UInt offsets and String payload/schema references. Use Decimal(38,9) for money calculations where NUMERIC semantics are needed, converting micros without Float64. Invalid key/date rows retain raw payload and explicit parse flags; do not default invalid dates to epoch. Extracted NULL-safe counts and arithmetic must pass local-vs-BigQuery reconciliation before any Silver metric is trusted.

## 7. Partitioning, manifests and publication

**Files:** source date / schema hash / attempt ID directories; bounded pages/chunks, e.g. target 16–64 MiB uncompressed (one oversized row handled explicitly). Complete manifest and checksums identify ordering/coverage; they are not public Git assets. **ClickHouse:** partition by source month, not visitor or attempt; sort by source date, source table, batch/attempt and occurrence locator. Preserve a nullable decoded date independently from the trusted table-suffix date. Monthly partitions avoid hundreds of tiny partitions. Start with MergeTree, not an assumed ReplacingMergeTree uniqueness guarantee; merges are asynchronous and cannot enforce exactly-once publication.

The ingestion manifest must contain: source project/dataset/table, location, source creation/lastModified/etag/numRows/numBytes before and after read, full field modes and schema hash; extractor/decoder/Git version and image/dependency digests; logical extraction specification/hash; serialization rules; attempt/run/batch IDs and UTC times; private source/destination locations; auth project identifier without credentials; API/query/storage job/read-session IDs if applicable; request/page/stream offsets and completion; per-file byte counts/checksums and row counts; retries/errors/quarantine counts; query estimate/reservation/processed/billed or explicit not-applicable status; child counts, financial completeness and reconciliation counters. Content fingerprints detect a changed source even if the table name is unchanged. Record actual metadata observations, not the M0 aggregate as a new snapshot assertion.

State machine: planned → reserved (if billable query) → extracting → landing-complete → loaded-staging → validated → published. Failures never auto-publish or discard original evidence. File writes use temp + fsync + atomic rename; manifest/catalog has an exclusive writer lock. File existence alone is not proof of completion. ClickHouse is not a multi-table transactional coordinator: validate the complete single-table Bronze attempt, build/reconcile its Silver projections, then publish a validated active mapping. M1.3a implements an atomic ClickHouse active view backed by a durable private publication journal; readers use that view rather than unfiltered raw rows. Future multi-table Silver publication still needs a generation-consistent design. Retention and restore of the journal/view are pre-live review gates. Never expose unfiltered Bronze as a business mart. Avoid changing the active attempt until all components are ready.

An identical completed source fingerprint + extraction specification reuses verified local artifacts and publication; it does not create another active copy. Do not trust metadata alone if source stability is uncertain. New source/schema fingerprints create new immutable attempts. Resume within durable page/read-stream checkpoints only while source identity/session is stable; otherwise restart a day as a new attempt and retain the incomplete one. Partial ClickHouse inserts are isolated by attempt and reconciled; uncertain acknowledgement means inspect staging counts/checksums or replace its staging copy explicitly, not blind duplicate append. Insert deduplication tokens may be a secondary aid, not the correctness boundary.

If landing artifacts exist and are valid, recovery never automatically rereads BigQuery. Retry serialization/load/dbt locally. If artifacts are corrupt, quarantine originals; request explicit approval for any new paid/cloud transfer. Retain old publication until the replacement passes checks. Recovery tests must cover process termination before/after each state transition, duplicate invocations, corrupt files, expired page tokens and unknown server acknowledgement. No destructive volume reset is an accepted recovery method.

## 8. Proposed pilot and reconciliation gates

Propose **four complete daily source tables**, not a random row LIMIT:

| Source session date | Purpose |
|---|---|
| 2016-08-08 | Early-period date in the known count-mismatch interval; preserve missing financial payloads |
| 2017-06-30 | Last pre-change day |
| 2017-07-01 | First post-change day |
| 2017-08-01 | Final observed day / incomplete weekly boundary |

These are candidate coverage dates, not a claim that every edge case occurs in them. Verify daily statistics only after pilot approval; expand at most one reviewed date if essential cases are absent. Start with June 30 then July 1; proceed to early/final days after decode/round-trip and budget checks. No source data has been transferred to select these dates. Four days represent ~1.1% of days, **not necessarily 1.1% of rows or bytes**; no throughput/time/cost forecast is asserted. Keep transfers sequential, set a proposed 2 GiB returned-payload pilot ceiling and stop for review before exceeding it. Before execution, agree a monetary transfer ceiling and route-specific quotas; this design is not approval to spend or enable an API.

For each day, compare source metadata row counts with complete landing and active Bronze session counts; child counts must equal sums of hit/product array lengths, with no fanout inflation. Check raw decode→encode→decode semantic equality, array ordering, identifiers, NULL/absent fields and integer/Decimal amounts. Compare normalized content fingerprints independent of page order. Validate session/hit keys and parent-child referential coverage; preserve rather than drop failed source rows.

Future approved reconciliation queries must dry-run first and count sessions/visitors, purchasing sessions/reported transactions, all action-6 hits, revenue-bearing events, empty products, repeated IDs, incomplete financial payloads, per-currency micros, hit/product refund population and numeric differences separately from NULL cases. Compare to the **same dates and extraction snapshot**. M0 whole-window counts are regression targets for a later full load, not four-day acceptance counts. The early-day count gap, unsupported price reconciliation and empty product payloads are quality observations, not mandatory zero-defect targets. Require exact integer counts and Decimal sums; do not “tolerate” explained-but-unmeasured losses. Paired source change checks and extraction manifest must complete before publication.

Pilot deliverables for implementation: private schema/landing/manifests, a reviewed aggregate validation summary, measured API requests/returned bytes/compression/time/peak RSS/ClickHouse disk, repeat-run/recovery evidence and recommended full-load sizing. Delete nothing automatically to make tests pass. No pilot data or raw manifests may be committed.

## 9. dbt workflow and SQLFluff evaluation

Use the dedicated dbt environment, with dev read/write roles separated from dashboard/MCP readers. Start with source-preserving staging models, date/field-mode handling and tested grain projections; build quality flags before financial marts. Reconciliation checks run on the chosen active attempt. Lock dependencies and image digests, record dbt run artifacts privately and keep secrets outside profiles committed to Git.

Evaluate **SQLFluff 4.6.1 + sqlfluff-templater-dbt 4.6.1** with the candidate dbt/adapter pins (PyPI metadata has compatible declared core/Python bounds; full resolver test pending). Use ClickHouse dialect for warehouse models, BigQuery dialect separately for source profiling SQL; the dbt templater requires the actual adapter. Begin locally with one source model, one Jinja macro/ref and representative ClickHouse syntax (Nullable, Decimal, arrays and engine clauses); measure parse coverage, rendering accuracy, time and false positives. Do not suppress parse errors globally or run automatic fixes on financial logic without review. Compilation may access the local development database; no BigQuery/GCP credentials are needed. See [SQLFluff dbt templater guidance](https://docs.sqlfluff.com/en/stable/configuration/templating/dbt.html).

After evaluating lint/compile/test locally, decide rules and pin the complete lint environment before CI. Do not assume `dbt lint` exists in Core 1.10; dbt v2/Fusion is a separate future evaluation, not an automatic migration. Existing M0 mocked tests remain offline and must continue to pass. No SQLFluff config, lockfile, dbt project or CI pipeline is implemented in M1.1.

## 10. M2 expansion: product analytics and experimental statistics

Add product analytics to the active M2 design: visitor/session/SKU detail views, carts, checkout and purchase funnels; repeat behavior, observed retention and product affinity; define event deduplication, denominators, attribution windows and eligibility before dashboards. Product impressions/clicks are onsite merchandising metrics, never paid-ad CTR. Report observed visitor behavior rather than household identity or causal conversion lift.

Experimental statistics/A/B testing belongs in M2 **as a methods and data-readiness module**, not a claim that a real randomized experiment is present. Preserve hits.experiment fields in Bronze, then assess assignment provenance, population, consistency and exposure timing before using them. Their presence does not establish random assignment. Without a verified assignment/exposure log and experiment design, report only descriptive associations or a clearly labeled future teaching example; do not generate synthetic outcomes now.

Future acceptance: predeclare unit (normally stable visitor), hypothesis, primary/guardrail metrics, allocation, eligibility, exposure, duration, MDE/power and multiplicity/sequential-testing policy. Validate sample-ratio mismatch, repeated visitor exposure, crossover/contamination, missing outcomes and follow-up. Use confidence intervals and effect sizes, appropriate visitor-clustered inference/bootstrap for correlated sessions, and distinguish a holdout for predictive evaluation from randomized treatment. Real treatment-effect conclusions are gated on valid randomization evidence. Use no undocumented causal uplift or revenue claims from the obfuscated sample.

## 11. Implementation sequence and acceptance criteria

1. **Approve this design:** private-use terms/extraction boundary, candidate patch versions, transfer/query budgets and pilot dates. M0 redistribution rights remain unresolved; approved private extraction is not permission to publish data.
2. **M1.2 environment only:** recheck resources/ports/VPN routes; approve pins/security status; resolve dependency locks and native ARM builds; create only this project's `retail-intelligence-network` and required volumes/services after authorization. Verify no existing project changes. Smoke-test using local non-source fixtures only; no automatic extraction on startup.
3. **Pilot ingestion, separately authorized:** implement the extraction/manifest/atomic-publication contracts and failure tests; transfer approved dates only. Capture aggregate reconciliation and cost evidence. Approval to implement infrastructure does not imply full-source extraction approval.
4. **M1.4a Bronze subset, complete:** June and July are loaded under separate approved 16 GiB body budgets, preserving pilot data and all prior ledgers. Retain all 63 published dates / 140,761 sessions in Bronze. See [final independent acceptance](m1-bronze-ingestion-acceptance.md).
5. **End-to-end subset validation:** restrict initial Silver to June–July 2017 (135,390 sessions) from the active view, keeping extra pilots in Bronze; add dbt staging/Silver/Gold with visitor/event contracts and SQLFluff evaluation; demonstrate analytics, graph, BI and governed-answer paths and reconcile their metrics on the subset.
6. **Full historical backfill, only after step 5 succeeds:** separately size, budget and approve remaining history, reusing validated days. Subset ingestion alone is not the full-backfill gate.

Implementation must satisfy all of these gates:

- Native ARM64 images and exact package locks install and pass health/dbt/Airflow smoke tests; runtime security/patch decisions are recorded.
- Every service uses `retail-intelligence-network` and service DNS; only approved loopback ports are published; no cross-project volumes, credentials or socket mounts.
- Extraction has bounded memory, request/byte/query limits, permission checks, metadata/schema capture and reproducible private manifests. Full source and all wildcard tables are never fetched implicitly.
- Raw payloads round-trip without field/array/integer/NULL loss; pre/post-July fields retain presence information. No lossy source flattening or action-6 filtering in landing/Bronze.
- Repeat runs do not double count; interrupted extraction/load/publish recovers without stale mixed-attempt reads or hidden new cloud costs. Historical evidence and M0 budget remain intact.
- Same-snapshot counts, child coverage and Decimal financial summaries reconcile to independently bounded checks, while M0 known defects remain visible.
- Published review artifacts contain aggregate evidence only; private extract/manifest/project/job/identifier/credential files remain ignored and are audited before staging.

## 12. Recommendations and unresolved decisions for review

Recommend ClickHouse + isolated Python/dbt runner first, then Airflow LocalExecutor/PostgreSQL; direct paginated REST extraction for the four-day private pilot; complete raw session payload as the primary Bronze source with reproducible child projections; monthly partitions and active-attempt publication. Do not add a cloud bucket, replicated warehouse, streaming bus or extra analytical engine for this source size.

Unresolved before implementation: acceptance or refresh of the exact baseline patches/digests; full ARM dependency/SQLFluff lock resolution; VM actual free space and pilot sizing; private-use/redistribution terms and retention/access policy; chosen extraction route's monetary ceiling/API permissions; snapshot-strength requirement versus REST stability checks; review of four pilot dates and expansion rule; approval of publication catalog implementation; and whether experiment assignment evidence exists (to be assessed in M2, never presumed).

M1.1 changed documentation only; M1.2 now adds Compose, the dedicated bridge/volumes and empty ClickHouse databases. See [ClickHouse operations](m1-clickhouse-operations.md) for implemented scope and verification. No dbt project, DAG, GCP resource, extraction artifact or proprietary integration has been created. No live BigQuery query or source transfer was performed; M0 accounting is unchanged. No commit was made.

M1.3a finalization: the offline pipeline is completed and tested; [acceptance and M1.3b gates](m1-offline-ingestion-acceptance.md) distinguish implemented guarantees from future live certification. No source extraction approval follows from this status.


2026-12-22 strategy update: first load a representative real subset, develop and validate the complete end-to-end pipeline, then perform full historical backfill. The historical design/finalization notes above describe their original milestones; current pilot acceptance is recorded [separately](m1-live-pilot-acceptance.md). No further source access or infrastructure expansion occurred during this update.
