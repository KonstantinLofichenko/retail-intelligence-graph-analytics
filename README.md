# Retail Intelligence & Graph Analytics

A portfolio project for reproducible retail analytics, product/behavior graphs and an evidence-based AI analyst. **M0 — Dataset Discovery and Assessment: technically complete.** Implementation has not started; dataset redistribution rights remain an open legal gate.

The selected primary source is the **Google Merchandise Store Google Analytics 360 legacy sample**: `bigquery-public-data.google_analytics_sample.ga_sessions_*`, 2016-08-01–2017-08-01. This is Universal Analytics data, not GA4.

## Validated evidence and scope

Profiling verified 366 daily tables, 903,653 sessions, 714,167 visitors and 12,073 reconstructed purchase events. There are 9,996 buyers, 1,161 repeat buyers and 7,518 multi-SKU purchases. This supports behavior/funnel analytics, baskets, RFM, graph recommendations and carefully evaluated propensity/weekly-sales experiments.

Purchase events require action type `6` and non-NULL transaction revenue; their key is `(fullVisitorId, visitId, date, hitNumber)`. Visitor IDs represent observed pseudonymous visitors. Monetary aggregation uses NUMERIC micros; session, transaction and product revenue remain separate measures. NULL financial payloads stay unknown. Forecasting uses 52 complete Monday weeks; marketing journeys use a 30-day lookback and a Pacific observation boundary.

The reconstruction misses 42 reported transactions in 38 sessions. Financial measures do not fully reconcile; one purchase lacks products. Refund telemetry, costs, stock and advertiser spend are unavailable. No audited financial, profit, true returns, CAC/ROAS, causal attribution or resolved-person identity claims are supported.

## Active M1–M5 roadmap

| Milestone | Selected-source scope |
|---|---|
| M1 — Warehouse | Source-preserving GA360 sessions/hits/products; visitor and purchase-event grains; NUMERIC money, schema drift and reconciliation flags |
| M2 — Analytics | Visitor-level RFM/cohorts, funnels, baskets, ABC-XYZ/ADI and observed-sales baselines |
| M3 — Graph | Visitor–session–product behavior and purchase graphs, product affinity and recommendations with chronological evaluation |
| M4 — BI | Visitor/funnel, recorded-sales and graph dashboards with metric definitions and quality exclusions |
| M5 — MCP + AI Analyst | Governed read-only tools over validated metrics and graphs, evidence-backed answers and missing-data handling |

Profitability, margin, inventory/replenishment, household analytics and resolved-person identity require additional authorized data and are optional future extensions. They are outside the active roadmap. No synthetic extension is authorized by this milestone.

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

Raw data, extracts, credentials and private execution evidence are excluded from Git. Preserve ignored local `data/` and `reports/google-merchandise-profile-results/` files, especially the cumulative ledger. Publish reviewed aggregate findings and original code/SQL, not source rows, visitor IDs, GCLIDs, project/account configuration or job metadata. No infrastructure, dbt models, synthetic data or production deployment is claimed by this milestone.
