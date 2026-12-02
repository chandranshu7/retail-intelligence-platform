-- Latest weekly stock position per SKU × store, with days of cover and action flags.
--   avg_daily_units_sold = units sold over the last 26 weekly snapshots (182 days) / 182
--   days_of_cover        = units_on_hand / avg_daily_units_sold (null when nothing sold in 182 days)
--   is_stockout_with_demand: nothing on hand, but the item sold in the last 182 days
--   is_reorder           = days_of_cover < lead_time_days (stock runs out before a new order could arrive)
--   is_overstock         = days_of_cover > 365, or stock on hand with no sale in 182 days (dead stock)
-- Why 182 days and these thresholds: docs/data_model.md and DECISIONS.md #31.
with latest as (
    select max(snapshot_date) as snapshot_date from {{ ref('fact_inventory_snapshot') }}
),

sales_182d as (
    select i.sku, i.store_id, sum(i.units_sold) as units_sold_182d
    from {{ ref('fact_inventory_snapshot') }} as i
    cross join latest as l
    where i.snapshot_date > l.snapshot_date - 182
    group by 1, 2
),

measured as (
    select
        c.snapshot_date,
        c.sku,
        c.store_id,
        p.brand_name,
        p.brand_tier,
        p.category,
        s.channel,
        c.units_on_hand,
        t.units_sold_182d,
        t.units_sold_182d / 182.0 as avg_daily_units_sold,
        case when t.units_sold_182d > 0 then c.units_on_hand / (t.units_sold_182d / 182.0) end as days_of_cover,
        p.lead_time_days,
        c.is_stockout,
        c.units_on_hand * p.unit_cost as inventory_value_at_cost,
        c.units_on_hand * p.msrp as inventory_value_at_msrp
    from {{ ref('fact_inventory_snapshot') }} as c
    join latest as l on c.snapshot_date = l.snapshot_date
    join sales_182d as t on c.sku = t.sku and c.store_id = t.store_id
    join {{ ref('dim_product') }} as p on c.sku = p.sku
    join {{ ref('dim_store') }} as s on c.store_id = s.store_id
)

select
    *,
    is_stockout and units_sold_182d > 0 as is_stockout_with_demand,
    coalesce(days_of_cover < lead_time_days, false) as is_reorder,
    coalesce(days_of_cover > 365, false) or (units_sold_182d = 0 and units_on_hand > 0) as is_overstock
from measured
