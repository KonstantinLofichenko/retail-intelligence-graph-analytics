"""Standard-library-only local profiling. Run: python3 scripts/profile_olist.py"""
import csv, collections as C, datetime as dt, hashlib, json
from pathlib import Path
root=Path('data/raw/olist'); out=[]
def say(s=''): out.append(str(s))
def table(headers, rows):
 say('| '+' | '.join(headers)+' |'); say('|'+'|'.join(['---']*len(headers))+'|')
 for row in rows: say('| '+' | '.join(str(x).replace('|','/') for x in row)+' |')
D={}
for p in sorted(root.glob('*.csv')):
 with p.open(newline='',encoding='utf-8-sig') as f: D[p.stem.replace('olist_','').replace('_dataset','')]=list(csv.DictReader(f))
assert len(D)==11
say('# M0 — Olist dataset assessment\n\nProfiled 2026-12-19. All results below come from the downloaded CSVs. No database, Docker service or synthetic data was used.\n\n## Reproduction\n\nRun `python3 scripts/profile_olist.py` from the repository root with the 11 source CSVs in `data/raw/olist/`. Python standard library only. Empty CSV fields count as NULL; types are inferred, not declared. Identifiers and ZIP prefixes remain strings. Duplicate counts are excess rows beyond the first. Raw files are gitignored.\n\n## File and column audit')
keys={'customers':['customer_id'],'orders':['order_id'],'order_items':['order_id','order_item_id'],'order_payments':['order_id','payment_sequential'],'products':['product_id'],'sellers':['seller_id'],'marketing_qualified_leads':['mql_id'],'closed_deals':['mql_id'],'product_category_name_translation':['product_category_name']}
for name,rows in D.items():
 p=next(p for p in root.glob('*.csv') if p.stem.replace('olist_','').replace('_dataset','')==name)
 say(f'\n### {p.name}\n\nRows: {len(rows):,}; exact duplicate excess: {len(rows)-len({tuple(r.values()) for r in rows}):,}. SHA-256: `{hashlib.sha256(p.read_bytes()).hexdigest()}`.')
 if name in keys:
  k=keys[name]; say(f"Candidate PK {', '.join(k)}: duplicate excess {len(rows)-len({tuple(r[c] for c in k) for r in rows})}; NULL-key rows {sum(any(not r[c] for c in k) for r in rows)}.")
 else: say('No assumed primary key. Review IDs/order IDs and geolocation ZIP prefixes require explicit grain checks below.')
 cols=[]
 for c in rows[0]:
  vals=[r[c] for r in rows if r[c]]; typ='string'; span='—'
  if vals and all(len(v)>=10 and v[4:5]=='-' and v[7:8]=='-' for v in vals): typ='timestamp'; span=min(vals)+' … '+max(vals)
  elif vals and not (c.endswith('_id') or 'zip_code' in c):
   try:
    for v in vals: float(v)
    typ='integer' if all(v.lstrip('-').isdigit() for v in vals) else 'number'
   except ValueError: pass
  cols.append((c,typ,len(rows)-len(vals),len(set(vals)),span))
 table(['Column','Inferred type','NULL','Distinct non-NULL','Date range'],cols)
 if name=='geolocation': D[name]=[{ 'geolocation_zip_code_prefix':r['geolocation_zip_code_prefix']} for r in rows]
say('\n## Referential integrity\n\nOrphans exclude NULL foreign keys; coverage is matched non-NULL child rows / all child rows.')
relations=[('orders','customer_id','customers','customer_id'),('order_items','order_id','orders','order_id'),('order_items','product_id','products','product_id'),('order_items','seller_id','sellers','seller_id'),('order_payments','order_id','orders','order_id'),('order_reviews','order_id','orders','order_id'),('products','product_category_name','product_category_name_translation','product_category_name'),('closed_deals','mql_id','marketing_qualified_leads','mql_id'),('closed_deals','seller_id','sellers','seller_id'),('customers','customer_zip_code_prefix','geolocation','geolocation_zip_code_prefix'),('sellers','seller_zip_code_prefix','geolocation','geolocation_zip_code_prefix')]
rr=[]
for a,b,c,d in relations:
 parent={r[d] for r in D[c]}; null=sum(not r[b] for r in D[a]); orphan=sum(bool(r[b]) and r[b] not in parent for r in D[a]); rr.append((f'{a}.{b} → {c}.{d}',null,orphan,f'{(len(D[a])-null-orphan)/len(D[a]):.2%}'))
