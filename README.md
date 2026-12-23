# Retail Intelligence & Graph Analytics

A portfolio project for reproducible retail analytics, product/behavior graphs and an evidence-based AI analyst. **M0 — Dataset Discovery and Assessment: technically complete.** M1.2 ClickHouse and M1.3a offline ingestion are complete; the separately authorized M1.3b four-day live pilot is accepted with 9,918 validated/published sessions. Analytical models have not started. Dataset redistribution rights remain an open legal gate.

The selected primary source is the **Google Merchandise Store Google Analytics 360 legacy sample**: `bigquery-public-data.google_analytics_sample.ga_sessions_*`, 2016-08-01–2017-08-01. This is Universal Analytics data, not GA4.

## Validated evidence and scope

Profiling verified 366 daily tables, 903,653 sessions, 714,167 visitors and 12,073 reconstructed purchase events. There are 9,996 buyers, 1,161 repeat buyers and 7,518 multi-SKU purchases. This supports behavior/funnel analytics, baskets, RFM, graph recommendations and carefully evaluated propensity/weekly-sales experiments.

Purchase events require action type `6` and non-NULL transaction revenue; their key is `(fullVisitorId, visitId, date, hitNumber)`. Visitor IDs represent observed pseudonymous visitors. Monetary aggregation uses NUMERIC micros; session, transaction and product revenue remain separate measures. NULL financial payloads stay unknown. Forecasting uses 52 complete Monday weeks; marketing journeys use a 30-day lookback and a Pacific observation boundary.

The reconstruction misses 42 reported transactions in 38 sessions. Financial measures do not fully reconcile; one purchase lacks products. Refund telemetry, costs, stock and advertiser spend are unavailable. No audited financial, profit, true returns, CAC/ROAS, causal attribution or resolved-person identity claims are supported.

## Active M1–M5 roadmap

| Milestone | Selected-source scope |
|---|---|
| M1 — Warehouse | Source-preserving GA360 sessions/hits/products; visitor and purchase-event grains; NUMERIC money, schema drift and reconciliation flags |
| M2 — Analytics | Visitor-level RFM/cohorts, product analytics/funnels, baskets, ABC-XYZ/ADI, observed-sales baselines and experimental statistics/A/B testing methodology |
| M3 — Graph | Visitor–session–product behavior and purchase graphs, product affinity and recommendations with chronological evaluation |
| M4 — BI | Visitor/funnel, recorded-sales and graph dashboards with metric definitions and quality exclusions |
| M5 — MCP + AI Analyst | Governed read-only tools over validated metrics and graphs, evidence-backed answers and missing-data handling |

A/B treatment-effect conclusions require verified random assignment and exposure; the sample does not establish that a valid experiment is present. See the [M1.1 design](docs/m1-architecture-and-ingestion-design.md) for proposed versions, private ingestion/pilot design, resources and M2 evaluation gates. M1.2 creates the dedicated `retail-intelligence-network` bridge for ClickHouse only; other services remain deferred.

Profitability, margin, inventory/replenishment, household analytics and resolved-person identity require additional authorized data and are optional future extensions. They are outside the active roadmap. No synthetic extension is authorized by this milestone.

## Local ClickHouse (M1.2)

See [operations and verification](docs/m1-clickhouse-operations.md). Native ARM64 ClickHouse 26.3.81.11 is digest-pinned; HTTP/native ports bind only to `127.0.0.1:28123` / `127.0.0.1:29000`. Bronze contains 9,918 accepted pilot sessions in the active view. Silver and Gold remain unmodeled.

```sh
scripts/clickhouse.sh up
scripts/clickhouse.sh status
scripts/clickhouse.sh sql --query 'SELECT version(), currentUser()'
# Interrupts/recreates this project's container to verify volume persistence:
scripts/clickhouse.sh smoke
# Removes this project's container/network, retains volumes:
scripts/clickhouse.sh down
```

