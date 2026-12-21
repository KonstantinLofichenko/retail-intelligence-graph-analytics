# M0 — Google Merchandise Store data quality assessment

**M0 technical assessment complete; primary source formally selected.** The [accepted decision](m0-source-selection.md) adopts this dataset with the limitations below. Redistribution-license clearance remains open. Detailed result files and execution metadata referenced here are private, ignored local evidence rather than public repository attachments.

Assessment date: 2026-12-21. Source: `bigquery-public-data.google_analytics_sample.ga_sessions_*`, inclusive session dates 2016-08-01–2017-08-01. Read-only aggregate profiling using existing GCP authentication; no persistent tables, billing/IAM changes, raw-data export, Docker or dbt implementation. No proprietary Tie code or models were used. No changes were committed.

Read `PROJECT_CONTEXT.md`, the Google Merchandise source-discovery report and the Olist assessment. Context proposals are not treated as finalized source decisions. This assessment supersedes the earlier Google report's access limitation and its inference that Ads fields cannot contain usable data: actual population checks take precedence over schema/documentation assumptions.

## Reproduction and evidence

Use `scripts/profile_google_merchandise.sh` for dry runs only; add `--execute` for bounded execution. Numbered SELECT queries are in `sql/profiling/google_merchandise/`. Python uses only the standard library and invokes the existing bq CLI. The runner dry-runs every executed query, rejects non-SELECT statements, disables cache, caps billed bytes and maintains a cumulative ledger. See the SQL directory README for rerun/failure semantics. Run one profiler at a time and preserve the ledger.

Evidence is in `google-merchandise-profile-results/`: aggregate JSON outputs, the flattened reference schema and `budget.json` containing query hashes, job IDs and estimated/processed/billed bytes. No raw visitor IDs, transaction IDs or GCLIDs are emitted. Query 12 emits only dates, hit numbers, offsets and financial/product counts for mismatches. Query results are small aggregate extracts, not the full source dataset. BigQuery creates managed anonymous query results; no persistent destination was specified.

Connectivity: Google Cloud SDK 596.0.1 and bq 2.1.43 are installed. Authenticated `bq show` succeeded using the existing configured project. The dataset is in US; description says data updated 2019-09-19. Source metadata reported 366 daily tables, no missing days, 903,653 rows and 5,766,802,686 logical bytes (5.37 GiB). Metadata bytes describe storage, not each query's processed or billed volume. There is no immutable dataset release ID; retain query hashes, source range and run timestamps.

## Grains and event quality

Query 03 independently found 903,653 session rows, 714,167 distinct visitor IDs, 11,552 purchasing sessions and 12,115 reported transactions. The session composite `(fullVisitorId, visitId, date)` has no duplicates; visitor and visit IDs have no NULLs. No NULL hit numbers/times, duplicate hit numbers within sessions, negative hit offsets, backwards hit times in hit-number order or reported-hit-count/array-length differences were found. Session dates match session starts in America/Los_Angeles. The revised completeness checks confirm zero NULL dates, zero invalid dates, zero NULL session-start timestamps and zero incomplete date/start pairs.

There are 4,709 cases where visitId differs from visitStartTime. Do not equate these fields or derive dates from visitId; retain both. The checks establish a usable observed session/hit grain, not identity of real people across browsers/devices. No identity resolution is justified.

Actions observed: 0 (3,094,384 hits), 1 (445,760), 2 (362,607), 3 (121,427), 4 (16,946), 5 (88,019), 6 (24,532). Only action 6 has transaction revenue. Twenty-two checkout/action-5 hits have empty product arrays. Product arrays on action-0 or other browsing hits are not purchases. Use source action semantics and hit types rather than counting every product occurrence as sales.

## Independent purchase-rule evaluation

Provisional rule: `eCommerceAction.action_type = '6' AND transaction.transactionRevenue IS NOT NULL`.

