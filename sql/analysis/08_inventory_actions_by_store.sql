-- Q4. What needs replenishing, and what is overstocked? Latest weekly position per store, with a
-- company total, from marts.kpi_inventory_status; then the stock-out rate trend from history.
-- Techniques: GROUPING SETS total row, FILTER, DATE_TRUNC trend over the snapshot fact.
select
    coalesce(s.store_name, 'ALL STORES') as store,
    count(*) as sku_positions,
    count(*) filter (where k.is_stockout_with_demand) as stockouts_with_demand,
    count(*) filter (where k.is_reorder) as reorder_flags,
    count(*) filter (where k.is_overstock) as overstock_flags,
    round(sum(k.inventory_value_at_cost)) as stock_at_cost,
    round(sum(k.inventory_value_at_cost) filter (where k.is_overstock)) as overstock_at_cost,
    round(100 * sum(k.inventory_value_at_cost) filter (where k.is_overstock) / sum(k.inventory_value_at_cost), 1)
        as overstock_share_of_capital_pct
from marts.kpi_inventory_status as k
join marts.dim_store as s on k.store_id = s.store_id
group by grouping sets ((s.store_name), ())
order by grouping(s.store_name), s.store_name;

select
    p.brand_tier,
    extract(year from i.snapshot_date + interval '1 month')::int as fiscal_year,
    round(100 * avg(i.is_stockout::int), 1) as pct_positions_stocked_out
from marts.fact_inventory_snapshot as i
join marts.dim_product as p on i.sku = p.sku
group by 1, 2
order by 1, 2;
