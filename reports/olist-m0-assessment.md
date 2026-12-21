# M0 — Olist dataset assessment

**Independent alternative-source investigation.** Its findings and original recommendation are retained as assessed. The [accepted M0 decision](m0-source-selection.md) selects Google Merchandise Store as primary; no combined customer model is implied.

Profiled 2026-12-19. All results below come from the downloaded CSVs. No database, Docker service or synthetic data was used.

## Reproduction

Run `python3 scripts/profile_olist.py` from the repository root with the 11 source CSVs in `data/raw/olist/`. Python standard library only. Empty CSV fields count as NULL; types are inferred, not declared. Identifiers and ZIP prefixes remain strings. Duplicate counts are excess rows beyond the first. Raw files are gitignored.

## File and column audit

### olist_closed_deals_dataset.csv

Rows: 842; exact duplicate excess: 0. SHA-256: `1433f402d8fff00ca167579de641d9525f6e846368958c166f699ef1b0c31f3d`.
Candidate PK mql_id: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| mql_id | string | 0 | 842 | — |
| seller_id | string | 0 | 842 | — |
| sdr_id | string | 0 | 32 | — |
| sr_id | string | 0 | 22 | — |
| won_date | timestamp | 0 | 824 | 2017-12-05 02:00:00 … 2018-11-14 18:04:19 |
| business_segment | string | 1 | 33 | — |
| lead_type | string | 6 | 8 | — |
| lead_behaviour_profile | string | 177 | 9 | — |
| has_company | string | 779 | 2 | — |
| has_gtin | string | 778 | 2 | — |
| average_stock | string | 776 | 6 | — |
| business_type | string | 10 | 3 | — |
| declared_product_catalog_size | number | 773 | 33 | — |
| declared_monthly_revenue | number | 0 | 27 | — |

### olist_customers_dataset.csv

Rows: 99,441; exact duplicate excess: 0. SHA-256: `983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2`.
Candidate PK customer_id: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| customer_id | string | 0 | 99441 | — |
| customer_unique_id | string | 0 | 96096 | — |
| customer_zip_code_prefix | string | 0 | 14994 | — |
| customer_city | string | 0 | 4119 | — |
| customer_state | string | 0 | 27 | — |

### olist_geolocation_dataset.csv

Rows: 1,000,163; exact duplicate excess: 261,831. SHA-256: `b514f6fc991b9566aeba02aa5d67e2c3630f034b60a0e05aa0d082a3b66d88d6`.
No assumed primary key. Review IDs/order IDs and geolocation ZIP prefixes require explicit grain checks below.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| geolocation_zip_code_prefix | string | 0 | 19015 | — |
| geolocation_lat | number | 0 | 717372 | — |
| geolocation_lng | number | 0 | 717615 | — |
| geolocation_city | string | 0 | 8011 | — |
| geolocation_state | string | 0 | 27 | — |

### olist_marketing_qualified_leads_dataset.csv

Rows: 8,000; exact duplicate excess: 0. SHA-256: `5537753b7549ce4068e52e2402c29f2773c5375fc0575520ae8f3f301f666573`.
Candidate PK mql_id: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| mql_id | string | 0 | 8000 | — |
| first_contact_date | timestamp | 0 | 336 | 2017-06-14 … 2018-05-31 |
| landing_page_id | string | 0 | 495 | — |
| origin | string | 60 | 10 | — |

### olist_order_items_dataset.csv

Rows: 112,650; exact duplicate excess: 0. SHA-256: `0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279`.
Candidate PK order_id, order_item_id: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| order_id | string | 0 | 98666 | — |
| order_item_id | string | 0 | 21 | — |
| product_id | string | 0 | 32951 | — |
| seller_id | string | 0 | 3095 | — |
| shipping_limit_date | timestamp | 0 | 93318 | 2016-09-19 00:15:34 … 2020-04-09 22:35:08 |
| price | number | 0 | 5968 | — |
| freight_value | number | 0 | 6999 | — |

### olist_order_payments_dataset.csv

Rows: 103,886; exact duplicate excess: 0. SHA-256: `4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0`.
Candidate PK order_id, payment_sequential: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| order_id | string | 0 | 99440 | — |
| payment_sequential | integer | 0 | 29 | — |
| payment_type | string | 0 | 5 | — |
| payment_installments | integer | 0 | 24 | — |
| payment_value | number | 0 | 29077 | — |

