-- One row per SKU as of the extract date: last-12-month results, demand trend, sell-through,
-- returns, and underperformer flags. Products launched in the last 360 days are never flagged.
--   is_declining         = sold >= 5 units in the prior 180 days and demand fell >= 30% in the last 180
--   is_low_sell_through  = 26-week sell-through in the bottom 20% of the SKU's brand tier
--                          (tiers turn at very different speeds, so compare like with like)
--   is_underperformer    = is_declining or is_low_sell_through
with sales as (
    select
        sku,
        sum(quantity) filter (where order_date > {{ var_date() }} - 365) as units_sold_365d,
        sum(net_revenue) filter (where order_date > {{ var_date() }} - 365) as net_revenue_365d,
        sum(gross_margin) filter (where order_date > {{ var_date() }} - 365) as gross_margin_365d,
        sum(quantity) filter (where order_date > {{ var_date() }} - 180) as units_sold_last_180d,
        sum(quantity) filter (
            where order_date > {{ var_date() }} - 360 and order_date <= {{ var_date() }} - 180
        ) as units_sold_prior_180d
    from {{ ref('fact_sales') }}
    group by sku
),

returns as (
    select sku, sum(quantity_returned) as units_returned_365d
    from {{ ref('fact_returns') }}
    where return_date > {{ var_date() }} - 365
    group by sku
),

-- 26-week sell-through across all stores: sold / (opening stock + received + returned)
latest as (
    select max(snapshot_date) as snapshot_date from {{ ref('fact_inventory_snapshot') }}
),

stock_flow as (
    select
        i.sku,
        sum(i.units_on_hand) filter (where i.snapshot_date = l.snapshot_date - 182) as opening_units,
        sum(i.units_received) filter (where i.snapshot_date > l.snapshot_date - 182) as units_received_26w,
        sum(i.units_returned) filter (where i.snapshot_date > l.snapshot_date - 182) as units_returned_26w,
        sum(i.units_sold) filter (where i.snapshot_date > l.snapshot_date - 182) as units_sold_26w,
        sum(i.units_on_hand) filter (where i.snapshot_date = l.snapshot_date) as units_on_hand
    from {{ ref('fact_inventory_snapshot') }} as i
    cross join latest as l
    group by i.sku
)

, measured as (
select
    p.sku,
    p.product_name,
    p.brand_name,
    p.brand_tier,
    p.category,
    p.collection,
    p.launch_date,
    p.launch_date > {{ var_date() }} - 360 as is_new_product,
    coalesce(s.units_sold_365d, 0) as units_sold_365d,
    coalesce(s.net_revenue_365d, 0) as net_revenue_365d,
    coalesce(s.gross_margin_365d, 0) as gross_margin_365d,
    coalesce(s.units_sold_last_180d, 0) as units_sold_last_180d,
    coalesce(s.units_sold_prior_180d, 0) as units_sold_prior_180d,
    coalesce(s.units_sold_last_180d, 0)::numeric / nullif(s.units_sold_prior_180d, 0) - 1 as demand_trend_pct,
    coalesce(f.units_sold_26w, 0)::numeric
        / nullif(coalesce(f.opening_units, 0) + coalesce(f.units_received_26w, 0) + coalesce(f.units_returned_26w, 0), 0)
        as sell_through_26w,
    coalesce(r.units_returned_365d, 0)::numeric / nullif(s.units_sold_365d, 0) as return_rate_365d,
    coalesce(f.units_on_hand, 0) as units_on_hand,
    coalesce(f.units_on_hand, 0) * p.unit_cost as inventory_value_at_cost,
    rank() over (partition by p.brand_tier order by coalesce(s.gross_margin_365d, 0) desc) as margin_rank_in_tier
from {{ ref('dim_product') }} as p
left join sales as s on p.sku = s.sku
left join returns as r on p.sku = r.sku
left join stock_flow as f on p.sku = f.sku
)

select
    *,
    not is_new_product and units_sold_prior_180d >= 5 and demand_trend_pct <= -0.30 as is_declining,
    not is_new_product and sell_through_pctile_in_tier <= 0.20 as is_low_sell_through,
    not is_new_product and (
        (units_sold_prior_180d >= 5 and demand_trend_pct <= -0.30) or sell_through_pctile_in_tier <= 0.20
    ) as is_underperformer
from (
    select
        *,
        percent_rank() over (
            partition by brand_tier, is_new_product order by coalesce(sell_through_26w, 0)
        ) as sell_through_pctile_in_tier
    from measured
) as ranked