table(['Relationship','NULL FK rows','Orphan rows','Coverage'],rr)
for n,k in [('order_reviews','review_id'),('order_reviews','order_id'),('geolocation','geolocation_zip_code_prefix'),('closed_deals','seller_id')]: say(f'{n}.{k}: {len(D[n])-len({r[k] for r in D[n]})} duplicate excess.')
leads={r['mql_id'] for r in D['marketing_qualified_leads']}; deals={r['mql_id'] for r in D['closed_deals']}; sellers={r['seller_id'] for r in D['sellers']}; ds={r['seller_id'] for r in D['closed_deals']}; items=D['order_items']; active={r['seller_id'] for r in items}
say('\n## Marketing relationship coverage')
for label,num,den in [('Leads appearing in closed deals',len(leads&deals),len(leads)),('Closed-deal sellers in seller dimension',len(ds&sellers),len(ds)),('Closed-deal sellers with order items',len(ds&active),len(ds)),('Active sellers linked to closed deals',len(ds&active),len(active)),('Item rows linked to closed-deal sellers',sum(r['seller_id'] in ds for r in items),len(items))]: say(f'- {label}: {num:,}/{den:,} = {num/den:.2%}.')
say('Join leads → deals on mql_id, then sellers/items on seller_id. Coverage is observed linkage, not causal advertising attribution; orders can predate lead acquisition or closure.')
say('\n## Repeat purchases and baskets')
cust={r['customer_id']:r['customer_unique_id'] for r in D['customers']}; orders={r['order_id']:r for r in D['orders']}
for label,os in [('All orders',list(orders.values())),('Delivered orders',[r for r in orders.values() if r['order_status']=='delivered'])]:
 counts=C.Counter(cust[r['customer_id']] for r in os); repeat=sum(v>1 for v in counts.values()); say(f'{label}: {len(os):,} orders, {len(counts):,} unique customers; repeat purchasers {repeat:,}/{len(counts):,} = {repeat/len(counts):.2%}; repeat orders beyond first {sum(v-1 for v in counts.values()):,}.')
baskets=C.defaultdict(list); product=C.Counter()
for r in items: baskets[r['order_id']].append(r['product_id']); product[r['product_id']]+=1
for label,counts in [('Item rows per observed basket',C.Counter(len(v) for v in baskets.values())),('Distinct products per observed basket',C.Counter(len(set(v)) for v in baskets.values())),('Item rows per purchased product',C.Counter(product.values()))]: say(f'{label}: '+json.dumps(dict(sorted(counts.items())))+'.')
say(f'Multi-product baskets: {sum(len(set(v))>1 for v in baskets.values())}/{len(baskets)}. Orders without items: {len(set(orders)-set(baskets))}. Products never purchased: {len({r["product_id"] for r in D["products"]}-set(product))}.')
say('\n## Weekly forecasting support\n\nItem count is a unit proxy, price sum is gross item value (excludes freight, refunds and margins). Use delivered orders and purchase timestamps; Monday-start weeks. Zeros within the observation window are absence of observed sales, not evidence of stock availability.')
pmap={r['product_id']:r['product_category_name'] or '(missing)' for r in D['products']}; series={'SKU':C.defaultdict(C.Counter),'Category':C.defaultdict(C.Counter)}; weeks=C.Counter(); dates=[]
for r in items:
 o=orders[r['order_id']]
 if o['order_status']!='delivered': continue
 date=dt.date.fromisoformat(o['order_purchase_timestamp'][:10]); week=date-dt.timedelta(days=date.weekday()); dates.append(date); weeks[week]+=1
 series['SKU'][r['product_id']][week]+=1; series['Category'][pmap[r['product_id']]][week]+=1
span=(max(weeks)-min(weeks)).days//7+1
say(f'Delivered item purchase range: {min(dates)} … {max(dates)}; calendar weeks {span}; nonempty weeks {len(weeks)}. Boundary weeks may be partial; long gaps/early launch periods distort validation.')
for label,s in series.items():
 say(f'{label}: {len(s)} observed series; >=26 active weeks: {sum(len(v)>=26 for v in s.values())}; >=52 active weeks: {sum(len(v)>=52 for v in s.values())}; overall active-series-week density {sum(len(v) for v in s.values())/(len(s)*span):.2%}.')
table(['Week starting','Delivered item rows'],sorted(weeks.items()))
say('\n## Marketing fields')
say('Lead origin counts: '+json.dumps(dict(C.Counter(r['origin'] or '(NULL)' for r in D['marketing_qualified_leads'])),sort_keys=True)+'.')
say('Available: lead first contact, origin and landing_page_id; deal won_date, seller, sales development/representative IDs, business segment, lead type/behaviour and declared business metrics. Missing: advertising spend, impressions, clicks, campaign/ad/creative identifiers, exposure history, budgets, platform conversion logs and reliable attribution windows. CAC, CPC, CPM, CTR and ROAS cannot be calculated from these files alone. Declared monthly revenue is not observed marketplace revenue.')
Path('reports/olist-m0-assessment.md').write_text('\n'.join(out)+'\n')
with Path('reports/olist-m0-assessment.md').open('a') as f:
 f.write('''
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
''')
