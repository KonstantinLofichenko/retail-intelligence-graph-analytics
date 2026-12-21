WITH p AS (SELECT fullVisitorId,date,h FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`,UNNEST(hits) h WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801' AND h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue IS NOT NULL), buyers AS (SELECT fullVisitorId,COUNT(*) n FROM p GROUP BY fullVisitorId), weeks AS (
SELECT DATE_TRUNC(PARSE_DATE('%Y%m%d',date),WEEK(MONDAY)) week,COUNT(*) purchases,SUM(CAST(h.transaction.transactionRevenue AS NUMERIC))/NUMERIC '1000000' revenue FROM p GROUP BY week)
SELECT 'buyers' kind,TO_JSON_STRING(STRUCT(COUNT(*) AS buyers,COUNTIF(n>1) AS repeat_buyers,SAFE_DIVIDE(COUNTIF(n>1),COUNT(*)) AS repeat_rate)) result FROM buyers
UNION ALL SELECT 'weekly',TO_JSON_STRING(STRUCT(week,purchases,revenue)) FROM weeks;
