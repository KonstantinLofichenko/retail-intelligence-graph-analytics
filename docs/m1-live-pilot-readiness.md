# M1.3b readiness — single-user pilot

Historical readiness baseline. **Current status: M1.3b accepted**, with 9,918 sessions; see [actual pilot execution and preserved-budget evidence](m1-live-pilot-acceptance.md). The commands and authorization gates below record the pre-pilot plan, not instructions to rerun it. [M1.4a July preparation](m1-july-development-ingestion.md) contains the current adaptive settings and proposed separately budgeted next step. No commit/push during finalization. The platform-wide simplicity principle in PROJECT_CONTEXT.md takes precedence over earlier enterprise-style readiness gates.

## Essential checks

- Artificial REST responses verify documented `tables.get` and `tabledata.list` GET paths, bearer header, opaque page-token escaping, row limits and wire decoding. No client SDK/framework added.
- Actual ClickHouse HTTP adapter passes artificial-data loading, idempotency, schema rejection, active view and journal recovery checks against disposable local databases. Existing native-client integration is retained.
- Missing/corrupt publication JSON fails closed when server evidence exists; explicit `recover-publication` rebuilds it from the recognized server mapping only after retained manifests and stored payload hashes reconcile. Existing corrupt bytes are backed up privately. Unknown views/missing manifests require manual inspection, never guessed mapping or reset.
- Existing shared **2 GiB** response-body budget remains cumulative across the four dates, attempts, metadata, retries and resumptions. CLI cannot increase it beyond 2 GiB; the saved limit cannot change on resume. Unknown transfer outcomes remain reserved; a valid durable receipt can reconcile them. Without a receipt, stop for review rather than clearing the reservation. M0 query accounting is separate and unchanged.
- A small configurable per-response bound defaults to **16 MiB**, maximum 64 MiB. An 8 MiB artificial response verifies bounded reads. Reaching the bound conservatively stops completion; this is a body-buffer cap, not an exact Python RSS limit. Start with 100 rows per page to avoid large nested pages.

## Acceptable limitations / deferred work

For this trusted single-user pilot, reuse `retail_admin` via its private client file. No additional services, role framework or database-wide drop permissions are required. Two local writer/reader account files created during the interrupted broader preparation are retained unchanged, but are not used by the simplified pilot. No existing credential is rotated or deleted. Separate least-privilege consumer access is deferred until another reader actually needs it; do not share the admin account.

Source metadata checks are not a frozen multi-day snapshot. HTTP interoperability against BigQuery remains unproven until an authorized pilot. No automatic retry loops, token refresh, distributed publication, exhaustive fault testing or new orchestration is added. Private manifests and the active view must stay together; published data is treated as immutable. Budget counts response-body bytes read, not headers/TLS, bytes buffered by the network stack or monetary billing. Page JSON/base64/decoding can allocate several times the per-response body size. No source-specific financial mart is certified by transport integrity.

The existing schema is checked before insert, without migrations. Live rows must still pass same-date source/landing/Bronze count and payload checks; known M0 financial differences remain quality flags. Move next toward Silver/Gold, not another ingestion-framework redesign.

## Owner actions before authorization

1. Review the [accepted source terms](../reports/m0-source-selection.md): dataset listing references [Google Terms](https://policies.google.com/terms); public query/viewer access is not unrestricted redistribution permission. Confirm private local use; raw data stays ignored. No redistribution clearance is claimed.
2. Confirm an existing authorized Google identity/project and access to the already available BigQuery API. REST metadata needs `bigquery.tables.get`; row reads need `bigquery.tables.getData`. A short-lived token with BigQuery read-only or cloud-platform scope is needed. No new project, billing change, key, API enablement or role grant is performed automatically.
3. Approve only the dates below and the existing cumulative 2 GiB body ceiling. Confirm applicable costs/quotas for the identity and access route. Standard REST table reads submit no SELECT/query job; no Storage Read API, GCS export or bucket is used. Do not equate that with a guarantee of no account/network charges. See [pricing](https://cloud.google.com/bigquery/pricing) and the [REST contract](https://docs.cloud.google.com/bigquery/docs/reference/rest/v2/tabledata/list).
4. Give explicit approval to begin M1.3b.2. The commands below are instructions, **not executed steps**. Existing local credentials and evidence must be backed up privately; never print tokens/passwords or clear the budget.

## Exact manual commands — only after explicit approval

Run from the repository root in one shell. This block does not enable APIs, create resources or change Google configuration. The owner supplies their existing project ID privately. `gcloud auth print-access-token` accesses Google credentials, so it must not be run before approval. Refresh only the short-lived token file if necessary; reuse the same attempts and budget.

```sh
set -e
umask 077
mkdir -p private/ingestion private/google
# Replace this placeholder with your existing authorized project, locally only.
export RETAIL_GCP_PROJECT='YOUR_EXISTING_PROJECT'
gcloud --project="$RETAIL_GCP_PROJECT" auth print-access-token \
  > private/google/pilot-access-token.txt
chmod 600 private/google/pilot-access-token.txt
```

This machine already has an empty active view from readiness preparation. Initialize/reconcile its local journal without source access (the zero attempt is only a required CLI placeholder; it does not extract anything):

```sh
python3 -m ingestion.cli recover-publication \
  --attempt 00000000000000000000000000000000 \
  --allow-network --client-config private/clickhouse/client.xml
```

If that fails, stop and inspect. Do not delete the view, journal, attempts or shared budget to force progress. Existing nonempty mappings require their original validated landing manifests.

Run the four complete dates **sequentially**, stopping on any failure. The fixed IDs make rerunning this block resume/reverify rather than create fresh attempts. If any ID is already bound to another specification, stop; never overwrite it.

```sh
for day in 20170630 20170701 20160808 20170801; do
  attempt="000000000000000000000000${day}"
  python3 -m ingestion.cli extract \
    --attempt "$attempt" --table "ga_sessions_${day}" \
    --page-size 100 --max-response-bytes 16777216 \
    --max-bytes 2147483648 \
    --allow-network --token-file private/google/pilot-access-token.txt
  python3 -m ingestion.cli load \
    --attempt "$attempt" \
    --allow-network --client-config private/clickhouse/client.xml
done
```

No reset between dates. Any failed/expired token request may leave an uncertain reservation; stop and review the private receipt/budget before another source request. If a body-size boundary stops extraction, keep evidence and review a smaller-page new attempt or specifically approved response-cap adjustment; do not increase the pilot budget. This CLI intentionally has no reset/override command.

Local validation after the approved pilot:

```sh
scripts/clickhouse.sh sql --query "SELECT source_table, count() FROM bronze.ga_sessions_active GROUP BY source_table ORDER BY source_table"
scripts/clickhouse.sh sql --query "SELECT countIf(payload_hash != lower(hex(SHA256(payload)))) FROM bronze.ga_sessions_active"
```

Compare per-day counts with each private manifest's source numRows and landed/verified row counts. The second query must return zero. Do not export source rows or private manifests into reports/Git. These checks complement the loader's hashes/counts, not the later Silver business reconciliation.

## Verification commands

```sh
RETAIL_CLICKHOUSE_INTEGRATION=0 PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests -v
RETAIL_CLICKHOUSE_INTEGRATION=1 PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests -p '*integration.py' -v
git diff --check
```

Expected final evidence: 41 discovered tests, 39 pass and two integration skips in default mode; both explicitly enabled local integrations pass. All test source responses are artificial; temporary integration databases are removed. Live source behavior remains an authorization-gated pilot finding, not something inferred from these tests.
