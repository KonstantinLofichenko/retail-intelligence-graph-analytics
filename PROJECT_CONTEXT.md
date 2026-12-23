# Retail Intelligence & Graph Analytics Platform

## Project handover and working context

**Prepared:** 2026-12-19
**Owner:** Konstantin (Konst), Data Engineer
**Updated:** 2026-12-22
**Status:** M0 Dataset Discovery and Assessment technically complete. Google Merchandise Store selected; redistribution rights remain unresolved. M1.2 ClickHouse and M1.3a offline ingestion complete; M1.3b live pilot accepted with 9,918 validated/published sessions. M1.4a Bronze finalized: 63 published daily source tables / 140,761 active sessions. Retain all Bronze; initial Silver scope is June–July 2017, 61 dates / 135,390 sessions. Analytical models and M2–M5 remain pending.

This document consolidates the relevant discussions about the new retail platform, the earlier Marketplace Sales Planning & Demand Forecasting Platform concept, related retail analytics ideas, and useful experience from existing portfolio projects. It is intended to be uploaded into the new ChatGPT project's sources and used as a living reference. It is a structured synthesis, not a verbatim transcript of every historical conversation.

### Decision labels

- **Confirmed:** a user decision or preference recovered from previous discussions.
- **Proposed:** a prior architectural or implementation suggestion, not necessarily a final decision.
- **Extension:** related earlier work or future capability; not required for the initial MVP.
- **Open:** must be validated or agreed before implementation.

---

## 1. Purpose and boundaries

### Confirmed objectives

Build a **public, practical data engineering portfolio project** demonstrating how modern analytical data platforms, graph data science, and AI-assisted analytics can solve retail and marketplace business problems.

The project is intended to strengthen job applications, particularly for:

- Ozon and Ozon Bank, Wildberries, and Avito.
- Retail, marketplace, e-commerce, and shopping-mall analytics roles, including international employers.
- Data Engineering, Analytics Engineering, Graph Data Engineering, and Data Platform positions.

The earlier marketplace-planning concept was explicitly intended as a portfolio project, not a commercial planning product. Preserve that focus: credible engineering and demonstrable business value matter more than a large product feature list.

**Confirmed setup:** begin locally on Konst's Mac using Docker Compose. Keep this project separate from the Urban Mobility Data Platform, including its repository, services, databases, configuration, and documentation. The earlier sequencing decision was to finish Urban Mobility first, then begin the new marketplace/retail initiative; creating this project does not itself establish that the earlier project is finished.

### Platform-wide simplicity principle — confirmed

Keep infrastructure and external data ingestion as simple as reasonably possible. This is a single-user portfolio demonstrating data engineering, retail analytics, product analytics and graph analytics, not an enterprise ingestion platform.

- Prefer standard tools and native functionality over custom frameworks.
- Avoid unnecessary abstractions, infrastructure and defensive engineering; expand only for demonstrated requirements.
- Focus tests on essential integrity, reconciliation and business correctness. Document acceptable limitations rather than solving every hypothetical failure.
- Preserve working functionality; avoid refactoring without a concrete benefit.
- Prioritize loading the approved source into ClickHouse, then Silver and Gold transformations.
- Retain essential authentication, private-artifact boundaries, shared spending/transfer controls and source-use restrictions. Simplicity does not authorize extra spending, source redistribution or live access.

M1.3b readiness follows this rule: reuse existing adapters/tests, verify local HTTP, retain fail-closed publication recovery and the shared pilot cap; defer distributed exactly-once guarantees, elaborate role frameworks, exhaustive fault matrices and additional orchestration. Use the existing trusted local admin for the single-user pilot. The separately approved four-day pilot is now accepted; no further live transfer starts without explicit approval.

### Subset-first historical ingestion — confirmed

For historical data ingestion, first load a representative subset of real data, develop and validate the complete end-to-end pipeline, and only then perform the full historical backfill.

**Confirmed initial Silver development period: June and July 2017 (61 days, 135,390 sessions).** Retain all 140,761 Bronze sessions across 63 published daily source tables, including the two extra August pilot dates (5,371 sessions) for regression. Initial Silver must read the validated active view and restrict source dates to 2017-06-01 inclusive through 2017-08-01 exclusive. This decision changes analytical scope only; it authorizes no deletion or replacement of Bronze and implements no Silver model. Validate Bronze → Silver → Gold and representative analytics/graph/BI/governed-answer paths on this subset before separately sizing, budgeting and approving full historical ingestion. Two months cannot establish annual seasonality or 52-week forecast performance; journeys still require explicit observation-boundary eligibility.

