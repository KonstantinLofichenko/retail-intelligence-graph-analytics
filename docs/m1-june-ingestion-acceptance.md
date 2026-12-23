# June 2017 ingestion — accepted extension

**Final M1.4a roll-up:** [Independent SQL acceptance and confirmed Silver boundary](m1-bronze-ingestion-acceptance.md) records 63 published dates / 140,761 active sessions, no duplicate technical row identifiers, zero invalid hashes, and passed active-attempt/schema consistency. All Bronze is retained; initial Silver is June–July 2017 only (135,390 sessions). The execution measurements below remain historical acceptance snapshots.


Completed 2026-12-22 following explicit June authorization and approval of a **separate 16 GiB response-body budget**. **All 30 June dates, 63,578 sessions, are validated and published.** June 30 was reused from the accepted pilot; only June 1–29 were extracted and loaded during this run. July remains the original development subset, now supplemented by the explicitly approved June extension. No full historical backfill is authorized.

## Results

| Measure | Verified result |
|---|---|
| Complete / newly extracted / reused dates | **30 / 29 / 1** |
| Source = landing = Bronze = active sessions | **63,578** |
| Completion-run wall time, including final checks | **1,599.317 seconds — 26m 39.3s** |
| Extraction / loading during this run | **1,379.074 / 135.958 seconds**; combined **25m 15.0s** |
| June response-body transfer | **7,079,668,437 bytes (6.593 GiB)** |
| June limit / remaining | **17,179,869,184 / 10,100,200,747 bytes (16 / 9.407 GiB)** |
| Adaptive reductions | **30**, all handled by the existing response-ceiling mechanism |
| Accepted June compressed pages, including reused June 30 | **229,763,485 bytes (219.12 MiB)** |
| All private ingestion storage, including pilot/June/July/history/receipts/logs | **1,278,054,853 bytes (1,218.85 MiB)** at completion measurement |
| June ClickHouse Bronze partition | **153,001,341 bytes (145.91 MiB), 63,578 rows** |
| Full ClickHouse Bronze raw table | **349,317,916 bytes (333.14 MiB), 140,761 rows** |

Timing excludes the earlier June 30 extraction/load and includes no invented historical duration. Storage is point-in-time and can vary as ClickHouse merges parts. Transfer accounting includes metadata and rejected capped response bodies; it excludes headers/TLS and does not measure monetary charges. Reused June 30 remains charged to the original pilot ledger, never charged again to June.

## Validation and preservation

- Exact June 1–30 coverage, one active attempt per date; source metadata captured during extraction agrees with landing, Bronze and active counts for every day.
- Landing page/file/raw hashes validate. Payload hashes recalculated inside ClickHouse agree with expected/stored values; zero invalid active hashes.
- No duplicate occurrence identifiers, session keys or logical payloads were found within accepted daily attempts.
- Every new date was extracted, loaded, validated and published before proceeding. No unrelated error was retried and no unexpected failure occurred.
- June 30 and every previously published day, including all 31 July dates, retain their counts and aggregate content fingerprints over payload, wire and metadata/load columns. Previous manifests are byte-for-byte unchanged.
- **358 June receipts**, SHA-256 verified, sum exactly to **7,079,668,437 bytes**; no pending reservation. Pilot, July and M0 ledgers are byte-for-byte unchanged. No ledger was reset or increased.
- Scope addition is limited to explicit June table eligibility, a separate `budget-june2017` ledger/receipt directory and accepted publication mapping. Default 500 rows, 64 MiB cap, reduction ladder, token/checkpoint preservation and saved-size resume remain unchanged.

Private manifests, raw data, access tokens, logs and execution results remain ignored. Only aggregate findings appear here. No analytical BigQuery query, additional infrastructure, commit or push was performed. Existing offline ingestion checks: **22 passed, one intentional opt-in integration skip**; the existing monthly accounting test now exercises both June and July scope isolation, completed pilot-day reuse and deletion/limit protection. Whitespace checks pass.