Queries 04–06 validate this as a **revenue-bearing purchase-event reconstruction**, not proof of unique real-world orders. It produces 12,073 events, 9,996 buyers and a complete unique composite `(fullVisitorId, visitId, date, hitNumber)`: zero incomplete or duplicated keys. All events have non-NULL transaction IDs, positive revenue and USD currency; requiring revenue > 0 gives the same result in this snapshot. All revenue-bearing purchase hits have type PAGE, rather than TRANSACTION. A type=TRANSACTION filter would therefore fail on this sample. Of raw action-6 hits, 48 EVENT hits and 12,369 PAGE hits contain missing product quantities; candidate product rows do not. This localizes quantity incompleteness mainly to excluded instrumentation hits. No revenue-bearing hits occur outside action 6, so a revenue-only rule gives the same event count here.

Alternatives and reconciliation:

- Action 6 alone produces 24,532 hits and overcounts reported transactions by 12,417. IDs alone do not remove duplicate instrumentation safely.
- All hits contain a transaction ID, yet candidate events have only 11,515 distinct IDs. Per-session distinct-ID counting collapses even sessions reporting many transactions. Keep the event composite as the observed-event key; transactionId is a source attribute, not a global order key.
- The revenue-bearing rule reconstructs 12,073 of 12,115 reported transactions: short by 42 (0.35%). Thirty-seven purchasing sessions have no candidate event (35 report one transaction, one reports two, one reports four); another reports two and has one candidate. Thus 38 sessions fail count reconciliation, all dated 2016-08-08–2016-09-13. Query 12 retains nonidentifying details for investigation. The evidence supports missing financial payloads, not automatic invention of missing orders, prices or quantities.
- Requiring nonempty products loses one additional valid revenue-bearing event. Preserve it for event-level revenue and flag it as unavailable for SKU/basket analytics. It is not a zero-item real-world order established by this export.
- Positive revenue and complete products are sensitivity filters, not replacements for the source-preserving candidate rule. Retain all action-6 hits in a future source layer and store rule/version and quality flags on reconstructed events.

Repeated candidate IDs do not by themselves prove duplicate economic orders. Conversely, unique hit keys do not prove separate real-world purchases. Report event counts explicitly and expose count-reconciliation differences rather than claiming perfect orders.

## Financial quality and metric contracts

