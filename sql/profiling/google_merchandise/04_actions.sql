SELECT h.eCommerceAction.action_type action,COUNT(*) hits,COUNTIF(h.transaction.transactionRevenue IS NOT NULL) revenue_hits,COUNTIF(h.transaction.transactionId IS NOT NULL) transaction_id_hits,COUNTIF(ARRAY_LENGTH(h.product)=0) empty_product_hits,COUNTIF(h.transaction.transactionRevenue<0) negative_revenue_hits,COUNTIF(h.transaction.transactionRevenue=0) zero_revenue_hits
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` s,UNNEST(hits) h
WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801' GROUP BY action ORDER BY action;
