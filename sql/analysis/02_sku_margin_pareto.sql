-- Q1/Q3. How concentrated is profit? How many SKUs earn 50% / 80% of the last 12 months' gross
-- margin, and which tiers are they in? Techniques: cumulative window SUM, ROW_NUMBER, FILTER.
with extract_date as (
    select max(date) as d from marts.dim_date
),

sku_margin as (
    select f.sku, p.brand_tier, sum(f.gross_margin) as gross_margin
    from marts.fact_sales as f
    join marts.dim_product as p on f.sku = p.sku
    cross join extract_date as e
    where f.order_date > e.d - 365
    group by 1, 2
),

ranked as (
    select
        *,
        row_number() over (order by gross_margin desc, sku) as margin_rank,
        sum(gross_margin) over (order by gross_margin desc, sku) / sum(gross_margin) over () as cumulative_share
    from sku_margin
)

select
    brand_tier,
    count(*) as skus_with_sales,
    count(*) filter (where cumulative_share - gross_margin / (select sum(gross_margin) from sku_margin) < 0.5)
        as skus_in_top_50pct_margin,
    count(*) filter (where cumulative_share - gross_margin / (select sum(gross_margin) from sku_margin) < 0.8)
        as skus_in_top_80pct_margin,
    round(100 * sum(gross_margin) / (select sum(gross_margin) from sku_margin), 1) as margin_share_pct
from ranked
group by rollup (brand_tier)
order by brand_tier nulls last;
