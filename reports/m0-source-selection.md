# M0 source-selection decision

Decision date: 2026-12-21. Status: **accepted — Google Merchandise Store is the primary dataset**. M0 Dataset Discovery and Assessment technical tasks are complete. Redistribution-license clearance remains open; implementation and infrastructure have not started.

## Selected source and rationale

Select the **Google Analytics 360 legacy (Universal Analytics) sample**, `bigquery-public-data.google_analytics_sample.ga_sessions_*`, for inclusive session dates 2016-08-01–2017-08-01. It is not the separate GA4 sample. The [final assessment](google-merchandise-m0-assessment.md) and [numbered SQL](../sql/profiling/google_merchandise/) establish:

| Evidence | Validated result |
|---|---|
| Coverage | 366 daily tables; no missing days; 903,653 sessions; 714,167 visitors |
| Purchase reconstruction | 12,073 revenue-bearing purchase events versus 12,115 reported transactions |
| Buyers | 9,996; 1,161 repeat buyers (11.61%) |
| Baskets | 7,518 multi-SKU purchase events (62.27%) |
| Complete weekly history | 52 weeks; 1,121 purchased SKU series; only 10 active in every week |
| Marketing journeys | 6,593 multi-session, 1,060 multi-medium and 595 CPC/CPM-touchpoint purchases |
| Validation | All supplied benchmark counts reproduced; seven pending revised checks completed |

Observed browsing, carts, purchases and acquisition labels from one source support the project's graph/funnel differentiators. Olist remains an [independent alternative-source assessment](olist-m0-assessment.md), valuable for sellers, delivery and marketplace operations. Its original primary-source recommendation is superseded by this decision; its findings remain valid. No customer or journey joins between these unrelated sources are authorized. Dunnhumby was an earlier unvalidated proposal and is not the selected source.

## Metric contracts accepted for subsequent design

- **Identity and grains:** `fullVisitorId` is a pseudonymous observed visitor, not a resolved person. Session key: `(fullVisitorId, visitId, date)`; hit key adds `hitNumber`. Both passed uniqueness checks. Session date/start completeness and Pacific-date agreement passed. Do not equate visitId with visitStartTime (4,709 differ).
- **Purchases:** action type `6` plus non-NULL transactionRevenue defines a *reconstructed revenue-bearing purchase event*. Its composite event key is complete and unique. Transaction IDs are source attributes, not order keys: 350 IDs repeat across candidate events. Keep raw action-6 hits separate from the reconstructed events. Do not fabricate the 42 unreconstructed transactions in 38 purchasing sessions.
- **Money:** aggregate integer micros using NUMERIC and divide by NUMERIC 1,000,000. Report recorded transaction and product revenue separately. Transaction revenue is $1,782,822.23; source session total is $1,780,149.23, with 350 numerical session mismatches. Product sums differ by more than one cent on 1,518 events; one event has no products. Do not force balancing adjustments.
- **Missing payloads:** NULL is unknown, not zero. Product + tax + shipping reconciliation has 3,632 incomplete events and zero within-cent matches among 8,441 complete events. Refund fields are unpopulated at both hit and product levels; this is not evidence of no real returns. Recorded price × quantity is not a validated revenue measure.
- **Baskets and retention:** distinct SKUs per reconstructed event; missing-products events cannot support product affinity. Repeat-buyer denominator is observed buyers, with unequal follow-up and censoring. Neither metric describes lifetime behavior.
- **Time and marketing:** 52 complete Monday weeks end 2017-07-30. A journey includes observed session starts during the inclusive 30-day lookback through purchase time (session start + hit offset). Pacific observation boundary yields 1,176 left-censored purchases; zero unmatched journeys or missing purchase timestamps were found. GCLIDs are not new-click counts; numeric campaign/ad-group/creative IDs and advertising spend are unavailable.

## Analytical scope and exclusions

Supported with quality flags: descriptive funnels, observed-sales reporting, RFM/segmentation, ABC-XYZ/ADI experiments, market baskets, behavior/purchase graphs and recommendation experiments. Propensity models require pre-outcome features, time splits and leakage checks. Forecasting is an observed-sales experiment with rolling validation and simple baselines; one year and sparse SKU histories limit annual seasonality. Raw category labels need reviewed mapping because 739 SKUs change category labels.

Out of scope without another authorized source: audited financial statements, true profit/margin or LTV, actual returns rates, paid-media CAC/ROAS/CTR, inventory/replenishment decisions, unconstrained demand and cross-device identity resolution. Attribution is observational credit allocation, not causal lift. No synthetic supplementation is approved by M0 finalization.