### olist_order_reviews_dataset.csv

Rows: 99,224; exact duplicate excess: 0. SHA-256: `012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7`.
No assumed primary key. Review IDs/order IDs and geolocation ZIP prefixes require explicit grain checks below.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| review_id | string | 0 | 98410 | — |
| order_id | string | 0 | 98673 | — |
| review_score | integer | 0 | 5 | — |
| review_comment_title | string | 87656 | 4527 | — |
| review_comment_message | string | 58247 | 36159 | — |
| review_creation_date | timestamp | 0 | 636 | 2016-10-02 00:00:00 … 2018-08-31 00:00:00 |
| review_answer_timestamp | timestamp | 0 | 98248 | 2016-10-07 18:32:28 … 2018-10-29 12:27:35 |

### olist_orders_dataset.csv

Rows: 99,441; exact duplicate excess: 0. SHA-256: `8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf`.
Candidate PK order_id: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| order_id | string | 0 | 99441 | — |
| customer_id | string | 0 | 99441 | — |
| order_status | string | 0 | 8 | — |
| order_purchase_timestamp | timestamp | 0 | 98875 | 2016-09-04 21:15:19 … 2018-10-17 17:30:18 |
| order_approved_at | timestamp | 160 | 90733 | 2016-09-15 12:16:38 … 2018-09-03 17:40:06 |
| order_delivered_carrier_date | timestamp | 1783 | 81018 | 2016-10-08 10:34:01 … 2018-09-11 19:48:28 |
| order_delivered_customer_date | timestamp | 2965 | 95664 | 2016-10-11 13:46:32 … 2018-10-17 13:22:46 |
| order_estimated_delivery_date | timestamp | 0 | 459 | 2016-09-30 00:00:00 … 2018-11-12 00:00:00 |

### olist_products_dataset.csv

Rows: 32,951; exact duplicate excess: 0. SHA-256: `3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc`.
Candidate PK product_id: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| product_id | string | 0 | 32951 | — |
| product_category_name | string | 610 | 73 | — |
| product_name_lenght | integer | 610 | 66 | — |
| product_description_lenght | integer | 610 | 2960 | — |
| product_photos_qty | integer | 610 | 19 | — |
| product_weight_g | integer | 2 | 2204 | — |
| product_length_cm | integer | 2 | 99 | — |
| product_height_cm | integer | 2 | 102 | — |
| product_width_cm | integer | 2 | 95 | — |

### olist_sellers_dataset.csv

Rows: 3,095; exact duplicate excess: 0. SHA-256: `1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e`.
Candidate PK seller_id: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| seller_id | string | 0 | 3095 | — |
| seller_zip_code_prefix | string | 0 | 2246 | — |
| seller_city | string | 0 | 611 | — |
| seller_state | string | 0 | 23 | — |

### product_category_name_translation.csv

Rows: 71; exact duplicate excess: 0. SHA-256: `a81f0d1f27b27e7293f761bc79e3ce8f348ee39c4b3ed3e49bde38f478586278`.
Candidate PK product_category_name: duplicate excess 0; NULL-key rows 0.
| Column | Inferred type | NULL | Distinct non-NULL | Date range |
|---|---|---|---|---|
| product_category_name | string | 0 | 71 | — |
| product_category_name_english | string | 0 | 71 | — |

## Referential integrity

Orphans exclude NULL foreign keys; coverage is matched non-NULL child rows / all child rows.
| Relationship | NULL FK rows | Orphan rows | Coverage |
|---|---|---|---|
| orders.customer_id → customers.customer_id | 0 | 0 | 100.00% |
| order_items.order_id → orders.order_id | 0 | 0 | 100.00% |
| order_items.product_id → products.product_id | 0 | 0 | 100.00% |
| order_items.seller_id → sellers.seller_id | 0 | 0 | 100.00% |
| order_payments.order_id → orders.order_id | 0 | 0 | 100.00% |
| order_reviews.order_id → orders.order_id | 0 | 0 | 100.00% |
| products.product_category_name → product_category_name_translation.product_category_name | 610 | 13 | 98.11% |
| closed_deals.mql_id → marketing_qualified_leads.mql_id | 0 | 0 | 100.00% |
| closed_deals.seller_id → sellers.seller_id | 0 | 462 | 45.13% |
| customers.customer_zip_code_prefix → geolocation.geolocation_zip_code_prefix | 0 | 278 | 99.72% |
| sellers.seller_zip_code_prefix → geolocation.geolocation_zip_code_prefix | 0 | 7 | 99.77% |
order_reviews.review_id: 814 duplicate excess.
order_reviews.order_id: 551 duplicate excess.
geolocation.geolocation_zip_code_prefix: 981148 duplicate excess.
closed_deals.seller_id: 0 duplicate excess.

