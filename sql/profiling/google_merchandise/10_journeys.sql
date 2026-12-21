-- A journey includes all observed session starts in [purchase-30 days,purchase],
-- and the current session. Purchase time is session start + hit offset milliseconds.
WITH s AS (SELECT fullVisitorId,visitId,date,visitStartTime,trafficSource.medium medium,hits
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'), p AS (
SELECT fullVisitorId,visitId,date,h.hitNumber,TIMESTAMP_MILLIS(visitStartTime*1000+h.time) purchase_time FROM s,UNNEST(hits) h WHERE h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue IS NOT NULL), j AS (
SELECT p.fullVisitorId,p.visitId,p.date,p.hitNumber,p.purchase_time,COUNT(DISTINCT IF(s.fullVisitorId IS NOT NULL,TO_JSON_STRING(STRUCT(s.visitId,s.date)),NULL)) sessions,COUNT(DISTINCT s.medium) media,COUNTIF(s.medium IN ('cpc','cpm')) paid_touches
FROM p LEFT JOIN s ON p.fullVisitorId=s.fullVisitorId AND TIMESTAMP_SECONDS(s.visitStartTime) BETWEEN TIMESTAMP_SUB(p.purchase_time,INTERVAL 30 DAY) AND p.purchase_time GROUP BY ALL)
SELECT COUNT(*) purchases,COUNTIF(sessions=0) purchases_without_matching_touchpoints,COUNTIF(purchase_time IS NULL) purchases_without_timestamp,COUNTIF(sessions>1) multi_session_purchases,COUNTIF(media>1) multi_medium_purchases,COUNTIF(paid_touches>0) purchases_cpc_cpm,COUNTIF(TIMESTAMP_SUB(purchase_time,INTERVAL 30 DAY)<TIMESTAMP(DATE '2016-08-01','America/Los_Angeles')) left_censored_purchases FROM j;
