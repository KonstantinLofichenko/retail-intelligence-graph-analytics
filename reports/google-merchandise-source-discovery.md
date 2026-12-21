# M0 — Google Merchandise Store source discovery

**Historical discovery snapshot.** Later authenticated profiling supersedes the access limitation and broad Ads-field assumptions below. See the [final assessment](google-merchandise-m0-assessment.md) and [accepted primary-source decision](m0-source-selection.md).

Discovery date: 2026-12-21. Target: `bigquery-public-data.google_analytics_sample` (Universal Analytics / GA360).

**Recommendation:** retain Olist as the currently profiled primary source. GA360 is a promising alternative for shopper behavior, conversion funnels and browsing graphs, but access and data-quality profiling remain incomplete. It does not establish availability of usable advertising spend or Google Ads performance data.

## Verified local environment and access

| Check | Actual result |
|---|---|
| `command -v bq`, `command -v gcloud` | Neither on PATH |
| Common gcloud executable locations | Absent under `/opt/homebrew/bin`, `/usr/local/bin` and `~/google-cloud-sdk/bin` |
| Python `google.cloud.bigquery` | Unavailable |
| `GOOGLE_APPLICATION_CREDENTIALS`, `CLOUDSDK_CONFIG` | Unset |
| `GOOGLE_CLOUD_PROJECT`, `GCLOUD_PROJECT` | Unset |
| Default `~/.config/gcloud/credentials.db` | Absent |
| Default application-default credentials JSON and default gcloud configuration | Absent |
| Available connected BigQuery tools | None found |
| Unauthenticated REST table listing | HTTP 401, `UNAUTHENTICATED`, `CREDENTIALS_MISSING` |

Credential checks tested presence only; no credential contents or account identifiers were read or printed. These checks cover standard local locations, not every possible authentication mechanism or browser session.

The metadata request was:

```sh
curl -sS --max-time 20 -w '\nHTTP %{http_code}\n' \
  'https://bigquery.googleapis.com/bigquery/v2/projects/bigquery-public-data/datasets/google_analytics_sample/tables?maxResults=1'
```

The sandbox first returned a DNS-resolution failure. The permitted network retry reached BigQuery and returned 401. Thus network reachability is verified, but authenticated access to this dataset is **not verified**. A public dataset still requires an authenticated client for this API. No source-data scan, query job or dry run was submitted. No tools were installed, sign-in initiated, resources created, APIs enabled or billing enabled. No dataset rows were downloaded. Existing Olist files and profiling code were left unchanged.

## Source scope, tables and volume

