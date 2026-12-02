-- Q3. Which products underperform, and how much stock is tied up in them?
-- Flags from marts.kpi_product_performance (declining demand, or bottom-20% sell-through in tier).
-- Techniques: FILTER aggregates, ROLLUP subtotal, ranking with ORDER BY/LIMIT.
select
    coalesce(brand_name, 'ALL BRANDS') as brand_name,
    count(*) as skus,
    count(*) filter (where is_underperformer) as underperformers,
    count(*) filter (where is_declining) as declining,
    count(*) filter (where is_low_sell_through) as low_sell_through,
    round(sum(net_revenue_365d) filter (where is_underperformer)) as underperformer_revenue_365d,
    round(100 * sum(net_revenue_365d) filter (where is_underperformer) / sum(net_revenue_365d), 1)
        as underperformer_revenue_share_pct,
    round(sum(inventory_value_at_cost) filter (where is_underperformer)) as underperformer_stock_at_cost,
    round(100 * sum(inventory_value_at_cost) filter (where is_underperformer) / sum(inventory_value_at_cost), 1)
        as underperformer_stock_share_pct
from marts.kpi_product_performance
group by rollup (brand_name)
order by brand_name nulls last;

select
    sku,
    product_name,
    brand_tier,
    round(100 * demand_trend_pct) as demand_trend_pct,
    round(100 * sell_through_26w, 1) as sell_through_26w_pct,
    units_sold_365d,
    units_on_hand,
    round(inventory_value_at_cost) as stock_at_cost
from marts.kpi_product_performance
where is_underperformer
order by inventory_value_at_cost desc, sku
limit 10;