### Key positioning

The distinctive capability is not just conventional retail reporting. It is the combination of:

1. A reliable analytical warehouse and reproducible transformation pipelines.
2. Retail business metrics and planning.
3. Neo4j graph modeling and Graph Data Science (GDS), including recommendations and relationship discovery.
4. An evidence-based AI Analyst that accesses governed analytics through MCP.

The relational/columnar warehouse remains the analytical foundation. Neo4j is a specialized complementary component, not a replacement for the corporate DWH. The LLM is not the source of truth.

### Out of scope for the first release

- A commercial multi-tenant SaaS product, live marketplace integrations or paid cloud infrastructure.
- Rebuilding Urban Mobility components unnecessarily.
- Real-world customer identity resolution when the chosen dataset cannot support it.
- Large-scale distributed infrastructure or streaming added solely to demonstrate technology.
- Claims that synthetic results represent real businesses, suppliers, customers, or Ozon/Wildberries operations.

---

## 2. Data source strategy

### Primary dataset — selected at M0 finalization (2026-12-21)

**Confirmed:** Google Merchandise Store, Google Analytics 360 legacy sample (Universal Analytics), `bigquery-public-data.google_analytics_sample.ga_sessions_*`, inclusive session dates 2016-08-01–2017-08-01. This supersedes the earlier Dunnhumby Complete Journey proposal and the Olist assessment's provisional recommendation. No GA4 source substitution or fabricated customer joins are authorized.

The [accepted source decision](reports/m0-source-selection.md) records evidence, applicable Marketplace terms, metric contracts and the unresolved redistribution-license gate. The [final assessment](reports/google-merchandise-m0-assessment.md) independently reproduced all supplied benchmarks and completed the revised SQL checks. The [Olist investigation](reports/olist-m0-assessment.md) remains an independent alternative-source assessment.

Validated: 366 contiguous daily tables; 903,653 sessions; 714,167 visitors; 12,073 reconstructed purchase events; 9,996 buyers; 1,161 repeat buyers (11.61%); 7,518 multi-SKU purchase events (62.27%). There are 1,121 SKU series in 52 complete weeks, but only 10 active in every week. July 2017 adds clientId and productCouponCode fields; ingest must tolerate schema drift.

Accepted metric contracts:

- Session grain is `(fullVisitorId, visitId, date)`; hit/purchase-event key adds hitNumber. Visitor IDs describe pseudonymous observed visitors, not people or households. Session keys and hit numbers are unique, dates/start timestamps complete and Pacific dates consistent.
- Reconstructed purchases require action_type='6' and non-NULL transactionRevenue. Transaction IDs are not unique order keys. Preserve the 42 unreconstructed transactions in 38 purchasing sessions as quality gaps; do not generate replacements.
- Aggregate money as NUMERIC micros / NUMERIC 1,000,000. Recorded event revenue ($1,782,822.23), session total revenue ($1,780,149.23) and product revenue ($1,740,890.084195) remain distinct. Financial differences include 350 session mismatches and 1,518 product-sum differences over one cent. One event has no products.
- NULL means unknown. Of 12,073 events, 3,632 lack a required product/tax/shipping component; none of 8,441 complete payloads reconcile product+tax+shipping within one cent. Do not equate price×quantity with recorded revenue or infer real returns from unpopulated refund fields.
- Baskets count distinct SKUs per purchase event. Repeat-buyer rates use observed buyers and a censored window. Weekly sales use 52 complete Monday weeks ending 2017-07-30. Marketing uses an inclusive 30-day observed-session lookback through purchase time and the Pacific observation boundary (1,176 left-censored purchases).

Scope: descriptive sales/funnels, RFM/ABC-XYZ/ADI experiments, market baskets, behavior/purchase graphs and evaluated recommendations. Propensity requires pre-outcome features and chronological validation. Forecast observed sales with rolling validation and simple baselines; product availability and annual seasonality are not established. Marketing attribution is descriptive credit allocation only. No actual cost/margin, advertiser CAC/ROAS, inventory, true returns rate, causal lift or cross-device identity resolution is supported.

