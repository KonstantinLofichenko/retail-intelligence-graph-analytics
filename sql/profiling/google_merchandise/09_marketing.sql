SELECT trafficSource.source source,trafficSource.medium medium,trafficSource.campaign campaign,COUNT(*) sessions,
COUNTIF(NULLIF(trafficSource.adwordsClickInfo.gclId,'') IS NOT NULL AND trafficSource.adwordsClickInfo.gclId!='Not available in demo dataset') usable_gclid,
COUNTIF(trafficSource.adwordsClickInfo.campaignId IS NOT NULL) campaign_ids,
COUNTIF(trafficSource.adwordsClickInfo.adGroupId IS NOT NULL) adgroup_ids,
COUNTIF(trafficSource.adwordsClickInfo.creativeId IS NOT NULL) creative_ids,
COUNTIF(totals.transactions>0) purchasing_sessions
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801' GROUP BY ALL ORDER BY sessions DESC;
