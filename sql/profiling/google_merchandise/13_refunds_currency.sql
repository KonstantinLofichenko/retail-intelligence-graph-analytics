-- Inspect refund telemetry across ALL hits, including product-only refunds.
WITH h AS (
  SELECT h.* FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`, UNNEST(hits) h
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
), x AS (
  SELECT *,
    (SELECT COUNTIF(p.productRefundAmount IS NOT NULL OR p.localProductRefundAmount IS NOT NULL) FROM UNNEST(product) p) product_refund_rows,
    (SELECT SUM(CAST(p.productRefundAmount AS NUMERIC)) FROM UNNEST(product) p) product_refunds,
    (SELECT SUM(CAST(p.localProductRefundAmount AS NUMERIC)) FROM UNNEST(product) p) local_product_refunds
  FROM h
)
SELECT eCommerceAction.action_type action, transaction.currencyCode currency, COUNT(*) hits,
  COUNTIF(refund.refundAmount IS NOT NULL) refunds,
  SUM(CAST(refund.refundAmount AS NUMERIC))/NUMERIC '1000000' refund_amount,
  COUNTIF(refund.localRefundAmount IS NOT NULL) local_refund_hits,
  SUM(CAST(refund.localRefundAmount AS NUMERIC))/NUMERIC '1000000' local_refund_amount,
  SUM(product_refund_rows) product_refund_rows,
  SUM(product_refunds)/NUMERIC '1000000' product_refund_amount,
  SUM(local_product_refunds)/NUMERIC '1000000' local_product_refund_amount,
  COUNTIF(transaction.transactionRevenue<0) negative_transaction_revenue,
  COUNTIF(transaction.transactionTax<0) negative_tax,
  COUNTIF(transaction.transactionShipping<0) negative_shipping,
  COUNTIF(transaction.localTransactionRevenue IS NOT NULL) local_revenue_hits,
  COUNTIF(transaction.localTransactionRevenue IS NOT NULL AND transaction.transactionRevenue IS NOT NULL AND transaction.localTransactionRevenue!=transaction.transactionRevenue) local_vs_base_differences,
  COUNTIF((transaction.localTransactionRevenue IS NULL)!=(transaction.transactionRevenue IS NULL)) local_base_missing_payload_pairs
FROM x GROUP BY ALL ORDER BY action,currency;
