# M1.4a — Adaptive monthly ingestion usage

Implementation snapshot: explicit June/July 2017 monthly scopes, separate budgets and standard-library logging. Final aggregate Bronze acceptance and the initial Silver scope are separate documentation; no Silver model or full historical ingestion is implemented here.

## Extraction and recovery

New daily attempts default to **500 rows**, unless `--page-size` explicitly overrides them. At a **64 MiB** capped response, preserve/charge that raw receipt and reduce through **500 → 250 → 100 → 50 → 25 → 10 → 5 → 1** at the last committed pagination token. An explicit 1,000-row start reduces first to 500. A capped single-row body stops for review. A body exactly at the ceiling is conservatively incomplete. Do not retry HTTP errors, timeouts, parse/schema/count failures or exhausted/uncertain budgets automatically.

Every successful immutable page retains its response bytes/hash, requested size and token linkage. The initial page size remains in the manifest; the adaptive current size and reductions are checkpointed separately. Resume keeps both saved sizes even if today's default or CLI argument changes. Completed days validate and return without source reads. New attempts are not an excuse to reset or evade a budget. Keep original IDs and evidence.

## Separate accounting and publication

`--budget-scope pilot` retains the four approved pilot dates and original 2 GiB ledger. `--budget-scope july2017` permits July 1–31 with a separate ledger/receipt directory under `private/ingestion/budget-july2017/`; `--budget-scope june2017` permits June 1–30 under `private/ingestion/budget-june2017/`. Each approved monthly scope has a fixed 16 GiB maximum. Attempts and the publication journal remain shared under `private/ingestion/`, allowing pilot June 30 and July 1 reuse. An incomplete attempt cannot switch scopes.

The existing root lock serializes accounting and attempt operations. Ledger deletion beside evidence fails closed, saved limits cannot change on resume and uncertain requests remain reserved. Every metadata, successful and capped-body transfer is charged by actual bytes read, before any adaptation. Response bytes exclude headers/TLS and are not monetary billing. No ledger reset/increase or additional cloud resource is performed.

## Logging

Python logging defaults to INFO with timestamp, severity and message on stderr; stdout summaries are unchanged. Table/expected rows, committed-page progress, percentage, size/bytes, elapsed time, cap reductions, cumulative budget and completion/validation are logged. External error text and tracebacks are omitted where they could expose tokens/records. Keep any retained logs in ignored private storage. No logging dependency or monitoring service is added.

## Exact monthly commands

Live operation requires explicit approval for that date scope and budget, a private short-lived token from the existing authenticated project and the private local ClickHouse configuration. Do not enable billing/APIs/IAM or run these as an offline check. The retained July 1–5 IDs differ from July 6–31; reuse them rather than creating duplicate attempts.

```sh
set -e
umask 077
for day in 201707{01..31}; do
  if [ "$day" -le 20170705 ]; then
    attempt="000000000000000000000000${day}"
  else
    attempt="200000000000000000000000${day}"
  fi
  python3 -m ingestion.cli extract \
    --attempt "$attempt" --table "ga_sessions_${day}" \
    --page-size 500 --max-response-bytes 67108864 \
    --budget-scope july2017 --max-bytes 17179869184 \
    --allow-network --token-file private/google/pilot-access-token.txt
  python3 -m ingestion.cli load \
    --attempt "$attempt" \
    --allow-network --client-config private/clickhouse/client.xml
done
```

For June use `june2017`, June 1–30 and the retained June attempt IDs (June 30 is the pilot ID). Stop on the first failure; never restart the day under a new ID without explicit review. Source metadata stability is not a frozen monthly snapshot. Published payloads remain immutable and consumers use the active view. See [offline contract](m1-offline-ingestion.md) and [pilot acceptance](m1-live-pilot-acceptance.md).

## Development strategy

Load a representative real subset, validate Bronze → Silver → Gold and representative analytics/graph/BI/governed-answer paths, then separately approve full historical backfill. Preserve M0 metric contracts and source-use restrictions. Evaluate SQLFluff in the future dbt workflow; no transformation implementation or new infrastructure is included here.