Credentials are generated once under ignored `private/clickhouse/`; keep that directory private and backed up. No `.env` password interpolation is required. Future Bronze ingestion starts with one complete session-payload table; child projections belong in Silver.

## M0 documentation and reproduction

- [Accepted source decision, terms and metric contracts](reports/m0-source-selection.md)
- [Final Google Merchandise assessment](reports/google-merchandise-m0-assessment.md)
- [Earlier Google source discovery](reports/google-merchandise-source-discovery.md) — historical; later validation supersedes access/field assumptions
- [Independent Olist assessment](reports/olist-m0-assessment.md) — retained alternative, not a joinable extension
- [Project context and roadmap](PROJECT_CONTEXT.md)
- [Numbered SQL and profiler instructions](sql/profiling/google_merchandise/README.md)

Offline verification (no GCP access or query costs):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Live profiling is opt-in and requires an authorized existing GCP project. Read the profiler instructions first. Every executed query is dry-run, limited to 10 GiB and checked against a preserved cumulative 50 GiB ledger. Missing evidence never triggers an automatic paid rerun. M0 used 34.8936 GiB billed across 31 completed jobs; no further queries are needed for finalization.

## Data access and publication

The dataset listing references [Google Terms of Service](https://policies.google.com/terms). [Google Marketplace platform terms](https://cloud.google.com/terms/marketplace/launcher) and applicable service/listing conditions also require review; no unrestricted dataset redistribution license has been verified. See the [terms review and open legal gate](reports/m0-source-selection.md#source-terms-and-redistribution-uncertainty).

Raw data, extracts, credentials and private execution evidence are excluded from Git. Preserve ignored local `data/` and `reports/google-merchandise-profile-results/` files, especially the cumulative ledger. Publish reviewed aggregate findings and original code/SQL, not source rows, visitor IDs, GCLIDs, project/account configuration or job metadata. M0 did not deploy infrastructure. M1.2 adds local ClickHouse only; the accepted pilot loaded private source sessions; dbt models, synthetic retail data and production deployment remain unimplemented.

## M1.3a — Offline Ingestion Pipeline: completed

[CLI usage, resume guarantees and open decisions](docs/m1-offline-ingestion.md): `python3 -m ingestion.cli --help`. Extraction/loading code has mocked tests plus an opt-in artificial-data local ClickHouse integration test. The offline milestone itself used no live source data; M1.3b subsequently loaded the separately approved pilot. The four-day pilot shares one transfer ledger; compressed raw receipts and active-attempt publication are documented in the ingestion guide. Network paths require explicit opt-in and separate pilot approval.

[Final acceptance report and M1.3b gates](docs/m1-offline-ingestion-acceptance.md): 34 offline tests pass (integration skipped by default); the separately enabled artificial-data ClickHouse integration passes. Completion covers offline implementation, not authorization or certification for a live pilot.


## M1.3b accepted

See [four-day pilot acceptance](docs/m1-live-pilot-acceptance.md) and [readiness](docs/m1-live-pilot-readiness.md). Counts, payload hashes, uniqueness and publication passed. Original private evidence and the cumulative pilot/M0 ledgers are retained. No full-source extraction is authorized. Keep infrastructure and ingestion simple; use native tools and essential integrity checks before expanding toward Silver/Gold.


## M1.4a ingestion implementation

The existing CLI now supports explicit June/July 2017 scopes with separate fixed 16 GiB body budgets, preserving the original 2 GiB pilot ledger. New attempts default to 500 rows; only capped responses reduce through 250, 100, 50, 25, 10, 5 and 1 at the 64 MiB ceiling. Existing attempts retain initial/current sizes, and completed days are reused without source rereads. Standard-library INFO logging goes to stderr; stdout summaries remain compatible. See [monthly usage](docs/m1-july-development-ingestion.md).

For historical ingestion, first load a representative real subset, build and validate the complete end-to-end pipeline, then separately approve full backfill. Implementation does not certify Silver/Gold metrics or permit another source transfer. Final aggregate acceptance and the initial Silver population are a separate documentation review.
