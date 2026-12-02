# SQL analyses

Run them all with `make analysis`, which executes each file inside the Postgres container.
Every number below was copied from the output of these queries on the seeded dataset (seed 42, extract date 2026-11-30). The fiscal year runs December to November, so FY2026 = Dec 2025 – Nov 2026.

**Caveat for every insight:** the data is synthetic. The behaviours were built into the generator ([docs/data_generation.md](../../docs/data_generation.md)), and these queries recover them from the data alone.

## 01 · Brand revenue, margin and growth — [01_brand_revenue_margin_yoy.sql](01_brand_revenue_margin_yoy.sql)

Net revenue grew from $28.60M in FY2024 to $31.66M in FY2025 (+10.7%) and $33.92M in FY2026 (+7.1%). Gross margin held at 56.9–57.6%.

Lumen & Co (entry-luxury jewellery) leads FY2026 on both revenue ($8.09M, 23.9% share) and gross margin ($5.70M, 29.2% of all margin), at a 70.5% margin rate and +18.6% YoY. The two haute brands bring in 27.0% of FY2026 revenue (Opaline 14.1% + Aurelius 12.9%) but only 22.2% of margin, at 46–48% margin rates. Aurelius fell 7.7% in FY2026 after growing 24.7% in FY2025. Valcourt is flat (−2.2%, then +1.0%).

**Takeaway:** growth and profit come from the cheapest tier. Haute adds revenue at a 46–48% margin, against 70.5% for Lumen & Co.

## 02 · Profit concentration — [02_sku_margin_pareto.sql](02_sku_margin_pareto.sql)

In the last 12 months, 291 SKUs sold at least once. Just 37 of them (12.7%) earned half of all gross margin, and 112 (38.5%) earned 80%.

Entry luxury holds 17 of those 37 SKUs and 46.5% of margin. Luxury holds 31.4% and haute 22.2%.

**Takeaway:** about 40% of the assortment carries the business. The rest is a candidate pool for the underperformer review in analysis 07.

## 03 · Which discounts are worth it — [03_discount_campaign_effectiveness.sql](03_discount_campaign_effectiveness.sql)

Discounts cost $2.50M over three years, which is 2.59% of gross sales.

- **Valentine's and Mother's Day (10% off): worth it in all six runs.** They only need about 17% extra volume to break even. Measured lift was 32–88%, and together they added an estimated $590,922 of incremental gross margin against $367,050 of discount given. One caveat: the comparison group is watches, which don't get the Valentine's or Mother's Day gift-season boost jewellery gets, so these lifts are an upper bound.
- **Black Friday (20%, $656,838 discounted over 3 years) can't be judged from this data.** It needs 46–47% extra volume to break even, but it discounts every non-haute SKU. That leaves only haute as a comparison group, and haute sold 24–29 units in each 28-day pre-window. That's too few to separate the discount effect from the Black Friday traffic spike.
- **Summer Clearance (30%)** drops margin to 44–49%, against 61–64% at full price. It needs 88–97% more volume to pay for itself, the highest bar of any campaign, and its effect can't be measured either.

**Recommendation:** keep the gifting campaigns. Run Black Friday and Summer Clearance with a holdout (some stores or SKUs left at full price) so their return can actually be measured.

## 04 · Where discount dollars go — [04_discount_spend_by_type_and_segment.sql](04_discount_spend_by_type_and_segment.sql)

Ad-hoc staff "clienteling" discounts are 39.1% of all discount spend ($978,495). That's almost as much as all seasonal campaigns combined (40.9%), and twice clearance (20.0%).

Clienteling is concentrated on VIPs: 2,327 VIP lines, or 17.4% of everything VIPs bought, received $789,635 off, equal to 2.15% of VIP net revenue. It's always on, so there's no campaign window to measure its effect.

**Takeaway:** the largest discount line is the one with no measurement and no budget control. A per-client discount allowance, plus tracking whether discounted VIPs buy more often, would show whether it pays.

**Data note:** 6 clienteling lines appear under Guest. All 6 are sales whose `customer_id` was missing in raw and imputed as GUEST in staging. A staff discount implies a known client, so these were probably real customers whose ID was lost.

## 05 · New-customer retention — [05_new_customer_cohort_retention.sql](05_new_customer_cohort_retention.sql)

Only customers who signed up inside the data window are counted, and only cohorts with a full follow-up window.

- **12-month repeat rate:** 73–79% for the Q1–Q3 2024 cohorts, down to 58–63% for the 2025 cohorts.
- **90-day repeat rate:** about 36% for 2024 cohorts, down to 22–28% for 2026 cohorts. The 2023-Q4 cohort covers December only and has just 42 customers, so ignore its 61.9%.
- **By acquisition segment (12-month repeat):** VIPs 100% (280 customers), Regulars 84.9% and Occasionals 38.4%.

**Takeaway:** retention is slipping cohort after cohort, and Occasionals are the weak spot (38.4% repeat, against 84.9% for Regulars). Second-purchase programmes should target them in their first 90 days.

## 06 · RFM customer value — [06_rfm_segmentation.sql](06_rfm_segmentation.sql)

"Champions" are 18.3% of customers (1,898) and produce 56.5% of lifetime net revenue, averaging 10.5 orders. Only 29.9% of Champions were tagged VIP at acquisition; 64.8% joined as Regular. The acquisition label badly understates who the best clients are.

"At risk" customers are 1,869 people (18.0%) who used to buy often, an average of 3.7 orders, but haven't ordered in 466 days on average. Together they account for $12.54M (14.5%) of lifetime revenue, which makes them the clearest win-back list.

"Lapsed" is the largest group (22.0% of customers) but only 4.9% of revenue.

## 07 · Underperforming products — [07_underperforming_products.sql](07_underperforming_products.sql)

76 of 300 SKUs are flagged: 27 for declining demand and 62 for bottom-20% sell-through within their tier, with some flagged for both. They earn 10.0% of last-12-month revenue but hold 37.8% of inventory at cost ($2.22M).

The problem is concentrated in haute. Aurelius has 8 flagged SKUs holding $1.05M, which is 50.1% of its stock. The single biggest item, AUR-0023, has 12 units ($355,923 at cost) and no sales in the last 365 days. Maison Elise has the most flagged SKUs (21), holding 51.8% of its stock.

**Takeaway:** a handful of over-bought haute pieces tie up more capital than whole entry-luxury brands. Transfer them between stores, return them to the supplier, or run targeted clienteling on them.

## 08 · Inventory actions — [08_inventory_actions_by_store.sql](08_inventory_actions_by_store.sql)

At the last snapshot (2026-11-29):

- **Out of stock with recent demand:** 279 of 1,200 SKU-store positions.
- **Reorder flags:** 390 positions, where stock would run out before a new order could arrive.
- **Overstock:** 285 positions holding $3.70M, which is 62.9% of the $5.88M of stock at cost. Montreal is worst at 76.3%.

The stock-out rate rose from FY2024 to FY2026: entry luxury 9.2% → 14.9%, luxury 13.0% → 19.0%, haute 13.4% → 18.4%.

**Takeaway:** the business is short on what sells and long on what doesn't, at the same time. Rising stock-outs alongside 7–11% annual revenue growth suggest replenishment quantities haven't been raised with demand. That's an inference; no query here tests it directly. Meanwhile capital sits in slow haute pieces. Move buying budget from the overstock list to the reorder list.
