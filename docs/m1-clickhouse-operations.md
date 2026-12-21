# M1.2 — Local ClickHouse operations

Status: minimal ClickHouse infrastructure implemented locally; no source tables or data loaded. Only ClickHouse is installed. No Airflow, dbt, Neo4j or Metabase; no BigQuery calls or extraction. No commit made for review.

## Version and security review

Reviewed 2026-12-21. The M1.1 baseline 26.3.77.6 was refreshed within the supported 26.3 LTS branch. Docker Hub's published tag metadata and the `26.3` manifest identify **26.3.81.11** as the current branch patch at review. The intermediate 26.3.80.13 was smoke-tested, then superseded before final verification. This is not a switch to the newer 26.8 LTS or rolling stable branch.

Pinned image: `clickhouse/clickhouse-server:26.3.81.11@sha256:3ac485974445bce0c173af84e4b32b8b5d86ba8c7f20daa0ded1ecd44184b8d8`, with explicit `linux/arm64`. ARM64 child digest is recorded in ignored `private/m1.2/26.3.81.11-manifest.json`; runtime architecture/version are checked by the smoke script.

Sources: [official security policy](https://github.com/ClickHouse/ClickHouse/security/policy) lists 26.3 as receiving security updates; [security changelog](https://clickhouse.com/docs/resources/changelogs/security-changelog) records the CVE-2026-116366 fix in 26.3.62.3. Both the old baseline and selected newer patch exceed that threshold. [Publisher tag metadata](https://hub.docker.com/v2/repositories/clickhouse/clickhouse-server/tags?page_size=10&name=26.3&ordering=last_updated) was checked rather than assuming a mutable minor tag equals the earlier candidate. These checks do not certify absence of all vulnerabilities or constitute an OS dependency vulnerability scan. Review patches before changing the pinned digest; never use `latest` for this service.

## Runtime contract

- Compose project: `retail-intelligence`; service DNS: `clickhouse`.
- Dedicated user-defined bridge: `retail-intelligence-network`; no existing project network is attached.
- Host HTTP: **127.0.0.1:28123** → 8123. Host native: **127.0.0.1:29000** → 9000. Bindings are IPv4 loopback only, not LAN or IPv6 wildcard.
- Containers on this project's bridge use `clickhouse:8123` / `clickhouse:9000`, not host ports or localhost. This network is not attached to existing projects.
- Limits: 4 CPUs, 8 GiB container RAM/swap ceiling; server memory ceiling 6 GiB; per-query memory 4 GiB; max_threads 4. Docker currently reports 18 CPUs and ~31.3 GiB VM memory; host has 128 GiB RAM and ~1.4 TiB free storage.
- Persistent volumes: `retail-intelligence-clickhouse-data` and `retail-intelligence-clickhouse-logs`. Data, metadata and local SQL access-control state persist in the data volume. Rotated server/container logs are bounded.
- Health: authenticated native `SELECT 1`, checked every 10 seconds; startup wrapper waits for health before idempotent database creation.
- Databases: `bronze`, `silver`, `gold`, Atomic engine, initially empty. No Bronze table or ingestion job is created by startup.

## Credentials and local security

Username: **retail_admin**. `python3 scripts/prepare_clickhouse.py` generates a random 256-bit password once. It writes ignored `private/clickhouse/client.xml` (0600, password) and `private/clickhouse/users.xml` (0644, server-side password hash) in a 0700 directory. The hash file must be readable by the ClickHouse server user through its read-only bind mount; it is not a raw password file. Existing complete files are retained; partial pairs fail without silent rotation.

The client config is mounted as a Compose file-backed secret at `/run/secrets/clickhouse_client`, not as a password environment variable or argv value. The server config removes the default user and accepts only the configured password-protected admin. Compose secrets here are protected local files, not a cloud/encrypted secret manager. Keep both credential files and private evidence out of Git/backups intended for public sharing. Anyone with Docker-admin access can read container secrets; this is a trusted local-development boundary. Do not mount any GCP credentials.

Use the `<password>` field in the local client XML to configure DBeaver or another host client. Do not paste it into committed files, chat, shell history, URLs or query text. The wrapper and smoke script read it without printing it. The admin is for local bootstrap/development only; separate least-privilege ingestion, dbt and read-only users are future scoped work. Plaintext HTTP/native transport is limited to loopback and the dedicated trusted bridge; remote access requires a separate TLS/security design.

## Startup and queries

Run from this repository root:

```sh
python3 scripts/prepare_clickhouse.py
# Validate configuration without dumping secret content.
docker compose -f compose.yaml -p retail-intelligence config --quiet
scripts/clickhouse.sh up
scripts/clickhouse.sh status
scripts/clickhouse.sh sql --query 'SELECT version(), currentUser()'
scripts/clickhouse.sh sql --query "SELECT name FROM system.databases WHERE name IN ('bronze','silver','gold') ORDER BY name"
scripts/clickhouse.sh sql --query "SELECT count() FROM system.tables WHERE database IN ('bronze','silver','gold')"
```

`up` starts only ClickHouse and runs idempotent CREATE DATABASE statements after health succeeds. Credentials must remain available when recreating the container; deleting them is not a password reset procedure. No automatic extraction, source access or extra service installation occurs. Before startup recheck `lsof -nP -iTCP:28123 -iTCP:29000 -sTCP:LISTEN` and other containers' bindings, including stopped containers. Both ports were free before this setup; existing projects already bound commonly proposed alternatives such as 18123 and 19000, which were avoided.

## Smoke tests and persistence

```sh
scripts/clickhouse.sh smoke
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

The local smoke test verifies authenticated host HTTP, rejected anonymous/default/wrong-password access, native authentication, `clickhouse` DNS, host native-port round trip through Docker Desktop's `host.docker.internal`, architecture/version, loopback bindings, network membership, project-specific volumes, CPU/RAM limits and empty business databases. Host native clients should use 127.0.0.1:29000; `host.docker.internal` is only used inside the smoke container to test that published route.

It creates a separate `m1_smoke` database with one non-source integer test row, force-recreates only this ClickHouse container, checks that the container ID changed and the row persisted, then removes the smoke database. No business database is populated. This is a local infrastructure fixture, not synthetic retail data. Do not run during future workloads without review: it interrupts this project's ClickHouse. An existing `m1_smoke` database is treated as interrupted evidence; inspect it before rerunning rather than overwriting it.

## Shutdown and recovery

```sh
# Keep the container and volumes, stop this service.
scripts/clickhouse.sh stop
# Or remove this project's container and bridge, retaining named volumes.
scripts/clickhouse.sh down
# Recreate bridge/container and reuse data, credentials and database metadata.
scripts/clickhouse.sh up
```

Do **not** use `down -v`, delete volumes or run global Docker prune/reset to recover. Do not stop or change other projects. `unless-stopped` restarts this service after Docker restarts unless explicitly stopped. A missing credential file, unhealthy startup or unexpected pre-existing network/volume ownership should be investigated rather than bypassed with anonymous access. Inspect logs locally; do not publish entire config/inspect/log dumps. Loss of the data volume is not recoverable from the Compose file—backups must be designed before source ingestion.

## Verification evidence and scope

Private `private/m1.2/` evidence records image manifests and the pre-existing-container baseline. Initial verification left all 35 existing containers' state and port bindings unchanged. On 2026-12-21 the final 26.3.81.11 smoke passed all HTTP/native authentication, default-user denial, service-DNS, loopback-port, ARM64/version, CPU/memory, network/volume and container-recreation persistence assertions. Bronze/Silver/Gold remained empty and the temporary smoke database was removed. All 18 offline tests and whitespace checks passed; no raw source rows or credentials belong in that review. The existing M0 query ledger remains at 31 jobs; M1.2 made no BigQuery calls.

The [M1.1 design](m1-architecture-and-ingestion-design.md) now proposes **one complete source-preserving session table in Bronze**, with deterministic hit/product/transaction child projections in Silver. That future table still needs separately authorized ingestion implementation; M1.2 creates empty databases only.
