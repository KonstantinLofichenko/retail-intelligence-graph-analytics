SELECT COUNT(*) tables,COUNT(DISTINCT schema_json) schema_variants FROM (
SELECT table_name,TO_JSON_STRING(ARRAY_AGG(STRUCT(field_path,data_type) ORDER BY field_path)) schema_json
FROM `bigquery-public-data.google_analytics_sample.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS`
WHERE table_name BETWEEN 'ga_sessions_20160801' AND 'ga_sessions_20170801'
GROUP BY table_name);
