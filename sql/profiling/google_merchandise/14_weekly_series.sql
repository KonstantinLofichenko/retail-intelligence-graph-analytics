WITH p AS (SELECT DATE_TRUNC(PARSE_DATE('%Y%m%d',date),WEEK(MONDAY)) week,pr.productSKU sku,pr.v2ProductCategory category,SUM(pr.productQuantity) units,SUM(CAST(pr.productRevenue AS NUMERIC))/NUMERIC '1000000' revenue
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`,UNNEST(hits) h,UNNEST(h.product) pr
WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170730' AND h.eCommerceAction.action_type='6' AND h.transaction.transactionRevenue IS NOT NULL GROUP BY ALL), z AS (
SELECT 'SKU' grain,sku label,COUNT(DISTINCT week) active_weeks,SUM(units) units,SUM(CAST(revenue AS NUMERIC)) revenue FROM p GROUP BY sku
UNION ALL SELECT 'category',category,COUNT(DISTINCT week),SUM(units),SUM(CAST(revenue AS NUMERIC)) FROM p GROUP BY category)
SELECT grain,COUNT(*) series,COUNTIF(active_weeks>=26) active_26_weeks,COUNTIF(active_weeks=52) active_52_weeks,SUM(active_weeks) active_series_weeks,MIN(active_weeks) min_active_weeks,MAX(active_weeks) max_active_weeks,SUM(units) units,SUM(CAST(revenue AS NUMERIC)) revenue FROM z GROUP BY grain;