**Legal/publication gate:** the dataset listing references [Google Terms of Service](https://policies.google.com/terms); Google Marketplace platform and service/listing terms are documented in the source decision, but a dataset redistribution grant is not verified. Do not publish raw datasets, row-level extracts, visitor IDs, GCLIDs, credentials or private project/job metadata. Private `data/` and `reports/google-merchandise-profile-results/` artifacts are excluded from Git; retain the cumulative ledger and historical evidence. Public deliverables are reviewed aggregate reports and original code/SQL. No additional queries, infrastructure or commits are authorized by M0 finalization.

### Synthetic extensions — proposed

Synthetic inventory, purchase orders, lead times, returns, cost/margin or channel extensions remain future proposals requiring separate scope approval; none has been generated or authorized at M0. Use a fixed seed, documented assumptions and clearly identified synthetic tables. Keep real-source and simulated data distinguishable in all marts and dashboards.

The earlier planning discussion proposed CSV/Excel as an accessible MVP input format and, if needed, a lightweight Python/DuckDB prototype; the newer platform proposes ClickHouse as the primary warehouse. Do not introduce a second database unless it offers a clear advantage.

### Other datasets — separate earlier proposals

- **UCI Online Retail II:** previously discussed for purchase-propensity ML.
- **UCI Clickstream Data for Online Shopping:** previously discussed for session/navigation and funnel analysis. Konst wanted funnel analysis from one public source. Do not imply those events can be joined to the selected Google sample visitors.
- **Shopify + synthetic POS/loyalty data:** earlier concept for online/offline retail identity and marketing attribution.
- An older ontology/company-intelligence KG/GraphRAG concept mentioned two public sources, but their identities were not reliably recovered; do not assume they were Online Retail II or Google Merchandise Store GA4.

Treat these as independent possible extensions. Do not combine disconnected datasets into a fabricated customer journey.

---

## 3. Proposed architecture

### December 19 stack

| Component | Purpose |
| --- | --- |
| Python | Source ingestion, validation, graph loading, planning logic, analytical tools |
| ClickHouse | Central analytical warehouse and KPI marts |
| dbt | SQL transformations, documentation, tests, lineage and metric-ready marts |
| Neo4j Community Edition + compatible GDS | Visitor/product relationship modeling, similarity, communities and recommendations |
| Apache Airflow | Batch orchestration, dependencies, refreshes, controlled reruns |
| Metabase | Business and graph analytics dashboards |
| Custom MCP server, proposed name `retail-intelligence-mcp` | Read-only governed analytics tools |
| Python + LLM | Interactive AI Analyst, explanations grounded in retrieved evidence |
| Docker Compose | Reproducible local services with profiles or staged startup |
| GitHub Actions | Lightweight CI, automated checks, tests and reproducibility |

Use compatible pinned versions. Verify Mac CPU architecture and memory needs before selecting container images or GDS versions. A previous discussion favored 16 GB RAM as a practical starting point and 24–32 GB for more flexibility; these were planning estimates, not verified requirements or Konst's hardware specification. Use Compose profiles and sequential workflows so that every service need not run simultaneously.

### Logical data flow (proposed)

```mermaid
flowchart TD
    SRC[Google Merchandise Store GA360 legacy sample] --> ING[Python ingestion and validation]
    EXT[Optional clearly labeled synthetic inputs] --> ING
    ING --> BR[ClickHouse Bronze]
    BR --> SI[dbt Silver: cleaned entities and facts]
    SI --> GO[dbt Gold: retail marts]
    SI --> GR[Neo4j graph loading]
    GR --> GDS[Graph Data Science]
    GDS --> GX[Versioned graph result exports]
    GX --> GO
    GO --> BI[Metabase dashboards]
    GO --> MCP[Read-only retail MCP tools]
    GR --> MCP
    MCP --> AI[AI Analyst]
    ORCH[Airflow] -. schedules and validates .-> ING
    ORCH -. orchestrates .-> SI
    ORCH -. orchestrates .-> GDS
    ORCH -. orchestrates .-> GX
```

Warehouse is the canonical source for financial and transactional aggregates. Graph calculations use versioned projections derived from validated data. Export relevant graph metrics into ClickHouse so analysts can join them to conventional dimensions and measures.

Kafka, Airbyte, and streaming workflows are optional later extensions where data sources and use cases justify them. Do not confuse this proposed Airflow orchestration stack with Tie's production orchestration, which used GitHub Actions.

---

## 4. Data modeling and business analytics

### Proposed warehouse layers

| Layer | Responsibility |
| --- | --- |
| Bronze | Source-preserving ingest, batch IDs, source file metadata, raw-record traceability |
| Silver | Typed, validated and deduplicated transactions and entities; canonical identifiers; reference dimensions; reconciliation |
| Gold | Visitor-level cohorts, funnels, recorded sales, baskets and graph-output marts |

Model tables at selected-source grains: visitor, session, hit, reconstructed purchase event, product occurrence, SKU and week. Candidate fact and dimension models must be validated against the dataset profile; do not invent primary keys or merge unrelated entities.

### Active business analytics — aligned with the selected GA360 sample

| Module | Questions and measures | Validated dependency / limitation |
| --- | --- | --- |
| Recorded sales | Event counts, recorded revenue, units and basket size | Separate session/event/product measures; quality flags for nonreconciliation |
| ABC-XYZ / ADI | SKU contribution, variability and intermittent observed sales | 52 complete weeks, zero-filled observed absence; no inventory availability assumption |
| Visitor-level RFM | Recency, event frequency and recorded monetary value | Pseudonymous fullVisitorId, reconstructed event key; no household/person claim |
| Visitor cohorts | First observed purchase, repeat purchasing and observed retention | Finite observation window and unequal follow-up |
| Product analytics | Visitor/session/SKU views, carts, checkout, purchase conversion and engagement | Explicit event grain, denominators, observation windows and missing-product handling |
| Experimental statistics / A/B testing | Hypotheses, power/MDE, effect sizes, confidence intervals, SRM and treatment-effect validation | Methods/data-readiness module; real causal claims require verified randomized assignment and exposure, not merely experiment fields |
| Funnels / journeys | Views, carts, purchase events and observed 30-day media paths | Pacific boundary and censoring flags; descriptive attribution only |
| Product affinity | Multi-SKU baskets, co-purchases and graph recommendations | Valid SKU/event keys, minimum support and chronological holdouts |
| Observed-sales forecasting | Weekly SKU/category baseline experiments | Sparse series and category drift; no robust annual seasonality or unconstrained-demand claim |

### Optional future extensions — outside active M1–M5

Profitability/margin, inventory/replenishment, stockout/lead-time planning, true LTV,
returns rates, household analytics and real-person identity resolution require
additional authorized sources and separate scope approval. Synthetic illustrations,
if later approved, must remain explicitly separate from real-source metrics. The
selected sample does not supply these missing facts.

For each metric, document formula, denominator, grain, time period, units, exclusions, null handling, and source. Reconcile key warehouse aggregates back to source. Do not conflate observed sales with unconstrained demand when stockouts may censor sales.

No CAC, ROAS, true margin, profit or inventory KPI may be fabricated if advertising, cost or inventory data is absent. If the project includes simulated inputs to demonstrate the calculation, present results explicitly as a synthetic scenario.

### Marketplace planning — earlier confirmed project direction, proposed extension

On December 17, Konst accepted the Marketplace Sales Planning & Demand Forecasting portfolio idea with Ozon, Wildberries and Avito as target employers. The proposed scope was:

- Load orders, sales, stock, prices, products, categories, returns and relevant marketplace analytics.
- Model SKU × marketplace × date; roll up by category, channel and week.
- Forecast weekly demand and allocate monthly/weekly targets to SKU and marketplace.
- Derive purchase/replenishment proposals, inventory runout risk, expected supplier orders and working capital under stated assumptions.
- Support configurable promotions, margin, returns, lead times and planning rules.
- Generate dashboards and optional Excel planning exports.
- Demonstrate idempotent loads, controlled reprocessing, reconciliation, backtesting, and accuracy checks.

Ozon/Wildberries marketplace operations and Avito advertising planning are examples of target business contexts, not claims about their systems or internal data. This earlier planning concept is outside the active M1–M5 roadmap and requires a separately approved data source and scope. Baseline forecasts first, then evaluate improved models using time-ordered backtesting, with appropriate metrics such as MAE, WAPE where its denominator is nonzero, and bias; prevent look-ahead leakage.

---

## 5. Neo4j and Graph Data Science

### Core graph model (candidate; validate during M0/M3)

- Selected-source candidates: `Visitor`, `Session`, `Hit`, `PurchaseEvent`, `Product`, `Category`; promotion nodes only where fields support them. Household, store and resolved-person entities are unsupported by the selected source.
- Relationships: candidate `MADE_PURCHASE`, `CONTAINS`, `IN_CATEGORY`, `PURCHASED_AT`, and promotion relationships if the source permits.
- Retain event grain in warehouse; design graph relationships/projections appropriate to each analytical question.
- Add source IDs, snapshot/as-of date and relationship weights where relevant; avoid uncontrolled duplicate edges and relationships.

### Prioritized graph questions

1. **Product affinity and similarity:** Which products are frequently purchased together? Compare simple co-purchase baselines with graph-based similarity. Normalize for item popularity; use support thresholds and avoid relying on raw counts alone.
2. **Recommendations:** Which complementary or related products should be suggested? Exclude or handle products already purchased according to use case. Evaluate temporally held-out baskets using metrics appropriate to the task, such as precision@K, recall@K or hit rate, and compare with a popularity baseline.
3. **Product communities:** Which groups of products form meaningful purchasing communities? Candidate GDS algorithms include Louvain or Leiden, depending on version and projection suitability.
4. **Visitor similarity:** Which observed pseudonymous visitors have comparable behavior or purchasing patterns? Use validated fullVisitorId linkage and sufficiently sampled behavior; explore node similarity and weighted purchase profiles.
5. **Graph result enrichment:** Export versioned product pairs, recommendations, community memberships and similarity results into ClickHouse for analysis alongside sales and segment metrics.

Proposed algorithms are candidates, not an instruction to run all of them. Choose projection orientation, weighting, thresholds, memory budget and evaluation criteria based on the actual graph. Record runtime and node/relationship counts.

### Earlier ideas to retain as extensions

The December 15 proposal, **Retail Identity Graph & Marketing Attribution**, combined Shopify online data, synthetic POS and loyalty data, ClickHouse/dbt, Neo4j/GDS, Airflow and Metabase. It included WCC for connected components, Node Similarity, online-to-offline links and first-touch/last-touch/linear attribution. This could become a later module if trustworthy identifier and event streams exist.

Other optional graph use cases: fraud or anomalous relationship patterns, product knowledge graphs, categorization, information retrieval, supply-chain dependencies, lineage, embeddings and GraphRAG. A separate October ontology/GraphRAG plan proposed taxonomy, ontology, temporal facts, provenance, Neo4j/GDS, vector retrieval and evidence-grounded LLM responses. Reuse those principles without prematurely turning this retail analytics platform into an unrelated company-intelligence KG.

---

## 6. AI Analyst and MCP

### Design principle recovered from December 19

**MCP is a protocol/interface, not the AI model.** Deterministic business rules, SQL, Cypher, and Python perform calculations; the LLM helps users ask questions, chooses authorized tools, interprets results, and explains them. It must not be the source of truth.

Proposed custom server: `retail-intelligence-mcp`. Connect read-only to ClickHouse and Neo4j, and optionally trusted Metabase metadata or governed artifacts. Expose bounded, documented analytics tools rather than relying solely on arbitrary LLM-generated database queries.

Candidate tool operations (names/signatures to be agreed):

- Get metric definition and available analysis periods.
- Retrieve sales, category and SKU KPIs for allowed filters.
- Retrieve RFM/ABC-XYZ segment summaries.
- Find products similar to a given product, with score and evidence.
- Explain a graph community through members and warehouse characteristics.
- Compare promotion or planning scenarios, only if the required inputs are available.

Each response should include applicable dataset/snapshot version, time period, metrics/units, filters and evidence or result references. Log tool executions, validate parameters, limit rows/timeouts and enforce least-privilege read-only database accounts. Ensure SQL/Cypher queries are parameterized or constrained to approved read-only patterns. Separate authorization from the model. Indicate where information is missing instead of inventing facts.

Example user questions:

- Which product categories generated the largest revenue last month, and how did they change?
- Which products are commonly purchased with this product, and how strong is the evidence?
- Which product communities contain high-value or frequently purchased items?
- Which products have volatile demand, and which require closer planning review?

The AI Analyst should be tested against independently verified SQL/Cypher results, not just judged by plausible prose. Include at least one negative test where the system correctly refuses to calculate unavailable metrics.

---

## 7. Implementation roadmap

The six milestone names and sequence below come from the December 19 proposal. Detailed deliverables and gates are suggested refinements in this handover, not already completed work.

| Milestone | Scope | Proposed acceptance criteria |
| --- | --- | --- |
| M0 — Dataset Discovery and Assessment | **Technical tasks complete**: source selection, reproducible profiling, metric contracts, quality/feasibility and publication review | Final source decision and assessed evidence documented; redistribution-license clearance remains open. Compose/CI infrastructure is deferred, not claimed complete. |
| M1 — Analytical warehouse | GA360 sessions, nested hits/products, visitors and reconstructed purchase events in Bronze/Silver/Gold | Idempotent ingest; schema drift; validated keys; NUMERIC money; explicit missing-payload/reconciliation flags and source traceability |
| M2 — Visitor, product and retail analytics | Visitor-level RFM/cohorts, product funnels/engagement, journeys, baskets, ABC-XYZ/ADI, observed-sales baselines and experimental statistics/A/B testing methodology | Accepted M0 contracts; quality exclusions and chronological evaluation; verified assignment/exposure required for real experiments; no unsupported profitability, inventory or causal claims |
| M3 — Graph analytics | Neo4j projection/loading, product similarity, communities and recommendations, visitor similarity | Re-runnable graph load, graph quality checks, versioned GDS results, baseline/evaluation, export to ClickHouse |
| M4 — BI dashboards | Metabase analytics over retail marts and graph-enriched data | Visitor/funnel, recorded-sales and graph dashboard definitions; period/segment filters; grain-specific totals and visible reconciliation limitations |
| M5 — MCP + AI Analyst | Governed tools and LLM-powered analytics | Read-only selected-source metrics/graphs; limits and logging; SQL/Cypher-verified answers; explicit refusal of unavailable financial, household and inventory metrics |

M1 submilestone status:

- M1.1 architecture/ingestion design: documented and updated to one source-preserving session table in Bronze; child projections in Silver.
- M1.2 minimal local ClickHouse: implemented, isolated and smoke-tested; Bronze now contains accepted pilot sessions, while Silver/Gold are unmodeled.
- **M1.3a — Offline Ingestion Pipeline: complete**, with one shared four-day response-body budget, compressed private raw evidence, resumable attempts, recomputed stored-payload hashes and validated active-attempt publication. Mocked tests and artificial-data local integration pass. No BigQuery access or live extraction is part of this acceptance.
- **M1.3b controlled pilot: complete and accepted**, with 9,918 sessions across the four approved dates. Source/landing/ClickHouse counts, stored-payload hashes, uniqueness and active publication passed. Actual transfer across all attempts: **1,449,264,885 / 2,147,483,648 bytes**, no pending reservation; compressed artifacts/receipts: **115,794,331 bytes**. M0 ledger and original evidence unchanged. See [aggregate acceptance](docs/m1-live-pilot-acceptance.md). Separate reader roles remain deferred for the trusted single-user environment.
- **M1.4a — July development ingestion: complete and accepted**, with 31 daily tables and 71,812 sessions. July 1–5 reused; July 6–31 extracted/loaded/published sequentially. Source/landing/Bronze counts, uniqueness, payload hashes and publication passed. Default page size 500; cap-driven ladder 500 → 250 → 100 → 50 → 25 → 10 → 5 → 1 at 64 MiB, retaining saved sizes on resume. There are 41 historical July reductions, 40 in this run. Completion-run wall time 1,897.732 seconds; measured new extraction/loading 1,646.097 / 149.728 seconds. July ledger **8,819,543,180 / 17,179,869,184 bytes**, **8,360,326,004 remaining**; both transfer ledgers reconcile to retained receipts with no pending reservation. Pilot/M0 ledger hashes, prior manifests and original pilot content are unchanged. All private ingestion storage measured 751,334,064 bytes; July Bronze partition 176,050,934 bytes, 71,812 rows. See [July acceptance](docs/m1-july-ingestion-acceptance.md) and [usage](docs/m1-july-development-ingestion.md). No full-history permission follows from this acceptance.
- **June 2017 extension: complete and accepted after explicit authorization**, including its own 16 GiB response-body allowance. June 1–29 extracted/loaded sequentially; June 30 reused without source reread. All 30 dates and 63,578 sessions passed counts, hash/uniqueness and active-publication checks. June ledger **7,079,668,437 / 17,179,869,184 bytes**, **10,100,200,747 remaining**, 358 receipts reconciled, no pending reservation. Completion wall time 1,599.317 seconds; extraction/loading 1,379.074 / 135.958 seconds; 30 adaptive reductions. All prior publications, manifests and pilot/July/M0 ledgers are unchanged. Bronze totals 140,761 sessions: June + July + the two August pilot dates. See [June acceptance](docs/m1-june-ingestion-acceptance.md). This explicit subset expansion is not full historical backfill.
- **M1.4a final independent SQL acceptance:** owner-supplied results record **63 published daily tables / 140,761 active sessions**, June **30 / 63,578**, July **31 / 71,812**, extra pilots **2 / 5,371**. Duplicate technical identifiers: none; invalid payload hashes: zero; active-attempt and schema consistency: passed. **Retain every existing Bronze row; initial Silver is restricted to June–July 2017, 135,390 sessions**, using the active view. See [final acceptance](docs/m1-bronze-ingestion-acceptance.md). Documentation finalization does not rerun SQL, download data, change ingestion or repeat tests.
- **After subset ingestion:** build and validate the end-to-end pipeline on July before separately authorizing full historical backfill. No automatic full-year transfer follows a successful monthly load.

M2 may evaluate observed weekly sales baselines within the validated history. Inventory, replenishment, profitability and marketplace allocation remain optional future extensions requiring additional data and approval; they are not active M1–M5 deliverables.

M1.1 design is documented in [architecture and ingestion design](docs/m1-architecture-and-ingestion-design.md), proposed for review. It includes a dedicated `retail-intelligence-network` bridge created in M1.2, candidate native ARM64 pins, private pilot extraction and SQLFluff evaluation. M1.2 implements ClickHouse and the dedicated bridge/volumes; M1.3a supplies the ingestion CLI and M1.3b has loaded/published the accepted pilot in Bronze. Silver/Gold remain unmodeled. See [operations](docs/m1-clickhouse-operations.md).

Progress status: M0 technical discovery/assessment is complete, supported by numbered SQL, aggregate reports and mocked profiler tests. Dataset redistribution rights remain open. M1.2 local ClickHouse infrastructure and M1.3a offline ingestion are implemented and tested. M1.3a is accepted within its offline scope; see the [acceptance report](docs/m1-offline-ingestion-acceptance.md). The four-day pilot and July subset are accepted; full-history extraction, Silver/Gold modeling, dbt, graph, dashboard and MCP remain incomplete. Full-history ingestion follows successful end-to-end validation on the development subset.

---

## 8. Transferable engineering practices

Use patterns already exercised or discussed in Konst's portfolio, adapted to the retail domain:

- Separate raw ingestion, processing and serving; clear grain and contracts between layers.
- Reproducible local services, explicit readiness checks, environment-specific configuration, secrets outside Git.
- Least privilege and separate read/write accounts for ingestion, processing and analytics.
- Record run IDs, source manifests, schema version, row counts, watermarks and refresh status.
- Design idempotent jobs and safe reruns/backfill; reconcile source counts and totals after transformations.
- Validate dependency ordering, DAG behavior and end-to-end processing before declaring a milestone complete.
- Preserve graph run/snapshot provenance; test duplicate loading, edge quality and stable result export.
- Prefer small, reviewable commits and separate implementation, verification SQL, logs and documentation.
- Add `README.md`, architecture diagrams, data model/grain and source provenance, local setup, demo queries, test evidence and concise descriptions of business outcomes.
- CI should handle quick tests and linting without assuming every heavy local service runs in GitHub Actions.

**Standing dbt reminder from Konst:** experiment with SQL linting before adding it to GitHub Actions. For dbt Core v1, try SQLFluff with the dbt templater; if the installed dbt version supports `dbt lint`, evaluate that alternative. Validate the installed versions and configuration first. This is a recurring preference for projects involving dbt.

### Suggested repository organization (not yet a final decision)

```text
retail-intelligence-graph-analytics/
  README.md
  PROJECT_CONTEXT.md
  docker-compose.yml
  .env.example
  .github/workflows/
  docs/
    architecture/
    source-profile/
    milestones/
    validation/
  ingestion/
  warehouse/
  dbt/
  graph/
  orchestration/
  analytics/
  mcp/
  ai_analyst/
  tests/
```

The repository name and directory layout are proposed here; the actual GitHub repository name was not recovered from prior discussions. Adjust before initializing. Keep source credentials and restricted raw data out of the public repository.

---

## 9. Relevant experience and existing portfolio

| Experience / repository | How it informs this project |
| --- | --- |
| [Urban Mobility Data Platform](https://github.com/KonstantinLofichenko/urban-mobility-data-platform) | Local platform patterns, orchestration, ClickHouse, data modeling, automated validation, security and documented milestone reviews |
| [AIS Graph Analytics](https://github.com/KonstantinLofichenko/ais-graph-analytics) | Multi-engine analytics, Neo4j/GDS, Kafka, ClickHouse, dbt, Airflow and PyFlink portfolio experience |
| [E-Commerce ML Analytics](https://github.com/KonstantinLofichenko/ecommerce-ml-analytics) | Shopify and dbt retail analytics, reconciliation lessons and ML-related portfolio context |
| Tie (formerly RevenueRoll), [company site](https://meettie.com) | Production BigQuery, dbt, Python, Airbyte, Kafka, GitHub Actions, APIs, Neo4j identity graphs, Metabase and GCP services |

Konst's production identity graph experience at Tie was focused on stable family-like communities derived from identifiers (e.g. email, device, IP), noisy edges and graph analytics. It was not a golden-person or golden-company master-data merge. First/last/linear attribution and graph-based relationships are relevant transferable skills; the retail portfolio must demonstrate its own valid assumptions and verified results.

Facts to preserve when writing CVs or interview answers:

- Airbyte replaced earlier Fivetran ingestion at Tie; **GitHub Actions** was the scheduling/orchestration mechanism, not production Airflow.
- Konst implemented a Klaviyo source connector using Airbyte Connector Builder; another engineer built the custom Python destination.
- At Tie, Shopify report reconciliation was attempted and was challenging; do not claim perfect match.
- Konst's earlier SAP BW banking project involved Funds Transfer Pricing (FTP), not personal implementation of the YCLIENT golden customer dimension.
- Distinguish demonstrable portfolio experience (including completed new milestones) from work performed in production. Do not imply employment at Ozon, Wildberries, Avito or a shopping mall.

A December 17 role discussion about Latin American shopping-mall/retail operations highlighted demand planning, budget forecasting, data infrastructure, recommendation systems, product categorization and information retrieval. Use these business problems as motivation, along with Russian marketplace roles. Konst has also noted that some Ozon applications accept only a résumé, making clearly documented graph and portfolio evidence particularly valuable.

---

## 10. Working method with ChatGPT and Codex

Proposed collaboration process:

1. Review the current repository and last completed milestone before each new task; do not rely on outdated summaries when source files exist.
2. Agree on the next small task and acceptance criteria.
3. Create a focused Codex task description with files, constraints, tests and expected output; avoid bundling unrelated enhancements.
4. Inspect the result, run the checks, record findings, and fix errors before continuing.
5. Update milestone status and project documentation only after verification.

Prefer practical explanations and commands the owner can execute locally, with the reason for non-obvious decisions. Do not claim to have changed the user's model settings or executed commands on their Mac unless explicitly verified. Where useful, suggest an appropriate reasoning level when switching between routine tasks and complex graph/data-model or architecture reviews; the user controls that setting.

The new project may use this document as context but should evolve through actual verified implementation decisions. When a later user decision conflicts with a proposal here, update the context to reflect the newer decision.

---

## 11. First-session checklist

- [ ] Confirm the existing Urban Mobility milestone/status and when to begin active retail implementation.
- [ ] Confirm the separate repository location/name and local machine specifications; check Docker availability and available storage/RAM.
- [x] Select and technically assess Google Merchandise Store GA360 legacy sample; preserve Olist as an independent alternative.
- [ ] Verify dataset-specific redistribution rights before any source/extract distribution.
- [x] Document validated metric contracts, graph/funnel scope and unsupported business measures.
- [x] Align M1–M5 to visitor-level GA360 analytics; move unsupported profitability, household and inventory use cases to optional extensions.
- [ ] Choose compatible pinned container/tool versions and minimal initially needed services.
- [x] Complete M0 data profiling, final verification, README and source-selection documentation. Compose/CI setup is deferred.
- [ ] Do not begin detailed forecasting or AI integrations until the core dataset and warehouse design are validated.

### Open decisions

Dataset-specific redistribution rights, future extraction approval; M1.1 version/resource recommendations and implementation gates; graph model/projection choices; scope/priority of demand and stock planning; whether to add any supplemental input; ML/LLM provider, model and evaluation details; and dashboard layout. Everything else above should be treated as prior context or clearly marked architectural proposals, rather than a blanket mandate to implement every idea.

---

**Handover provenance:** consolidated from December 19 retail-platform discussions; December 17 marketplace-planning and retail-job discussions; December 15 retail identity graph/attribution proposal; October 19 ML/funnel and ontology/GraphRAG discussions; prior engineering and portfolio context. Some conversations were recovered only as summaries, so exact wording, all historical details, and unrecorded technical decisions may be missing.
