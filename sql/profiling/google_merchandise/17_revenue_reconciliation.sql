WITH s AS (SELECT totals, (SELECT SUM(CAST(h.transaction.transactionRevenue AS NUMERIC)) FROM UNNEST(hits) h WHERE h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue IS NOT NULL) candidate_revenue
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801')
SELECT SUM(CAST(totals.totalTransactionRevenue AS NUMERIC))/NUMERIC '1000000' session_total_revenue,SUM(CAST(totals.transactionRevenue AS NUMERIC))/NUMERIC '1000000' deprecated_session_revenue,SUM(CAST(candidate_revenue AS NUMERIC))/NUMERIC '1000000' reconstructed_revenue,COUNTIF(totals.totalTransactionRevenue IS NOT NULL AND candidate_revenue IS NOT NULL AND totals.totalTransactionRevenue!=candidate_revenue) session_revenue_mismatches,
COUNTIF(totals.totalTransactionRevenue IS DISTINCT FROM candidate_revenue) null_safe_session_revenue_mismatches,
COUNTIF(totals.totalTransactionRevenue IS NULL AND candidate_revenue IS NULL) both_payloads_missing,
COUNTIF(totals.totalTransactionRevenue IS NULL AND candidate_revenue IS NOT NULL) reconstructed_without_reported_revenue,
COUNTIF(totals.totalTransactionRevenue IS NOT NULL AND candidate_revenue IS NULL) reported_without_reconstructed_revenue FROM s;
