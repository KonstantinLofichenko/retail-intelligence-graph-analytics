WITH s AS (SELECT fullVisitorId,visitId,date,totals.transactions reported,
(SELECT COUNT(*) FROM UNNEST(hits) h WHERE h.eCommerceAction.action_type='6') raw,
(SELECT COUNT(*) FROM UNNEST(hits) h WHERE h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue IS NOT NULL) candidate,
(SELECT COUNT(DISTINCT h.transaction.transactionId) FROM UNNEST(hits) h WHERE h.eCommerceAction.action_type='6') transaction_ids,
(SELECT COUNT(*) FROM UNNEST(hits) h WHERE h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue>0) positive,
(SELECT COUNT(*) FROM UNNEST(hits) h WHERE h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue IS NOT NULL AND ARRAY_LENGTH(h.product)>0) with_products
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801')
SELECT COALESCE(reported,0) reported,candidate,raw,transaction_ids,positive,with_products,COUNT(*) sessions
FROM s WHERE COALESCE(reported,0)>0 OR raw>0 GROUP BY ALL ORDER BY reported,candidate,raw;
