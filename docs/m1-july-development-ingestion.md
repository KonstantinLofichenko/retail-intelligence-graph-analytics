# M1.4a — July 2017 development subset

**Final development scope:** retain all 63 published Bronze dates / 140,761 sessions; initial Silver uses June–July 2017 only (61 dates / 135,390 sessions). See [final independent acceptance](m1-bronze-ingestion-acceptance.md). Monthly execution details below are retained for reproducibility.


Prepared and completed 2026-12-22. **July ingestion is accepted: 31 daily tables and 71,812 sessions.** See [actual results and budget reconciliation](m1-july-ingestion-acceptance.md). The pre-run estimates below are retained for comparison. The separately approved June extension uses its own ledger and reuses June 30; no full historical backfill is authorized.

## Strategy and implementation

For historical data ingestion, first load a representative subset of real data, develop and validate the complete end-to-end pipeline, and only then perform the full historical backfill.

July 1–31, 2017 is the selected and loaded development period. It provides a contiguous month for session/hit/product transformations and analytical demonstrations. Retain the pre-July and August pilot days as schema/edge-case regression evidence. A month cannot establish annual seasonality, 52-week XYZ/ADI/forecast reliability or complete 30-day preceding journeys for early July; those evaluations follow backfill. M0 metric contracts and NULL/reconciliation flags still apply.

The existing CLI now starts new daily extraction at **500 rows** unless explicitly overridden by `--page-size`, with a **64 MiB** response ceiling. On a capped page body it retains the compressed receipt, charges the actual body bytes, and reduces **500 → 250 → 100 → 50 → 25 → 10 → 5 → 1**, keeping the last committed pagination token. Successful pages stay immutable. The current smaller size is checkpointed and used for the rest of that day and on resume; a new day starts at 500 unless explicitly overridden. At one row, another capped body stops for review. A body exactly at the cap is conservatively considered incomplete. No retry is performed for HTTP errors, timeouts, JSON/schema/count failures or exhausted/uncertain budgets. A server rejection before a readable body remains an unrelated error, not an adaptive trigger.

Incomplete attempts retain their saved initial `page_size` and last `current_page_size`, regardless of a different current default or CLI override. Reduction records are separate manifest fields; successful page envelopes/entries record requested size. `--page-size` controls new attempts only; it never changes a saved attempt on resume. Old incomplete attempts are not silently converted or reset. Completed attempts validate local artifacts and can be reused regardless of requested initial size/scope, without source access. July 1 reuses its accepted pilot attempt; `load` revalidates stored payloads and preserves the multi-day active mapping.

A small `--budget-scope july2017` option shares existing attempts/publication but stores a separate ledger and receipts under `private/ingestion/budget-july2017/`. New monthly attempts bind to that scope; an incomplete attempt cannot switch ledgers. The same root lock serializes accounting. Missing ledgers beside scoped evidence fail closed, saved limits cannot change on resume, and uncertain transfers remain reserved. The pilot ledger and M0 ledger are never reset or merged. No new service, scheduler or ingestion framework is added.

## Pre-run transfer and time estimates (historical)

Pilot accepted raw page bodies: 202,208,061 (June 30), 161,372,174 (July 1), 447,524,954 (August 8), 243,004,171 (August 1) bytes. Excluding already accepted July 1, **30 days** remain:

- Point estimate: `30 × (1,054,109,360 / 4) / 2^30` = **7.36 GiB** of successful page bodies.
- Daily low/high extrapolation: **4.51–12.50 GiB**. This is a four-day sizing heuristic, not a statistical interval or a verified July size. Days and nested hit counts differ substantially.
- Each rejected capped response adds 64 MiB; seven reductions from the default 500 rows on each of 30 days would add **13.125 GiB**, beyond successful bodies. Metadata is also charged. The proposed cap is a stop limit, not a completion guarantee; a single huge row may still block a day.
- The two 10-row accepted runs averaged 408.844 seconds per day including load/checks: `30 × 408.844 / 60` = **204.4 minutes**. Plan roughly **2–4 hours** with adaptive pagination, depending on page reductions, latency and local verification; larger-page days may reduce this. No throughput guarantee.
- Propose a separate **16 GiB (17,179,869,184-byte)** monthly response-body budget. This proposal was subsequently approved and used; see the acceptance report for actual consumption. The CLI enforces a 16 GiB maximum for this scope and the existing 2 GiB pilot maximum. Never increase/reset a ledger automatically. If the month exceeds this allowance, stop and review actual evidence.

Raw response compression is only local storage optimization. Accepted page compression averaged about 4.2% of raw bodies; receipts duplicate storage and rejected responses add more. Monetary charges are not inferred from body bytes or from public dataset access.

## Exact commands — deliberate reuse of accepted July data

