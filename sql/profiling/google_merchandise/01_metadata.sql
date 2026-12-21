WITH t AS (SELECT * FROM `bigquery-public-data.google_analytics_sample.__TABLES__`
WHERE table_id BETWEEN 'ga_sessions_20160801' AND 'ga_sessions_20170801' AND REGEXP_CONTAINS(table_id,r'^ga_sessions_[0-9]{8}$'))
SELECT COUNT(*) daily_tables,SUM(row_count) metadata_rows,SUM(size_bytes) logical_bytes,
MIN(table_id) first_table,MAX(table_id) last_table,
(SELECT COUNT(*) FROM UNNEST(GENERATE_DATE_ARRAY('2016-08-01','2017-08-01')) d WHERE FORMAT_DATE('ga_sessions_%Y%m%d',d) NOT IN (SELECT table_id FROM t)) missing_days FROM t;