## Marketing relationship coverage
- Leads appearing in closed deals: 842/8,000 = 10.53%.
- Closed-deal sellers in seller dimension: 380/842 = 45.13%.
- Closed-deal sellers with order items: 380/842 = 45.13%.
- Active sellers linked to closed deals: 380/3,095 = 12.28%.
- Item rows linked to closed-deal sellers: 5,044/112,650 = 4.48%.
Join leads → deals on mql_id, then sellers/items on seller_id. Coverage is observed linkage, not causal advertising attribution; orders can predate lead acquisition or closure.

## Repeat purchases and baskets
All orders: 99,441 orders, 96,096 unique customers; repeat purchasers 2,997/96,096 = 3.12%; repeat orders beyond first 3,345.
Delivered orders: 96,478 orders, 93,358 unique customers; repeat purchasers 2,801/93,358 = 3.00%; repeat orders beyond first 3,120.
Item rows per observed basket: {"1": 88863, "2": 7516, "3": 1322, "4": 505, "5": 204, "6": 198, "7": 22, "8": 8, "9": 3, "10": 8, "11": 4, "12": 5, "13": 1, "14": 2, "15": 2, "20": 2, "21": 1}.
Distinct products per observed basket: {"1": 95430, "2": 2846, "3": 298, "4": 70, "5": 8, "6": 10, "7": 3, "8": 1}.
Item rows per purchased product: {"1": 18117, "2": 5817, "3": 2651, "4": 1534, "5": 994, "6": 736, "7": 515, "8": 379, "9": 289, "10": 251, "11": 185, "12": 156, "13": 130, "14": 105, "15": 103, "16": 97, "17": 71, "18": 63, "19": 49, "20": 47, "21": 55, "22": 44, "23": 33, "24": 37, "25": 27, "26": 27, "27": 16, "28": 21, "29": 19, "30": 15, "31": 9, "32": 20, "33": 16, "34": 13, "35": 15, "36": 13, "37": 11, "38": 9, "39": 6, "40": 14, "41": 8, "42": 10, "43": 5, "44": 10, "45": 11, "46": 8, "47": 3, "48": 8, "49": 5, "50": 4, "51": 1, "52": 6, "53": 6, "54": 2, "55": 7, "56": 4, "57": 4, "58": 5, "59": 5, "60": 4, "62": 4, "63": 5, "64": 2, "65": 3, "66": 2, "68": 3, "69": 3, "70": 2, "71": 3, "72": 5, "73": 2, "74": 2, "75": 1, "77": 1, "79": 1, "80": 1, "84": 4, "86": 1, "87": 1, "88": 3, "89": 4, "90": 1, "91": 2, "92": 1, "93": 4, "94": 2, "95": 2, "97": 3, "99": 1, "101": 1, "103": 1, "104": 1, "106": 2, "107": 1, "109": 1, "111": 1, "113": 1, "114": 1, "115": 1, "117": 1, "118": 1, "119": 2, "120": 1, "123": 2, "127": 2, "131": 1, "137": 1, "138": 1, "140": 1, "141": 2, "142": 1, "143": 2, "146": 1, "149": 1, "150": 1, "154": 1, "155": 1, "156": 2, "160": 1, "165": 1, "169": 1, "183": 2, "194": 1, "195": 1, "197": 1, "226": 1, "231": 1, "260": 1, "274": 1, "281": 1, "323": 1, "343": 1, "373": 1, "388": 1, "392": 1, "484": 1, "488": 1, "527": 1}.
Multi-product baskets: 3236/98666. Orders without items: 775. Products never purchased: 0.

## Weekly forecasting support

