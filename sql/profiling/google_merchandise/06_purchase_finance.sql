WITH p AS (SELECT fullVisitorId,visitId,date,h.*,TO_JSON_STRING(STRUCT(fullVisitorId,visitId,date,h.hitNumber)) pk
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`,UNNEST(hits) h WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801' AND h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue IS NOT NULL), x AS (
SELECT *, (SELECT COUNTIF(pr.productRevenue IS NULL) FROM UNNEST(product) pr) missing_product_revenue_count, (SELECT SUM(CAST(pr.productRevenue AS NUMERIC)) FROM UNNEST(product) pr) product_revenue,(SELECT SUM(pr.productQuantity) FROM UNNEST(product) pr) qty FROM p)
SELECT COUNT(*) candidate_purchases,COUNT(DISTINCT fullVisitorId) buyers,COUNT(*)-COUNT(DISTINCT pk) duplicate_purchase_keys,
COUNTIF(fullVisitorId IS NULL OR visitId IS NULL OR date IS NULL OR hitNumber IS NULL) incomplete_keys,
COUNTIF(transaction.transactionId IS NULL) missing_transaction_ids,COUNT(DISTINCT transaction.transactionId) distinct_transaction_ids,
COUNTIF(ARRAY_LENGTH(product)=0) missing_products,COUNTIF(transaction.transactionRevenue<0) negative_revenue,COUNTIF(transaction.transactionRevenue=0) zero_revenue,
SUM(CAST(transaction.transactionRevenue AS NUMERIC))/NUMERIC '1000000' transaction_revenue,SUM(CAST(product_revenue AS NUMERIC))/NUMERIC '1000000' product_revenue,SUM(CAST(transaction.transactionTax AS NUMERIC))/NUMERIC '1000000' tax,SUM(CAST(transaction.transactionShipping AS NUMERIC))/NUMERIC '1000000' shipping,
COUNTIF(transaction.transactionTax IS NULL) null_tax,COUNTIF(transaction.transactionShipping IS NULL) null_shipping,
COUNTIF(ARRAY_LENGTH(product)>0 AND missing_product_revenue_count=0 AND product_revenue=transaction.transactionRevenue) exact_product_reconciliations,
COUNTIF(ARRAY_LENGTH(product)>0 AND missing_product_revenue_count=0 AND transaction.transactionTax IS NOT NULL AND transaction.transactionShipping IS NOT NULL AND ABS(product_revenue+transaction.transactionTax+transaction.transactionShipping-transaction.transactionRevenue)<=10000) within_cent_including_tax_shipping_complete_payload,
COUNTIF(ARRAY_LENGTH(product)=0 OR missing_product_revenue_count>0) incomplete_product_revenue_payloads,
COUNTIF(ARRAY_LENGTH(product)=0 OR missing_product_revenue_count>0 OR transaction.transactionTax IS NULL OR transaction.transactionShipping IS NULL) incomplete_tax_shipping_reconciliation_payloads,
COUNTIF(ARRAY_LENGTH(product)>0 AND missing_product_revenue_count=0 AND ABS(product_revenue-transaction.transactionRevenue)>10000) product_difference_over_cent,
COUNTIF((SELECT COUNT(DISTINCT pr.productSKU) FROM UNNEST(product) pr)>1) multi_product_purchases,
COUNTIF(qty IS NULL) all_quantities_missing,
ARRAY_AGG(DISTINCT transaction.currencyCode IGNORE NULLS) currencies,COUNTIF(transaction.currencyCode IS NULL) null_currency,
SUM((SELECT COUNT(*) FROM UNNEST(product) pr WHERE pr.productQuantity IS NULL)) null_quantity_product_rows,
SUM((SELECT COUNT(*) FROM UNNEST(product) pr WHERE pr.productQuantity<=0)) nonpositive_quantity_product_rows,
SUM((SELECT COUNT(*) FROM UNNEST(product) pr WHERE pr.productRevenue IS NULL)) null_product_revenue_rows,
SUM((SELECT COUNT(*) FROM UNNEST(product) pr WHERE pr.productRevenue<0)) negative_product_revenue_rows,
COUNTIF(refund.refundAmount IS NOT NULL) refund_records
FROM x;