## Reproduction — deliberate reuse only

June is complete. These actual retained attempt IDs validate/reuse the accepted local files and revalidate loading; they do not request new source data. Do not invent replacement IDs for accepted days. Do not reset a ledger. Explicit network flags are still needed by the CLI for local loading.

```sh
set -e
umask 077
for day in 201706{01..30}; do
  if [ "$day" = 20170630 ]; then
    attempt="000000000000000000000000${day}"
  else
    attempt="300000000000000000000000${day}"
  fi
  python3 -m ingestion.cli extract \
    --attempt "$attempt" --table "ga_sessions_${day}" \
    --page-size 500 --max-response-bytes 67108864 \
    --budget-scope june2017 --max-bytes 17179869184 \
    --allow-network --token-file private/google/pilot-access-token.txt
  python3 -m ingestion.cli load \
    --attempt "$attempt" \
    --allow-network --client-config private/clickhouse/client.xml
done
```

Next: Silver/Gold and end-to-end business validation on the authorized subset. The M0 visitor/purchase/financial contracts, unresolved redistribution rights and single-user immutable-publication assumptions still apply. See [July acceptance](m1-july-ingestion-acceptance.md) and [ingestion usage](m1-july-development-ingestion.md).

## Per-day aggregate acceptance

| Date | Sessions | Accepted pages | Initial → final page size | Reductions |
|---|---:|---:|---:|---:|
| 2017-06-01 | 2,826 | 7 | 500 → 250 | 1 |
| 2017-06-02 | 2,190 | 5 | 500 → 500 | 0 |
| 2017-06-03 | 1,399 | 3 | 500 → 500 | 0 |
| 2017-06-04 | 1,534 | 6 | 500 → 250 | 1 |
| 2017-06-05 | 2,493 | 8 | 500 → 100 | 2 |
| 2017-06-06 | 2,391 | 6 | 500 → 250 | 1 |
| 2017-06-07 | 2,279 | 8 | 500 → 250 | 1 |
| 2017-06-08 | 2,280 | 7 | 500 → 100 | 2 |
| 2017-06-09 | 1,927 | 6 | 500 → 100 | 2 |
| 2017-06-10 | 1,545 | 5 | 500 → 250 | 1 |
| 2017-06-11 | 1,555 | 5 | 500 → 250 | 1 |
| 2017-06-12 | 2,361 | 6 | 500 → 250 | 1 |
| 2017-06-13 | 2,181 | 15 | 500 → 100 | 2 |
| 2017-06-14 | 2,517 | 11 | 500 → 250 | 1 |
| 2017-06-15 | 2,237 | 8 | 500 → 250 | 1 |
| 2017-06-16 | 2,028 | 5 | 500 → 500 | 0 |
| 2017-06-17 | 1,391 | 4 | 500 → 250 | 1 |
| 2017-06-18 | 1,432 | 13 | 500 → 100 | 2 |
| 2017-06-19 | 2,142 | 5 | 500 → 500 | 0 |
| 2017-06-20 | 2,143 | 22 | 500 → 100 | 2 |
| 2017-06-21 | 2,357 | 6 | 500 → 250 | 1 |
| 2017-06-22 | 2,258 | 5 | 500 → 500 | 0 |
| 2017-06-23 | 2,095 | 6 | 500 → 250 | 1 |
| 2017-06-24 | 1,510 | 4 | 500 → 500 | 0 |
| 2017-06-25 | 1,597 | 4 | 500 → 500 | 0 |
| 2017-06-26 | 2,226 | 7 | 500 → 100 | 2 |
| 2017-06-27 | 2,789 | 20 | 500 → 100 | 2 |
| 2017-06-28 | 2,687 | 6 | 500 → 500 | 0 |
| 2017-06-29 | 2,709 | 28 | 500 → 100 | 2 |
| 2017-06-30 | 2,499 | 25 | 100 → 100 | 0 |