Item count is a unit proxy, price sum is gross item value (excludes freight, refunds and margins). Use delivered orders and purchase timestamps; Monday-start weeks. Zeros within the observation window are absence of observed sales, not evidence of stock availability.
Delivered item purchase range: 2016-09-15 … 2018-08-29; calendar weeks 103; nonempty weeks 91. Boundary weeks may be partial; long gaps/early launch periods distort validation.
SKU: 32216 observed series; >=26 active weeks: 144; >=52 active weeks: 15; overall active-series-week density 2.34%.
Category: 74 observed series; >=26 active weeks: 62; >=52 active weeks: 48; overall active-series-week density 58.49%.
| Week starting | Delivered item rows |
|---|---|
| 2016-09-12 | 3 |
| 2016-10-03 | 276 |
| 2016-10-10 | 37 |
| 2016-12-19 | 1 |
| 2017-01-02 | 45 |
| 2017-01-09 | 83 |
| 2017-01-16 | 233 |
| 2017-01-23 | 400 |
| 2017-01-30 | 500 |
| 2017-02-06 | 562 |
| 2017-02-13 | 434 |
| 2017-02-20 | 398 |
| 2017-02-27 | 534 |
| 2017-03-06 | 637 |
| 2017-03-13 | 669 |
| 2017-03-20 | 709 |
| 2017-03-27 | 609 |
| 2017-04-03 | 620 |
| 2017-04-10 | 456 |
| 2017-04-17 | 617 |
| 2017-04-24 | 731 |
| 2017-05-01 | 840 |
| 2017-05-08 | 855 |
| 2017-05-15 | 1032 |
| 2017-05-22 | 858 |
| 2017-05-29 | 890 |
| 2017-06-05 | 912 |
| 2017-06-12 | 824 |
| 2017-06-19 | 708 |
| 2017-06-26 | 780 |
| 2017-07-03 | 887 |
| 2017-07-10 | 1067 |
| 2017-07-17 | 1079 |
| 2017-07-24 | 1015 |
| 2017-07-31 | 1073 |
| 2017-08-07 | 1043 |
| 2017-08-14 | 1136 |
| 2017-08-21 | 1027 |
| 2017-08-28 | 1114 |
| 2017-09-04 | 991 |
| 2017-09-11 | 1280 |
| 2017-09-18 | 1110 |
| 2017-09-25 | 1062 |
| 2017-10-02 | 1119 |
| 2017-10-09 | 1167 |
| 2017-10-16 | 1309 |
| 2017-10-23 | 1125 |
| 2017-10-30 | 1077 |
| 2017-11-06 | 1320 |
| 2017-11-13 | 1458 |
| 2017-11-20 | 3428 |
| 2017-11-27 | 2341 |
| 2017-12-04 | 1844 |
| 2017-12-11 | 1537 |
| 2017-12-18 | 1068 |
| 2017-12-25 | 943 |
| 2018-01-01 | 1528 |
| 2018-01-08 | 1964 |
| 2018-01-15 | 1923 |
| 2018-01-22 | 1756 |
| 2018-01-29 | 1801 |
| 2018-02-05 | 1732 |
| 2018-02-12 | 1842 |
| 2018-02-19 | 1971 |
| 2018-02-26 | 2112 |
| 2018-03-05 | 1821 |
| 2018-03-12 | 1749 |
| 2018-03-19 | 1953 |
| 2018-03-26 | 1646 |
| 2018-04-02 | 1763 |
| 2018-04-09 | 1771 |
| 2018-04-16 | 1899 |
| 2018-04-23 | 1888 |
| 2018-04-30 | 1995 |
| 2018-05-07 | 2257 |
| 2018-05-14 | 2104 |
| 2018-05-21 | 1095 |
| 2018-05-28 | 1221 |
| 2018-06-04 | 1663 |
| 2018-06-11 | 1711 |
| 2018-06-18 | 1636 |
| 2018-06-25 | 1602 |
| 2018-07-02 | 1325 |
| 2018-07-09 | 1075 |
| 2018-07-16 | 1843 |
| 2018-07-23 | 1861 |
| 2018-07-30 | 2255 |
| 2018-08-06 | 2211 |
| 2018-08-13 | 2032 |
| 2018-08-20 | 1187 |
| 2018-08-27 | 132 |

