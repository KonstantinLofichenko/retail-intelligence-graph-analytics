WITH s AS (SELECT *,TO_JSON_STRING(STRUCT(fullVisitorId,visitId,date)) sk FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801')
SELECT COUNT(*) sessions,COUNT(DISTINCT fullVisitorId) visitors,COUNTIF(totals.transactions>0) purchasing_sessions,SUM(totals.transactions) reported_transactions,
COUNTIF(fullVisitorId IS NULL) null_visitors,COUNTIF(visitId IS NULL) null_visit_ids,COUNT(*)-COUNT(DISTINCT sk) duplicate_session_keys,
COUNTIF(date IS NULL) null_session_dates,
COUNTIF(date IS NOT NULL AND SAFE.PARSE_DATE('%Y%m%d',date) IS NULL) invalid_session_dates,
COUNTIF(visitStartTime IS NULL) null_session_start_timestamps,
COUNTIF(date IS NULL OR visitStartTime IS NULL) incomplete_date_start_pairs,
COUNTIF(date IS NOT NULL AND visitStartTime IS NOT NULL AND date!=FORMAT_DATE('%Y%m%d',DATE(TIMESTAMP_SECONDS(visitStartTime),'America/Los_Angeles'))) start_date_mismatches_pacific,
COUNTIF(visitStartTime!=visitId) start_visitid_differences,
COUNTIF(totals.hits!=ARRAY_LENGTH(hits)) hit_count_mismatches,
SUM((SELECT COUNT(*) FROM UNNEST(hits) h WHERE h.hitNumber IS NULL OR h.time IS NULL)) null_hit_keys_or_times,
SUM(ARRAY_LENGTH(hits)-(SELECT COUNT(DISTINCT h.hitNumber) FROM UNNEST(hits) h)) duplicate_hit_numbers,
SUM((SELECT COUNT(*) FROM UNNEST(hits) h WHERE h.time<0)) negative_hit_times,
SUM((SELECT COUNT(*) FROM (SELECT h.time,LAG(h.time) OVER(ORDER BY h.hitNumber) prev FROM UNNEST(hits) h) WHERE time<prev)) out_of_order_hit_times
FROM s;