## Source terms and redistribution uncertainty

Reviewed 2026-12-21:

The Marketplace dataset's published **Terms of Service** reference is [Google Terms of Service](https://policies.google.com/terms), recorded from the owner-provided listing reference. It is distinct from the Marketplace platform agreement below. The general terms page was accessible during review; the JavaScript listing could not be independently rendered. This reference does not resolve permission to redistribute dataset rows or extracts.

- [Google Cloud Marketplace Terms of Service](https://cloud.google.com/terms/marketplace/launcher): sections 1.1–1.2 define Marketplace use and distinguish Google Products, whose use generally follows their separate Google agreement unless the listing specifies otherwise. Sections 3.1–3.4 address compliance, additional license terms and restrictions. Section 8 does not grant implied intellectual-property rights. Marketplace access is not a blanket dataset redistribution license.
- [Google's legacy sample guide](https://support.google.com/analytics/answer/7586738?hl=en) describes obfuscated Merchandise Store traffic/content/transaction data and viewer queries/reporting. It warns of removed fields and placeholders; live profiling found some GCLIDs populated despite the broad documentation warning.
- [Dataset Marketplace listing](https://console.cloud.google.com/marketplace/product/obfuscated-ga360-data/obfuscated-ga360-data) was not readable through the documentation browser. A dataset-specific redistribution grant was not verified. Applicable account/service agreements and listing-specific conditions must be checked before redistribution.

No claim of CC0, Creative Commons dataset licensing, unrestricted commercial reuse or permission to republish extracts is made. Documentation-page licenses are not dataset licenses. **Open legal gate:** the project owner must verify and record dataset-specific rights before distributing source data, extracts or downloadable derivative datasets. The public repository contains original SQL/code and reviewed aggregate assessment documentation; that publication policy does not itself settle rights in dataset-derived material. No end-user agreement was accepted or account setting changed during this finalization.

## M0 completion and publication boundary

- [x] Connectivity, coverage, schema drift and data volume assessed.
- [x] Session/hit/purchase grains and candidate keys validated.
- [x] Purchase alternatives, missing payloads and financial reconciliation investigated.
- [x] Product, basket, repeat-buyer, weekly and marketing journey feasibility assessed.
- [x] Revised SQL verified; supplied benchmark counts reproduced.
- [x] Profiler locking, accounting, recovery and mocked CLI tests validated.
- [x] Source decision, metric contracts, limitations and terms documented.
- [x] Public-file/index review completed; no commit performed.
- [ ] Dataset redistribution rights verified (remaining legal gate, not a technical profiling task).

Private source data lives under ignored `data/`; all Google profiling outputs, row-level mismatch extracts, project/job metadata, historical results and cumulative ledger remain in ignored `reports/google-merchandise-profile-results/`. These are local files outside version control, not public repository deliverables. Preserve the ledger: 31 completed jobs, 34.8832 GiB processed / 34.8936 GiB billed cumulatively; no further profiling was performed for this decision. Never reset it to obtain a fresh budget. Credentials remain outside published files and must never be embedded in SQL or examples.

Public evidence consists of aggregate reports, reusable numbered SQL, the profiler and mocked tests. Reproducing live results requires the user's own authorized existing project; public readers do not receive private job IDs, account settings, visitor IDs, GCLIDs or row-level extracts. M1 and subsequent implementation milestones remain unstarted. Compose, CI deployment, warehouse/dbt/graph loading and synthetic extensions are not M0 technical-completion claims.

## Final review and proposed commit

Final local review: the Git index is empty. The 32 tracked/nonignored candidate files comprise documentation, original profiling code/SQL and mocked tests; no raw/extract files, credential signatures, real private project IDs or job IDs were found in that set. Explicit ignore checks cover the raw Olist CSVs, Google budget ledger, mismatch extracts, historical job results and OS metadata. This is a scoped publication-content check, not a guarantee against every possible secret format.

All 15 mocked CLI tests, shell syntax and whitespace checks pass. No live BigQuery query was executed during finalization. The 31-entry cumulative ledger and original 24-entry prefix remain preserved. Private results and credentials are not proposed commit contents; review only the nonignored documentation/code/SQL/test files before staging.

Approved commit message:

```text
feat(m0): select and validate Google Merchandise Store dataset
```

The owner subsequently authorized staging and committing these M0 files after final offline checks, using the message above. Private artifacts remain excluded. Pushing is not authorized.