## Marketing fields
Lead origin counts: {"(NULL)": 60, "direct_traffic": 499, "display": 118, "email": 493, "organic_search": 2296, "other": 150, "other_publicities": 65, "paid_search": 1586, "referral": 284, "social": 1350, "unknown": 1099}.
Available: lead first contact, origin and landing_page_id; deal won_date, seller, sales development/representative IDs, business segment, lead type/behaviour and declared business metrics. Missing: advertising spend, impressions, clicks, campaign/ad/creative identifiers, exposure history, budgets, platform conversion logs and reliable attribution windows. CAC, CPC, CPM, CTR and ROAS cannot be calculated from these files alone. Declared monthly revenue is not observed marketplace revenue.

## Source provenance and restrictions

Downloaded on 2026-12-19 from the public Kaggle download API. Kaggle listing metadata (`https://www.kaggle.com/api/v1/datasets/list?search=olistbr`, retained locally as `data/raw/olist/metadata.json`) reports:

| Source | Version | Last updated UTC | License |
|---|---|---|---|
| [Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) | 2 | 2021-10-01T19:08:27.970Z | CC BY-NC-SA 4.0 |
| [Marketing Funnel](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) | 2 | 2018-11-16T14:00:20.677Z | CC BY-NC-SA 4.0 |

Archives were downloaded from `https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce` and `https://www.kaggle.com/api/v1/datasets/download/olistbr/marketing-funnel-olist`, then extracted locally. These are latest-version endpoints; verify the per-file SHA-256 values above when reproducing. The listing reports version 2 for both; hashes identify the actual inspected bytes.

[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) requires attribution, indication of changes, noncommercial use and share-alike licensing of adapted material. Do not treat public download access as permission for commercial deployment. Keep dataset licensing separate from repository code licensing and review intended redistribution. Customer location, free-text reviews and pseudonymous IDs merit care when publishing examples. No credentials were used or recorded.

## Assessment and recommendation

**Adopt Olist as the primary source for a noncommercial portfolio MVP, with explicit scope limits.** It supports realistic marketplace modeling, order/payment/delivery analytics, data-quality work and customer–order–product–seller graph traversal. It does not support a complete paid-media optimization platform or a strong general-purpose SKU demand forecasting benchmark.

- **Graph recommendations: limited, experimental.** Only 3,236 of 98,666 observed baskets contain multiple distinct products (3.28%); 18,117 purchased products occur on only one item row. The 3.12% customer repeat rate further limits collaborative learning. Begin with category/popularity and product-attribute baselines, then test graph candidates with chronological holdouts, minimum-support filters and explicit cold-start coverage. A product_id is a source product identifier, not a standardized SKU with variants or inventory records. Graph relationship exploration is much better supported than claims of recommendation quality.
- **Forecasting: favor weekly categories and marketplace totals.** Only 144 delivered-product series have at least 26 active weeks, versus 62 categories. Use a stable 2017–August 2018 window, exclude incomplete weeks, compare seasonal-naive and simple intermittent-demand baselines, and use rolling time validation. Fewer than two full annual cycles, product churn and missing inventory/stockout/promotional data limit seasonality and demand claims. Forecast observed sales rather than unconstrained demand.
- **Marketing: useful funnel illustration, weak end-to-end coverage.** Only 380 closed-deal sellers link to marketplace activity, covering 4.48% of item rows. Preserve unmatched deals rather than dropping them. Channel mix and observed lead-to-win conversion are feasible; paid-media efficiency and causal channel value require another real source later.
- **Modeling precautions:** use customer_unique_id for customer identity and customer_id for order linkage. Aggregate item, payment and review facts separately before joining to avoid multiplication. Reviews do not have a guaranteed one-row-per-order grain. ZIP prefixes are many-to-many geographic observations: build an explicit aggregate lookup instead of joining raw geolocation to facts. Missing delivery timestamps can reflect order lifecycle; avoid indiscriminate imputation. Missing category translations require a fallback label.
- **Interpretation limits:** repeat rates are observed-window rates, with unequal follow-up and censoring; they are not lifetime retention. Basket statistics include all item-bearing order statuses, while forecasting explicitly uses delivered orders. Marketing leads describe seller acquisition, not shopper acquisition. Closure dates and order dates must be checked before interpreting post-acquisition revenue. The dataset is historical and cannot establish current Brazilian market conditions.

Proceed with warehousing, quality checks, descriptive analytics and graph exploration as core MVP capabilities. Treat recommendations and forecasting as evaluated experiments; defer advertising optimization until real spend and exposure data are available. No synthetic supplementation is proposed at M0.
