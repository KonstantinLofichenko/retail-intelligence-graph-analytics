-- ARRAY types capture repeated modes; top-level nullable/struct shapes checked separately.
SELECT column_name,data_type,is_nullable,COUNT(DISTINCT table_name) tables,MIN(table_name) first_table,MAX(table_name) last_table
FROM `bigquery-public-data.google_analytics_sample.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name BETWEEN 'ga_sessions_20160801' AND 'ga_sessions_20170801'
GROUP BY ALL ORDER BY column_name,data_type;
