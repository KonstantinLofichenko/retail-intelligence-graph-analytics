# Retail Intelligence & Graph Analytics

A portfolio project for reproducible retail analytics, product/behavior graphs and an evidence-based AI analyst. **M0 — Dataset Discovery and Assessment: technically complete.** M1.2 ClickHouse and M1.3a offline ingestion are complete. **M1.3b four-day live pilot is accepted: 9,918 validated and published sessions.** **M1.4a Bronze ingestion is finalized: 63 daily source tables and 140,761 active sessions.** Initial Silver development is restricted to June–July 2017 (135,390 sessions); all Bronze data is retained. Analytical models remain pending. Dataset redistribution rights remain an open legal gate.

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

See [operations and verification](docs/m1-clickhouse-operations.md). Native ARM64 ClickHouse 26.3.81.11 is digest-pinned; HTTP/native ports bind only to `127.0.0.1:28123` / `127.0.0.1:29000`. Bronze contains 71,812 July sessions, 63,578 June sessions and 5,371 August pilot sessions (140,761 total), exposed through `bronze.ga_sessions_active`; Silver and Gold remain unmodeled.

```sh
scripts/clickhouse.sh up
scripts/clickhouse.sh status
scripts/clickhouse.sh sql --query 'SELECT version(), currentUser()'
# Interrupts/recreates this project's container to verify volume persistence:
scripts/clickhouse.sh smoke
# Removes this project's container/network, retains volumes:
scripts/clickhouse.sh down
```

Credentials are generated once under ignored `private/clickhouse/`; keep that directory private and backed up. No `.env` password interpolation is required. Bronze uses one complete session-payload table; reproducible child projections belong in Silver.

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

Raw data, extracts, credentials and private execution evidence are excluded from Git. Preserve ignored local `data/` and `reports/google-merchandise-profile-results/` files, especially the cumulative ledger. Publish reviewed aggregate findings and original code/SQL, not source rows, visitor IDs, GCLIDs, project/account configuration or job metadata. M0 did not deploy infrastructure. M1.2 adds local ClickHouse only; the accepted pilot and June/July subsets loaded private source sessions; dbt models, synthetic retail data and production deployment remain unimplemented.

## M1.3a — Offline Ingestion Pipeline: completed

[CLI usage, resume guarantees and open decisions](docs/m1-offline-ingestion.md): `python3 -m ingestion.cli --help`. Extraction/loading code has mocked tests plus an opt-in artificial-data local ClickHouse integration test. The offline milestone was accepted before live access; M1.3b subsequently loaded and validated the separately authorized four-day pilot. The four-day pilot shares one transfer ledger; compressed raw receipts and active-attempt publication are documented in the ingestion guide. Network paths require explicit opt-in and separate pilot approval.

[Final acceptance report and M1.3b gates](docs/m1-offline-ingestion-acceptance.md): 34 offline tests pass (integration skipped by default); the separately enabled artificial-data ClickHouse integration passes. Completion covers offline implementation, not authorization or certification for a live pilot.

## Single-user implementation principle and pilot readiness

Prefer native tools and the simplest working infrastructure. Focus testing on integrity, reconciliation and business correctness; retain authentication, shared spending controls and source-use restrictions. Avoid expanding the ingestion framework instead of progressing to Silver/Gold. See the [simplified readiness report and exact owner commands](docs/m1-live-pilot-readiness.md). The four-day pilot is complete; see [acceptance and actual execution results](docs/m1-live-pilot-acceptance.md).


## M1.3b and M1.4a accepted

The four-day pilot published 2,499 sessions (June 30, 2017), 2,048 (July 1, 2017), 2,815 (August 8, 2016) and 2,556 (August 1, 2017). Source/landing/ClickHouse counts, payload hashes, uniqueness and active publication passed. Total response bodies, including stopped attempts: **1,449,264,885 bytes of the preserved 2 GiB pilot budget**; compressed artifacts including receipts: 110.43 MiB. Private evidence and the M0 ledger are preserved. Transport acceptance does not certify business financial reconciliation.

**Historical ingestion strategy:** first load a representative subset of real data, develop and validate the complete end-to-end pipeline, and only then perform full historical backfill. **June–July 2017 is the confirmed initial Silver development subset (135,390 sessions)**; all 140,761 Bronze sessions remain retained. Silver/Gold → analytics → graph/BI/governed-answer validation precedes separately approved full backfill. Two months are insufficient to evaluate annual seasonality or 52-week forecasts.

[July preparation, sizing and exact gated commands](docs/m1-july-development-ingestion.md) documents adaptive 500 → 250 → 100 → 50 → 25 → 10 → 5 → 1 pagination at a 64 MiB response cap and the preserved separate 16 GiB monthly budget. Only capped response bodies trigger reduction; other errors stop.


[July acceptance and per-day results](docs/m1-july-ingestion-acceptance.md): **31 tables / 71,812 sessions**, with source/landing/Bronze counts, uniqueness, recomputed hashes and publication checks passed. July 1–5 were reused; July 6–31 were completed sequentially in **31m 37.7s** including final validation. Cumulative July transfer is **8,819,543,180 bytes (8.214 GiB)**, with **8,360,326,004 bytes remaining**; pilot/M0 ledgers and original pilot content are unchanged. There were 41 reductions across accepted July attempts (40 in this completion run). All private ingestion evidence occupies about 716.53 MiB; July's Bronze partition measured 167.90 MiB. Source rows, credentials and execution evidence remain private. Next: Silver/Gold and end-to-end validation, followed by separately approved full backfill.


[June extension acceptance](docs/m1-june-ingestion-acceptance.md): **30 dates / 63,578 sessions**; June 30 reused, June 1–29 loaded sequentially. The separate June ledger used **7,079,668,437 / 17,179,869,184 bytes**, with **10,100,200,747 remaining**. Completion took **26m 39.3s**, including final checks, with 30 adaptive reductions. Counts, uniqueness, hashes and active publication passed. All previously published data and the pilot/July/M0 ledgers are unchanged. Silver/Gold and end-to-end validation are next; no full backfill is authorized.


## M1.4a final validation and Silver scope

[Final independent SQL acceptance](docs/m1-bronze-ingestion-acceptance.md): **63 published daily source tables / 140,761 active sessions**. June contributes **30 tables / 63,578 sessions**, July **31 / 71,812**, and the two additional pilot dates **5,371 sessions**. Duplicate technical row identifiers: **none**; invalid payload hashes: **zero**; active-attempt and schema consistency checks: **passed**. These owner-supplied independent results were recorded without rerunning queries or tests during finalization.

Retain all existing Bronze data. Initial Silver reads only `bronze.ga_sessions_active` for **2017-06-01 through 2017-07-31 inclusive: 61 daily tables / 135,390 sessions**. The August pilot dates remain available in Bronze for regression but are excluded from that initial Silver population. No Silver model or additional source transfer is implemented by this decision. See the [publication review and proposed commits](docs/m1-publication-review.md).