The [archived UA export schema](https://github.com/xlang-ai/Spider2/blob/main/spider2-snow/resource/documents/google_analytics_sample.ga_sessions.md) describes monetary fields as integer values scaled by 10^6. Divide monetary fields by 1,000,000; retain integer micros or fixed-precision NUMERIC during transformations. This is documentation-supported interpretation, not a conversion inferred solely from value magnitudes. Currency population and local/base comparisons are independently queried.

Candidate event revenue totals **$1,782,822.23**; summed product revenue is **$1,740,890.084195**, taxes **$134,961.37**, shipping **$233,744.50**. All candidate currencies are USD. There are no negative/zero candidate transaction revenues and no negative candidate product revenues. Purchased product rows have no NULL revenue, NULL quantities or nonpositive quantities; the empty basket has no rows, not a NULL-quantity product row. Taxes are NULL for 3,625 events and shipping for 113: do not silently treat missing values as economically zero.

Only 8,808 event product sums equal transaction revenue exactly. Another 1,518 differ by more than $0.01; one has no product sum. Requiring complete product-revenue, tax and shipping payloads yields zero reconciliations within one cent among 8,441 eligible events; 3,632 events are incomplete for this test. The earlier 107 apparent matches used COALESCE to impute missing tax/shipping as zero and must not be interpreted as valid financial reconciliations. Therefore neither “product sum equals transaction revenue” nor “product sum plus tax and shipping equals transaction revenue” is a safe universal contract. Do not force balancing adjustments or derive margin, net cash collections or refunds from these fields.

The recorded prices span $0.79–$250, with quantities 1–1,000. Product-revenue/extended-price ratios vary (median approximately 1.056), so a universal scale correction is not supported. All 36,744 purchased product rows fail the one-cent `productPrice × productQuantity = productRevenue` check. Treat recorded price as a source attribute until scale/value behavior is resolved; derive realized revenue per observed unit from productRevenue/quantity with an explicit label. This disagreement blocks presenting catalog price as a reconciled sales price.

Session totalTransactionRevenue is $1,780,149.23 versus $1,782,822.23 reconstructed from hits, a $2,673 difference across 350 sessions. The deprecated session transactionRevenue total is $1,540,071.24. Query 20 localizes all 350 differences to sessions with multiple candidate events: reconstructed sums exceed session totals in every such case; all 11,165 sessions with one candidate reconcile. The underlying collection/obfuscation mechanism is not established by this check. Keep these measures separate; neither should silently replace another. No refund records or action-7 hits were observed; absence of refund telemetry does not establish zero real refunds. Local and base transaction revenues agree wherever populated.

Reliable within stated limitations: observed sessions/hits, revenue-bearing purchase-event counts, recorded transaction revenue, recorded product revenue and quantities as separate measures. Conditional: buyer frequency and monetary segmentation under the reconstruction rule. Unsupported: audited gross/net revenue, profit, true LTV, actual returns rate, advertiser CAC/ROAS, inventory availability or unconstrained demand.

## Products, buyers and time series

Candidate events contain 36,744 product rows across 1,122 SKUs. No invalid/missing SKU values were found by the explicit NULL/empty/placeholder test. SKU identifiers are more stable than display labels: 170 have multiple names, 739 multiple categories, 959 multiple recorded prices; all product-row brands are unavailable. Price changes alone need not be defects. Use a documented as-of category/name strategy or a source-preserving attribute-history model; avoid choosing future labels in training features.

There are 1,161 repeat buyers among 9,996 observed buyers (**11.61%**). Multi-product means more than one distinct SKU on one reconstructed purchase event: **7,518 / 12,073 = 62.27%**. The missing-products event remains in that denominator. These are observed-window, pseudonymous-visitor metrics, not lifetime customer retention or household behavior. Olist's earlier 3.12% repeat and 3.28% multiproduct results use different data and status/grain definitions; comparison is indicative, not a controlled benchmark.

Raw category labels yield 21 category series, none active all 52 weeks (maximum 42); SKU-level category drift limits raw-label longitudinal comparisons. A canonical category mapping needs independent review before category forecasts. Complete-week analyses use Monday 2016-08-01 through Sunday 2017-07-30 (52 weeks), excluding July 31 and August 1. “SKU series over 52 weeks” means SKUs appearing somewhere in the window, not SKUs selling in all 52 weeks. Sparse weeks must be zero-filled only as observed-sales absence; source data does not establish whether an item was stocked or listed. Unknown quantities must never be filled with one. See query 14 for independently measured SKU/category coverage and query 08 for weekly event totals including boundary dates.

## Marketing and journeys

Source, medium, campaign and Ads identifier population are measured in query 09; GCLID values never leave BigQuery. Query 18 counts direct-source/none-medium/true-direct flags among sessions carrying usable GCLIDs. A retained GCLID on direct-labeled traffic can reflect acquisition persistence or collection/obfuscation behavior; it does not prove a new paid click, tagging fault or incremental sale. Do not rewrite channel labels based only on GCLID presence.

Query 10 reconstructs each purchase's observed 30-day journey using visitor linkage and session starts in the inclusive interval from purchase timestamp minus 30 days to purchase timestamp. Purchase timestamp is session start plus hit offset in milliseconds. It includes the current session, excludes future starts, and counts distinct `(visitId,date)` sessions and distinct medium labels. Multiple purchases in a session get separate windows. Visitors near the beginning of the dataset have left-censored histories; missing pre-window/cross-device touchpoints cannot be recovered. There are 1,176 purchases whose 30-day lookback extends before the Pacific observation boundary, `TIMESTAMP(DATE '2016-08-01', 'America/Los_Angeles')`. The revised LEFT JOIN finds zero purchases without matching touchpoints and zero without a purchase timestamp. The original UTC-boundary count was 1,171; Pacific-time alignment adds five censored purchases. The exact window and timestamp convention matter when comparing benchmarks.

These are observed site sessions and acquisition labels, not paid-ad exposure/click totals. Product impressions/clicks describe onsite merchandise interactions, while publisher metrics concern advertising monetization. Neither supplies advertiser spend. Missing/withheld campaign IDs cannot be replaced with campaign names as a universal advertising join key. First-touch, last-touch and linear allocation can illustrate observational credit assignment; none establishes causal lift or ROAS.

## Analytical feasibility and evaluation

| Use case | Assessment and evaluation |
|---|---|
| ABC-XYZ / ADI | Feasible for observed SKU revenue/units. Zero-fill complete weeks, document product availability assumptions, ABC thresholds, CV definition and ADI = observed periods/nonzero periods. Separate revenue and unit classifications; inspect sparse/new SKUs and sensitivity to category mapping. |
| RFM / segmentation | Feasible with visitor IDs and candidate events. Fixed as-of date, recency to last event, frequency of event composites, monetary recorded revenue; flag reconciliation failures. Test stability across time windows; do not describe visitors as resolved people or predict profit LTV. |
| Market basket | Promising given 7,518 multi-SKU events. Exclude empty products; deduplicate SKUs within event, report support/confidence/lift with minimum support. Time-held-out association evaluation, avoid treating browsing hits as basket lines. |
| Recommendations | Promising for purchase and behavior signals. Separate view/cart/purchase edges and weights. Compare popularity/category/co-purchase baselines with graph candidates using chronological recall@K/NDCG/coverage; handle unseen SKUs and visitor cold start. |
| Graph analytics | Strong demonstration of visitor-session-hit-product-category relationships. Preserve event provenance and time; avoid inflated parallel edges and popularity bias. No cross-device/real-person identity claims. |
| Marketing attribution | Limited descriptive 30-day observed-touchpoint allocation. Compare first/last/linear conventions and censoring sensitivity, validate allocation sums. No causal inference or ad-efficiency claims. |
| Purchase propensity | Feasible research experiment with pre-outcome session features. Define prediction time and horizon; exclude transaction/revenue, purchase hits, post-prediction engagement and leakage-prone session quality fields. Time splits, visitor-group sensitivity, PR-AUC/calibration and base-rate baseline. |
| Weekly forecasting | Limited SKU/category observed-sales experiment. Only 52 complete weeks, no inventory, lead times or reliable campaign spend. Rolling-origin holdouts and naive/Croston-style baselines; MAE, WAPE when denominator nonzero, bias and sparse-series coverage. Cannot validate annual seasonality robustly or infer lost demand. |

## Recommendation

**Google Merchandise Store is the selected primary source for a behavior-led portfolio MVP**, with source-preserving event reconstruction and explicit financial-quality flags. It offers materially stronger observed multiproduct-basket and shopper-behavior signals than Olist for graphs, funnels and propensity experiments. Olist remains the stronger separately profiled marketplace operations example with seller/order/delivery relationships. Do not fabricate joins between the sources.

Before implementation, accept the 42-transaction reconstruction gap and product/transaction reconciliation limits as documented contracts, choose revenue measures per analytical grain, and settle dataset reuse terms. The earlier discovery report links the official legacy sample limitations; public access does not establish unrestricted redistribution rights. Do not claim a commercial-use license from a documentation-page license. Advertising optimization, audited financial reporting and inventory planning remain out of scope without another authorized real source.

The appendices below contain the measured schema changes, marketing/journey summaries, benchmark comparison, findings and byte ledger from this run.

## Measured appendices

### Schema drift

| Field | Type | Tables | First | Last |
|---|---|---|---|---|
| clientId | STRING | 32 | ga_sessions_20170701 | ga_sessions_20170801 |
| hits.product.productCouponCode | STRING | 32 | ga_sessions_20170701 | ga_sessions_20170801 |

Full top-level type/nullability variants (including ARRAY/STRUCT shapes) are retained in query 19 output; the reference schema records explicit modes. Schema drift must be handled during ingestion rather than assuming every shard is identical.

### Weekly coverage

| Grain | Series in window | At least 26 active weeks | All 52 active weeks | Active series-weeks | Units | Product revenue |
|---|---|---|---|---|---|---|
| category | 21 | 16 | 0 | 690 | 233218 | 1720151.6943049992 |
| SKU | 1121 | 179 | 10 | 15462 | 233218 | 1720151.6943049987 |

### Marketing population and journey coverage

| Medium | Sessions |
|---|---|
| (none) | 371467 |
| referral | 262022 |
| organic | 234381 |
| affiliate | 16403 |
| cpc | 13079 |
| cpm | 6184 |
| (not set) | 117 |

Usable GCLID sessions: 21,561. Populated numeric campaign/ad-group/creative IDs: 0/0/0. Unset/empty/withheld campaign sessions: 875,599/903,653.

Journey metrics (final revised): `{"left_censored_purchases": "1176", "multi_medium_purchases": "1060", "multi_session_purchases": "6593", "purchases": "12073", "purchases_cpc_cpm": "595", "purchases_without_matching_touchpoints": "0", "purchases_without_timestamp": "0"}`.

### Additional financial and instrumentation checks

Query 11:

```json
[
  {
    "cross_session_ids": "0",
    "cross_visitor_ids": "0",
    "maximum_candidate_repetition": "25",
    "repeated_candidate_ids": "350",
    "repeated_raw_ids": "11548",
    "transaction_ids": "11552"
  }
]
```

Query 13:

```json
[
  {
    "action": "0",
    "currency": null,
    "hits": "1546846",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "0",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  },
  {
    "action": "0",
    "currency": "USD",
    "hits": "1547538",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "0",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  },
  {
    "action": "1",
    "currency": null,
    "hits": "445760",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "0",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  },
  {
    "action": "2",
    "currency": null,
    "hits": "362607",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "0",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  },
  {
    "action": "3",
    "currency": "USD",
    "hits": "121427",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "0",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  },
  {
    "action": "4",
    "currency": null,
    "hits": "16946",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "0",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  },
  {
    "action": "5",
    "currency": "USD",
    "hits": "88019",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "0",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  },
  {
    "action": "6",
    "currency": "USD",
    "hits": "24532",
    "local_base_missing_payload_pairs": "0",
    "local_product_refund_amount": null,
    "local_refund_amount": null,
    "local_refund_hits": "0",
    "local_revenue_hits": "12073",
    "local_vs_base_differences": "0",
    "negative_shipping": "0",
    "negative_tax": "0",
    "negative_transaction_revenue": "0",
    "product_refund_amount": null,
    "product_refund_rows": "0",
    "refund_amount": null,
    "refunds": "0"
  }
]
```

Query 17:

```json
[
  {
    "both_payloads_missing": "892138",
    "deprecated_session_revenue": "1540071.24",
    "null_safe_session_revenue_mismatches": "350",
    "reconstructed_revenue": "1782822.23",
    "reconstructed_without_reported_revenue": "0",
    "reported_without_reconstructed_revenue": "0",
    "session_revenue_mismatches": "350",
    "session_total_revenue": "1780149.23"
  }
]
```

Query 18:

```json
[
  {
    "detail": "{\"sessions\":21561,\"direct_source\":9851,\"none_medium\":9851,\"true_direct\":3770}",
    "kind": "gclid_direct"
  },
  {
    "detail": "{\"hit_type\":\"PAGE\",\"hits\":24484,\"revenue_hits\":12073,\"hits_missing_quantity\":12369}",
    "kind": "purchase_hit_types"
  },
  {
    "detail": "{\"hit_type\":\"EVENT\",\"hits\":48,\"revenue_hits\":0,\"hits_missing_quantity\":48}",
    "kind": "purchase_hit_types"
  },
  {
    "detail": "{\"purchases\":12073,\"incomplete_product_payloads\":1,\"within_cent\":10554,\"order_below_product\":121}",
    "kind": "product_reconciliation"
  },
  {
    "detail": "{\"min_price\":790000,\"max_price\":250000000,\"min_qty\":1,\"max_qty\":1000,\"revenue_to_extended_price_deciles\":[\"1.000037601\",\"1.006673273\",\"1.013954008\",\"1.024\",\"1.036861506\",\"1.055729676\",\"1.082290981\",\"1.121267212\",\"1.190186192\",\"1.351837373\",\"9.860759494\"]}",
    "kind": "price_scale"
  }
]
```

Query 16: 11,025 session/transaction groups have two action-6 hits but one revenue-bearing hit; product payloads differ. 1,183 of those groups share an offset and 9,842 have two offsets. Full grouped evidence is retained in `google-merchandise-profile-results/16_purchase_pairing.json`. Matching timestamps alone would therefore be an unsafe deduplication rule.

Query 20 groups session financial differences by reconstructed event count; see `google-merchandise-profile-results/20_financial_mismatches.json` for the diagnostic breakdown. Count agreement is insufficient to imply financial reconciliation.

### Benchmark comparison

| Measure | Reference | Independent | Difference |
|---|---|---|---|
| Daily tables | 366 | 366 | 0 |
| Sessions | 903653 | 903653 | 0 |
| Unique visitors | 714167 | 714167 | 0 |
| Purchasing sessions | 11552 | 11552 | 0 |
| Reported transactions | 12115 | 12115 | 0 |
| Raw purchase hits | 24532 | 24532 | 0 |
| Candidate purchase events | 12073 | 12073 | 0 |
| Unique buyers | 9996 | 9996 | 0 |
| Repeat buyers | 1161 | 1161 | 0 |
| Multi-product purchases | 7518 | 7518 | 0 |
| Mismatched purchasing sessions | 38 | 38 | 0 |
| SKU series in 52 complete weeks | 1121 | 1121 | 0 |
| Multi-session purchases | 6593 | 6593 | 0 |
| Multi-medium purchases | 1060 | 1060 | 0 |
| Purchases with CPC/CPM touchpoints | 595 | 595 | 0 |

Agreement does not prove economic correctness. The reference SKU-series count means presence anywhere in the 52-week window, not 52 active weeks; the full inclusive-date range contains 1,122 purchased SKUs. Raw action-6 hits and reconstructed events deliberately differ. The exact journey definition above reproduces the supplied benchmarks.

### Findings and handling

| Severity | Finding | Affected records | Recommended handling |
|---|---|---|---|
| High | Purchase instrumentation duplication | 24,532 action-6 hits vs 12,115 reported transactions | Retain raw hits; use flagged revenue-bearing events, not raw hit count |
| High | Unreconstructed transactions | 38 sessions; 42 reported transactions | Keep source totals separate; flag and exclude from reconciled event-only analyses, never synthesize |
| High | Repeated candidate transaction IDs | 350 IDs; maximum 25 events per ID | Use validated event composite; no global transaction-ID deduplication |
| High | Session/hit financial mismatch | 350 sessions; $2,673 aggregate difference | Retain both measures; do not claim reconciled accounting |
| Medium | Schema drift | 32 late shards add clientId and productCouponCode | Schema-aware ingest; preserve missing older fields |
| Medium | Missing purchase products | 1 of 12,073 events | Keep event revenue; exclude from product/basket inference |
| High | Order/product financial mismatch | 1,518 events differ by >$0.01; one product sum unavailable | Publish separate grain-specific recorded-revenue measures |
| High | Extended price disagreement | 36,744 product rows | Do not price sales with price×quantity; use recorded product revenue |
| Medium | Tax/shipping completeness | 3,625 NULL tax; 113 NULL shipping | Preserve NULL; no audited net-sales claim |
| Medium | Product attribute inconsistency | 170 multi-name; 739 multi-category SKUs; all 36,744 brands unavailable | As-of attributes, stable SKU identity, brand analysis unavailable |
| Medium | Visit ID differs from session start | 4,709 sessions | Retain distinct fields and date component |
| High | Advertising metrics incomplete | 0 populated numeric campaign/ad-group/creative IDs; spend unavailable | No ROAS/CAC/paid CTR; descriptive touchpoints only |
| Medium | GCLID on direct source | 9,851 sessions | Do not infer a new click or reassign source automatically |
| Medium | Left-censored journeys | 1176 purchases | Flag incomplete 30-day observation; report sensitivity |
| Medium | Limited annual history | 52 complete weeks | Simple baselines and rolling validation; no robust annual seasonality claim |
| Low | No observed session/hit key defects | 0 duplicate session keys/hit numbers and 0 NULL tested identifiers | Enforce these verified contracts during ingestion |

### Execution cost ledger

| Query | Estimated bytes | Processed bytes | Billed bytes | Status |
|---|---|---|---|---|
| 01_metadata.sql | 0 | 0 | 0 | DONE |
| 02_schema.sql | 10485760 | 10485760 | 10485760 | DONE |
| 03_sessions.sql | 5038386508 | 5038386508 | 5038407680 | DONE |
| 04_actions.sql | 2460486347 | 2460486347 | 2461007872 | DONE |
| 05_purchase_validation.sql | 2460578763 | 2460578763 | 2461007872 | DONE |
| 06_purchase_finance.sql | 2537920198 | 2537920198 | 2538602496 | DONE |
| 07_products.sql | 2469106417 | 2469106417 | 2469396480 | DONE |
| 08_buyers_weekly.sql | 40461472 | 40461472 | 40894464 | DONE |
| 09_marketing.sql | 29366851 | 29366851 | 30408704 | DONE |
| 10_journeys.sql | 129358140 | 129358140 | 130023424 | DONE |
| 11_transaction_repetition.sql | 48107156 | 48107156 | 48234496 | DONE |
| 12_mismatch_details.sql | 2561510796 | 2561510796 | 2561671168 | DONE |
| 13_refunds_currency.sql | 21725557 | 21725557 | 22020096 | DONE |
| 14_weekly_series.sql | 767329893 | 767329893 | 767557632 | DONE |
| 15_schema_differences.sql | 10485760 | 10485760 | 10485760 | DONE |
| 16_purchase_pairing.sql | 2528848834 | 2528848834 | 2529165312 | DONE |
| 17_revenue_reconciliation.sql | 12741849 | 12741849 | 13631488 | DONE |
| 18_quality_drilldowns.sql | 208648151 | 208648151 | 208666624 | DONE |
| 19_schema_modes.sql | 10485760 | 10485760 | 10485760 | DONE |
| 20_financial_mismatches.sql | 12998049 | 12998049 | 13631488 | DONE |

Total estimated bytes: 21359032261. Actual processed bytes: 21359032261. Actual billed bytes: 21365784576. Conservative cumulative accounting: 21365784576 bytes, within 50 GiB. Every executed query is below 10 GiB.

Initial connectivity dry run used COUNT(*) on one shard and estimated zero bytes; it was not executed. SQL compilation errors were caught by dry runs before execution and consumed no scanned-data budget. No job failures are hidden by zeroing reservations. Shell syntax, Python parse checks and `git diff --check` passed. Live execution validates SQL syntax; aggregate results remain subject to the source obfuscation and semantic limitations described above.

## Final hardening and profiler robustness status

The final SQL hardening verification is complete. Revised queries 03, 06, 07 and
08 had already completed; only pending revised queries 10, 12, 13, 14, 17, 18 and
20 were dry-run and executed in this final verification. No unchanged or previously
completed revised query was re-executed. Each new job was bound to the existing
project and US location, validated as a successful SELECT with complete billing
statistics, and persisted with a verified result checksum. Monetary aggregates use
fixed-precision NUMERIC; NULL payloads are separated from numerical differences.

The profiler now has an exclusive ledger lock, atomic durable writes, explicit
project binding, separate job/result persistence states, validated job accounting,
checksum-verified historical result storage and explicit metadata-only recovery.
Historical ledger entries were not reset or silently rewritten. Existing flat
results and the ledger were copied byte-for-byte to `legacy-before-robustness/`;
future hash changes retain per-job evidence under `history/`. Missing/corrupt
results block execution instead of triggering a paid rerun. Legacy entries without
result checksums require explicit recovery; expired anonymous results remain a
limitation, not permission to rerun automatically.

The earlier robustness review used mocked CLI tests and made no live BigQuery query
submissions. The final verification described below subsequently executed only the seven pending revised checks. The original 20-job cost table above describes the initial assessment;
`budget.json` is authoritative for the cumulative total including subsequent SQL
hardening. No commits, infrastructure or source-selection changes were made.

## Final revised-query verification

### Comparison with prior evidence

| Query | Final finding | Comparison / resolution |
|---|---|---|
| 03 (already completed) | 0 missing/invalid dates or missing session starts | Existing counts and session-grain conclusions unchanged; completeness now explicit. |
| 06 (already completed) | 0 complete-payload product + tax + shipping reconciliations; 3,632 incomplete | Replaces 107 matches based on zero-imputation; 8,808 exact product-only matches and 1,518 >cent differences unchanged. |
| 07 / 08 (already completed) | 1,122 full-window SKUs; 1,161 repeat buyers | Counts unchanged; monetary arithmetic uses NUMERIC. |
| 10 | 12,073 purchases; 0 unmatched touchpoint windows; 0 missing purchase timestamps | 6,593 multi-session, 1,060 multi-medium and 595 CPC/CPM journeys match benchmarks. Pacific boundary changes censoring from 1,171 to 1,176. |
| 12 | 38 mismatched purchasing sessions | Counts, dates, hit details and amounts unchanged; product-revenue sums now NUMERIC. |
| 13 | Hit-level and product-level base/local refund fields inspected across all hits | See all-action telemetry results below; missing refund payloads do not imply zero real returns. |
| 14 | 1,121 SKU and 21 raw category series in 52 complete weeks | Counts, units and active-week coverage unchanged; NUMERIC removes FLOAT64 accumulation artifacts. |
| 17 | 350 numerical mismatches; no one-sided missing session/hit revenue payloads | NULL-safe mismatch count remains 350; both-missing payloads are reported separately, not counted as numerical differences. |
| 18 | 1 incomplete product payload; 10,554 complete product sums within one cent | Product and GCLID diagnostics unchanged in substance; price ratios now NUMERIC. APPROX_QUANTILES deciles may vary and are not exact reconciliation benchmarks. |
| 20 | 37 purchasing sessions missing reconstructed and reported total-revenue payloads; 350 numerical differences | Both-missing payloads are explicit and distinct from mismatch counts; incomplete tax/shipping cannot pass the net-candidate check. |

The original benchmark table remains valid: no supplied benchmark count changed. The 1,171 censoring count was an earlier diagnostic, not one of the supplied benchmark targets.

### Refund and currency resolution

- refunds: 0.
- local_refund_hits: 0.
- product_refund_rows: 0.
- local_vs_base_differences: 0.
- local_base_missing_payload_pairs: 0.
- negative_transaction_revenue: 0.
- negative_tax: 0.
- negative_shipping: 0.

All hit-level and product-level base/local refund amounts remain NULL, rather than measured zero amounts. No observed refund telemetry is available to validate real returns or net revenue. The expanded all-hit scope does not change the dataset suitability recommendation.

### Final verification cost and provenance

| Revised query | Estimated bytes | Processed bytes | Billed bytes |
|---|---|---|---|
| 10_journeys.sql | 129358140 | 129358140 | 130023424 |
| 12_mismatch_details.sql | 2561510796 | 2561510796 | 2561671168 |
| 13_refunds_currency.sql | 21725557 | 21725557 | 22020096 |
| 14_weekly_series.sql | 767329893 | 767329893 | 767557632 |
| 17_revenue_reconciliation.sql | 12741849 | 12741849 | 13631488 |
| 18_quality_drilldowns.sql | 2504967341 | 2504967341 | 2505048064 |
| 20_financial_mismatches.sql | 12998049 | 12998049 | 13631488 |

Cumulative ledger: **31 completed jobs**, **37,455,538,481 processed bytes** (34.8832 GiB) and **37,466,669,056 billed bytes** (34.8936 GiB). Conservative cumulative accounting is 37,466,669,056 bytes, below 50 GiB. Every executed query is below 10 GiB. All original 24 ledger entries remain unchanged; seven entries were appended. The initial 20-job table above is historical, not the current cumulative total.

The seven new authoritative result files are under `google-merchandise-profile-results/history/<query-hash>/<job-id>.json`; paths, hashes, project IDs, estimates and actual billing are recorded in `budget.json`. Earlier flat results and the 24-entry ledger snapshot remain in `legacy-before-robustness/`. No prior evidence was reset.

### Final disposition

Final local checks verified that every current SQL hash has a completed ledger entry, all seven new historical result checksums match, all 24 prior ledger entries are unchanged, and the 10/50 GiB limits hold. All pending revised SQL verification items are resolved. NUMERIC arithmetic changes representation/rounding, not purchase, buyer or sales-coverage benchmarks. Corrected Pacific censoring and complete-payload financial reconciliation strengthen the limitations already documented: this remains conditionally suitable for behavior, baskets, graphs and observed-sales experiments; it remains unsuitable as a reconciled financial ledger, returns source or advertising-efficiency dataset. No source-selection, infrastructure, profiler-feature or commit changes were made.