All July dates are now accepted. These commands use the actual retained attempt IDs to validate/reuse their local data, without source downloads. Run deliberately from the repository root; do not generate fresh IDs to repeat a completed date. No API enabling, billing/IAM change or persistent GCP resource is required by these commands. Renew only the private short-lived token using the already documented owner process; never print it. Do not execute this block as an offline verification step.

```sh
set -e
umask 077
for day in 201707{01..31}; do
  if [ "$day" -le 20170705 ]; then
    # July 1–5 were completed before the sequential completion run.
    attempt="000000000000000000000000${day}"
  else
    # July 6–31 use the retained monthly attempt IDs.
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

This explicit Bash/Zsh date loop is inclusive July 1–31; no wildcard source query is used. It stops on the first failure. Repeating it deliberately reuses completed local days, revalidates loads and resumes incomplete monthly attempts; it does not refresh credentials or clear uncertain reservations. Keep every accepted day, previous pilot artifact and ledger.

After an authorized run, use the existing aggregate count/hash and source/landing/ClickHouse acceptance checks. Business consumers use the active view. Next develop Silver projections and Gold marts with dbt/SQLFluff evaluation, demonstrate M2 analytics and M3–M5 graph/BI/governed-answer paths on the subset, and validate grains, financial flags, idempotency and business correctness. **Only after successful end-to-end validation should full historical backfill be sized, separately budgeted and authorized.** Do not expand infrastructure to implement this preparation.


## Offline verification and remaining gate

2026-12-22: complete offline discovery **46 tests: 44 passed, two opt-in integrations skipped**. Both existing local ClickHouse artificial-data integrations were explicitly enabled and **passed (2/2)** against disposable databases. Five essential new regression tests cover same-token reductions/checkpoint recovery with immutable pages and exact receipt accounting, the full ladder/single-row stop, no adaptive retry at a budget boundary, no retry of unrelated errors, and separate monthly accounting/completed-day reuse/deletion protection. Whitespace checks pass. No BigQuery call, Google credential access, monthly ledger creation, infrastructure startup, commit or push occurred during preparation.

Adaptive behavior passed artificial-response coverage and was subsequently exercised successfully during authorized July ingestion. If a smaller `maxResults` is rejected with a retained page token, the request fails closed rather than restarting or silently discarding pages. Token expiry, source changes and unusually large single rows remain explicit stop conditions. July transfer and its 16 GiB budget were explicitly authorized; the accepted run used 8,819,543,180 bytes. No additional transfer is authorized by this guide. The source-use/redistribution uncertainty and M0 financial limitations remain unchanged.


## Execution logging

The CLI uses Python standard-library logging at INFO by default, with timestamp, severity and message on **stderr**. Existing stdout summaries are unchanged. Logs include the daily table and expected rows, each committed page's one-based number/requested size, cumulative rows/percentage, raw response-body bytes and elapsed seconds for the current invocation. Adaptive reductions are WARNING messages; transfer-budget consumption includes metadata and rejected capped bodies. Extraction, landing validation, Bronze hash/count validation, loading and publication completions are reported. External error details/tracebacks are omitted because they can contain sensitive URLs or payloads; fixed ingestion errors include their reason. No credentials, pagination tokens or raw records are logged. No file sink or monitoring service is configured; any manually retained execution logs belong outside Git under ignored private storage.


Logging verification: one focused artificial-data regression checks progress fields, reductions, validation/loading/publication messages, stderr/INFO configuration and exclusion of sensitive record/token/external-error text. Updated default discovery: **47 tests, 45 passed, two intentional integration skips**. No source requests or ledger writes were needed.


## Page-size optimization

The owner reported successful manual runs at 100, 200 and 500 initial rows, with 19, 11 and 4 pages respectively and no reductions. These involved different session counts/days, so they are sizing observations rather than a controlled benchmark. The confirmed new default is **500**; an explicit 1,000-row override is supported and, if capped, reduces first to 500. The 64 MiB ceiling and pilot/July budget limits remain unchanged. Resume always retains saved initial/adaptive sizes, even when today's default or supplied `--page-size` differs. No landing file is rewritten to adopt a new default.

Manual July 5 reuse with its actual completed attempt ID. The 500-row option applies only to new attempts; this existing initial-1,000/current-100 attempt retains its saved sizes and makes no source request:

```sh
python3 -m ingestion.cli extract \
  --attempt 00000000000000000000000020170705 \
  --table ga_sessions_20170705 --page-size 500 \
  --max-response-bytes 67108864 \
  --budget-scope july2017 --max-bytes 17179869184 \
  --allow-network --token-file private/google/pilot-access-token.txt
```

If this attempt already exists, its saved sizes take precedence; complete attempts validate/reuse their local data without a source read. Default-page optimization verification reuses existing ingestion tests and the adaptive regression suite, including both the 500-row default and 1,000-row override ladders plus resume of an older initial-100/current-10 checkpoint. No live request, data/ledger modification, commit or push accompanies this change.