Google documents this as obfuscated Merchandise Store session, traffic and transaction data, with an example query window of **2016-08-01 through 2017-08-01**. This is a documented window, not a locally measured minimum/maximum. See the [official legacy sample guide](https://support.google.com/analytics/answer/7586738?hl=en).

| Property | Discovery status |
|---|---|
| Daily table family | Documented `ga_sessions_YYYYMMDD`; official example `ga_sessions_20170101` |
| Live full table inventory, types and continuity | Blocked by authentication |
| Exact live table count | Not measured |
| Exact total rows | Not measured; nested hit/product counts are separate quantities |
| Logical/physical storage bytes | Not measured |
| Query bytes / dry-run estimate | Not measured |
| Dataset location / creation / last modification | Not verified through metadata |

A [secondary catalog](https://mastheadata.com/bigquery/public-datasets/google-analytics-sample) reports 369 tables, 904,386 rows and approximately 5.4 GiB, measured 2026-11-23. Treat these strictly as unverified orientation figures. Do not equate total table count with daily session-shard count; auxiliary tables must be inventoried separately. No current source version or immutable snapshot was established.

This is the legacy Universal Analytics dataset. The [GA4 sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) is a different dataset and must not be substituted. The former UA schema help URL now redirects to GA4 schema documentation; that redirect cannot validate the GA360 schema.

## Nested schema: reference findings, pending live verification

A [published schema inspection](https://wikidocs.net/blog/@ylog/118/) shows the following UA structure. This is secondary evidence, not a schema fetched in this session:

| Area | Expected fields / structure |
|---|---|
| Session totals | `totals`: transactions, pageviews, hits, revenue |
| Acquisition | `trafficSource`: source, medium, campaign, keyword, adContent |
| Google Ads | `trafficSource.adwordsClickInfo`: campaignId, adGroupId, creativeId, customerId, gclId |
| Behavior | Repeated `hits`, with hitNumber, time, page and event records |
| Transactions | `hits.transaction`: transactionId, revenue, tax, shipping, currencyCode |
| Products | Repeated `hits.product`: productSKU, name/category, price, quantity, revenue, isImpression, isClick |
| Ecommerce funnel | `hits.eCommerceAction`: action_type, step |
| Promotions | Repeated `hits.promotion` and promotionActionInfo |
| Publisher advertising | `hits.publisher`: DFP clicks, impressions and revenue fields |

Identity candidates for later metadata validation are `fullVisitorId` (STRING), `visitId`, `visitNumber`, `visitStartTime` (INTEGER) and `date` (STRING). The official sample guide confirms obfuscation of fullVisitorId and removal of clientId. Preserve visitor identifiers as strings. Test a visitor + visitId + date/session-start composite before declaring a session key; visitId alone should not be assumed globally unique.

Flattening hits changes row grain; flattening products changes it again. Aggregate session measures separately to prevent duplicated sessions/revenue. Products in browsing hits are not necessarily purchased products. Later profiling must distinguish product impressions, detail views, carts and purchases, then check transaction and SKU consistency. Verify monetary units and currency semantics before aggregation; do not sum session, transaction and product revenue together.

## Are advertising fields actually usable?

**Google explicitly says adWordsClickInfo is removed in this sample.** It also documents placeholder strings and NULL integer values for withheld fields. A field in an export schema does not prove that the sample contains usable values. This overrides any inference from Google's broad [launch announcement](https://blog.google/products/marketingplatform/analytics/introducing-google-analytics-sample/) that Google Ads data can be queried. The [sample-specific limitations](https://support.google.com/analytics/answer/7586738?hl=en) are the stronger evidence.

| Requirement | Finding | Implication |
|---|---|---|
| Advertising expenditure | No verified usable advertiser-cost field or separate spend table | Cannot calculate CAC or ROAS |
| Paid-ad impressions | No verified usable paid-media exposure totals | Product impressions measure onsite merchandising; publisher impressions measure inventory monetization |
| Paid-ad clicks | Google Ads click details removed per documentation; no verified aggregate advertiser click totals | Sessions and product clicks cannot substitute for paid-ad clicks |
| Campaign identifiers | Schema reference lists numeric Ads IDs, but removed click details make usable IDs unsupported | Do not assume a campaign-to-spend join is possible |
| Campaign labels and channels | Source/medium/campaign fields are reference-schema candidates; official guide confirms traffic-source information | Actual label coverage, placeholders and granularity require profiling |
| Promotion IDs | Onsite promotional fields are schema candidates | They are not external advertising campaign IDs |

No local query measured field population, distinct campaigns or channel counts. Consequently this report does not claim that every advertising-related column is physically absent, nor that any is populated. CPC, CPM, CTR and ROAS need independently verified advertiser denominators and cost data.

## Read-only reproduction plan after access exists

Use an **existing authorized project** with BigQuery already available. Do not create a project, enable an API or billing as part of this discovery. The [public-dataset guide](https://docs.cloud.google.com/bigquery/public-data) explains project requirements, query charging and possible organization access restrictions. Free-tier eligibility is not a guarantee of zero cost.

First run metadata-only commands; `bq show` does not scan table rows:

```sh
bq show --format=prettyjson bigquery-public-data:google_analytics_sample
bq ls --max_results=1000 --format=prettyjson bigquery-public-data:google_analytics_sample
bq show --format=prettyjson bigquery-public-data:google_analytics_sample.ga_sessions_20170101
bq show --schema --format=prettyjson bigquery-public-data:google_analytics_sample.ga_sessions_20170101
```

Check pagination and enumerate **every** table, retaining table type, schema, numRows, numBytes, creation and modification times. Sum row counts/bytes only over the intended daily base tables; report auxiliary tables separately. Record the dataset location from the first command. Compare first/middle/last shard schemas, including field modes, before generating scans.

Then use metadata SQL (substitute the actual discovered location in the client). The following queries are prepared, **not executed**:

```sql
-- Full inventory; distinguish shards from other tables.
SELECT table_name, table_type, creation_time
FROM `bigquery-public-data.google_analytics_sample.INFORMATION_SCHEMA.TABLES`
ORDER BY table_name;

-- Metadata row counts and logical size, not product/hit counts.
SELECT table_id, row_count, size_bytes, last_modified_time
FROM `bigquery-public-data.google_analytics_sample.__TABLES__`
WHERE REGEXP_CONTAINS(table_id, r'^ga_sessions_[0-9]{8}$')
ORDER BY table_id;

-- Nested paths and types; use bq show for complete REPEATED/NULLABLE modes.
SELECT table_name, column_name, field_path, data_type
FROM `bigquery-public-data.google_analytics_sample.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS`
WHERE table_name = 'ga_sessions_20170101'
ORDER BY field_path;
```

For every subsequent query, dry-run the **exact** SQL first and record estimated bytes. Only execute after reviewing the estimate and applying a maximum-bytes-billed cap. Example CLI pattern, with placeholders deliberately requiring an existing project and verified location:

```sh
bq --project_id=EXISTING_PROJECT --location=VERIFIED_LOCATION query \
  --use_legacy_sql=false --dry_run < query.sql
# Later, only after reviewing the estimate:
bq --project_id=EXISTING_PROJECT --location=VERIFIED_LOCATION query \
  --use_legacy_sql=false --maximum_bytes_billed=100000000 < query.sql
```

A useful first scan, only after schema validation, is one fixed daily shard:

```sql
SELECT COUNT(*) AS session_rows,
       COUNTIF(fullVisitorId IS NULL) AS missing_visitor,
       COUNTIF(totals.transactions > 0) AS purchasing_session_rows,
       COUNTIF(trafficSource.campaign IS NOT NULL
         AND trafficSource.campaign NOT IN
           ('', '(not set)', 'Not available in demo dataset')) AS campaign_label_rows
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_20170101`;
```

The illustrative 100 MB cap is a ceiling, not an estimate; reject or narrow the query if its dry run exceeds it. A LIMIT does not reliably reduce bytes scanned. Add confirmed Ads-ID NULL/placeholder counts only after checking paths in live metadata. For multi-day queries, use constant `_TABLE_SUFFIX` bounds and exact shard naming to avoid unintended tables.

## Usage conditions and detailed-profiling recommendation

The official legacy guide permits viewer queries/reporting and describes obfuscation; it does not supply an explicit dataset redistribution license. The documentation page's own copyright or code license must not be treated as a dataset license. Before redistributing extracts or commercial use, inspect dataset/Marketplace terms and applicable [Google Cloud terms](https://cloud.google.com/terms); licensing remains unresolved here. Public access alone does not establish unrestricted reuse. Record metadata timestamps and a discovery manifest because no immutable source version was verified. Avoid publishing raw visitor identifiers or attempts to identify visitors.

Once an existing authenticated environment is available, prioritize:

1. Complete table inventory, row/storage totals, daily coverage, schema drift and withheld-field coverage.
2. Session-key uniqueness, visitor recurrence, transaction deduplication and refunds/revenue reconciliation.
3. Purchased-SKU basket sizes versus browsing/click coverage, and time-based recommendation validation.
4. Weekly purchased units and revenue by SKU/category, history density and forecast holdouts. Roughly one documented year limits annual-seasonality validation.
5. Source/medium/campaign completeness and any genuinely usable Ads fields. Require a separate real advertising source if costs and external exposure totals remain unavailable.

GA360 could improve behavioral graph and shopper-funnel scope relative to Olist. It is not yet a verified replacement, and its documented removal of Ads click details makes it unsuitable as the sole source for advertising-efficiency analytics. The access limitation blocks exact row/volume results and live population checks; those remain explicit follow-up work rather than inferred findings.
